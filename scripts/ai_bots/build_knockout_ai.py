"""Knockout with AI smart bots, Brawl mode only.

Pulls production Knockout, adds aiBotContext to its three decisions (all playCards),
removes Classic mode (see brawl_only), and with --deploy PATCHes the staging "Knockout"
setup, including its rulebook.

    python3 scripts/ai_bots/build_knockout_ai.py            # build -> game_jsons/knockout_ai.json
    python3 scripts/ai_bots/build_knockout_ai.py --deploy   # also push to staging

The board never names whose word is whose: letters sit in central decks d<row>_<slot>,
rows follow the cached `players` order, and knockout cards are colours (`playerToColor`).
So every guess prompt carries that mapping, computed from the cache at the time of the turn.
"""
import argparse
import copy
import json
import urllib.request

from common import PROD_API, ROOT, STAGING_API, add_context, deploy, fetch, fmt, set_models, validate_counts

OUT = ROOT / 'game_jsons' / 'knockout_ai.json'
PROD_ID = '3f7e7246-e1b3-4bab-9db8-61a42bbd525d'
STAGING_ID = '990f63ea-ee57-427e-a324-4cbbf47ea58a'
# claude-sonnet-5 spent its whole output allowance thinking about letter guesses and returned
# nothing ("finish=length"), so Knockout uses a fast non-thinking model and short, decisive prompts.
MODEL = 'xiaomi/mimo-v2.6-flash'
VISION_MODEL = 'xiaomi/mimo-v2.6-flash'

# Every decision prompt ends with this, to keep answers from being cut off mid-thought.
DECIDE_FAST = ' Decide quickly: do not list options or explain, just make the move.'


def sel(selector, **params):
    """A computed selector; each param is ('cached', name), ('preset', v) or a computed dict."""
    out = []
    for name, value in params.items():
        kind, v = value if isinstance(value, tuple) else ('computed', value)
        out.append({'name': name, 'type': kind, 'value': v})
    return {'selector': selector, 'params': out}


def names_of(cache_list):
    return sel('listToString', list=sel('getPlayerNamesByIds', ids=('cached', cache_list)))


def names_of_present(cache_list):
    """Names for the ids in cache_list that are still in the game.

    A name lookup on an id that has left crashes the game ("undefined name"), and cached
    lists such as knockedOut are not cleaned up when a player leaves. So keep only ids that
    are also in `players` (refreshed on every leave/join): list minus (list minus players).
    """
    present = sel('listsSubtract', list1=('cached', cache_list),
                  list2=sel('listsSubtract', list1=('cached', cache_list), list2=('cached', 'players')))
    return sel('listToString', list=sel('getPlayerNamesByIds', ids=present))


def mapped(cache_list, cache_dict):
    return sel('listToString', list=sel('listByDictionary', list=('cached', cache_list), dict=('cached', cache_dict)))


def step_action(raw, step_name, key):
    """The single `key` action inside the gameLoop step called step_name (searching nested lists)."""
    found = []

    def walk(blocks):
        for b in blocks:
            if isinstance(b, list):
                walk(b)
            elif b.get('name') == step_name:
                found.extend(a for a in b['actions'] if a.get('key') == key)

    walk(raw['gameLoop'])
    assert len(found) == 1, (step_name, key, len(found))
    return found[0]
    return node


RULES = ('Knockout: everyone makes a secret word from their letters. Players then take turns guessing '
         'letters Hangman-style; each guess reveals every copy of that letter in all OTHER players\' '
         'words, and a player whose letters are all revealed is out. Scoring: points equal to your word\'s '
         'length, +1 per letter your guesses reveal, +1 per player you knock out, and survival points '
         '(first out gets 1, second out 2, and so on). Scores reset every game.')

WORD_STRATEGY = ('Balance length against guessability: longer words score more, but a word full of common or '
                 'repeated letters (e, a, s, r, t, n) is revealed fast, while a word with one or two uncommon '
                 'letters (j, q, x, z, k, v, w, y, f) and few repeats survives longer.')


def discard(raw):
    add_context(step_action(raw, 'Discard unwanted letters', 'playCards'),
                summary=(RULES + ' You hold 9 letters: 3 vowels, 3 common consonants and 3 rare consonants. '
                         'You may discard any number of them, including none; each discarded letter is replaced '
                         'by a random one from the same group.'),
                goal=('Discard only the letters that are clearly awkward, such as q with no u, a second copy of a '
                      'rare letter, or a letter that fits no word you can see in your hand. Keep everything else; '
                      'discarding nothing is fine.' + DECIDE_FAST))


def word(raw):
    add_context(step_action(raw, 'Play cards', 'playCards'),
                summary=RULES + ' The game only accepts real English words.',
                goal=('Play the letter cards of one real English word, in spelling order, using 1 to 8 of your 9 '
                      'letters. No names, abbreviations or made-up words. ' + WORD_STRATEGY +
                      ' A good target is 5 to 7 letters with at least one uncommon letter.'))


