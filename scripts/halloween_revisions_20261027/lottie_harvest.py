"""Harvest free LottieFiles candidates per keyword: slug, title, poster image, .lottie / .json URLs.
usage: lottie_harvest.py kw1 kw2 ... -> lot/harvest.json (appends) ; prints counts"""
import json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lot")
os.makedirs(D, exist_ok=True)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
PER = 10


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40).read().decode("utf-8", "replace")


def detail(slug):
    try:
        t = get("https://lottiefiles.com/" + slug)
    except Exception as e:
        return None
    og = re.search(r'property="og:image"\s+content="([^"]+)"', t) or re.search(r'content="([^"]+)"\s+property="og:image"', t)
    lot = re.findall(r'https://assets-v2\.lottiefiles\.com/a/[A-Za-z0-9/_-]+\.lottie', t)
    js = re.findall(r'https://assets[0-9-]*\.lottiefiles\.com/[A-Za-z0-9/_.-]+\.json', t)
    title = re.search(r"<title>([^<]+)</title>", t)
    return {"slug": slug, "title": title.group(1) if title else slug, "poster": og.group(1) if og else None,
            "lottie": lot[0] if lot else None, "json": js[0] if js else None}


path = f"{D}/harvest.json"
data = json.load(open(path)) if os.path.exists(path) else {}
for kw in sys.argv[1:]:
    try:
        t = get(f"https://lottiefiles.com/free-animations/{kw}")
    except Exception as e:
        print(kw, "FAIL", e)
        continue
    slugs = []
    for s in re.findall(r"free-animation/[A-Za-z0-9-]+", t):
        if s not in slugs:
            slugs.append(s)
    with ThreadPoolExecutor(8) as ex:
        rows = [r for r in ex.map(detail, slugs[:PER]) if r and r["lottie"]]
    data[kw] = rows
    print(kw, len(slugs), "slugs ->", len(rows), "with .lottie;", sum(1 for r in rows if r["poster"]), "posters")
json.dump(data, open(path, "w"), indent=1)
