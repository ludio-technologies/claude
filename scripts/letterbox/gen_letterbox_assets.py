#!/usr/bin/env python3
"""Generate and upload Letterbox's art: banners (1680x1200), wallpaper (1920x1080),
the central-widget board background, the two team role avatars, and the LETTER
TILES the grid is built from: 26 letters x 3 feedback colours (g = green, right
letter right place; y = yellow, in the word elsewhere; x = grey, not in the word)
plus one blank tile (the empty-cell image). All flat colour, drawn with Pillow -
no third-party imagery.

Tiles are referenced by URL from createCard.cardImage at runtime
(strings.Default.fmtTileUrl = ".../letterbox/($1).png", $1 = "g_a" | "y_a" |
"x_a" | "blank"), so there is no card deck.

Uploaded to Cloudinary under images/zee_games/letterbox/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/letterbox/letterbox_assets.json (alias -> version-less url) which
gen_letterbox.py reads.

  /usr/bin/python3 scripts/letterbox/gen_letterbox_assets.py           # generate + upload
  /usr/bin/python3 scripts/letterbox/gen_letterbox_assets.py --local   # write files only
  /usr/bin/python3 scripts/letterbox/gen_letterbox_assets.py --no-tiles  # skip the 79 tiles

(/usr/bin/python3 is the interpreter with Pillow on this machine.)
"""
import argparse
import hashlib
import io
import json
import os
import string
import sys
import time
import urllib.request
import uuid

