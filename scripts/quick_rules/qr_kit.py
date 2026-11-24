"""Reusable pieces for Quick Rules slides, on top of qr_common (same house style).

    from qr_kit import *
    def slide1(t):
        fr = Frame(); table(fr)
        card(fr, art(URL), 120, 100, 70)
        seats(fr, [("Sam", "7 cards"), ("Priya", "6 cards")], active=0)
        fr.caption("Headline", "One short line.")
        return fr
    SLIDES = [(slide1, 6.0)]
    if __name__ == "__main__":
        kit_cli("hearts", SLIDES)      # + --overview: one review image per game

Everything takes 1x coordinates on the 640x520 canvas. Keep the picture above
y=366: the caption owns the rest. Card art comes from the game itself via art(url).
"""
import hashlib
import math
import random
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

from qr_common import *  # noqa: F401,F403
from qr_common import HERE, W, H, SS, S, WHITE, SUBTEXT, CAP_Y, Frame, font, mix, ease, back, lerp, clamp01, main_cli

ART = HERE / "cache" / "art"
GOLD, GREEN, RED, BLUE, GRAY = (255, 205, 80), (90, 205, 125), (232, 84, 76), (90, 160, 240), (150, 156, 168)
PANEL, INK = (46, 52, 66), (25, 28, 34)
NAMES = {"Sam": (232, 93, 63), "Priya": (124, 97, 255), "Alex": (32, 160, 120),
         "Maya": (214, 74, 160), "Leo": (226, 148, 20), "Jo": (40, 140, 200)}
_imgs, _thumbs = {}, {}


_used = {}  # url -> sha1 of the cached bytes, written to out/<slug>/assets_used.json


def _write_assets_used():
    """Record which game images this render used, so qr_drift.py can tell later when one
    of them changes (same URL, new bytes) or disappears from the game."""
    slug = Path(sys.argv[0]).name.removesuffix("_quick_rules.py") if sys.argv and sys.argv[0] else ""
    if not _used or not slug or slug == Path(sys.argv[0]).name:
        return
    out = HERE / "out" / slug
    out.mkdir(parents=True, exist_ok=True)
    import json
    (out / "assets_used.json").write_text(json.dumps(dict(sorted(_used.items())), indent=1))


import atexit  # noqa: E402
atexit.register(_write_assets_used)


def art(url, width=420):
    """The game's own image, cached on disk (Cloudinary liars-club only), as RGBA."""
    assert url.startswith("https://res.cloudinary.com/liars-club/"), url
    if (url, width) in _imgs:
        return _imgs[(url, width)]
    ART.mkdir(parents=True, exist_ok=True)
    path = ART / (hashlib.sha1(f"{url}|{width}".encode()).hexdigest() + ".png")
    if not path.exists():
        small = url.replace("/image/upload/", f"/image/upload/w_{width},c_limit,f_png/", 1)
        path.write_bytes(urllib.request.urlopen(small, timeout=60).read())
    _used[url] = hashlib.sha1(path.read_bytes()).hexdigest()
    _imgs[(url, width)] = Image.open(path).convert("RGBA")
    return _imgs[(url, width)]


def thumb(img, w, h=None, r=8):
    """Resized to w x h (cover crop) with rounded corners; cached."""
    h = h or w * img.height / img.width
    key = (id(img), round(w, 1), round(h, 1), r)
    if key not in _thumbs:
        tw, th = max(2, S(w)), max(2, S(h))
        k = max(tw / img.width, th / img.height)
        im = img.resize((max(tw, round(img.width * k)), max(th, round(img.height * k))), Image.LANCZOS)
        x, y = (im.width - tw) // 2, (im.height - th) // 2
        im = im.crop((x, y, x + tw, y + th))
        m = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, tw - 1, th - 1], S(r), fill=255)
        base = im.getchannel("A")
        im.putalpha(Image.composite(base, Image.new("L", im.size, 0), m))
        _thumbs[key] = (im, img)  # keep img alive: the key is its id
    return _thumbs[key][0]


