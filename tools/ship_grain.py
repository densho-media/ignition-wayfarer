#!/usr/bin/env python3
"""Draws the ship's one shared surface tile (godot/textures/ship_grain.png), which repeats without a seam: red and green the slope of creased
foil along and across, blue the streaks of brushed metal. ship_skin.gdshaderinc reads it for every material family.

  python3 tools/ship_grain.py"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / 'godot/textures/ship_grain.png'
SIDE_PX = 256
CREASE_CELLS = ((5, 1.0), (11, .5), (23, .22))
STREAK_LENGTH_PX = 90


def creases(rng, cells):
    """Height of flat facets that meet in sharp folds: the second nearest minus the nearest of a repeating set of points."""
    points = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1).reshape(-1, 2) + rng.random((cells * cells, 2))) / cells
    y, x = (np.mgrid[0:SIDE_PX, 0:SIDE_PX] + .5) / SIDE_PX
    away = np.stack([x, y], -1)[:, :, None] - points
    away -= np.round(away)
    nearest = np.partition(np.hypot(away[..., 0], away[..., 1]), 1, axis=-1)
    return (nearest[..., 1] - nearest[..., 0])


def slope(height, axis):
    return (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * SIDE_PX / 2


def streaks(rng):
    noise = np.fft.rfft(rng.standard_normal((SIDE_PX, SIDE_PX)), axis=1)
    along = np.fft.rfftfreq(SIDE_PX) * STREAK_LENGTH_PX
    drawn = np.fft.irfft(noise * np.exp(-along ** 2), n=SIDE_PX, axis=1)
    return drawn / np.abs(drawn).max()


def main():
    rng = np.random.default_rng(87)
    height = sum(weight * creases(rng, cells) for cells, weight in CREASE_CELLS)
    channels = [slope(height, 1), slope(height, 0), streaks(rng)]
    levels = [np.clip(c / (3 * c.std()), -1, 1) for c in channels]
    Image.fromarray(np.uint8(np.round(127.5 + 127 * np.stack(levels, -1)))).save(OUT, optimize=True)
    print(OUT, OUT.stat().st_size)


if __name__ == '__main__':
    main()
