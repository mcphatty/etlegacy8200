#!/usr/bin/env python3
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Generates the bloody "8200" shown below the logo in the main menu
# (etmain/ui/main.menu, item "etl8200_8200"): a 512x256 32 bit TGA with alpha,
# written to etmain/ui/assets/etl8200_8200.tga. Own work. Font: Liberation
# Sans Bold from etmain/fonts (SIL Open Font License). Needs Pillow. The output
# is committed, rerun this script after changing it:
#
#   python3 misc/assets/menu_8200.py

import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONT = os.path.join(ROOT, "etmain", "fonts", "LiberationSans-Bold.ttf")
OUT = os.path.join(ROOT, "etmain", "ui", "assets", "etl8200_8200.tga")

W, H = 512, 256
TEXT = "8200"
SEED = 8200


def text_mask():
    """white text on black, condensed horizontally like the LEGACY lettering of the logo"""
    font = ImageFont.truetype(FONT, 190)
    big = Image.new("L", (W * 2, H), 0)
    d = ImageDraw.Draw(big)
    box = d.textbbox((0, 0), TEXT, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text(((W * 2 - tw) // 2 - box[0], 12 - box[1]), TEXT, font=font, fill=255)
    condensed = big.resize((int(W * 2 * 0.82), H), Image.LANCZOS)
    mask = Image.new("L", (W, H), 0)
    mask.paste(condensed, ((W - condensed.width) // 2, 0))
    return mask, 12 + th


def add_drips(mask, rnd):
    """blood running down from the lower edges of the digits, ending in drops"""
    d = ImageDraw.Draw(mask)
    px = mask.load()
    bottoms = []
    for x in range(W):
        for y in range(H - 1, -1, -1):
            if px[x, y] > 200:
                bottoms.append((x, y))
                break
    rnd.shuffle(bottoms)
    used = []
    for x, y in bottoms:
        if len(used) >= 14:
            break
        if any(abs(x - u) < 22 for u in used):
            continue
        used.append(x)
        width = rnd.uniform(5.0, 11.0)
        length = rnd.uniform(12, min(85, H - y - 18))
        if length < 12:
            continue
        top = y - 2
        end = y + length
        d.rounded_rectangle((x - width / 2, top, x + width / 2, end), radius=width / 2, fill=255)
        drop = width * rnd.uniform(0.75, 1.0)
        d.ellipse((x - drop, end - drop * 0.6, x + drop, end + drop * 1.3), fill=255)
        # small widening where the drip leaves the digit
        d.ellipse((x - width, top - width * 0.5, x + width, top + width * 1.2), fill=255)


def add_splatter(mask, rnd, text_bottom):
    d = ImageDraw.Draw(mask)
    for _ in range(26):
        x = rnd.uniform(40, W - 40)
        y = rnd.uniform(15, text_bottom + 15)
        r = rnd.uniform(1.2, 4.0)
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)


def main():
    rnd = random.Random(SEED)
    mask, text_bottom = text_mask()
    add_drips(mask, rnd)
    add_splatter(mask, rnd, text_bottom)
    mask = mask.filter(ImageFilter.GaussianBlur(0.6)).point(lambda v: 255 if v > 110 else int(v * 2.3))

    # dark red blood: brighter at the top, darker where it runs down, with a little texture
    color = Image.new("RGB", (W, H))
    cp = color.load()
    for y in range(H):
        k = y / H
        for x in range(W):
            n = rnd.uniform(-14, 14)
            r = 215 - 90 * k + n
            g = 6 + 6 * (1 - k) + n * 0.15
            b = 8 + 6 * (1 - k) + n * 0.15
            cp[x, y] = (int(max(0, min(255, r))), int(max(0, min(255, g))), int(max(0, min(255, b))))

    # glossy highlight along the upper edges, dark rim along the outline
    inner = mask.filter(ImageFilter.MinFilter(5))
    rim = ImageChops.subtract(mask, inner)
    shifted = ImageChops.offset(mask, 0, 3)
    highlight = ImageChops.subtract(mask, shifted).filter(ImageFilter.GaussianBlur(1.2))
    color = Image.composite(Image.new("RGB", (W, H), (60, 0, 0)), color, rim.point(lambda v: v * 0.7))
    color = Image.composite(Image.new("RGB", (W, H), (255, 110, 95)), color, highlight.point(lambda v: v * 0.6))

    # soft dark shadow behind it, for contrast on the menu background
    shadow = mask.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.55))
    alpha = ImageChops.lighter(mask, shadow)
    base = Image.new("RGB", (W, H), (0, 0, 0))
    rgb = Image.composite(color, base, mask)

    out = rgb.copy()
    out.putalpha(alpha)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.save(OUT, rle=False)  # Pillow writes bottom-left origin, uncompressed (2.60b safe)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
