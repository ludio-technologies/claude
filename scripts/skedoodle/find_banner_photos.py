"""Search Openverse (CC0, StockSnap + rawpixel) for Skedoodle banner photos and build a contact sheet.

Usage: python3 find_banner_photos.py OUTDIR word [word ...]
Writes OUTDIR/candidates.json and OUTDIR/sheet_<n>.jpg (numbered thumbnails).
"""
import io, json, os, sys, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

UA = {"User-Agent": "ludio-banner-search/1.0"}
BAD = ("png", "sticker", "clipart", "illustration", "vector", "icon", "pattern", "mockup", "psd")


def get(url, raw=False):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
    return r if raw else json.loads(r)


def main(outdir, words):
    os.makedirs(outdir, exist_ok=True)
    seen, cands = set(), []
    for w in words:
        q = urllib.parse.quote(w)
        data = get(f"https://api.openverse.org/v1/images/?q={q}&license=cc0&source=stocksnap,rawpixel&page_size=20")
        for r in data.get("results", []):
            t = (r.get("title") or "").lower()
            if r["id"] in seen or any(b in t for b in BAD):
                continue
            if (r.get("width") or 0) < 1200:
                continue
            seen.add(r["id"])
            cands.append({"n": len(cands), "q": w, "id": r["id"], "title": r.get("title"), "source": r.get("source"),
                          "url": r.get("url"), "thumb": r.get("thumbnail"), "w": r.get("width"), "h": r.get("height"),
                          "landing": r.get("foreign_landing_url"), "creator": r.get("creator")})
    json.dump(cands, open(os.path.join(outdir, "candidates.json"), "w"), indent=1)
    # contact sheets of 24, 6 across
    font = ImageFont.load_default()
    for s in range(0, len(cands), 24):
        chunk = cands[s:s + 24]
        sheet = Image.new("RGB", (6 * 260, ((len(chunk) + 5) // 6) * 200), "white")
        for i, c in enumerate(chunk):
            try:
                im = Image.open(io.BytesIO(get(c["thumb"], raw=True))).convert("RGB")
                im.thumbnail((256, 176))
            except Exception:
                continue
            x, y = (i % 6) * 260, (i // 6) * 200
            sheet.paste(im, (x + 2, y + 2))
            ImageDraw.Draw(sheet).text((x + 4, y + 180), f"#{c['n']} {c['source'][:4]} {c['w']}x{c['h']}", fill="black", font=font)
        sheet.save(os.path.join(outdir, f"sheet_{s // 24}.jpg"), quality=85)
    print(len(cands), "candidates")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
