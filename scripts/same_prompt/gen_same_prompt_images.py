#!/usr/bin/env python3
"""Generate and upload Who Drew That?'s art (ex-Same Prompt). All flat colour, drawn with Pillow — no
third-party imagery.

  banner.png     1080x1080  storefront / welcome banner
  wallpaper.jpg  1920x1080  call background
  blank.png      600x750    "No drawing" placeholder shown when a capture is
                            missing (disconnected player). Portrait 4:5 like the
                            vertical whiteboard the game uses.

Uploads go to Cloudinary images/zee_games/same_prompt/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/same_prompt/same_prompt_assets.json which gen_same_prompt.py reads.

  /usr/bin/python3 scripts/same_prompt/gen_same_prompt_images.py           # generate + upload
  /usr/bin/python3 scripts/same_prompt/gen_same_prompt_images.py --local   # write files only

(/usr/bin/python3 is the interpreter with Pillow on this machine.)
"""
import argparse
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "same_prompt_art")
OUT_JSON = os.path.join(HERE, "same_prompt_assets.json")

CLOUD = "liars-club"
def _cloudinary_creds():
    """Cloudinary API key + secret: $CLOUDINARY_API_KEY / $CLOUDINARY_API_SECRET, else
    ~/.config/cloudinary/credentials.json ({"api_key": ..., "api_secret": ...}). Never commit them."""
    import json, os
    key, secret = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if key and secret:
        return key, secret
    with open(os.path.expanduser("~/.config/cloudinary/credentials.json")) as f:
        c = json.load(f)
    return c["api_key"], c["api_secret"]


KEY, SECRET = _cloudinary_creds()
FOLDER = "images/zee_games/same_prompt"
TITLE = "WHO DREW THAT?"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# ---------------------------------------------------------------- palette
PERI = (238, 243, 255)       # #EEF3FF modal background (pale periwinkle)
INK = (30, 42, 68)           # #1E2A44 text (navy ink)
INDIGO = (94, 96, 206)       # #5E60CE border / accent
TANGERINE = (244, 162, 97)   # #F4A261
MINT = (82, 183, 136)        # #52B788
ROSE = (239, 118, 122)       # #EF767A
BUTTER = (255, 209, 102)     # #FFD166
WHITE = (255, 255, 255)
PAPER = (250, 251, 255)

FONT_DIR = "/System/Library/Fonts/Supplemental"

# whiteboard geometry the game uses (vertical: true -> 4:5)
W, H = 600, 750


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def dashed_rect(draw, box, fill, width=4, dash=18, gap=12):
    x0, y0, x1, y1 = box
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x0, y1, x1, y1), (x0, y0, x0, y1)):
        length = max(abs(bx - ax), abs(by - ay))
        t = 0
        while t < length:
            s = t / length
            e = min(t + dash, length) / length
            draw.line([(ax + (bx - ax) * s, ay + (by - ay) * s), (ax + (bx - ax) * e, ay + (by - ay) * e)],
                      fill=fill, width=width)
            t += dash + gap


