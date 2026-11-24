#!/usr/bin/env python3
"""Quick Rules carousel for Euchre. Its cards live on deckofcardsapi.com, not Cloudinary."""
from tricks_kit import *

WALL = art(BASE + "midwest_jdammx.jpg", 700)
_p = art(BASE + "v1694482260/pirate_cardback_cii39m.png").resize((300, 300), Image.LANCZOS)
BACK = Image.new("RGBA", (310, 431), (255, 255, 255, 255))
BACK.paste(_p, (5, 65), _p)
RED_T, BLUE_T = (216, 50, 50), (78, 193, 208)
WHO = ["Sam", "Priya", "Alex", "Maya"]                 # Sam + Alex are Red, Priya + Maya Blue
COL = {"Sam": RED_T, "Alex": RED_T, "Priya": (40, 140, 158), "Maya": (40, 140, 158)}
SX = seat_x(4)
SUIT = {"H": "hearts", "D": "diamonds", "C": "clubs", "S": "spades"}


def E(code):
    """The game's own card image, e.g. JH, 0H (ten), cached like art()."""
    url = f"https://deckofcardsapi.com/static/img/{code}.png"
    if url not in E.seen:
        path = ART / (hashlib.sha1(url.encode()).hexdigest() + ".png")
        if not path.exists():
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
        E.seen[url] = Image.open(path).convert("RGBA")
    return E.seen[url]


E.seen = {}


def names(fr, big=("", "", "", ""), small=None, **kw):
    seats(fr, [(w, b, "trick" if small == "tricks" and b == 1 else small) if small else (w, b) for w, b in zip(WHO, big)], colors=COL, **kw)


def slide1(t):
    """Sam deals and flips the Queen of Hearts. Priya passes, Alex orders it up."""
    fr = Frame()
    table(fr, WALL, dark=0.45)
    pile(fr, BACK, 262, 112, 84)
    fl, front = flip_at(t, 0.5)
    card(fr, E("QH") if front else BACK, 378, 112, 88, flip=fl, glow=GOLD if t > 3.6 else None)
    act = None if t < 1.0 else 1 if t < 2.3 else 2 if t < 3.6 else None
    names(fr, ("Red dealer", "Blue team", "Red team", "Blue team"), active=act, h=80)
    k = window(t, 1.4, 3.4)
    if k:
        speech(fr, "Pass", SX[1], 222, k, size=19)
    if t > 2.7:
        speech(fr, "Order it up!", SX[2], 222, ease((t - 2.7) / 0.25), size=19)
    pill(fr, "Hearts is trump!", RED_T, 530, 112, ease((t - 3.8) / 0.3), 18)
    cap(fr, "A flipped card proposes trump", "If all pass, go around again to name a suit. The dealer must pick.")
    return fr


HAND = ["KH", "9H", "JD", "AS", "9C"]


def slide2(t):
    """The dealer takes the flipped card, then discards one (6 -> 5 cards)."""
    fr = Frame()
    table(fr, WALL, dark=0.45)
    got, off = t >= 1.3, t >= 3.0
    n = 5 + got - off
    x0 = 92
    for j, c in enumerate(HAND):
        x = x0 + j * 76
        if c == "9C" and off:
            x, y = fly(t, 3.0, (x, 126), (565, 126), 0.5)
            card(fr, BACK if t > 3.2 else E(c), x, y, 78)
            continue
        card(fr, E(c), x, 126 - (12 if c == "9C" and t > 2.4 else 0), 78, glow=GOLD if c == "9C" and t > 2.4 else None)
    x, y = fly(t, 0.8, (565, 126), (x0 + 5 * 76, 126), 0.5)
    card(fr, E("QH"), x, y, 78, glow=GOLD if t < 2.0 else None)
    pill(fr, "Sam picks up the Queen", WHITE, 320, 216, window(t, 0.6, 2.2), 17)
    pill(fr, "...and discards one", WHITE, 320, 216, ease((t - 2.4) / 0.3), 17)
    names(fr, (f"{n} cards", "5 cards", "5 cards", "5 cards"), h=80, active=0 if t < 3.6 else None)
    cap(fr, "The dealer picks it up", "Then they discard one card face down, so they're back to 5.")
    return fr


