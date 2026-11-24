#!/usr/bin/env python3
"""Quick Rules carousel for Not My Problem. Slides 3 and 4 follow one Monday Meeting."""
from tricks_kit import *

N = BASE + "images/not_my_problem/"
T = {k: art(N + k + ".png", 240) for k in ("jury_duty", "printer_jam", "it_ticket", "reply_all", "monday_meeting",
                                           "action_true", "action_false", "action_peek")}
BACK = art(BASE + "images/llama_party/forest_cardback.webp", 300)
WALL = art(N + "wallpaper.png", 700)
WHO = ["Sam", "Priya", "Alex", "Maya"]
PX = seat_x(4)
DY = 324            # where tasks sit on a desk
D2 = [["printer_jam"], [], [], ["it_ticket"]]


def task(fr, key, x, y, w=80, flip=1.0, glow=None, dim=0.0, scale=1.0):
    im = BACK if key is None else T[key]
    card(fr, im, x, y, w, w, flip=flip, glow=glow, dim=dim, scale=scale, r=8 if key is None else w * 0.18 * scale)


def desks(fr, stacks, active=None, gold=(), red=None):
    seats(fr, [(w, "") for w in WHO], active=active, gold=gold)
    if red is not None:
        fr.rrect(PX[red] - 71, 256, 142, 100, 12, None, outline=RED, width=4)
    for i, st in enumerate(stacks):
        for j, k in enumerate(st):
            task(fr, k, PX[i] + (j - (len(st) - 1) / 2) * 44, DY, 40)


def seen(fr, who):
    for i in who:
        fr.paste(T["action_peek"], PX[i] + 48, 262, 18, 18)
    if who:
        fr.text(PX[who[-1]] + 44, 271, "seen", font("Bold", 12), SUBTEXT, "rm")


def slide1(t):
    fr = Frame()
    table(fr, WALL, dark=0.1)
    desks(fr, [[], [], [], []], active=0)
    hand_ = ["jury_duty", "printer_jam", "it_ticket", "reply_all"]
    for j, k in enumerate(hand_):
        if j == 1 and t >= 1.7:
            continue
        up = j == 1 and t > 1.0
        task(fr, k, 320 + (j - 1.5) * 104, 108 if up else 120, 84, glow=GOLD if up else None, scale=back((t - 0.08 * j) / 0.4))
        fr.text(320 + (j - 1.5) * 104, 180, ["Jury Duty", "Printer Jam", "IT Ticket", "Reply-All Thread"][j], font("Bold", 13), WHITE)
    if t >= 1.7:
        x, y = fly(t, 2.2, (320 - 52, 108), (PX[1] + 10, DY), 0.6)
        q, front = flip_at(t, 1.7)
        task(fr, "printer_jam" if not front else None, x, y, lerp(84, 54, ease((t - 2.2) / 0.6)), flip=q)
    pill(fr, "Sam's hand", WHITE, 320, 40, 1, 15)
    speech(fr, "It's a Jury Duty!", PX[0] + 20, 226, ease((t - 3.0) / 0.3), size=18)
    cap(fr, "Slide a task face down", "Then say what it is. Tell the truth, or bluff!")
    return fr


def slide2(t):
    fr = Frame()
    table(fr, WALL, dark=0.1)
    fr.d.line([(S(320), S(26)), (S(320), S(232))], fill=mix(BG, WHITE, 0.3), width=S(2))
    moved = t >= 4.6
    desks(fr, D2 if moved else [[], [], [], []])
    for cx, frm, claim, key, to, good in ((170, "Sam", "It's a Jury Duty!", "printer_jam", 0, True),
                                          (470, "Alex", "It's an IT Ticket!", "it_ticket", 3, False)):
        who = "Priya" if good else "Maya"
        speech(fr, f"{frm}: {claim}", cx, 42, ease((t - 0.2) / 0.3), size=16, maxw=260)
        if t > 1.2:
            task(fr, "action_false", cx - 66, 188, 34, scale=back((t - 1.2) / 0.3))
            fr.text(cx - 42, 188, f"{who} calls Bluff", font("Bold", 18), WHITE, "lm")
        pill(fr, "Right!" if good else "Wrong!", GREEN if good else RED, cx, 222, ease((t - 3.0) / 0.3), 16)
        q, front = flip_at(t, 2.4)
        x, y = fly(t, 4.0, (cx, 112), (PX[to], DY), 0.6)
        if t < 4.6:
            task(fr, key if front else None, x, y, lerp(84, 40, ease((t - 4.0) / 0.6)), flip=q)
    cap(fr, "Call it: True or Bluff?", "Right? The sender keeps the task. Wrong? It's yours.")
    return fr


