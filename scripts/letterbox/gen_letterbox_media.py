#!/usr/bin/env python3
"""Letterbox's animations and sound (Ankit 2026-10-05): an animation on the typist's camera when it is their
team's turn, and a new celebration + sound for a solved word.

Same pipeline as scripts/jack_in_the_box/gen_jack_in_the_box_media.py (its helpers are reused): LottieFiles free
animations -> Cloudinary raw animations/letterbox/<alias>.json; a CC0 Freesound preview levelled to about
-18 LUFS -> audio/letterbox/<alias>.mp3, its length recorded in scripts/sound_lengths.json.

  /usr/bin/python3 scripts/letterbox/gen_letterbox_media.py
"""
import importlib.util
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location(
    "jitb_media", os.path.join(REPO, "scripts", "jack_in_the_box", "gen_jack_in_the_box_media.py"))
jm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jm)

WORK = os.path.join(HERE, "letterbox_art", "media")
ANIMS = {   # alias -> (LottieFiles page slug, preview path under assets-v2 /a/)
    "turn": ("cat-typing-KARC3za3ij", "6ca2e0da-c68d-11ee-ad85-1bdaabc3acb5/ZkJsgE3Xy0.lottie"),
    "solved": ("party-popper-lIMVLBXZaX", "c9775c82-1152-11ee-b41b-f7beb38b1422/f2Utvbh5vP.lottie"),
}
SOUNDS = {  # alias -> (Freesound title, sound id_user id)
    "solved": ("Congrats by Fupicat", "607207_7724198"),
}


def main():
    os.makedirs(WORK, exist_ok=True)
    for alias, (_, path) in ANIMS.items():
        anim = jm.lottie_json(jm.fetch(jm.LOTTIE + path))
        data = json.dumps(anim, separators=(",", ":")).encode()
        res = jm.upload(data, "animations/letterbox", alias + ".json", "raw", alias + ".json", "application/json")
        live = json.loads(jm.fetch(res["secure_url"]))
        print("anim  %-8s %5.2fs layers=%d" % (alias, (live["op"] - live["ip"]) / live["fr"], len(live.get("layers", []))))
    lengths = json.load(open(jm.LENGTHS))
    for alias, (_, sid) in SOUNDS.items():
        raw = os.path.join(WORK, alias + "_src.mp3")
        out = os.path.join(WORK, alias + ".mp3")
        open(raw, "wb").write(jm.fetch("https://cdn.freesound.org/previews/%s/%s-hq.mp3" % (sid.split("_")[0][:-3], sid)))
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-af",
                        "loudnorm=I=-18:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "2", "-b:a", "192k", out], check=True)
        info = subprocess.run(["afinfo", out], capture_output=True, text=True).stdout
        secs = round(float([l for l in info.splitlines() if "estimated duration" in l][0].split(":")[1].split()[0]), 2)
        jm.upload(open(out, "rb").read(), "audio/letterbox", alias, "video", alias + ".mp3", "audio/mpeg")
        url = "https://res.cloudinary.com/liars-club/video/upload/audio/letterbox/%s.mp3" % alias
        lengths[url] = secs
        print("sound %-8s %5.2fs  %s" % (alias, secs, url))
    json.dump(dict(sorted(lengths.items())), open(jm.LENGTHS, "w"), indent=1)
    open(jm.LENGTHS, "a").write("\n")


if __name__ == "__main__":
    main()
