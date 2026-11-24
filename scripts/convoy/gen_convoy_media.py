#!/usr/bin/env python3
"""Convoy's effect animations and sounds (Ankit 2026-10-05: an animation + sound on your camera when you collect a
truck, and when a boss or the police chief is played).

Same pipeline as scripts/jack_in_the_box/gen_jack_in_the_box_media.py (its helpers are reused): LottieFiles
free animations (dotLottie zip -> Lottie JSON -> Cloudinary raw animations/convoy/<alias>.json) and CC0 Freesound
previews levelled to about -18 LUFS (audio/convoy/<alias>.mp3), lengths recorded in scripts/sound_lengths.json.

  /usr/bin/python3 scripts/convoy/gen_convoy_media.py [built alias ...]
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
    "collect": ("delivery-truck-YQ1F4Dowdh", "782a3a74-1171-11ee-af0f-635bfdfaace5/QJdSm0l3o4.lottie"),
    "boss": ("mafia-KtdLTHEp7O", "f555bb64-117a-11ee-a0a9-cb1c5c720b10/VwTTAHnccC.lottie"),
    "chief": ("police-car-animation-7IydlTZKPZ", "5de81410-116c-11ee-b31a-0fff58a9846e/qobqThpshu.lottie"),
}
SOUNDS = {  # alias -> (Freesound title, sound id_user id)
    "collect": ("Cash Register Purchase", "209578_2558531"),
    "boss": ("evil laugh.wav by kintana24", "478934_4638708"),
    "chief": ("Siren.ogg by egomassive", "536773_1415754"),
}

# Built sounds (Ankit 2026-10-05, round 3): alias -> list of (Freesound id_user, start s, length s, at s) layers,
# mixed, faded out, levelled. An attack = a short war cry with a loud punch landing on it, one punch per crew
# colour (the old whoosh / chop picks were too quiet and didn't read as a hit). The capture build-up = a truck
# passing, cut to the 2 s around its loudest moment (replaces the drum roll).
WAR_CRY = ("521832_3718141", 0, 0.7, 0)              # Middle Ages War Cry 2.wav
BUILT = {
    "attack_red": [WAR_CRY, ("390462_1325505", 0, 0.67, 0.45)],       # Punch in the face
    "attack_blue": [WAR_CRY, ("380616_6872809", 0, 0.7, 0.45)],       # hard-punch.wav
    "attack_green": [WAR_CRY, ("524956_11537497", 0, 0.45, 0.45)],    # Punch Hard 2
    "attack_yellow": [WAR_CRY, ("244513_2756077", 0, 0.4, 0.45)],     # Realistic Punch
    "drive": [("663235_14540845", 0.9, 2.0, 0)],                      # PassingTruck.wav
}
LOUDER = {"attack_red", "attack_blue", "attack_green", "attack_yellow"}   # -14 LUFS, not -18: they must cut through

# The attack animation per crew colour: Jack in the Box's boxing-gloves Lottie (LottieFiles
# boxing-kickboxing-fight-pow-animation-tRFvpNhNPf) with its red gloves hue-shifted (its frames are embedded PNGs).
ATTACK_SRC = "https://res.cloudinary.com/liars-club/raw/upload/animations/jack_in_the_box/attack.json"
ATTACK_HUES = {"red": None, "blue": 215, "green": 125, "yellow": 50}     # target hue in degrees; None = as is

# The "these trucks are about to be yours" sting before collecting: the library drum roll cut to 3.5 s.
DRUM_ROLL = "https://res.cloudinary.com/liars-club/video/upload/eo_3.5,e_fade:-600/audio/drum_roll.mp3"


def recolour(anim, hue):
    """Hue-shift the saturated red pixels of every embedded image to `hue` degrees."""
    import base64
    import colorsys
    import io
    from PIL import Image
    out = json.loads(json.dumps(anim))
    for asset in out.get("assets", []):
        p = asset.get("p", "")
        if not p.startswith("data:"):
            continue
        im = Image.open(io.BytesIO(base64.b64decode(p.split(",", 1)[1]))).convert("RGBA")
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
                if s > 0.35 and (h < 0.06 or h > 0.94):          # red
                    nr, ng, nb = colorsys.hsv_to_rgb(hue / 360, s, v)
                    px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
        buf = io.BytesIO()
        im.save(buf, "PNG")
        asset["p"] = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    return out


def preview(sid):
    return jm.fetch("https://cdn.freesound.org/previews/%s/%s-hq.mp3" % (sid.split("_")[0][:-3], sid))


def build_sound(alias, layers, out):
    """Mix the layers (each trimmed and delayed), fade the tail, level, 192 kbps 44.1 kHz stereo."""
    cmd, chains = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"], []
    for i, (sid, start, length, at) in enumerate(layers):
        src = os.path.join(WORK, "%s_l%d.mp3" % (alias, i))
        open(src, "wb").write(preview(sid))
        cmd += ["-i", src]
        ms = int(at * 1000)
        chains.append("[%d:a]atrim=%s:%s,asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo,adelay=%d|%d[l%d]"
                      % (i, start, start + length, ms, ms, i))
    total = max(at + length for _, _, length, at in layers)
    lufs = -14 if alias in LOUDER else -18
    mix = "".join("[l%d]" % i for i in range(len(layers)))
    graph = ";".join(chains) + ";%samix=inputs=%d:normalize=0,afade=t=out:st=%.2f:d=0.3,loudnorm=I=%d:TP=-1:LRA=11[o]" % (
        mix, len(layers), max(0, total - 0.3), lufs)
    subprocess.run(cmd + ["-filter_complex", graph, "-map", "[o]", "-t", "%.2f" % total, "-ar", "44100", "-ac", "2",
                          "-b:a", "192k", out], check=True)


def main(only=None):
    os.makedirs(WORK, exist_ok=True)
    lengths = json.load(open(jm.LENGTHS))
    for alias, layers in BUILT.items():
        if only and alias not in only:
            continue
        out = os.path.join(WORK, alias + ".mp3")
        build_sound(alias, layers, out)
        info = subprocess.run(["afinfo", out], capture_output=True, text=True).stdout
        secs = round(float([l for l in info.splitlines() if "estimated duration" in l][0].split(":")[1].split()[0]), 2)
        jm.upload(open(out, "rb").read(), "audio/convoy", alias, "video", alias + ".mp3", "audio/mpeg")
        url = "https://res.cloudinary.com/liars-club/video/upload/audio/convoy/%s.mp3" % alias
        lengths[url] = secs
        print("built %-13s %5.2fs  %s" % (alias, secs, url))
    json.dump(dict(sorted(lengths.items())), open(jm.LENGTHS, "w"), indent=1)
    open(jm.LENGTHS, "a").write("\n")
    if only:
        return
    for alias, (_, path) in ANIMS.items():
        anim = jm.lottie_json(jm.fetch(jm.LOTTIE + path))
        data = json.dumps(anim, separators=(",", ":")).encode()
        res = jm.upload(data, "animations/convoy", alias + ".json", "raw", alias + ".json", "application/json")
        live = json.loads(jm.fetch(res["secure_url"]))
        print("anim  %-8s %5.2fs layers=%d" % (alias, (live["op"] - live["ip"]) / live["fr"], len(live.get("layers", []))))
    src = json.loads(jm.fetch(ATTACK_SRC))
    for colour, hue in ATTACK_HUES.items():
        anim = src if hue is None else recolour(src, hue)
        data = json.dumps(anim, separators=(",", ":")).encode()
        res = jm.upload(data, "animations/convoy", "attack_%s.json" % colour, "raw", "attack_%s.json" % colour,
                        "application/json")
        live = json.loads(jm.fetch(res["secure_url"]))
        print("anim  attack_%-7s layers=%d" % (colour, len(live.get("layers", []))))
    lengths = json.load(open(jm.LENGTHS))
    lengths[DRUM_ROLL] = 3.5
    for alias, (_, sid) in SOUNDS.items():
        raw = os.path.join(WORK, alias + "_src.mp3")
        out = os.path.join(WORK, alias + ".mp3")
        open(raw, "wb").write(jm.fetch("https://cdn.freesound.org/previews/%s/%s-hq.mp3" % (sid.split("_")[0][:-3], sid)))
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-af",
                        "loudnorm=I=-18:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "2", "-b:a", "192k", out], check=True)
        info = subprocess.run(["afinfo", out], capture_output=True, text=True).stdout
        secs = round(float([l for l in info.splitlines() if "estimated duration" in l][0].split(":")[1].split()[0]), 2)
        jm.upload(open(out, "rb").read(), "audio/convoy", alias, "video", alias + ".mp3", "audio/mpeg")
        url = "https://res.cloudinary.com/liars-club/video/upload/audio/convoy/%s.mp3" % alias
        lengths[url] = secs
        print("sound %-8s %5.2fs  %s" % (alias, secs, url))
    json.dump(dict(sorted(lengths.items())), open(jm.LENGTHS, "w"), indent=1)
    open(jm.LENGTHS, "a").write("\n")


if __name__ == "__main__":
    import sys
    main(set(sys.argv[1:]) or None)   # optional aliases: rebuild only those built sounds
