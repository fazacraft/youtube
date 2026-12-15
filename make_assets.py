"""Prepare 2D assets: the cat logo cut out of its black background, and the ball's ad label.

Run: uv run --python 3.12 --with pillow --with numpy make_assets.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import fonts

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
FONT = fonts.pick("/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf")
AD_TEXT = ("YOUR", "AD")


def cat_logo():
    src = Image.open(ASSETS / "cat_source.webp").convert("RGB")
    rgb = np.asarray(src)
    w, h = src.size

    # background = near-black pixels connected to the image border
    # .copy(): fromarray shares the numpy buffer read-only and floodfill would silently no-op
    dark = Image.fromarray(np.where(rgb.max(axis=2) <= 10, 255, 0).astype(np.uint8), "L").copy()
    seeds = [(x, y) for x in range(0, w, 16) for y in (0, h - 1)] + [(x, y) for y in range(0, h, 16) for x in (0, w - 1)]
    for seed in seeds:
        if dark.getpixel(seed) == 255:
            ImageDraw.floodfill(dark, seed, 128)
    alpha = np.where(np.asarray(dark) == 128, 0.0, 1.0)
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))) / 255

    # the photo is cropped at the bottom and left: fade those edges out softly
    ys = np.linspace(0, 1, h)[:, None]
    xs = np.linspace(0, 1, w)[None, :]
    fade_bottom = 1 - np.clip((ys - 0.70) / 0.28, 0, 1) ** 1.5
    fade_left = np.clip(xs / 0.10, 0, 1)
    alpha = alpha * fade_bottom * fade_left

    rgba = np.dstack([rgb, (alpha * 255).astype(np.uint8)])
    Image.fromarray(rgba, "RGBA").save(ASSETS / "cat_logo.png")
    print("wrote", ASSETS / "cat_logo.png")


def ad_label():
    size = 1024
    img = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    top, bottom = AD_TEXT
    f_top = ImageFont.truetype(FONT, 230)
    f_bottom = ImageFont.truetype(FONT, 330)
    tb = draw.textbbox((0, 0), top, font=f_top)
    bb = draw.textbbox((0, 0), bottom, font=f_bottom)
    gap = 30
    total = (tb[3] - tb[1]) + gap + (bb[3] - bb[1])
    y = (size - total) / 2
    draw.text(((size - (tb[2] - tb[0])) / 2 - tb[0], y - tb[1]), top, font=f_top, fill=(255, 255, 255, 255))
    y += (tb[3] - tb[1]) + gap
    draw.text(((size - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), bottom, font=f_bottom, fill=(255, 255, 255, 255))
    img.save(ASSETS / "ad_label.png")
    print("wrote", ASSETS / "ad_label.png")


if __name__ == "__main__":
    cat_logo()
    ad_label()
