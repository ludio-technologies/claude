#!/usr/bin/env python3
"""Quick Rules carousel for Sound Act Draw! Live rules: 75 seconds, up to 6 winners can be
marked, and the game ends by a vote after every 3 turns (the rulebook says 60 s and N points)."""
from doodles_kit import *
from party_kit import *

SAD = CLOUD + "images/sound_act_draw/"
WALL = art(CLOUD + "takeoff_wallpaper_qhtnbf.jpg", 700)
QUEST = art(CLOUD + "questions_gnh6cx.jpg")
SIT = art(SAD + "Situations%20-%20Cards/Sky_MainCardFront_Situations_c4-01.png", 560)
CONV = art(SAD + "Conversation%20Cards/Sky_ConversationCardFront_C4-01.png", 560)
WAVE = art(CLOUD + "waves_kuo5dh.jpg")
WHO = ["Sam", "Priya", "Alex", "Maya"]
KITE = [(R, line((62, 8), (84, 30), (58, 52), (38, 26), (62, 8))), (K, line((62, 8), (58, 52))), (K, line((38, 26), (84, 30))),
        (B, line((58, 52), (48, 62), (56, 68), (44, 78), (34, 84))), (K, arc(22, 66, 6)), (K, line((22, 72), (22, 88))),
        (K, line((22, 76), (34, 84))), (K, line((22, 76), (14, 84))), (K, line((22, 88), (15, 98))), (K, line((22, 88), (30, 98)))]


def bg(fr, dark=0.55):
    table(fr, WALL, 20, 14, 600, 340, dark=dark)


def slide1(t):
    fr = Frame()
    bg(fr)
    cam(fr, "Sam", 40, 34, 150, 128, border=RED)
    card(fr, QUEST, 115, 250, 150, r=10)
    opts = ["Flying a Kite", "Walking a Dog", "Popping a Balloon"]
    vote(fr, "Sam, pick one!", opts, 0 if t > 2.6 else None, ease((t - 0.3) / 0.3), x=214, y=70, w=386,
         colors={0: (62, 122, 66), 1: (58, 104, 160), 2: (150, 92, 44)})
    pill(fr, "Only Sam sees these", WHITE, 407, 298, ease((t - 1.0) / 0.3), 16)
    Glide(("Sam", NAMES["Sam"]), (W + 60, 330), [(2.6, vote_row(214, 70, 386, 0))], (W + 60, 340), 4.0).draw(fr, t)
    fr.caption("Pick a phrase on your turn", "You get three to choose from. Keep it a secret!")
    return fr


def board(fr, k, x=200, y=34, w=196, h=220):
    fr.shadow_rrect(x, y, w, h, 10, WHITE, (180, 186, 198), 2)
    doodle(fr, KITE, x + w / 2, y + h / 2, 180, k, 3.4)


def slide2(t):
    fr = Frame()
    bg(fr)
    cam(fr, "Sam", 36, 34, 150, 136, border=RED)
    k = clamp01((t - 0.6) / 3.0)
    board(fr, k)
    timer(fr, timer_str(75 - int(t)), 265, 276)
    for i, w in enumerate(WHO[1:]):
        cam(fr, w, 520, 34 + 104 * i, 90, 94, border=GREEN if w == "Priya" and t > 4.0 else None)
    speech(fr, "Whoosh!", 111, 208, window(t, 1.2, 3.8), tail="up", size=20)
    speech(fr, "Fishing?", 458, 290, window(t, 2.0, 3.6), tail=None, size=16)
    speech(fr, "Flying a kite!", 457, 80, ease((t - 4.0) / 0.3), tail=None, size=16)
    if 0.6 < t < 3.6:
        px, py = pen_tip(KITE, 298, 144, 180, k)
        pencil(fr, px, py, name("Sam"))
    fr.caption("Sound it, act it or draw it", "You have 75 seconds to get someone to guess your phrase.")
    return fr


