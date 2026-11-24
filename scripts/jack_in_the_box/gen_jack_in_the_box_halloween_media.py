#!/usr/bin/env python3
"""Jack in the Box HALLOWEEN toy effects: a toy pair plays its kind's animation + sound over the player's
camera, so the Halloween toys (Ghost / Owl / Bat / Wolf / Spider, art by gen_jack_in_the_box_halloween_images.py)
get their own instead of the teddy / robot / duck / dino / rocket ones.

Animations: Google Noto Animated Emoji (CC BY 4.0 - the Default "boom" comes from the same place), fetched as
Lottie JSON and uploaded as Cloudinary raw files animations/jack_in_the_box/hw_<toy kind>.json.
Sounds: the ghost toy gets the Phantom Ink "spirit" sound (audio/ghost.mp3) cut to 2.5 s with a fade, uploaded as
audio/jack_in_the_box/hw_teddy.mp3; the other four use Pitfall's evil_laugh.mp3 as it is (gen_jack_in_the_box.py).
New public ids only; signed uploads with invalidate=true.

  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_halloween_media.py
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_jack_in_the_box_media as base  # noqa: E402  (fetch, upload, LENGTHS, WORK)

NOTO = base.NOTO
ANIMS = {"hw_teddy": "1f47b", "hw_robot": "1f989", "hw_duck": "1f987", "hw_dino": "1f43a", "hw_rocket": "1f577"}
GHOST_SRC = "https://res.cloudinary.com/liars-club/video/upload/audio/ghost.mp3"


def main():
    os.makedirs(base.WORK, exist_ok=True)
    for alias, code in ANIMS.items():
        anim = json.loads(base.fetch(NOTO % code))
        data = json.dumps(anim, separators=(",", ":")).encode()
        res = base.upload(data, "animations/jack_in_the_box", alias + ".json", "raw", alias + ".json", "application/json")
        live = json.loads(base.fetch(res["secure_url"]))
        secs = round((live["op"] - live["ip"]) / live["fr"], 2)
        print("anim  %-10s %5.2fs layers=%d  %s" % (alias, secs, len(live.get("layers", [])), res["secure_url"]))
    raw = os.path.join(base.WORK, "hw_teddy_src.mp3")
    out = os.path.join(base.WORK, "hw_teddy.mp3")
    open(raw, "wb").write(base.fetch(GHOST_SRC))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-t", "2.5", "-af",
                    "afade=t=out:st=1.9:d=0.6,loudnorm=I=-18:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                    out], check=True)
    secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                                capture_output=True, text=True).stdout.strip())
    base.upload(open(out, "rb").read(), "audio/jack_in_the_box", "hw_teddy", "video", "hw_teddy.mp3", "audio/mpeg")
    url = "https://res.cloudinary.com/liars-club/video/upload/audio/jack_in_the_box/hw_teddy.mp3"
    lengths = json.load(open(base.LENGTHS))
    lengths[url] = round(secs, 2)
    json.dump(dict(sorted(lengths.items())), open(base.LENGTHS, "w"), indent=1)
    open(base.LENGTHS, "a").write("\n")
    print("sound hw_teddy %.2fs %s" % (secs, url))


if __name__ == "__main__":
    main()
