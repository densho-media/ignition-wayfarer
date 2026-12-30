"""Plans and sections of the chosen rooms, drawn from the results.

  python3 lab/studies/suit-room/figures.py SHIP.npz
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Circle, Polygon, Rectangle
from scipy.spatial import ConvexHull

import bodies
import ring_exit
import rooms
import siting
from ship import Ship, halved, on_radial

HERE = Path(__file__).resolve().parent
INK, SUIT, WEARER, HELPER, PASSAGE, SHIP = '#22303c', '#c9d3da', '#d9822b', '#3a7ca5', '#5a9e6f', '#8a8f94'


def outline(points, **style):
    flat = np.asarray(points)[:, :2]
    return Polygon(flat[ConvexHull(flat).vertices], closed=True, **style)


def drawing(width, height):
    figure, axes = plt.subplots(figsize=(width, height), dpi=160)
    axes.set_aspect('equal')
    axes.spines[['top', 'right']].set_visible(False)
    axes.tick_params(labelsize=8)
    return figure, axes


def points_per_metre(axes):
    axes.apply_aspect()
    return axes.get_window_extent().width/axes.figure.dpi*72/np.ptp(axes.get_xlim())


def donning_outlines(axes, yaw, place, angle):
    turn = ring_exit.turn_matrix(yaw)
    for pose in bodies.KEYFRAMES[:-2]:
        for a, b, r in bodies.body_capsules(pose):
            a, b = a @ turn + place, b @ turn + place
            axes.plot([a[0], b[0]], [a[1], b[1]], color=WEARER, alpha=0.18, lw=2*r*points_per_metre(axes), solid_capstyle='round', zorder=2)
    axes.add_patch(outline(bodies.open_module(angle).placed(yaw, place).verts, fc='#8fa3b0', ec=INK, lw=0.8, zorder=3))


def save(figure, name):
    figure.tight_layout()
    figure.savefig(HERE/'figures'/f'{name}.png')
    plt.close(figure)


def drum_plan(result):
    size = result['chosen']['size']
    room = rooms.candidate(rooms.SUITS, 'ring', 6, size['clear_diameter_m']/2, size['stand_twist_deg'])
    suit = rooms.SUITS['instructor']
    row = result['chosen']['clearances']['instructor']['donning'][0]
    figure, axes = drawing(5.6, 5.4)
    axes.set_xlim(-1.6, 1.6)
    axes.set_ylim(-1.55, 1.55)
    axes.add_patch(Circle((0, 0), room.radius_m + 0.05, fc=INK))
    axes.add_patch(Circle((0, 0), room.radius_m, fc='white'))
    axes.add_patch(Circle((0, 0), rooms.PASSAGE_CLEAR_DIAMETER_M/2, fc='none', ec=PASSAGE, ls='--', lw=1.4, zorder=4))
    for yaw, place in room.stands:
        axes.add_patch(outline(suit['chamber'].placed(yaw, place).verts, fc=SUIT, ec=INK, lw=0.8, zorder=1))
    donning_outlines(axes, *room.stands[0], row['module_angle_deg'])
    helper = row['helper']
    axes.add_patch(outline(suit['unsuited'].placed(helper['yaw_deg'], (helper['x_m'], helper['y_m'], 0)).verts, fc=HELPER, ec=INK, alpha=0.6, lw=0.8, zorder=3))
    axes.set_title(f"Six suits in a drum {size['clear_diameter_m']:.2f} m across, seen from the bow", fontsize=10)
    axes.set_xlabel('m · orange: one person climbing into a suit · blue: helper · green: hatch to the lock', fontsize=8)
    save(figure, 'drum_plan')


PIXEL_M = 0.05
VIEW_M = np.array([[97, -6.6, -6.6], [108, 6.6, 6.6]])


def small_triangles(ship, largest_m=0.07):
    done, owners, triangles, owner = [], [], ship.triangles, ship.owner
    while len(triangles):
        in_view = (triangles.max(1) >= VIEW_M[0]).all(1) & (triangles.min(1) <= VIEW_M[1]).all(1)
        triangles, owner = triangles[in_view], owner[in_view]
        fine = np.linalg.norm(triangles - np.roll(triangles, -1, axis=1), axis=2).max(1) <= largest_m
        done.append(triangles[fine])
        owners.append(owner[fine])
        triangles, owner = halved(triangles[~fine]), np.tile(owner[~fine], 2)
    return np.concatenate(done), np.concatenate(owners)


def shade(axes, flat, colour):
    """Every pixel that a part's surface touches."""
    low, high = flat.min(0), flat.max(0)
    bins = np.ceil((high - low)/PIXEL_M).astype(int)
    touched = np.histogram2d(*flat.T, bins=bins, range=list(zip(low, low + bins*PIXEL_M)))[0].T > 0
    axes.imshow(np.where(touched, 1.0, np.nan), origin='lower', extent=(low[0], low[0] + bins[0]*PIXEL_M, low[1], low[1] + bins[1]*PIXEL_M),
                cmap=ListedColormap([colour]), interpolation='nearest')


