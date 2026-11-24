#!/usr/bin/env python3
"""Search Freesound (CC0 only) for Nothing to Declare sound candidates and print the top hits per slot:
title, id_user, duration, downloads. Pick by ear/title, then list the picks in gen_ntd_media.py.

  python3 scripts/nothing_to_declare/find_sounds.py [slot ...]
"""
import html
import re
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0 Safari/537.36"}

SLOTS = {
    "officer": ["police whistle", "airport announcement chime", "ding dong chime"],
    "packed": ["suitcase zipper", "zipper", "suitcase close"],
    "declared": ["rubber stamp", "stamp paper"],
    "waved": ["cash register", "ka-ching", "coins"],
    "honest": ["success fanfare", "tada", "victory short"],
    "busted": ["police siren short", "alarm buzzer", "siren"],
    "opened": ["suitcase open", "latch open", "clasp"],
    "reveal": ["drum roll", "reveal"],
    "bribe": ["coin drop", "coins jingle"],
}


def search(q):
    params = urllib.parse.urlencode({"q": q, "f": 'license:"Creative Commons 0"', "s": "Downloads (most first)"})
    req = urllib.request.Request("https://freesound.org/search/?" + params, headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


def parse(page):
    out = []
    for block in page.split('class="bw-search__result')[1:]:
        mp3 = re.search(r'data-mp3="([^"]+)"', block)
        dur = re.search(r'data-duration="([^"]+)"', block)
        title = re.search(r'aria-label="([^"]+)"', block)
        dl = re.search(r'(\d[\d,]*) downloads?', block)
        if not mp3:
            continue
        sid = re.search(r"/(\d+_\d+)-lq\.mp3", mp3.group(1))
        out.append((html.unescape(title.group(1)) if title else "?", sid.group(1) if sid else mp3.group(1),
                    float(dur.group(1)) if dur else -1, dl.group(1) if dl else "?"))
    return out


def main():
    for slot in sys.argv[1:] or list(SLOTS):
        for q in SLOTS[slot]:
            try:
                hits = parse(search(q))
            except Exception as e:
                print(slot, q, "failed", e)
                continue
            print("==", slot, "|", q)
            for t, sid, d, dl in hits[:8]:
                print("   %-60s %-18s %5.1fs %s" % (t[:60], sid, d, dl))
            time.sleep(2.5)


if __name__ == "__main__":
    main()
