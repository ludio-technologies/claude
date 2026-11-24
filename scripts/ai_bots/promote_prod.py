"""Push the AI smart-bot builds to PRODUCTION. Ankit's call only.

Each game is rebuilt fresh from production (so nothing changed there since is lost),
checked to match what is on staging, backed up, PATCHed, and read back.

    python3 scripts/ai_bots/promote_prod.py                 # dry run: build + compare, no writes
    python3 scripts/ai_bots/promote_prod.py --push          # write production
    python3 scripts/ai_bots/promote_prod.py --push rolf     # just these

Backups: scripts/ai_bots/prod_backups/<game>.pre_ai.json (before smart bots) plus one
<game>.before_<UTC time>.json per push; nothing is ever overwritten.
"""
import argparse
import datetime
import json
import pathlib
import urllib.request

import build_knockout_ai
import build_party_ai
import build_pitfall_ai
from common import PROD_API, STAGING_API, fetch

PROD_BACKUPS = pathlib.Path(__file__).resolve().parent / 'prod_backups'


def games():
    """name -> (prod id, staging id, build function returning (raw, rules or None))."""
    out = {name: (prod_id, staging_id, (lambda n=name: (build_party_ai.build(n)[0], None)))
           for name, (prod_id, staging_id, _) in build_party_ai.GAMES.items()}
    out['pitfall'] = (build_pitfall_ai.PROD_ID, build_pitfall_ai.STAGING_ID, lambda: (build_pitfall_ai.build(), None))
    out['knockout'] = (build_knockout_ai.PROD_ID, build_knockout_ai.STAGING_ID, build_knockout_ai.build)
    return out


def patch(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method='PATCH',
                                 headers={'Content-Type': 'application/json'})
    return urllib.request.urlopen(req).status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('games', nargs='*')
    ap.add_argument('--push', action='store_true', help='actually write production')
    args = ap.parse_args()
    table = games()
    unknown = set(args.games) - set(table)
    if unknown:
        ap.error(f'unknown game(s): {", ".join(sorted(unknown))}')

    PROD_BACKUPS.mkdir(exist_ok=True)
    for name in args.games or table:
        prod_id, staging_id, build = table[name]
        raw, rules = build()
        staging = fetch(STAGING_API + staging_id)
        same = staging['raw'] == raw and (rules is None or staging['rules'] == rules)
        print(f'  {name}: build matches staging: {same}')
        if not args.push:
            continue
        if not same:
            print(f'  SKIPPED {name}: production has moved on since staging was tested; redeploy staging first')
            continue
        # Never overwrite a backup: <game>.pre_ai.json is the version from before smart bots,
        # and every push adds a timestamped copy of whatever it replaces.
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H%M%SZ')
        backup = PROD_BACKUPS / f'{name}.before_{stamp}.json'
        assert not backup.exists(), backup
        backup.write_text(json.dumps(fetch(PROD_API + prod_id), indent=1, ensure_ascii=False))
        body = {'raw': raw} if rules is None else {'raw': raw, 'rules': rules}
        status = patch(PROD_API + prod_id, body)
        live = fetch(PROD_API + prod_id)
        ok = live['raw'] == raw and (rules is None or live['rules'] == rules)
        print(f'  PUSHED {name} -> prod {prod_id[:8]}: {status} | production matches build: {ok}')


if __name__ == '__main__':
    main()
