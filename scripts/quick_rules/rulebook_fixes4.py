#!/usr/bin/env python3
"""Fourth batch of RULEBOOK-ONLY corrections (Ankit, 2026-11-24: "yes, fix the outdated
rulebooks"). Tutorials are on hold. Every edit was traced in the live game JSON.

    rulebook_fixes4.py plan <out.json> | verify | repo
"""
import glob, json, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
index = {r["slug"]: r for r in json.load(open(HERE / "cache/dossiers/_index.json"))}
HOST_ENDS = "After each round, the host chooses whether to play another round (keeping or resetting the scores) or to end the game. When the game ends, the player with the most points wins."
POINTS = "Each card your team guesses correctly is worth 1 point in Round 1, 2 points in Round 2, and 3 points in Round 3."
R1 = ("The Constraints", "In Round 1, the Cluegivers cannot use any words included in the phrase on the card.",
      "In Round 1, the Cluegivers can use words, sounds and acting, but cannot use any part of the phrase on the card.")
T60 = ("Overview", "This continues until the 45-second timer runs out", "This continues until the 60-second timer runs out")
# slug -> [(section title, old, new)]; a 4th item "title" edits the section title instead
RULES = {
    "emeralds": [  # End game? vote, no round limit
        ("The game ends after 3 rounds", "The player with the most points wins.", HOST_ENDS),
        ("The game ends after 3 rounds", "The game ends after 3 rounds", "The host decides when the game ends", "title")],
    "topaz_25": [  # same vote; deck set 3 = ranks 1-9 (topaz 0-9 without 5)
        ("The game ends after 3 rounds", "The player with the most points wins.", HOST_ENDS),
        ("The game ends after 3 rounds", "The game ends after 3 rounds", "The host decides when the game ends", "title"),
        ("Deck composition", "For a 3-player game, the numbers 1-12 in each suit are used.", "For a 3-player game, the numbers 1-9 in each suit are used."),
        ("Deck composition", "It contains the numbers 0-13 with the 5 missing.", "It contains the numbers 0-13 (or 0-9 in a 3-player game) with the 5 missing.")],
    "chasm": [("Deck composition", "the numbers 1-9 in each of the 3 suits", "the numbers 1-11 in each of the 3 suits")],  # deck: 33 cards
    "anger_management": [  # bid targets = sublist 0..cardsToDeal
        ("Bidding", "(between 0 and N inclusive)", "(between 0 and 11-N inclusive)")],
    "gaslight": [  # only the right Travelers are paid: 10 x how many were right
        ("Scoring", "Travelers get 10 points per Traveler (including the Beacon) who guessed correctly.",
         "Each Traveler who guessed correctly gets 10 points per Traveler (including the Beacon) who guessed correctly. Travelers who guessed incorrectly get 0 points.")],
    "concealment": [("Overview", "Everyone sees a grid of 15 words", "Everyone sees a grid of 16 words")],  # 4x4
    "royal_mafia": [  # highest bidder pays thisBid; others (thisBid + 1) // 2
        ("Money and Dictator", "(Tied bids are broken randomly.)", "(Tied bids are broken randomly.) The Dictator pays their full bid; everyone else pays half of their bid, rounded up.")],
    "eclipse": [  # 90 s idle vote (majority can end it), then a random first Accuser with 90 s, else random target
        ("Day Phase", "The day phase starts with a random Accuser who will get eliminated at the end of the day phase unless an accusation is made. This random Accuser is announced halfway through the day phase.",
         "The day phase starts with 90 seconds of open discussion, which a majority can end early. Then a random player is named the first Accuser and has 90 seconds to accuse someone. If they don't, a random player is accused for them.")],
    "yo_ho_ho": [("Winning a trick", "the Mermaid wins.<<br><br>", "the Mermaid wins.<br><br>")],
    "super_dark": [("Super PACs", "OR if all player run out of money.", "OR if all players run out of money.")],
    "galactic_shogun": [  # groups 20-21: each player with cards gives one, they are shuffled and dealt back
        ("Duplicator", "Duplicator", "Duplicator", "title")],  # placeholder, replaced below
    "who_goes_there": [  # createMixVote duration 180, poll target SKIP
        ("Mob Rule", "If they are a Thing, they die.", "If they are a Thing, they die. Each check lasts up to 3 minutes, and players can also vote to SKIP it.")],
    "fishbowl": [  # timeLeft 60; typeToCards 8/12/15; delta = round x cards guessed this turn
        ("Overview", "Each Cluegiver receives a deck of 20 cards with phrases on them.", "Each Cluegiver receives a deck of 8, 12, or 15 cards (depending on the game length chosen at the start) with phrases on them."),
        T60,
        ("Points", "At the end of a round, the winning team receives points equal to the number of cards that the other team could NOT guess. (This is the total number of cards across the team's starting deck and discard pile.)", POINTS),
        R1],
    "fishbowl_league": [  # "($1), tap to choose the Red team! Everyone else joins Blue." + Random!
        ("Overview", "Players are randomly assigned to either the Red team or the Blue team at the start of the game.",
         "At the start of the game, the host chooses the Red team (or lets Ludio pick randomly), and everyone else is on the Blue team."),
        T60,
        ("Points", "At the end of a round, the winning team receives points equal to the number of cards in the other team's discard pile.", POINTS),
        R1],
    "grunt": [  # hand = easy + hard + pass; scored card, other skipped; pass skips both
        ("Overview", "The Bard sees a card and must describe the word or phrase to their teammates using only one-syllable words.",
         "The Bard gets an easy card and a hard card, and picks one of them to describe to their teammates using only one-syllable words."),
        ("Overview", "the Bard taps the card to score points (1pt for easy cards, 3pts for hard cards). Stuck? Tap PASS for a –1 penalty and move on.",
         "the Bard taps the card to score points (1pt for easy cards, 3pts for hard cards), and the other card is skipped. Stuck? Tap PASS to skip both cards for a –1 penalty.")],
    "sound_act_draw": [  # createDrawing 75; winners list up to 6 + currentPlayer, +1; vote when gameLoopIndex % 3 == 2
        ("Overview", "You then have 60 seconds to sound, act, and/or draw", "You then have 75 seconds to sound, act, and/or draw"),
        ("Overview", "and click on that player - both of you earn a point.", "and click on that player - both of you earn a point. (If several players guess it at the same time, you can click up to 6 of them.)"),
        ("Overview", "The game ends when someone hits N points, where N is determined by the number of players in the game (if you're curious, N = 3 + (30 / # players)). The players with the most points win!",
         "After every 3 turns, everyone votes on whether to keep playing. When the group decides to stop, the players with the most points win!")],
    "the_score": [  # randomLengths 0 = [4, 3, 3, 2, 2]
        ("Act cards", "in such a way that Acts 1 and 3 are 4 cards \"long\" while Acts 2, 4, and 5 are 2 cards \"long\".",
         "in such a way that Acts 1 to 5 are 4, 3, 3, 2, and 2 cards \"long\". Your group can also choose to play with random Act lengths.")],
    "cops_and_robbers": [  # applyBustOnOwnStash; probeTargets = own cell + 4 orthogonal; stash header to everyone
        ("Cop actions", "that Robber is busted).", "that Robber is busted, unless they are on one of their own stashes that they have already visited).")],
    "pageant": [  # getPlayersWithMinScore; Overflow groups
        ("Fewest points wins", "(a tie is broken by who collected fewer cards)", "(ties share the win)"),
        ("Taking a turn", "Play one card to the end of the lineup, then draw back up to 5.", "Play one card to the end of the lineup, then draw back up to 5. If the stage is full, the contestant at the front of the lineup is discarded first.")],
    "picky_eaters": [  # timeBanks 120, remaining + 5, max(30, bank); items only in currentPlayer's hand play
        ("Time banks", "a time bank of 5 minutes", "a time bank of 2 minutes"),
        ("Time banks", "you get 30 seconds added to your time bank", "you get 5 seconds added to your time bank"),
        ("Playing a special item", "Special items can be played at any time.", "Special items can be played as your action on your turn."),
        ("Playing a recipe", "to compensate for the missing ingredient.", "to compensate for the missing ingredient.<br><br>You can have up to 5 recipes on the table. You can also play a recipe on top of one of your own recipes to replace it.")],
    "portfolio": [  # the deck check happens in Advance turn, after invest/sell
        ("Scoring", "When the last card is drawn, hands are added to the portfolios.", "When the last card is drawn, that player finishes their turn and then hands are added to the portfolios.")],
    "old_money": [  # pIsCast = in castOut AND NOT allCast
        ("Cast out", "are cast out and cannot win, however grand their status.", "are cast out and cannot win, however grand their status. (If everyone has the same amount left, nobody is cast out.)")],
    "which_craft": [  # Village win: witchLosesAuto AND everyoneRevealedButWitch; accused skipped in the tally; (n + 1) // 2 coins
        ("Village", "2) The Witch curses the Village but incorrectly guesses someone's role during one of their guesses.",
         "2) The Witch curses the Village but incorrectly guesses someone's role during one of their guesses.<br>3) Everyone except the Witch has been revealed, and the Witch can no longer make up for their missing potions."),
        ("Witch Trials", "The votes are tallied,", "The votes (except the accused player's) are tallied,"),
        ("Starting deck", "1 Coins card for every 2 players in the game,", "1 Coins card for every 2 players in the game (rounded up),"),
        ("Reveal Role", "The Witch cannot player their Reveal Role card", "The Witch cannot play their Reveal Role card")],
    "court_in_chaos": [  # playableSuits falls back to ["declare"]
        ("The Declare card", "if you have at most 6 other cards in your hand.", "if you have at most 6 other cards in your hand, or if you have no other card you can play.")],
    "passengers": [  # max same-color Souls per boat; one per adjacent Demon-Soul pair
        ("Soul Scoring", "They also score 1 bonus point for every boat with 2 Souls, 2 bonus points for every boat with 3 Souls, and 3 bonus points for every boat with 4 Souls.",
         "They also score 1 bonus point for every boat with 2 Souls of the same color, 2 bonus points for every boat with 3, and 3 bonus points for every boat with 4."),
        ("Demon Scoring", "They also score 1 bonus point for every Demon that is adjacent to a Soul of the same color.", "They also score 1 bonus point each time a Demon is adjacent to a Soul of the same color.")],
    "mad_match_up": [  # playableExclude when loopIndex = 0
        ("Special cards", "There are two types of special cards in the deck: Target cards and Swing cards.", "There are two types of special cards in the deck: Target cards and Swing cards. They cannot be played on the first turn of a round.")],
    "stoneball": [  # maxRounds 5/8; stones 2/3; snow 3/5; +40; no unique winner = nobody
        ("Overview", "There are 8 snowball fights,", "There are 8 snowball fights (or 5 in a short game),"),
        ("Items", "The player with the most marshmallows at the end of the game earns an bonus 60 points.", "The player with the most marshmallow cards at the end of the game earns a bonus 40 points (if nobody ties them)."),
        ("Snowballs and stoneballs", "Each player starts with 3 stoneballs and 5 snowballs.", "Each player starts with 3 stoneballs and 5 snowballs (or 2 stoneballs and 3 snowballs in a short game).")],
    "dodgeball": [("Overview", "2 teams, Red and Blue.", "2 teams, Green and Blue.")],
    "dodgeball_league": [  # Green/Blue captain votes; Green captain picks 2 or Random!
        ("Overview", "Players are divided into 2 teams, Red and Blue.",
         "Players are divided into 2 teams of 3, Green and Blue. One player volunteers to be the Green captain and another to be the Blue captain. The Green captain chooses 2 teammates (or lets Ludio pick randomly), and everyone else joins Blue.")],
    "fugitive": [  # deck_0_0 = 4..14; marshal deck set without_zero = 42 cards; win clause 3
        ("Setup", "grouped into 3 ranges: 1-14, 15-28, and 29-41.", "grouped into 3 ranges: 4-14, 15-28, and 29-41."),
        ("Setup", "3 random cards from the 1-14 range", "3 random cards from the 4-14 range"),
        ("Marshal", "They can also win in a Manhunt (see Mechanics).", "They can also win in a Manhunt (see Mechanics), or if all 3 hideout piles run out.")],
    "nothing_but_net": [  # hit if roll < 9 with a Pass, < 7 without (Ankit: easier is intended); defense always drafts, tricks only if behind
        ("Taking a shot", "turns it into a tougher 3-point attempt.", "turns it into an easier 3-point attempt."),
        ("Catch-up drafts", "pushes their score past a multiple of three, the trailing player gets to draft a fresh card — a face-up offense or defense card, or one of their own tricks —",
         "pushes their score to or past a multiple of three, the other player gets to draft a fresh card — a face-up offense or defense card, or (if they are behind) one of their own tricks —")],
}
del RULES["galactic_shogun"]  # handled as a new section
NEW_SECTIONS = {"galactic_shogun": ("Duplicator", {"title": "Vortex Smoke Bomb", "text": "Each player who still has cards chooses one card from their hand. The chosen cards are shuffled, and each of these players receives one."})}


