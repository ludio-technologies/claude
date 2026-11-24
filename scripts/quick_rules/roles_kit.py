"""Shared pieces for the secret-role games (Oz, Baker Street, Concealment, Evil Santa, Gaslight,
Lunch Thief, Party Crasher, Deal or Death), on top of mafia_kit."""
from mafia_kit import *

CLOUD = "https://res.cloudinary.com/liars-club/image/upload/"
_sq = {}


def sq(img, keep=1.0, pad=0.06, bg=WHITE):
    """Whole picture (or its top `keep` fraction) padded to a square, for round portraits."""
    key = (id(img), keep, pad, bg)
    if key not in _sq:
        im = img.crop((0, 0, img.width, int(img.height * keep)))
        n = int(max(im.size) * (1 + 2 * pad))
        out = Image.new("RGBA", (n, n), tuple(bg) + (255,))
        out.paste(im, ((n - im.width) // 2, (n - im.height) // 2), im)
        _sq[key] = out
    return _sq[key]


def goal(fr, img, name, line, x, y, w, h, col, k=1.0, size=56, on=False):
    """Role row: portrait, name, one-line goal, on a dark strip."""
    if k <= 0.03:
        return
    x = lerp(x - 10, x, ease(k))
    fr.rrect(x, y, w, h, 14, (30, 34, 46), outline=GOLD if on else col, width=3)
    coin(fr, img, x + 14 + size / 2, y + h / 2, size, col)
    tx = x + 26 + size
    fr.text(tx, y + h / 2 - 12, name, fit(fr, name, "Black", 20, w - size - 40), mix(col, WHITE, 0.35), "lm")
    fr.text(tx, y + h / 2 + 13, line, fit(fr, line, "Bold", 17, w - size - 40), WHITE, "lm")


def ring(names, cx, cy, rx, ry, a0=90):
    """Seat centres around an ellipse, clockwise on screen, first at angle a0 (90 = bottom)."""
    out = {}
    for i, n in enumerate(names):
        a = math.radians(a0 + 360 * i / len(names))
        out[n] = (cx + rx * math.cos(a), cy + ry * math.sin(a))
    return out


def head(fr, name, cx, cy, r, eyes="open", border=None, dim=0.0, tag=True):
    """A player as a round camera with a name tag under it."""
    col = mix(CAST.get(name, GRAY), (20, 22, 28), dim)
    if border:
        fr.ellipse(cx, cy, r + 4, r + 4, border)
    fr.ellipse(cx, cy, r, r, mix(PANEL, (20, 22, 28), dim))
    face(fr, cx, cy - r * 0.18, r * 0.44, col, eyes)
    if tag:
        f = font("Bold", 14)
        w = fr.textw(name, f) + 18
        fr.rrect(cx - w / 2, cy + r - 10, w, 21, 10, col)
        fr.text(cx, cy + r + 0.5, name, f, WHITE)
