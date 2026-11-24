"""Re-cut the Piranha Halloween cardbacks as portrait card shapes (0.77) centred on their subject, re-upload."""
import io, json, os, sys, urllib.parse, urllib.request
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload import upload  # noqa: E402
D = os.path.dirname(os.path.abspath(__file__))
meta = json.load(open(f"{D}/cand/pir_backs.json"))
UA = {"User-Agent": "LudioArtSearch/1.0 (ankit@ludio.gg)"}
# index, public id, subject centre as a fraction of the original width
for idx, name, cx in (("18", "hw_deck_cardback", 0.31), ("21", "hw_discard_cardback", 0.5)):
    url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(meta[idx]["title"].split(":", 1)[1]) + "?width=2400"
    im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read())).convert("RGB")
    w, h = im.size
    nw = int(h * 0.77)
    x0 = max(0, min(w - nw, int(cx * w) - nw // 2))
    im = im.crop((x0, 0, x0 + nw, h)).resize((1232, 1600), Image.LANCZOS)
    path = f"{D}/pir/{name}.jpg"
    im.save(path, quality=90)
    u, _ = upload("image", "images/piranha", name, path)
    print(name, im.size, u)