try:
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
except ImportError:
    sys.exit("Pillow missing - run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "letterbox_art")
OUT_JSON = os.path.join(HERE, "letterbox_assets.json")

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
FOLDER = "images/zee_games/letterbox"
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

INK = (18, 18, 20)            # #121214 modal background / board
INK_DEEP = (10, 10, 12)
SLATE = (58, 58, 64)          # #3A3A40 empty tile
SLATE_EDGE = (86, 86, 96)
GREEN = (83, 141, 78)         # #538D4E right letter, right place
YELLOW = (181, 159, 59)       # #B59F3B in the word elsewhere
GREY = (86, 87, 88)           # #565758 not in the word
CREAM = (245, 243, 236)       # #F5F3EC text
RED = (216, 50, 50)           # #D83232 team red
BLUE = (78, 193, 208)         # #4EC1D0 team blue

TILE_COLOURS = {"g": GREEN, "y": YELLOW, "x": GREY}
# the keyboard's untested letters (Ankit 2026-10-05: black = not guessed yet). Hand cards only - the grid
# never shows them. NOTE Lucky Letters (prod) uses the g_* tiles: upload new tiles with --only, never all.
KEY_BLACK = (0, 0, 0)
KEY_COLOURS = dict(TILE_COLOURS, k=KEY_BLACK)
# Halloween variant (2026-10-19): right letter right place = PURPLE, in the word elsewhere = ORANGE (grey stays grey,
# so the Halloween deck set reuses the x_ tiles). New public ids hw_g_<l> / hw_y_<l>; upload with --only "hw_*".
PURPLE = (124, 77, 189)       # #7C4DBD
ORANGE = (214, 110, 22)       # #D66E16
HW_TILE_COLOURS = {"hw_g": PURPLE, "hw_y": ORANGE}
FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    box = draw.textbbox((0, 0), text, font=f)
    w = box[2] - box[0]
    h = box[3] - box[1]
    draw.text((x - w / 2 - box[0], y - h / 2 - box[1]), text, font=f, fill=fill)


def tile(letter, colour, size=400):
    """One letter tile: flat colour square, rounded, white bold letter."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(size * 0.03)
    outline = SLATE_EDGE if colour == KEY_BLACK else None      # black keys keep an edge on dark backgrounds
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=int(size * 0.08), fill=colour,
                        outline=outline, width=int(size * 0.025) if outline else 0)
    centered(d, (size / 2, size / 2), letter.upper(), font("Arial Black.ttf", int(size * 0.62)), CREAM)
    return im


def blank_tile(size=400):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = int(size * 0.03)
    d.rounded_rectangle((pad, pad, size - pad, size - pad), radius=int(size * 0.08),
                        fill=SLATE, outline=SLATE_EDGE, width=int(size * 0.025))
    return im


def paste_row(im, word, colours, x0, y0, size, gap):
    for i, (ch, c) in enumerate(zip(word, colours)):
        t = tile(ch, TILE_COLOURS[c], size) if c in TILE_COLOURS else blank_tile(size)
        im.paste(t, (x0 + i * (size + gap), y0), t)


# Ankit 2026-10-10: landscape banners solving to LUDIO (his Letterbox banner, letterbox_art/banner_source.png)
BANNER_ANSWER = "LUDIO"
BANNER_GUESSES = ["WORDS", "ALOUD", "LUDIO"]
BANNER_SOURCE = os.path.join(ART, "banner_source.png")   # Letterbox's banner, Ankit's own file, uploaded as-is


def wordle_colours(guess, answer):
    """g / y / x per letter, exactly as Wordle scores it: greens first, then yellows left to right while unmatched
    copies of that letter remain in the answer."""
    out, left = ["x"] * len(guess), []
    for i, (g, a) in enumerate(zip(guess, answer)):
        if g == a:
            out[i] = "g"
        else:
            left.append(a)
    for i, g in enumerate(guess):
        if out[i] != "g" and g in left:
            out[i] = "y"
            left.remove(g)
    return "".join(out)


assert wordle_colours("CRANE", "STICK") == "yxxxx" and wordle_colours("SHOCK", "STICK") == "gxxgg"


def banner(comp=False):
    """Letterbox (collaborative, no teams) and Betterbox (Red vs Blue) - one banner each since the split
    (Ankit 2026-10-05: Letterbox's banner still said red versus blue).
    Only Betterbox's is uploaded from here: Letterbox's live banner is BANNER_SOURCE, Ankit's own file.
    1680x1200 (7:5) for the games page's tile, which is object-fit: cover at ~1.18:1 to ~1.52:1, so
    everything that matters sits in the safe zone x 170..1510, y 90..1110; no edge frame, the
    background bleeds."""
    W, H = 1680, 1200
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 54):
        d.line([(0, y), (W, y)], fill=(28, 28, 32), width=1)
    centered(d, (W / 2, 180), "BETTERBOX" if comp else "LETTERBOX", font("Arial Black.ttf", 184), CREAM)
    centered(d, (W / 2, 302), "Five letters. Four guesses per team." if comp else "Five letters. Six guesses. Together.",
             font("Arial Bold.ttf", 50), (200, 200, 205))
    size, gap = 160, 24
    x0 = (W - (5 * size + 4 * gap)) // 2
    # a game that could really happen: every row's colours computed by Wordle's own rule against the answer
    # (Ankit 2026-10-06: the old rows showed a green O and a yellow H that STICK doesn't have)
    for r, guess in enumerate(BANNER_GUESSES):
        paste_row(im, guess, wordle_colours(guess, BANNER_ANSWER), x0, 365 + r * (size + gap), size, gap)
    py = 990
    if comp:
        team_pills(d, W, py)
        centered(d, (W / 2, py), "vs", font("Arial Bold.ttf", 52), CREAM)
    else:
        d.rounded_rectangle((W / 2 - 420, py - 55, W / 2 + 420, py + 55), radius=32, fill=GREEN)
        centered(d, (W / 2, py), "CRACK IT TOGETHER", font("Arial Black.ttf", 60), CREAM)
    return im


def team_pills(d, W, py):
    """Betterbox's RED vs BLUE pills (also redrawn over the Halloween recolour, which would shift them)."""
    d.rounded_rectangle((W / 2 - 440, py - 55, W / 2 - 55, py + 55), radius=32, fill=RED)
    centered(d, (W / 2 - 248, py), "RED", font("Arial Black.ttf", 70), CREAM)
    d.rounded_rectangle((W / 2 + 55, py - 55, W / 2 + 440, py + 55), radius=32, fill=BLUE)
    centered(d, (W / 2 + 248, py), "BLUE", font("Arial Black.ttf", 70), INK)


def wallpaper():
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), INK_DEEP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(INK[i] * (1 - t) + INK_DEEP[i] * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    # faint ghost grid of empty tiles in the corners
    ghost = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    size, gap = 96, 14
    for (x0, y0) in ((80, 80), (W - 80 - 5 * (size + gap), H - 80 - 3 * (size + gap))):
        for r in range(3):
            for c in range(5):
                x = x0 + c * (size + gap)
                y = y0 + r * (size + gap)
                gd.rounded_rectangle((x, y, x + size, y + size), radius=10, fill=(60, 60, 68, 70))
    im.paste(ghost, (0, 0), ghost)
    return im


# ---------------------------------------------------------- Halloween banner + wallpaper (2026-10-19)
FLUENT = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/"   # MIT, as Switcheroo / JitB
FLUENT_ART = {"moon": "Crescent moon/3D/crescent_moon_3d.png", "bat": "Bat/3D/bat_3d.png",
              "pumpkin": "Jack-o-lantern/3D/jack-o-lantern_3d.png", "ghost": "Ghost/3D/ghost_3d.png"}
HW_NIGHT = (24, 18, 34)


def fluent(name, size):
    import urllib.parse
    cache = os.path.join(ART, "fluent")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, name + ".png")
    if not os.path.exists(path):
        open(path, "wb").write(fetch(FLUENT + urllib.parse.quote(FLUENT_ART[name])))
    return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)


