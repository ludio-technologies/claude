#!/usr/bin/env python3
"""Render and upload the Ousted image assets.

  * the five exec cards (hand cards): cfo, fixer, auditor, headhunter, counsel
  * the 13 board buttons, one per clickable deck: b_income, b_aid, b_tax, b_hit, b_audit,
    b_reshuffle, b_takeover (the moves) and b_allow, b_challenge, b_block_cfo, b_block_counsel,
    b_block_auditor, b_block_headhunter (the reactions)
  * ousted_empty (the empty Ousted pile), cardback, cheatsheet
  * banner (1680x1200, 7:5), wallpaper (1600x900, dark) and board (1600x900, light - the widget
    background, so the black deck labels and prompt stay readable)

Card art = Microsoft Fluent Emoji 3D (MIT, github.com/microsoft/fluentui-emoji), the Jack in the Box
look Ankit asked for (2026-10-10). The boardroom photo is "Elegant boardroom (Unsplash)", CC0, from
Wikimedia Commons (src/boardroom.jpg, downscaled to 2400 px).

Run with the system python, which has Pillow (homebrew python3 does not):

  /usr/bin/python3 scripts/ousted/gen_ousted_images.py --local   # render only
  /usr/bin/python3 scripts/ousted/gen_ousted_images.py           # render + upload
  /usr/bin/python3 scripts/ousted/gen_ousted_images.py --only banner,cardback

Writes scripts/ousted/ousted_images.json - alias -> version-less Cloudinary URL, read by
gen_ousted_cards.py and gen_ousted.py.
"""
import argparse
import hashlib
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, PngImagePlugin

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
OUT_JSON = os.path.join(HERE, "ousted_images.json")
PHOTO = os.path.join(HERE, "src", "boardroom.jpg")

CLOUD = "liars-club"


def _cloudinary_creds():
    """Cloudinary API key + secret: $CLOUDINARY_API_KEY / $CLOUDINARY_API_SECRET, else
    ~/.config/cloudinary/credentials.json ({"api_key": ..., "api_secret": ...}). Never commit them."""
    key, secret = os.environ.get("CLOUDINARY_API_KEY"), os.environ.get("CLOUDINARY_API_SECRET")
    if key and secret:
        return key, secret
    with open(os.path.expanduser("~/.config/cloudinary/credentials.json")) as f:
        c = json.load(f)
    return c["api_key"], c["api_secret"]


FOLDER = "images/zee_games/ousted"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

W, H = 580, 750  # 0.773, the standard portrait card (widget ratio "0.77")
WHITE = (255, 255, 255)
CREAM = (248, 243, 230)
INK = (34, 36, 48)
GOLD = (201, 162, 39)
NAVY = (22, 32, 52)
SHADOW = (0, 0, 0, 80)

FLUENT = "https://cdn.jsdelivr.net/gh/microsoft/fluentui-emoji@main/assets/"
ART = {
    "cfo": "Money bag/3D/money_bag_3d.png",
    "fixer": "Sunglasses/3D/sunglasses_3d.png",
    "auditor": "Magnifying glass tilted left/3D/magnifying_glass_tilted_left_3d.png",
    "headhunter": "Magnet/3D/magnet_3d.png",
    "counsel": "Balance scale/3D/balance_scale_3d.png",
    "coin": "Coin/3D/coin_3d.png",
    "cash": "Dollar banknote/3D/dollar_banknote_3d.png",
    "building": "Office building/3D/office_building_3d.png",
    "thumbs": "Thumbs up/Default/3D/thumbs_up_3d_default.png",
    "eyebrow": "Face with raised eyebrow/3D/face_with_raised_eyebrow_3d.png",
    "shield": "Shield/3D/shield_3d.png",
    "door": "Door/3D/door_3d.png",
    "briefcase": "Briefcase/3D/briefcase_3d.png",
}

# palette per colour family: (background, dark accent, light panel)
PAL = {
    "cfo": ((34, 139, 84), (14, 78, 44), (204, 236, 214)),
    "fixer": ((58, 58, 74), (20, 20, 30), (208, 208, 222)),
    "auditor": ((40, 92, 172), (18, 46, 102), (190, 208, 242)),
    "headhunter": ((122, 82, 192), (70, 40, 130), (214, 196, 244)),
    "counsel": ((152, 40, 62), (92, 16, 32), (244, 196, 206)),
    "income": ((206, 154, 32), (120, 84, 8), (252, 232, 176)),
    "aid": ((28, 148, 150), (10, 88, 90), (184, 232, 232)),
    "takeover": ((214, 72, 40), (128, 34, 14), (252, 204, 188)),
    "allow": (CREAM, (90, 96, 110), WHITE),
    "challenge": ((236, 122, 30), (150, 70, 10), (255, 218, 176)),
    "ousted": ((222, 222, 226), (150, 150, 158), (236, 236, 240)),
}