def guess(raw):
    board = fmt(
        RULES + ' Board: player rows in order, row 0 first: ($1). Their knockout card colours, same order: ($2). '
        'Letters still hidden per player, same order: ($3). Already out this round: ($4). Row N\'s word sits in '
        'central decks dN_2 to dN_9, right-aligned (a 6-letter word fills dN_4 to dN_9); face-up cards '
        'are revealed letters and face-down cards are hidden letters. Decks dN_0 and dN_1 are bookkeeping: '
        'ignore them. Your hand is already narrowed down: its letter cards are only the letters that could '
        'still be hidden in the words you are guessing against (plus coloured knockout cards). At the start of '
        'a game that is every letter, but it shrinks as the game goes on, so treat your hand as the list of '
        'possible letters. During a Knockout it covers only your target\'s word.',
        names_of('players'), mapped('players', 'playerToColor'), mapped('players', 'wordLengths'),
        names_of_present('knockedOut'))
    # Knockouts were banned briefly (bots missed and knocked themselves out); Ankit re-allowed
    # them 2026-09-25, so the bar for trying one is set high.
    normal = ('Guess a letter, or attempt a Knockout. Start from the letters in your hand, since they are the '
              'only ones still possible. Early on, guess the most common of them, roughly in this order: e, a, '
              'r, i, o, t, n, s, l, c. Once some letters are revealed, prefer a letter that obviously fits a '
              'revealed pattern (for example a u after a revealed q). Only attempt a Knockout, by playing that '
              'player\'s coloured card, when their word is almost fully revealed and you are sure of every '
              'hidden letter: a single wrong letter knocks you out instead.' + DECIDE_FAST)
    knockout = fmt('You are in the middle of a Knockout attempt on ($1). Play the letter you are most sure is '
                   'hidden in their word. A wrong letter knocks you out.' + DECIDE_FAST,
                   # The engine evaluates BOTH ifElse branches, and knockoutPlayer is "NONE" outside a
                   # Knockout (or may have left the game), so the name lookup must always get an id
                   # that is in the game right now.
                   sel('getPlayerNameById', id=sel(
                       'ifElse',
                       condition=sel('logicalAND', arg1=('cached', 'knockoutMode'),
                                     arg2=sel('contains', list=('cached', 'players'),
                                              element=('cached', 'knockoutPlayer'))),
                       thenValue=('cached', 'knockoutPlayer'),
                       elseValue=('cached', 'currentPlayer'))))
    add_context(step_action(raw, 'Guess letter', 'playCards'),
                summary=board,
                goal=sel('ifElse', condition=('cached', 'knockoutMode'), thenValue=knockout, elseValue=('preset', normal)))


# ---------------------------------------------------------------- Brawl only
# Ankit, 2026-09-25: nobody plays Classic (3 rounds, scores kept), so Brawl is the only mode.
# In prod the host's mode vote sets cached `reset` (true = Brawl). Brawl already plays as:
# fresh letters every game, discard any number (the round counter never leaves 1), play,
# guess, then a play-again vote and a score reset. So this hard-wires reset = true and
# deletes everything that only Classic used: the vote, "Round N of 3", the round counter.

def _drop_step(blocks, name):
    idx = [i for i, b in enumerate(blocks) if isinstance(b, dict) and b.get('name') == name]
    assert len(idx) == 1, (name, idx)
    del blocks[idx[0]]


def _always(blocks, name):
    block = [b for b in blocks if isinstance(b, dict) and b.get('name') == name]
    assert len(block) == 1 and 'skipCondition' in block[0], name
    del block[0]['skipCondition']


