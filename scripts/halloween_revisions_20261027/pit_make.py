"""Pitfall Halloween wallpaper + red/blue team backgrounds from Commons 'Halloween-house.jpg' (CC0).

Crop a 16:9 window above the 'Happy Halloween' caption (castle towers rising from the bottom edge), then:
  wallpaper = the original orange moon; red / blue = the same scene re-tinted by mapping luminance onto a
  black -> team colour -> pale ramp, like the default red/blue backgrounds of the plain scene."""
import os
import numpy as np
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pit")
src = Image.open(f"{D}/src/halloween_house.jpg").convert("RGB")
k = src.width / 1400.0
y1 = int(625 * k)                       # just above the caption's top (cat ears at ~650 in the 1400px preview)
w = int(y1 * 16 / 9)
cx = int(675 * k)                       # centre on the castle
x0 = max(0, min(src.width - w, cx - w // 2))
crop = src.crop((x0, 0, x0 + w, y1)).resize((2560, 1440), Image.LANCZOS)
crop.save(f"{D}/hw_wallpaper.jpg", quality=90)

a = np.asarray(crop).astype(float) / 255.0
lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2])[..., None]


def ramp(mid, hi):
    mid, hi = np.array(mid) / 255.0, np.array(hi) / 255.0
    t = np.clip(lum / 0.6, 0, 1)
    u = np.clip((lum - 0.6) / 0.4, 0, 1)
    out = np.where(lum < 0.6, t * mid, mid + u * (hi - mid))
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8))


ramp((214, 28, 36), (255, 190, 170)).save(f"{D}/hw_red_background.jpg", quality=90)
ramp((30, 100, 230), (175, 215, 255)).save(f"{D}/hw_blue_background.jpg", quality=90)
print("crop", (x0, 0, x0 + w, y1), "->", crop.size)
