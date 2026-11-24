#!/usr/bin/env python3
"""Render the Piranha "Quick Rules" carousel: 5 looping GIFs that teach the game.

    /usr/bin/python3 scripts/quick_rules/piranha_quick_rules.py            # render GIFs
    /usr/bin/python3 scripts/quick_rules/piranha_quick_rules.py --sheets   # contact sheets
    /usr/bin/python3 scripts/quick_rules/piranha_quick_rules.py --upload   # + Cloudinary

Output: scripts/quick_rules/out/piranha/piranha_<n>.gif (640x520, 15 fps).

The picture is the game in miniature: the board (deck and discard piles in the
left column, played cards in the middle with their owner's name under them) and
the four players' tiles below it, each showing the score = cards left to shed.
Card faces are the real deck art (images/piranha/<n>.png), downloaded once into
scripts/quick_rules/cache/piranha/.

Scoring mirrors the live game: the score is the hand dealt, it does NOT change
when you play a card or when your card is eaten (you draw a replacement), and it
drops by 1 only when your card survives to your next turn and is discarded.
"""
import urllib.request

from qr_common import *

GAME = "piranha"
CACHE = HERE / "cache" / GAME
ART = "https://res.cloudinary.com/liars-club/image/upload/"
CARD_URL = ART + "images/piranha/{}.png"
DECK_URL = ART + "waves_kuo5dh.jpg"          # deckCardback (wave_cardback)
DISCARD_URL = ART + "piranha_dgg0hc.webp"    # discardCardback (fish_cardback)

SEATS = [SAM, PRIYA, ALEX, MAYA]
OCEAN = (20, 64, 102)
OCEAN_EDGE = (52, 108, 150)
TILE = (47, 53, 66)
TURN = (255, 204, 77)
GOLD = (255, 204, 77)
GREEN = (88, 204, 128)
CHOMP = (255, 110, 84)
DRAWC = (128, 186, 245)
INK = (25, 25, 25)

# layout (1x units)
CW, CH = 78, 101                    # board card (deck art is 1700x2200)
PW, PH = 48, 62                     # deck / discard piles
PANEL = (20, 12, W - 40, 188)       # x, y, w, h
CARD_TOP = 22
STACK_DY = 46                      # a team's later cards fan downwards
SLOTX = [172, 288, 404, 520]
DECK_C = (60, 50)                   # piles share the left column, so a card
DISC_C = (60, 137)                 # going to the discard never crosses the board
GLOW, FLY = 0.7, 0.5                # survive: green glow, then glide to the discard
TILE_Y, TILE_H, TILE_W, TILE_GAP = 214, 140, 141, 12


def tile_x(i):
    return 20 + i * (TILE_W + TILE_GAP)


def tile_c(i):
    return tile_x(i) + TILE_W / 2, TILE_Y + TILE_H / 2


def tile_badge(i):
    """spot right of the score number: drawn cards land here, pops show here."""
    return tile_x(i) + TILE_W / 2 + 44, TILE_Y + 56


# ------------------------------------------------------------------- art

def _fetch(url, name):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / name
    if not p.exists():
        urllib.request.urlretrieve(url, p)
    return Image.open(p)


def _round(im, w, h, radius=6, border=(255, 255, 255), bw=2):
    im = im.convert("RGBA").resize((S(w), S(h)), Image.LANCZOS)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, im.width - 1, im.height - 1], S(radius), fill=255)
    im.putalpha(mask)
    if border:
        ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], S(radius),
                                             outline=border, width=S(bw))
    return im


def _crop_portrait(im, cx_frac=0.5):
    tw = int(im.height * CW / CH)
    x0 = int(max(0, min(im.width - tw, im.width * cx_frac - tw / 2)))
    return im.crop((x0, 0, x0 + tw, im.height))


_base = {}


def base(name):
    if name not in _base:
        if name == "deck":
            _base[name] = _round(_crop_portrait(_fetch(DECK_URL, "deck.jpg")), CW, CH)
        elif name == "discard":
            _base[name] = _round(_crop_portrait(_fetch(DISCARD_URL, "discard.webp").convert("RGB")), CW, CH)
        else:
            _base[name] = _round(_fetch(CARD_URL.format(name), f"{name}.png"), CW, CH)
    return _base[name]


