"""How much room a stiff body keeps on its way through ducts and rooms whose axes lie in one plane (along the ship, out from its axis).

The spaces are filled with 2 cm cells, each cell knows how far the nearest wall is, and a search over place and tilt finds the widest way.
"""
import math

import numpy as np
from scipy import ndimage

CELL_M = 0.02
STEP_M = 0.04
STEP_DEG = 3.0
PASS_M = 0.05


def duct(start, end, radius_m, cut=None):
    """A round duct with flat ends; `cut` is (point, direction): only what lies behind that plane belongs to it (a mitred bend)."""
    return dict(kind='duct', start=np.array(start, float), end=np.array(end, float), radius=radius_m, cut=cut)


def room(low, high, half_width_m):
    return dict(kind='room', low=low, high=high, half=half_width_m)


def bent(points, radius_m):
    """Ducts of one radius along a line of points, mitred at every bend."""
    points = [np.array(p, float) for p in points]
    ways = [(b - a)/np.linalg.norm(b - a) for a, b in zip(points, points[1:])]
    out = []
    for i, way in enumerate(ways):
        start, end, cuts = points[i], points[i + 1], []
        if i:
            start, normal = start - way*radius_m, way + ways[i - 1]
            cuts.append((points[i], -normal/np.linalg.norm(normal)))
        if i + 1 < len(ways):
            end, normal = end + way*radius_m, way + ways[i + 1]
            cuts.append((points[i + 1], normal/np.linalg.norm(normal)))
        out.append(duct(start, end, radius_m, cuts))
    return out


def inside(space, along, out, aside):
    if space['kind'] == 'room':
        return (along > space['low'][0]) & (along < space['high'][0]) & (out > space['low'][1]) & (out < space['high'][1]) & (aside < space['half'])
    axis = space['end'] - space['start']
    length = np.linalg.norm(axis)
    axis = axis/length
    a, b = along - space['start'][0], out - space['start'][1]
    travel = a*axis[0] + b*axis[1]
    held = (travel > 0) & (travel < length) & ((b*axis[0] - a*axis[1])**2 + aside**2 < space['radius']**2)
    for point, normal in space['cut'] or ():
        held &= (along - point[0])*normal[0] + (out - point[1])*normal[1] <= 1e-6
    return held


def wall_distance(spaces, low, high, half_width_m=1.1):
    axes = [np.arange(a + CELL_M/2, b, CELL_M, dtype=np.float32) for a, b in ((low[0], high[0]), (low[1], high[1]), (-half_width_m, half_width_m))]
    grid = list(np.meshgrid(*axes, indexing='ij'))
    grid[2] = np.abs(grid[2])
    free = np.zeros(grid[0].shape, bool)
    for space in spaces:
        free |= inside(space, *grid)
    return (ndimage.distance_transform_edt(free)*CELL_M - CELL_M/2).astype(np.float32)


def capsule(length_m, radius_m):
    half = length_m/2 - radius_m
    return [(t, 0.0, 0.0) for t in np.linspace(-half, half, max(2, math.ceil(2*half/0.12) + 1))], radius_m


def litter(length_m, in_plane_m, across_m):
    return [(t, s*in_plane_m/2, across_m/2) for t in np.linspace(-length_m/2, length_m/2, math.ceil(length_m/0.12) + 1) for s in (-1, 1)], 0.0


BODIES = {
    'suited person': [capsule(1.92, 0.857/2)],
    'suited casualty on a frame': [capsule(2.093, 0.857/2)],
    'person on a stiff litter': [litter(2.00, 0.30, 0.55), litter(2.00, 0.55, 0.30)],
    'person without a suit': [capsule(1.80, 0.25)],
    'rescuer, drawn in': [capsule(1.25, 0.25)],
}


class Way:
    def __init__(self, spaces, low, high, tilts_deg=(-96.0, 96.0)):
        self.low, self.high = low, high
        self.distance = wall_distance(spaces, low, high)
        self.along, self.out = np.arange(low[0], high[0], STEP_M), np.arange(low[1], high[1], STEP_M)
        self.tilts = np.arange(tilts_deg[0], tilts_deg[1] + 0.1, STEP_DEG)

    def margins(self, points, ball):
        X, R = np.meshgrid(self.along, self.out, indexing='ij')
        grid = np.full((*X.shape, len(self.tilts)), 9.0, dtype=np.float32)
        top = np.array(self.distance.shape) - 1
        for k, tilt in enumerate(np.radians(self.tilts)):
            c, s = math.cos(tilt), math.sin(tilt)
            for t, n, w in points:
                i = ((X + t*c - n*s - self.low[0])/CELL_M).astype(int)
                j = ((R + t*s + n*c - self.low[1])/CELL_M).astype(int)
                outside = (i < 0) | (j < 0) | (i > top[0]) | (j > top[1])
                near = self.distance[np.clip(i, 0, top[0]), np.clip(j, 0, top[1]), int(top[2]//2 + w/CELL_M)]
                grid[:, :, k] = np.minimum(grid[:, :, k], np.where(outside, -1.0, near))
        return grid - ball

    def widest(self, body, start, end):
        """Largest margin kept all the way from start to end; poses are (along, out, tilt in degrees)."""
        grid = self.margins(*body)
        cell = lambda pose: tuple(int(np.abs(axis - value).argmin()) for axis, value in zip((self.along, self.out, self.tilts), pose))
        a, b = cell(start), cell(end)
        lowest, highest = -0.5, float(min(grid[a], grid[b]))
        for _ in range(9):
            middle = (lowest + highest)/2
            regions, _ = ndimage.label(grid >= middle, structure=np.ones((3, 3, 3)))
            lowest, highest = (middle, highest) if regions[a] and regions[a] == regions[b] else (lowest, middle)
        return round(lowest, 2)

    def best(self, name, start, end):
        return max(self.widest(body, start, end) for body in BODIES[name])


def verdict(margin_m):
    return 'passes' if margin_m >= PASS_M else 'tight' if margin_m >= 0 else 'does not pass'
