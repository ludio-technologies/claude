"""Skedoodle wallpaper: a CC0 StockSnap photo cropped to 1600x900 (the house wallpaper size, cf. Frantic).

  /usr/bin/python3 make_wallpaper.py OUTDIR N [N ...]     # renders OUTDIR/wallpaper_<n>.jpg
  /usr/bin/python3 make_wallpaper.py OUTDIR --upload N    # uploads it -> images/skedoodle/wallpaper

Candidates come from find_banner_photos.py (OUTDIR/candidates.json).
"""
import io, json, os, sys, urllib.request
from PIL import Image, ImageEnhance

W, H = 1600, 900
UA = {"User-Agent": "ludio-wallpaper/1.0"}
FOCUS_Y = {2: 0.5, 47: 0.5, 33: 0.5}


def main():
    outdir = sys.argv[1]
    cands = {c["n"]: c for c in json.load(open(os.path.join(outdir, "candidates.json")))}
    if sys.argv[2] == "--upload":
        n = int(sys.argv[3])
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "trivia"))
        import cloudinary_upload as cu
        res = cu.post("image", os.path.join(outdir, f"wallpaper_{n}.png"), "images/skedoodle/wallpaper")
        print(res["secure_url"], res["width"], res["height"], "| source:", cands[n]["landing"])
        return
    for n in map(int, sys.argv[2:]):
        c = cands[n]
        assert c["source"] == "stocksnap"
        im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(c["url"], headers=UA), timeout=120).read())).convert("RGB")
        s = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x, y = (im.width - W) // 2, round((im.height - H) * FOCUS_Y.get(n, 0.5))
        im = im.crop((x, y, x + W, y + H))
        im = ImageEnhance.Color(im).enhance(0.9)   # calm it a touch: it sits behind every camera
        out = os.path.join(outdir, f"wallpaper_{n}.png")
        im.save(out, optimize=True)
        print(out, c["landing"])


if __name__ == "__main__":
    main()