# alias -> (palette, title, picture, sub-lines, shield badge?)
CARDS = {
    # exec cards (in your hand)
    "cfo": ("cfo", "CFO", "cfo", ["Tax: take 3 coins", "Blocks Aid"], False),
    "fixer": ("fixer", "FIXER", "fixer", ["Hit: pay 3 coins,", "a rival loses an exec"], False),
    "auditor": ("auditor", "AUDITOR", "auditor", ["Audit: take 2 coins", "Blocks an audit"], False),
    "headhunter": ("headhunter", "HEADHUNTER", "headhunter", ["Reshuffle your execs", "Blocks an audit"], False),
    "counsel": ("counsel", "COUNSEL", "counsel", ["No move of its own", "Blocks a hit"], False),
    # the moves (board, top row)
    "b_income": ("income", "INCOME", "coin", ["+1 coin", "Nobody can stop it"], False),
    "b_aid": ("aid", "AID", "cash", ["+2 coins", "A CFO can block it"], False),
    "b_tax": ("cfo", "TAX", "cfo", ["+3 coins", "Claim the CFO"], False),
    "b_hit": ("fixer", "HIT", "fixer", ["Pay 3: a rival loses", "an exec. Claim the Fixer"], False),
    "b_audit": ("auditor", "AUDIT", "auditor", ["Take 2 coins from a", "rival. Claim the Auditor"], False),
    "b_reshuffle": ("headhunter", "RESHUFFLE", "headhunter", ["Swap execs with the", "Boardroom. Claim Headhunter"], False),
    "b_takeover": ("takeover", "TAKEOVER", "building", ["Pay 7: a rival loses", "an exec. Unstoppable"], False),
    # the reactions (board, bottom row)
    "b_allow": ("allow", "ALLOW", "thumbs", ["Let it happen"], False),
    "b_challenge": ("challenge", "CHALLENGE", "eyebrow", ["Call the bluff"], False),
    "b_block_cfo": ("cfo", "BLOCK", "cfo", ["as the CFO", "Stops Aid"], True),
    "b_block_counsel": ("counsel", "BLOCK", "counsel", ["as Counsel", "Stops a hit"], True),
    "b_block_auditor": ("auditor", "BLOCK", "auditor", ["as the Auditor", "Stops an audit"], True),
    "b_block_headhunter": ("headhunter", "BLOCK", "headhunter", ["as the Headhunter", "Stops an audit"], True),
    # the response cards (one of each in every hand): one shared look, so they never pass for an exec
    # (Ankit 2026-10-10: role cards and response cards should look different at a glance)
    "r_allow": ("response", "ALLOW", "thumbs", ["Let it happen"], False),
    "r_challenge": ("response", "CHALLENGE", "eyebrow", ["Call the bluff"], False),
    "r_block_cfo": ("response", "BLOCK", "cfo", ["as the CFO", "Stops Aid"], True),
    "r_block_counsel": ("response", "BLOCK", "counsel", ["as Counsel", "Stops a hit"], True),
    "r_block_auditor": ("response", "BLOCK", "auditor", ["as the Auditor", "Stops an audit"], True),
    "r_block_headhunter": ("response", "BLOCK", "headhunter", ["as the Headhunter", "Stops an audit"], True),
    # the empty Ousted pile
    "ousted_empty": ("ousted", "OUSTED", "door", ["Lost execs", "land here"], False),
}
PAL["response"] = ((52, 70, 92), (24, 34, 48), (222, 230, 240))
# a tab above the title saying what kind of card it is: (text, tab fill, tab ink)
TAGS = {a: ("ROLE", GOLD, NAVY) for a in ("cfo", "fixer", "auditor", "headhunter", "counsel")}
TAGS.update({a: ("RESPONSE", WHITE, (52, 70, 92)) for a in CARDS if a.startswith("r_")})


def font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def text_size(fnt, text):
    l, t, r, b = fnt.getbbox(text)
    return r - l, b - t, l, t


