"""Shared pieces for the hidden-role elimination games: video tiles with faces that
sleep at night, vote dots, role chips and arrows. Built on qr_kit."""
from qr_kit import *

CAST = dict(NAMES, Kai=(70, 150, 90), Nia=(190, 110, 70), Theo=(98, 110, 190))
TOWN, EVIL = (78, 193, 208), (216, 50, 50)


def board(fr, img, dark=0.45, x=20, y=14, w=600, h=344):
    """Full-height background in the game's own art."""
    table(fr, img, x, y, w, h, dark=dark)


def layout(names, per_row, x=34, y=28, w=572, h=316, gap=10):
    """Tile rects {name: (cx, cy, w, h)} filling the box, rows centred."""
    rows = [names[i:i + per_row] for i in range(0, len(names), per_row)]
    tw, th = (w - gap * (per_row - 1)) / per_row, (h - gap * (len(rows) - 1)) / len(rows)
    out = {}
    for r, row in enumerate(rows):
        x0 = x + (w - len(row) * tw - gap * (len(row) - 1)) / 2
        for c, n in enumerate(row):
            out[n] = (x0 + c * (tw + gap) + tw / 2, y + r * (th + gap) + th / 2, tw, th)
    return out


def face(fr, cx, cy, r, col, eyes="open"):
    """A simple bust: eyes open / shut / x."""
    fr.d.pieslice([S(cx - r * 1.5), S(cy + r * 0.75), S(cx + r * 1.5), S(cy + r * 3.1)], 180, 360,
                  fill=mix(col, (0, 0, 0), 0.3))
    fr.ellipse(cx, cy, r, r * 1.05, col)
    ew, lw = r * 0.2, max(1, r * 0.11)
    for s in (-1, 1):
        ex, ey = cx + s * r * 0.36, cy - r * 0.05
        if eyes == "open":
            fr.ellipse(ex, ey, ew * 0.75, ew, WHITE)
            fr.ellipse(ex, ey + ew * 0.2, ew * 0.42, ew * 0.6, INK)
        elif eyes == "shut":
            fr.d.arc([S(ex - ew), S(ey - ew), S(ex + ew), S(ey + ew)], 10, 170, fill=WHITE, width=S(lw))
        else:
            for d in (-1, 1):
                fr.d.line([S(ex - ew), S(ey - d * ew), S(ex + ew), S(ey + d * ew)], fill=WHITE, width=S(lw))
    if eyes == "open":
        fr.d.arc([S(cx - r * 0.3), S(cy + r * 0.1), S(cx + r * 0.3), S(cy + r * 0.6)], 20, 160, fill=WHITE, width=S(lw))


def coin(fr, img, cx, cy, d, ring=WHITE):
    """Round portrait with a ring."""
    if d < 3:
        return
    fr.ellipse(cx, cy, d / 2 + 2.5, d / 2 + 2.5, ring)
    im = thumb(img, round(d), round(d), d / 2)
    fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def tile(fr, rect, name, eyes="open", border=None, votes=(), icon=None, ik=1.0, tag=None, tk=1.0,
         dim=0.0, bg=PANEL, col=None, label=None):
    """A player's video tile. votes = voter names (dots), icon = role art coin (top right),
    tag = (text, color) pill over the name strip."""
    cx, cy, w, h = rect
    col = col or CAST.get(name, GRAY)

    def shade(c):
        return mix(c, (20, 22, 28), dim)
    if border:
        fr.rrect(cx - w / 2 - 3, cy - h / 2 - 3, w + 6, h + 6, 13, border)
    fr.rrect(cx - w / 2, cy - h / 2, w, h, 10, shade(bg))
    face(fr, cx, cy - h * 0.12, min(w * 0.24, h * 0.23), shade(col), eyes)
    fr.rrect(cx - w / 2, cy + h / 2 - 24, w, 24, 10, shade(mix(bg, (0, 0, 0), 0.4)))
    fr.text(cx, cy + h / 2 - 12, label or name, fit(fr, label or name, "Bold", 15, w - 12), shade(WHITE))
    if icon is not None and ik > 0.05:
        coin(fr, icon, cx + w / 2 - 18, cy - h / 2 + 19, min(34, w * 0.32) * back(ik), border or WHITE)
    for i, v in enumerate(votes):
        x, y = cx - w / 2 + 14 + (i % 5) * 18, cy - h / 2 + 13 + (i // 5) * 18
        fr.ellipse(x, y, 8, 8, WHITE)
        fr.ellipse(x, y, 6, 6, CAST.get(v, GRAY))
    if tag and tk > 0.02:
        pill(fr, tag[0], tag[1], cx, cy + h / 2 - 12, tk, 14)


def zzz(fr, cx, cy, t, n=3):
    """Little floating z's beside a sleeping tile."""
    for i in range(n):
        k = (t * 0.6 + i / n) % 1
        fr.text(cx + 10 * k + 4 * math.sin(6 * k), cy - 20 * k, "z", font("Black", 10 + round(5 * k)),
                mix(WHITE, (90, 100, 150), k))


def chip(fr, img, label, cx, cy, size, col, k=1.0, sub=None):
    """Role portrait in a ring, with its name below."""
    if k <= 0.05:
        return
    coin(fr, img, cx, cy, size * back(k), col)
    if k > 0.8 and label:
        pill(fr, label, col, cx, cy + size / 2 + 12, 1, 15)
        if sub:
            fr.text(cx, cy + size / 2 + 40, sub, font("Bold", 15), WHITE)


def arrow(fr, p0, p1, k, col, width=5):
    """A straight arrow growing from p0 to p1."""
    if k <= 0.03:
        return
    x, y = lerp(p0[0], p1[0], ease(k)), lerp(p0[1], p1[1], ease(k))
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    fr.d.line([S(p0[0]), S(p0[1]), S(x), S(y)], fill=col, width=S(width))
    h = width * 2.6
    fr.d.polygon([(S(x + h * 0.8 * math.cos(a)), S(y + h * 0.8 * math.sin(a))),
                  (S(x + h * math.cos(a + 2.4)), S(y + h * math.sin(a + 2.4))),
                  (S(x + h * math.cos(a - 2.4)), S(y + h * math.sin(a - 2.4)))], fill=col)
