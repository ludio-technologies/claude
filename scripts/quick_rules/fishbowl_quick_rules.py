#!/usr/bin/env python3
"""Quick Rules carousel for Fishbowl. make(G) builds the slides; Fishbowl League reuses it.

Live rules (the rulebook is out of date): 60-second turns, 8/12/15 cards per team (host
vote), and 1/2/3 points per card guessed in rounds 1/2/3."""
from party_kit import *

F = CLOUD + "images/fishbowl/"
PE = CLOUD + "images/picky_eaters/special/"
BACKS = {"Red": art(PE + "red.png"), "Blue": art(PE + "blue.png")}
PASS = art(PE + "pass.png")
YELLOW = art(CLOUD + "yellow_background_gxts9c.jpg", 700)
TEAM = {"Red": (216, 50, 50), "Blue": (78, 193, 208)}
DARK = (70, 58, 20)


def board(fr, team, stack, guess, disc, gimg=None, y=236, glow=None):
    """The three decks of one team: Cards, Guessed, Discard."""
    for j, (lab, n) in enumerate((("Cards", stack), ("Guessed", guess), ("Discard", disc))):
        x = 400 + j * 84
        im = gimg if j == 1 else BACKS[team]
        if n:
            card(fr, im, x, y, 66, glow=GOLD if glow == j else None)
        else:
            fr.rrect(x - 33, y - 43, 66, 86, 6, None, outline=DARK, width=2)
        fr.text(x, y + 58, lab, font("Black", 14), DARK)
        fr.ellipse(x + 29, y - 40, 14, 14, WHITE, outline=DARK, width=2)
        fr.text(x + 29, y - 40, str(n), font("Black", 14), INK)


def play_area(fr):
    table(fr, YELLOW, 20, 14, 600, 340, dark=0.04)


