#!/usr/bin/env python3
"""Tests for build_trivia: every format the bank can describe builds a valid game.

  python3 trivia/test_build_trivia.py          # or: python3 -m unittest trivia/test_build_trivia.py

Offline: builds on template/trivia_base.json with batch 138's questions and assets
as fixtures, and runs documentation/validate_game_json.py on each result. The
validator baseline is the template's own counts (it carries 1 error and 7
warnings), so "same numbers" means no regression.
"""
import copy, json, os, re, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_trivia as bt

def load(path):
    with open(path) as f:
        return json.load(f)


TEMPLATE = load(bt.TEMPLATE)
ASSETS = load(os.path.join(HERE, "assets_138.json"))
BANK_138 = load(os.path.join(HERE, "questions_138.json"))
SCHEMA = load(os.path.join(HERE, "bank.schema.json"))
TMP = tempfile.mkdtemp(prefix="trivia_test_")


def validate(raw, name):
    path = os.path.join(TMP, name + ".json")
    with open(path, "w") as f:
        json.dump(raw, f, indent=1)
    _out, errs, warns = bt.validate(path)
    return errs, warns


BASELINE = validate(TEMPLATE, "template")


def studio_bank(n_cat=4, vetoes=1, per_round=None, timers=None, game=None):
    """A one-night bank the way Studio would produce it: no night/n fields.
    Built from 138's Friday questions; a 5th category is a renamed copy of the 4th."""
    b = {"images_folder": BANK_138["images_folder"], "audio_folder": BANK_138["audio_folder"],
         "format": {"vetoes": vetoes}, "rounds": []}
    src = copy.deepcopy(BANK_138["rounds"])
    while len(src) < n_cat:
        extra = copy.deepcopy(src[3])
        extra["round"], extra["category"] = len(src) + 1, "Extra %d" % (len(src) + 1)
        src.append(extra)
    for i, r in enumerate(src[:n_cat]):
        qs = [{k: v for k, v in q.items() if k not in ("night", "n")}
              for q in r["questions"] if q["night"] == "fri"]
        r["questions"] = qs[:per_round[i]] if per_round else qs
        if timers:
            r["timer"] = timers[i]
        b["rounds"].append(r)
    if game:
        b["game"] = game
    return b


def strings(raw):
    return raw["gameInitOptions"]["strings"]["Default"]


def groups(raw):
    return [g for x in raw["gameLoop"] for g in (x if isinstance(x, list) else [x])]


# ------------------------------------------------------------------ schema
def schema_errors(doc, schema=SCHEMA, root=SCHEMA, path="$"):
    """jsonschema when installed; otherwise a checker for exactly the keywords
    bank.schema.json uses."""
    try:
        import jsonschema
        return [e.message for e in jsonschema.Draft202012Validator(root).iter_errors(doc)] \
            if schema is root else []
    except ImportError:
        pass
    errs = []
    if "$ref" in schema:
        schema = root["$defs"][schema["$ref"].split("/")[-1]]
    types = schema.get("type")
    if types:
        py = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None),
              "integer": int}
        ok = any(isinstance(doc, py[t]) and not (t == "integer" and isinstance(doc, bool))
                 for t in (types if isinstance(types, list) else [types]))
        if not ok:
            return ["%s: not %s" % (path, types)]
    if "enum" in schema and doc not in schema["enum"]:
        errs.append("%s: %r not in %s" % (path, doc, schema["enum"]))
    if isinstance(doc, str):
        if len(doc) < schema.get("minLength", 0) or len(doc) > schema.get("maxLength", 10 ** 9):
            errs.append("%s: length %d" % (path, len(doc)))
        if "pattern" in schema and not re.search(schema["pattern"], doc):
            errs.append("%s: does not match %s" % (path, schema["pattern"]))
    if isinstance(doc, int) and not isinstance(doc, bool):
        if doc < schema.get("minimum", -10 ** 9) or doc > schema.get("maximum", 10 ** 9):
            errs.append("%s: %d out of range" % (path, doc))
    if isinstance(doc, list):
        if len(doc) < schema.get("minItems", 0) or len(doc) > schema.get("maxItems", 10 ** 9):
            errs.append("%s: %d items" % (path, len(doc)))
        if schema.get("uniqueItems") and len({json.dumps(x) for x in doc}) != len(doc):
            errs.append("%s: items repeat" % path)
        for i, x in enumerate(doc):
            errs += schema_errors(x, schema.get("items", {}), root, "%s[%d]" % (path, i))
    if isinstance(doc, dict):
        props = schema.get("properties", {})
        errs += ["%s: missing %s" % (path, k) for k in schema.get("required", []) if k not in doc]
        if schema.get("additionalProperties") is False:
            errs += ["%s: unexpected %s" % (path, k) for k in doc if k not in props]
        for k, v in doc.items():
            if k in props:
                errs += schema_errors(v, props[k], root, "%s.%s" % (path, k))
    return errs


