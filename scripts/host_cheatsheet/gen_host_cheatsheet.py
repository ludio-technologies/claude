#!/usr/bin/env python3
"""Render the host-controls cheat sheet and upload it to images/host/Host_Cheatsheet.png (Ankit 2026-10-22).

  python3 scripts/host_cheatsheet/gen_host_cheatsheet.py            # render -> scripts/host_cheatsheet/Host_Cheatsheet.png
  python3 scripts/host_cheatsheet/gen_host_cheatsheet.py --upload   # ... and upload (invalidate=true), then verify bytes

Three things a host does in the call: double-click a camera to sit that player out; long-press a camera for the four
moderation buttons; change the host from the Participants menu (crown). The moderation icons are the web app's own
(icons/flag, cameraOff, exit, crossedCircle: base64 SVGs from the icon registry in try.ludio.gg's main.*.js, drawn
#7B7B7B on white circles as in the call); the crown is res.cloudinary.com/liars-club/.../crown_bcmy2e.svg.
Laid out as HTML and screenshotted with headless Chrome (no SVG renderer on this machine).
"""
import base64
import hashlib
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "scripts", "carte_royal_mafia"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = os.path.join(HERE, "Host_Cheatsheet.png")
FOLDER, PUBLIC_ID = "images/host", "Host_Cheatsheet"
URL = "https://res.cloudinary.com/liars-club/image/upload/%s/%s.png" % (FOLDER, PUBLIC_ID)
W, H = 1400, 1960   # portrait (Ankit 2026-10-22)
ICON_GREY = "#7B7B7B"   # the app's icon colour


def icon_url(name):
    return "data:image/svg+xml;base64," + base64.b64encode(open(os.path.join(HERE, "icons", name + ".svg"), "rb").read()).decode()


def icon(name, size, color=ICON_GREY):
    u = icon_url(name)
    return ('<div class="ic" style="width:%dpx;height:%dpx;background:%s;-webkit-mask-image:url(%s)"></div>'
            % (size, size, color, u))


def bubble(name, size=150, glyph=0.42):
    return '<div class="bubble" style="width:%dpx;height:%dpx">%s</div>' % (size, size, icon(name, int(size * glyph)))


CURSOR = ('<svg class="cursor" viewBox="0 0 24 24" width="78" height="78"><path d="M5 2.5v17.2l4.6-4.3 2.9 6.6 '
          '3-1.3-2.9-6.5h6.3z" fill="#fff" stroke="#1F1F23" stroke-width="1.4" stroke-linejoin="round"/></svg>')


def camera_tile(badge):
    return ('<div class="tile">%s%s<div class="badge">%s</div></div>' % (icon("person", 92, "#8C8C94"), CURSOR, badge))


MODERATION = [
    ("flag", "Report", "Flag them for bad behavior."),
    ("cameraOff", "Mute", "Turn off their camera and mic."),
    ("exit", "Kick", "Remove them. They can rejoin."),
    ("crossedCircle", "Block", "Remove them. They can't rejoin."),
]