def make(G):
    def C(k):
        return art(F + G["cards"][k] + ".png")

    n = G["n"]

    def slide1(t):
        fr = Frame()
        play_area(fr)
        cam(fr, "Sam", 46, 34, 150, 126, border=TEAM["Red"], label="Red Cluegiver", label_col=TEAM["Red"])
        cam(fr, "Priya", 46, 216, 150, 126, border=TEAM["Red"])

        x, y = fly(t, 3.6, (545, 105), (484, 236), 0.5)
        board(fr, "Red", n - 1 - (1 if t > 4.4 else 0), 1 if t >= 4.1 else 0, 0, C("a"))
        if t < 4.1:
            card(fr, C("a"), x, y, lerp(98, 66, ease((t - 3.6) / 0.5)), glow=GOLD if t > 3.1 else None, scale=back((t - 0.2) / 0.4))
        speech(fr, G["clue1"], 328, 94, ease((t - 1.0) / 0.3) if t < 4.3 else 0, tail=None, maxw=190)
        speech(fr, G["ans1"], 280, 206, ease((t - 2.4) / 0.3), tail=None, size=20)
        if t > 4.5:
            card(fr, C("d"), 545, 105, 98, scale=back((t - 4.5) / 0.3))
        pill(fr, "Got it!", GREEN, 400, 150, ease((t - 4.1) / 0.3), ink=WHITE)
        fr.caption("Get your team to say the phrase", "Your Cluegiver sees the card. The rest of the team guesses.")
        return fr

    def slide2(t):
        fr = Frame()
        play_area(fr)
        sec = 48 - int(t * 1.0)
        # hand: Pass card plus one phrase card. 1.5 clicks Pass, 4.0 clicks the phrase.
        d = 1 if t >= 2.0 else 0
        g = 1 if t >= 4.5 else 0
        stack = n - 4 - (1 if t >= 2.3 else 0) - (1 if t >= 4.8 else 0)
        board(fr, "Red", stack, 2 + g, 1 + d, C("c") if g else C("a"), y=240)
        fr.text(140, 34, "The Cluegiver's hand", font("Black", 16), DARK)
        if t < 1.5 or t >= 2.3:
            card(fr, PASS, 90, 128, 100, scale=1.0 if t < 1.5 else back((t - 2.3) / 0.3))
        elif t < 2.0:
            card(fr, PASS, 90, 128, 100, glow=GOLD)
        if t < 2.0:
            x, y = fly(t, 1.5, (215, 128), (568, 240), 0.5)
            card(fr, C("b") if t < 1.75 else BACKS["Red"], x, y, lerp(100, 66, ease((t - 1.5) / 0.5)))
        elif 2.3 <= t < 4.5:
            x, y = fly(t, 4.0, (215, 128), (484, 240), 0.5)
            card(fr, C("c"), x, y, lerp(100, 66, ease((t - 4.0) / 0.5)), scale=back((t - 2.3) / 0.3), glow=GOLD if 3.4 < t < 4.0 else None)
        elif t >= 4.8:
            card(fr, C("d"), 215, 128, 100, scale=back((t - 4.8) / 0.3))
        pill(fr, "Too hard? Pass", WHITE, 160, 222, window(t, 0.7, 2.3), 17)
        pill(fr, "Guessed? Click it", GREEN, 160, 222, window(t, 3.2, 5.0), 17, ink=WHITE)
        cam(fr, "Priya", 46, 250, 120, 94, border=TEAM["Red"])
        speech(fr, G["ans3"], 238, 296, window(t, 2.9, 4.8), tail=None, size=18)
        timer(fr, f"00:{max(sec, 0):02d}", 540, 30)
        Glide(("Sam", NAMES["Sam"]), (-140, 200), [(1.5, (96, 140)), (4.0, (222, 140))], (-140, 320), 5.6).draw(fr, t)
        fr.caption("60 seconds on the clock", "Guess as many as you can, then the other team takes a turn.")
        return fr

    def slide3(t):
        fr = Frame()
        play_area(fr)
        rows = [("Round 1", "Words, sounds", "and acting", GREEN), ("Round 2", "Only one word", "per card", BLUE), ("Round 3", "Acting only", "Cluegiver is muted", RED)]
        for i, (a, b, c, col) in enumerate(rows):
            k = ease((t - 0.2 - 1.6 * i) / 0.4)
            if k <= 0:
                continue
            x = 34 + i * 194
            fr.rrect(x, 28, 184, 312, 14, (255, 250, 232), outline=DARK, width=2)
            pill(fr, a, col, x + 92, 50, k, 17, ink=WHITE)
            card(fr, C("e"), x + 92, 116, 68, scale=back(k))
            fr.text(x + 92, 178, b, font("Black", 18), INK)
            fr.text(x + 92, 198, c, font("Bold", 15), (84, 84, 92))
            tt = t - 0.8 - 1.6 * i
            if i < 2:
                cam(fr, "Sam", x + 36, 268, 112, 68, border=TEAM["Red"])
                speech(fr, (G["r1"], G["r2"])[i], x + 92, 234, ease(tt / 0.3), size=14 if i == 0 else 18, maxw=146, col=PANEL, ink=WHITE)
            else:
                cam(fr, "Sam", x + 30, 232, 124, 102, border=TEAM["Red"])
                a1 = math.sin(tt * 6) if tt > 0 else 0
                cx, cy = x + 92, 292
                hx, hy = cx + 46, cy - 22 + 18 * a1
                fr.d.line([(S(cx + 22), S(cy + 8)), (S(cx + 38), S(cy + 6)), (S(hx), S(hy))], fill=mix(NAMES["Sam"], WHITE, .35), width=S(9), joint="curve")
                fr.ellipse(hx, hy, 7, 7, mix(NAMES["Sam"], WHITE, .35))
                for q in (0, 1):
                    fr.d.arc([S(hx - 4 + 8 * q), S(hy - 14 - 4 * q), S(hx + 16 + 8 * q), S(hy + 14 + 4 * q)], -50, 50, fill=WHITE, width=S(2))
                mx, my = x + 48, 250
                fr.ellipse(mx, my, 11, 11, RED)
                fr.rrect(mx - 3, my - 7, 6, 9, 3, WHITE)
                fr.d.line([(S(mx - 6), S(my + 6)), (S(mx + 6), S(my - 6))], fill=WHITE, width=S(2))
        fr.caption("3 rounds with the same cards", "The clues get harder, so remember what you've seen!")
        return fr

    def slide4(t):
        fr = Frame()
        play_area(fr)
        # Red empties its deck; Blue gets one more turn; the round ends.
        left = 0 if t > 2.0 else 1 if t > 1.2 else 2
        bl = n - G["score"]["Blue"][0] + 2 - (1 if t > 3.6 else 0) - (1 if t > 4.2 else 0)
        for team, x, rem, who in (("Red", 170, left, ("Sam", "Priya")), ("Blue", 470, bl, ("Alex", "Maya"))):
            on = (team == "Red" and t < 2.4) or (team == "Blue" and 2.9 <= t < 4.8)
            fr.rrect(x - 130, 34, 260, 236, 14, (255, 250, 232), outline=TEAM[team] if on else (210, 196, 150), width=4)
            pill(fr, f"Team {team}", TEAM[team], x, 54, 1, 17, ink=WHITE if team == "Red" else INK)
            for j, w in enumerate(who):
                cam(fr, w, x - 118 + 122 * j, 78, 114, 84, border=TEAM[team])
            if rem:
                pile(fr, BACKS[team], x - 60, 216, 54, n=min(3, rem))
            else:
                fr.rrect(x - 87, 181, 54, 70, 6, None, outline=(190, 176, 130), width=2)
            fr.text(x + 40, 206, str(rem), font("Black", 34), INK)
            fr.text(x + 40, 234, "cards left" if rem != 1 else "card left", font("Bold", 15), (84, 84, 92))
        pill(fr, "Red guessed them all!", TEAM["Red"], 320, 312, window(t, 2.1, 2.9), 19, ink=WHITE)
        pill(fr, "Blue gets one more turn", TEAM["Blue"], 320, 312, window(t, 3.0, 4.8), 19)
        pill(fr, "Round over!", GOLD, 320, 312, ease((t - 4.9) / 0.3), 22)
        fr.caption("Guess all your cards", "That ends the round, but both teams get the same number of turns.")
        return fr

    def slide5(t):
        fr = Frame()
        play_area(fr)
        fr.rrect(40, 30, 560, 250, 14, (255, 250, 232), outline=DARK, width=2)
        if t > 4.4:
            confetti(fr, t, 4.4, y=14, h=330)
        xs = (210, 330, 450, 550)
        tot = {"Red": 0, "Blue": 0}
        for i in range(3):
            if t > 0.2 + 1.3 * i:
                fr.text(xs[i], 56, f"Round {i + 1}", font("Black", 18), INK)
                pill(fr, f"{i + 1} point{'s' if i else ''} each", (GREEN, BLUE, RED)[i], xs[i], 88, ease((t - 0.2 - 1.3 * i) / 0.3), 14, ink=WHITE)
        fr.text(xs[3], 56, "Total", font("Black", 18), INK)
        for j, team in enumerate(("Red", "Blue")):
            y = 150 + 84 * j
            pill(fr, f"Team {team}", TEAM[team], 100, y, 1, 17, ink=WHITE if team == "Red" else INK)
            for i in range(3):
                c = G["score"][team][i]
                t0 = 0.6 + 1.3 * i
                if t > t0:
                    fr.text(xs[i], y - 10, f"{c} cards", font("Bold", 16), (84, 84, 92))
                    fr.text(xs[i], y + 14, f"+{c * (i + 1)}", font("Black", 24), INK)
                    tot[team] += c * (i + 1)
            fr.text(xs[3], y, str(tot[team]), font("Black", 34), TEAM["Red"] if team == "Red" else (20, 120, 140))
        if t > 4.4:
            crown(fr, xs[3], 118)
        pill(fr, "Red wins!", GOLD, 320, 316, ease((t - 4.4) / 0.3), 22)
        fr.caption("Later rounds are worth more", "Score for every card your team guesses. Most points wins!")
        return fr

    assert sum(c * (i + 1) for i, c in enumerate(G["score"]["Red"])) > sum(c * (i + 1) for i, c in enumerate(G["score"]["Blue"]))
    return [(slide1, 5.4), (slide2, 6.0), (slide3, 6.4), (slide4, 6.2), (slide5, 6.4)]


G = dict(n=12, cards=dict(a="Fishbowl_Master-0058", b="Fishbowl_Master-0069", c="Fishbowl_Master-0202", d="Fishbowl_Master-0001", e="Fishbowl_Master-0005"),
         clue1="The tallest animal. It has a really long neck!", ans1="Giraffe!", ans3="Zipper!",
         r1="A flying disc you throw at the park", r2="Disc",
         score={"Red": (12, 9, 12), "Blue": (10, 12, 8)})
SLIDES = make(G)
if __name__ == "__main__":
    kit_cli("fishbowl", SLIDES)
