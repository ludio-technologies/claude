#!/usr/bin/env python3
"""Render and upload Lunch Thief's spoken hour calls ("One a.m." ... "Six a.m."), one per hour.

No recorded voice says "one a.m." to "six a.m." on Freesound / Openverse, and splicing one speaker's
numbers onto another's "a.m." sounds patched together. So the calls are macOS text-to-speech
(voice Samantha), one consistent voice, trimmed and normalized to the house spec (loudnorm, 44.1 kHz
stereo, 128 kbps), then uploaded to audio/lunch_thief/hour_<n>.mp3 (signed, invalidate=true) and checked
by hash. Prints each clip's length for sound_lengths.json.

  python3 scripts/lunch_thief/gen_lunch_thief_hours.py           # render + upload
  python3 scripts/lunch_thief/gen_lunch_thief_hours.py --local   # render only (out/hours/)
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "hours")
CLOUD, FOLDER, VOICE = "liars-club", "audio/lunch_thief", "Samantha"
WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
LENGTHS = os.path.join(os.path.dirname(HERE), "sound_lengths.json")


def creds():
    key, secret = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if key and secret:
        return key, secret
    c = json.load(open(os.path.expanduser("~/.config/cloudinary/credentials.json")))
    return c["api_key"], c["api_secret"]


def render(h):
    aiff, mp3 = os.path.join(OUT, f"hour_{h}.aiff"), os.path.join(OUT, f"hour_{h}.mp3")
    subprocess.run(["say", "-v", VOICE, "-r", "165", "-o", aiff, f"{WORDS[h]} A. M."], check=True)
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
            "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
            "loudnorm=I=-16:TP=-1.5:LRA=11")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", aiff, "-af", trim, "-ar", "44100", "-ac", "2",
                    "-codec:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3],
                                capture_output=True, text=True, check=True).stdout.strip())
    return mp3, secs


def upload(path, public_id):
    key, secret = creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(f"folder={FOLDER}&invalidate=true&overwrite=true&public_id={public_id}&timestamp={ts}{secret}"
                       .encode()).hexdigest()
    b = "----LunchThiefHours"
    parts = []
    for n, v in [("api_key", key), ("timestamp", ts), ("folder", FOLDER), ("public_id", public_id),
                 ("overwrite", "true"), ("invalidate", "true"), ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(), f'Content-Disposition: form-data; name="{n}"\r\n\r\n'.encode(), f"{v}\r\n".encode()]
    parts += [f"--{b}\r\n".encode(), f'Content-Disposition: form-data; name="file"; filename="{public_id}.mp3"\r\n'.encode(),
              b"Content-Type: audio/mpeg\r\n\r\n", open(path, "rb").read(), b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.cloudinary.com/v1_1/{CLOUD}/video/upload", data=b"".join(parts),
                                 method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    lengths = json.load(open(LENGTHS))
    for h in WORDS:
        mp3, secs = render(h)
        url = f"https://res.cloudinary.com/{CLOUD}/video/upload/{FOLDER}/hour_{h}.mp3"
        print(f"hour_{h}: {secs:.2f} s")
        if args.local:
            continue
        upload(mp3, f"hour_{h}")
        local = hashlib.sha1(open(mp3, "rb").read()).hexdigest()
        for _ in range(6):
            live = hashlib.sha1(urllib.request.urlopen(urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()).hexdigest()
            if live == local:
                break
            time.sleep(5)
        print("   ", url, "| bytes match:", live == local)
        lengths[url] = round(secs, 2)
    if not args.local:
        json.dump(lengths, open(LENGTHS, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
