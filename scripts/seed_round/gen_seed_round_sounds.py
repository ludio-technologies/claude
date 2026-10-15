#!/usr/bin/env python3
"""Fetch, normalise and upload Portfolio's turn sounds (Ankit 2026-10-15).

  sell    "Cash Register Purchase" by Zott820, CC0          freesound.org/s/209578
  take    "Pile of Coins" by DrMinky, CC BY 4.0             freesound.org/s/166189
  invest  "thick-stamp.wav" by newagesoup, CC BY 4.0        freesound.org/s/347324

The draw sound is the shared "place" sound (audio/other/swap.mp3), not uploaded here.
Freesound 64 kbps previews -> silence-trimmed, loudnorm -16 LUFS, 44.1 kHz stereo 128k
(the sound-effects workflow), uploaded with invalidate=true to audio/portfolio/<name>.mp3,
then verified by hashing the version-less URL.

  python3 scripts/seed_round/gen_seed_round_sounds.py
"""
import hashlib
import json
import os
import subprocess
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "out", "sounds")
CLOUD = "liars-club"
FOLDER = "audio/portfolio"

SOUNDS = {
    "sell": "https://cdn.freesound.org/previews/209/209578_2558531-lq.mp3",
    "take": "https://cdn.freesound.org/previews/166/166189_3034894-lq.mp3",
    "invest": "https://cdn.freesound.org/previews/347/347324_4067257-lq.mp3",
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


def upload(path, public_id):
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
              f'Content-Disposition: form-data; name="file"; filename="{public_id}.mp3"\r\n'.encode(),
              b"Content-Type: audio/mpeg\r\n\r\n", open(path, "rb").read(), b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.cloudinary.com/v1_1/{CLOUD}/video/upload",
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def main():
    os.makedirs(WORK, exist_ok=True)
    for name, src in SOUNDS.items():
        raw = os.path.join(WORK, name + "_raw.mp3")
        out = os.path.join(WORK, name + ".mp3")
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        open(raw, "wb").write(urllib.request.urlopen(req, timeout=60).read())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                        "silenceremove=start_periods=1:start_threshold=-50dB,loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "44100", "-ac", "2", "-codec:a", "libmp3lame", "-b:a", "128k", out], check=True)
        dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                             capture_output=True, text=True).stdout.strip()
        upload(out, name)
        url = f"https://res.cloudinary.com/{CLOUD}/video/upload/{FOLDER}/{name}.mp3"
        local = hashlib.sha1(open(out, "rb").read()).hexdigest()
        for _ in range(6):
            live = hashlib.sha1(urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()).hexdigest()
            if live == local:
                break
            time.sleep(5)
        print(("OK  " if live == local else "DIFF"), name, f"{float(dur):.2f}s", url)


if __name__ == "__main__":
    main()