class Schema(unittest.TestCase):
    def test_every_existing_bank_passes(self):
        for f in sorted(os.listdir(HERE)):
            if re.fullmatch(r"questions_\d+\.json", f):
                with self.subTest(bank=f):
                    self.assertEqual(schema_errors(load(os.path.join(HERE, f))), [])

    def test_studio_banks_pass(self):
        b = studio_bank(5, 2, timers=[20, 30, 40, 50, 60],
                        game={"name": "Office Trivia Night", "banner": "cat_3", "password": None})
        b["rounds"][2]["questions"][0]["options"] = ["Kelvin", "Celsius"]
        self.assertEqual(schema_errors(b), [])

    def test_bad_banks_fail(self):
        cases = {
            "no rounds": lambda b: b.pop("rounds"),
            "unknown field": lambda b: b["rounds"][0]["questions"][0].update(colour="red"),
            "timer too short": lambda b: b["rounds"][0].update(timer=5),
            "one option": lambda b: b["rounds"][0]["questions"][0].update(options=["x"]),
            "repeated option": lambda b: b["rounds"][0]["questions"][0].update(options=["x", "x"]),
            "long name": lambda b: b.update(game={"name": "x" * 41}),
            "placeholder in name": lambda b: b.update(game={"name": "Quiz ($1)"}),
            "six categories": lambda b: b["rounds"].extend(copy.deepcopy(b["rounds"][:2])),
        }
        for why, spoil in cases.items():
            with self.subTest(why):
                b = studio_bank()
                spoil(b)
                self.assertNotEqual(schema_errors(b), [], why)


# ------------------------------------------------------------------ builds
FORMATS = {
    # name: (categories, vetoes, questions per category, timers)
    "classic 4 categories, 1 veto": (4, 1, None, None),
    "3 categories, no veto, uneven": (3, 0, [5, 8, 10], [30, 45, 90]),
    "5 categories, 2 vetoes": (5, 2, None, [20, 30, 40, 50, 60]),
    "4 categories, no veto": (4, 0, None, None),
    "2 categories, 1 veto, 1 round": (2, 1, [3, 7], None),
}


