"""Typed party games with AI smart bots.

Pulls each game from production, adds aiBotContext to the actions where a bot
makes a real choice, and (with --deploy) PATCHes the matching staging setup.
Host-only steps, "click to continue" steps and play-again votes are left on
the standard bot logic.

    python3 scripts/ai_bots/build_party_ai.py                   # build + validate all
    python3 scripts/ai_bots/build_party_ai.py rolf wisecrack    # just these
    python3 scripts/ai_bots/build_party_ai.py --deploy          # also push to staging

Output: game_jsons/<game>_ai.json. Paths below point at production's current
layout; the build asserts each action key, so a prod restructure fails loudly.
"""
import argparse
import copy
import json

from common import PROD_API, ROOT, add_context, at, deploy, fetch, fmt, set_models, validate_counts


def player_name(cache_name):
    """Name of the player id in cache_name, or '' if that player has left the game.

    A name lookup on a departed id crashes the game ("undefined name"), so look up
    [id] minus ([id] minus players) instead, which is empty once they have left.
    """
    one = {'selector': 'createList', 'params': [{'name': 'arg1', 'type': 'cached', 'value': cache_name}]}
    gone = {'selector': 'listsSubtract', 'params': [{'name': 'list1', 'type': 'computed', 'value': one},
                                                    {'name': 'list2', 'type': 'cached', 'value': 'players'}]}
    present = {'selector': 'listsSubtract', 'params': [{'name': 'list1', 'type': 'computed', 'value': one},
                                                       {'name': 'list2', 'type': 'computed', 'value': gone}]}
    return {'selector': 'listToString', 'params': [{'name': 'list', 'type': 'computed', 'value': {
        'selector': 'getPlayerNamesByIds', 'params': [{'name': 'ids', 'type': 'computed', 'value': present}]}}]}


def card_field(field):
    return {'selector': 'getObjectField', 'params': [
        {'name': 'obj', 'type': 'cached', 'value': 'judgeCard'},
        {'name': 'field', 'type': 'preset', 'value': field}]}


def act(raw, path, key):
    node = at(raw, path)
    assert node.get('key') == key, f'{path}: expected {key}, found {node.get("key")}'
    return node


# ---------------------------------------------------------------- per game

def blank(raw):
    rules = ('BLANK in 4 Words: everyone writes a 4-word answer to the prompt, then everyone votes '
             'for their favourite. The winning answer scores the point value (1, 2 or 3) of the '
             'word its author committed to using.')
    add_context(act(raw, '.gameLoop[8].actions[0]', 'createVote'), summary=rules + (
        ' The three options are listed in point order: 1 point, 2 points, then 3 points.'),
        goal=('Commit to the highest-point word you can fit naturally into a funny 4-word answer. '
              'Drop to a lower-point word if the 3-pointer would force an awkward answer.'))
    inp = act(raw, '.gameLoop[9].actions[0]', 'createInput')
    committed = copy.deepcopy(inp['payload']['computed']['defaultValue'])
    add_context(inp, summary=fmt(rules + ' You committed to the word "($1)", so your answer must include it.',
                                 committed),
                goal=('Your answer must be EXACTLY 4 words, and your committed word is one of those four. '
                      'Write a draft, count its words, and rewrite it until the count is exactly 4. '
                      'Punctuation is fine, and the committed word does not need a capital letter. Make '
                      'it funny or clever enough that other players pick it as their favourite.'),
                examples=['Grandma learned about memes', 'Cats unionized for naps'])
    add_context(act(raw, '.gameLoop[14].actions[0]', 'selectCentralWidgetDeck'), summary=rules + (
        ' Each deck holds one anonymous 4-word answer; your own is not among the choices.'),
        goal='Pick the funniest, most clever answer to the prompt.')


def handshake(raw):
    add_context(act(raw, '.gameLoop[4].actions[1]', 'createInput'),
                summary=('Handshake scoring: if your answer matches exactly one other player\'s, you both '
                         'get 3 points; if it matches two or more others, all of you get 1; a unique answer '
                         'gets 0. Matches must be exact, so spelling counts.'),
                goal=('Think of 2 to 4 answers that people would commonly give for this blank, then pick '
                      'one of them at random, so you do not always give the most obvious one. Multiple-word '
                      'answers are fine. Spell it correctly.'))


def rhyme(raw):
    add_context(act(raw, '.gameLoop[4].actions[1]', 'createInput'),
                summary=fmt('THIS round\'s word is "($1)". Earlier rounds used different words: ignore them '
                            'and any rhymes in the recent history. Rhyme Time scoring: match exactly one other '
                            'player\'s rhyme and you both get 3 points; match two or more and all of you get 1; '
                            'a unique rhyme gets 0. This round\'s Prime Rhymer is ($2): matching their rhyme is '
                            'worth +2 more. Matches must be exact, so spelling counts.',
                            ('cached', 'prompt'), player_name('primeRhymer')),
                goal=fmt('Type one real, common English word that truly rhymes with "($1)": say both words '
                         'aloud in your head; the stressed vowel and every sound after it must match (duck and '
                         'truck rhyme; duck and dock do not). Prefer a word other players, especially the '
                         'Prime Rhymer, are likely to think of too. Do not use em-dashes.', ('cached', 'prompt')))


