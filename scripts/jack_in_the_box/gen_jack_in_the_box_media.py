#!/usr/bin/env python3
"""Jack in the Box animations and sound effects (Ankit 2026-10-05: no notification per card - each effect is
an animation over the player's camera with its own sound).

Animations: free LottieFiles animations. The dotLottie preview (a zip) is unzipped to its Lottie JSON, any
embedded images are inlined as data URIs, and the JSON is uploaded as a Cloudinary raw file
animations/jack_in_the_box/<alias>.json (signed, invalidate=true), then checked to parse with layers/fr.

Sounds: Freesound, CC0 filter, the HQ preview of each, levelled to about -18 LUFS (loudnorm), 192 kbps 44.1 kHz,
uploaded to audio/jack_in_the_box/<alias>.mp3; lengths go into scripts/sound_lengths.json for review_patterns.

  /usr/bin/python3 scripts/jack_in_the_box/gen_jack_in_the_box_media.py
"""
import base64
import hashlib
import io
import json
import os
import subprocess
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(HERE, "out", "media")
LENGTHS = os.path.join(REPO, "scripts", "sound_lengths.json")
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
UA = {"User-Agent": "curl/8.4.0"}
LOTTIE = "https://assets-v2.lottiefiles.com/a/"

# alias -> (LottieFiles page slug, preview path under assets-v2 /a/)
ANIMS = {
    "attack": ("boxing-kickboxing-fight-pow-animation-tRFvpNhNPf", "c61db752-91a9-11ee-b761-dbfbf3696a57/CfcY0qvnNb.lottie"),
    "skip": ("fast-forward-icon-lottie-json-animation-vJV9Tpbmlr", "f2fee754-1180-11ee-a454-af45c6f905d0/IimohMvvci.lottie"),
    "favour": ("gift-premium-animation-Pg7cXYxP39", "23863304-7428-11ef-a04e-4ba2d7f17a01/Ptu9D6f7HQ.lottie"),
    "shuffle": ("karten-card-icon-lottie-json-animation-AvUx92TJL9", "404d6b56-1182-11ee-b633-d78b35ba0e79/O2LKVHyBhQ.lottie"),
    "peek": ("eyes-tocnms9MjP", "c309332e-1167-11ee-bf04-6f799f1ab558/RkP0mjBFUq.lottie"),
    "nope": ("stop-sign-vilSfJtQBs", "166844d0-1170-11ee-ba73-032e5d86d25f/0ZgZ6hRByk.lottie"),
    "yup": ("thumbs-up-YW8slYhn6f", "23968d3a-117d-11ee-a5d6-5381aa10bacc/y82Mkr64D9.lottie"),
    "teddy": ("fluent-emoji-teddy-bear-WAFEnGADid", "dc66fa8c-1189-11ee-a702-6f5caee67327/JP7cwwc6JT.lottie"),
    "robot": ("robotsaludando-ZnoACNm8G9", "97fc9faa-117f-11ee-a3b3-5fb6ab9865dc/zWedCv8yak.lottie"),
    "duck": ("duck17-chmoke-out-out-8TFHZrZl5l", "9e8846e8-224b-11ef-9091-438bcf13faf8/DVx7jnFHze.lottie"),
    "dino": ("mongryong-hi-5LjIBBaqFC", "a559bc96-1161-11ee-944d-0bf88e98291d/rgGbvqCq4L.lottie"),
    "rocket": ("rocket", "5de84460-a34a-11ee-b470-83e52242919a/SfozhTvKjU.lottie"),
    "out": ("clown face", "40c9fb92-34a6-11ef-a8fa-2387580addb5/WQL6UwoXZb.lottie"),
    "lock": ("lock", "ff3d6290-1151-11ee-be8c-7f542bcf63f1/Z2cRqHIiq7.lottie"),
    # no Lock: the player is out (Ankit 2026-10-05: something dramatic, an explosion). Google Noto Animated
    # Emoji (CC BY 4.0) "exploding head", fetched straight as Lottie JSON from fonts.gstatic.com
    "boom": ("noto", "1f92f"),
}
NOTO = "https://fonts.gstatic.com/s/e/notoemoji/latest/%s/lottie.json"