# ---------------------------------------------------------------- doodles (four answers to one prompt)
def doodle_pizza(d, cx, cy, s, ow):
    pts = [(cx - 70 * s, cy - 60 * s), (cx + 70 * s, cy - 60 * s), (cx, cy + 80 * s)]
    d.polygon(pts, fill=BUTTER, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=ow, joint="curve")
    d.line([(cx - 70 * s, cy - 60 * s), (cx + 70 * s, cy - 60 * s)], fill=TANGERINE, width=int(14 * s))
    for (px, py) in ((-25, -30), (20, -25), (-5, 10), (8, 40)):
        r = 11 * s
        d.ellipse((cx + px * s - r, cy + py * s - r, cx + px * s + r, cy + py * s + r), fill=ROSE, outline=INK, width=max(2, ow // 2))


def doodle_noodles(d, cx, cy, s, ow):
    d.chord((cx - 80 * s, cy - 40 * s, cx + 80 * s, cy + 90 * s), start=0, end=180, fill=INDIGO, outline=INK, width=ow)
    d.line([(cx - 80 * s, cy + 25 * s), (cx + 80 * s, cy + 25 * s)], fill=INK, width=ow)
    # noodles peeking out
    for i in range(-3, 4):
        x = cx + i * 20 * s
        d.arc((x - 10 * s, cy + 5 * s, x + 10 * s, cy + 35 * s), start=180, end=360, fill=BUTTER, width=max(3, ow - 1))
    # chopsticks
    d.line([(cx + 20 * s, cy - 90 * s), (cx + 60 * s, cy + 10 * s)], fill=INK, width=ow)
    d.line([(cx + 40 * s, cy - 95 * s), (cx + 75 * s, cy + 5 * s)], fill=INK, width=ow)
    # steam
    for x in (cx - 40 * s, cx):
        d.arc((x - 10 * s, cy - 90 * s, x + 10 * s, cy - 50 * s), start=90, end=270, fill=(160, 170, 200), width=max(2, ow // 2))


def doodle_icecream(d, cx, cy, s, ow):
    pts = [(cx - 45 * s, cy), (cx + 45 * s, cy), (cx, cy + 100 * s)]
    d.polygon(pts, fill=TANGERINE, outline=INK)
    d.line(pts + [pts[0]], fill=INK, width=ow, joint="curve")
    d.line([(cx - 25 * s, cy + 40 * s), (cx + 25 * s, cy + 40 * s)], fill=INK, width=max(2, ow // 2))
    d.line([(cx - 12 * s, cy + 70 * s), (cx + 12 * s, cy + 70 * s)], fill=INK, width=max(2, ow // 2))
    d.ellipse((cx - 50 * s, cy - 70 * s, cx + 50 * s, cy + 30 * s), fill=ROSE, outline=INK, width=ow)
    d.ellipse((cx - 40 * s, cy - 120 * s, cx + 40 * s, cy - 40 * s), fill=MINT, outline=INK, width=ow)
    d.ellipse((cx - 6 * s, cy - 135 * s, cx + 6 * s, cy - 123 * s), fill=ROSE, outline=INK)


def doodle_mug(d, cx, cy, s, ow):
    d.rounded_rectangle((cx - 60 * s, cy - 50 * s, cx + 50 * s, cy + 80 * s), radius=int(14 * s), fill=MINT, outline=INK, width=ow)
    d.arc((cx + 30 * s, cy - 30 * s, cx + 100 * s, cy + 50 * s), start=270, end=90, fill=INK, width=ow)
    d.rounded_rectangle((cx - 60 * s, cy - 50 * s, cx + 50 * s, cy - 30 * s), radius=int(6 * s), fill=(120, 80, 50), outline=INK, width=max(2, ow // 2))
    for x in (cx - 30 * s, cx - 5 * s, cx + 20 * s):
        d.arc((x - 8 * s, cy - 110 * s, x + 8 * s, cy - 65 * s), start=90, end=270, fill=(160, 170, 200), width=max(2, ow // 2))


DOODLES = [doodle_pizza, doodle_noodles, doodle_icecream, doodle_mug]


def mini_canvas(d, box, doodle, s, ow, tag=None):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=int(18 * s), fill=WHITE, outline=INDIGO, width=ow)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + 10 * s
    doodle(d, cx, cy, s, ow)
    if tag:
        f = font("Arial Bold.ttf", int(44 * s))
        tw = d.textlength(tag, font=f)
        pad = 16 * s
        d.rounded_rectangle((cx - tw / 2 - pad, y1 - 8 * s, cx + tw / 2 + pad, y1 + 56 * s), radius=int(14 * s),
                            fill=INDIGO)
        d.text((cx - tw / 2, y1 - 2 * s), tag, font=f, fill=WHITE)


def speech_bubble(d, box, text, f, s):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=int(28 * s), fill=WHITE, outline=INK, width=int(6 * s))
    # tail
    tx = (x0 + x1) / 2 - 140 * s
    d.polygon([(tx, y1 - 6), (tx + 44 * s, y1 - 6), (tx + 8 * s, y1 + 44 * s)], fill=WHITE)
    d.line([(tx, y1 - 6), (tx + 8 * s, y1 + 44 * s), (tx + 44 * s, y1 - 6)], fill=INK, width=int(6 * s))
    centered(d, ((x0 + x1) / 2, y0 + (y1 - y0 - f.size) / 2 - 4), text, f, INK)


def banner():
    # 7:5 (1680x1200) for the games page tile (object-fit: cover, 1.18-1.52:1).
    # Everything that matters, the indigo frame included, sits inside the safe
    # zone x 170..1510, y 90..1110; the dotted background bleeds to the edges.
    W_, H_ = 1680, 1200
    im = Image.new("RGB", (W_, H_), PERI)
    d = ImageDraw.Draw(im)
    for y in range(40, H_, 40):
        for x in range(40, W_, 40):
            d.point((x, y), fill=(214, 222, 245))
    fx0, fy0, fx1, fy1 = 176, 96, 1504, 1104
    d.rounded_rectangle((fx0, fy0, fx1, fy1), radius=50, outline=INDIGO, width=11)
    cx = W_ / 2

    # renamed "Who Drew That?" (Ankit 2026-10-05): one line, as big as fits in the frame
    size = 200
    while d.textlength(TITLE, font=font("Arial Black.ttf", size)) > fx1 - fx0 - 80:
        size -= 2
    centered(d, (cx, 128 + (130 - size) / 2), TITLE, font("Arial Black.ttf", size), INK)
    speech_bubble(d, (cx - 420, 300, cx + 420, 420), "Draw your comfort food", font("Arial Bold.ttf", 58), 1.0)

    cw, ch, gap = 250, 300, 44
    total = 4 * cw + 3 * gap
    x = cx - total / 2
    y0 = 505
    for i, doodle in enumerate(DOODLES):
        mini_canvas(d, (x, y0, x + cw, y0 + ch), doodle, 1.05, 8, tag="?")
        x += cw + gap

    centered(d, (cx, 900), "one prompt, everyone draws", font("Arial Bold.ttf", 48), INK)
    centered(d, (cx, 960), "guess whose is whose", font("Arial Bold.ttf", 48), INDIGO)
    return im


def wallpaper():
    W_, H_ = 1920, 1080
    im = Image.new("RGB", (W_, H_), PERI)
    d = ImageDraw.Draw(im)
    top, bot = (236, 241, 255), (218, 226, 250)
    for y in range(H_):
        t = y / H_
        c = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
        d.line([(0, y), (W_, y)], fill=c)
    ghost = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    # a scatter of ghost canvases with doodles, low contrast
    slots = [(90, 120, 0), (1560, 90, 1), (140, 700, 2), (1600, 660, 3), (860, 40, 1), (900, 760, 0)]
    for (x, y, k) in slots:
        mini_canvas(gd, (x, y, x + 260, y + 325), DOODLES[k], 1.15, 8)
    alpha = ghost.getchannel("A").point(lambda a: int(a * 0.16))
    ghost.putalpha(alpha)
    im.paste(ghost, (0, 0), ghost)
    return im


def blank():
    """Placeholder shown in place of a missing capture."""
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    dashed_rect(d, (30, 30, W - 30, H - 30), (170, 178, 214), width=5)
    f = font("Arial Bold.ttf", 46)
    centered(d, (W / 2, H / 2 - 70), "No drawing", f, (120, 128, 170))
    centered(d, (W / 2, H / 2 - 10), "submitted", f, (120, 128, 170))
    # a little empty easel mark
    d.rounded_rectangle((W / 2 - 60, H / 2 + 80, W / 2 + 60, H / 2 + 170), radius=12, outline=(170, 178, 214), width=5)
    d.line([(W / 2 - 40, H / 2 + 150), (W / 2 - 5, H / 2 + 110), (W / 2 + 20, H / 2 + 135), (W / 2 + 40, H / 2 + 115)],
           fill=(170, 178, 214), width=5)
    return im


# -------------------------------------------------------------------- upload
def sign(params):
    src = "&".join("%s=%s" % (k, params[k]) for k in sorted(params)) + SECRET
    return hashlib.sha1(src.encode()).hexdigest()


def upload(data, folder, public_id, filename, content_type):
    ts = str(int(time.time()))
    params = {"folder": folder, "invalidate": "true", "overwrite": "true",
              "public_id": public_id, "timestamp": ts}
    fields = dict(params)
    fields["signature"] = sign(params)
    fields["api_key"] = KEY
    boundary = uuid.uuid4().hex
    body = b""
    for k, v in fields.items():
        body += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n'
                 % (boundary, k, v)).encode()
    body += ('--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\n'
             "Content-Type: %s\r\n\r\n" % (boundary, filename, content_type)).encode()
    body += data + b"\r\n" + ("--%s--\r\n" % boundary).encode()
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/image/upload" % CLOUD,
                                 data=body, method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary)
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def png_bytes(im):
    b = io.BytesIO()
    from PIL import PngImagePlugin
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(time.time()))     # byte-different every run so re-uploads replace
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    files["banner"] = ("banner.png", png_bytes(banner()), "image/png")
    b = io.BytesIO()
    wallpaper().save(b, "JPEG", quality=88)
    files["wallpaper"] = ("wallpaper.jpg", b.getvalue(), "image/jpeg")
    files["blank"] = ("blank.png", png_bytes(blank()), "image/png")

    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-16s %7d B" % (fname, len(data)))
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, (fname, data, ctype) in files.items():
        public_id = os.path.splitext(fname)[0]
        res = upload(data, FOLDER, public_id, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, public_id, ext)      # version-less
        live = fetch(res["secure_url"])                            # versioned = true origin bytes
        out[alias] = {"url": url, "bytes": len(data), "sha1": hashlib.sha1(live).hexdigest()[:12],
                      "secure_url": res["secure_url"], "public_id": res["public_id"],
                      "width": res.get("width"), "height": res.get("height")}
        ok = hashlib.sha1(live).hexdigest() == hashlib.sha1(data).hexdigest()
        print("%-10s -> %s  (%s %sx%s, live bytes %s)" % (
            alias, url, res.get("format"), res.get("width"), res.get("height"),
            "match" if ok else "DIFFER"))
    out["_geometry"] = {"vertical": True, "w": W, "h": H}
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
