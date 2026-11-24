"""Pitfall with AI smart bots.

Takes production Pitfall as-is and adds OpenRouter bot context to the two
Pitfall actions (setMasterClue, teamTurn) plus the model in gameInitOptions.
Nothing else changes, so re-running after a prod update carries the AI on top.

    python3 scripts/ai_bots/build_pitfall_ai.py            # build -> game_jsons/pitfall_ai.json
    python3 scripts/ai_bots/build_pitfall_ai.py --deploy   # also PATCH staging Pitfall

Staging target is the "Pitfall" setup on ptr. Production is never touched.

2026-11-04 (Ankit): reasoning models now work for bots, so this runs the staging "Pitfall · AI reasoning demo"
(a2192668) setup: claude-opus-5.5 at aiBotReasoning medium. Every Guide clue is logged (team, clue, number, the
words the Guide meant and its reasoning, from setMasterClue's result) and the log is announced after the game, into
the history, to show what the bots wanted their Clickers to find. Clickers' cursors show live during teamTurn.
"""
import argparse
import copy
import json

from common import PROD_API, ROOT, deploy, fetch, set_models, validate_counts

OUT = ROOT / 'game_jsons' / 'pitfall_ai.json'
PROD_ID = '02bfdd55-6939-4571-b896-716743729ae8'
STAGING_ID = '62cc055f-d851-4bcf-a3ea-c9e0e4345c64'

# Pitfall rewards careful thinking (checking a clue against every word on the grid) and
# its timers are long (120-300s), so it runs a stronger model than the party games.
# Note: every "signal 1" fallback seen on 2026-09-25 was the OpenRouter account running
# out of credits, not the models or prompts. Sonnet costs roughly $1 per game.
# Was claude-sonnet-5 (opus-5.5 needed reasoning, which requests disabled; gpt-6-sol returned a provider error).
# Reasoning is enabled now (2026-11-04): same models and effort as the "Pitfall · AI reasoning demo" (a2192668).
PITFALL_MODEL = 'anthropic/claude-opus-5.5'
PITFALL_VISION_MODEL = 'anthropic/claude-opus-5.5'
PITFALL_REASONING = 'medium'

# The clue log: one line per Guide clue, announced (history only) after the game
CLUE_LOG = 'botClueLog'
CLUE_LINE = '<b>($1): ($2) ($3)</b> (meant: ($4))<br/>($5)'
NO_REASONING = 'no reasoning (human Guide?)'
CLUE_LOG_HEADER = 'Guide clues this game'
CLUE_LOG_EMPTY = 'No clues were given.'

# Prompts start from the vendor's Demo AI Pitfall wording (staging 4b5ab870), with:
# - "assassin word" called the purple word, as it shows on the grid (the rules say Pitfall word);
# - a safety check against every non-team word, after a Guide gave "animal" for whale with dodo
#   (an opponent word) on the board, and a Clicker that stops once the clue number is met.
# Neither Guides nor Clickers are pointed at earlier clues in the 12-entry history: it was
# finicky, and Clickers could misread which team gave which clue. Ankit's developers will expose past clues + numbers; then feed them in here.
PURPLE = 'the purple word (the Pitfall word)'


# The clue rules the game shows human Guides (strings.clueRules), made stricter for bots:
# no hyphens or spaces at all, after "drumroll" (roll on the grid), "country-flag-symbol"
# (flag) and "couch potato" (couch); and spelled out for multi-word entries after
# "square" with red square on the grid.
CLUE_RULES = (
    'Clue rules (the same ones human Guides get): the clue must be one single English word, with '
    'no spaces and no hyphens; not an acronym; and it must relate to the meaning of your words, not '
    'their spelling or sound. It must not overlap with ANY grid entry, revealed or not: it cannot '
    'be a grid word, contain one, be contained in one, or share a root with one (with roll on the '
    'grid, drumroll is illegal; with flag, flagship is illegal). Some grid entries are several '
    'words, and the rule applies to each word inside them: with red square on the grid, both '
    'square and red are illegal clues; with new zealand, both new and zealand are illegal.'
)


def guide_context(team, other):
    T = team.capitalize()
    return {
        'enabled': True,
        'summary': (
            f'You are the {T} Guide. You can see the hidden colors of all words on the Pitfall grid. '
            f'The team cannot see those hidden colors. Your teammates will guess using only your clue, '
            f'its number and the board.'
        ),
        'goal': (
            f'Give one legal lowercase clue word and a clue number N that connect N unrevealed {team} '
            f'words. Take your time and work through these steps before answering. '
            f'Step 1: brainstorm 3 to 4 candidate clues, each linking one or more unrevealed {team} words. '
            f'Step 2: drop any candidate that breaks a clue rule below. Check it against every '
            f'word inside every grid entry, including multi-word entries. '
            f'Step 3: for each remaining candidate, go through EVERY unrevealed word that is not {team} '
            f'({other} words, neutral words and especially {PURPLE}) and ask whether a teammate could '
            f'reasonably connect the clue to it. Broad category clues are risky: with compound and '
            f'silicon both on the grid, chemical points at both; with flag and new zealand, country '
            f'points at both. '
            f'Step 4: choose the candidate least likely to lead a teammate to any word that is not '
            f'{team}, even if that means a smaller N. N counts only the {team} words the clue clearly '
            f'points to. '
            f'{CLUE_RULES}'
        ),
    }


