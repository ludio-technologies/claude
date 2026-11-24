#!/usr/bin/env python3
"""Knockout's own board tiles, flat fills like the picky_eaters/special/<colour>.png backs the other players use.
  * cardback_yellow (2026-10-21): player 2 moved off green, which clashed with the keyboard's green.
  * cardback_pink (2026-11-13): picky_eaters' pink (#e73ab5) is not the pink letter cards' #F25081, so a pink
    player's hidden and revealed letters differed.
  * empty_cell (2026-11-13): a board cell with no letter - gray with a dot, instead of the widget's white.

  /usr/bin/python3 scripts/knockout_keyboard/make_cardback.py [name ...]   # render + upload + verify live bytes
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "letterbox"))
import gen_letterbox_assets as A          # signed upload with invalidate=true; needs Pillow (/usr/bin/python3)
from PIL import Image, ImageDraw

A.FOLDER = "images/knockout"
EMPTY_GREY, EMPTY_DOT = "#9a9a9a", "#6e6e6e"     # build_knockout_keyboard.EMPTY_CELL


def rgb(hx):
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def flat(hx):
    return Image.new("RGB", (1700, 2200), rgb(hx))


def empty_cell():
    """Square, as the board's cells (ratio 1); the dot is drawn 4x and downsampled for a smooth edge."""
    big = 2400
    im = Image.new("RGB", (big, big), rgb(EMPTY_GREY))
    r = big * 0.08
    ImageDraw.Draw(im).ellipse((big / 2 - r, big / 2 - r, big / 2 + r, big / 2 + r), fill=rgb(EMPTY_DOT))
    return im.resize((600, 600), Image.LANCZOS)


TILES = {
    "cardback_yellow": lambda: flat("#fab005"),     # build_knockout_keyboard.PLAYER2
    "cardback_pink": lambda: flat("#F25081"),       # build_knockout_keyboard.PINK / make_letter_cards.COLOURS
    "empty_cell": empty_cell,
}


def main():
    for public_id in sys.argv[1:] or TILES:
        data = A.png_bytes(TILES[public_id]())
        open(os.path.join(HERE, public_id + ".png"), "wb").write(data)
        res = A.upload(data, public_id, public_id + ".png", "image/png")
        url = "%s/%s/%s.png" % (A.BASE, A.FOLDER, public_id)
        live, origin = A.fetch(url), A.fetch(res["secure_url"])
        print(url, "| live == origin:", hashlib.sha1(live).hexdigest() == hashlib.sha1(origin).hexdigest(),
              "| live == local:", hashlib.sha1(live).hexdigest() == hashlib.sha1(data).hexdigest())


if __name__ == "__main__":
    main()