def card(fr, img, cx, cy, w, h=None, rot=0, scale=1.0, glow=None, dim=0.0, flip=1.0, r=6):
    """A card centred at (cx, cy). flip 1 -> 0 -> 1 squeezes it horizontally (swap the
    image at 0). glow = outline color, dim 0..1 darkens, rot in degrees."""
    h = h or w * img.height / img.width
    w, h = w * scale, h * scale
    if w < 3 or abs(flip) < 0.03:
        return
    if glow:
        fr.rrect(cx - w * abs(flip) / 2 - 4, cy - h / 2 - 4, w * abs(flip) + 8, h + 8, r + 4, glow)
    else:
        fr.rrect(cx - w * abs(flip) / 2, cy - h / 2 + 3, w * abs(flip), h, r, mix(fr.bg, (0, 0, 0), 0.4))
    im = thumb(img, round(w), round(h), r)
    if dim:
        a = im.getchannel("A")
        im = ImageEnhance.Brightness(im.convert("RGB")).enhance(1 - dim).convert("RGBA")
        im.putalpha(a)
    if abs(flip) < 0.99:
        im = im.resize((max(1, int(im.width * abs(flip))), im.height))
    if rot:
        im = im.rotate(-rot, expand=True, resample=Image.BICUBIC)
    fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def word_card(fr, text, cx, cy, w, h, fill=WHITE, ink=INK, scale=1.0, size=18, outline=None):
    """A plain text card, for cards whose art is only words."""
    w, h = w * scale, h * scale
    if w < 4:
        return
    fr.shadow_rrect(cx - w / 2, cy - h / 2, w, h, 10 * scale, fill, outline, 3)
    f = fit(fr, text, "Bold", size * scale, w - 12)
    fr.text(cx, cy, text, f, ink)


def fit(fr, s, weight, size, maxw):
    size = max(5, size)
    while size > 8 and fr.textw(s, font(weight, round(size))) > maxw:
        size -= 1
    return font(weight, max(5, round(size)))


def wrap(fr, s, f, maxw):
    out, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if cur and fr.textw(trial, f) > maxw:
            out.append(cur)
            cur = word
        else:
            cur = trial
    return out + [cur]


def flip_at(t, t0, dur=0.4):
    """(squeeze, showing_front) for a card that turns over at t0."""
    k = clamp01((t - t0) / dur)
    return abs(1 - 2 * k), k >= 0.5


def fly(t, t0, p0, p1, dur=0.5, arc=0):
    k = ease((t - t0) / dur)
    return lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k) - arc * math.sin(math.pi * k)


def table(fr, img=None, x=20, y=14, w=600, h=230, color=(30, 62, 84), dark=0.55):
    """Board panel; pass the game's own background image to texture it."""
    if img:
        base = thumb(img, w, h, 16)
        a = base.getchannel("A")
        im = ImageEnhance.Brightness(base.convert("RGB")).enhance(1 - dark).convert("RGBA")
        im.putalpha(a)
        fr.im.paste(im, (S(x), S(y)), im)
        fr.rrect(x, y, w, h, 16, None, outline=mix(fr.bg, WHITE, 0.25), width=2)
    else:
        fr.rrect(x, y, w, h, 16, color, outline=mix(color, WHITE, 0.25), width=2)


def seats(fr, players, active=None, y=256, h=100, colors=None, gold=(), badges=None, x0=20, w=600):
    """Row of players: [(name, big line)] or (name, big, small). active index gets the
    turn border; gold = winner indices; badges {index: (text, color, 0..1)}."""
    n, gap = len(players), 10
    sw = (w - gap * (n - 1)) / n
    for i, p in enumerate(players):
        name, big = p[0], str(p[1]) if len(p) > 1 else ""
        small = p[2] if len(p) > 2 else ""
        x = x0 + i * (sw + gap)
        col = (colors or {}).get(name) or NAMES.get(name, GRAY)
        on, win = i == active, i in gold
        fr.rrect(x, y, sw, h, 12, PANEL, outline=GOLD if (on or win) else None, width=3)
        f = fit(fr, name, "Bold", 15, sw - 24)
        tw = fr.textw(name, f)
        fr.rrect(x + 8, y + 8, tw + 18, 24, 12, col)
        fr.text(x + 17 + tw / 2, y + 20, name, f, WHITE)
        if big:
            fr.text(x + sw / 2, y + h / 2 + 12, big, fit(fr, big, "Black", 30 if len(big) < 5 else 19, sw - 14),
                    GOLD if win else WHITE)
        if small:
            fr.text(x + sw / 2, y + h - 13, small, fit(fr, small, "Bold", 13, sw - 10), SUBTEXT)
        if badges and i in badges:
            s, bc, k = badges[i]
            pill(fr, s, bc, x + sw - 24, y + 22, k, 13)
        if win:
            crown(fr, x + sw - 24, y + 20)


def crown(fr, cx, cy, w=24):
    p = [(-.5, .4), (-.5, -.3), (-.22, .02), (0, -.5), (.22, .02), (.5, -.3), (.5, .4)]
    fr.d.polygon([(S(cx + a * w), S(cy + b * w * .8)) for a, b in p], fill=GOLD, outline=(130, 90, 10))