def hw_recolour(im):
    """Ankit's banner with its greens -> PURPLE and yellows -> ORANGE, anti-aliased edges included: each pixel is
    unmixed (affine, per pixel) into green, yellow, cream and the near-black board, and the green / yellow shares
    are swapped for purple / orange. Greys and text are neutral, so their green / yellow shares are ~0."""
    # 4x4 system [G Y C I; 1 1 1 1] w = [r g b 1]; only the G and Y rows of its inverse are needed
    # (no numpy in /usr/bin/python3, so a small Gauss-Jordan)
    cols = [GREEN, YELLOW, CREAM, INK]
    M = [[float(c[i]) for c in cols] for i in range(3)] + [[1.0] * 4]
    inv = [[float(i == j) for j in range(4)] for i in range(4)]
    for c in range(4):
        p = max(range(c, 4), key=lambda r: abs(M[r][c]))
        M[c], M[p], inv[c], inv[p] = M[p], M[c], inv[p], inv[c]
        f = M[c][c]
        M[c] = [v / f for v in M[c]]
        inv[c] = [v / f for v in inv[c]]
        for r in range(4):
            if r != c and M[r][c]:
                k = M[r][c]
                M[r] = [a - k * b for a, b in zip(M[r], M[c])]
                inv[r] = [a - k * b for a, b in zip(inv[r], inv[c])]
    dg = [p - g for p, g in zip(PURPLE, GREEN)]
    dy = [o - y for o, y in zip(ORANGE, YELLOW)]
    di = [n - i for n, i in zip(HW_NIGHT, INK)]
    cache = {}

    def swap(px):
        if px not in cache:
            r, g_, b = px[:3]
            wg = min(1.0, max(0.0, inv[0][0] * r + inv[0][1] * g_ + inv[0][2] * b + inv[0][3]))
            wy = min(1.0, max(0.0, inv[1][0] * r + inv[1][1] * g_ + inv[1][2] * b + inv[1][3]))
            # the near-black board itself goes night purple; ramped so grey tiles (ink share ~0.7) stay grey
            wi = inv[3][0] * r + inv[3][1] * g_ + inv[3][2] * b + inv[3][3]
            wi = min(1.0, max(0.0, (wi - 0.85) / 0.15))
            cache[px] = tuple(int(round(min(255, max(0, v + wg * a + wy * c + wi * e))))
                              for v, a, c, e in zip((r, g_, b), dg, dy, di))
        return cache[px]

    rgb = im.convert("RGB")
    out = Image.new("RGB", rgb.size)
    out.putdata([swap(px) for px in rgb.getdata()])
    return out