def slide3(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 232, dark=0.55)
    fr.text(320, 40, "Sam, who guessed the correct answer first?", font("Black", 19), WHITE)
    got = t > 2.0
    for i, w in enumerate(WHO[1:]):
        cam(fr, w, 70 + 174 * i, 66, 152, 120, border=GREEN if got and w == "Priya" else None)
    fr.rrect(235, 200, 170, 34, 10, (211, 211, 211))
    fr.text(320, 217, "Nobody got it!", font("Bold", 17), INK)
    up = t > 2.9
    k = window(t, 2.9, 5.4)
    seats(fr, [("Sam", int(up)), ("Priya", int(up)), ("Alex", 0), ("Maya", 0)], badges={0: ("+1", GREEN, k), 1: ("+1", GREEN, k)} if k else None)
    Glide(("Sam", NAMES["Sam"]), (-140, 300), [(2.0, (146, 130))], (-140, 320), 3.6).draw(fr, t)
    fr.caption("You both get a point", "Click whoever guessed it first. It's a tie? Click them all.")
    return fr


def slide4(t):
    fr = Frame()
    bg(fr, 0.6)
    pill(fr, "SKY Edition", (110, 70, 190), 320, 34, 1, 18, ink=WHITE)
    card(fr, SIT, 116, 190, 172, 234, scale=back((t - 0.2) / 0.4), r=10)
    pill(fr, "Fill in the blank", WHITE, 268, 110, ease((t - 0.7) / 0.3), 13)
    speech(fr, "a rubber duck", 268, 152, ease((t - 1.2) / 0.3), tail=None, size=16, col=GOLD)
    pill(fr, "Then give clues", WHITE, 268, 204, ease((t - 1.8) / 0.3), 13)
    speech(fr, "Quack!", 268, 248, ease((t - 2.2) / 0.3), tail=None, size=20)
    if t > 2.8:
        card(fr, CONV, 420, 190, 172, 234, scale=back((t - 2.8) / 0.4), r=10)
    k = ease((t - 3.3) / 0.3)
    pill(fr, "Tell a story", WHITE, 562, 120, k, 14)
    ok = [i for i in range(3) if t > 4.0 + 0.4 * i]
    if t > 3.6:
        for i, w in enumerate(WHO[1:]):
            y = 158 + 40 * i
            fr.rrect(516, y - 15, 92, 30, 15, NAMES[w])
            fr.text(548, y, w, font("Bold", 14), WHITE)
            if i in ok and i < 2:
                fr.d.line([(S(580), S(y)), (S(587), S(y + 7)), (S(599), S(y - 8))], fill=WHITE, width=S(4), joint="curve")
    pill(fr, "+1", GREEN, 562, 290, ease((t - 5.0) / 0.3), 22, ink=WHITE)
    fr.caption("Choose an edition", "SKY adds Situations, plus Conversations for a bonus point.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, 20, 14, 600, 232, dark=0.55)
    if t > 4.0:
        confetti(fr, t, 4.0, h=232)
    done = [w for i, w in enumerate(("Priya", "Alex", "Sam")) if t > 1.4 + 0.6 * i]
    vote(fr, "Would you like to keep playing?", ["KEEP PLAYING", "I'M SO DONE"], 1 if t > 3.4 else None, ease((t - 0.3) / 0.3),
         counts=[1 if t > 1.0 else 0, len(done)], x=110, y=46, w=420)
    pill(fr, "Priya wins!", GOLD, 320, 218, ease((t - 4.0) / 0.3), 20)
    seats(fr, [("Sam", 1), ("Priya", 3), ("Alex", 2), ("Maya", 0)], gold=(1,) if t > 4.0 else ())
    fr.caption("Vote after every 3 turns", "Play on, or stop there. The most points wins!")
    return fr


SLIDES = [(slide1, 5.0), (slide2, 6.0), (slide3, 5.4), (slide4, 6.4), (slide5, 6.0)]
if __name__ == "__main__":
    kit_cli("sound_act_draw", SLIDES)
