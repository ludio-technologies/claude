"""Download picked .lottie files, extract the animation JSON (inlining images), check it, upload as Cloudinary raw
animations/<game>/<alias>.json, and verify the hosted bytes. Writes lot/hosted.json {game/alias: url}."""
import base64, io, json, os, re, sys, urllib.request, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload import upload  # noqa: E402
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lot")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/126.0"
H = json.load(open(f"{D}/harvest.json"))
PICKS = [  # game, alias, keyword, index
    ("sketch_off", "hw_celebrate", "happy-halloween", 3),
    ("piranha", "hw_happy", "trick-or-treat", 3),
    ("piranha", "hw_sad", "ghost", 3),
    ("piranha", "hw_winning", "witch", 3),
    ("pitfall", "hw_spymaster", "crystal-ball", 0),
    ("pitfall", "hw_clue", "ghost", 9),
]
hosted_path = f"{D}/hosted.json"
hosted = json.load(open(hosted_path)) if os.path.exists(hosted_path) else {}
for game, alias, kw, i in PICKS:
    row = H[kw][i]
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(row["lottie"], headers={"User-Agent": UA}),
                                                          timeout=60).read()))
    names = [n for n in z.namelist() if n.endswith(".json") and not n.endswith("manifest.json")]
    anim = json.loads(z.read(names[0]))
    imgs = {n.split("/")[-1]: z.read(n) for n in z.namelist() if "/i/" in n or n.startswith("images/") or "/images/" in n}
    for a in anim.get("assets", []):
        if a.get("p") and not str(a["p"]).startswith("data:"):
            b = imgs.get(a["p"])
            if b is None:
                raise SystemExit(f"{alias}: missing image {a['p']}")
            mime = "image/png" if a["p"].endswith("png") else "image/jpeg"
            a["u"], a["p"], a["e"] = "", f"data:{mime};base64," + base64.b64encode(b).decode(), 1
    assert anim.get("layers") and anim.get("fr") and "v" in anim, alias
    secs = (anim["op"] - anim["ip"]) / anim["fr"]
    path = f"{D}/{game}_{alias}.json"
    json.dump(anim, open(path, "w"), separators=(",", ":"))
    url, _ = upload("raw", f"animations/{game}", alias + ".json", path)
    back = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()
    ok = json.loads(back).get("layers") is not None
    hosted[f"{game}/{alias}"] = url
    print(f"{game}/{alias}: {row['slug']} | {anim.get('w')}x{anim.get('h')} {secs:.1f}s {len(back)//1024}KB | {url} | ok={ok}")
json.dump(hosted, open(hosted_path, "w"), indent=1)
