#!/usr/bin/env python3
"""Upload Oxygen's sound effects to Cloudinary (audio/oxygen/) and record their lengths.

Sources (Freesound, CC0 filter; previews downloaded 2026-10-05, levelled with ffmpeg, 192 kbps 44.1 kHz):
  dice_roll.mp3 - "Dice Rolling on Table" by Flem0527 (freesound 629982), +4 dB, 1.15 s.
                  Plays with the dice animation on every roll.
  step.mp3      - "hint.wav" by dland (freesound 320181), -12 dB, 0.31 s.
                  Plays on every hop of a diver's move (up to ~11 per turn, hence quiet).

  /usr/bin/python3 scripts/oxygen/upload_oxygen_sounds.py <dir holding dice_roll.mp3 and step.mp3>
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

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


API_KEY, API_SECRET = _cloudinary_creds()
FOLDER = "audio/oxygen"
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LENGTHS = os.path.join(REPO, "scripts", "sound_lengths.json")


def upload(path, public_id):
    ts = str(int(time.time()))
    sig = hashlib.sha1(("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
                        % (FOLDER, public_id, ts, API_SECRET)).encode()).hexdigest()
    b = "----OxygenSoundBoundary"
    parts = []
    for n, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", FOLDER), ("public_id", public_id),
                 ("overwrite", "true"), ("invalidate", "true"), ("signature", sig)]:
        parts += [("--%s\r\n" % b).encode(), ('Content-Disposition: form-data; name="%s"\r\n\r\n' % n).encode(),
                  ("%s\r\n" % v).encode()]
    parts += [("--%s\r\n" % b).encode(),
              ('Content-Disposition: form-data; name="file"; filename="%s.mp3"\r\n' % public_id).encode(),
              b"Content-Type: audio/mpeg\r\n\r\n", open(path, "rb").read(), b"\r\n", ("--%s--\r\n" % b).encode()]
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/video/upload" % CLOUD, data=b"".join(parts),
                                 method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + b)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def duration(path):
    out = subprocess.run(["afinfo", path], capture_output=True, text=True).stdout
    return round(float([l for l in out.splitlines() if "estimated duration" in l][0].split(":")[1].split()[0]), 2)


def main():
    src = sys.argv[1]
    lengths = json.load(open(LENGTHS))
    for name in ("dice_roll", "step"):
        path = os.path.join(src, name + ".mp3")
        res = upload(path, name)
        url = "https://res.cloudinary.com/%s/video/upload/%s/%s.mp3" % (CLOUD, FOLDER, name)
        lengths[url] = duration(path)
        print(name, url, lengths[url], "s", res.get("format"))
    json.dump(dict(sorted(lengths.items())), open(LENGTHS, "w"), indent=1)
    open(LENGTHS, "a").write("\n")


if __name__ == "__main__":
    main()
