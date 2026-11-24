"""Render hw_hit.png / hw_stay.png in the Halloween Rainbow Blackjack card style.

Chrome (border, cobweb, bat) comes from hw_freeze.png, re-tinted from its red accent to the new accent: every
pixel is bg + t * (accent - bg), with t its position on the bg->red line. The centre is then cleared and the
thumb (line art lifted from the plain hit/stay faces) and label are drawn in the accent, using rb_art's font.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/Users/ankitbuddhiraju/Documents/claude/Code/scripts/rainbow_blackjack")
import rb_art  # noqa: E402

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rbj")
BG = np.array([34, 14, 48], float)
RED = np.array([255, 59, 48], float)
CARDS = {"hw_hit": ("hit", "HIT!", (255, 140, 26)), "hw_stay": ("stay", "STAY", (236, 232, 255))}


def chrome(accent):
    b = np.asarray(Image.open(f"{R}/hw_freeze.png").convert("RGB")).astype(float)
    t = np.clip(((b - BG) * (RED - BG)).sum(axis=2) / ((RED - BG) ** 2).sum(), 0, 1)[..., None]
    out = BG + t * (np.array(accent, float) - BG)
    out[430:2010, 150:1550] = BG          # clear the old icon + label
    return Image.fromarray(out.round().astype(np.uint8))


def thumb(src, accent, height=820):
    im = np.asarray(Image.open(f"{R}/{src}.png").convert("RGB")).astype(float)
    lum = im.mean(axis=2)
    crop = (slice(250, 1250), slice(0, 1700))            # the icon, not the caption
    ink = (lum[crop] < 90).astype(float)                   # the black outline only
    ys, xs = np.nonzero(ink > 0)
    ink = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    m = Image.fromarray((ink * 255).astype(np.uint8)).resize(
        (int(ink.shape[1] * height / ink.shape[0]), height), Image.LANCZOS)
    return m


def make(name):
    src, label, accent = CARDS[name]
    card = chrome(accent)
    m = thumb(src, accent)
    solid = Image.new("RGB", m.size, accent)
    card.paste(solid, ((card.width - m.width) // 2, 940 - m.height // 2), m)
    d = ImageDraw.Draw(card)
    labels = [a[2] for v in rb_art.rb_cards.ACTIONS.values() for a in v] + ["HIT!", "STAY"]
    f = rb_art.family_font(labels, 1240, 260, start=400)
    rb_art.text_at(d, card.width // 2, 1720, label, f, accent, rb_art.ink_centre(d, f, rb_art.ALPHA))
    card.save(f"{R}/{name}.png")
    print("wrote", name, card.size)


for n in CARDS:
    make(n)