def text_center(draw, xy, text, fnt, fill, shadow=None):
    x, y = xy
    w, h, l, t = text_size(fnt, text)
    pos = (x - w / 2 - l, y - h / 2 - t)
    if shadow:
        draw.text((pos[0] + 4, pos[1] + 6), text, font=fnt, fill=shadow)
    draw.text(pos, text, font=fnt, fill=fill)


def fit_font(text, max_w, start=40, floor=18):
    size = start
    while size > floor:
        if text_size(font(size), text)[0] <= max_w:
            break
        size -= 2
    return font(size)


def fluent(kind):
    """The picture, downloaded once into out/fluent/."""
    cache = os.path.join(OUT_DIR, "fluent")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, kind + ".png")
    if not os.path.exists(path):
        url = FLUENT + urllib.parse.quote(ART[kind])
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return Image.open(path).convert("RGBA")


def paste_art(img, kind, cx, cy, size, fade=1.0):
    art = fluent(kind).resize((size, size), Image.LANCZOS)
    if fade < 1:
        art.putalpha(art.split()[3].point(lambda a: int(a * fade)))
    alpha = art.split()[3]
    shadow = Image.new("RGBA", art.size, (0, 0, 0, 0))
    shadow.putalpha(alpha.point(lambda a: a * 0.28))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(shadow, (int(cx - size / 2 + 6), int(cy - size / 2 + 12)))
    img.alpha_composite(art, (int(cx - size / 2), int(cy - size / 2)))


PANEL = (50, 170, W - 50, H - 196)


def render_card(alias):
    pal, title, pic, lines, shield = CARDS[alias]
    bg, dark, light = PAL[pal]
    light_card = pal in ("allow", "ousted")
    ink = dark if light_card else WHITE
    img = Image.new("RGBA", (W, H), bg + (255,))
    d = ImageDraw.Draw(img)
    if pal == "ousted":
        # dashed outline: an empty slot, not a card
        for x in range(30, W - 30, 34):
            d.line([(x, 14), (x + 18, 14)], fill=dark, width=6)
            d.line([(x, H - 14), (x + 18, H - 14)], fill=dark, width=6)
        for y in range(30, H - 30, 34):
            d.line([(14, y), (14, y + 18)], fill=dark, width=6)
            d.line([(W - 14, y), (W - 14, y + 18)], fill=dark, width=6)
    else:
        d.rounded_rectangle([10, 10, W - 10, H - 10], radius=40, outline=dark if light_card else WHITE, width=8)
    d.rounded_rectangle(PANEL, radius=34, fill=light + (255,))
    d.rounded_rectangle(PANEL, radius=34, outline=dark + (150,), width=4)
    tag = TAGS.get(alias)
    if tag:
        text, fill, tag_ink = tag
        tw = text_size(font(30), text)[0] + 48
        d.rounded_rectangle([W / 2 - tw / 2, 24, W / 2 + tw / 2, 66], radius=21, fill=fill)
        text_center(d, (W / 2, 45), text, font(30), tag_ink)
        text_center(d, (W / 2, 118), title, fit_font(title, W - 90, 70, 36), ink, shadow=dark + (170,))
    else:
        text_center(d, (W / 2, 98), title, fit_font(title, W - 90, 84, 40), ink,
                    shadow=None if light_card else dark + (170,))
    cy = (PANEL[1] + PANEL[3]) / 2
    if shield:
        paste_art(img, pic, W / 2 - 22, cy - 14, 290)
        paste_art(img, "shield", W / 2 + 120, cy + 92, 150)
    else:
        paste_art(img, pic, W / 2, cy, 320, fade=0.45 if pal == "ousted" else 1.0)
    d = ImageDraw.Draw(img)
    y = H - 146 + (21 if len(lines) == 1 else 0)
    for i, ln in enumerate(lines):
        fnt = fit_font(ln, W - 70, 40 if i == 0 else 32, 22)
        text_center(d, (W / 2, y), ln, fnt, ink)
        y += 50
    return img.convert("RGB")


def render_cardback():
    img = Image.new("RGBA", (W, H), NAVY + (255,))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([18, 18, W - 18, H - 18], radius=40, outline=GOLD, width=10)
    d.rounded_rectangle([42, 42, W - 42, H - 42], radius=30, outline=(70, 86, 120), width=4)
    # pinstripes
    for x in range(70, W - 60, 28):
        d.line([(x, 60), (x, H - 60)], fill=(30, 42, 66), width=3)
    paste_art(img, "building", W / 2, H / 2 - 30, 280)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([W / 2 - 140, H / 2 + 150, W / 2 + 140, H / 2 + 214], radius=20, fill=GOLD)
    text_center(d, (W / 2, H / 2 + 182), "OUSTED", font(46), NAVY)
    return img.convert("RGB")


