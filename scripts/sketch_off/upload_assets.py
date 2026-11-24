#!/usr/bin/env python3
"""Upload the Sketch Off banner + wallpaper to Cloudinary (images/sketch_off/)."""
import os
import sys

sys.path.insert(0, "/Users/ankitbuddhiraju/Documents/claude/Code/scripts/carte_royal_mafia")
from upload_crm import upload  # noqa: E402

FOLDER = "images/sketch_off"
HERE = os.path.dirname(os.path.abspath(__file__))

for name, pid, ext in [("banner.png", "banner", "png"),
                       ("wallpaper.jpg", "wallpaper", "jpg")]:
    path = os.path.join(HERE, "art", name)
    url = upload(open(path, "rb").read(), FOLDER, pid, ext)
    print(f"{pid:10s} -> {url}")
