#!/usr/bin/env python3
"""Ousted animations and sound effects - one of each per event, all new to the library (Ankit 2026-10-10:
different sounds for different moves, no reused sounds, a Lottie on the camera of whoever acted).

Animations: Google Noto Animated Emoji (CC BY 4.0), Lottie JSON straight from fonts.gstatic.com, matching
the emoji card art. Uploaded as Cloudinary raw files animations/ousted/<alias>.json (signed,
invalidate=true), then re-read and checked for layers/fr.

Sounds: Freesound, CC0 only, the HQ preview of each; lead-in silence trimmed, levelled to -16 LUFS,
44.1 kHz stereo 192 kbps, uploaded to audio/ousted/<alias>.mp3. Lengths go into scripts/sound_lengths.json
(review_patterns uses them for the animation delays and sound gaps).

  /usr/bin/python3 scripts/ousted/gen_ousted_media.py            # everything
  /usr/bin/python3 scripts/ousted/gen_ousted_media.py tax hit    # only these aliases
"""
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
WORK = os.path.join(HERE, "out", "media")
LENGTHS = os.path.join(REPO, "scripts", "sound_lengths.json")
CLOUD = "liars-club"
UA = {"User-Agent": "curl/8.4.0"}
NOTO = "https://fonts.gstatic.com/s/e/notoemoji/latest/%s/lottie.json"
MEDIA = "https://res.cloudinary.com/liars-club/"


def _cloudinary_creds():
    """Cloudinary API key + secret: $CLOUDINARY_API_KEY / $CLOUDINARY_API_SECRET, else
    ~/.config/cloudinary/credentials.json ({"api_key": ..., "api_secret": ...}). Never commit them."""
    key, secret = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if key and secret:
        return key, secret
    with open(os.path.expanduser("~/.config/cloudinary/credentials.json")) as f:
        c = json.load(f)
    return c["api_key"], c["api_secret"]


# alias -> (Noto emoji code, what it shows)
ANIMS = {
    "income": ("1fa99", "coin"),
    "aid": ("1f91d", "handshake"),
    "tax": ("1f911", "money-mouth face"),
    "hit": ("1f60e", "sunglasses face (the Fixer)"),
    "audit": ("1f50e", "magnifying glass"),
    "reshuffle": ("1f300", "cyclone"),
    "takeover": ("1f4a5", "collision"),
    "challenge": ("1f928", "raised eyebrow"),
    "block": ("270b", "raised hand"),
    "proved": ("1f60f", "smirk - the claim was true"),
    "busted": ("1f925", "lying face - caught bluffing"),
    "lost": ("1f4c9", "chart going down - an exec lost"),
    "ousted": ("1f44b", "waving goodbye"),
}

