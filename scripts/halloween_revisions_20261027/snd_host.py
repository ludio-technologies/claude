"""Download picked Freesound previews, trim lead-in silence, loudness-normalise (house spec), upload to
audio/piranha/<name>.mp3 and verify. Prints the final length of each (drives the animateBox delay)."""
import json, os, subprocess, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from upload import upload  # noqa: E402
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snd")
S = json.load(open(f"{D}/search.json"))
UA = "Mozilla/5.0 (Macintosh) Chrome/126.0"
PICKS = [("hw_bite", "ghostly", 3)]
out = {}
for name, q, i in PICKS:
    out[name] = (S[q][i]["mp3"], S[q][i]["title"])
for name, (url, title) in out.items():
    src, dst = f"{D}/{name}_src.mp3", f"{D}/{name}.mp3"
    open(src, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "44100", "-ac", "2", "-codec:a", "libmp3lame", "-b:a", "128k", dst], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                               capture_output=True, text=True).stdout)
    url2, _ = upload("video", "audio/piranha", name, dst)
    print(f"{name}: {title} | {dur:.2f}s | {url2}")
