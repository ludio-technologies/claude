"""One Word (all variants): both createInput actions become createKeyboard.

- Clue (giver types one word): private keyboard, scope player, max 24 letters.
- Guess (the active guessing team answers): scope team as before, the rest of the room watches read-only (viewers).
- Keyboards have no proven sound, so each reminder moves onto an emptyAction just before the keyboard.
- vertical / maxCount are createInput-only: maxCount 24 -> maxLetters 24, vertical dropped.
- Image row: the keyboard needs a transparent setImagesRow of 170 (Ankit's value). Add one to beforeLoopActions and
  lift the game-point (140) and round-end (10) rows to 170, so it is 170 whenever a keyboard can be up."""
import copy
from common import load, finish, walk_actions, C, X, S

raw = load("one_word")


def keyboard(a, viewers=None):
    p = a["payload"]
    pre, cmp = p["preset"], p["computed"]
    sound = {"key": "emptyAction",
             "payload": {"preset": {"sounds.waitForSoundEnd": pre.pop("sounds.waitForSoundEnd"),
                                    "sounds.list": pre.pop("sounds.list")},
                         "computed": {"playList.0": cmp.pop("playList.0")}}}
    assert pre.pop("vertical") is True
    pre["maxLetters"] = pre.pop("maxCount")
    if viewers is not None:
        cmp["viewers"] = viewers
    a["key"] = "createKeyboard"
    return sound


done = 0
for g in raw["gameLoop"]:
    for grp in (g if isinstance(g, list) else [g]):
        acts = grp.get("actions", [])
        for i, a in enumerate(list(acts)):
            if a.get("key") != "createInput":
                continue
            if grp["name"] == "Clue":
                assert a["payload"]["preset"]["private"] is True
                snd = keyboard(a)
            elif grp["name"] == "Show clue and guess":
                assert a["payload"]["preset"]["scope"] == "team"
                snd = keyboard(a, S("listsSubtract", C("list1", "players"), C("list2", "guessers")))
            else:
                raise SystemExit("unexpected createInput in " + grp["name"])
            acts.insert(acts.index(a), snd)
            done += 1
assert done == 2, done

rows = 0
for a in walk_actions(raw):
    if a["key"] == "setImagesRow":
        assert a["payload"]["preset"]["images"] == ["transparent"]
        a["payload"]["preset"]["maxHeight"] = 170
        rows += 1
bl = raw["beforeLoopActions"]
bl.insert(len(bl), {"key": "setImagesRow", "payload": {"preset": {"maxHeight": 170, "images": ["transparent"]}}})
print("keyboards:", done, "| image rows lifted to 170:", rows, "+1 in beforeLoopActions")
assert not any(a["key"] == "createInput" for a in walk_actions(raw))
finish("one_word", raw)