def galaxy(raw):
    meme = ('Galaxy Brain: the Judge anonymously ranks answers into the meme\'s three panels: Normal Brain '
            '(the ordinary take), Big Brain (clever) and Galaxy Brain (the most absurdly "enlightened", '
            'ironic or over-the-top take).')
    add_context(act(raw, '.gameLoop[4].actions[6]', 'createVote'), summary=(
        'You are this round\'s Judge. The Thinkers will answer the prompt you pick. ' + meme),
        goal='Pick the prompt that invites the most varied, funny answers. Do not pick "Custom Prompt".')
    add_context(act(raw, '.gameLoop[5].actions[1]', 'createInput'),
                summary='You are the Judge and chose to write your own prompt. ' + meme,
                goal='Type a short, open-ended prompt that invites funny, escalating answers.',
                examples=['A terrible name for a pet', 'The best way to spend a Sunday'])
    add_context(act(raw, '.gameLoop[10].actions[0]', 'createInput'),
                summary=meme + ' Making the meme at all earns a point.',
                goal=('Write one short, funny answer to the prompt (under about 12 words) with a real shot at '
                      'Galaxy Brain: surprising, over-the-top or ironically "enlightened".'))
    judge = 'You are the Judge. ' + meme + ' The options are the Thinkers\' anonymous answers.'
    add_context(act(raw, '.gameLoop[14].actions[2]', 'createVote'), summary=judge,
                goal='Pick the most ordinary, sensible answer as Normal Brain.')
    add_context(act(raw, '.gameLoop[14].actions[4]', 'createVote'), summary=judge,
                goal='Of the answers left, pick the clever-but-not-most-outlandish one as Big Brain.')
    add_context(act(raw, '.gameLoop[14].actions[6]', 'createVote'), summary=judge,
                goal='Of the answers left, pick the funniest, most absurdly enlightened one as Galaxy Brain.')
    add_context(act(raw, '.gameLoop[15].actions[1]', 'createVote'), summary=(
        meme + ' Predict which panel the Judge will put YOUR answer in: a correct prediction is +2 points. '
        '"Go Galactic!" predicts Galaxy Brain and doubles down for +3 more if it lands, but can be used only '
        'once until everyone has judged.'),
        goal=('Rate your own answer honestly: plain answers are Normal Brain, clever ones Big Brain, wild '
              'ones Galaxy Brain!. Only Go Galactic when your answer is clearly the most outlandish.'))


def rolf(raw):
    add_context(act(raw, '.gameLoop[7].actions[2]', 'createVote'), summary=(
        'You are the ROLF Judge. The other players will fill the blank in the prompt you pick with a '
        'funny answer, and you choose your favourite.'),
        goal='Pick the prompt with the most room for funny answers.')
    add_context(act(raw, '.gameLoop[11].actions[1]', 'createInput'),
                summary=fmt('ROLF rule: your answer must start with ($1) and must not be ($2), the word that '
                            'completes the real phrase. The prompt card is attached as an image.',
                            card_field('startLetters'), card_field('restrictedWords')),
                goal=('Fill the blank with a short, funny, surprising answer (usually 1 to 3 words) that '
                      'follows the letter rule.'))
    add_context(act(raw, '.gameLoop[16].actions[0]', 'selectCentralWidgetDeck'), summary=(
        'You are the ROLF Judge. Each deck is one anonymous answer filling the blank in the prompt.'),
        goal='Pick the funniest answer.')


def wisecrack(raw):
    rules = ('Wisecrack (adult humour): two players answer the same prompt, then everyone else votes for '
             'the better answer. Each vote is worth 10 points, plus 20 if every voter picks yours.')
    for path in ('.gameLoop[6].actions[0]', '.gameLoop[6].actions[1]'):
        add_context(act(raw, path, 'createInput'), summary=rules,
                    goal=('Write one short, punchy, funny answer to the prompt (under about 80 characters) '
                          'that would beat a rival head-to-head. Edgy is fine; no slurs.'))
    add_context(act(raw, '.gameLoop[9][3].actions[0]', 'selectCentralWidgetDeck'),
                summary=fmt(rules + ' The prompt was: "($1)". Decks d1 and d2 each hold one anonymous answer.',
                            ('cached', 'currentPrompt')),
                goal='Pick the funnier answer to the prompt.')


def groupthink(raw):
    rules = ('Groupthink: you get +10 if your answer is uniquely the most popular in the group, and -5 if '
             'it is uniquely the least popular. Think like the group, not like an expert.')
    add_context(act(raw, '.gameLoop[3].actions[3]', 'createInput'), summary=rules + ' Typed answers must match exactly.',
                goal=('Type the single most obvious answer most people would give, in its simplest form: '
                      'lowercase, singular, no articles, common spelling.'))
    add_context(act(raw, '.gameLoop[3].actions[4]', 'createVote'), summary=rules,
                goal='Pick the option you expect the most players to pick.')
    add_context(act(raw, '.gameLoop[3].actions[5]', 'createVote'), summary=rules + ' The options are the players\' names.',
                goal=('Pick the player you expect most of the group to pick for this question, using names '
                      'and anything in the recent history.'))


