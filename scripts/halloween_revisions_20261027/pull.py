"""Pull the 7 staging setups we're revising into hw2/before_<game>.json and summarise their Halloween variant."""
import json, os, sys, urllib.request
D = os.path.dirname(os.path.abspath(__file__))
STG = "https://ptr.ludio.gg"
GAMES = {
    "pitfall": "62cc055f-d851-4bcf-a3ea-c9e0e4345c64",
    "piranha": "c83f16ac-38d8-4227-8cc7-b5955eb5e679",
    "definitely": "9a5a4347-4beb-47cc-9afb-c60cb818c77f",
    "one_word": "ad094f49-31bb-44dd-b50f-491cecf8bff4",
    "photocopy": "d3f0ef35-ee8f-4b9f-9789-fed833c67ad1",
    "sketch_off": "294bbc51-0c8f-47ea-adfb-66d2b3bbe896",
    "rainbow_blackjack": "d7aad5d4-5295-400a-b9e7-230d0136acb1",
}


def get(path):
    req = urllib.request.Request(STG + path, headers={"User-Agent": "Mozilla/5.0"})
    return json.load(urllib.request.urlopen(req, timeout=120))


if __name__ == "__main__":
    for g, sid in GAMES.items():
        s = get(f"/api/setup/{sid}")
        json.dump(s, open(f"{D}/before_{g}.json", "w"), indent=1, ensure_ascii=False)
        gio = s["raw"]["gameInitOptions"]
        st = gio.get("strings") or {}
        hw = st.get("Halloween", {})
        dflt = st.get("Default", {})
        print(f"\n===== {g} ({s.get('name')}) updated {s.get('updatedAt')}")
        print("  variants:", list(st))
        print("  Halloween keys:", sorted(hw))
        print("  keys differing from Default:", sorted(k for k in hw if hw.get(k) != dflt.get(k)))
        print("  animations:", sorted(gio.get("animations", {}) or {}))
        print("  sounds:", sorted(gio.get("sounds", {}) or {}))
