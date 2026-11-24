#!/usr/bin/env python3
"""Quick Rules carousel for BS."""
from tricks_kit import *

_back = art(BASE + "moon_cardback_slq8hd.webp")
_inner = _back.crop((110, 0, 372, 367)).resize((242, 340), Image.LANCZOS)   # card-shaped, moon kept
BACK = Image.new("RGBA", (262, 360), (205, 216, 236, 255))  # pale rim so it reads on the dark lake
BACK.paste(_inner, (10, 10))
WALL = art(BASE + "cave_wallpaper_i8brmi.jpg", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
SX = seat_x(4)
ORDER = "A 2 3 4 5 6 7 8 9 10 J Q K".split()
PILE = (330, 112)
CALL = (430, 206)          # the "Call BS?" button


def ranks(fr, i):
    """The rank that has to be played, on an Ace-to-King track."""
    for j, r in enumerate(ORDER):
        x, on = 56 + j * 44, j == i
        fr.rrect(x - 18, 24, 36, 32, 8, GOLD if on else (24, 34, 52), outline=WHITE if on else None, width=2)
        fr.text(x, 40, r, font("Black", 18), INK if on else (140, 152, 176))


def heap(fr, n, at=PILE):
    """The communal pile: n face-down cards, loosely stacked."""
    rnd = random.Random(3)
    for j in range(n):
        dx, dy, rot = rnd.uniform(-16, 16), rnd.uniform(-8, 8), rnd.uniform(-25, 25)
        card(fr, BACK, at[0] + dx, at[1] + dy, 62, rot=rot)


def board(fr, counts, active=None, **kw):
    seats(fr, [(w, c, "card" if c == 1 else "cards") for w, c in zip(WHO, counts)], active=active, **kw)


def slide1(t):
    """Aces, then 2s, then 3s, then 4s: cards go down and the pile grows."""
    fr = Frame()
    table(fr, WALL)
    plays = [(0.7, 0, 1, "One Ace!"), (2.1, 1, 2, "Two 2s!"), (3.5, 2, 1, "One 3!"), (4.9, 3, 1, "One 4!")]
    done = [p for p in plays if t >= p[0] + 0.5]
    step = min(len([p for p in plays if t >= p[0] + 1.3]), 3)
    ranks(fr, step)
    counts = [13] * 4
    for p in plays:
        if t >= p[0]:
            counts[p[1]] -= p[2]
    heap(fr, sum(p[2] for p in done))
    board(fr, counts, active=step)
    for pt, i, n, say in plays:
        if pt <= t < pt + 0.5:
            for j in range(n):
                x, y = fly(t, pt, (SX[i] + 18 * j, 290), (PILE[0] + 10 * j, PILE[1]), 0.5)
                card(fr, BACK, x, y, 62)
        k = window(t, pt, pt + 1.3)
        if k:
            speech(fr, say, SX[i], 222, k)
    cap(fr, "Get rid of all your cards", "Each turn has a rank: Aces, then 2s, then 3s, up to Kings and back.")
    return fr


LIE = [("diamonds", "9"), ("spades", "J")]
HAND = [("spades", "A"), ("clubs", "2"), ("diamonds", "3"), ("hearts", "4"), ("clubs", "6"), ("spades", "7"),
        ("diamonds", "7"), ("diamonds", "9"), ("spades", "J"), ("hearts", "Q"), ("clubs", "Q"), ("clubs", "K")]


def slide2(t):
    """Sam owes 5s, has none, and plays a 9 and a Jack as 'Two 5s'."""
    fr = Frame()
    table(fr, WALL)
    ranks(fr, 4)
    heap(fr, 7 if t >= 3.5 else 5, (552, 140))
    played = t >= 3.0
    board(fr, [10 if played else 12, 11, 12, 12], active=0)
    x0, gap = 70, 33
    for j, c in enumerate(HAND):
        x = x0 + j * gap
        up = j in (7, 8) and t >= 1.2 + 0.5 * (j - 7)
        if j in (7, 8) and played:
            if t < 3.5:
                x, y = fly(t, 3.0, (x, 132), (552, 140), 0.5)
                card(fr, BACK, x, y, 62)
            continue
        card(fr, C(*c), x, 140 - (16 if up else 0), 80, glow=GOLD if up else None)
    pill(fr, "Sam has no 5s...", WHITE, 250, 222, window(t, 0.4, 2.9), 16)
    if t >= 3.4:
        speech(fr, "Two 5s!", SX[0] + 10, 226, ease((t - 3.4) / 0.25), size=20)
    cap(fr, "Play 1 to 4 cards face down", "You can lie about what they are. Sam plays a 9 and a Jack!")
    return fr


def call_button(fr, t, click):
    on = t >= click
    fr.shadow_rrect(CALL[0] - 92, CALL[1] - 26, 184, 52, 14, RED if not on else (150, 50, 46), WHITE, 3)
    fr.text(CALL[0], CALL[1], "Call BS?", font("Black", 26), WHITE)


def reveal(fr, t, t0, cards, x, y, gap=58):
    for j, c in enumerate(cards):
        fl, front = flip_at(t, t0 + 0.25 * j)
        card(fr, C(*c) if front else BACK, x + gap * j, y, 70, flip=fl)


def slide3(t):
    """Priya calls BS on Sam's 'Two 5s'. He lied: 5 + 2 cards go to him."""
    fr = Frame()
    table(fr, WALL)
    ranks(fr, 4)
    k = t >= 4.4
    board(fr, [17 if k else 10, 11, 12, 12], badges={0: ("+7", RED, ease((t - 4.4) / 0.3))} if k else None)
    if t < 3.7:
        heap(fr, 5)
    if t < 3.7:
        reveal(fr, t, 1.8, LIE, 460, 112, 76)
    call_button(fr, t, 1.1)
    if t < 1.9:
        speech(fr, "Two 5s!", SX[0] + 10, 222, 1, size=20)
    pill(fr, "It was a lie!", RED, 150, 112, ease((t - 2.6) / 0.3), 24)
    if 3.7 <= t < 4.4:
        for j in range(7):
            x, y = fly(t, 3.7, (PILE[0] + 12 * j - 20, PILE[1]), (SX[0] + 6 * j - 18, 300), 0.6)
            card(fr, BACK, x, y, 62, scale=1 - 0.5 * ease((t - 3.7) / 0.6))
    Glide(PRIYA, (W + 60, 300), [(1.1, (CALL[0] + 62, CALL[1] + 4))], (W + 60, 300), 2.2).draw(fr, t)
    cap(fr, "Think it's a lie? Call BS!", "Caught lying? You take back your cards and the whole pile.")
    return fr


def slide4(t):
    """Priya's two 10s are real, so Maya takes 6 + 2 cards."""
    fr = Frame()
    table(fr, WALL)
    ranks(fr, 9)
    k = t >= 4.6
    board(fr, [15, 8, 10, 19 if k else 11], badges={3: ("+8", RED, ease((t - 4.6) / 0.3))} if k else None)
    if t < 3.9:
        heap(fr, 6)
        reveal(fr, t, 1.9, [("hearts", "10"), ("spades", "10")], 460, 112, 76)
    call_button(fr, t, 1.2)
    if t < 1.9:
        speech(fr, "Two 10s!", SX[1] - 40, 222, ease(t / 0.25), size=20)
    pill(fr, "It was true!", GREEN, 150, 112, ease((t - 2.7) / 0.3), 24)
    if 3.9 <= t < 4.6:
        for j in range(8):
            x, y = fly(t, 3.9, (PILE[0] + 12 * j - 20, PILE[1]), (SX[3] + 6 * j - 18, 300), 0.6)
            card(fr, BACK, x, y, 62, scale=1 - 0.5 * ease((t - 3.9) / 0.6))
    Glide(MAYA, (W + 60, 300), [(1.2, (CALL[0] + 62, CALL[1] + 4))], (W + 60, 300), 2.3).draw(fr, t)
    cap(fr, "But wrong calls cost you", "If they told the truth, YOU take their cards and the whole pile.")
    return fr


def slide5(t):
    """Priya's last card: Alex calls, it really is a King, she wins."""
    fr = Frame()
    table(fr, WALL)
    ranks(fr, 12)
    call_button(fr, t, 2.0)
    out, took = t >= 0.8, t >= 4.3
    board(fr, [14, 0 if out else 1, 26 if took else 20, 12], active=1 if t < 0.8 else None,
          gold=(1,) if t >= 4.7 else (), badges={2: ("+6", RED, ease((t - 4.3) / 0.3))} if took else None)
    if t < 3.6:
        heap(fr, 5)
        if t < 1.3 and out:
            x, y = fly(t, 0.8, (SX[1], 290), (480, 112), 0.5)
            card(fr, BACK, x, y, 70)
        elif out:
            reveal(fr, t, 2.5, [("diamonds", "K")], 480, 112)
    k = window(t, 1.0, 2.6)
    if k:
        speech(fr, "One King!", SX[1] - 40, 222, k, size=20)
    pill(fr, "It was true!", GREEN, 150, 112, ease((t - 3.0) / 0.3), 24)
    if 3.6 <= t < 4.3:
        for j in range(6):
            x, y = fly(t, 3.6, (PILE[0] + 12 * j - 20, PILE[1]), (SX[2] + 6 * j - 18, 300), 0.6)
            card(fr, BACK, x, y, 62, scale=1 - 0.5 * ease((t - 3.6) / 0.6))
    confetti(fr, t, 4.7, h=230, n=40)
    pill(fr, "Priya wins!", GOLD, 400, 112, ease((t - 4.7) / 0.3), 30)
    Glide(ALEX, (W + 60, 300), [(2.0, (CALL[0] + 62, CALL[1] + 4))], (W + 60, 300), 3.0).draw(fr, t)
    cap(fr, "Run out of cards first to win", "Or when the 9-minute game clock runs out, fewest cards wins.")
    return fr


SLIDES = [(slide1, 6.8), (slide2, 5.2), (slide3, 6.0), (slide4, 6.2), (slide5, 6.6)]
if __name__ == "__main__":
    kit_cli("bs", SLIDES)