def guesser_context(team):
    T = team.capitalize()
    return {
        'enabled': True,
        'summary': (
            f'You are guessing for the {T} team. Use the current clue, remaining guesses, and revealed '
            f'words. Hidden word colors are not visible to you. The clue number N is how many {team} '
            f'words your Guide meant by this clue. A wrong guess ends the turn, and {PURPLE} loses the '
            f'game.'
        ),
        'goal': (
            'Pick the unrevealed word that best matches the current clue. Once you have correctly found '
            'N words for this clue, end the turn. Also end the turn whenever the best remaining word is '
            'only a loose match.'
        ),
    }


def P(name, value):
    return {'name': name, 'type': 'preset', 'value': value}


def C(name, var):
    return {'name': name, 'type': 'cached', 'value': var}


def X(name, selector):
    return {'name': name, 'type': 'computed', 'value': selector}


def S(selector, *params):
    return {'selector': selector, 'params': list(params)}


def result_field(field, default=None):
    params = [C('obj', 'lastActionResult'), P('field', field)]
    return S('getObjectField', *(params + ([P('defaultValue', default)] if default is not None else [])))


def log_clue(team):
    """setMasterClue's result -> one line appended to the clue log. targetWords and reasoning only come from an
    AI Guide, hence the defaults."""
    line = S('formatString', P('format', CLUE_LINE), P('arg1', team.capitalize()),
             X('arg2', result_field('clue')), X('arg3', result_field('number')),
             X('arg4', S('listToString', X('list', result_field('targetWords', [])), P('readable', True))),
             X('arg5', result_field('reasoning', NO_REASONING)))
    return [{'name': CLUE_LOG, 'value': S('append', C('list', CLUE_LOG), X('element', line))}]


def clue_log_notification():
    log_text = S('ifElse',
                 X('condition', S('equals', X('arg1', S('listLength', C('list', CLUE_LOG))), P('arg2', 0))),
                 P('thenValue', CLUE_LOG_EMPTY),
                 X('elseValue', S('listToString', C('list', CLUE_LOG), P('delimiter', '<br/><br/>'))))
    return {'key': 'createNotification',
            'payload': {'preset': {'header': CLUE_LOG_HEADER, 'duration': 1, 'isAnnounceOnly': True},
                        'cached': {'to': 'players'},
                        'computed': {'text': log_text}}}


def add_reasoning_log_and_cursors(raw):
    raw['gameInitOptions']['aiBotReasoning'] = PITFALL_REASONING
    init = raw['beforeLoopActions'][1]
    assert init['key'] == 'emptyAction' and init['saveValueInCache'][0]['name'] == 'players'
    if CLUE_LOG not in [e['name'] for e in init['saveValueInCache']]:
        init['saveValueInCache'].append({'name': CLUE_LOG, 'value': []})
    post = raw['postGameActions']
    if not any(a.get('payload', {}).get('preset', {}).get('header') == CLUE_LOG_HEADER for a in post):
        post.append(clue_log_notification())


def add_ai(raw):
    raw = copy.deepcopy(raw)
    set_models(raw, PITFALL_MODEL, PITFALL_VISION_MODEL)
    add_reasoning_log_and_cursors(raw)
    counts = {'setMasterClue': 0, 'teamTurn': 0}

    def walk(o):
        if isinstance(o, dict):
            key = o.get('key')
            if key in counts:
                preset = o['payload'].setdefault('preset', {})
                team = preset['team']
                other = 'blue' if team == 'red' else 'red'
                preset['aiBotContext'] = (guide_context(team, other) if key == 'setMasterClue'
                                          else guesser_context(team))
                if key == 'setMasterClue':
                    assert o.get('saveValueInCache') in (None, log_clue(team)), 'prod setMasterClue saves values now'
                    o['saveValueInCache'] = log_clue(team)
                else:
                    # everyone watches the team's Clickers (role <team>_player) move their cursors
                    preset['showCursors'] = True
                    o['payload'].setdefault('computed', {})['cursorActors'] = S(
                        'getPlayersByRole', P('role', f'{team}_player'))
                counts[key] += 1
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(raw)
    assert counts == {'setMasterClue': 2, 'teamTurn': 2}, counts
    return raw


def build():
    """raw built fresh from production, validator-checked."""
    prod = fetch(PROD_API + PROD_ID)['raw']
    raw = add_ai(prod)
    OUT.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + '\n')
    base = ROOT / 'game_jsons' / 'pitfall_ai.prod_baseline.json'
    base.write_text(json.dumps(prod, indent=2, ensure_ascii=False))
    before, after = validate_counts(base), validate_counts(OUT)
    base.unlink()
    print('wrote', OUT.relative_to(ROOT), '| validator (errors, warnings) prod', before, 'ai', after)
    assert after == before, 'validator regression'
    return raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--deploy', action='store_true', help='PATCH the staging Pitfall setup')
    args = ap.parse_args()

    raw = build()
    if args.deploy:
        status, match = deploy(STAGING_ID, raw, 'pitfall')
        print('PATCH staging:', status, '| staging matches build:', match)


if __name__ == '__main__':
    main()
