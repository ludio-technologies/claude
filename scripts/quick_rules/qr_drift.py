#!/usr/bin/env python3
"""Which Quick Rules carousels are out of date?

A carousel is a picture of the game at the moment it was made. When the game changes
(rulebook, game logic, decks, card art, banner, wallpaper), its slides may need redoing.
This keeps a fingerprint per carousel in baseline/<slug>.json and compares it to prod.

    qr_drift.py check  [slug ...]    # default: every carousel on prod; read-only
    qr_drift.py snapshot slug ...    # record "slides match the game as it is now"
    qr_drift.py snapshot --all       #   (publish.sh runs this after a successful upload)
    qr_drift.py forget-art slug ...  # clear cached copies of its images before re-rendering

`check` prints, per carousel, what changed since its snapshot:
  RULEBOOK      setup.rules text changed (lists the sections that changed)
  GAME          a part of the game JSON changed (gameLoop, beforeLoopActions, ...)
  SETUP         banner / description changed
  DECK          a deck the game creates changed (cards added, removed or edited)
  ART CHANGED   an image the slides use has new bytes at the same URL
  ART GONE      an image the slides use is no longer referenced by the game or its decks
A change is a prompt to look, not proof the slides are wrong: open the slide script,
compare, fix, then `publish.sh <slug>` (which re-uploads to the same URLs and re-snapshots).

Never prints setup fields other than the ones above (the setup API also returns account data).
"""
import concurrent.futures as cf
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "baseline"
QR = re.compile(r"/images/quick_rules/([a-z0-9_]+)/")
URL = re.compile(r"https://res\.cloudinary\.com/liars-club/image/upload/[^\"'\s)\\]+")


def get(url):
    return json.load(urllib.request.urlopen(url, timeout=120))


def sha(obj):
    data = obj if isinstance(obj, bytes) else json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha1(data).hexdigest()[:16]


def tiny(url):
    """Hash of a small fixed rendition: same bytes in -> same hash; cheap to fetch."""
    small = url.replace("/image/upload/", "/image/upload/w_64,c_limit,f_png/", 1)
    try:
        return sha(urllib.request.urlopen(small, timeout=60).read())
    except Exception as e:  # deleted or broken image
        return f"ERROR {getattr(e, 'code', e)}"


def live():
    """slug -> list of (setup without creator), decks by name"""
    by_slug = {}
    for s in get("https://try.ludio.gg/api/setup"):
        s.pop("creator", None)
        m = QR.search(" ".join(s.get("quickRules") or []))
        if m:
            by_slug.setdefault(m.group(1), []).append(s)
    decks = {}
    for d in get("https://try.ludio.gg/api/deck"):
        name = (d.get("script") or {}).get("name")
        if name:
            decks[name] = d["script"]
    return by_slug, decks


def game_decks(raw, decks):
    t = json.dumps(raw, ensure_ascii=False)
    return {n: decks[n] for n in decks if f'"{n}"' in t}


def slide_urls(slug):
    """images the slides use: recorded at render time, plus any URL written in the script"""
    urls = set()
    used = HERE / "out" / slug / "assets_used.json"
    if used.exists():
        urls |= set(json.loads(used.read_text()))
    script = HERE / f"{slug}_quick_rules.py"
    if script.exists():
        urls |= {u for u in URL.findall(script.read_text()) if "/quick_rules/" not in u}
    listed = BASE / f"{slug}.art.txt"  # hand-kept list for scripts with their own loaders
    if listed.exists():
        urls |= {ln.strip() for ln in listed.read_text().splitlines() if ln.startswith("https://")}
    return sorted(urls)


def fingerprint(setups, decks, slug, with_art=True):
    s = setups[0]  # all setups sharing a carousel get the same check; the first is the model
    raw = s.get("raw") or {}
    fp = {
        "slug": slug,
        "setups": {x["id"]: x["name"] for x in setups},
        "rules": {(sec.get("name") or "?") + " / " + (c.get("title") or "?"): sha(c)
                  for sec in s.get("rules") or [] for c in sec.get("content") or []},
        "game": {k: sha(v) for k, v in raw.items()},
        "setup": {"banner": s.get("banner"), "description": sha(s.get("description"))},
        "decks": {n: sha(v) for n, v in game_decks(raw, decks).items()},
        "slides": len(s.get("quickRules") or []),
    }
    if with_art:
        urls = slide_urls(slug)
        with cf.ThreadPoolExecutor(16) as ex:
            fp["art"] = dict(zip(urls, ex.map(tiny, urls)))
        # images the game named literally at snapshot time. Others are built at runtime
        # (e.g. "walk_($1).png") or borrowed from a sister game, so "gone" can't be judged
        gdecks = game_decks(raw, decks)
        fp["linked"] = [u for u in urls if referenced(u, s, gdecks)]
    return fp


