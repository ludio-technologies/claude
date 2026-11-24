#!/usr/bin/env python3
"""
Bulk Bingo Card Generator (Multi-Zip, Larger Fonts, Robust Font Loading)

Generates many Bingo card PNGs using:
- Traditional B I N G O column ranges
- Square cells aligned under headers
- Checkerboard colors (fixed): #EAF4FF and #D5EAFF
- Numbers perfectly centered (x/y), larger font
- Header letters larger font
- Center cell is FREE and shows your logo with inner padding and slight right nudge
- Outputs multiple ZIP files for easier downloading

Example:
  python make_bingo_zips.py --total 1000 --cards-per-zip 100 \
    --logo ludio_logo_no_background.png \
    --font ./DejaVuSans-Bold.ttf
"""

import os
import io
import math
import argparse
import zipfile
import random
from typing import Tuple, Optional
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ------------------------ Font loading (robust) ------------------------

COMMON_FONT_CANDIDATES = [
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/Library/Fonts/Arial.ttf",
    "/Library/Fonts/Helvetica.ttc",
    # Windows
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    # Linux (DejaVu is common)
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

def load_fonts_or_fail(
    header_px: float,
    cell_px: float,
    explicit_font_path: str = ""
) -> Tuple[ImageFont.FreeTypeFont, ImageFont.FreeTypeFont, str]:
    """
    Try to load a TrueType/OpenType font for both header and cell text.
    Raises a RuntimeError if no scalable font can be loaded.
    """
    candidates = []
    if explicit_font_path:
        candidates.append(explicit_font_path)
    candidates.extend(COMMON_FONT_CANDIDATES)

    last_err: Optional[Exception] = None
    for path in candidates:
        if not path:
            continue
        if os.path.exists(path):
            try:
                fh = ImageFont.truetype(path, size=max(10, int(header_px)))
                fc = ImageFont.truetype(path, size=max(10, int(cell_px)))
                return fh, fc, path
            except Exception as e:
                last_err = e
                continue

    # final attempt: local dir common names
    for local in ["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "Arial.ttf"]:
        if os.path.exists(local):
            try:
                fh = ImageFont.truetype(local, size=max(10, int(header_px)))
                fc = ImageFont.truetype(local, size=max(10, int(cell_px)))
                return fh, fc, local
            except Exception as e:
                last_err = e
                continue

    raise RuntimeError(
        "Could not load a TrueType/OpenType font. "
        "Pass --font /path/to/your.ttf or install a common system font. "
        f"Last error: {last_err}"
    )

# ------------------------ Card generator ------------------------

def generate_bingo_card_logo_centered(
    png_path: str,
    jpg_path: str = None,  # unused (for parity)
    logo_path: str = "ludio_logo_no_background.png",
    size: int = 1400,
    margin: int = 60,
    header_height_ratio: float = 0.16,
    grid: int = 5,
    line_color: str = "black",
    color_light: str = "#EAF4FF",
    color_dark: str = "#D5EAFF",
    padding_ratio: float = 0.08,     # padding inside center cell
    logo_nudge_frac: float = 0.015,  # slight right shift
    header_font_scale: float = 0.90, # bigger headers
    cell_font_scale: float = 0.70,   # bigger numbers
    font_path: str = ""              # path to TTF/OTF
):
    # Build columns with traditional ranges
    columns = [
        random.sample(range(1, 16), grid),      # B
        random.sample(range(16, 31), grid),     # I
        random.sample(range(31, 46), grid),     # N
        random.sample(range(46, 61), grid),     # G
        random.sample(range(61, 76), grid),     # O
    ]
    card = [[columns[c][r] for c in range(grid)] for r in range(grid)]
    card[2][2] = None  # FREE

    img = Image.new("RGB", (size, size), "white")
    draw = ImageDraw.Draw(img)

    header_h = int(size * header_height_ratio)
    avail_w = size - 2 * margin
    avail_h = size - 2 * margin - header_h
    cell = min(avail_w, avail_h) // grid
    grid_w = cell * grid
    grid_h = cell * grid

    grid_x0 = margin + (avail_w - grid_w) // 2
    grid_y0 = margin + header_h + (avail_h - grid_h) // 2

    # Fonts (robust)
    font_header, font_cell, font_used = load_fonts_or_fail(
        header_px=header_h * header_font_scale,
        cell_px=cell * cell_font_scale,
        explicit_font_path=font_path
    )

    # Header
    letters = "BINGO"
    header_baseline_y = margin + header_h
    draw.line([(grid_x0, header_baseline_y), (grid_x0 + grid_w, header_baseline_y)],
              fill=line_color, width=4)
    for c, ch in enumerate(letters):
        x0 = grid_x0 + c * cell
        bbox = draw.textbbox((0, 0), ch, font=font_header)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = x0 + (cell - tw) / 2
        ty = margin + (header_h - th) / 2  # vertically centered in header
        draw.text((tx, ty), ch, fill=line_color, font=font_header)

    # Prepare logo
    logo_img = None
    if os.path.exists(logo_path):
        try:
            base = Image.open(logo_path).convert("RGBA")
            bbox = base.getbbox()  # trims transparent margins for better visual centering
            logo_img = base.crop(bbox) if bbox else base
        except Exception:
            logo_img = None

    pad = int(cell * padding_ratio)
    nudge_right = int(cell * logo_nudge_frac)

    # Draw cells
    for r in range(grid):
        for c in range(grid):
            x0 = grid_x0 + c * cell
            y0 = grid_y0 + r * cell
            x1 = x0 + cell
            y1 = y0 + cell

            fill_color = color_light if (r + c) % 2 == 0 else color_dark
            draw.rectangle([x0, y0, x1, y1], fill=fill_color)

            if r == 2 and c == 2 and logo_img is not None:
                target_w = max(1, cell - 2 * pad)
                target_h = max(1, cell - 2 * pad)
                fitted = ImageOps.fit(
                    logo_img, (target_w, target_h),
                    method=Image.Resampling.LANCZOS, centering=(0.5, 0.5)
                )
                lx = x0 + (cell - fitted.width) // 2 + nudge_right
                ly = y0 + (cell - fitted.height) // 2
                img.paste(fitted, (lx, ly), fitted)
            else:
                num = card[r][c]
                if num is not None:
                    # true midpoint anchoring
                    cx = x0 + cell / 2
                    cy = y0 + cell / 2
                    try:
                        draw.text((cx, cy), str(num), fill=line_color, font=font_cell, anchor="mm")
                    except TypeError:
                        # fallback for very old Pillow
                        text = str(num)
                        bb = draw.textbbox((0, 0), text, font=font_cell)
                        tw = bb[2] - bb[0]
                        th = bb[3] - bb[1]
                        draw.text((x0 + (cell - tw) / 2, y0 + (cell - th) / 2), text, fill=line_color, font=font_cell)

    # Border & grid lines
    draw.rectangle([grid_x0, grid_y0, grid_x0 + grid_w, grid_y0 + grid_h], outline=line_color, width=4)
    for i in range(1, grid):
        x = grid_x0 + i * cell
        draw.line([(x, grid_y0), (x, grid_y0 + grid_h)], fill=line_color, width=3)
    for i in range(1, grid):
        y = grid_y0 + i * cell
        draw.line([(grid_x0, y), (grid_x0 + grid_w, y)], fill=line_color, width=3)

    # Save PNG
    img.save(png_path, "PNG")
    return card

# ------------------------ Bulk generation & multi-zip ------------------------

def write_png_to_zip(zipf: zipfile.ZipFile, index: int, logo_path: str, **gen_kwargs):
    """Generate a single card and write it into an open ZipFile as '{index}.png'."""
    out_path = f"__temp_{index}.png"
    generate_bingo_card_logo_centered(png_path=out_path, logo_path=logo_path, **gen_kwargs)
    with open(out_path, "rb") as f:
        data = f.read()
    os.remove(out_path)
    zipf.writestr(f"{index}.png", data)

def make_split_zips(
    total: int,
    cards_per_zip: int,
    logo_path: str,
    out_dir: str = "bingo_zips",
    header_font_scale: float = 0.90,
    cell_font_scale: float = 0.70,
    font_path: str = ""
):
    os.makedirs(out_dir, exist_ok=True)
    zip_count = math.ceil(total / cards_per_zip)
    current = 1
    for z in range(zip_count):
        start_num = current
        end_num = min(current + cards_per_zip - 1, total)
        zip_name = f"bingo_{start_num:04d}-{end_num:04d}.zip"
        zip_path = os.path.join(out_dir, zip_name)
        print(f"[{z+1}/{zip_count}] Writing {zip_name} with cards {start_num}-{end_num} ...")
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zipf:
            for i in range(start_num, end_num + 1):
                write_png_to_zip(
                    zipf, i, logo_path,
                    header_font_scale=header_font_scale,
                    cell_font_scale=cell_font_scale,
                    font_path=font_path
                )
        current = end_num + 1
    print("Done.")

# ------------------------ CLI ------------------------

def parse_args():
    p = argparse.ArgumentParser(description="Generate many Bingo cards and split into multiple zip files.")
    p.add_argument("--total", type=int, default=1000, help="Total number of PNG cards to generate (default: 1000).")
    p.add_argument("--cards-per-zip", type=int, default=50, help="How many PNGs per zip (default: 50).")
    p.add_argument("--logo", type=str, default="ludio_logo_no_background.png", help="Path to the center logo PNG.")
    p.add_argument("--out-dir", type=str, default="bingo_zips", help="Output directory for the zip files.")
    p.add_argument("--header-font-scale", type=float, default=0.90, help="Header letter size as a fraction of header height.")
    p.add_argument("--cell-font-scale", type=float, default=0.70, help="Cell number size as a fraction of cell size.")
    p.add_argument("--font", type=str, default="", help="Path to a TTF/OTF font file (recommended).")
    return p.parse_args()

def main():
    args = parse_args()
    make_split_zips(
        total=args.total,
        cards_per_zip=args.cards_per_zip,
        logo_path=args.logo,
        out_dir=args.out_dir,
        header_font_scale=args.header_font_scale,
        cell_font_scale=args.cell_font_scale,
        font_path=args.font
    )

if __name__ == "__main__":
    main()
