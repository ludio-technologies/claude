#!/usr/bin/env python3
"""Fetch, convert and upload Photocopy's celebration animation (Ankit 2026-10-15).

  favorite   "Party Popper" from LottieFiles (free animation)
             https://lottiefiles.com/free-animation/party-popper-d5EaOntzTn
             played by animateBox on the camera of whoever drew a favorite album's original

The .lottie download is a zip: the animation JSON is taken out of it (any .json except
manifest.json), embedded images are inlined as data URIs, and the result is uploaded as a
Cloudinary RAW file at animations/photocopy/<alias>.json with invalidate=true, then verified by
hashing the version-less URL and checking it parses as a Lottie (layers / fr / v).

  python3 scripts/photocopy/gen_photocopy_media.py
"""
import base64
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "media_out")
CLOUD = "liars-club"
FOLDER = "animations/photocopy"
UA = {"User-Agent": "curl/8.4.0"}   # urllib's default UA gets a 403 from the LottieFiles CDN

ANIMATIONS = {
    "favorite": "https://assets-v2.lottiefiles.com/a/e1539adc-1166-11ee-accb-df96032efdb9/s4stJoe3Hn.lottie",
}


def _cloudinary_creds():
    """Cloudinary API key + secret: $CLOUDINARY_API_KEY / $CLOUDINARY_API_SECRET, else
    ~/.config/cloudinary/credentials.json ({"api_key": ..., "api_secret": ...}). Never commit them."""
    key, secret = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if key and secret:
        return key, secret
    with open(os.path.expanduser("~/.config/cloudinary/credentials.json")) as f:
        c = json.load(f)
    return c["api_key"], c["api_secret"]


def lottie_json(dot_lottie):
    z = zipfile.ZipFile(io.BytesIO(dot_lottie))
    names = [n for n in z.namelist() if n.endswith(".json") and not n.endswith("manifest.json")]
    assert names, z.namelist()
    anim = json.loads(z.read(names[0]))
    images = {os.path.basename(n): n for n in z.namelist() if "/images/" in "/" + n or n.startswith("i/")}
    for asset in anim.get("assets", []):
        p = asset.get("p")
        if p and not str(p).startswith("data:") and p in images:
            ext = p.rsplit(".", 1)[-1].lower()
            mime = "image/png" if ext == "png" else "image/jpeg" if ext in ("jpg", "jpeg") else "image/" + ext
            asset["p"] = "data:%s;base64,%s" % (mime, base64.b64encode(z.read(images[p])).decode())
            asset["u"] = ""
            asset["e"] = 1
    assert "layers" in anim and "fr" in anim and "v" in anim, "not a Lottie"
    return anim


def upload_raw(path, public_id):
    api_key, api_secret = _cloudinary_creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"folder={FOLDER}&invalidate=true&overwrite=true&public_id={public_id}"
                       f"&timestamp={ts}{api_secret}".encode()).hexdigest()
    b = "----CloudinaryBoundary12345"
    parts = []
    for n, v in [("api_key", api_key), ("timestamp", ts), ("folder", FOLDER), ("public_id", public_id),
                 ("overwrite", "true"), ("invalidate", "true"), ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(), f'Content-Disposition: form-data; name="{n}"\r\n\r\n'.encode(),
                  f"{v}\r\n".encode()]
    parts += [f"--{b}\r\n".encode(),
              f'Content-Disposition: form-data; name="file"; filename="{public_id}"\r\n'.encode(),
              b"Content-Type: application/json\r\n\r\n", open(path, "rb").read(), b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.cloudinary.com/v1_1/{CLOUD}/raw/upload",
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def main():
    os.makedirs(WORK, exist_ok=True)
    for alias, src in ANIMATIONS.items():
        dot = urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=60).read()
        anim = lottie_json(dot)
        path = os.path.join(WORK, alias + ".json")
        json.dump(anim, open(path, "w"), separators=(",", ":"))
        public_id = alias + ".json"
        upload_raw(path, public_id)
        url = f"https://res.cloudinary.com/{CLOUD}/raw/upload/{FOLDER}/{public_id}"
        local = hashlib.sha1(open(path, "rb").read()).hexdigest()
        live = None
        for _ in range(12):
            time.sleep(5)   # a brand-new raw file 404s on the CDN for a few seconds
            try:
                body = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                                              timeout=60).read()
            except urllib.error.HTTPError:
                continue
            live = hashlib.sha1(body).hexdigest()
            if live == local:
                break
        print(("OK  " if live == local else "DIFF"), alias, f"{anim['fr']}fps",
              f"{(anim['op'] - anim['ip']) / anim['fr']:.1f}s", f"{anim['w']}x{anim['h']}", url)


if __name__ == "__main__":
    main()