def referenced(url, setup, decks):
    path = url.split("/image/upload/", 1)[1]
    path = re.sub(r"^v\d+/", "", path).rsplit(".", 1)[0]
    blob = json.dumps([setup.get("raw"), setup.get("banner"), setup.get("description")] + list(decks.values()), ensure_ascii=False)
    return path in blob


def snapshot(slugs, by_slug, decks):
    BASE.mkdir(exist_ok=True)
    for slug in slugs:
        if slug not in by_slug:
            print(f"{slug}: no prod setup has this carousel yet, skipped")
            continue
        fp = fingerprint(by_slug[slug], decks, slug)
        (BASE / f"{slug}.json").write_text(json.dumps(fp, indent=1, ensure_ascii=False) + "\n")
        print(f"{slug}: snapshot saved ({len(fp['art'])} images, {len(fp['decks'])} decks)")


def check(slugs, by_slug, decks):
    stale, clean, missing = [], [], []
    for slug in slugs:
        base_file = BASE / f"{slug}.json"
        if slug not in by_slug:
            print(f"{slug}: no prod setup has this carousel")
            continue
        if not base_file.exists():
            missing.append(slug)
            continue
        old = json.loads(base_file.read_text())
        new = fingerprint(by_slug[slug], decks, slug, with_art=False)
        notes = []
        ch = [k for k in set(old["rules"]) | set(new["rules"]) if old["rules"].get(k) != new["rules"].get(k)]
        if ch:
            notes.append("RULEBOOK " + "; ".join(sorted(ch)))
        ch = [k for k in set(old["game"]) | set(new["game"]) if old["game"].get(k) != new["game"].get(k)]
        if ch:
            notes.append("GAME " + ", ".join(sorted(ch)))
        ch = [k for k in old["setup"] if old["setup"][k] != new["setup"].get(k)]
        if ch:
            notes.append("SETUP " + ", ".join(ch))
        ch = [k for k in set(old["decks"]) | set(new["decks"]) if old["decks"].get(k) != new["decks"].get(k)]
        if ch:
            notes.append("DECK " + ", ".join(sorted(ch)))
        setup, gdecks = by_slug[slug][0], game_decks(by_slug[slug][0].get("raw") or {}, decks)
        urls = list(old.get("art", {}))
        with cf.ThreadPoolExecutor(16) as ex:
            now = dict(zip(urls, ex.map(tiny, urls)))
        linked = set(old.get("linked", []))
        for u in urls:
            if now[u] != old["art"][u]:
                notes.append(f"ART CHANGED {u}")
            elif u in linked and not referenced(u, setup, gdecks):
                notes.append(f"ART GONE {u}")
        new_setups = {x["id"]: x["name"] for x in by_slug[slug]}
        if new_setups != old["setups"]:
            notes.append(f"SETUPS now {sorted(new_setups.values())}")
        (stale if notes else clean).append(slug)
        if notes:
            print(f"\n{slug} ({', '.join(new_setups.values())})")
            for n in notes:
                print("   ", n)
    print(f"\n{len(clean)} up to date, {len(stale)} to review: {' '.join(stale)}")
    if missing:
        print(f"no snapshot yet (run snapshot): {' '.join(missing)}")


def forget_art(slugs):
    """art() caches each image on disk by URL, so an image replaced at the same URL would
    be re-rendered from the stale copy. Delete the cached copies this carousel uses."""
    art_dir = HERE / "cache" / "art"
    for slug in slugs:
        gone = 0
        for url in slide_urls(slug):
            for w in range(8, 2049):
                p = art_dir / (hashlib.sha1(f"{url}|{w}".encode()).hexdigest() + ".png")
                if p.exists():
                    p.unlink()
                    gone += 1
        print(f"{slug}: {gone} cached images cleared")


if __name__ == "__main__":
    cmd, args = (sys.argv[1:2] or ["check"])[0], sys.argv[2:]
    if cmd == "forget-art":
        sys.exit(forget_art(args))
    by_slug, decks = live()
    slugs = sorted(by_slug) if (not args or args == ["--all"]) else args
    if cmd == "snapshot":
        if not args:
            sys.exit("snapshot needs slugs or --all")
        snapshot(slugs, by_slug, decks)
    elif cmd == "check":
        check(slugs, by_slug, decks)
    else:
        sys.exit(__doc__)