# alias -> (Freesound title, sound id_user id of the preview)
SOUNDS = {
    "play": ("flipCard.wav by Splashdust", "84322_754949"),
    "draw": ("slideCard03 by SilverDubloons", "817578_15868577"),
    "attack": ("punch.wav by Ekokubza123", "104183_1690027"),
    "skip": ("Swoosh.ogg by WizardOZ", "419341_5368073"),
    "favour": ("Fantasy_ui_Button_6.wav by Zenithinfinitivestudios", "376748_5968849"),
    "shuffle": ("shuffle.wav by deathpie", "19245_9190"),
    "peek": ("Sneaky Walking.wav by jimmybom", "368021_4078752"),
    "nope": ("Wrong Answer by -Andreas", "648462_11771918"),
    "yup": ("Correct.mp3 by LittleRainySeas", "335908_5865517"),
    "teddy": ("Squeaky Toy #1 by Breviceps", "468443_9159316"),
    "robot": ("Beeping Robot or Machine by Jo", "363251_6512973"),
    "duck": ("quack.wav by Reitanna", "242664_950925"),
    "dino": ("Dinosaur 5.wav by JarredGibb", "233284_4056007"),
    "rocket": ("Rocket Launch by Jarusca", "521377_10847299"),
    "out": ("Boing 2 by magnuswaker", "540790_11537497"),
    "lock": ("Door_Unlocking.wav by IPaddeh", "422852_6613468"),
    "boom": ("Explosion (Freesound 182429)", "182429_71257"),
}


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def upload(data, folder, public_id, resource, filename, ctype):
    ts = str(int(time.time()))
    sig = hashlib.sha1(("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
                        % (folder, public_id, ts, API_SECRET)).encode()).hexdigest()
    b = "----JitbMediaBoundary"
    parts = []
    for n, v in [("api_key", API_KEY), ("timestamp", ts), ("folder", folder), ("public_id", public_id),
                 ("overwrite", "true"), ("invalidate", "true"), ("signature", sig)]:
        parts += [("--%s\r\n" % b).encode(), ('Content-Disposition: form-data; name="%s"\r\n\r\n' % n).encode(),
                  ("%s\r\n" % v).encode()]
    parts += [("--%s\r\n" % b).encode(),
              ('Content-Disposition: form-data; name="file"; filename="%s"\r\n' % filename).encode(),
              ("Content-Type: %s\r\n\r\n" % ctype).encode(), data, b"\r\n", ("--%s--\r\n" % b).encode()]
    req = urllib.request.Request("https://api.cloudinary.com/v1_1/%s/%s/upload" % (CLOUD, resource),
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + b)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def lottie_json(dotlottie):
    """The animation JSON out of a .lottie zip, with images/ inlined."""
    z = zipfile.ZipFile(io.BytesIO(dotlottie))
    names = [n for n in z.namelist() if n.endswith(".json") and not n.endswith("manifest.json")]
    anim = json.loads(z.read(names[0]))
    for asset in anim.get("assets", []):
        if asset.get("p") and not str(asset.get("p", "")).startswith("data:") and asset.get("u") is not None:
            match = [n for n in z.namelist() if n.endswith("/" + asset["p"]) or n == asset["p"]]
            if match:
                ext = asset["p"].rsplit(".", 1)[-1].lower()
                mime = "image/png" if ext == "png" else "image/jpeg" if ext in ("jpg", "jpeg") else "image/" + ext
                asset["p"] = "data:%s;base64,%s" % (mime, base64.b64encode(z.read(match[0])).decode())
                asset["u"] = ""
                asset["e"] = 1
    return anim


def main(only=None):
    os.makedirs(WORK, exist_ok=True)
    for alias, (source, path) in ANIMS.items():
        if only and alias not in only:
            continue
        anim = json.loads(fetch(NOTO % path)) if source == "noto" else lottie_json(fetch(LOTTIE + path))
        data = json.dumps(anim, separators=(",", ":")).encode()
        res = upload(data, "animations/jack_in_the_box", alias + ".json", "raw", alias + ".json", "application/json")
        live = json.loads(fetch(res["secure_url"]))
        secs = round((live["op"] - live["ip"]) / live["fr"], 2)
        print("anim  %-8s %5.2fs layers=%d  %s" % (alias, secs, len(live.get("layers", [])),
              "https://res.cloudinary.com/liars-club/raw/upload/animations/jack_in_the_box/%s.json" % alias))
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
        upload(open(out, "rb").read(), "audio/jack_in_the_box", alias, "video", alias + ".mp3", "audio/mpeg")
        url = "https://res.cloudinary.com/liars-club/video/upload/audio/jack_in_the_box/%s.mp3" % alias
        lengths[url] = secs
        print("sound %-8s %5.2fs  %s" % (alias, secs, url))
    json.dump(dict(sorted(lengths.items())), open(LENGTHS, "w"), indent=1)
    open(LENGTHS, "a").write("\n")


if __name__ == "__main__":
    import sys
    main(set(sys.argv[1:]) or None)   # optional aliases: re-make only those
