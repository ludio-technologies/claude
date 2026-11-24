#!/usr/bin/env python3
"""Generate and upload Hot Take's art: banner (1680x1200), wallpaper (1920x1080),
the central-widget board background (1600x900), the award cardback (600x840) and
one face per award in the content bank (600x840, title + points badge).

All flat colour, drawn here with Pillow — no third-party imagery. Uploaded to
Cloudinary under images/zee_games/hot_take/ with the signed upload + invalidate
(memory ludio-cloudinary-assets). Writes scripts/hot_take/hot_take_assets.json
(alias -> version-less url + sha1s) which gen_hot_take_cards.py and
gen_hot_take.py read.

  /usr/bin/python3 scripts/hot_take/gen_hot_take_images.py            # generate + upload
  /usr/bin/python3 scripts/hot_take/gen_hot_take_images.py --local    # write files only
  /usr/bin/python3 scripts/hot_take/gen_hot_take_images.py --sheet    # + contact sheet

(/usr/bin/python3 is the interpreter with Pillow on this machine.)
"""
import argparse
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.request
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
except ImportError:
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ART = os.path.join(HERE, "hot_take_art")
OUT_JSON = os.path.join(HERE, "hot_take_assets.json")
CONTENT = os.path.join(ROOT, "new_games_2026", "content", "hot_take.json")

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
FOLDER = "images/zee_games/hot_take"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# palette (matches visualSettings in gen_hot_take.py)
PLUM = (42, 21, 32)          # #2A1520  modal background
PLUM_DEEP = (26, 12, 20)
FLAME = (255, 122, 61)       # #FF7A3D  modal border / accent
EMBER = (214, 48, 49)        # deep red
GOLD = (255, 200, 87)
CREAM = (255, 248, 236)
INK = (46, 26, 34)
SMOKE = (74, 44, 56)
TEAL = (64, 170, 160)

FONT_DIR = "/System/Library/Fonts/Supplemental"
CARD_W, CARD_H = 800, 500          # landscape 1.6, like BLANK in 4 Words / Galaxy Brain


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def flame(draw, cx, base_y, h, outer, inner, tilt=0.0):
    """A stylised two-tone flame: outer teardrop + inner smaller one."""
    def tear(cx, base_y, h, w, fill, tilt):
        pts = []
        n = 40
        for i in range(n + 1):
            t = i / n                        # 0 bottom-left .. 1 bottom-right, via the tip
            a = math.pi * t
            # teardrop: wide at the bottom, pinched tip at the top
            x = cx + math.cos(a) * w * (1 - 0.55 * math.sin(a) ** 2) * -1
            y = base_y - math.sin(a) * h
            x += tilt * (base_y - y)
            pts.append((x, y))
        # tip lean
        draw.polygon(pts, fill=fill)
    tear(cx, base_y, h, h * 0.42, outer, tilt)
    tear(cx, base_y, h * 0.58, h * 0.24, inner, tilt * 1.1)