def pill(fr, s, col, cx, cy, k=1.0, size=18, ink=None, outline=WHITE):
    """Pop-in label anywhere (k 0..1)."""
    if k <= 0.02:
        return
    z = back(k)
    f = font("Black", max(5, int(size * z)))
    w, h = fr.textw(s, f) + size * 1.3 * z, size * 1.85 * z
    cx = min(max(cx, w / 2 + 6), W - w / 2 - 6)
    ink = ink or (INK if sum(col) > 430 else WHITE)
    fr.rrect(cx - w / 2, cy - h / 2 + 2, w, h, h / 2, mix(fr.bg, (0, 0, 0), 0.4))
    fr.rrect(cx - w / 2, cy - h / 2, w, h, h / 2, col, outline=outline, width=2)
    fr.text(cx, cy, s, f, ink)


def hand(fr, imgs, cx, cy, w, gap=None, lift=(), hide=(), dim=(), k=1.0):
    """A row of cards; lift = indices raised (picked), hide = already played."""
    gap = gap or w * 0.8
    for i, im in enumerate(imgs):
        if i in hide:
            continue
        x = cx + (i - (len(imgs) - 1) / 2) * gap
        up = i in lift
        card(fr, im, x, cy - (12 if up else 0), w, scale=k, glow=GOLD if up else None, dim=0.55 if i in dim else 0)


def pile(fr, img, cx, cy, w, label=None, n=3):
    for j in range(n - 1, -1, -1):
        card(fr, img, cx + j * 2, cy - j * 2, w)
    if label:
        fr.text(cx, cy + w * img.height / img.width / 2 + 12, label, font("Bold", 13), SUBTEXT)


def popup(fr, head, lines, k, x=120, y=60, w=400, col=(60, 66, 84)):
    """Notification-style box."""
    if k <= 0.02:
        return
    z = back(k)
    f = font("Bold", 17)
    rows = [r for ln in ([lines] if isinstance(lines, str) else lines or []) for r in wrap(fr, ln, f, w - 40)]
    h = 56 + 24 * len(rows)
    cx, cy, ww, hh = x + w / 2, y + h / 2, w * z, h * z
    fr.shadow_rrect(cx - ww / 2, cy - hh / 2, ww, hh, 14, col, mix(col, WHITE, 0.4), 2)
    if z > 0.8:
        fr.text(cx, y + 28, head, fit(fr, head, "Black", 22, w - 30), WHITE)
        for i, r in enumerate(rows):
            fr.text(cx, y + 60 + 24 * i, r, f, (226, 230, 238))


def vote(fr, question, options, picked=None, k=1.0, counts=None, x=120, y=40, w=400, colors=None):
    """Vote box; picked = highlighted index; counts = [n, ...] shown on the right."""
    if k <= 0.02:
        return
    h = 58 + 46 * len(options)
    fr.shadow_rrect(x, y, w, h, 14, PANEL, mix(PANEL, WHITE, 0.3), 2)
    fr.text(x + w / 2, y + 28, question, fit(fr, question, "Black", 20, w - 30), WHITE)
    for i, o in enumerate(options):
        oy, on = y + 54 + 46 * i, i == picked
        c = (colors or {}).get(i, (74, 82, 102))
        fr.rrect(x + 18, oy, w - 36, 38, 10, c, outline=GOLD if on else None, width=3)
        fr.text(x + w / 2, oy + 19, o, fit(fr, o, "Bold", 18, w - 90), WHITE)
        if counts and counts[i]:
            fr.ellipse(x + w - 42, oy + 19, 13, 13, GOLD)
            fr.text(x + w - 42, oy + 19, str(counts[i]), font("Black", 15), INK)


def vote_row(x, y, w, i):
    """Where a cursor should click option i of a vote() box."""
    return x + w - 70, y + 54 + 46 * i + 22


def typed(fr, prompt, text, t, t0, x=120, y=60, w=400, cps=12):
    """Text-input box typing itself out from t0."""
    fr.shadow_rrect(x, y, w, 96, 14, PANEL, mix(PANEL, WHITE, 0.3), 2)
    fr.text(x + w / 2, y + 26, prompt, fit(fr, prompt, "Black", 19, w - 30), WHITE)
    fr.rrect(x + 18, y + 46, w - 36, 38, 10, WHITE)
    s = text[:max(0, int((t - t0) * cps))]
    fr.text(x + w / 2, y + 65, s + ("|" if int(t * 3) % 2 and len(s) < len(text) else ""),
            fit(fr, text, "Bold", 19, w - 60), INK)