def clowns(raw):
    add_context(act(raw, '.gameLoop[9].actions[0]', 'playCards'), summary=(
        'Clowns Applaud Insanity (adult humour, like Cards Against Humanity). The prompt card in the centre '
        'is an image with one or more blanks, so read it. The Clown picks the funniest completion.'),
        goal=('Play the answer card(s) from your hand that make the funniest completion of the prompt, in '
              'the order they fill the blanks.'))
    add_context(act(raw, '.gameLoop[13].actions[0]', 'selectCentralWidgetDeck'), summary=(
        'You are the Clown. The prompt card in the centre is an image with blanks; each other deck is one '
        'player\'s anonymous answer card(s).'),
        goal='Pick the funniest answer to the prompt.')


def ladder(raw):
    add_context(act(raw, '.gameLoop[7].actions[1]', 'createInput'), summary=(
        'Climb the Ladder (cooperative). Your secret number from 1 to 11 is your role name. The question '
        'names a scale: 1 is its lowest end and 11 its highest. The Judge must put everyone\'s answers in '
        'order, so the group scores when answers sit clearly at their numbers.'),
        goal=('Answer with one thing that sits at your number on the question\'s scale. Keep it short and '
              'unambiguous, and never mention the number.'))
    add_context(act(raw, '.gameLoop[15][0].actions[1]', 'selectCentralWidgetDeck'), summary=(
        'You are the Climb the Ladder Judge. Each remaining deck is one player\'s answer; each player '
        'secretly had a number from 1 to 11 and answered at that point on the question\'s scale.'),
        goal='Pick the remaining answer that is lowest on the scale.')


GAMES = {
    # name: (prod id, staging id, builder)
    'blank_in_four_words': ('84e57207-d5ea-4252-8938-33d5f5eeb3e2', 'fc435efe-de14-42c8-9f68-ac364e553115', blank),
    'handshake': ('38a21371-9cc1-41ad-813c-afe55ba60eb7', 'db2c2443-3df9-416f-92da-26ec521516a2', handshake),
    'rhyme_time': ('86d9ef9c-b4a6-4de6-85ca-d645186b374e', '0ce70b81-470b-4a36-89da-a583cd78b196', rhyme),
    'galaxy_brain': ('c17eb4b6-d86c-4271-ab71-c6fdad425fa2', 'b8118962-9c8c-45d6-a0e9-f5b2c1d50bda', galaxy),
    'rolf': ('129a21c5-4a21-419f-86cf-6fba7e15ae60', '1fec5737-36b0-4c7d-aa84-48bc5cf9b548', rolf),
    'wisecrack': ('d25e0a53-c9ed-440d-a580-9d6058dfa0d8', '1d28f98c-0708-476e-bd55-d100b90ad881', wisecrack),
    'groupthink': ('322836c8-0b7d-4bdd-a736-63b66f90c8aa', '1a709711-8351-48c9-9275-cc5aef65878e', groupthink),
    'clowns_applaud_insanity': ('4efb99a2-a44e-4d7e-bdc6-395f8fa4df55', '0c4ff8bd-1c02-4de1-95bd-6161583d38af', clowns),
    'climb_the_ladder': ('7458129f-b6d0-474e-a569-252f2075f7cc', '4c488e4d-1b07-4df0-91ad-e74b2c8d3828', ladder),
}


def build(name):
    prod_id, staging_id, fn = GAMES[name]
    prod = fetch(PROD_API + prod_id)['raw']
    raw = copy.deepcopy(prod)
    set_models(raw)
    fn(raw)
    out = ROOT / 'game_jsons' / f'{name}_ai.json'
    base = ROOT / 'game_jsons' / f'{name}_ai.prod_baseline.json'
    out.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + '\n')
    base.write_text(json.dumps(prod, indent=2, ensure_ascii=False))
    before, after = validate_counts(base), validate_counts(out)
    base.unlink()
    n = json.dumps(raw).count('aiBotContext.enabled')
    print(f'{name}: {n} AI actions | validator (errors, warnings) prod {before} ai {after}'
          + ('' if before == after else '  <-- REGRESSION'))
    return raw, staging_id, before == after


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('games', nargs='*', help='subset of: ' + ', '.join(GAMES))
    ap.add_argument('--deploy', action='store_true', help='PATCH each staging setup')
    args = ap.parse_args()
    unknown = set(args.games) - set(GAMES)
    if unknown:
        ap.error(f'unknown game(s): {", ".join(sorted(unknown))}')
    for name in args.games or GAMES:
        raw, staging_id, ok = build(name)
        if args.deploy:
            if not ok:
                print(f'  skipped deploy for {name}: validator regression')
                continue
            status, match = deploy(staging_id, raw, name)
            print(f'  PATCH staging {staging_id[:8]}: {status} | matches build: {match}')


if __name__ == '__main__':
    main()
