#!/usr/bin/env python3
"""Generate and upload Going Once's art. Flat colour, drawn with Pillow — no
third-party imagery.

  banner.png     1080x1080  storefront / welcome banner (gavel + framed canvas)
  wallpaper.jpg  1920x1080  call background (gallery wall of empty frames)
  frame.png      960x640    a gilt frame with a WHITE canvas — every lot image is
                            this frame with the whiteboard capture overlaid on the
                            canvas (l_drawings:<id>/c_fit,w_800,h_480/g_center),
                            so transparent-background captures read as paintings
  blank.png      800x480    the "no artwork" fallback used when a capture is
                            missing (disconnected artist). Uploaded to the engine's
                            own `drawings/` folder so its URL has the same shape as
                            a real whiteboard capture (Merch / Stitch Up pattern).

Uploads go to Cloudinary images/zee_games/going_once/ with the signed upload +
invalidate=true (memory: ludio-cloudinary-assets). Writes
scripts/going_once/going_once_assets.json, which gen_going_once.py reads (it also
carries the frame geometry so the URL template and the art never drift apart).

  /usr/bin/python3 scripts/going_once/gen_going_once_images.py           # generate + upload
  /usr/bin/python3 scripts/going_once/gen_going_once_images.py --local   # write files only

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
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow missing — run with /usr/bin/python3")

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "going_once_art")
OUT_JSON = os.path.join(HERE, "going_once_assets.json")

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
FOLDER = "images/zee_games/going_once"
DRAWINGS_FOLDER = "drawings"            # the engine's whiteboard-capture folder
BASE = "https://res.cloudinary.com/%s/image/upload" % CLOUD

# ---------------------------------------------------------------- geometry
CAP_W, CAP_H = 800, 480                  # landscape whiteboard capture (5:3)
FRAME_W, FRAME_H = 960, 640              # frame.png
CANVAS_W, CANVAS_H = 800, 480            # white canvas inside the frame (centred)

# ---------------------------------------------------------------- palette
CREAM = (251, 243, 228)      # #FBF3E4 modal background
PLUM = (59, 31, 43)          # #3B1F2B text
GOLD = (201, 162, 39)        # #C9A227 border / accent
GOLD_DARK = (150, 115, 20)
GOLD_LIGHT = (235, 205, 110)
BURGUNDY = (110, 30, 45)
WALL = (232, 220, 205)
WALL_DARK = (214, 198, 178)
WHITE = (255, 255, 255)
WOOD = (120, 72, 40)
WOOD_DARK = (85, 48, 25)
GREY = (160, 160, 160)

FONT_DIR = "/System/Library/Fonts/Supplemental"


def font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def centered(draw, xy, text, f, fill):
    x, y = xy
    w = draw.textlength(text, font=f)
    draw.text((x - w / 2, y), text, font=f, fill=fill)


def gilt_frame(d, box, width, inner_fill=WHITE):
    """A gilt picture frame: outer dark gold, mid bright gold, inner dark gold, canvas."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=GOLD_DARK)
    d.rectangle((x0 + width * 0.18, y0 + width * 0.18, x1 - width * 0.18, y1 - width * 0.18), fill=GOLD)
    d.rectangle((x0 + width * 0.55, y0 + width * 0.55, x1 - width * 0.55, y1 - width * 0.55), fill=GOLD_LIGHT)
    d.rectangle((x0 + width * 0.8, y0 + width * 0.8, x1 - width * 0.8, y1 - width * 0.8), fill=GOLD_DARK)
    if inner_fill is not None:
        d.rectangle((x0 + width, y0 + width, x1 - width, y1 - width), fill=inner_fill)


def gavel(d, cx, cy, s, angle_deg=-35):
    """A judge's gavel centred on (cx, cy), head width ~s."""
    a = math.radians(angle_deg)

    def rot(x, y):
        return (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))

    # handle: runs along the local x axis, away from the head
    hw = s * 0.07
    handle = [rot(0, -hw), rot(s * 1.05, -hw), rot(s * 1.05, hw), rot(0, hw)]
    d.polygon(handle, fill=WOOD, outline=WOOD_DARK)
    d.line(handle + [handle[0]], fill=WOOD_DARK, width=max(3, int(s * 0.02)), joint="curve")
    # head: a block PERPENDICULAR to the handle (long axis = local y)
    hx = s * 0.16          # half thickness along the handle
    hy = s * 0.34          # half length across it
    head = [rot(-hx, -hy), rot(hx, -hy), rot(hx, hy), rot(-hx, hy)]
    d.polygon(head, fill=WOOD, outline=WOOD_DARK)
    d.line(head + [head[0]], fill=WOOD_DARK, width=max(3, int(s * 0.03)), joint="curve")
    # gold bands near each end of the head
    for t in (-0.68, 0.68):
        y0, y1 = t * hy - s * 0.045, t * hy + s * 0.045
        band = [rot(-hx, y0), rot(hx, y0), rot(hx, y1), rot(-hx, y1)]
        d.polygon(band, fill=GOLD, outline=GOLD_DARK)