def slide3(t):
    """Sam -> Priya. Priya peeks (Monday Meeting) and passes to Alex."""
    fr = Frame()
    table(fr, WALL, dark=0.1)
    desks(fr, D2, active=1)
    seen(fr, [0] if t < 1.8 else [0, 1])
    speech(fr, "It's a Reply-All Thread!", PX[0] + 10, 226, window(t, 0.2, 1.8), size=17)
    if t < 3.4:
        for j, (k, s) in enumerate((("action_true", "True"), ("action_false", "Bluff"), ("action_peek", "Peek & Pass"))):
            on = j == 2 and t > 1.4
            task(fr, k, 380 + 92 * j, 96, 68, glow=GOLD if on else None, dim=0.55 if t > 1.4 and not on else 0)
            fr.text(380 + 92 * j, 148, s, font("Bold", 15), WHITE)
    q, front = flip_at(t, 1.8)
    if t < 3.4:
        q2, hid = flip_at(t, 3.0)
        task(fr, "monday_meeting" if front and not hid else None, PX[1], 108, 90, flip=q if t < 2.4 else q2)
        pill(fr, "Only Priya can look", WHITE, PX[1], 182, window(t, 2.0, 3.1), 15)
    else:
        x, y = fly(t, 3.4, (PX[1], 108), (PX[2], 118), 0.7)
        task(fr, None, x, y, 90)
        speech(fr, "It's an IT Ticket!", PX[1], 226, ease((t - 4.1) / 0.3), size=17)
    cap(fr, "Or Peek & Pass", "Look in secret, then pass it on with your own claim.")
    return fr


def slide4(t):
    """Alex peeked and passed the same task to Maya: nobody is left to pass to."""
    fr = Frame()
    table(fr, WALL, dark=0.1)
    landed = t >= 5.0
    desks(fr, D2[:3] + [["it_ticket", "monday_meeting"] if landed else ["it_ticket"]], active=3)
    seen(fr, [0, 1, 2])
    speech(fr, "It's a Reply-All Thread!", PX[2] - 10, 226, window(t, 0.8, 3.2), size=17)
    for j, (k, s) in enumerate((("action_true", "True"), ("action_false", "Bluff"), ("action_peek", "Peek & Pass"))):
        on = j == 0 and t > 2.2
        off = j == 2 or (t > 2.2 and j)
        task(fr, k, 110 + 100 * j, 104, 70, glow=GOLD if on else None, dim=0.65 if off else 0)
        fr.text(110 + 100 * j, 156, s, font("Bold", 15), GRAY if off else WHITE)
    q, front = flip_at(t, 3.0)
    if not landed:
        x, y = fly(t, 0.1, (PX[2], 118), (PX[3] - 15, 108), 0.6)
        if t > 4.4:
            x, y = fly(t, 4.4, (PX[3] - 15, 108), (PX[3] + 22, DY), 0.6)
        task(fr, "monday_meeting" if front else None, x, y, lerp(90, 40, ease((t - 4.4) / 0.6)), flip=q)
    pill(fr, "Wrong! Maya keeps it", RED, 480, 206, ease((t - 3.6) / 0.3), 18)
    cap(fr, "The last one has to call it", "Once everyone else has seen the task, there's no passing.")
    return fr


def slide5(t):
    fr = Frame()
    table(fr, WALL, dark=0.1)
    confetti(fr, t, 3.0, h=230)
    landed = t >= 1.5
    three = ["monday_meeting"] * (3 if landed else 2)
    won = t > 3.0
    seats(fr, [(w, "wins!" if won and i < 3 else "") for i, w in enumerate(WHO)], gold=(0, 1, 2) if won else ())
    if landed:
        fr.rrect(PX[3] - 71, 256, 142, 100, 12, None, outline=RED, width=4)
    if not won:
        task(fr, "printer_jam", PX[0], DY, 40)
        task(fr, "reply_all", PX[2] - 22, DY, 40)
        task(fr, "jury_duty", PX[2] + 22, DY, 40)
    for j, k in enumerate(three):
        task(fr, k, PX[3] + (j - 1) * 44, DY, 40)
    if not landed:
        x, y = fly(t, 0.8, (320, 110), (PX[3] + 44, DY), 0.7)
        task(fr, "monday_meeting", x, y, lerp(96, 40, ease((t - 0.8) / 0.7)))
    else:
        for j in range(3):
            task(fr, "monday_meeting", 320 + (j - 1) * 104, 106, 90, scale=back((t - 1.7 - 0.1 * j) / 0.35))
    pill(fr, "Maya is BURIED!", RED, 320, 202, ease((t - 2.2) / 0.3), 22)
    cap(fr, "Three of a kind buries you!", "With up to 4 players; with 5+, just two. Everyone else wins.")
    return fr


SLIDES = [(slide1, 5.4), (slide2, 6.2), (slide3, 6.0), (slide4, 6.4), (slide5, 5.2)]
if __name__ == "__main__":
    kit_cli("not_my_problem", SLIDES)
