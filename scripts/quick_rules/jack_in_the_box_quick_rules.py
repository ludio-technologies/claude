#!/usr/bin/env python3
"""Quick Rules carousel for Jack in the Box."""
from qr_kit import *

J = "https://res.cloudinary.com/liars-club/image/upload/images/zee_games/jack_in_the_box/"
NAMES_ = "draw lock nope attack skip favour shuffle peek teddy robot duck dino rocket spring nope_btn cardback".split()
C = {k: art(J + k + ".png") for k in NAMES_}
WHO = ["Sam", "Priya", "Alex", "Maya"]
X = [20 + i * 152.5 + 71 for i in range(4)]
CREAM, INKY, JRED = (245, 232, 206), (42, 42, 58), (217, 74, 61)
BOX, PLAY, NOPE = (150, 78), (320, 78), (490, 78)


def floor(fr, h=230):
    fr.rrect(20, 14, 600, h, 16, CREAM, outline=JRED, width=3)


def spots(fr, box, springs, played=None, w=76, nope=True):
    """Toy box, play pile and NOPE deck with their labels."""
    pile(fr, C["cardback"], *BOX, w)
    fr.text(BOX[0], BOX[1] + 62, f"{springs} Springs inside" if springs > 1 else "1 Spring inside", font("Black", 14), JRED)
    fr.text(BOX[0], BOX[1] + 79, f"{box} cards", font("Bold", 13), INKY)
    fr.rrect(PLAY[0] - 38, PLAY[1] - 49, 76, 98, 8, mix(CREAM, INKY, 0.14))
    if played:
        card(fr, C[played], *PLAY, w)
    fr.text(PLAY[0], PLAY[1] + 62, "Played cards", font("Black", 14), INKY)
    if nope:
        card(fr, C["nope_btn"], *NOPE, w)
        fr.text(NOPE[0], NOPE[1] + 62, "NOPE deck", font("Black", 14), INKY)


def out_border(fr, i, n=4):
    sw = (600 - 10 * (n - 1)) / n
    fr.rrect(20 + i * (sw + 10), 256, sw, 100, 12, None, outline=BLUE, width=4)


def slide1(t):
    """Sam plays Shuffle, then clicks DRAW and takes a Rocket."""
    fr = Frame()
    floor(fr)
    spots(fr, 18 if t < 3.5 else 17, 3, "shuffle" if t > 2.1 else "peek")
    hd = ["shuffle", "skip", "duck", "lock", "draw"]
    ok = {"shuffle", "skip", "draw"}
    seats(fr, [("Sam", 4 if t < 1.6 else 3 if t < 4.2 else 4, "cards"), ("Priya", 4, "cards"), ("Alex", 6, "cards"), ("Maya", 5, "cards")],
          active=0 if t < 4.8 else 1)
    for j, n in enumerate(hd):
        x = 250 + 70 * j
        if n == "shuffle" and t > 1.6:
            if t < 2.1:
                px, py = fly(t, 1.6, (x, 200), PLAY, 0.5)
                card(fr, C[n], px, py, lerp(58, 76, ease((t - 1.6) / 0.5)))
            continue
        card(fr, C[n], x, 200, 58, dim=0 if n in ok else 0.5, glow=GOLD if n in ok and t < 0.9 else None)
    if t > 3.5:
        x, y = fly(t, 3.5, BOX, (250, 200), 0.6)
        sq, front = flip_at(t, 3.8, 0.3)
        card(fr, C["rocket"] if front else C["cardback"], x, y, lerp(76, 58, ease((t - 3.5) / 0.6)), flip=sq)
    pill(fr, "Play a card...", WHITE, 118, 204, window(t, 0.4, 2.2), 14)
    pill(fr, "...then DRAW", WHITE, 118, 204, window(t, 2.6, 3.9), 14)
    pill(fr, "Phew!", GREEN, 118, 204, ease((t - 4.3) / 0.3), 18)
    Glide(SAM, (-140, 300), [(1.4, (256, 196)), (3.3, (536, 196))], (W + 60, 150), 4.2).draw(fr, t)
    fr.caption("Play cards, then draw", "Play as many as you like, or none. Drawing ends your turn.")
    return fr


