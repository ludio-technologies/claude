"""Skedoodle banner: a CC0 StockSnap photo + the title, 1680x1200 (7:5).

Spec (feedback-new-game-standard-kit): every title letter inside the safe zone
x 170..1510, y 90..1110; no frame on the canvas edge; the photo bleeds.

  /usr/bin/python3 make_banner.py OUTDIR [candidate numbers...]   # renders OUTDIR/banner_<n>.png
  /usr/bin/python3 make_banner.py OUTDIR --upload N              # uploads banner_<N>.png -> images/skedoodle/banner

Candidates come from find_banner_photos.py (OUTDIR/candidates.json). Photo layouts below
say where the empty area is, so the title sits on it.
"""
import io, json, os, sys, urllib.request
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1680, 1200
SAFE = (170, 90, 1510, 1110)
TITLE = "Skedoodle"
FONT = ("/System/Library/Fonts/MarkerFelt.ttc", 1)   # Marker Felt Wide
UA = {"User-Agent": "ludio-banner/1.0"}

# n -> (crop focus y 0..1, title centre y in px, text fill, outline)
LAYOUTS = {
    80: (0.55, 330, "#2B1B5C", "#FFFFFF"),   # pencils along the bottom of plain yellow
    98: (0.50, 600, "#FFFFFF", "#2B1B5C"),   # rainbow markers fanned on yellow
    84: (0.50, 600, "#FFFFFF", "#2B1B5C"),   # crayon close-up
    72: (0.40, 380, "#2B1B5C", "#FFFFFF"),   # pencils along the bottom of plain white
}


def cover(im, focus_y):
    """Scale to cover W x H, crop horizontally centred and vertically at focus_y."""
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = (im.width - W) // 2
    y = round((im.height - H) * focus_y)
    return im.crop((x, y, x + W, y + H))


def title_font(max_w):
    size = 330
    while size > 60:
        f = ImageFont.truetype(FONT[0], size, index=FONT[1])
        l, t, r, b = f.getbbox(TITLE)
        if r - l <= max_w:
            return f
        size -= 6
    return f


def render(photo, n):
    focus, cy, fill, outline = LAYOUTS[n]
    im = cover(photo.convert("RGB"), focus)
    f = title_font((SAFE[2] - SAFE[0]) - 60)
    l, t, r, b = f.getbbox(TITLE)
    tw, th = r - l, b - t
    x = (W - tw) // 2 - l
    y = cy - th // 2 - t
    # soft shadow, then a thick outline, then the fill
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x + 10, y + 14), TITLE, font=f, fill=(0, 0, 0, 120))
    im = Image.alpha_composite(im.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.text((x, y), TITLE, font=f, fill=fill, stroke_width=14, stroke_fill=outline)
    box = (x + l, y + t, x + r, y + b)
    assert SAFE[0] <= box[0] and box[2] <= SAFE[2] and SAFE[1] <= box[1] and box[3] <= SAFE[3], ("outside safe zone", box)
    return im.convert("RGB")


def main():
    outdir = sys.argv[1]
    cands = {c["n"]: c for c in json.load(open(os.path.join(outdir, "candidates.json")))}
    if sys.argv[2] == "--upload":
        n = int(sys.argv[3])
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "trivia"))
        import cloudinary_upload as cu
        res = cu.post("image", os.path.join(outdir, f"banner_{n}.png"), "images/skedoodle/banner")
        print(res["secure_url"], res["width"], res["height"], "| source:", cands[n]["landing"], "|", cands[n]["creator"])
        return
    for n in map(int, sys.argv[2:]):
        c = cands[n]
        assert c["source"] == "stocksnap", "prefer StockSnap (rawpixel downloads carry a watermark)"
        raw = urllib.request.urlopen(urllib.request.Request(c["url"], headers=UA), timeout=120).read()
        photo = Image.open(io.BytesIO(raw))
        out = os.path.join(outdir, f"banner_{n}.png")
        render(photo, n).save(out, optimize=True)
        print(out, photo.size, c["landing"])


if __name__ == "__main__":
    main()