def html():
    mods = "".join('<div class="mod">%s<div><h3>%s</h3><p>%s</p></div></div>' % (bubble(n), t, d)
                   for n, t, d in MODERATION)
    return """<!doctype html><html><head><meta charset="utf-8"><style>
* { box-sizing: border-box; margin: 0; }
body { width: %(W)dpx; height: %(H)dpx; background: #1F1F23; color: #fff;
       font-family: "Avenir Next", "Helvetica Neue", Arial, sans-serif; padding: 64px 72px; overflow: hidden; }
header { display: flex; align-items: baseline; gap: 28px; margin-bottom: 44px; }
h1 { font-size: 92px; font-weight: 800; letter-spacing: -1px; }
header span { font-size: 38px; color: #A7A7B0; font-weight: 500; }
.top { display: grid; grid-template-columns: 1fr 1fr; gap: 36px; margin-bottom: 36px; }
.panel { background: #2C2C32; border-radius: 36px; padding: 44px 44px; }
.top .panel { display: flex; flex-direction: column; }
.top .row { flex-direction: column; align-items: flex-start; gap: 44px; margin-top: 18px; }
.top .tile { margin-left: 16px; }
h2 { font-size: 50px; font-weight: 700; margin-bottom: 22px; }
.how { font-size: 38px; line-height: 1.32; color: #E4E4EA; }
.how b { color: #FFD24A; font-weight: 700; }
.row { display: flex; align-items: center; gap: 40px; margin-top: auto; }
.tile { position: relative; width: 250px; height: 180px; flex: none; border-radius: 22px; background: #44444C;
        display: flex; align-items: center; justify-content: center; }
.cursor { position: absolute; right: 18px; bottom: -22px; }
.badge { position: absolute; left: -16px; top: -18px; background: #FFD24A; color: #1F1F23; font-weight: 800;
         font-size: 30px; padding: 6px 18px; border-radius: 999px; }
.ic { -webkit-mask-size: contain; -webkit-mask-repeat: no-repeat; -webkit-mask-position: center; flex: none; }
.bubble { border-radius: 50%%; background: #fff; display: flex; align-items: center; justify-content: center; flex: none; }
.mods { display: grid; grid-template-columns: 1fr; gap: 30px; margin-top: 48px; }
.mod { display: flex; align-items: center; gap: 30px; }
.mod h3 { font-size: 46px; font-weight: 700; margin-bottom: 6px; }
.mod p { font-size: 33px; line-height: 1.28; color: #C9C9D1; }
.plist { flex: 1; background: #44444C; border-radius: 22px; padding: 22px 28px; display: flex; align-items: center; gap: 22px; }
.plist .name { font-size: 36px; font-weight: 600; flex: 1; }
.crownbox { position: relative; }
.crownbox .cursor { right: -30px; bottom: -40px; }
</style></head><body>
<header><h1>Host Controls</h1></header>
<div class="top">
    <div class="panel">
      <h2>Sit someone out</h2>
      <div class="row">%(sit)s
        <p class="how"><b>Double-click</b> a player's camera to sit them out.</p></div>
    </div>
    <div class="panel">
      <h2>Change the host</h2>
      <p class="how">Open the <b>Participants</b> menu and click the <b>crown</b> next to a player to make them the host.</p>
      <div class="row" style="margin-top:auto;width:100%%"><div class="plist" style="width:100%%">%(person)s<span class="name">Player name</span>
        <div class="crownbox">%(crown)s%(cursor)s</div></div></div>
    </div>
</div>
  <div class="panel">
    <h2>Moderation</h2>
    <div class="row" style="margin-top:6px">%(hold)s
      <p class="how"><b>Long-press</b> (click and hold) a player's camera to open these four options:</p></div>
    <div class="mods">%(mods)s</div>
  </div>
</body></html>""" % {
        "W": W, "H": H, "mods": mods, "sit": camera_tile("double-click"), "hold": camera_tile("hold"),
        "person": bubble("person", 76, 0.62), "crown": bubble("crown", 96, 0.56), "cursor": CURSOR,
    }


def render():
    page = os.path.join(HERE, "host_cheatsheet.html")
    open(page, "w").write(html())
    if os.path.exists(OUT):
        os.remove(OUT)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--window-size=%d,%d" % (W, H), "--screenshot=" + OUT, "file://" + page],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("wrote", os.path.relpath(OUT, REPO))


def upload():
    from upload_crm import upload as cloudinary_upload
    data = open(OUT, "rb").read()
    print("uploaded:", cloudinary_upload(data, FOLDER, PUBLIC_ID, "png"))
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    live = urllib.request.urlopen(req, timeout=60).read()
    print("live bytes match:", hashlib.sha256(live).hexdigest() == hashlib.sha256(data).hexdigest(), URL)


if __name__ == "__main__":
    render()
    if "--upload" in sys.argv:
        upload()