def hw_banner():
    """Letterbox's banner (BANNER_SOURCE, same title and rows) for the Halloween variant: the tiles, frame and
    button in the variant's purple / orange, a moon, bats and pumpkins in the empty side panels."""
    im = hw_recolour(Image.open(BANNER_SOURCE)).convert("RGBA")
    W, H = im.size                                            # 1900 x 1070, as the live banner
    for name, (cx, cy), s in (("moon", (270, 420), 190), ("bat", (205, 650), 110), ("bat", (380, 760), 80),
                              ("bat", (1560, 330), 90), ("bat", (1700, 470), 70),
                              ("pumpkin", (1630, 760), 190)):
        art = fluent(name, s)
        im.alpha_composite(art, (int(cx - s / 2), int(cy - s / 2)))
    return im.convert("RGB")


def hw_betterbox_banner():
    """Betterbox's banner (banner(comp=True)) for its Halloween variant (2026-10-21): hw_recolour turns the tiles
    purple / orange and the board night purple; RED / BLUE stay the team colours. Moon, bats and a pumpkin go in
    the side panels beside the tile rows (x 170..390 and 1290..1510 of the safe zone)."""
    im = hw_recolour(banner(comp=True)).convert("RGBA")
    team_pills(ImageDraw.Draw(im), im.size[0], 990)
    for name, (cx, cy), s in (("moon", (275, 470), 170), ("bat", (230, 680), 100), ("bat", (350, 790), 72),
                              ("bat", (1420, 450), 86), ("bat", (1330, 560), 64),
                              ("pumpkin", (1405, 760), 170)):
        art = fluent(name, s)
        im.alpha_composite(art, (int(cx - s / 2), int(cy - s / 2)))
    return im.convert("RGB")


def hw_wallpaper():
    """wallpaper() in night purples: the same gradient and ghost grids, the grid tiles faintly purple / orange."""
    W, H = 1920, 1080
    im = Image.new("RGB", (W, H), HW_NIGHT)
    d = ImageDraw.Draw(im)
    top, bottom = (30, 22, 44), (14, 10, 20)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3)))
    ghost = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    size, gap = 96, 14
    tint = {0: (124, 77, 189, 46), 1: (214, 110, 22, 40), 2: (72, 64, 88, 70)}
    for k, (x0, y0) in enumerate(((80, 80), (W - 80 - 5 * (size + gap), H - 80 - 3 * (size + gap)))):
        for r in range(3):
            for c in range(5):
                x = x0 + c * (size + gap)
                y = y0 + r * (size + gap)
                gd.rounded_rectangle((x, y, x + size, y + size), radius=10, fill=tint[(r * 5 + c + k) % 3])
    im.paste(ghost, (0, 0), ghost)
    return im


def board():
    """Central widget background: near-black with a soft frame."""
    W, H = 1400, 1400
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, W - 10, H - 10), radius=40, outline=SLATE, width=6)
    return im


