#!/usr/bin/env python3
"""Which games each wave of the Quick Rules rollout covers; run to check coverage.
At most four groups (agents) run at once."""
import json
from pathlib import Path

DONE = ["hearts"]
WAVES = {
    "1A": "bs braggart coalition euchre spades roundabout willpower stockings",
    "1B": "rainbow_blackjack extreme_rainbow_blackjack expired shark pecking_order pickle jack_in_the_box one_more_step",
    "1C": "buffalo blank_in_4_words clowns_applaud_insanity climb_the_ladder groupthink handshake rolf wisecrack",
    "1D": "caption_contraption contour frantic photocopy sketch_off sketchophone snekophone who_drew_that",
    # team word games
    "2A": "categorical duplicate enigma interference one_word phantom_ink phantom_ink_league venn spectrum",
    # word games
    "2B": "grapheme is_it_a_word knockout letterbox squaffle squarefall lexicon contrarian",
    # card shedding / climbing / trick-like
    "2C": "emperor odometer parrot_party switcheroo spicy_peppers runner_up paper_tiger markup",
    # party / prompts
    "2D": "hot_take definitely galaxy_brain palette portmanteau rhyme_time who_said_what turing_test",
    # mafia family
    "3A": "classic_mafia hungarian_mafia royal_mafia mafia_shootout carte_royal_mafia who_goes_there eclipse super_dark",
    # social deduction with locations/roles
    "3B": "a_day_in_oz a_night_in_oz clash_on_baker_street concealment evil_santa gaslight lunch_thief party_crasher deal_or_death",
    # strategic cards
    "3C": "anger_management bull_run chasm emeralds greater_fool kryptonite topaz_25 yo_ho_ho",
    # card + social deduction
    "3D": "an_apple_a_day not_my_problem rat_in_the_kitchen galactic_shogun spy_noir spycraft ousted nothing_to_declare",
    # big strategic / set collection
    "4A": "convoy pageant picky_eaters portfolio mad_match_up old_money which_craft court_in_chaos passengers",
    # two player and sport-like
    "4B": "fugitive intransitive nothing_but_net tug stoneball dodgeball dodgeball_league triplets",
    # performance / teams / party
    "4C": "fishbowl fishbowl_league grunt sound_act_draw main_event the_score bingo cops_and_robbers",
    # trivia / co-op / misc
    "4D": "ballpark hot_streak jackpot_genius coffee_up oxygen piranha_puzzle",
}
if __name__ == "__main__":
    index = {r["slug"] for r in json.load(open(Path(__file__).parent / "cache/dossiers/_index.json"))} - {"team_trivia"}
    every = DONE + [g for w in WAVES.values() for g in w.split()]
    print("games:", len(every), "unique:", len(set(every)), "in scope:", len(index))
    print("missing:", sorted(index - set(every)), "unknown:", sorted(set(every) - index))
