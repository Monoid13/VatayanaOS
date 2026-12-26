#!/usr/bin/env python3
"""Paints the five scenes behind Vatayana's own apps, by day and at night: the taskbar's world on the desktop's sea.

Usage: python3 tools/make-scenes.py [folder]      (needs g++ and Pillow; takes about ten minutes)

make-taskbar.cpp paints the sky, the planets and the peaks. The water is the wallpaper's, which make-wallpaper.py made.
"""
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent.parent
SEAS = {time: HERE / "overlay/usr/share/wallpapers/Vatayana/contents" / name / "3840x2160.jpg" for time, name in (("day", "images"), ("night", "images_dark"))}
# In the middle of each: the planets, and the sun or the moon. Then where the wallpaper is cut out, and whether it's turned round.
SCENES = [(.112, 300, False), (.335, 60, True), (.5, 960, False), (.664, 640, True), (.905, 420, False)]
TONE = {"day": .78, "night": 1.42}
WIDE, HIGH, SHORE = 1920, 1200, 756                 # SHORE is where the water begins
HORIZON = 868                                       # in the wallpaper


def scene(painter, time, middle, cut, turned, scale):
    data = subprocess.run([painter, str(scale), "night" if time == "night" else "bright", str(middle)], capture_output=True, check=True).stdout
    world = Image.open(io.BytesIO(data)).convert("RGB").resize((WIDE, SHORE), Image.LANCZOS)
    deep = HIGH - SHORE
    water = Image.open(SEAS[time]).convert("RGB").crop((cut, HORIZON, cut + 2880, HORIZON + deep * 3 // 2)).resize((WIDE, deep), Image.LANCZOS)
    if turned:
        water = water.transpose(Image.FLIP_LEFT_RIGHT)
    # The world above, upside down and blurred by the waves, seen in the water
    mirror = world.transpose(Image.FLIP_TOP_BOTTOM).resize((WIDE, SHORE * 3 // 5)).crop((0, 0, WIDE, deep)).filter(ImageFilter.GaussianBlur(9))
    sea, seen = np.asarray(water, float), np.asarray(mirror, float)
    down = np.linspace(0, 1, deep)[:, None, None]
    waves = sea / np.maximum(1, np.asarray(water.filter(ImageFilter.GaussianBlur(24)), float))      # light and dark of each wave
    much = .62 * (1 - down) ** 1.5
    sea = sea * (1 - much) + seen * waves * much
    whole = np.concatenate([np.asarray(world, float), sea])
    # Mist where they meet
    mist = np.asarray(world.crop((0, SHORE - 40, WIDE, SHORE)).resize((WIDE, 1), Image.BOX).filter(ImageFilter.GaussianBlur(60)), float)
    lines = np.arange(HIGH)[:, None, None]
    fog = np.where(lines < SHORE, np.exp(-((lines - SHORE) / 16.) ** 2), np.exp(-((lines - SHORE) / 34.) ** 2)) * .9
    whole = whole * (1 - fog) + mist * fog
    # A light morning and a deep night, so that light and dark mode are far apart
    whole = 255 * (whole.clip(0, 255) / 255) ** TONE[time]
    return Image.fromarray(whole.astype("uint8"))


def glass(picture, time):
    """The same scene for behind the words: soft, and evened out so that they can be read on every part of it. By day its dark places
    become pastel, at night its bright ones deep. Its colours stay. tools/test-colours.py measures the result."""
    small = picture.resize((WIDE // 2, HIGH // 2), Image.LANCZOS).filter(ImageFilter.GaussianBlur(3.2))
    light = (np.asarray(small, float) / 255) ** 2.2
    now = np.maximum(light @ np.array([.2126, .7152, .0722]), 1e-4)[..., None]
    if time == "day":
        light = light / np.maximum(light.max(2, keepdims=True), .02) ** .45            # as bright as that colour gets, then towards white
        full, aim = (light @ np.array([.2126, .7152, .0722]))[..., None], .61 + .27 * now ** .8
        light = np.where(full < aim, 1 - (1 - light) * (1 - aim) / np.maximum(1 - full, .02), light * aim / full)
    else:
        light = light * .050 * now ** .75 / (now ** .75 + .16) / now
    return Image.fromarray((255 * light.clip(0, 1) ** (1 / 2.2)).round().astype("uint8"))


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "overlay/usr/share/vatayana/world"
    with tempfile.TemporaryDirectory() as place:
        painter = place + "/paint"
        subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", str(HERE / "tools/make-taskbar.cpp"), "-o", painter], check=True)
        for time in SEAS:
            for number, (middle, cut, turned) in enumerate(SCENES, 1):
                whole = scene(painter, time, middle, cut, turned, int(os.environ.get("SCALE", 8)))
                whole.save(folder / f"{time}-{number}.jpg", quality=86, subsampling=0, optimize=True)
                glass(whole, time).save(folder / f"{time}-{number}-glass.jpg", quality=90, subsampling=0, optimize=True)