def betterbox_board():
    """Betterbox's 4 x 10 board (Ankit 2026-10-05): the left half dark red (Red's guesses), the right half dark
    blue (Blue's), a soft frame and a thin divider."""
    W, H = 2000, 800
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W // 2, H), fill=(92, 22, 26))         # dark red
    d.rectangle((W // 2, 0, W, H), fill=(18, 44, 82))         # dark blue
    d.line([(W // 2, 0), (W // 2, H)], fill=INK, width=8)
    d.rounded_rectangle((8, 8, W - 8, H - 8), radius=36, outline=SLATE, width=6)
    return im


def avatar(color, letter, text_color):
    W = H = 400
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 6, W - 6, H - 6), fill=color)
    t = tile(letter, INK, 220)
    im.paste(t, (90, 90), t)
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
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def png_bytes(im):
    b = io.BytesIO()
    # a tEXt chunk with the render time perturbs the bytes so a re-upload is never
    # de-duplicated by Cloudinary (see ludio-cloudinary-assets)
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(int(time.time())))
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def jpg_bytes(im):
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--no-tiles", action="store_true")
    ap.add_argument("--only", default="", help="comma list of aliases, or a prefix ending in * (k_*)")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    files["banner"] = ("banner.png", open(BANNER_SOURCE, "rb").read(), "image/png")
    files["betterbox_banner"] = ("betterbox_banner.png", png_bytes(banner(comp=True)), "image/png")
    files["wallpaper"] = ("wallpaper.jpg", jpg_bytes(wallpaper()), "image/jpeg")
    files["hw_banner"] = ("hw_banner.png", png_bytes(hw_banner()), "image/png")
    files["hw_wallpaper"] = ("hw_wallpaper.jpg", jpg_bytes(hw_wallpaper()), "image/jpeg")
    files["hw_betterbox_banner"] = ("hw_betterbox_banner.png", png_bytes(hw_betterbox_banner()), "image/png")
    files["board"] = ("board.jpg", jpg_bytes(board()), "image/jpeg")
    files["betterbox_board"] = ("betterbox_board.jpg", jpg_bytes(betterbox_board()), "image/jpeg")
    files["red_avatar"] = ("red_avatar.png", png_bytes(avatar(RED, "R", CREAM)), "image/png")
    files["blue_avatar"] = ("blue_avatar.png", png_bytes(avatar(BLUE, "B", INK)), "image/png")
    if not args.no_tiles:
        files["blank"] = ("blank.png", png_bytes(blank_tile()), "image/png")
        for code, colour in KEY_COLOURS.items():
            for ch in string.ascii_lowercase:
                alias = "%s_%s" % (code, ch)
                files[alias] = (alias + ".png", png_bytes(tile(ch, colour)), "image/png")
        for code, colour in HW_TILE_COLOURS.items():
            for ch in string.ascii_lowercase:
                alias = "%s_%s" % (code, ch)
                files[alias] = (alias + ".png", png_bytes(tile(ch, colour)), "image/png")
    if args.only:
        wanted = [w for w in args.only.split(",") if w]
        files = {k: v for k, v in files.items()
                 if k in wanted or any(w.endswith("*") and k.startswith(w[:-1]) for w in wanted)}

    # contact sheet of the tiles so a human can eyeball them
    sheet = Image.new("RGB", (26 * 100, 5 * 100), INK)
    for r, code in enumerate(["g", "y", "x", "k"]):
        for c, ch in enumerate(string.ascii_lowercase):
            t = tile(ch, KEY_COLOURS[code], 96)
            sheet.paste(t, (c * 100 + 2, r * 100 + 2), t)
    bt = blank_tile(96)
    sheet.paste(bt, (2, 402), bt)
    sheet.save(os.path.join(ART, "contact_sheet.png"))
    # Halloween tiles as the board shows them: purple / orange / grey, and two example rows
    hw = Image.new("RGB", (26 * 100, 6 * 100), INK)
    for r, colour in enumerate([PURPLE, ORANGE, GREY]):
        for c, ch in enumerate(string.ascii_lowercase):
            t = tile(ch, colour, 96)
            hw.paste(t, (c * 100 + 2, r * 100 + 2), t)
    hw_map = {"g": PURPLE, "y": ORANGE, "x": GREY}
    for r, guess in enumerate(BANNER_GUESSES):
        for i, (ch, code) in enumerate(zip(guess, wordle_colours(guess, BANNER_ANSWER))):
            t = tile(ch, hw_map[code], 96)
            hw.paste(t, (i * 100 + 2 + (r % 2) * 1300 - (r // 2) * 0, 302 + 100 * (r // 2) + 100), t)
    hw.save(os.path.join(ART, "contact_sheet_halloween.png"))

    for alias, (fname, data, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
    print("wrote %d files to %s" % (len(files), os.path.relpath(ART)))
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    bad = []
    for alias, (fname, data, ctype) in files.items():
        res = upload(data, alias, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, FOLDER, alias, ext)      # version-less
        live = fetch(url)                                      # what the version-less URL serves now
        origin = fetch(res["secure_url"])                      # versioned = true origin bytes
        ok = hashlib.sha1(live).hexdigest() == hashlib.sha1(origin).hexdigest()
        if not ok:
            bad.append(alias)
        out[alias] = {"url": url, "bytes": len(data),
                      "sha1_upload": hashlib.sha1(data).hexdigest()[:12],
                      "sha1_live": hashlib.sha1(live).hexdigest()[:12],
                      "sha1_origin": hashlib.sha1(origin).hexdigest()[:12],
                      "secure_url": res["secure_url"]}
        print("%-12s -> %s  (%s, live==origin: %s)" % (alias, url, res.get("format"), ok))
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON, "| stale live copies:", bad or "none")


if __name__ == "__main__":
    main()