def banner():
    S = 1080
    im = Image.new("RGB", (S, S), CREAM)
    d = ImageDraw.Draw(im)
    # wall panelling stripes
    for y in range(0, S, 90):
        d.line([(0, y), (S, y)], fill=(243, 232, 212), width=3)
    d.rounded_rectangle((26, 26, S - 26, S - 26), radius=54, outline=GOLD, width=12)
    centered(d, (S / 2, 46), "GOING ONCE", font("Arial Black.ttf", 132), PLUM)
    # framed canvas with a scribble "masterpiece"
    fx0, fy0, fx1, fy1 = 150, 250, 930, 770
    gilt_frame(d, (fx0, fy0, fx1, fy1), 42)
    # the painting: a lopsided sun over three hills and a stick figure with a monocle
    d.ellipse((640, 330, 760, 450), fill=(255, 205, 90), outline=PLUM, width=6)
    d.polygon([(200, 700), (420, 520), (640, 700)], fill=(120, 170, 110), outline=PLUM)
    d.polygon([(460, 700), (700, 560), (900, 700)], fill=(95, 150, 95), outline=PLUM)
    d.line([(200, 700), (420, 520), (640, 700)], fill=PLUM, width=6, joint="curve")
    d.line([(460, 700), (700, 560), (900, 700)], fill=PLUM, width=6, joint="curve")
    d.ellipse((300, 380, 380, 460), outline=PLUM, width=7)               # head
    d.line([(340, 460), (340, 600)], fill=PLUM, width=7)                # body
    d.line([(340, 500), (280, 560)], fill=PLUM, width=7)
    d.line([(340, 500), (400, 560)], fill=PLUM, width=7)
    d.line([(340, 600), (300, 690)], fill=PLUM, width=7)
    d.line([(340, 600), (380, 690)], fill=PLUM, width=7)
    d.ellipse((350, 405, 378, 433), outline=PLUM, width=5)               # monocle
    d.line([(378, 433), (400, 480)], fill=PLUM, width=3)
    # "SOLD" tag
    d.rounded_rectangle((690, 640, 900, 730), radius=14, fill=BURGUNDY, outline=PLUM, width=4)
    centered(d, (795, 652), "SOLD", font("Arial Black.ttf", 60), CREAM)
    # gavel in front, bottom-left
    gavel(d, 170, 900, 240, angle_deg=-35)
    centered(d, (S / 2, S - 122), "draw it, tip it, bid it, regret it",
             font("Arial Bold.ttf", 40), PLUM)
    return im