class Formats(unittest.TestCase):
    def check(self, bank, name, night=None):
        raw, _notes = bt.build_game(bank, ASSETS, TEMPLATE, night)
        again, _ = bt.build_game(bank, ASSETS, raw, night)
        self.assertEqual(again, raw, "building twice changed the game")
        self.assertEqual(validate(raw, re.sub(r"\W+", "_", name)), BASELINE, "validator regression")
        return raw

    def test_formats(self):
        for name, (n_cat, vetoes, per_round, timers) in FORMATS.items():
            with self.subTest(name):
                bank = studio_bank(n_cat, vetoes, per_round, timers)
                raw = self.check(bank, name)
                d = strings(raw)
                played = n_cat - vetoes
                by_name = {g["name"]: g for g in groups(raw)}
                veto = by_name.get(bt.VETO_VOTE)
                if vetoes:
                    self.assertEqual(veto["repeat"]["qnt"], vetoes)
                    self.assertEqual(len(d["vetoPrompts"]), vetoes)
                else:
                    self.assertIsNone(veto, "no veto vote when vetoes = 0")
                self.assertEqual(raw["playersWinCondition"]["gameOverCondition"],
                                 bt._sel("greaterThan", bt._c("arg1", "round"), bt._p("arg2", played)))
                self.assertEqual(d["fmtLine4"].count("<b>"), played)
                counts = [len(d[k]) for k in d["categoryMapping"].values()]
                self.assertEqual(counts, per_round or [10] * n_cat)
                self.assertEqual(list(d["categoryTimers"].values()), timers or [60] * n_cat)
                text = json.dumps(raw)
                for gone in ("playoff", "gameEndsEarly", "timeForPlayoffs", "round6Questions"):
                    self.assertNotIn(gone, text)
                for act in (by_name["Answer round questions"]["actions"][7],
                            by_name["Answer question"]["actions"][0]):
                    self.assertEqual(act["payload"]["cached"]["duration"], "roundTimer")
                    self.assertNotIn("duration", act["payload"]["preset"])

    def test_weekly_two_night_bank(self):
        """Ankit's bank, one night at a time, on the template."""
        for night in ("fri", "sat"):
            with self.subTest(night):
                raw = self.check(BANK_138, "weekly_" + night, night)
                self.assertTrue(all(len(v) == 10 for k, v in strings(raw).items()
                                    if re.fullmatch(r"round\d+Questions", k)))

    def test_multiple_choice(self):
        bank = studio_bank()
        for i, q in enumerate(bank["rounds"][2]["questions"]):
            q["options"] = ["Decoy %d" % k for k in range(3)]
            q["options"].insert(i % 4, q["answer"])
        raw = self.check(bank, "multiple_choice")
        d = strings(raw)
        mc = d[d["categoryMapping"][bank["rounds"][2]["category"]]]
        typed = d[d["categoryMapping"][bank["rounds"][0]["category"]]]
        self.assertTrue(all(q["m"] == src["options"] for q, src in zip(mc, bank["rounds"][2]["questions"])))
        self.assertFalse(any("m" in q for q in typed))

    def test_identity_and_password(self):
        bank = studio_bank(game={"name": "Office Trivia Night", "banner": "cat_3",
                                 "wallpaper": "cat_5", "password": "Hunter2"})
        raw = self.check(bank, "identity")
        d, img = strings(raw), raw["gameInitOptions"]["images"]
        self.assertEqual(d["welcomeToAnkitS"], "Welcome to Office Trivia Night!")
        self.assertEqual(d["ankitSTriviaNight"], "Office Trivia Night, Round ($1)")
        self.assertTrue(img["banner"]["url"].endswith("/trivia_138/cat_3.jpg"))
        self.assertTrue(img["wallpaper"]["url"].endswith("/trivia_138/cat_5.jpg"))
        step = bt._password_step(raw)
        self.assertIn("hunter2", json.dumps(step))       # compared lowercase
        bank["game"]["password"] = None
        raw2, _ = bt.build_game(bank, ASSETS, raw)
        self.assertIsNone(bt._password_step(raw2))
        self.assertEqual(raw2["beforeLoopActions"], TEMPLATE["beforeLoopActions"])

    def test_template_is_neutral(self):
        d = strings(TEMPLATE)
        self.assertFalse([k for k in d if re.fullmatch(r"round\d+Questions", k)])
        self.assertIsNone(bt._password_step(TEMPLATE))
        shown = " ".join(s for s in bt._strings(TEMPLATE) if s not in bt.TITLE_STRINGS).lower()
        self.assertNotIn("ankit", shown)


class Rejected(unittest.TestCase):
    def rejects(self, bank, words):
        with self.assertRaises(SystemExit) as e:
            bt.build_game(bank, ASSETS, TEMPLATE)
        self.assertIn(words, str(e.exception))

    def test_bad_banks(self):
        def edit(f):
            b = studio_bank()
            f(b)
            return b
        q0 = lambda b: b["rounds"][2]["questions"][0]
        cases = [
            (edit(lambda b: q0(b).update(options=["A", "B"])), "not one of the options"),
            (edit(lambda b: q0(b).update(options=[q0(b)["answer"]] * 2)), "options repeat"),
            (edit(lambda b: q0(b).update(image="no_such_picture")), "no_such_picture"),
            (edit(lambda b: b.update(game={"banner": "no_such_banner"})), "no_such_banner"),
            (edit(lambda b: b["format"].update(vetoes=4)), "leaves no round"),
            (edit(lambda b: b["rounds"][1].update(category=b["rounds"][0]["category"])), "repeat"),
            (edit(lambda b: b["rounds"][0].update(timer=5)), "timer"),
            (edit(lambda b: b["rounds"][0].update(questions=[])), "no questions"),
            (edit(lambda b: b.pop("audio_folder")), "audio_folder"),
            (edit(lambda b: b.update(game={"name": "x" * 41})), "1-40"),
        ]
        for bank, words in cases:
            with self.subTest(words):
                self.rejects(bank, words)


if __name__ == "__main__":
    unittest.main(verbosity=2)
