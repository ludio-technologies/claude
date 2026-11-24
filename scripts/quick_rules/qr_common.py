"""Shared toolkit for Quick Rules GIF carousels (see nexus_quick_rules.py for the
first full example of the house style).

The admin "Quick Rules" carousel takes only URLs: no captions. The client shows
each one in a 22rem-tall stage with object-fit: contain, so every slide is a
self-explaining 640x520 GIF: the game picture on top, and a caption (white
Lato Black headline + one short grey line) in the bottom ~150px.

Typical game script:

    from qr_common import *
    def slide1(t):
        fr = Frame()
        ...draw with fr.rrect / fr.text / fr.d (PIL ImageDraw at SSx scale)...
        fr.caption("Headline", "One short line.")
        return fr
    SLIDES = [(slide1, 5.0), ...]
    if __name__ == "__main__":
        main_cli("pitfall", SLIDES)   # renders out/pitfall/pitfall_<n>.gif

Run with /usr/bin/python3 (the interpreter with Pillow). `--upload` pushes to
Cloudinary images/quick_rules/<game>/<game>_<n> with invalidate=true.
All coordinates are in 1x units; S() converts to the supersampled canvas.
"""
import hashlib, json, math, os, random, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
W, H, SS, FPS = 640, 520, 2, 15
CAP_Y = 372          # caption block starts here; keep the game picture above it

BG = (34, 38, 47)
WHITE = (255, 255, 255)
SUBTEXT = (196, 202, 214)
SAM, PRIYA, ALEX, MAYA = (("Sam", (232, 93, 63)), ("Priya", (124, 97, 255)),
                          ("Alex", (32, 160, 120)), ("Maya", (214, 74, 160)))

_font_cache = {}


