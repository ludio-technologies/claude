"""Shared pieces for the writing and guessing party games (Hot Take, Definitely, Galaxy
Brain, Palette, Portmanteau, Rhyme Time, Who Said What, Turing Test), on top of qr_kit."""
from qr_kit import *

CLOUD = "https://res.cloudinary.com/liars-club/image/upload/"


def cam(fr, name, x, y, w, h, border=None, bg=(58, 64, 80), label=None, label_col=GOLD, dim=0.0):
    """A player's camera: head and shoulders in their color, with a name tag."""
    col = mix(NAMES.get(name, GRAY), fr.bg, dim)
    fr.shadow_rrect(x, y, w, h, 12, mix(bg, fr.bg, dim), border, 4)
    tag = min(22, h * 0.26)
    cx, body = x + w / 2, y + h - tag - 8
    r = min(w, h - tag) * 0.19
    top = y + 8 + (label is not None) * 4
    cy = (top + body) / 2 - r * 0.55
    fr.ellipse(cx, cy, r, r, mix(col, WHITE, 0.35 * (1 - dim)))
    fr.d.pieslice([S(cx - r * 1.75), S(cy + r * 1.15), S(cx + r * 1.75), S(cy + r * 1.15 + (body - cy - r * 1.15) * 2)],
                  180, 360, fill=mix(col, WHITE, 0.35 * (1 - dim)))
    f = fit(fr, name, "Bold", 14, w - 16)
    tw = fr.textw(name, f) + 18
    fr.rrect(cx - tw / 2, y + h - tag - 5, tw, tag, tag / 2, col)
    fr.text(cx, y + h - tag / 2 - 5, name, f, WHITE if dim < 0.5 else mix(WHITE, fr.bg, 0.4))
    if label:
        pill(fr, label, label_col, cx, y, 1.0, 13)


def text_card(fr, s, x, y, w, h, size=16, fill=WHITE, ink=INK, outline=None, head=None, head_col=(120, 126, 140),
              foot=None, foot_col=GRAY, weight="Bold", k=1.0):
    """A card of wrapped text; head = small line on top, foot = colored strip at the bottom."""
    if k <= 0.05:
        return
    z = back(k)
    cx, cy = x + w / 2, y + h / 2
    fr.shadow_rrect(cx - w * z / 2, cy - h * z / 2, w * z, h * z, 10, fill, outline, 4)
    if z < 0.85:
        return
    top, bot = y + 6, y + h - 6
    if head:
        fr.text(x + w / 2, y + 16, head, fit(fr, head, "Black", 14, w - 16), head_col)
        top = y + 26
    if foot:
        fr.rrect(x + 6, y + h - 28, w - 12, 22, 8, foot_col)
        fr.text(x + w / 2, y + h - 17, foot, fit(fr, foot, "Black", 14, w - 24), WHITE if foot_col in NAMES.values() or sum(foot_col) <= 430 else INK)
        bot = y + h - 30
    while size > 9:
        rows = [r for ln in s.split("\n") for r in wrap(fr, ln, font(weight, size), w - 18)]
        if len(rows) * (size + 4) <= bot - top and all(fr.textw(r, font(weight, size)) <= w - 14 for r in rows):
            break
        size -= 1
    f = font(weight, size)
    rows = [r for ln in s.split("\n") for r in wrap(fr, ln, f, w - 18)]
    for i, r in enumerate(rows):
        fr.text(x + w / 2, (top + bot) / 2 - (len(rows) - 1) * (size + 4) / 2 + i * (size + 4), r, f, ink)


def button(fr, s, cx, cy, w, h=38, col=(241, 156, 90), ink=INK, pressed=False):
    fr.shadow_rrect(cx - w / 2, cy - h / 2 + (2 if pressed else 0), w, h, 10, col, WHITE, 2)
    fr.text(cx, cy + (2 if pressed else 0), s, fit(fr, s, "Black", 17, w - 20), ink)


def arrow(fr, p0, p1, k, col=GOLD, width=5, stop=0):
    """An arrow growing from p0 to p1 (k 0..1), ending `stop` short of p1."""
    k = ease(k)
    if k <= 0.03:
        return
    d = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1
    ux, uy = (p1[0] - p0[0]) / d, (p1[1] - p0[1]) / d
    L = max(4, (d - stop) * k)
    ex, ey = p0[0] + ux * L, p0[1] + uy * L
    fr.d.line([(S(p0[0]), S(p0[1])), (S(ex - ux * 8), S(ey - uy * 8))], fill=col, width=S(width))
    fr.d.polygon([(S(ex), S(ey)), (S(ex - ux * 16 - uy * 9), S(ey - uy * 16 + ux * 9)),
                  (S(ex - ux * 16 + uy * 9), S(ey - uy * 16 - ux * 9))], fill=col)


def cover(fr, img, x, y, w, h, r=16, dark=0.0, outline=None):
    """The game's own wallpaper or board as a panel."""
    table(fr, img, x, y, w, h, dark=dark)
    if outline:
        fr.rrect(x, y, w, h, r, None, outline=outline, width=3)