_scaled = {}


def card_im(name, scale=1.0, bites=0.0, alpha=1.0):
    key = (name, round(scale, 2), round(bites, 1))
    if key not in _scaled:
        im = base(name)
        if bites > 0:  # bite marks taken out of the right edge, one after another
            im = im.copy()
            d = ImageDraw.Draw(im)
            for j in range(3):
                k = clamp01(bites - j)
                if k <= 0:
                    continue
                r = S(20) * k
                cx, cy = im.width + S(2), im.height * (0.28 + 0.24 * j)
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 0))
        if scale != 1.0:
            im = im.resize((max(1, S(CW * scale)), max(1, S(CH * scale))), Image.LANCZOS)
        if len(_scaled) > 600:
            _scaled.clear()
        _scaled[key] = im
    im = _scaled[key]
    if alpha < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda a: int(a * alpha)))
    return im


def put_card(fr, name, cx, cy, scale=1.0, bites=0.0, alpha=1.0, glow=None):
    if scale < 0.04 or alpha <= 0.02:
        return
    w, h = CW * scale, CH * scale
    if not bites:
        fr.rrect(cx - w / 2, cy - h / 2 + 3, w, h, 6 * scale, mix(OCEAN, (0, 0, 0), 0.45))
    if glow:
        fr.rrect(cx - w / 2 - 5, cy - h / 2 - 5, w + 10, h + 10, 10, glow)
    im = card_im(name, scale, bites, alpha)
    fr.im.paste(im, (S(cx) - im.width // 2, S(cy) - im.height // 2), im)


def pill(fr, cx, cy, s, col, k=1.0, size=13, text_col=WHITE, outline=None):
    """small pop-in pill centred at (cx, cy); k = appear progress 0..1."""
    if k <= 0.02:
        return
    z = back(k)
    f = font("Black" if size >= 15 else "Bold", max(5, int(size * z)))
    w, h = fr.textw(s, f) + 16 * z, (size + 10) * z
    fr.rrect(cx - w / 2, cy - h / 2, w, h, h / 2, col, outline=outline, width=2 if outline else 0)
    fr.text(cx, cy + 0.5, s, f, text_col)


def crown(fr, cx, cy, k):
    if k <= 0.02:
        return
    z = back(k)
    w, h = 26 * z, 18 * z
    pts = [(-0.5, 0.5), (-0.5, -0.3), (-0.25, 0.1), (0, -0.5), (0.25, 0.1), (0.5, -0.3), (0.5, 0.5)]
    fr.d.polygon([(S(cx + px * w), S(cy + py * h)) for px, py in pts], fill=GOLD,
                 outline=(120, 80, 10), width=S(1.5))


# ------------------------------------------------------------------ scenes

EAT_SHAKE, EAT_BITE, EAT_FADE = 0.45, 0.5, 0.35


class Card:
    """A card on (or arriving at / leaving) the board.
    play: time it leaves its owner's tile (None = already on the board).
    eat: time it starts getting chomped. discard: time it is found to have
    survived (green glow, then it glides to the discard pile)."""

    def __init__(self, v, who, slot, lvl=0, play=None, eat=None, discard=None, label=False):
        self.v, self.who, self.slot, self.lvl = v, who, slot, lvl
        self.play, self.eat, self.discard, self.label = play, eat, discard, label

    def home(self):
        return SLOTX[self.slot], CARD_TOP + self.lvl * STACK_DY + CH / 2

    def on_board(self, t):
        """settled on the board (its name tag shows)."""
        if self.play is not None and t < self.play + 0.55:
            return False
        if self.eat is not None and t >= self.eat + EAT_SHAKE + EAT_BITE:
            return False
        if self.discard is not None and t >= self.discard + GLOW:
            return False
        return True

    def draw(self, fr, t):
        hx, hy = self.home()
        v = str(self.v)
        if self.play is not None:
            if t < self.play:
                return
            if t < self.play + 0.55:
                k = ease((t - self.play) / 0.55)
                sx, sy = tile_c(self.who)
                put_card(fr, v, lerp(sx, hx, k), lerp(sy, hy, k), lerp(0.4, 1, k))
                return
        if self.eat is not None and t >= self.eat:
            dt = t - self.eat
            if dt < EAT_SHAKE:  # shudder, outlined red
                put_card(fr, v, hx + 4 * math.sin(dt * 55), hy, glow=CHOMP)
            elif dt < EAT_SHAKE + EAT_BITE:
                put_card(fr, v, hx, hy, bites=(dt - EAT_SHAKE) / EAT_BITE * 3.2)
            elif dt < EAT_SHAKE + EAT_BITE + EAT_FADE:
                k = ease((dt - EAT_SHAKE - EAT_BITE) / EAT_FADE)
                put_card(fr, v, hx, hy + 12 * k, scale=1 - 0.5 * k, bites=3.2, alpha=1 - k)
            if 0.25 < dt < EAT_SHAKE + EAT_BITE + 0.2:
                pill(fr, hx, hy + 22, "Chomp!", CHOMP, ease((dt - 0.25) / 0.25), size=15, text_col=INK)
            return
        if self.discard is not None and t >= self.discard:
            dt = t - self.discard
            if dt < GLOW:
                put_card(fr, v, hx, hy, glow=mix(GREEN, WHITE, 0.35 * abs(math.sin(dt * 9))))
                if self.label:
                    pill(fr, hx, hy + CH / 2 - 16, "Survived!", GREEN, ease(dt / 0.25),
                         size=15, text_col=INK)
            elif dt < GLOW + FLY:
                k = ease((dt - GLOW) / FLY)
                put_card(fr, v, lerp(hx, DISC_C[0], k), lerp(hy, DISC_C[1], k),
                         scale=lerp(1, PW / CW, k), alpha=1 - 0.3 * k)
            return
        put_card(fr, v, hx, hy)


class Scene:
    """scores: per-seat list of (time, value); draws: [(t, seat)] card from the
    deck to a tile; turns: [(t, seat)]; teams: [(slot, text, t_show, t_hide)];
    pops: [(t, seat, text, colour)] small pills on a tile; winners: (seats, t)."""

    def __init__(self, cards, scores, turns=(), draws=(), teams=(), pops=(), winners=None):
        self.cards, self.scores, self.turns = cards, scores, list(turns)
        self.draws, self.teams, self.pops, self.winners = list(draws), list(teams), list(pops), winners

    def score(self, i, t):
        val, at = self.scores[i][0][1], -9
        for tt, v in self.scores[i]:
            if t >= tt:
                val, at = v, tt
        return val, at

    def turn(self, t):
        cur = None
        for tt, i in self.turns:
            if t >= tt:
                cur = i
        return cur

    def draw(self, fr, t):
        px, py, pw, ph = PANEL
        fr.rrect(px, py, pw, ph, 18, OCEAN, outline=OCEAN_EDGE, width=2)
        lab = font("Bold", 12)
        for name, (cx, cy), text in (("deck", DECK_C, "Deck"), ("discard", DISC_C, "Discard")):
            for j in range(2, -1, -1):
                put_card(fr, name, cx + j * 1.5, cy + j * 1.5, PW / CW)
            fr.text(cx, cy + PH / 2 + 12, text, lab, mix(OCEAN, WHITE, 0.7))
        # settled board cards, each stack bottom-up (moving ones after the tags)
        for c in sorted(self.cards, key=lambda c: c.lvl):
            if c.on_board(t):
                c.draw(fr, t)
        # owner tags under each settled stack
        f = font("Bold", 13)
        for slot in range(4):
            here = sorted((c for c in self.cards if c.slot == slot and c.on_board(t)),
                          key=lambda c: c.lvl)
            if not here:
                continue
            y = CARD_TOP + here[-1].lvl * STACK_DY + CH + 13
            ws = [fr.textw(SEATS[c.who][0], f) + 14 for c in here]
            x = SLOTX[slot] - (sum(ws) + 4 * (len(ws) - 1)) / 2
            for c, w in zip(here, ws):
                fr.rrect(x, y - 10, w, 20, 10, SEATS[c.who][1])
                fr.text(x + w / 2, y, SEATS[c.who][0], f, WHITE)
                x += w + 4
        for c in sorted(self.cards, key=lambda c: c.lvl):
            if not c.on_board(t):
                c.draw(fr, t)
        for slot, s, t0, t1 in self.teams:
            if t0 <= t < t1:
                lvl = max(c.lvl for c in self.cards if c.slot == slot)
                pill(fr, SLOTX[slot], CARD_TOP + lvl * STACK_DY + CH - 18, s, WHITE,
                     ease((t - t0) / 0.3), size=16, text_col=INK, outline=TURN)
        # player tiles
        cur = self.turn(t)
        for i, (name, col) in enumerate(SEATS):
            x = tile_x(i)
            win = self.winners and t >= self.winners[1] and i in self.winners[0]
            if win or i == cur:
                fr.rrect(x - 3, TILE_Y - 3, TILE_W + 6, TILE_H + 6, 17, GOLD if win else TURN)
            fr.rrect(x, TILE_Y, TILE_W, TILE_H, 14, TILE)
            fn = font("Bold", 15)
            tw = fr.textw(name, fn)
            fr.rrect(x + 10, TILE_Y + 10, tw + 18, 24, 12, col)
            fr.text(x + 19 + tw / 2, TILE_Y + 22, name, fn, WHITE)
            val, at = self.score(i, t)
            z = 1 + 0.4 * (1 - ease((t - at) / 0.45)) if t - at < 0.45 else 1
            fr.text(x + TILE_W / 2, TILE_Y + 78, str(val), font("Black", int(46 * z)),
                    GOLD if win else WHITE)
            fr.text(x + TILE_W / 2, TILE_Y + 118, "card" if val == 1 else "cards",
                    font("Bold", 14), mix(TILE, WHITE, 0.6))
            if win:
                crown(fr, x + TILE_W - 28, TILE_Y + 22, ease((t - self.winners[1]) / 0.3))
        for t0, i, s, col in self.pops:
            if t0 <= t < t0 + 1.4:
                bx, by = tile_badge(i)
                pill(fr, bx, by - 8 * ease((t - t0) / 1.4), s, col, ease((t - t0) / 0.25),
                     size=15, text_col=INK)
        # cards drawn from the deck fly over everything
        for t0, i in self.draws:
            if t0 <= t < t0 + 0.5:
                k = ease((t - t0) / 0.5)
                bx, by = tile_badge(i)
                put_card(fr, "deck", lerp(DECK_C[0], bx, k), lerp(DECK_C[1], by, k),
                         lerp(PW / CW, 0.3, k))


def eaten(t0, seats):
    """replacement draws (and 'Draw' pills) for cards chomped from t0."""
    gone = t0 + EAT_SHAKE + EAT_BITE + EAT_FADE
    draws = [(gone + 0.15 * j, i) for j, i in enumerate(seats)]
    pops = [(gone + 0.5 + 0.15 * j, i, "Draw", DRAWC) for j, i in enumerate(seats)]
    return pops, draws


# ------------------------------------------------------------------ slides

def _deal():
    """26 cards round-robin from the deck: Sam 7, Priya 7, Alex 6, Maya 6."""
    order = [i for r in range(7) for i in range(4) if r < 6 or i < 2]
    draws = [(0.35 + 0.07 * j, i) for j, i in enumerate(order)]
    scores = [[(0, 0)] for _ in SEATS]
    got = [0] * 4
    for t0, i in draws:
        got[i] += 1
        scores[i].append((t0 + 0.5, got[i]))
    return draws, scores


DEAL_DRAWS, DEAL_SCORES = _deal()

S1 = Scene(
    cards=[Card(6, 0, 0, play=3.5), Card(3, 1, 1, play=4.9)],
    scores=DEAL_SCORES,
    turns=[(3.0, 0), (4.4, 1), (5.8, 2)],
    draws=DEAL_DRAWS,
)


def slide1(t):
    fr = Frame()
    S1.draw(fr, t)
    fr.caption("Get down to 1 card to win",
               "Everyone starts with 6 or 7 cards. On your turn, play any card.")
    return fr


_p2, _d2 = eaten(1.6, [0, 1])
S2 = Scene(
    cards=[Card(6, 0, 0, eat=1.5), Card(3, 1, 1, eat=1.6), Card(9, 2, 2, play=0.6)],
    scores=[[(0, 7)], [(0, 7)], [(0, 6)], [(0, 6)]],
    turns=[(0, 2)],
    draws=_d2,
    pops=_p2,
)


def slide2(t):
    fr = Frame()
    S2.draw(fr, t)
    fr.caption("Bigger fish eat smaller ones",
               "Every lower card is eaten. Whoever played it draws a new card.")
    return fr


S3 = Scene(
    cards=[Card(9, 2, 0, discard=4.3, label=True), Card(7, 3, 1, play=0.4),
           Card(5, 0, 2, play=1.7), Card(3, 1, 3, play=3.0)],
    scores=[[(0, 6)], [(0, 7)], [(0, 6), (4.3 + GLOW + FLY, 5)], [(0, 6)]],
    turns=[(0, 3), (1.3, 0), (2.6, 1), (3.9, 2)],
    pops=[(4.3 + GLOW + FLY, 2, "-1", GREEN)],
)


def slide3(t):
    fr = Frame()
    S3.draw(fr, t)
    fr.caption("Survive a round to discard",
               "Is your card still on the board when your turn comes back? "
               "Discard it, and your score drops by 1.")
    return fr


_p4, _d4 = eaten(2.0, [1])
T4 = 5.6 + GLOW + FLY
S4 = Scene(
    cards=[Card(6, 1, 0, eat=2.0), Card(4, 0, 1, discard=5.6),
           Card(4, 2, 1, lvl=1, play=0.5, discard=5.6, label=True), Card(5, 3, 2, play=4.3)],
    scores=[[(0, 5), (T4, 4)], [(0, 6)], [(0, 5), (T4, 4)], [(0, 6)]],
    turns=[(0, 2), (3.9, 3), (5.2, 0)],
    teams=[(1, "4 + 4 = 8", 1.2, 5.6)],
    draws=_d4,
    pops=[(T4, 0, "-1", GREEN), (T4, 2, "-1", GREEN)] + _p4,
)


def slide4(t):
    fr = Frame()
    S4.draw(fr, t)
    fr.caption("Same number? Team up!",
               "Two 4s count as 8. If your team survives, you all discard together.")
    return fr


T5 = 1.6 + GLOW + FLY
WIN_T = T5 + 0.4
S5 = Scene(
    cards=[Card(8, 0, 0, discard=1.6), Card(8, 2, 0, lvl=1, discard=1.6, label=True),
           Card(5, 1, 1), Card(3, 3, 2)],
    scores=[[(0, 2), (T5, 1)], [(0, 4)], [(0, 2), (T5, 1)], [(0, 3)]],
    turns=[(0, 0)],
    teams=[(0, "8 + 8 = 16", -1, 1.6)],
    pops=[(T5, 0, "-1", GREEN), (T5, 2, "-1", GREEN)],
    winners=([0, 2], WIN_T),
)
CONFETTI = [(random.Random(i).uniform(20, W - 20), random.Random(i * 7).uniform(-200, -10),
             random.Random(i * 13).uniform(90, 150),
             random.Random(i * 3).choice([GOLD, WHITE, GREEN, DRAWC, CHOMP, PRIYA[1]]),
             random.Random(i * 5).uniform(0, 6.28)) for i in range(50)]


def slide5(t):
    fr = Frame()
    S5.draw(fr, t)
    if t >= WIN_T:
        dt = t - WIN_T
        for (cx, cy, v, col, ph) in CONFETTI:
            y = cy + v * dt * 1.5
            x = cx + 12 * math.sin(ph + dt * 4)
            if PANEL[1] < y < PANEL[1] + PANEL[3] - 6:
                dx = 6 * math.cos(ph + dt * 6)
                fr.d.polygon([(S(x - dx), S(y - 3)), (S(x + dx), S(y - 3)),
                              (S(x + dx), S(y + 3)), (S(x - dx), S(y + 3))], fill=col)
        fr.banner("Sam and Alex win!", GOLD, ease(dt / 0.35), 172)  # under the name tags
    fr.caption("First to 1 card wins",
               "The game ends when someone is down to 1 card. There can be more than one winner!")
    return fr


SLIDES = [  # (fn, seconds)
    (slide1, 7.2),
    (slide2, 5.6),
    (slide3, 7.4),
    (slide4, 8.8),
    (slide5, 6.6),
]

if __name__ == "__main__":
    main_cli(GAME, SLIDES)
