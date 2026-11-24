#!/usr/bin/env python3
"""Knockout's coloured letter cards (Ankit 2026-10-21): every letter in every player colour, so a revealed letter on
the board shows whose word it is (replacing the board's name labels).

  /usr/bin/python3 scripts/knockout_keyboard/make_letter_cards.py --local   # render + contact sheet only
  /usr/bin/python3 scripts/knockout_keyboard/make_letter_cards.py           # ... and upload, verifying live bytes

Source art: the deck's own letter faces (images/is_it_a_word/<letter>.png, white serif on black, 1700x2200). The
black is swapped for the player's highlight colour by brightness, so anti-aliased edges stay clean. On light colours
(white-text contrast under 3:1 - yellow, aqua, orange) the letter is drawn near-black instead. New public ids
images/is_it_a_word/<colour>_<letter> - nothing existing is overwritten.
"""
import hashlib
import io
import json
import os
import string
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "letterbox"))
import gen_letterbox_assets as A          # signed upload with invalidate=true; needs Pillow (/usr/bin/python3)
from PIL import Image

A.FOLDER = "images/is_it_a_word"
SRC = "https://res.cloudinary.com/liars-club/image/upload/images/is_it_a_word/%s.png"
ART = os.path.join(HERE, "letter_art")
OUT_JSON = os.path.join(HERE, "letter_cards.json")
# Knockout's player colours, seat order (colors / playerColors in the game; aqua is CSS aqua)
COLOURS = {"red": "#d22b2b", "yellow": "#fab005", "blue": "#228be6", "orange": "#fd7e14",
           "purple": "#7950f2", "brown": "#b87333", "aqua": "#00ffff", "pink": "#F25081"}
DARK = (17, 17, 17)


def rgb(hx):
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def luminance(c):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def letter_colour(bg):
    white_contrast = 1.05 / (luminance(bg) + 0.05)
    return (255, 255, 255) if white_contrast >= 3 else DARK


def recolour(src, bg):
    """t = brightness (0 black background .. 1 white letter): out = bg*(1-t) + ink*t, per channel."""
    t = src.convert("L")
    ink = letter_colour(bg)
    bands = [t.point(lambda v, b=b, k=k: round(b + (k - b) * v / 255)) for b, k in zip(bg, ink)]
    return Image.merge("RGB", bands)


def main():
    local = "--local" in sys.argv
    os.makedirs(ART, exist_ok=True)
    sources = {c: Image.open(io.BytesIO(A.fetch(SRC % c))) for c in string.ascii_lowercase}
    sheet = Image.new("RGB", (26 * 80, len(COLOURS) * 104), (40, 40, 40))
    cards, out = [], {}
    for row, (colour, hx) in enumerate(COLOURS.items()):
        bg = rgb(hx)
        print("%-7s %s letter %s" % (colour, hx, "white" if letter_colour(bg) == (255, 255, 255) else "dark"))
        for col, c in enumerate(string.ascii_lowercase):
            im = recolour(sources[c], bg)
            alias = "%s_%s" % (colour, c)
            data = A.png_bytes(im)
            open(os.path.join(ART, alias + ".png"), "wb").write(data)
            sheet.paste(im.resize((76, 98)), (col * 80 + 2, row * 104 + 3))
            cards.append({"name": alias, "image": SRC % alias, "label": c.upper(), "rank": col + 1,
                          "letter": c, "type": "colored", "color": colour})
            if not local:
                res = A.upload(data, alias, alias + ".png", "image/png")
                live, origin = A.fetch(SRC % alias), A.fetch(res["secure_url"])
                out[alias] = hashlib.sha1(live).hexdigest() == hashlib.sha1(origin).hexdigest()
    sheet.save(os.path.join(HERE, "letter_cards_contact_sheet.png"))
    json.dump(cards, open(OUT_JSON, "w"), indent=1)
    print("wrote %d cards to %s and the contact sheet" % (len(cards), os.path.relpath(OUT_JSON)))
    if not local:
        bad = [k for k, ok in out.items() if not ok]
        print("uploaded %d | live != origin: %s" % (len(out), bad or "none"))


if __name__ == "__main__":
    main()