T1 = [(0.5, 1, "AC"), (1.2, 2, "0C"), (1.9, 3, "QC"), (3.1, 0, "9H")]
FULL = [(p[0], p[1], SUIT[p[2][1]], {"0": "10"}.get(p[2][0], p[2][0])) for p in T1]
assert won_by(FULL, trump="hearts") == 0 and seats_around(T1) and "QC" not in HAND


def slide3(t):
    fr = Frame()
    table(fr, WALL, dark=0.45)
    trick(fr, t, T1, E, 4, 0, 3.9, w=82, y=108)
    pill(fr, "Clubs were led", WHITE, 320, 212, window(t, 0.8, 2.3), 16)
    pill(fr, "Sam has no clubs: time to trump!", WHITE, 320, 212, window(t, 2.3, 3.8), 16)
    pill(fr, "Trump beats the Ace", GOLD, 320, 212, ease((t - 3.9) / 0.3), 18)
    names(fr, (1 if t > 4.3 else 0, 0, 0, 0), "tricks", active=turn(t, T1), gold=(0,) if t > 4.3 else ())
    cap(fr, "Follow suit, or play a trump", "Left of the dealer leads first. Then each trick's winner leads.")
    return fr


ORDER = ["JH", "JD", "AH", "KH", "QH", "0H", "9H"]


def slide4(t):
    fr = Frame()
    table(fr, WALL, dark=0.45, h=346)
    pill(fr, "When hearts is trump", RED_T, 320, 46, 1, 18)
    for j in range(2):
        k = (t - 0.4 - 1.2 * j) / 0.4
        x = 188 + 210 * j
        if k > 0:
            card(fr, E(ORDER[j]), x, 142, 96, scale=back(k), glow=GOLD if 0.4 + 1.2 * j < t < 1.6 + 1.2 * j or t > 4.5 else None)
            pill(fr, ["Right Bower: 1st", "Left Bower: 2nd"][j], GOLD, x, 226, ease(k - 0.6), 16)
    pill(fr, "Counts as a heart!", RED_T, 528, 142, ease((t - 2.4) / 0.3), 15)
    for j, c in enumerate(ORDER[2:]):
        k = (t - 3.2 - 0.2 * j) / 0.35
        if k > 0:
            card(fr, E(c), 320 + (j - 2) * 72, 298, 60, scale=back(k))
    cap(fr, "Jacks are the top trumps", "The trump Jack is highest. The other Jack of its color is next.")
    return fr


ROWS = [("Win 3 or 4 tricks", "1 point"), ("Win all 5 (a march)", "2 points"), ("Win fewer than 3", "Other team gets 2")]


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.6, h=346)
    up = t >= 4.0
    for i, (n, sc, c) in enumerate([("Red (makers)", 10 if up else 8, RED_T), ("Blue", 6, (40, 140, 158))]):
        x = 40 + i * 290
        fr.rrect(x, 32, 270, 46, 23, c, outline=WHITE if i == 0 else None, width=3)
        fr.text(x + 22, 55, n, font("Black", 20), WHITE, "lm")
        fr.text(x + 248, 55, str(sc), font("Black", 26), WHITE, "rm")
    for j, (a, b) in enumerate(ROWS):
        k = ease((t - 0.3 - 0.8 * j) / 0.3)
        if k <= 0:
            continue
        y, on = 98 + j * 66, j == 1 and t >= 3.0
        fr.rrect(60, y, 520, 54, 14, (30, 38, 56), outline=GOLD if on else (90, 100, 124), width=3 if on else 2)
        fr.text(84, y + 27, a, font("Black", 21), WHITE, "lm")
        fr.text(556, y + 27, b, font("Black", 20), GOLD if j < 2 else (255, 150, 140), "rm")
    pill(fr, "Red took all 5!", GOLD, 320, 324, window(t, 3.0, 4.3), 22)
    pill(fr, "Red wins!", GOLD, 320, 324, ease((t - 4.4) / 0.3), 26)
    cap(fr, "Makers need 3 of the 5 tricks", "Makers named trump. Miss and you're euchred! First to 10 wins.")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.0), (slide3, 5.8), (slide4, 6.0), (slide5, 6.2)]
if __name__ == "__main__":
    kit_cli("euchre", SLIDES)
