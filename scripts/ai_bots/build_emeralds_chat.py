#!/usr/bin/env python3
"""Emeralds (prod 46685842): turn on AI bot chat.

- gameInitOptions.aiBotChat = true  -> bots answer when mentioned by name in the common chat.
- aiBotContext.chat on the two playCards (lead / follow) and the Topaz steal vote, so bots
  sometimes comment after their own move. aiBotContext.enabled stays FALSE: moves stay random.
  (Ankit is testing whether chat fires when the move itself is random.)

Usage: build_emeralds_chat.py <prod_raw.json> <out.json>
Saves the untouched raw to prod_backups/emeralds.pre_chat.json the first time.
"""
import json, shutil, sys
from pathlib import Path
from common import FREE_TEXT_RULE

HERE = Path(__file__).resolve().parent

RULES = ("Emeralds is a trick-taking card game. Follow the led suit if you can; the highest card of the led suit "
         "wins the trick. Each suit has a power: Emerald gives +20 points, Ruby +10, Sapphire +5 and locks your "
         "score so it never drops below that, and Topaz lets the trick winner steal up to 15 points from one player.")
SECRET = " Never reveal or hint at the other cards in your hand."

# 2026-11-26 v2: chat never fired with enabled:false, so the three actions are now AI moves
# (same models as BLANK in 4 Words / Rhyme Time). The move goals are deliberately simple:
# the point is testing chat, not strong play.
MODEL = "deepseek/deepseek-v4-pro-0813"
VISION_MODEL = "xiaomi/mimo-v2.6-pro"

MOVE = {
    "lead": RULES + " You are leading this trick, so you choose the suit and everyone must follow it if they can. "
            "Lead a high Emerald or Ruby if you have one; otherwise lead your highest card.",
    "follow": RULES + " Play a card into this trick. If you can win it, play your highest card of the led suit; "
              "if you can't win it, play your lowest card.",
    "topaz": RULES + " You won a Topaz trick: pick one player to steal up to 15 points from. Pick the player with "
             "the most points, but skip anyone whose locked score would stop them dropping that far.",
}

CHAT = {
    "lead": {"probability": 0.3, "maxLength": 100, "goal": RULES +
             " You just led this trick. Say one short line, in character, about the suit you led or what you hope "
             "to win with it." + SECRET + FREE_TEXT_RULE},
    "follow": {"probability": 0.2, "maxLength": 100, "goal": RULES +
               " You just played a card into this trick. Say one short line, in character, reacting to the trick: "
               "whether you think you can win it, or what you were stuck playing." + SECRET + FREE_TEXT_RULE},
    "topaz": {"probability": 0.6, "maxLength": 100, "goal": RULES +
              " You won a Topaz trick and just chose whose points to steal. Say one short, playful line, in "
              "character, to the player you are robbing. Keep it friendly." + FREE_TEXT_RULE},
}


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def add(action, which):
    pre = action["payload"].setdefault("preset", {})
    assert "aiBotContext" not in pre, "already has aiBotContext"
    pre["aiBotContext"] = {"enabled": True, "goal": MOVE[which], "chat": dict(CHAT[which])}


def main(src, dst):
    """src is ignored once the pre-chat backup exists: always build from the untouched original."""
    bk = HERE / "prod_backups/emeralds.pre_chat.json"
    if not bk.exists():
        shutil.copy(src, bk)
        print("backup ->", bk)
    raw = json.load(open(bk))
    gio = raw["gameInitOptions"]
    gio["aiBotChat"] = True
    gio["aiBotModel"] = MODEL
    gio["aiBotVisionModel"] = VISION_MODEL
    done = []
    for blk in walk(raw):
        if not isinstance(blk.get("actions"), list):
            continue
        name = blk.get("name")
        for a in blk["actions"]:
            if not isinstance(a, dict):
                continue
            if a.get("key") == "playCards" and name == "First Player":
                add(a, "lead"); done.append("lead")
            elif a.get("key") == "playCards" and name == "Other players":
                add(a, "follow"); done.append("follow")
            elif a.get("key") == "createVote" and name == "Topaz":
                add(a, "topaz"); done.append("topaz")
    assert sorted(done) == ["follow", "lead", "topaz"], done
    json.dump(raw, open(dst, "w"), indent=1, ensure_ascii=False)
    print("added chat to:", done, "->", dst)


if __name__ == "__main__":
    main(*sys.argv[1:3])
