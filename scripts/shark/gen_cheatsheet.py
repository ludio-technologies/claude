#!/usr/bin/env python3
"""Redraw the Shark! "Beach Rules" cheatsheet from the live card art.

Same four rows as the original 1700x2200 sheet, but the card faces are pulled
straight from Cloudinary (images/shark/person, shark_N) so the sheet always
matches the deck players see.

  /usr/bin/python3 scripts/shark/gen_cheatsheet.py            # draw locally
  /usr/bin/python3 scripts/shark/gen_cheatsheet.py --upload   # and push

Uploads over images/shark/Shark_Cheatsheet with invalidate=true, which is what
both the game JSON (gameInitOptions.cheatsheet + tutorial notification) and
the rulebook point at.
"""
import io
import os
import sys
import urllib.request

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "carte_royal_mafia"))
from upload_crm import upload  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "Shark_Cheatsheet.png")
CACHE = os.path.join(HERE, "card_cache")

CDN = "https://res.cloudinary.com/liars-club/image/upload"
FOLDER = "images/shark"
PUBLIC_ID = "Shark_Cheatsheet"

W, H = 1700, 2200
MARGIN = 110
CARD_H = 280
CARD_GAP = 14
CARD_RADIUS = 22

BG = (247, 233, 210)
INK = (34, 30, 28)
ACCENT = (230, 150, 60)
RULE = (214, 200, 178)
RED = (198, 42, 42)
GREEN = (36, 150, 84)

BLACK_FONT = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
BOLD_FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

# (heading, cards on the beach in play order, result)
ROWS = [
    ("1 Shark drags you back to the boat", ["person", "person", "shark_1"], ("CLEAR", RED)),
    ("1 Swim outswims 1 Shark", ["shark_2", "shark_3", "person"], ("shark_2", None)),
    ("3 Sharks turn on each other", ["shark_4", "shark_5", "shark_6"], ("CLEAR", RED)),
    ("4 Swims in a row reach the island!", ["person"] * 4, ("WINNER!", GREEN)),
]


def font(path, size):
    return ImageFont.truetype(path, size)


def card(name):
    """Card face at CARD_H tall, rounded corners, thin outline."""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name + ".png")
    if not os.path.exists(p):
        urllib.request.urlretrieve(f"{CDN}/w_600/{FOLDER}/{name}.png", p)
    im = Image.open(p).convert("RGBA")
    w = round(CARD_H * im.width / im.height)
    im = im.resize((w, CARD_H), Image.LANCZOS)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, CARD_H - 1), CARD_RADIUS, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle((0, 0, w - 1, CARD_H - 1), CARD_RADIUS, outline=(255, 255, 255, 230), width=5)
    return out


def arrow(d, x, y, length=130, colour=INK):
    d.line((x, y, x + length - 26, y), fill=colour, width=10)
    d.polygon([(x + length, y), (x + length - 40, y - 24), (x + length - 40, y + 24)], fill=colour)


def draw():
    im = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(im)

    title = "SWIMMING RULES"
    tf = font(BLACK_FONT, 108)
    tw = d.textlength(title, font=tf)
    d.text(((W - tw) / 2, 80), title, font=tf, fill=INK)
    d.rounded_rectangle(((W - tw) / 2, 232, (W + tw) / 2, 246), 7, fill=ACCENT)

    hf = font(BOLD_FONT, 60)
    rf = font(BLACK_FONT, 64)
    top, bottom = 300, H - 80
    row_h = (bottom - top) / len(ROWS)
    for i, (heading, cards, (result, colour)) in enumerate(ROWS):
        y0 = top + i * row_h
        if i:
            d.line((MARGIN, y0, W - MARGIN, y0), fill=RULE, width=4)
        d.text((MARGIN, y0 + 42), heading, font=hf, fill=INK)
        cy = y0 + 122
        x = MARGIN
        for name in cards:
            c = card(name)
            im.alpha_composite(c, (x, int(cy)))
            x += c.width + CARD_GAP
        mid = int(cy + CARD_H / 2)
        ax = max(x + 40, 960)
        arrow(d, ax, mid)
        rx = ax + 165
        if colour is None:
            im.alpha_composite(card(result), (rx, int(cy)))
        else:
            d.text((rx, mid - 40), result, font=rf, fill=colour)
    return im.convert("RGB")


if __name__ == "__main__":
    sheet = draw()
    sheet.save(OUT, optimize=True)
    print("wrote", OUT, sheet.size)
    if "--upload" in sys.argv:
        buf = io.BytesIO()
        sheet.save(buf, "PNG", optimize=True)
        print("uploaded", upload(buf.getvalue(), FOLDER, PUBLIC_ID))