def brawl_only(raw):
    before = raw['beforeLoopActions']
    vote = [a for a in before if a.get('payload', {}).get('cached', {}).get('title') == 'gameModeTitle']
    if not vote:
        # Production is already Brawl-only (pushed 2026-09-25): nothing to convert.
        assert '"reset"' not in json.dumps(raw) and 'gameModeT' not in json.dumps(raw)
        return
    assert len(vote) == 1
    before.remove(vote[0])
    init = [a for a in before if any(c.get('name') == 'round' for c in a.get('saveValueInCache') or [])]
    assert len(init) == 1
    init[0]['saveValueInCache'] = [c for c in init[0]['saveValueInCache'] if c['name'] != 'round']

    loop = raw['gameLoop']
    _always(loop, 'Deal cards')                     # was: first loop, or Brawl
    _drop_step(loop, 'Announce round')              # Classic only: "Round N of 3!"
    _always(loop, 'End game?')                      # the play-again vote
    _always(loop, 'Reset scores')
    _drop_step(loop, 'Advance round')               # Classic only: round += 1
    _always(loop, 'Recall letters if resetting')

    end = [b for b in loop if isinstance(b, dict) and b.get('name') == 'End game?'][0]
    vote_action = [a for a in end['actions'] if a['key'] == 'createVote'][0]
    vote_action['saveValueInCache'] = [c for c in vote_action['saveValueInCache'] if c['name'] != 'round']

    discard_step = [b for b in loop if isinstance(b, dict) and b.get('name') == 'Discard unwanted letters'][0]
    play = [a for a in discard_step['actions'] if a['key'] == 'playCards'][0]
    del play['payload']['computed']['minCards']     # was 0 in round 1, 3 after; Brawl never left round 1
    play['payload']['preset']['minCards'] = 0

    raw['playersWinCondition']['gameOverCondition'] = {
        'selector': 'logicalNOT', 'params': [{'name': 'arg', 'type': 'cached', 'value': 'playAgain'}]}

    strings = raw['gameInitOptions']['strings']['Default']
    for key in ('gameModeTitle', 'gameModeTargets', 'gameModeOptions', 'fmtGameMode', 'fmtRound'):
        del strings[key]
    swaps = {
        'tut1Text': ('The game has <b>3 rounds</b>. Everyone draws', 'Everyone draws'),
        'tut2Text': ('The round ends when', 'The game ends when'),
        'tut5Header': ('Before the next round...', 'Discarding'),
        'tut5Text': ('You must discard at least <b>3 of your letters</b>, which get replaced. Every player always '
                     'starts a new round with', 'Before you make your word, you may discard <b>any of your '
                     'letters</b>, which get replaced. You always have'),
        'tut6Text': ('Most points after 3 rounds wins!', 'Most points wins! Scores reset every time you play again.'),
    }
    for key, (old, new) in swaps.items():
        assert old in strings[key], key
        strings[key] = strings[key].replace(old, new)

    text = json.dumps(raw)
    for gone in ('"reset"', 'gameModeT', 'fmtRound', '"value": "round"'):
        assert gone not in text, gone


def brawl_rules(rules):
    rules = copy.deepcopy(rules)
    if '3 rounds' not in json.dumps(rules):
        return rules  # production's rulebook is already the Brawl version
    swaps = [
        ('The game has 3 rounds. At the start of the game, every players draws',
         'At the start of each game, every player draws'),
        ('The round ends when only 1 player is left standing.', 'The game ends when only 1 player is left standing.'),
        ('... players must discard at least 3 of their letters, which will get replaced. Each player will always '
         'have 3 vowels, 3 common consonants, and 3 rare consonants going into a new round.',
         'Before making their word, players may discard any of their letters, which will get replaced. Each '
         'player always has 3 vowels, 3 common consonants, and 3 rare consonants.'),
        ('The player with the most points at the end of the game wins.',
         'The player with the most points at the end of the game wins. Scores reset every time you play again.'),
    ]
    for section in rules:
        for item in section['content']:
            if item['title'] == 'Before the next round...':
                item['title'] = 'Discarding'
            for old, new in swaps:
                item['text'] = item['text'].replace(old, new)
    text = json.dumps(rules)
    assert '3 rounds' not in text and 'next round' not in text, text
    return rules


def build():
    """(raw, rules) built fresh from production, validator-checked."""
    setup = fetch(PROD_API + PROD_ID)
    prod = setup['raw']
    raw = copy.deepcopy(prod)
    set_models(raw, MODEL, VISION_MODEL)
    discard(raw)        # AI first: its paths are production's step positions
    word(raw)
    guess(raw)
    brawl_only(raw)     # then remove Classic, which deletes steps and shifts positions
    rules = brawl_rules(setup['rules'])
    OUT.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + '\n')
    base = ROOT / 'game_jsons' / 'knockout_ai.prod_baseline.json'
    base.write_text(json.dumps(prod, indent=2, ensure_ascii=False))
    before, after = validate_counts(base), validate_counts(OUT)
    base.unlink()
    print('wrote', OUT.relative_to(ROOT), '| validator (errors, warnings) prod', before, 'ai', after)
    assert after[0] <= before[0] and after[1] <= before[1], 'validator regression'
    return raw, rules


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--deploy', action='store_true', help='PATCH the staging Knockout setup')
    args = ap.parse_args()

    raw, rules = build()
    if args.deploy:
        status, match = deploy(STAGING_ID, raw, 'knockout')
        print('PATCH staging:', status, '| staging matches build:', match)
        req = urllib.request.Request(STAGING_API + STAGING_ID, data=json.dumps({'rules': rules}).encode(),
                                     method='PATCH', headers={'Content-Type': 'application/json'})
        urllib.request.urlopen(req)
        print('staging rulebook matches build:', fetch(STAGING_API + STAGING_ID)['rules'] == rules)


if __name__ == '__main__':
    main()