def speech(fr, s, cx, cy, k, col=WHITE, ink=INK, size=17, tail="down", maxw=200):
    """Speech bubble centred at (cx, cy)."""
    if k <= 0.05:
        return
    f = font("Bold", size)
    rows = wrap(fr, s, f, maxw)
    w, h = max(fr.textw(r, f) for r in rows) + 26, 14 + (size + 5) * len(rows)
    z = back(k)
    w, h = w * z, h * z
    cx = min(max(cx, w / 2 + 6), W - w / 2 - 6)
    if tail:
        d = 1 if tail == "down" else -1
        fr.d.polygon([(S(cx - 8), S(cy + d * (h / 2 - 2))), (S(cx + 8), S(cy + d * (h / 2 - 2))),
                      (S(cx), S(cy + d * (h / 2 + 11)))], fill=col)
    fr.rrect(cx - w / 2, cy - h / 2, w, h, 12, col)
    if z > 0.85:
        for i, r in enumerate(rows):
            fr.text(cx, cy - (len(rows) - 1) * (size + 5) / 2 + i * (size + 5), r, f, ink)


def timer(fr, s, x=560, y=18, hot=False):
    fr.rrect(x, y, 66, 28, 7, RED if hot else (241, 156, 90))
    fr.text(x + 33, y + 14, s, font("Black", 17), WHITE)


def stroke(fr, pts, k, col=INK, width=4):
    """Draw the first k (0..1) of a polyline: a drawing appearing."""
    n = max(2, int(len(pts) * clamp01(k)))
    if k > 0:
        fr.d.line([(S(a), S(b)) for a, b in pts[:n]], fill=col, width=S(width), joint="curve")


def grid(fr, labels, rows, cols, x, y, w, h, gap=8, fills=None, inks=None, size=15, glow=None):
    """Word grid; returns the cell centres so cursors can aim."""
    cw, ch = (w - gap * (cols - 1)) / cols, (h - gap * (rows - 1)) / rows
    cs = []
    for i, s in enumerate(labels):
        r, c = divmod(i, cols)
        cx, cy = x + c * (cw + gap) + cw / 2, y + r * (ch + gap) + ch / 2
        cs.append((cx, cy))
        fr.shadow_rrect(cx - cw / 2, cy - ch / 2, cw, ch, 8, (fills or {}).get(i, WHITE),
                        GOLD if glow and i in glow else None, 3, drop=2)
        if s:
            fr.text(cx, cy, s, fit(fr, s, "Bold", size, cw - 8), (inks or {}).get(i, INK))
    return cs


def team_pills(fr, teams, active=None, y=14, h=36):
    """[(name, score, color)] across the top."""
    n, gap = len(teams), 12
    w = (600 - gap * (n - 1)) / n
    for i, (name, score, col) in enumerate(teams):
        x = 20 + i * (w + gap)
        fr.rrect(x, y, w, h, h / 2, col if active in (None, i) else mix(fr.bg, col, 0.45),
                 outline=WHITE if i == active else None, width=3)
        ink = INK if sum(col) > 430 else WHITE
        fr.text(x + 18, y + h / 2, name, fit(fr, name, "Bold", 17, w - 80), ink, "lm")
        fr.text(x + w - 18, y + h / 2, str(score), font("Black", 19), ink, "rm")


def confetti(fr, t, t0, x=20, y=14, w=600, h=340, n=60):
    dt = t - t0
    if dt <= 0:
        return
    rnd = random.Random(7)
    cols = [GOLD, RED, BLUE, GREEN, WHITE]
    for _ in range(n):
        cx, off, v, ph, c = rnd.uniform(x + 8, x + w - 8), rnd.uniform(0, 260), rnd.uniform(130, 230), rnd.uniform(0, 6), rnd.choice(cols)
        py = y - off + v * dt
        if y < py < y + h:
            fr.d.rectangle([S(cx - 4 * abs(math.cos(ph + dt * 6))), S(py - 3),
                            S(cx + 4 * abs(math.cos(ph + dt * 6))), S(py + 3)], fill=c)


def overview(game, slides, out_dir):
    """One review image: each slide is a row of 4 frames at half size."""
    cw, ch = W // 2, H // 2
    sheet = Image.new("RGB", (cw * 4, ch * len(slides)), "white")
    for r, (fn, secs) in enumerate(slides):
        for c, k in enumerate((0.18, 0.45, 0.7, 0.97)):
            sheet.paste(fn(secs * k).out().resize((cw, ch), Image.LANCZOS), (c * cw, r * ch))
    path = out_dir / f"overview_{game}.png"
    sheet.save(path)
    return path


def kit_cli(game, slides):
    out_dir = HERE / "out" / game
    out_dir.mkdir(parents=True, exist_ok=True)
    if "--overview" in sys.argv:
        print(overview(game, slides, out_dir))
        return
    main_cli(game, slides)
