#!/usr/bin/env python3
"""Old Money animations and sound effects for the end of an auction (Ankit 2026-10-05): winning a status card
and being stuck with a disgrace each get an animation over that player's camera with its own sound.

Animations: Google Noto Animated Emoji (CC BY 4.0), fetched as Lottie JSON from fonts.gstatic.com and uploaded
raw to animations/old_money/<alias>.json. Sounds: Freesound CC0 HQ previews, levelled to about -18 LUFS,
192 kbps 44.1 kHz, uploaded to audio/old_money/<alias>.mp3; lengths go into scripts/sound_lengths.json.
The upload/levelling helpers are Jack in the Box's (gen_jack_in_the_box_media.py).

  /usr/bin/python3 scripts/old_money/gen_old_money_media.py [alias ...]
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "jack_in_the_box"))
from gen_jack_in_the_box_media import fetch, upload, NOTO, LENGTHS  # noqa: E402

WORK = os.path.join(HERE, "out", "media")

# alias -> (what it is, Noto codepoint)
ANIMS = {
    "won": ("bottle with popping cork", "1f37e"),      # a luxury / prestige card won
    "disgraced": ("flushed face", "1f633"),            # stuck with a disgrace card
}

# alias -> (Freesound title, sound id_user id of the preview)
SOUNDS = {
    "won": ("Cash Register Purchase (Freesound 209578)", "209578_2558531"),
    "disgraced": ("Crowd shock.wav (Freesound 324898)", "324898_2104797"),
}


def main(only=None):
    os.makedirs(WORK, exist_ok=True)
    for alias, (_, cp) in ANIMS.items():
        if only and alias not in only:
            continue
        data = json.dumps(json.loads(fetch(NOTO % cp)), separators=(",", ":")).encode()
        res = upload(data, "animations/old_money", alias + ".json", "raw", alias + ".json", "application/json")
        live = json.loads(fetch(res["secure_url"]))
        print("anim  %-10s %5.2fs layers=%d  %s" % (alias, (live["op"] - live["ip"]) / live["fr"], len(live["layers"]),
                                                   res["secure_url"]))
    lengths = json.load(open(LENGTHS))
    for alias, (_, sid) in SOUNDS.items():
        if only and alias not in only:
            continue
        raw = os.path.join(WORK, alias + "_src.mp3")
        out = os.path.join(WORK, alias + ".mp3")
        open(raw, "wb").write(fetch("https://cdn.freesound.org/previews/%s/%s-hq.mp3" % (sid.split("_")[0][:-3], sid)))
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-af",
                        "loudnorm=I=-18:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "2", "-b:a", "192k", out], check=True)
        info = subprocess.run(["afinfo", out], capture_output=True, text=True).stdout
        secs = round(float([l for l in info.splitlines() if "estimated duration" in l][0].split(":")[1].split()[0]), 2)
        upload(open(out, "rb").read(), "audio/old_money", alias, "video", alias + ".mp3", "audio/mpeg")
        url = "https://res.cloudinary.com/liars-club/video/upload/audio/old_money/%s.mp3" % alias
        lengths[url] = secs
        print("sound %-10s %5.2fs  %s" % (alias, secs, url))
    json.dump(dict(sorted(lengths.items())), open(LENGTHS, "w"), indent=1)
    open(LENGTHS, "a").write("\n")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
