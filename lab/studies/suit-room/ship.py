"""The built ship as named triangles, and how far a planned drum or passage stays from it."""
import json
import math

import numpy as np

TOLERANCE_M = 0.002


class Ship:
    def __init__(self, path, low, high, leave_out=()):
        data = np.load(path)
        everything = data['triangles']
        self.names, chunks, owner = [], [], []
        for name, start, end in json.loads(str(data['parts'])):
            if name.startswith(tuple(leave_out)):
                continue
            part = everything[start:end]
            part = part[(part.max(1) >= low).all(1) & (part.min(1) <= high).all(1)]
            if len(part):
                owner.append(np.full(len(part), len(self.names)))
                self.names.append(name)
                chunks.append(part)
        self.triangles, self.owner = np.concatenate(chunks), np.concatenate(owner)

    def nearest(self, distance, ignore=()):
        """The least value of a distance function over the ship's surface, to TOLERANCE_M, and the part it belongs to."""
        ignored = [i for i, name in enumerate(self.names) if name.startswith(tuple(ignore))] if ignore else []
        keep = ~np.isin(self.owner, ignored)
        triangles, owner = self.triangles[keep], self.owner[keep]
        best, part = math.inf, None
        while len(triangles):
            centre = triangles.mean(1)
            reach = np.linalg.norm(triangles - centre[:, None], axis=2).max(1)
            value = distance(centre)
            index = value.argmin()
            if value[index] < best:
                best, part = value[index], self.names[owner[index]]
            open_still = value - reach < best - TOLERANCE_M
            triangles, owner = halved(triangles[open_still]), np.tile(owner[open_still], 2)
        return round(float(best) - TOLERANCE_M, 3), part


def halved(triangles):
    rows = np.arange(len(triangles))
    longest = np.linalg.norm(triangles - np.roll(triangles, -1, axis=1), axis=2).argmax(1)
    a, b, c = (triangles[rows, (longest + k) % 3] for k in range(3))
    middle = (a + b)/2
    return np.concatenate([np.stack([a, middle, c], 1), np.stack([middle, b, c], 1)])


def to_cylinder(points, start, end, radius_m):
    """Signed distance from points to a flat-ended solid cylinder."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    length = np.linalg.norm(end - start)
    axis = (end - start)/length
    along = (points - start) @ axis
    radial = np.linalg.norm(points - start - along[:, None]*axis, axis=1) - radius_m
    axial = np.maximum(-along, along - length)
    return np.hypot(np.maximum(radial, 0), np.maximum(axial, 0)) + np.minimum(np.maximum(radial, axial), 0)


def on_radial(angle_deg, radius_m, x_m):
    return np.array([x_m, radius_m*math.cos(math.radians(angle_deg)), radius_m*math.sin(math.radians(angle_deg))])