def font(weight, size):
    """weight: Regular | Bold | Black (Lato)."""
    key = (weight, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(str(FONTS / f"Lato-{weight}.ttf"), int(size * SS))
    return _font_cache[key]


def S(v):
    return int(round(v * SS))


def clamp01(t):
    return max(0.0, min(1.0, t))


def ease(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def back(t):
    """ease-out with overshoot: good for pop-ins."""
    t = clamp01(t)
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = clamp01(t)
    return tuple(int(round(lerp(a, b, t))) for a, b in zip(c1, c2))


def window(t, start, end, fade=0.25):
    """0 -> 1 -> 0 envelope: fades in at start, out at end."""
    return clamp01((t - start) / fade) * clamp01((end - t) / fade)


class Frame:
    def __init__(self, bg=BG):
        self.im = Image.new("RGB", (W * SS, H * SS), bg)
        self.d = ImageDraw.Draw(self.im)
        self.bg = bg

    # primitives (1x coordinates)
    def rrect(self, x, y, w, h, r, fill, outline=None, width=0):
        self.d.rounded_rectangle([S(x), S(y), S(x + w), S(y + h)], S(r), fill=fill,
                                 outline=outline, width=S(width) if outline else 0)

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, width=0):
        self.d.ellipse([S(cx - rx), S(cy - ry), S(cx + rx), S(cy + ry)], fill=fill,
                       outline=outline, width=S(width) if outline else 0)

    def text(self, x, y, s, f, fill, anchor="mm"):
        self.d.text((S(x), S(y)), s, font=f, fill=fill, anchor=anchor)

    def textw(self, s, f):
        return self.d.textlength(s, font=f) / SS

    def shadow_rrect(self, x, y, w, h, r, fill, outline=None, width=0, drop=3):
        self.rrect(x, y + drop, w, h, r, mix(self.bg, (0, 0, 0), 0.35))
        self.rrect(x, y, w, h, r, fill, outline, width)

    def paste(self, img, x, y, w=None, h=None, scale=1.0, center=False):
        """Paste a PIL image (RGBA ok) at 1x coords; w/h in 1x units."""
        if w is None:
            w = img.width / SS
        if h is None:
            h = img.height * w / img.width
        w, h = w * scale, h * scale
        if w < 1 or h < 1:
            return
        im = img.resize((S(w), S(h)), Image.LANCZOS)
        if center:
            x, y = x - w / 2, y - h / 2
        if im.mode == "RGBA":
            self.im.paste(im, (S(x), S(y)), im)
        else:
            self.im.paste(im, (S(x), S(y)))

    # house-style pieces
    def caption(self, head, sub=None):
        self.text(W / 2, CAP_Y + 22, head, font("Black", 30), WHITE)
        if sub:
            f = font("Bold", 19)
            lines, cur = [], ""
            for word in sub.split():
                trial = (cur + " " + word).strip()
                if self.textw(trial, f) > W - 70 and cur:
                    lines.append(cur)
                    cur = word
                else:
                    cur = trial
            lines.append(cur)
            for i, ln in enumerate(lines):
                self.text(W / 2, CAP_Y + 66 + i * 27, ln, f, SUBTEXT)

    def chips(self, items, active, y=None):
        """Row of legend pills [(text, colour)], `active` index highlighted (-1 none)."""
        f = font("Black", 17)
        widths = [self.textw(t, f) + 30 for t, _ in items]
        gap = 12
        x = W / 2 - (sum(widths) + gap * (len(items) - 1)) / 2
        y = CAP_Y + 60 if y is None else y
        for i, ((t, col), w) in enumerate(zip(items, widths)):
            on = i == active
            self.rrect(x, y, w, 34, 17, col if on else mix(self.bg, col, 0.35),
                       outline=WHITE if on else None, width=2 if on else 0)
            self.text(x + w / 2, y + 17, t, f, (30, 30, 30) if on else mix(self.bg, WHITE, 0.55))
            x += w + gap

    def banner(self, s, col, t, cy, text_col=(25, 25, 25), size=26):
        """Pop-in pill centred at (W/2, cy); t = appear progress 0..1."""
        if t <= 0.02:
            return
        k = back(t)
        f = font("Black", max(5, int(size * k)))
        w, h = self.textw(s, f) + 40 * k, 50 * k * size / 26
        self.rrect(W / 2 - w / 2, cy - h / 2 + 4, w, h, h / 2, mix(self.bg, (0, 0, 0), 0.4))
        self.rrect(W / 2 - w / 2, cy - h / 2, w, h, h / 2, col, outline=WHITE, width=3)
        self.text(W / 2, cy, s, f, text_col)

    def cursor(self, x, y, who, pressed=False):
        """Arrow cursor with tip at (x, y) and a coloured name tag."""
        name, col = who
        k = 0.85 if pressed else 1.0
        pts = [(0, 0), (0, 24), (6, 18), (10.5, 27), (14.5, 25), (10, 16.5), (18, 16.5)]
        self.d.polygon([(S(x + px * k), S(y + py * k)) for px, py in pts],
                       fill=col, outline=WHITE, width=S(2))
        f = font("Bold", 13)
        tw = self.textw(name, f)
        self.rrect(x + 14, y + 26, tw + 14, 20, 10, col)
        self.text(x + 21 + tw / 2, y + 36, name, f, WHITE)

    def ripple(self, x, y, t):
        if 0 < t < 1:
            r = 6 + 22 * t
            self.ellipse(x, y, r, r, None, outline=mix(self.bg, WHITE, 1 - t), width=3)

    def out(self):
        return self.im.resize((W, H), Image.LANCZOS)


class Glide:
    """A cursor that glides to points and clicks them.
    stops: [(time_of_click, (x, y)), ...]; it starts moving ~0.55s before each
    click. Start/exit points should be well off-canvas (e.g. x=-140 or W+60) so
    the name tag never peeks in while parked."""

    def __init__(self, who, start, stops, exit_to=None, exit_at=None):
        self.who, self.start, self.stops = who, start, stops
        self.exit_to, self.exit_at = exit_to, exit_at

    def pos(self, t):
        pts = [(self.stops[0][0] - 0.7, self.start)] + list(self.stops)
        if self.exit_to:
            pts.append((self.exit_at, self.exit_to))
        if t <= pts[0][0]:
            return pts[0][1]
        for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
            if t < t1:
                ms = max(t0 + 0.12, t1 - 0.55)
                k = ease((t - ms) / (t1 - ms)) if t > ms else 0
                return lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k)
        return pts[-1][1]

    def draw(self, fr, t):
        x, y = self.pos(t)
        pressed = any(0 <= t - ct < 0.12 for ct, _ in self.stops)
        for ct, (cx, cy) in self.stops:
            fr.ripple(cx, cy, (t - ct) / 0.45)
        fr.cursor(x - 2, y - 2, self.who, pressed)


