#!/usr/bin/env python3
"""Nothing to Declare animations and sound effects - one of each per event (Ankit 2026-10-10 convention:
different sounds for different moves, no reused sounds, a Lottie on the camera of whoever acted).

Animations: Google Noto Animated Emoji (CC BY 4.0), Lottie JSON straight from fonts.gstatic.com, matching
the emoji card art. Uploaded as Cloudinary raw files animations/nothing_to_declare/<alias>.json (signed,
invalidate=true), then re-read and checked for layers/fr.

Sounds: Freesound, CC0 only, the HQ preview of each; lead-in silence trimmed, levelled to -16 LUFS,
44.1 kHz stereo 192 kbps, uploaded to audio/nothing_to_declare/<alias>.mp3. Lengths go into scripts/sound_lengths.json
(review_patterns uses them for the animation delays and sound gaps).

  /usr/bin/python3 scripts/nothing_to_declare/gen_ntd_media.py            # everything
  /usr/bin/python3 scripts/nothing_to_declare/gen_ntd_media.py tax hit    # only these aliases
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
    "officer": ("1fae1", "saluting face - the new Customs Officer"),
    "packed": ("1f6eb", "airplane departure - suitcases packed"),
    "waved": ("1f44b", "waving hand - waved through"),
    "bribe": ("1f4b8", "money with wings - a bribe taken"),
    "honest": ("1f607", "halo - an honest suitcase"),
    "busted": ("1f6a8", "police light - caught smuggling"),
    "reveal": ("1f92b", "shushing face - the smuggled goods revealed"),
    "winner": ("1f3c6", "trophy"),
}

# alias -> (Freesound title as resolved by search, "<sound id>_<user id>"); CC0 only (find_sounds.py)
SOUNDS = {
    "officer": ("Airplane, Seatbelt Sign Beep by Kinoton", "670297_2247456"),
    "packed": ("Zipper Unzip 3 (Slow) .wav by RutgerMuller", "51176_179538"),
    "declared": ("traditional stamp.wav by I.fekry", "470710_9906084"),
    "opened": ("Old_Suitcase_Latch_open.aif by tmkappelt", "85700_1275446"),
    "waved": ("Ship Bell Two Chimes by Sojan", "353232_5477651"),
    "bribe": ("Cash Register Purchase by Zott820", "209578_2558531"),
    "honest": ("Success Fanfare Trumpets.mp3 by FunWithSound", "456966_6456158"),
    "busted": ("police2.wav by guitarguy1985", "70938_533680"),
    "reveal": ("drumroll.wav by adriann", "191718_185249"),
}
MAX_SECONDS = 3.0   # a turn game: no sound longer than this (the tail is faded out)
MAX_BY_ALIAS = {}
LOUDNESS = {"busted": -20}
TONE = {}


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def upload(data, folder, public_id, resource, filename, ctype):
    api_key, api_secret = _cloudinary_creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(("folder=%s&invalidate=true&overwrite=true&public_id=%s&timestamp=%s%s"
                        % (folder, public_id, ts, api_secret)).encode()).hexdigest()
    b = "----NtdMediaBoundary"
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
    return MEDIA + "raw/upload/animations/nothing_to_declare/%s.json" % alias


def sound_url(alias):
    return MEDIA + "video/upload/audio/nothing_to_declare/%s.mp3" % alias


def main(only=None):
    os.makedirs(WORK, exist_ok=True)
    for alias, (code, what) in ANIMS.items():
        if only and alias not in only:
            continue
        anim = json.loads(fetch(NOTO % code))
        data = json.dumps(anim, separators=(",", ":")).encode()
        upload(data, "animations/nothing_to_declare", alias + ".json", "raw", alias + ".json", "application/json")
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
        upload(open(out, "rb").read(), "audio/nothing_to_declare", alias, "video", alias + ".mp3", "audio/mpeg")
        live_sha = hashlib.sha1(fetch(sound_url(alias))).hexdigest()
        ok = live_sha == hashlib.sha1(open(out, "rb").read()).hexdigest()
        lengths[sound_url(alias)] = secs
        print("sound %-9s %5.2fs  bytes match: %s  %s  <- %s" % (alias, secs, ok, sound_url(alias), title))
    json.dump(dict(sorted(lengths.items())), open(LENGTHS, "w"), indent=1)
    open(LENGTHS, "a").write("\n")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