def wallpaper():
    W_, H_ = 1920, 1080
    im = Image.new("RGB", (W_, H_), WALL)
    d = ImageDraw.Draw(im)
    for y in range(H_):
        t = y / H_
        c = tuple(int(WALL[i] * (1 - t) + WALL_DARK[i] * t) for i in range(3))
        d.line([(0, y), (W_, y)], fill=c)
    # dado rail + skirting
    d.rectangle((0, 840, W_, 856), fill=(196, 178, 156))
    d.rectangle((0, 856, W_, H_), fill=(206, 190, 168))
    for x in range(0, W_, 160):
        d.line([(x, 856), (x, H_)], fill=(198, 182, 160), width=2)
    # a gallery row of empty gilt frames, faded
    ghost = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    gd = ImageDraw.Draw(ghost)
    frames = [(80, 200, 520, 560), (620, 260, 940, 520), (1040, 180, 1500, 560), (1600, 280, 1880, 520)]
    for (x0, y0, x1, y1) in frames:
        # hanging wire
        gd.line([((x0 + x1) // 2, 60), ((x0 + x1) // 2, y0)], fill=(150, 130, 100, 255), width=3)
        gilt_frame(gd, (x0, y0, x1, y1), 26, inner_fill=(245, 240, 232))
    alpha = ghost.getchannel("A").point(lambda a: int(a * 0.55))
    ghost.putalpha(alpha)
    im.paste(ghost, (0, 0), ghost)
    return im


def frame():
    """The gilt frame every lot is shown in; the canvas is pure white."""
    im = Image.new("RGB", (FRAME_W, FRAME_H), CREAM)
    d = ImageDraw.Draw(im)
    bw = (FRAME_W - CANVAS_W) // 2       # 80
    gilt_frame(d, (0, 0, FRAME_W - 1, FRAME_H - 1), bw, inner_fill=WHITE)
    # corner ornaments
    for (cx, cy) in ((bw // 2, bw // 2), (FRAME_W - bw // 2, bw // 2),
                     (bw // 2, FRAME_H - bw // 2), (FRAME_W - bw // 2, FRAME_H - bw // 2)):
        d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=GOLD_LIGHT, outline=GOLD_DARK, width=3)
        d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=GOLD_DARK)
    return im


def blank():
    """Fallback 'artwork' for a missing capture: transparent, with a faint doodle."""
    im = Image.new("RGBA", (CAP_W, CAP_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((250, 90, 550, 300), outline=(160, 160, 160, 255), width=10)
    d.line([(250, 300), (550, 90)], fill=(160, 160, 160, 255), width=8)
    d.line([(250, 90), (550, 300)], fill=(160, 160, 160, 255), width=8)
    centered(d, (400, 330), "(the artist never showed up)", font("Arial Bold.ttf", 36), (160, 160, 160, 255))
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
    # a 'rendered' text chunk makes every run byte-different so re-uploads
    # really replace the stored asset (Cloudinary de-duplicates identical bytes)
    from PIL import PngImagePlugin
    meta = PngImagePlugin.PngInfo()
    meta.add_text("rendered", str(time.time()))
    im.save(b, "PNG", optimize=True, pnginfo=meta)
    return b.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(ART, exist_ok=True)

    files = {}
    files["banner"] = ("banner.png", png_bytes(banner()), "image/png", FOLDER)
    b = io.BytesIO()
    wallpaper().save(b, "JPEG", quality=88)
    files["wallpaper"] = ("wallpaper.jpg", b.getvalue(), "image/jpeg", FOLDER)
    files["frame"] = ("frame.png", png_bytes(frame()), "image/png", FOLDER)
    files["blank"] = ("going_once_blank.png", png_bytes(blank()), "image/png", DRAWINGS_FOLDER)

    for alias, (fname, data, _, _) in files.items():
        open(os.path.join(ART, fname), "wb").write(data)
        print("wrote %-22s %7d B" % (fname, len(data)))
    # contact sheet for a quick look
    sheet = Image.new("RGB", (1920, 1400), (40, 40, 40))
    sheet.paste(banner().resize((640, 640)), (20, 20))
    sheet.paste(wallpaper().resize((1200, 675)), (700, 20))
    fr = frame()
    sheet.paste(fr, (20, 700))
    bl = blank()
    fr2 = frame().convert("RGBA")
    fr2.paste(bl, ((FRAME_W - CAP_W) // 2, (FRAME_H - CAP_H) // 2), bl)
    sheet.paste(fr2.convert("RGB"), (1000, 700))
    sheet.save(os.path.join(ART, "contact_sheet.png"))
    if args.local:
        return

    out = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    for alias, (fname, data, ctype, folder) in files.items():
        public_id = os.path.splitext(fname)[0]
        res = upload(data, folder, public_id, fname, ctype)
        ext = os.path.splitext(fname)[1]
        url = "%s/%s/%s%s" % (BASE, folder, public_id, ext)      # version-less
        live = fetch(res["secure_url"])                            # versioned = true origin bytes
        out[alias] = {"url": url, "bytes": len(data), "sha1": hashlib.sha1(live).hexdigest()[:12],
                      "secure_url": res["secure_url"], "public_id": res["public_id"],
                      "width": res.get("width"), "height": res.get("height")}
        ok = hashlib.sha1(live).hexdigest() == hashlib.sha1(data).hexdigest()
        print("%-10s -> %s  (%s %sx%s, live bytes %s)" % (
            alias, url, res.get("format"), res.get("width"), res.get("height"),
            "match" if ok else "DIFFER"))
    out["_geometry"] = {
        "cap_w": CAP_W, "cap_h": CAP_H,
        "frame_w": FRAME_W, "frame_h": FRAME_H,
        "canvas_w": CANVAS_W, "canvas_h": CANVAS_H,
    }
    json.dump(out, open(OUT_JSON, "w"), indent=1)
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
