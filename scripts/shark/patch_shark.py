#!/usr/bin/env python3
"""Apply the 2026-09 art refresh to the Shark! files pulled from production.

Run once over freshly pulled game_jsons/shark.json + shark_cards.json; it is
idempotent, so re-running after a re-pull is fine.

Deck: nine unique shark faces (shark_1..9) instead of five with repeats. The
game's playerCountToSharks table needs 5/6/7/9 sharks for 3/4/5/6 players, so
every real player count now deals distinct sharks. Sets 7 and 8 are leftovers
(maxPlayers is 6) and keep their old sizes with the fewest repeats possible.

Game: wallpaper -> shark_background, hand + centre-widget background ->
shark_cards_background, per-player deck cardback -> card_back (was a flat
colour swatch), banner -> the "person" card.
"""
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = os.path.join(REPO, "game_jsons", "shark.json")
DECK = os.path.join(REPO, "game_jsons", "shark_cards.json")
DESCRIBE = os.path.join(REPO, "game_jsons", "shark_describe.json")

CDN = "https://res.cloudinary.com/liars-club/image/upload"
IMG = CDN + "/images/shark"
BACKGROUND = IMG + "/shark_background.png"
CARDS_BACKGROUND = IMG + "/shark_cards_background.png"
CARD_BACK = IMG + "/card_back.png"
# The games grid renders banners square; pad the portrait card out to 1:1 on
# the card's own predominant colour rather than cropping the swimmer or the
# SWIM caption.
BANNER = CDN + "/c_pad,w_1080,h_1080,b_auto:predominant/images/shark/person.png"

SHARK_COUNTS = {"3": 5, "4": 6, "5": 7, "6": 9, "7": 10, "8": 12}


def patch_deck():
    d = json.load(open(DECK))
    human = next(c for c in d["cards"] if c["name"] == "human")
    d["cards"] = [
        {"name": f"shark_{i}", "image": f"{IMG}/shark_{i}.png", "label": "Shark", "type": "shark"}
        for i in range(1, 10)
    ] + [human]
    for set_name, sharks in SHARK_COUNTS.items():
        old = d["sets"][set_name]
        counts = {}
        for i in range(sharks):
            k = f"shark_{i % 9 + 1}"
            counts[k] = counts.get(k, 0) + 1
        counts["human"] = old["human"]
        assert sum(v for k, v in old.items() if k != "human") == sharks, set_name
        d["sets"][set_name] = counts
    json.dump(d, open(DECK, "w"), indent=2)
    print("deck:", len(d["cards"]), "cards;", {k: sum(v.values()) for k, v in d["sets"].items()})


def patch_game():
    g = json.load(open(GAME))
    images = g["gameInitOptions"]["images"]
    images["wallpaper"]["url"] = BACKGROUND
    images["banner"]["url"] = BANNER
    images["card_back"] = {"url": CARD_BACK}
    g["visualSettings"]["cardHandBackgroundImage"] = CARDS_BACKGROUND

    hits = {"widget": 0, "cardback": 0, "tutorial": 0}

    def walk(node):
        if isinstance(node, dict):
            if node.get("key") == "createGenericCardWidget":
                node["payload"]["preset"]["backgroundImage"] = CARDS_BACKGROUND
                hits["widget"] += 1
            if node.get("key") == "createCustomDeck":
                comp = node.get("payload", {}).get("computed", {})
                if "cardback" in comp:
                    del comp["cardback"]
                    node["payload"].setdefault("preset", {})["cardback"] = "card_back"
                    hits["cardback"] += 1
                if node["payload"].get("preset", {}).get("cardback") == "card_back":
                    hits["cardback"] = max(hits["cardback"], 1)
            if node.get("key") == "createNotification":
                p = node.get("payload", {}).get("preset", {})
                if p.get("image") == "wave_cardback":
                    p["image"] = "card_back"
                    hits["tutorial"] += 1
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(g)
    assert hits["widget"] == 1 and hits["cardback"] == 1, hits
    json.dump(g, open(GAME, "w"), indent=2)
    print("game:", hits)


def patch_describe(prod_fields):
    d = {
        "name": prod_fields["name"],
        "demo": False,
        "parallel": bool(prod_fields.get("allowParallelGames", False)),
        "url": prod_fields["url"],
        "banner": BANNER,
        "description": prod_fields["description"],
        "rules": prod_fields["rules"],
        "tags": prod_fields["tags"],
    }
    json.dump(d, open(DESCRIBE, "w"), indent=2)
    print("describe: banner ->", BANNER)


if __name__ == "__main__":
    import sys
    patch_deck()
    patch_game()
    if len(sys.argv) > 1:
        patch_describe(json.load(open(sys.argv[1])))