def rrect(d, box, r, fill=None, outline=None, width=0):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def banner():
    """7:5, 1680x1200. The games-page tile is object-fit: cover at 1.18:1 to 1.52:1, so everything that
    matters (the orange frame included) sits inside the safe zone x 170..1510, y 90..1110; only the
    striped plum bleeds to the edges. HOT / TAKE + tagline on the left, flames + chat bubble on the right."""
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), PLUM)
    d = ImageDraw.Draw(im)
    for k in range(-H, W, 96):
        d.line([(k, H), (k + H, 0)], fill=(54, 30, 42), width=3)
    rrect(d, (170, 90, 1510, 1110), 56, outline=FLAME, width=10)

    # left column: the title, then the tagline
    lx = 534
    big = font("Arial Black.ttf", 212)
    for text, y, col in (("HOT", 200, CREAM), ("TAKE", 420, FLAME)):
        w = d.textlength(text, font=big)
        d.text((lx - w / 2, y), text, font=big, fill=col, stroke_width=10, stroke_fill=PLUM)
    tag = font("Arial Bold.ttf", 48)
    centered(d, (lx, 752), "Outrageous questions,", tag, CREAM)
    centered(d, (lx, 814), "honest awards", tag, CREAM)

    # right column: the flame cluster with the chat bubble at its base
    cx, base, s = 1188, 660, 1.1
    flame(d, cx, base, 330 * s, EMBER, FLAME, tilt=0.0)
    flame(d, cx - 130 * s, base, 240 * s, FLAME, GOLD, tilt=-0.12)
    flame(d, cx + 130 * s, base, 240 * s, FLAME, GOLD, tilt=0.12)
    flame(d, cx, base, 180 * s, GOLD, CREAM, tilt=0.0)

    bx0, bx1, by0, by1 = cx - 285, cx + 285, base - 12, base + 200
    rrect(d, (bx0, by0, bx1, by1), 60, fill=CREAM, outline=INK, width=8)
    tx = cx - 120
    d.polygon([(tx, by1 - 8), (tx + 85, by1 - 8), (tx - 45, by1 + 85)], fill=CREAM)
    d.line([(tx, by1 - 8), (tx - 45, by1 + 85), (tx + 85, by1 - 8)], fill=INK, width=8, joint="curve")
    centered(d, (cx, by0 + 28), "say it.", font("Arial Black.ttf", 68), INK)
    centered(d, (cx, by0 + 106), "defend it.", font("Arial Black.ttf", 68), EMBER)
    return im


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), PLUM_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(PLUM[i] * (1 - t) + PLUM_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # ghost flames along the bottom edge, leaving the middle calm
    ghost_o = (58, 32, 45)
    ghost_i = (68, 38, 52)
    for cx, h, tilt in [(120, 260, 0.05), (300, 180, -0.08), (1640, 240, 0.06), (1820, 170, -0.05),
                        (960, 120, 0.0), (700, 90, 0.04), (1250, 100, -0.04)]:
        flame(d, cx, H + 10, h, ghost_o, ghost_i, tilt)
    return im


def board():
    """Central widget background: dark plum panel with a soft vignette so the
    cream question card and the cardback pop. 1600x900."""
    W, H = 1600, 900
    im = Image.new("RGB", (W, H), PLUM)
    cx, cy = W / 2, H / 2
    maxd = math.hypot(cx, cy)
    px = im.load()
    for y in range(H):
        for x in range(0, W, 2):
            t = math.hypot(x - cx, y - cy) / maxd
            k = 1 - 0.30 * t * t
            c = tuple(int(PLUM[i] * k) for i in range(3))
            px[x, y] = c
            if x + 1 < W:
                px[x + 1, y] = c
    d = ImageDraw.Draw(im)
    rrect(d, (18, 18, W - 18, H - 18), 40, outline=(96, 56, 74), width=6)
    return im


def cardback():
    im = Image.new("RGB", (CARD_W, CARD_H), FLAME)
    d = ImageDraw.Draw(im)
    rrect(d, (0, 0, CARD_W - 1, CARD_H - 1), 44, fill=FLAME, outline=INK, width=10)
    rrect(d, (30, 30, CARD_W - 31, CARD_H - 31), 30, fill=EMBER, outline=CREAM, width=5)
    flame(d, CARD_W / 2, 300, 210, GOLD, CREAM, 0.0)
    flame(d, CARD_W / 2 - 100, 300, 130, GOLD, FLAME, -0.1)
    flame(d, CARD_W / 2 + 100, 300, 130, GOLD, FLAME, 0.1)
    centered(d, (CARD_W / 2, 350), "HOT TAKE", font("Arial Black.ttf", 76), CREAM)
    centered(d, (CARD_W / 2, 425), "AWARD", font("Arial Bold.ttf", 46), GOLD)
    return im


def wrap_title(d, text, max_w, min_size=44, max_size=88, max_lines=3):
    """Largest Arial Black size whose greedy word-wrap fits max_w in <= max_lines."""
    words = text.split()
    for size in range(max_size, min_size - 1, -4):
        f = font("Arial Black.ttf", size)
        lines, cur = [], ""
        ok = True
        for w in words:
            trial = (cur + " " + w).strip()
            if d.textlength(trial, font=f) <= max_w:
                cur = trial
            else:
                if cur == "":
                    ok = False
                    break
                lines.append(cur)
                cur = w
                if d.textlength(cur, font=f) > max_w:
                    ok = False
                    break
        if cur:
            lines.append(cur)
        if ok and len(lines) <= max_lines:
            return f, lines
    f = font("Arial Black.ttf", min_size)
    return f, words  # degenerate fallback: one word per line


def glyph_center(d, xy, text, f, fill):
    """Centre text on its actual ink box (font metrics put digits visibly low/high)."""
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text((xy[0] - (l + r) / 2, xy[1] - (t + b) / 2), text, font=f, fill=fill)


def award_face(title):
    im = Image.new("RGB", (CARD_W, CARD_H), CREAM)
    d = ImageDraw.Draw(im)
    rrect(d, (0, 0, CARD_W - 1, CARD_H - 1), 44, fill=CREAM, outline=INK, width=10)
    # header band across the top, AWARD centred in it with room above and below
    rrect(d, (26, 26, CARD_W - 27, 124), 30, fill=PLUM)
    d.rectangle((26, 90, CARD_W - 27, 124), fill=PLUM)
    glyph_center(d, (CARD_W / 2 - 40, 75), "AWARD", font("Arial Black.ttf", 52), CREAM)
    flame(d, CARD_W - 100, 112, 64, FLAME, GOLD, 0.0)
    # the title alone, centred across the full card - no points badge (Hot Take is
    # scoreless since 2026-09-30: players just hand each other awards)
    f, lines = wrap_title(d, title.upper(), CARD_W - 110)
    line_h = int(f.size * 1.12)
    block_h = line_h * len(lines)
    top = 136 + (CARD_H - 136 - 30 - block_h) / 2
    for i, ln in enumerate(lines):
        d.text((CARD_W / 2, top + i * line_h + line_h / 2), ln, font=f, fill=INK, anchor="mm")
    return im


# -------------------------------------------------------------------- upload
def sign(params):
    src = "&".join("%s=%s" % (k, params[k]) for k in sorted(params)) + SECRET
    return hashlib.sha1(src.encode()).hexdigest()


def upload(data, public_id, filename, content_type):
    ts = str(int(time.time()))
    params = {"folder": FOLDER, "invalidate": "true", "overwrite": "true",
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
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                raise
            print("   retry upload", public_id, e)
            time.sleep(2)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def png_bytes(im):
    # a `rendered` tEXt chunk makes every run byte-distinct, so a re-upload
    # with invalidate=true really purges the edge (ludio-cloudinary-assets.md)
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(int(time.time())))
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def jpg_bytes(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88, comment=str(int(time.time())).encode())
    return b.getvalue()


def load_awards():
    doc = json.load(open(CONTENT))
    awards = []
    seen = set()
    for a in doc["awards"]:
        t = a["title"].strip()
        if t.lower() in seen:
            continue
        seen.add(t.lower())
        awards.append({"title": t, "points": int(a["points"])})
    return awards


def contact_sheet(faces, path):
    cols = 9
    rows = math.ceil(len(faces) / cols)
    tw, th = 320, 200
    sheet = Image.new("RGB", (cols * tw, rows * th), (30, 30, 30))
    for i, im in enumerate(faces):
        sheet.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    awards = load_awards()
    files = {
        "banner": ("banner.png", png_bytes(banner()), "image/png"),
        "wallpaper": ("wallpaper.jpg", jpg_bytes(wallpaper()), "image/jpeg"),
        "board": ("board.jpg", jpg_bytes(board()), "image/jpeg"),
        "cardback": ("cardback.png", png_bytes(cardback()), "image/png"),
    }
    faces = []
    for i, a in enumerate(awards):
        im = award_face(a["title"])
        faces.append(im)
        alias = "award_%02d" % (i + 1)
        files[alias] = ("%s.png" % alias, png_bytes(im), "image/png")
    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
    print("wrote %d files to %s" % (len(files), os.path.relpath(ART, ROOT)))
    if args.sheet:
        contact_sheet(faces, os.path.join(ART, "_contact_sheet.jpg"))
        print("wrote contact sheet")
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    stale = 0
    for alias, (fname, data, ctype) in files.items():
        res = upload(data, alias, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, alias, ext)      # version-less
        live = fetch(res["secure_url"])                        # versioned = true origin bytes
        plain = fetch(url)
        match = hashlib.sha1(plain).hexdigest() == hashlib.sha1(live).hexdigest()
        stale += 0 if match else 1
        entry = {"url": url, "bytes": len(data),
                 "sha1_local": hashlib.sha1(data).hexdigest()[:12],
                 "sha1_versioned": hashlib.sha1(live).hexdigest()[:12],
                 "sha1_versionless": hashlib.sha1(plain).hexdigest()[:12],
                 "secure_url": res["secure_url"]}
        if alias.startswith("award_"):
            idx = int(alias.split("_")[1]) - 1
            entry["title"] = awards[idx]["title"]
            entry["points"] = awards[idx]["points"]
        out[alias] = entry
        print("%-10s -> %s  (%d B, versionless %s)" % (alias, url, len(live), "MATCH" if match else "STALE"))
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", os.path.relpath(OUT_JSON, ROOT), "| stale:", stale)


if __name__ == "__main__":
    main()
