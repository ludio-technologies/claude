#!/usr/bin/env python3
"""Render and upload the Jack in the Box cheatsheet (gameInitOptions.cheatsheet): every card in the
game, with its picture, how many there are and what it does (Ankit 2026-10-11).

The card pictures are rendered by gen_jack_in_the_box_images.py, so the sheet always matches the deck.

  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_cheatsheet.py --local   # render only
  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_cheatsheet.py           # render + upload

Writes the "cheatsheet" alias into jack_in_the_box_images.json.
"""
import argparse
import hashlib
import json
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_jack_in_the_box_images as art  # noqa: E402  (card renders, fonts, upload)

SW = 1600
BG = (251, 243, 228)
INK = (36, 42, 60)
MUTED = (95, 100, 120)
WHITE = (255, 255, 255)
LINE = (225, 212, 190)

# (kind, name, how many, what it does) - wording follows the rulebook
CARDS = [
    ("spring", "SPRING", "players - 1",
     "Draw it and the jack pops out: you are out of the round - unless you hold a Lock."),
    ("lock", "LOCK", "1 each + 1-2",
     "Played for you when you draw a Spring: secretly put the Spring back anywhere in the box."),
    ("nope", "NOPE", "x 5",
     "Click the NOPE deck within 7 s to cancel any action or toy pair. A Nope can be Noped back."),
    ("attack", "ATTACK", "x 4",
     "End your turn without drawing. The next player takes 2 turns (attacks stack)."),
    ("skip", "SKIP", "x 4", "End one turn without drawing."),
    ("favour", "FAVOR", "x 4", "Pick a player - they hand you a card of their choice."),
    ("shuffle", "SHUFFLE", "x 4", "Shuffle the toy box."),
    ("peek", "PEEK", "x 5", "Secretly see the top 3 cards of the box."),
]
TOYS = ["teddy", "robot", "duck", "dino", "rocket"]


def wrap(text, fnt, max_w):
    lines, cur = [], ""
    for wd in text.split():
        trial = (cur + " " + wd).strip()
        if art.text_size(fnt, trial)[0] > max_w and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    return lines + [cur]


def thumb(kind, h):
    im = art.render_card(kind).convert("RGBA")
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def text_at(d, xy, text, fnt, fill):
    """Draw with the top-left of the glyph box at xy."""
    _, _, l, t = art.text_size(fnt, text)
    d.text((xy[0] - l, xy[1] - t), text, font=fnt, fill=fill)


def render():
    TH = 200                                   # card thumbnail height
    tile_h, pad, col_w = TH + 40, 40, (SW - 3 * 40) // 2
    rows = (len(CARDS) + 1) // 2
    top = 150
    toys_y = top + rows * (tile_h + 20)
    toys_h = TH + 190
    draw_y = toys_y + toys_h + 20
    H = draw_y + tile_h + 40
    img = Image.new("RGBA", (SW, H), BG + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, SW - 8, H - 8], radius=36, outline=art.NAVY, width=8)
    art.text_center(d, (SW / 2, 82), "JACK IN THE BOX - CHEATSHEET", art.font(64), art.NAVY)

    name_f, count_f, body_f = art.font(40), art.font(24), art.font(29)

    def tile(x, y, w, kind, name, count, text):
        c = art.KINDS[kind]
        d.rounded_rectangle([x, y, x + w, y + tile_h], radius=24, fill=WHITE, outline=LINE, width=3)
        d.rounded_rectangle([x, y, x + 16, y + tile_h], radius=8, fill=c["bg"])
        t = thumb(kind, TH)
        img.alpha_composite(t, (x + 36, y + 20))
        tx = x + 36 + t.width + 28
        text_at(d, (tx, y + 30), name, name_f, INK)
        cw = art.text_size(count_f, count)[0] + 28
        nx = tx + art.text_size(name_f, name)[0] + 18
        d.rounded_rectangle([nx, y + 28, nx + cw, y + 72], radius=18, fill=c["dark"])
        text_at(d, (nx + 14, y + 38), count, count_f, WHITE)
        ly = y + 92
        for ln in wrap(text, body_f, x + w - tx - 24):
            text_at(d, (tx, ly), ln, body_f, MUTED)
            ly += 40

    for i, (kind, name, count, text) in enumerate(CARDS):
        x = pad + (i % 2) * (col_w + pad)
        y = top + (i // 2) * (tile_h + 20)
        tile(x, y, col_w, kind, name, count, text)

    # the five toys share one rule
    w = SW - 2 * pad
    d.rounded_rectangle([pad, toys_y, pad + w, toys_y + toys_h], radius=24, fill=WHITE, outline=LINE, width=3)
    text_at(d, (pad + 36, toys_y + 26), "TOYS", name_f, INK)
    tag = "x 4 of each"
    cw = art.text_size(count_f, tag)[0] + 28
    nx = pad + 36 + art.text_size(name_f, "TOYS")[0] + 18
    d.rounded_rectangle([nx, toys_y + 24, nx + cw, toys_y + 68], radius=18, fill=art.NAVY)
    text_at(d, (nx + 14, toys_y + 34), tag, count_f, WHITE)
    text_at(d, (pad + 36, toys_y + 92),
            "Worthless alone. Play two matching toys to steal a random card from a player of your choice.",
            body_f, MUTED)
    gap = (w - 72 - 5 * thumb("teddy", TH).width) / 4
    for i, kind in enumerate(TOYS):
        t = thumb(kind, TH)
        img.alpha_composite(t, (round(pad + 36 + i * (t.width + gap)), toys_y + 150))

    tile(pad, draw_y, w, "draw", "DRAW", "in your hand",
         "Your turn: play as many cards as you like (or none), then click DRAW to take the top card of the box "
         "and end your turn. Last player standing wins the round.")
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    args = ap.parse_args()
    os.makedirs(art.OUT_DIR, exist_ok=True)
    path = os.path.join(art.OUT_DIR, "cheatsheet.png")
    im = render()
    im.save(path)
    print("rendered", path, im.size)
    if args.local:
        return
    res = art.upload(path, "cheatsheet")
    url = re.sub(r"/v\d+/", "/", res["secure_url"])
    ok = hashlib.sha1(open(path, "rb").read()).hexdigest() == art.sha1_of_url(url)
    print("uploaded", url, "| bytes match:", ok)
    urls = json.load(open(art.OUT_JSON))
    urls["cheatsheet"] = url
    json.dump(urls, open(art.OUT_JSON, "w"), indent=1)
    print("wrote", art.OUT_JSON)


if __name__ == "__main__":
    main()
