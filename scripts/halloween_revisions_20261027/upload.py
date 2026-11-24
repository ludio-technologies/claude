"""Signed Cloudinary upload with overwrite+invalidate. usage: upload.py <resource image|video|raw> <folder> <public_id> <file>
Prints the version-less URL and checks its bytes hash against the local file (retrying while the edge catches up)."""
import hashlib, json, os, sys, time, urllib.request


def creds():
    if os.environ.get("CLOUDINARY_API_KEY"):
        return os.environ["CLOUDINARY_API_KEY"], os.environ["CLOUDINARY_API_SECRET"]
    c = json.load(open(os.path.expanduser("~/.config/cloudinary/credentials.json")))
    return c["api_key"], c["api_secret"]


def upload(resource, folder, public_id, path):
    key, secret = creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"folder={folder}&invalidate=true&overwrite=true&public_id={public_id}&timestamp={ts}{secret}"
                       .encode()).hexdigest()
    b = "----LudioBoundary7781"
    parts = []
    for n, v in [("api_key", key), ("timestamp", ts), ("folder", folder), ("public_id", public_id),
                 ("overwrite", "true"), ("invalidate", "true"), ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(), f'Content-Disposition: form-data; name="{n}"\r\n\r\n'.encode(), f"{v}\r\n".encode()]
    fn = os.path.basename(path)
    parts += [f"--{b}\r\n".encode(), f'Content-Disposition: form-data; name="file"; filename="{fn}"\r\n'.encode(),
              b"Content-Type: application/octet-stream\r\n\r\n", open(path, "rb").read(), b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.cloudinary.com/v1_1/liars-club/{resource}/upload", data=b"".join(parts),
                                 method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    r = json.loads(urllib.request.urlopen(req, timeout=180).read())
    import re
    return re.sub(r"/v\d+/", "/", r["secure_url"]), r["secure_url"]


if __name__ == "__main__":
    resource, folder, pid, path = sys.argv[1:5]
    url, versioned = upload(resource, folder, pid, path)
    want = hashlib.sha256(open(path, "rb").read()).hexdigest()
    ok = False
    for _ in range(8):
        got = hashlib.sha256(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}),
                                                    timeout=60).read()).hexdigest()
        if got == want:
            ok = True
            break
        time.sleep(5)
    print(url, "| bytes match" if ok else "| version-less URL still differs (versioned: " + versioned + ")")
