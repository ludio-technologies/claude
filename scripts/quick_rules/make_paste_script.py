#!/usr/bin/env python3
"""Build a script Ankit can paste into the try.ludio.gg/admin console when the Chrome
extension is unavailable. Read-only on prod; writes cache/ludio_apply.js.

One save per game: quickRules (only if empty) and corrected rulebooks (only if the rulebook
is still exactly the text that was checked). Pasting it only PREVIEWS; ludioApply() saves.
"""
import importlib.util, io, contextlib, json, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "https://res.cloudinary.com/liars-club/image/upload/images/quick_rules/"
index = {r["slug"]: r for r in json.load(open(HERE / "cache/dossiers/_index.json"))}
sys.path.insert(0, str(HERE))
import waves  # noqa: E402


def load(name):
    """import a rulebook_fixes module without running a command"""
    argv, sys.argv = sys.argv, [name, "none"]
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(m)
    sys.argv = argv
    return m


f1, f2, f3, f4 = (load(n) for n in ("rulebook_fixes", "rulebook_fixes2", "rulebook_fixes3", "rulebook_fixes4"))
FIX = {}
for slug in f1.FIX:
    FIX[slug] = lambda r, s=slug: f1.apply(r, f1.FIX[s])
for slug in f2.RULES:
    FIX[slug] = lambda r, s=slug: f2.apply_rules(r, f2.RULES[s])
for slug in f3.RULES:
    FIX[slug] = lambda r, s=slug: f3.apply(r, f3.RULES[s])
for slug in f4.SLUGS:
    assert slug not in FIX, slug
    FIX[slug] = lambda r, s=slug: f4.apply(s, r)

setups = {s["id"]: s for s in json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup"))}
games, nq, nr = [], 0, 0
for slug in waves.DONE + [g for w in waves.WAVES.values() for g in w.split()]:
    s = setups[index[slug]["id"]]
    g = {"id": s["id"], "name": s["name"]}
    if not s.get("quickRules"):
        n = len(list((HERE / "out" / slug).glob(f"{slug}_[0-9]*.gif")))
        assert n, slug
        g["quickRules"] = [f"{BASE}{slug}/{slug}_{i}.gif" for i in range(1, n + 1)]
        nq += 1
    if slug in FIX:
        g["oldRules"], g["rules"] = s["rules"], FIX[slug](s["rules"])
        assert g["oldRules"] != g["rules"], slug
        nr += 1
    if len(g) > 2:
        games.append(g)

JS = r"""// Ludio: Quick Rules carousels + rulebook corrections. Pasting this only previews.
// To save:  ludioApply()
(() => {
  const games = __GAMES__;
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const check = async (g) => {
    const s = await fetch(__HOST__ + '/api/setup/' + g.id).then((r) => r.json());
    if (s.name !== g.name) return {skip: 'name changed'};
    const body = {}, notes = [];
    if (g.quickRules) { if ((s.quickRules || []).length) notes.push('already has Quick Rules'); else body.quickRules = g.quickRules; }
    if (g.rules) { if (!same(s.rules, g.oldRules)) notes.push('rulebook changed since it was checked'); else body.rules = g.rules; }
    return {body, notes};
  };
  const run = async (save) => {
    const tally = {quickRules: 0, rulebooks: 0, saved: 0}, problems = [];
    for (const g of games) {
      const c = await check(g);
      if (c.skip) { problems.push(g.name + ': ' + c.skip); continue; }
      c.notes.forEach((n) => problems.push(g.name + ': ' + n));
      if (!Object.keys(c.body).length) continue;
      if (save) {
        const r = await fetch('/api/setup/' + g.id, {method: 'PATCH', headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + localStorage.getItem('token')}, body: JSON.stringify(c.body)});
        if (!r.ok) { problems.push(g.name + ': save failed, ' + r.status); if (r.status === 401) break; continue; }
        tally.saved++;
      }
      if (c.body.quickRules) tally.quickRules++;
      if (c.body.rules) tally.rulebooks++;
    }
    console.log((save ? 'SAVED ' : 'PREVIEW (nothing saved) ') + JSON.stringify(tally));
    console.log(problems.length ? 'Skipped or failed:\n' + problems.join('\n') : 'No problems.');
    if (!save) console.log('To save, type:  ludioApply()');
    return tally;
  };
  globalThis.ludioApply = () => run(true);
  return run(false);
})();
"""
body = JS.replace("__GAMES__", json.dumps(games, ensure_ascii=False, separators=(",", ":")))
(HERE / "cache/ludio_apply.js").write_text(body.replace("__HOST__", "''"), encoding="utf-8")
# the dry run must never be able to save: same code with ludioApply and PATCH removed
dry = body.replace("__HOST__", "'https://try.ludio.gg'").replace("globalThis.ludioApply = () => run(true);", "")
dry = dry.replace("method: 'PATCH'", "method: 'DISABLED'")
(HERE / "cache/ludio_dry.js").write_text(dry, encoding="utf-8")
print(len(games), "games:", nq, "carousels,", nr, "rulebooks;", len(body) // 1024, "KB")
