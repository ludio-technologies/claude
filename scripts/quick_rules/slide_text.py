#!/usr/bin/env python3
"""Print the player-facing text baked into each game's Quick Rules slides, for auditing
against the live game. Usage: slide_text.py <slug> [<slug> ...] | --wave 1A"""
import ast, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP = re.compile(r"^(#[0-9a-fA-F]{3,8}|https?://|[\w/.-]+\.(png|jpg|gif|ttf|otf|json)|[a-z_0-9]+|[A-Z_0-9]+|rgba?\(.*)$")


def texts(slug):
    tree = ast.parse((HERE / f"{slug}_quick_rules.py").read_text())
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            s = n.value.strip()
            if len(s) > 2 and not SKIP.match(s) and " " in s or (s[:1].isupper() and len(s) > 2 and not SKIP.match(s)):
                if s not in out and not s.startswith(('"""', 'Usage')):
                    out.append(s)
    # drop the module docstring
    doc = ast.get_docstring(tree)
    return [s for s in out if s != (doc or "").strip()]


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--wave"]:
        sys.path.insert(0, str(HERE)); import waves
        args = waves.WAVES[args[1]].split()
    for slug in args:
        print(f"== {slug}")
        for s in texts(slug):
            print("  |", s.replace("\n", " / "))
