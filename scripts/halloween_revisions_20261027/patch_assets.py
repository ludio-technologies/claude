"""Halloween assets for Pitfall, Piranha and Sketch Off (STAGING).

Animations: each used alias gets a Halloween twin (hw_<alias>, LottieFiles free animations re-hosted on Cloudinary
raw). animateBox reads its alias from a strings key (anim<Alias>), so every other variant keeps its own.
Sounds (Piranha): soundboard.default gains hw_nice / hw_bite / hw_underwater, and the three paired sound actions
read their soundboard key from strings (snd<Name>) via computed createList.
Pitfall backgrounds: the Halloween images point at new Commons-sourced (CC0) art.
usage: patch_assets.py <pitfall|piranha|sketch_off> [--go]"""
import json, os, sys
from common import load, finish, walk_actions, C, S, D

game = sys.argv[1]
hosted = json.load(open(f"{D}/lot/hosted.json"))
raw = load(game)
gio = raw["gameInitOptions"]
strings = gio["strings"]

ANIMS = {"pitfall": ["spymaster", "clue"], "piranha": ["happy_fish", "sad_fish", "winning"],
         "sketch_off": ["celebrate"]}[game]
HW_ALIAS = {"spymaster": "hw_spymaster", "clue": "hw_clue", "happy_fish": "hw_happy", "sad_fish": "hw_sad",
            "winning": "hw_winning", "celebrate": "hw_celebrate"}


def key(prefix, alias):
    return prefix + "".join(p.capitalize() for p in alias.split("_"))


for alias in ANIMS:
    hw = HW_ALIAS[alias]
    gio["animations"][hw] = hosted[f"{game}/{hw}"]
    for v, s in strings.items():
        s[key("anim", alias)] = hw if v == "Halloween" else alias
n = 0
for a in walk_actions(raw):
    if a["key"] == "animateBox":
        p = a["payload"]
        alias = p["preset"].get("animation")
        if alias in ANIMS:
            del p["preset"]["animation"]
            if not p["preset"]:
                del p["preset"]
            p["cached"] = {"animation": key("anim", alias), **p.get("cached", {})}
            # keep payload section order preset, cached, computed
            a["payload"] = {k: p[k] for k in ("preset", "cached", "computed") if k in p}
            n += 1
print("animateBox actions now variant-driven:", n)

if game == "piranha":
    sb = gio["soundboard"]["default"]
    for name in ("nice", "bite", "underwater"):
        sb["hw_" + name] = f"https://res.cloudinary.com/liars-club/video/upload/audio/piranha/hw_{name}.mp3"
        for v, s in strings.items():
            s[key("snd", name)] = ("soundboard.hw_" if v == "Halloween" else "soundboard.") + name
    m = 0
    for a in walk_actions(raw):
        p = a.get("payload") or {}
        pre = p.get("preset") or {}
        lst = pre.get("sounds.list")
        if isinstance(lst, list) and len(lst) == 1 and lst[0] in ("soundboard.nice", "soundboard.bite", "soundboard.underwater"):
            name = lst[0].split(".")[1]
            del pre["sounds.list"]
            p.setdefault("computed", {})
            p["computed"] = {"sounds.list": S("createList", C("arg1", key("snd", name))), **p["computed"]}
            a["payload"] = {k: p[k] for k in ("preset", "cached", "computed") if k in p}
            m += 1
    assert m == 3, m
    print("sound actions now variant-driven:", m)

if game == "pitfall":
    base = "https://res.cloudinary.com/liars-club/image/upload/images/pitfall/"
    imgs = gio["images"]
    for alias, pid in (("background_hw", "hw_moon_wallpaper"), ("red_background_hw", "hw_moon_red"),
                       ("blue_background_hw", "hw_moon_blue")):
        assert strings["Halloween"][{"background_hw": "bgImg", "red_background_hw": "redBgImg",
                                     "blue_background_hw": "blueBgImg"}[alias]] == alias
        imgs[alias]["url"] = base + pid + ".jpg"
    print("Halloween backgrounds repointed")

assert n == {"pitfall": 3, "piranha": 3, "sketch_off": 1}[game], n
finish(game, raw)