def collar_side(ship_path, result):
    drum = result['drum']
    ship = Ship(ship_path, *VIEW_M, ('Human_', 'Casing_', 'Ext_'))
    figure, plots = plt.subplots(1, 2, figsize=(11, 5.4), dpi=160, width_ratios=(1.25, 1))
    triangles, owner = small_triangles(ship)
    centres = triangles.mean(1)
    lock = np.isin(owner, [i for i, n in enumerate(ship.names) if n.startswith(siting.LOCK_PARTS)])
    angle = np.radians(drum['angle_deg'])
    outward = centres[:, 1]*np.cos(angle) + centres[:, 2]*np.sin(angle)
    near_side = np.abs(-centres[:, 1]*np.sin(angle) + centres[:, 2]*np.cos(angle)) < 1.35
    side, front = plots
    from_side = np.stack([centres[:, 0], outward], axis=1)
    shade(side, from_side[near_side & ~lock], SHIP)
    shade(side, from_side[near_side & lock], '#b9d3e2')
    radius = drum['clear_radius_m']
    side.add_patch(Rectangle((drum['aft_face_x_m'], drum['from_ship_axis_m'] - radius), drum['clear_height_m'] + 0.1, 2*radius, fc=WEARER, alpha=0.55, ec=INK, zorder=3))
    lifted = lambda p: (p[0], p[1]*np.cos(angle) + p[2]*np.sin(angle))
    hatch = np.array([drum['aft_face_x_m'], *drum['axis_yz_m']])
    junction = on_radial(siting.LOCK_ANGLE_DEG, siting.LOCK_PASSAGE_MEETS_LOCK_AT_RADIUS_M, siting.LOCK_X_M)
    side.plot(*zip(lifted(hatch), lifted(junction)), color=PASSAGE, lw=14, alpha=0.5, solid_capstyle='butt')
    branch = result['passages']['trunk_branch']['points_m']
    side.plot(*zip(*map(lifted, branch)), color=HELPER, lw=9, alpha=0.4, solid_capstyle='butt')
    side.set_xlim(97, 108)
    side.set_ylim(-1.5, 6.6)
    side.set_xlabel('ship x, m (bow to the right)', fontsize=8)
    side.set_title('Side: drum orange, passage to the lock green, to the trunk blue', fontsize=9)
    slab = (centres[:, 0] > drum['aft_face_x_m'] - 0.15) & (centres[:, 0] < drum['forward_face_x_m'] + 0.15)
    shade(front, centres[slab][:, 1:], SHIP)
    front.add_patch(Circle(drum['axis_yz_m'], radius + 0.05, fc=WEARER, alpha=0.55, ec=INK, zorder=3))
    front.set_xlim(-6.6, 6.6)
    front.set_ylim(-6.6, 6.6)
    front.set_xlabel('ship y, m', fontsize=8)
    front.set_title('Section through the drum: every part at its length', fontsize=9)
    for axes in plots:
        axes.set_aspect('equal')
        axes.tick_params(labelsize=8)
        axes.spines[['top', 'right']].set_visible(False)
    save(figure, 'collar')


def ring_plan(result):
    chosen, hatch = result['chosen'], result['recommended_hatch']
    figure, axes = drawing(6.4, 5.4)
    half, end = chosen['width_at_floor_m']/2, chosen['depth_m']/2
    axes.set_xlim(-1.4, 1.4)
    axes.set_ylim(-1.1, 1.1)
    axes.add_patch(Rectangle((-half - 0.05, -end - 0.05), 2*half + 0.1, 2*end + 0.1, fc=INK))
    axes.add_patch(Rectangle((-half, -end), 2*half, 2*end, fc='white'))
    hull = ring_exit.either_suit()
    for stand in chosen['stands']:
        axes.add_patch(outline(hull.placed(stand['yaw_deg'], (stand['x_m'], stand['y_m'], 0)).verts, fc=SUIT, ec=INK, lw=0.8, zorder=1))
    first = chosen['stands'][0]
    donning_outlines(axes, first['yaw_deg'], np.array([first['x_m'], first['y_m'], 0.0]), first['module_angle_deg'])
    axes.add_patch(Circle(hatch['centre_xy_m'], hatch['clear_m']/2, fc='none', ec=PASSAGE, ls='--', lw=1.6, zorder=4))
    axes.set_title(f"Ring exit, next to the spoke's bay: {chosen['width_at_floor_m']:.2f} × {chosen['depth_m']:.2f} m, seen from the roof", fontsize=10)
    axes.set_xlabel('m along the ring, away from the spoke · green: roof hatch', fontsize=8)
    axes.set_ylabel('m along the ship, towards the bow', fontsize=8)
    save(figure, 'ring_exit_plan')


if __name__ == '__main__':
    read = lambda name: json.loads((HERE/'results'/f'{name}.json').read_text())
    drum_plan(read('rooms'))
    collar_side(sys.argv[1], read('siting'))
    ring_plan(read('ring_exit'))
