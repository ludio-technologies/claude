#!/usr/bin/env python3
"""Quick Rules carousel for Court in Chaos."""
from tricks_kit import *

D = BASE + "images/court_in_chaos/"
A = lambda n: art(D + n + ".png")
WALL = art(BASE + "throne_room_mypz1x.png")
BACK = A("cardback")
WHO = ["Sam", "Priya", "Alex", "Maya"]
CHAR = dict(Sam="viceroy", Priya="treasurer", Alex="spymaster", Maya="general")
SX = seat_x(4)
REBEL, LOYAL = (214, 50, 50), (60, 110, 220)
# sigils printed on the cards used (V viceroy, W wizard, G general, T treasurer, S spymaster, B bishop)
SIG = dict(mandate_1="VS", judgment_1="BV", bribe_5="TW", bribe_1="TB", challenge_2="GV", judgment_2="BT", intrigue_2="SG", discord_2="WS", mandate_2="VT")


def blame(cards, who, rebel, disgrace=False):
    b = sum(who in SIG.get(c, "") for c in cards) + (1 if rebel else 3 * cards.count("plot"))
    return b * 2 if disgrace else b


def base(fr):
    table(fr, WALL, dark=0.55)


def who_row(fr, active=None, small=None, **kw):
    seats(fr, [(w, CHAR[w].title(), small[i] if small else "") for i, w in enumerate(WHO)], active=active, **kw)


H1 = ["mandate_1", "judgment_1", "bribe_5"]
assert blame(H1, "V", True) == 3
assert blame(H1[1:], "V", True) == 2 and blame(["bribe_5"], "V", True) == 1


def slide1(t):
    fr = Frame()
    base(fr)
    who_row(fr, active=0)
    card(fr, A("viceroy_plain"), 92, 124, 112, glow=REBEL if t > 2.6 else None)
    n = (1 if t > 1.2 else 0) + (1 if t > 1.9 else 0) + (1 if t > 2.6 else 0)
    for j, c in enumerate(H1):
        hit = "V" in SIG[c] and t > 1.2 + 0.7 * j
        card(fr, A(c), 238 + 112 * j, 112, 98, scale=back((t - 0.15 * j) / 0.3), glow=GREEN if hit else None)
        if hit:
            pill(fr, "+1", RED, 238 + 112 * j, 206, (t - 1.2 - 0.7 * j) / 0.25, 17)
    pill(fr, "Rebel: +1", REBEL, 92, 222, (t - 2.6) / 0.25, 16, ink=WHITE)
    fr.text(566, 80, "Blame", font("Bold", 18), WHITE)
    fr.text(566, 126, str(n), font("Black", 54), GOLD)
    cap(fr, "Dodge the Blame!", "+1 for each card in hand with your sigil. Rebels get +1 more.")
    return fr


def slide2(t):
    fr = Frame()
    base(fr)
    who_row(fr, active=0)
    played, gave = t > 1.0, t > 2.6
    n = 1 if gave else 2 if played else 3
    fr.text(90, 34, "Blame pile", font("Bold", 15), WHITE)
    card(fr, A("bribe_1"), 90, 118, 100)
    for j, c in enumerate(H1):
        x, y = 238 + 112 * j, 112
        if j == 0 and t >= 1.0:
            x, y = fly(t, 1.0, (x, y), (90, 118), 0.6)
        if j == 1 and t >= 2.6:
            x, y = fly(t, 2.6, (x, y), (SX[1], 290), 0.6)
            if t > 3.2:
                continue
        card(fr, A(c), x, y, 98, glow=GOLD if (j == 0 and t < 1.0) or (j == 1 and 2.0 < t < 2.6) else None)
    pill(fr, "Sam plays a Mandate on a Bribe", WHITE, 240, 222, window(t, 1.2, 2.4), 15)
    pill(fr, "Mandate: give a card to a Loyal player", GOLD, 270, 222, (t - 2.5) / 0.25, 15)
    fr.text(566, 80, "Blame", font("Bold", 18), WHITE)
    fr.text(566, 126, str(n), font("Black", 54), GOLD)
    cap(fr, "Play a card, do what it says", "It can't be the same type as the top card of the Blame pile.")
    return fr


PILE = ["bribe_1", "mandate_1", "challenge_2"]
assert blame(PILE, "T", False) == 1 and blame(PILE, "V", True) == 3


def slide3(t):
    fr = Frame()
    base(fr)
    who_row(fr, active=1)
    lost = t > 4.2
    for j, c in enumerate(PILE):
        x, y = 92 + 108 * j, 112
        if j == 2:
            if t < 0.5:
                continue
            x, y = fly(t, 0.5, (SX[1], 300), (x, y), 0.6)
        if lost:
            x, y = fly(t, 4.2 + 0.1 * j, (x, y), (SX[0], 290), 0.5)
            if t > 4.8 + 0.1 * j:
                continue
        card(fr, A(c), x, y, 98)
    pill(fr, "Priya challenges Sam", WHITE, 200, 212, window(t, 1.2, 4.2), 16)
    pill(fr, "Priya: 1 Blame", NAMES["Priya"], 504, 70, (t - 2.0) / 0.25, 17, ink=WHITE)
    pill(fr, "Sam: 2 + 1 as a Rebel = 3", NAMES["Sam"], 504, 116, (t - 2.8) / 0.25, 16, ink=WHITE)
    pill(fr, "Sam takes the whole pile!", RED, 490, 172, (t - 4.0) / 0.25, 17)
    cap(fr, "Challenge someone to a duel", "Compare Blame in the pile. Whoever has more takes every card.")
    return fr