# alias -> (Freesound title as resolved by search, "<sound id>_<user id>")
SOUNDS = {
    "income": ("coin drop on concrete by PetervH", "324760_5497409"),
    "aid": ("Coin Bag Jangling Shake.wav by ralph.whitehead", "565700_1971023"),
    "tax": ("Cha Ching.wav by deleted_user_96253", "351304_96253"),
    "hit": ("Punch #1.mp3 by lewisisminted", "162370_2572735"),
    "audit": ("Page Turn by davidbain", "136778_2207512"),
    "reshuffle": ("Card shuffling.mp3 by SomeoneCool15", "423767_8326967"),
    "takeover": ("Gavel on wooden desk by Aerny", "618138_1071564"),
    "challenge": ("record_scratch.wav by simkiott", "43404_465423"),
    "block": ("Stamp by kermite607", "362624_3165091"),
    "proved": ("Tada Fanfare A by plasterbrain", "397355_4284968"),
    "busted": ("buzzer.wav by guitarguy1985", "54047_533680"),
    # Ankit 2026-10-10: losing an exec and being ousted should be dramatic - explosions (no CC0 "you're fired"
    # clip exists on Freesound, so the ousting gets an evil "Game Over" voice over its explosion)
    "lost": ("explosion_big_01.ogg by derplayer", "587194_13123807"),
    "ousted": [("BOOMING PUNCHY EXPLOSION - close, big SCHOEPS MK41.wav by misosound", "251759_960618", 0.0),
               ('"Game Over" Evil by Rocotilos', "178876_1400623", 0.5)],
}
MAX_SECONDS = 3.0   # a turn game: no sound longer than this (the tail is faded out)
MAX_BY_ALIAS = {"ousted": 3.5}
# Ankit 2026-10-10: the bluff buzzer was loud and grating - quieter (-16 LUFS is the default) and its harsh top
# end rolled off
LOUDNESS = {"busted": -25}
TONE = {"busted": "lowpass=f=2500,"}


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def upload(data, folder, public_id, resource, filename, ctype):
    api_key, api_secret = _cloudinary_creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
                        % (folder, public_id, ts, api_secret)).encode()).hexdigest()
    b = "----OustedMediaBoundary"
    parts = []
    for n, v in [("api_key", api_key), ("timestamp", ts), ("folder", folder), ("public_id", public_id),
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


def anim_url(alias):
    return MEDIA + "raw/upload/animations/ousted/%s.json" % alias


def sound_url(alias):
    return MEDIA + "video/upload/audio/ousted/%s.mp3" % alias


def main(only=None):
    os.makedirs(WORK, exist_ok=True)
    for alias, (code, what) in ANIMS.items():
        if only and alias not in only:
            continue
        anim = json.loads(fetch(NOTO % code))
        data = json.dumps(anim, separators=(",", ":")).encode()
        upload(data, "animations/ousted", alias + ".json", "raw", alias + ".json", "application/json")
        live = json.loads(fetch(anim_url(alias)))
        assert live.get("layers") and live.get("fr"), alias
        print("anim  %-9s %5.2fs layers=%d  %s (%s)" % (alias, (live["op"] - live["ip"]) / live["fr"],
                                                       len(live["layers"]), anim_url(alias), what))
    lengths = json.load(open(LENGTHS))
    for alias, spec in SOUNDS.items():
        if only and alias not in only:
            continue
        layers = spec if isinstance(spec, list) else [(spec[0], spec[1], 0.0)]
        title = " + ".join(t for t, _, _ in layers)
        out = os.path.join(WORK, alias + ".mp3")
        max_s = MAX_BY_ALIAS.get(alias, MAX_SECONDS)
        fade_at = max_s - 0.4
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
        chains = []
        for i, (_, sid, offset) in enumerate(layers):
            raw = os.path.join(WORK, "%s_src%d.mp3" % (alias, i))
            open(raw, "wb").write(fetch("https://cdn.freesound.org/previews/%s/%s-hq.mp3" % (sid.split("_")[0][:-3], sid)))
            cmd += ["-i", raw]
            # each layer: lead-in silence trimmed, then shifted to its offset
            chains.append("[%d:a]silenceremove=start_periods=1:start_threshold=-45dB,aresample=44100,"
                          "aformat=channel_layouts=stereo,adelay=%d|%d[l%d]" % (i, offset * 1000, offset * 1000, i))
        mix = "".join("[l%d]" % i for i in range(len(layers)))
        graph = ";".join(chains) + ";%samix=inputs=%d:normalize=0,atrim=0:%s,afade=t=out:st=%s:d=0.4,%s" \
                                   "loudnorm=I=%s:TP=-1.5:LRA=11[out]" % (
                                       mix, len(layers), max_s, fade_at, TONE.get(alias, ""), LOUDNESS.get(alias, -16))
        cmd += ["-filter_complex", graph, "-map", "[out]", "-ar", "44100", "-ac", "2", "-b:a", "192k", out]
        subprocess.run(cmd, check=True)
        info = subprocess.run(["afinfo", out], capture_output=True, text=True).stdout
        secs = round(float([l for l in info.splitlines() if "estimated duration" in l][0].split(":")[1].split()[0]), 2)
        upload(open(out, "rb").read(), "audio/ousted", alias, "video", alias + ".mp3", "audio/mpeg")
        live_sha = hashlib.sha1(fetch(sound_url(alias))).hexdigest()
        ok = live_sha == hashlib.sha1(open(out, "rb").read()).hexdigest()
        lengths[sound_url(alias)] = secs
        print("sound %-9s %5.2fs  bytes match: %s  %s  <- %s" % (alias, secs, ok, sound_url(alias), title))
    json.dump(dict(sorted(lengths.items())), open(LENGTHS, "w"), indent=1)
    open(LENGTHS, "a").write("\n")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
