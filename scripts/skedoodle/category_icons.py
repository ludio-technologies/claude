"""Skedoodle category icons + colors for the host's category vote (pollVoteTargetsOptions).

Icons: solid one-color SVGs. Existing ones from Cloudinary icons/; new ones from svgrepo
(free licence), normalized to plain black so the vote's widgetIconColor tints them like the
existing icons, and uploaded under new names (never overwriting a shared icon):

  /usr/bin/python3 category_icons.py SRC_DIR --upload    # SRC_DIR holds the svgrepo downloads
  /usr/bin/python3 category_icons.py SRC_DIR --preview   # SRC_DIR/preview.png, tinted like the vote

gen_skedoodle.py imports CATEGORY_STYLE from here.
"""
import os, re, subprocess, sys

ICONS = "https://res.cloudinary.com/liars-club/image/upload/icons/"

# label -> (icon file in icons/, option background, icon color)
CATEGORY_STYLE = {
    "General":      ("skedoodle_pencil.svg",       "#E6E9EF", "#4A5163"),
    "Animals":      ("cat.svg",                    "#FFE0C2", "#D9661A"),
    "Food":         ("bread.svg",                  "#FFD3D3", "#D93636"),
    "Sports":       ("basketball.svg",             "#E1F4C4", "#4E9A14"),
    "Music":        ("skedoodle_music_note.svg",   "#E8D9FF", "#7B3FD9"),
    "Places":       ("plane.svg",                  "#CDEBFF", "#1683C4"),
    "Movies":       ("skedoodle_clapperboard.svg", "#F8D0EF", "#B12E9A"),
    "TV Shows":     ("skedoodle_television.svg",   "#C9F0E8", "#11907A"),
    "Actors":       ("skedoodle_star.svg",         "#FFF0B8", "#B88A00"),
    "Disney":       ("skedoodle_castle.svg",       "#D8E0FF", "#3350D4"),
    "Harry Potter": ("lightning.svg",              "#EADBC8", "#7A4A1F"),
}

# new icon -> source file in SRC_DIR (svgrepo id in the name; skedoodle_star = Cloudinary star.svg made one-color)
NEW = {
    "skedoodle_pencil": "pencil_514192.svg",
    "skedoodle_music_note": "music-note_526059.svg",
    "skedoodle_clapperboard": "clapperboard_523298.svg",
    "skedoodle_television": "television_493975.svg",
    "skedoodle_castle": "castle_535256.svg",
    "skedoodle_star": "cl_star.svg",
}


def options():
    """pollVoteTargetsOptions for the vote (same shape as the play-again vote's)."""
    return {label: {"icon": ICONS + icon, "backgroundColor": bg, "boxIconColor": bg, "textColor": "black",
                    "widgetIconColor": col} for label, (icon, bg, col) in CATEGORY_STYLE.items()}


def blacken(svg):
    """Every explicit color -> black (fills and strokes), keeping 'none' and white cut-outs as they are."""
    def rep(m):
        c = m.group(0).lower()
        return m.group(0) if c in ("#fff", "#ffffff") else "#000000"
    return re.sub(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", rep, svg)


def main():
    src = sys.argv[1]
    if "--upload" in sys.argv:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "trivia"))
        import cloudinary_upload as cu
        for name, fn in NEW.items():
            out = os.path.join(src, name + ".svg")
            open(out, "w").write(blacken(open(os.path.join(src, fn)).read()))
            r = cu.post("image", out, "icons/" + name)
            print(r["secure_url"], r["bytes"])
    if "--preview" in sys.argv:
        # tint with a CSS mask, which colors any opaque pixel: the same result whatever the client does
        cells = []
        for label, (icon, bg, col) in CATEGORY_STYLE.items():
            url = ICONS + icon
            cells.append(f"<div style='background:{bg};border-radius:10px;padding:10px 14px;display:flex;align-items:center;gap:12px'>"
                         f"<div style='width:34px;height:34px;background:{col};-webkit-mask:url({url}) center/contain no-repeat'></div>"
                         f"<span style='font:bold 17px sans-serif;color:black'>{label}</span></div>")
        html = ("<html><body style='margin:0;background:#2b2f3a;padding:16px'><div style='display:grid;"
                "grid-template-columns:repeat(3,230px);gap:10px'>" + "".join(cells) + "</div></body></html>")
        page = os.path.join(src, "preview.html")
        open(page, "w").write(html)
        chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=760,290",
                        f"--screenshot={os.path.join(src, 'preview.png')}", "file://" + page], capture_output=True, timeout=120)
        print(os.path.join(src, "preview.png"))


if __name__ == "__main__":
    main()