def slide4(t):
    fr = Frame()
    table(fr, WALL, dark=0.55, h=300)
    pairs = [("viceroy", "mandate", "Politics"), ("treasurer", "bribe", "Swindle"), ("wizard", "discord", "Magick")]
    cur = min(2, int(t / 1.7))
    for i, (r, c, s) in enumerate(pairs):
        x = 122 + 198 * i
        card(fr, A(r + "_plain"), x - 40, 134, 100, glow=GOLD if i == cur else None, dim=0 if i == cur else 0.5)
        card(fr, A(c + "_1"), x + 50, 134, 66, glow=GOLD if i == cur else None, dim=0 if i == cur else 0.5)
        pill(fr, s, GOLD if i == cur else PANEL, x, 246, 1, 18, ink=INK if i == cur else WHITE)
    cap(fr, "Every character has a special", "Playing your own type of card triggers its bonus action.")
    return fr


H5 = ["plot", "bribe_5", "judgment_2"]
assert blame(H5, "S", False) == 3 and blame(H5[1:], "S", True, True) == 2


def slide5(t):
    fr = Frame()
    base(fr)
    who_row(fr, active=2)
    sw = t > 2.2
    card(fr, A("spymaster_plain"), 92, 112, 104, glow=REBEL if sw else LOYAL)
    pill(fr, "Rebel" if sw else "Loyal", REBEL if sw else LOYAL, 92, 210, 1, 17, ink=WHITE)
    for j, c in enumerate(H5):
        x, y = 220 + 92 * j, 112
        if j == 0 and t >= 1.6:
            x, y = fly(t, 1.6, (x, y), (x, -120), 0.5)
        if y > -90:
            card(fr, A(c), x, y, 82, glow=RED if j == 0 else None)
    if t > 2.6:
        card(fr, A("disgrace"), 220, 112, 82, scale=back((t - 2.6) / 0.3))
    pill(fr, "Plot: +3 if you're Loyal", RED, 300, 210, window(t, 0.4, 1.8), 16)
    pill(fr, "Switch sides, gain Disgrace", GOLD, 300, 210, (t - 2.2) / 0.25, 16)
    fr.text(552, 60, "Blame", font("Bold", 18), WHITE)
    fr.text(552, 104, "2" if t > 2.9 else "3", font("Black", 50), GOLD)
    if t > 3.1:
        fr.text(552, 150, "Rebel 1, x2", font("Bold", 16), WHITE)
    cap(fr, "Plots and Bribes switch sides", "Disgrace doubles your Blame. The Favour card wins you ties.")
    return fr


def slide6(t):
    """Maya: 2 Blame + 3 cards left = 5. Sam 8, Priya 4, Alex 2."""
    fr = Frame()
    base(fr)
    left = ["intrigue_2", "discord_2", "mandate_2"]
    if t >= 0.4:
        card(fr, A("declare"), *fly(t, 0.4, (SX[3], 300), (110, 112), 0.6), 98)
    for j, c in enumerate(left):
        if t >= 1.2 + 0.25 * j:
            card(fr, A(c), 250 + 94 * j, 108, 82, scale=back((t - 1.2 - 0.25 * j) / 0.3))
    pill(fr, "Maya declares with 3 cards left", WHITE, 160, 216, window(t, 0.9, 9), 15)
    pill(fr, "+3 Blame", RED, 344, 186, (t - 2.0) / 0.25, 17)
    card(fr, A("queen"), 560, 112, 100, scale=back((t - 2.6) / 0.3))
    rev = t > 3.2
    vals = [8, 4, 2, 5]
    assert 2 + 3 == 5 and max(vals) == vals[0] and blame(left, "G", True) == 2
    seats(fr, [(w, f"{v} Blame" if rev else "?") for w, v in zip(WHO, vals)], active=3 if not rev else None, gold=(3,) if t > 4.8 else ())
    for i, s, c in ((0, "Beheaded", RED), (1, "Banished", GRAY), (2, "Banished", GRAY), (3, "Blessed", GREEN)):
        pill(fr, s, c, SX[i], 344, (t - 3.9 - (0.5 if i else 0)) / 0.25, 13)
    cap(fr, "Declare to end the game", "Most Blame gets beheaded. The declarer is blessed if they survive.")
    return fr


SLIDES = [(slide1, 4.8), (slide2, 5.2), (slide3, 6.2), (slide4, 5.1), (slide5, 5.2), (slide6, 6.4)]
if __name__ == "__main__":
    kit_cli("court_in_chaos", SLIDES)