def get(slug):
    d = json.load(urllib.request.urlopen("https://try.ludio.gg/api/setup/" + index[slug]["id"]))
    d.pop("creator", None)
    return d


def apply(slug, rules):
    rules = json.loads(json.dumps(rules))
    cells = [(c.get("title") or "", c) for r in rules for c in r["content"]]
    for e in RULES.get(slug, []):
        title, old, new, field = (*e, "text")[:4] if len(e) == 3 else e
        hit = [c for t, c in cells if t == title and old in c[field]]
        assert len(hit) == 1 and hit[0][field].count(old) == 1, (slug, title, len(hit), old[:60])
        hit[0][field] = hit[0][field].replace(old, new)
    if slug in NEW_SECTIONS:
        before, sec = NEW_SECTIONS[slug]
        assert not any(t == sec["title"] for t, _ in cells), slug
        where = [(r, i) for r in rules for i, c in enumerate(r["content"]) if c.get("title") == before]
        assert len(where) == 1, (slug, len(where))
        where[0][0]["content"].insert(where[0][1], dict(sec))
    return rules


SLUGS = sorted(set(RULES) | set(NEW_SECTIONS))
cmd = sys.argv[1]
if cmd == "plan":
    bk, plan = {}, []
    for slug in SLUGS:
        s = get(slug)
        new = apply(slug, s["rules"])
        bk[slug] = {k: v for k, v in s.items() if k != "raw"}
        plan.append({"id": s["id"], "n": s["name"], "old": s["rules"], "rules": new})
    (HERE / f"rules_backup_corrections4_{time.strftime('%Y%m%d_%H%M%S')}.json").write_text(json.dumps(bk, indent=1, ensure_ascii=False))
    Path(sys.argv[2]).write_text(json.dumps(plan, ensure_ascii=False, separators=(",", ":")))
    print("backed up", len(bk), "games;", sum(map(len, RULES.values())), "edits +", len(NEW_SECTIONS), "new section; all texts matched exactly once")