def slide2(t):
    fr = Frame()
    floor(fr)
    pop = t > 2.0
    pile(fr, C["cardback"], 150, 116, 110)
    fr.text(150, 204, "3 Springs inside" if not pop else "2 Springs inside", font("Black", 16), JRED)
    if t > 0.9:
        x, y = fly(t, 0.9, (150, 116), (320, 122), 0.5)
        sq, front = flip_at(t, 1.2, 0.4)
        bw = lerp(110, 130, ease((t - 0.9) / 0.5))
        z = 1 + 0.12 * max(0, math.sin((t - 2.0) * 14)) if 2.0 < t < 2.7 else 1
        card(fr, C["spring"] if front else C["cardback"], x, y, bw, flip=sq, scale=z, glow=RED if pop else None)
    if 1.7 < t < 2.9:
        speech(fr, "No Lock!", 490, 90, ease((t - 1.9) / 0.3), size=22)
    pill(fr, "Priya is out!", RED, 500, 122, ease((t - 3.0) / 0.3), 24)
    gone = t > 3.4
    seats(fr, [("Sam", 4, "cards"), ("Priya", 0 if gone else 4, "cards"), ("Alex", 6, "cards"), ("Maya", 5, "cards")],
          active=1 if t < 4.2 else 2)
    if gone:
        out_border(fr, 1)
    fr.caption("Draw a Spring and you're out!", "The box starts with one fewer Spring than there are players.")
    return fr


OPTS = ["Top", "2nd from top", "3rd from top", "Middle", "Bottom"]


def slide3(t):
    fr = Frame()
    floor(fr, 342)
    if t < 0.8:
        card(fr, C["cardback"], 110, 130, 118)
    else:
        sq, front = flip_at(t, 0.8, 0.4)
        card(fr, C["spring"] if front else C["cardback"], 110, 130, 118, flip=sq, glow=RED if t > 1.2 else None)
    card(fr, C["lock"], 240, 130, 118, scale=back((t - 1.6) / 0.35), glow=GREEN if t > 1.9 else None)
    pill(fr, "Alex drew a Spring!", RED, 175, 240, window(t, 1.2, 2.4), 18)
    pill(fr, "The Lock saves Alex", GREEN, 175, 240, window(t, 2.5, 4.6), 18)
    pill(fr, "Good luck, Maya!", GOLD, 175, 240, ease((t - 4.8) / 0.3), 18)
    seats(fr, [("Alex", "Still in!" if t > 2.5 else ""), ("Maya", "Next")], y=268, h=78, x0=32, w=290, active=0 if t < 4.8 else 1)
    if t > 2.4:
        vote(fr, "Slip the Spring back in...", OPTS, 0 if t > 4.2 else None, ease((t - 2.4) / 0.3), x=340, y=36, w=264)
        Glide(ALEX, (W + 60, 300), [(4.2, vote_row(340, 36, 264, 0))], (W + 60, 330), 5.4).draw(fr, t)
    else:
        pill(fr, "Any Lock?", WHITE, 472, 160, window(t, 1.2, 2.4), 24)
    fr.caption("A Lock saves you", "Everyone starts with one. Secretly slip the Spring back in.")
    return fr


ACTS = [("attack", "Attack", "End your turn without drawing. Next player takes 2 turns."),
        ("skip", "Skip", "End a turn without drawing."),
        ("favour", "Favor", "A player you pick gives you a card of their choice."),
        ("shuffle", "Shuffle", "Shuffle the toy box."),
        ("peek", "Peek", "Secretly see the top 3 cards of the toy box."),
        ("duck", "Two matching toys", "Play a pair to steal a random card from a player.")]


def slide4(t):
    fr = Frame()
    floor(fr)
    cur = max(0, min(5, int((t - 0.3) / 1.35)))
    for j, (nm, _, _) in enumerate(ACTS):
        x, on = 76 + 97.6 * j, j == cur
        z = back((t - 0.08 * j) / 0.3)
        if nm == "duck":
            card(fr, C["duck"], x + 10, 120, 74, scale=z, dim=0 if on else 0.35)
            x -= 8
        card(fr, C[nm], x, 128, 90 if on and nm != "duck" else 74 if nm == "duck" else 80, scale=z, glow=GOLD if on else None, dim=0 if on else 0.35)
    fr.rrect(20, 256, 600, 100, 14, PANEL)
    fr.text(320, 289, ACTS[cur][1], font("Black", 24), GOLD)
    fr.text(320, 326, ACTS[cur][2], fit(fr, ACTS[cur][2], "Bold", 18, 570), WHITE)
    fr.caption("Cards help you dodge Springs", "A single toy does nothing. You need a matching pair.")
    return fr