def timer_str(sec):
    sec = max(0, int(sec))
    return f"{sec // 60:02d}:{sec % 60:02d}"


# ------------------------------------------------------------- render/upload

def render(game, n, fn, secs, out_dir):
    tmp = out_dir / f"_frames{n}"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for f in range(int(secs * FPS)):
        fn(f / FPS).out().save(tmp / f"f{f:04d}.png")
    gif = out_dir / f"{game}_{n}.gif"
    pal = tmp / "pal.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i",
                    str(tmp / "f%04d.png"), "-vf", "palettegen=max_colors=128:stats_mode=full",
                    str(pal)], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i",
                    str(tmp / "f%04d.png"), "-i", str(pal), "-lavfi",
                    "paletteuse=dither=none:diff_mode=rectangle", "-loop", "0", str(gif)], check=True)
    shutil.rmtree(tmp)
    return gif


def contact_sheet(fn, times, path):
    """Stills of one slide at the given times, 2 per row, for review."""
    ims = [fn(t).out() for t in times]
    rows = (len(ims) + 1) // 2
    sheet = Image.new("RGB", (W * 2, H * rows), "white")
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % 2) * W, (i // 2) * H))
    sheet.save(path)
    return path


def _cloudinary_creds():
    k, s = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if k and s:
        return k, s
    c = json.load(open(Path.home() / ".config/cloudinary/credentials.json"))
    return c["api_key"], c["api_secret"]


def upload(path, folder, public_id):
    api_key, secret = _cloudinary_creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"folder={folder}&invalidate=true&overwrite=true&public_id={public_id}"
                       f"&timestamp={ts}{secret}".encode()).hexdigest()
    b = "----QuickRulesBoundary"
    parts = []
    for k, v in [("api_key", api_key), ("timestamp", ts), ("folder", folder),
                 ("public_id", public_id), ("overwrite", "true"), ("invalidate", "true"),
                 ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(), f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode(),
                  f"{v}\r\n".encode()]
    parts += [f"--{b}\r\n".encode(),
              f'Content-Disposition: form-data; name="file"; filename="{public_id}.gif"\r\n'.encode(),
              b"Content-Type: image/gif\r\n\r\n", Path(path).read_bytes(), b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/liars-club/image/upload",
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=180).read())


def main_cli(game, slides):
    """argv: [slide numbers...] [--sheets] [--upload]"""
    out_dir = HERE / "out" / game
    out_dir.mkdir(parents=True, exist_ok=True)
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    gifs = []
    for n, (fn, secs) in enumerate(slides, 1):
        if only and n not in only:
            continue
        if "--sheets" in sys.argv:
            ts = [round(secs * k / 6, 2) for k in range(1, 7)]
            print(contact_sheet(fn, ts, out_dir / f"sheet_{n}.png"))
            continue
        g = render(game, n, fn, secs, out_dir)
        print(f"{g.name}: {g.stat().st_size / 1e6:.2f} MB")
        gifs.append(g)
    if "--upload" in sys.argv:
        urls = []
        for g in gifs:
            r = upload(g, f"images/quick_rules/{game}", g.stem)
            url = "https://res.cloudinary.com/liars-club/image/upload/" + r["public_id"] + ".gif"
            print(r["public_id"], r["bytes"], url)
            urls.append(url)
        (out_dir / "urls.json").write_text(json.dumps(urls, indent=2))