elif cmd == "verify":
    bk = json.load(open(sorted(glob.glob(str(HERE / "rules_backup_corrections4_*.json")))[-1]))
    for slug in SLUGS:
        s, b = get(slug), bk[slug]
        st = "APPLIED" if s["rules"] == apply(slug, b["rules"]) else "UNCHANGED" if s["rules"] == b["rules"] else "DIFFERENT"
        print(f"{slug:18s} {st}; other fields changed: {[k for k in b if k not in ('rules', 'updatedAt', 'quickRules') and s.get(k) != b[k]]}")
elif cmd == "repo":
    edits = [(e[1], e[2]) for es in RULES.values() for e in es if len(e) == 3 and len(e[1]) > 34]
    files = subprocess.run(["git", "-C", str(REPO), "ls-files", "-co", "--exclude-standard", "game_jsons", "new_games_2026"], capture_output=True, text=True).stdout.split("\n")
    for f in files:
        if not f.endswith("_describe.json") or "backup" in f:
            continue
        t = open(REPO / f, encoding="utf-8").read()
        o, n = t, 0
        for old, new in edits:
            for a, b in {(old, new), (json.dumps(old)[1:-1], json.dumps(new)[1:-1])}:
                if a in t:
                    n += t.count(a)
                    t = t.replace(a, b)
        if t != o:
            json.loads(t)
            open(REPO / f, "w", encoding="utf-8").write(t)
            print(n, f)
