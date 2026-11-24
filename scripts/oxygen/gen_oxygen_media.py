#!/usr/bin/env python3
"""Oxygen's dramatic moments (Ankit 2026-10-05): making it back aboard, and being lost in space when the oxygen
runs out - each a sound and an animation on the camera.

Same pipeline as scripts/jack_in_the_box/gen_jack_in_the_box_media.py (its helpers are reused): LottieFiles free
animations -> Cloudinary raw animations/oxygen/<alias>.json; CC0 Freesound previews levelled to about -18 LUFS ->
audio/oxygen/<alias>.mp3, lengths in scripts/sound_lengths.json.

  /usr/bin/python3 scripts/oxygen/gen_oxygen_media.py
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

WORK = os.path.join(HERE, "out", "media")
ANIMS = {   # alias -> (LottieFiles page slug, preview path under assets-v2 /a/)
    "aboard": ("nice-astronaut-landing-on-the-moon-q7mhAOKeIN", "4ad2ba14-118b-11ee-8c60-bf421644284c/QKJSatAjPt.lottie"),
    "lost": ("astronaut-light-theme-keS0ihnMAU", "c231edf4-1169-11ee-9c10-db62903b515a/ptfevLgX25.lottie"),
}
SOUNDS = {  # alias -> (Freesound title, sound id_user id)
    "aboard": ("Success Fanfare Trumpets", "456966_6456158"),
    "lost": ("wah wah sad trombone.wav", "175409_1326576"),
}


def main():
    os.makedirs(WORK, exist_ok=True)
    for alias, (_, path) in ANIMS.items():
        anim = jm.lottie_json(jm.fetch(jm.LOTTIE + path))
        data = json.dumps(anim, separators=(",", ":")).encode()
        res = jm.upload(data, "animations/oxygen", alias + ".json", "raw", alias + ".json", "application/json")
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
        jm.upload(open(out, "rb").read(), "audio/oxygen", alias, "video", alias + ".mp3", "audio/mpeg")
        url = "https://res.cloudinary.com/liars-club/video/upload/audio/oxygen/%s.mp3" % alias
        lengths[url] = secs
        print("sound %-8s %5.2fs  %s" % (alias, secs, url))
    json.dump(dict(sorted(lengths.items())), open(jm.LENGTHS, "w"), indent=1)
    open(jm.LENGTHS, "a").write("\n")


if __name__ == "__main__":
    main()