def slide5(t):
    """Sam attacks, Maya nopes it, Sam's own Nope is a Yup: Priya takes 2 turns."""
    fr = Frame()
    floor(fr)
    spots(fr, 16, 3, None)
    seq = [("attack", 0.4, 0), ("nope", 1.9, 3), ("nope", 4.0, 0)]
    for k, (nm, a, i) in enumerate(seq):
        if t > a:
            x, y = fly(t, a, (X[i], 290), (PLAY[0] + 14 * (k - 1), PLAY[1]), 0.45)
            card(fr, C[nm], x, y, 76)
    sec = None
    if 0.8 < t < 1.9:
        sec = 7 - int((t - 0.8) * 2)
    elif 2.3 < t < 4.0:
        sec = 7 - int((t - 2.3) * 2)
    if sec:
        timer(fr, f"00:{sec:02d}", 546, 30)
    pill(fr, "Attack: Priya takes 2 turns", WHITE, 320, 196, window(t, 0.8, 1.9), 17)
    pill(fr, "Nope! Attack canceled", RED, 320, 196, window(t, 2.3, 4.0), 19)
    pill(fr, "Yup! Attack goes ahead", GREEN, 320, 196, ease((t - 4.4) / 0.3), 19)
    d2, d3 = t > 1.9, t > 4.0
    seats(fr, [("Sam", 5 if t < 0.4 else 3 if d3 else 4, "cards"), ("Priya", 4, "2 turns" if t > 4.8 else "cards"), ("Alex", 6, "cards"),
               ("Maya", 4 if d2 else 5, "cards")], active=0 if t < 4.8 else 1)
    Glide(MAYA, (W + 60, 300), [(1.8, (500, 90))], (W + 60, 200), 2.7).draw(fr, t)
    Glide(SAM, (-140, 300), [(3.9, (496, 90))], (W + 60, 250), 5.0).draw(fr, t)
    fr.caption("Got a Nope? Cancel their card!", "Click the NOPE deck within 7 seconds. A second Nope means Yup!")
    return fr


def slide6(t):
    fr = Frame()
    floor(fr)
    pile(fr, C["cardback"], 150, 116, 110)
    fr.text(150, 204, "1 Spring inside" if t < 1.9 else "0 Springs inside", font("Black", 16), JRED)
    if t > 0.7:
        x, y = fly(t, 0.7, (150, 116), (320, 122), 0.5)
        sq, front = flip_at(t, 1.0, 0.4)
        card(fr, C["spring"] if front else C["cardback"], x, y, lerp(110, 130, ease((t - 0.7) / 0.5)), flip=sq, glow=RED if t > 1.8 else None)
    pill(fr, "No Lock... Maya is out!", RED, 506, 112, window(t, 1.9, 3.4), 17)
    pill(fr, "Alex survives!", GOLD, 506, 112, ease((t - 3.5) / 0.3), 22)
    up = t > 3.9
    k = window(t, 3.9, 4.6)
    bd = {0: ("Out", BLUE, 1), 1: ("Out", BLUE, 1)}
    if t > 2.4:
        bd[3] = ("Out", BLUE, ease((t - 2.4) / 0.25))
    if up and k > 0:
        bd[2] = ("+1", GREEN, k)
    seats(fr, [(w, n, "rounds won") for w, n in zip(WHO, (1, 0, 3 if up else 2, 1))],
          active=3 if t < 2.4 else None, gold=(2,) if t > 4.6 else (), badges=bd)
    out_border(fr, 0)
    out_border(fr, 1)
    if t > 2.4:
        out_border(fr, 3)
    confetti(fr, t, 4.4, h=230, n=36)
    fr.caption("Last player standing wins the round", "Most rounds won when the host ends the game wins it all!")
    return fr


SLIDES = [(slide1, 5.6), (slide2, 5.2), (slide3, 6.2), (slide4, 8.6), (slide5, 6.2), (slide6, 6.2)]
if __name__ == "__main__":
    kit_cli("jack_in_the_box", SLIDES)