def photo_crop(w, h, focus_x=0.5, focus_y=0.55):
    """The boardroom photo, cover-cropped to w x h around a focus point."""
    src = Image.open(PHOTO).convert("RGB")
    scale = max(w / src.width, h / src.height)
    src = src.resize((math.ceil(src.width * scale), math.ceil(src.height * scale)), Image.LANCZOS)
    left = int(min(max(src.width * focus_x - w / 2, 0), src.width - w))
    top = int(min(max(src.height * focus_y - h / 2, 0), src.height - h))
    return src.crop((left, top, left + w, top + h))


def vertical_gradient(w, h, top_alpha, bottom_alpha, color=(0, 0, 0)):
    g = Image.new("RGBA", (w, h))
    px = g.load()
    for y in range(h):
        a = int(top_alpha + (bottom_alpha - top_alpha) * y / (h - 1))
        for x in range(w):
            px[x, y] = color + (a,)
    return g


def render_banner():
    """7:5 (1680x1200) for the games-page tile (192 px tall, 1.18:1 to 1.52:1, object-fit cover).
    Everything that matters sits in the safe zone x 170..1510, y 90..1110; the boardroom photo bleeds to
    every edge and there is no edge frame (it would be cut). Title and tagline across the top over the
    window wall, a fan of the five execs below."""
    W, H = 1680, 1200
    img = photo_crop(W, H, focus_x=0.5, focus_y=0.5).convert("RGBA")
    img = ImageEnhance.Brightness(img).enhance(0.78)
    img.alpha_composite(vertical_gradient(W, H, 190, 120, NAVY))
    d = ImageDraw.Draw(img)
    text_center(d, (W / 2, 265), "OUSTED", font(285), CREAM, shadow=(0, 0, 0, 170))
    text_center(d, (W / 2, 455), "bluff your way to the top", font(70), GOLD, shadow=(0, 0, 0, 170))
    fan = [("counsel", -24), ("auditor", -12), ("cfo", 0), ("fixer", 12), ("headhunter", 24)]
    cw, ch = 240, 310
    for i, (alias, ang) in enumerate(fan):
        face = render_card(alias).convert("RGBA").resize((cw, ch), Image.LANCZOS)
        layer = Image.new("RGBA", (cw + 68, ch + 68), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle([42, 46, cw + 38, ch + 44], radius=30, fill=SHADOW)
        layer.alpha_composite(face, (34, 34))
        layer = layer.rotate(-ang, resample=Image.BICUBIC, expand=True)
        fx = W / 2 + (i - 2) * 232
        fy = 800 + abs(i - 2) * 24
        img.alpha_composite(layer, (int(fx - layer.width / 2), int(fy - layer.height / 2)))
    return img.convert("RGB")


def render_wallpaper():
    img = photo_crop(1600, 900).convert("RGBA")
    img = img.filter(ImageFilter.GaussianBlur(3))
    img = ImageEnhance.Brightness(img).enhance(0.55)
    img.alpha_composite(Image.new("RGBA", img.size, NAVY + (110,)))
    return img.convert("RGB")


def render_board():
    """Widget background: the same room, blurred and washed light so black labels read on it."""
    img = photo_crop(1600, 900).convert("RGBA")
    img = img.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(Image.new("RGBA", img.size, (244, 240, 230, 200)))
    return img.convert("RGB")


def render_cheatsheet():
    """One row per move: picture, move, what it does, who can block it."""
    WW, HH = 1400, 1180
    img = Image.new("RGBA", (WW, HH), CREAM + (255,))
    d = ImageDraw.Draw(img)
    text_center(d, (WW / 2, 60), "OUSTED - the moves", font(56), INK)
    rows = [
        ("coin", "income", "Income", "+1 coin", "-"),
        ("cash", "aid", "Aid", "+2 coins", "CFO"),
        ("cfo", "cfo", "Tax (CFO)", "+3 coins", "-"),
        ("fixer", "fixer", "Hit (Fixer)", "pay 3, a rival loses an exec", "Counsel"),
        ("auditor", "auditor", "Audit (Auditor)", "take 2 coins from a rival", "Auditor, Headhunter"),
        ("headhunter", "headhunter", "Reshuffle (Headhunter)", "draw 2, put 2 back", "-"),
        ("building", "takeover", "Takeover", "pay 7, a rival loses an exec", "- (forced at 10+)"),
    ]
    y = 140
    for pic, pal, name, effect, blocked in rows:
        bg, dark, light = PAL[pal]
        d.rounded_rectangle([40, y, WW - 40, y + 118], radius=22, fill=light + (255,), outline=dark, width=4)
        paste_art(img, pic, 110, y + 59, 96)
        d = ImageDraw.Draw(img)
        d.text((180, y + 22), name, font=font(40), fill=dark)
        d.text((180, y + 70), effect, font=font(30), fill=INK)
        d.text((WW - 400, y + 22), "blocked by", font=font(26), fill=dark)
        d.text((WW - 400, y + 58), blocked, font=fit_font(blocked, 350, 34, 22), fill=INK)
        y += 132
    text_center(d, (WW / 2, HH - 96), "Counsel has no move of its own: it blocks a hit.", font(30), INK)
    text_center(d, (WW / 2, HH - 44), "Any exec can be claimed - true or not. Challenge a claim to make them show it.",
                font(30), INK)
    return img.convert("RGB")


RENDERS = {"banner": render_banner, "wallpaper": render_wallpaper, "board": render_board,
           "cardback": render_cardback, "cheatsheet": render_cheatsheet}
for _k in CARDS:
    RENDERS[_k] = (lambda kk: (lambda: render_card(kk)))(_k)


def upload(path, public_id):
    api_key, api_secret = _cloudinary_creds()
    ts = str(int(time.time()))
    sig = hashlib.sha1(
        f"folder={FOLDER}&invalidate=true&overwrite=true&public_id={public_id}"
        f"&timestamp={ts}{api_secret}".encode()).hexdigest()
    b = "----CloudinaryBoundary12345"
    data = open(path, "rb").read()
    parts = []
    for n, v in [("api_key", api_key), ("timestamp", ts), ("folder", FOLDER),
                 ("public_id", public_id), ("overwrite", "true"),
                 ("invalidate", "true"), ("signature", sig)]:
        parts += [f"--{b}\r\n".encode(),
                  f'Content-Disposition: form-data; name="{n}"\r\n\r\n'.encode(),
                  f"{v}\r\n".encode()]
    parts += [f"--{b}\r\n".encode(),
              f'Content-Disposition: form-data; name="file"; filename="{public_id}.png"\r\n'.encode(),
              b"Content-Type: image/png\r\n\r\n", data, b"\r\n", f"--{b}--\r\n".encode()]
    req = urllib.request.Request(f"https://api.cloudinary.com/v1_1/{CLOUD}/image/upload",
                                 data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={b}")
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def sha1_of_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return hashlib.sha1(urllib.request.urlopen(req, timeout=60).read()).hexdigest()


def contact_sheet(paths, out):
    tiles = [Image.open(p).convert("RGB") for p in paths]
    tw, th = 200, 260
    cols = 7
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (120, 120, 120))
    for i, t in enumerate(tiles):
        t = t.copy()
        t.thumbnail((tw - 8, th - 8))
        sheet.paste(t, ((i % cols) * tw + 4, (i // cols) * th + 4))
    sheet.save(out)
    print("contact sheet", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="render only, no upload")
    ap.add_argument("--only", default="", help="comma list of aliases")
    args = ap.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    only = set(a for a in args.only.split(",") if a)
    urls = json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {}
    urls = {k: v for k, v in urls.items() if k in RENDERS}
    rendered = []
    mismatches = []
    for alias, fn in RENDERS.items():
        if only and alias not in only:
            continue
        img = fn()
        path = os.path.join(OUT_DIR, alias + ".png")
        meta = PngImagePlugin.PngInfo()
        meta.add_text("rendered", str(int(time.time())))   # new bytes every run -> CDN purge works
        img.save(path, pnginfo=meta)
        rendered.append(path)
        print("rendered", path, img.size)
        if not args.local:
            res = upload(path, alias)
            url = re.sub(r"/v\d+/", "/", res["secure_url"])
            urls[alias] = url
            ok = hashlib.sha1(open(path, "rb").read()).hexdigest() == sha1_of_url(url)
            if not ok:
                mismatches.append(alias)
            print("  uploaded", url, "| bytes match:", ok)
    contact_sheet(rendered, os.path.join(OUT_DIR, "_contact.png"))
    if not args.local:
        json.dump(urls, open(OUT_JSON, "w"), indent=1)
        print("wrote", OUT_JSON, "| sha mismatches:", mismatches)


if __name__ == "__main__":
    main()
