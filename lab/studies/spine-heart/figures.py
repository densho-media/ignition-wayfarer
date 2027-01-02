"""Three pictures of the spine plan over cuts through the built ship.

  python3 lab/studies/spine-heart/figures.py SHIP.npz
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge

import placing
from placing import Ship, on_radial
from plan import AIRLOCK, AIRLOCK_OPENING, FURNITURE, FURNITURE_BOX, FURNITURE_BUILT, GALLERY, LOCK, REFUGE, SHELTER_FRAME, SUIT_ROOM, TRUNK, TRUNK_DOOR

HERE = Path(__file__).resolve().parent
INK, SHIP, NEW, DOOR, STORE, PERSON, UNDRAWN = '#22303c', '#8a8f94', '#5a9e6f', '#b5482f', '#e3c27a', '#3a7ca5', '#a05fa8'
SUIT_LENGTH_M, SUIT_ACROSS_M = 2.093, 0.857


def cut_through(ship, normal, distance, frame):
    """Lines where the ship's surfaces meet a plane, in the two directions of frame."""
    height = ship.triangles @ normal - distance
    crossing = (height.min(1) < 0) & (height.max(1) > 0)
    lines = []
    for corners, h in zip(ship.triangles[crossing], height[crossing]):
        ends = [corners[i] + (corners[j] - corners[i])*h[i]/(h[i] - h[j]) for i, j in ((0, 1), (1, 2), (2, 0)) if h[i]*h[j] < 0]
        if len(ends) == 2:
            lines.append([frame @ ends[0], frame @ ends[1]])
    return lines


def axes_for(width, height, x_range, y_range):
    figure, axes = plt.subplots(figsize=(width, height), dpi=160)
    axes.set_aspect('equal')
    axes.set(xlim=x_range, ylim=y_range)
    axes.spines[['top', 'right']].set_visible(False)
    axes.tick_params(labelsize=8)
    return figure, axes


def save(figure, name):
    figure.tight_layout()
    figure.savefig(HERE/'figures'/f'{name}.png')
    plt.close(figure)


def suit(axes, along, out, tilt_deg=0.0):
    half, way = (SUIT_LENGTH_M - SUIT_ACROSS_M)/2, np.array([math.cos(math.radians(tilt_deg)), math.sin(math.radians(tilt_deg))])
    side = np.array([-way[1], way[0]])*SUIT_ACROSS_M/2
    turn = np.linspace(-math.pi/2, math.pi/2, 20)
    cap = lambda s: [np.array([along, out]) + s*way*half + s*(way*math.cos(t)*SUIT_ACROSS_M/2 + side*math.sin(t)) for t in turn]
    axes.add_patch(Polygon(cap(1) + cap(-1), fc=PERSON, ec=INK, alpha=0.45, lw=0.7, zorder=5))


def band(axes, start, end, radius_m, **style):
    start, end = np.array(start), np.array(end)
    side = np.array([-(end - start)[1], (end - start)[0]])/np.linalg.norm(end - start)*radius_m
    axes.add_patch(Polygon([start + side, end + side, end - side, start - side], **style))


def label(axes, text, at, to=None, colour=INK):
    axes.annotate(text, to or at, at, fontsize=8, color=colour, ha='center', va='center', zorder=9,
                  arrowprops=dict(arrowstyle='-', color=colour, lw=0.7) if to else None, bbox=dict(fc='white', ec='none', alpha=0.85, pad=1))


def second_exit(path):
    azimuth = math.radians(GALLERY['azimuth_deg'])
    out, across = np.array([0, math.cos(azimuth), math.sin(azimuth)]), np.array([0, -math.sin(azimuth), math.cos(azimuth)])
    ship = Ship(path, (72.8, -4.2, -4.2), (85.5, 4.2, 4.2), placing.PEOPLE)
    figure, axes = axes_for(11, 4.9, (72.8, 85.2), (-1.35, 3.95))
    axes.add_collection(LineCollection(cut_through(ship, across, 0.0, np.array([[1, 0, 0], out])), colors=SHIP, lw=0.7, zorder=2))
    door, bend = GALLERY['door_radius_m'], GALLERY['bend_x_m']
    slope = math.tan(math.radians(GALLERY['angle_deg']))
    style = dict(fc=NEW, ec=INK, alpha=0.30, lw=0.9, zorder=3)
    band(axes, (REFUGE['forward_x_m'], door), (LOCK['aft_x_m'], door), LOCK['door_clear_m']/2, **style)
    band(axes, (LOCK['aft_x_m'], door), (LOCK['vestibule_end_x_m'], door), LOCK['clear_m']/2, **style)
    band(axes, (LOCK['vestibule_end_x_m'], door), (bend, door), GALLERY['clear_m']/2, **style)
    band(axes, (bend, door), (GALLERY['meets_trunk_x_m'] + 0.25, TRUNK['skin_radius_m'] - 0.25*slope), GALLERY['clear_m']/2, **style)
    for x in (REFUGE['forward_x_m'] - 0.10, LOCK['forward_x_m']):
        axes.add_patch(Rectangle((x, door - LOCK['leaf_m']/2), 0.10, LOCK['leaf_m'], fc=DOOR, ec=INK, lw=0.7, zorder=6))
    suit(axes, 74.55, door)
    suit(axes, 77.3, door)
    suit(axes, 81.15, 1.55, -GALLERY['angle_deg'])
    suit(axes, 84.0, 0.0)
    label(axes, 'refuge', (74.55, 1.35))
    label(axes, 'lock 1.70 m', (77.3, 3.3))
    label(axes, 'gallery 1.20 m', (81.9, 2.8))
    label(axes, 'crew trunk 1.60 m', (77.4, 0.0))
    label(axes, 'trunk hatch', (80.0, -1.15), (79.1, -0.62))
    label(axes, 'two doors, each pressed shut from its own side', (78.9, 3.75), (78.7, 2.68), DOOR)
    axes.set_title('The second exit, cut along the ship at 120°. Blue: a stiff spacesuit on a frame, 2.09 m long', fontsize=10)
    axes.set_xlabel('m along the ship, bow to the right', fontsize=8)
    axes.set_ylabel('m from the axis', fontsize=8)
    save(figure, 'second_exit')


def refuge_ends():
    figure, both = plt.subplots(1, 2, figsize=(10.4, 5.9), dpi=160)
    for axes, end, title in zip(both, ('aft', 'forward'), ('Aft end: the floor under thrust', 'Forward end: with the lock door')):
        axes.set_aspect('equal')
        axes.set(xlim=(3.15, -3.15), ylim=(-3.15, 3.2), xticks=[], yticks=[])
        axes.spines[:].set_visible(False)
        axes.add_patch(Circle((0, 0), REFUGE['outer_radius_m'] + REFUGE['shell_m'], fc='#cfe0ea', ec=INK, lw=0.8))
        axes.add_patch(Circle((0, 0), REFUGE['outer_radius_m'], fc='white', ec=INK, lw=0.8))
        axes.add_patch(Circle((0, 0), REFUGE['inner_radius_m'], fc='#eceff1', ec=INK, lw=0.8))
        axes.add_patch(Circle((0, 0), TRUNK['clear_radius_m'], fc='white', ec=SHIP, lw=0.8))
        for seat in REFUGE['seats_deg']:
            y, z = on_radial(seat, REFUGE['seat_body_radius_m'], 0)[1:]
            axes.add_patch(Circle((y, z), 0.35, fc=PERSON, ec=INK, alpha=0.35, lw=0.6))
        for name, (where, angle) in (FURNITURE | FURNITURE_BUILT).items():
            if where != end:
                continue
            turn, box = math.radians(angle), FURNITURE_BOX
            outward, side = np.array([math.cos(turn), math.sin(turn)]), np.array([-math.sin(turn), math.cos(turn)])*box['width_m']/2
            corners = [outward*r + s*side for r, s in ((box['inner_radius_m'], 1), (box['outer_radius_m'], 1), (box['outer_radius_m'], -1), (box['inner_radius_m'], -1))]
            axes.add_patch(Polygon(corners, fc=STORE if name in FURNITURE else '#d5d9dc', ec=INK, lw=0.8, zorder=3))
            axes.text(*(outward*1.65), name.split(',')[0].replace(' behind a screen', '').replace(' ', '\n'), fontsize=7, ha='center', va='center', zorder=4)
        if end == 'forward':
            gallery, parked = GALLERY['azimuth_deg'], placing.furniture_gaps()['leaf_parks_at_deg']
            at = lambda angle: on_radial(angle, GALLERY['door_radius_m'], 0)[1:]
            axes.add_patch(Circle(at(gallery), LOCK['door_clear_m']/2, fc=NEW, ec=INK, alpha=0.75, zorder=4))
            axes.add_patch(Circle(at(parked), LOCK['leaf_m']/2, fc='none', ec=DOOR, lw=1.6, ls='--', zorder=5))
            axes.text(*at(gallery), 'lock\n1.20 m', fontsize=8, ha='center', va='center', zorder=6)
            axes.text(*at(parked), 'door,\nopen', fontsize=8, ha='center', va='center', color=DOOR, zorder=6)
        for spoke in SHELTER_FRAME['spokes_deg'] if end == 'aft' else ():
            turn = math.radians(spoke)
            band(axes, (1.1*math.cos(turn), 1.1*math.sin(turn)), (2.89*math.cos(turn), 2.89*math.sin(turn)), SHELTER_FRAME['tube_radius_m'], fc='none', ec=UNDRAWN, lw=1, ls=':', zorder=5)
        axes.add_patch(Wedge((0, 0), REFUGE['inner_radius_m'] + 0.04, -24, 24, width=0.10, fc=DOOR, zorder=6))
        axes.text(0.45, 0, 'trunk\ndoor', fontsize=7, ha='center', va='center', color=DOOR)
        axes.set_title(title, fontsize=10)
    figure.text(0.5, 0.02, 'Seen from the stern, port on the left. Blue: twelve people lying along the ship. Yellow: new. Dotted: booked frame tubes that the model does not show', ha='center', fontsize=8)
    figure.tight_layout(rect=(0, 0.04, 1, 0.97))
    figure.savefig(HERE/'figures'/'refuge_ends.png')
    plt.close(figure)


def forward_way():
    """Seen along the ship's dorsal axis turned to the airlock: x to the right, distance toward the airlock's side up."""
    figure, axes = axes_for(7.6, 5.4, (97.0, 106.0), (-1.4, 5.0))
    turn = math.radians(AIRLOCK['azimuth_deg'])
    flat = lambda p: (p[0], p[1]*math.cos(turn) + p[2]*math.sin(turn))
    axes.add_patch(Rectangle((97.0, -TRUNK['clear_radius_m']), TRUNK['forward_x_m'] - 97.0, 2*TRUNK['clear_radius_m'], fc='#eceff1', ec=INK, lw=0.9))
    axes.add_patch(Rectangle((AIRLOCK['x_m'] - AIRLOCK['clear_radius_m'], AIRLOCK['inner_radius_m']), 2*AIRLOCK['clear_radius_m'], 4.0, fc='#dfe6ea', ec=INK, lw=0.9))
    drum = flat((SUIT_ROOM['aft_x_m'], *SUIT_ROOM['axis_yz_m']))
    axes.add_patch(Rectangle((drum[0], drum[1] - SUIT_ROOM['clear_radius_m']), 2.3, 2*SUIT_ROOM['clear_radius_m'], fc='#dfe6ea', ec=INK, lw=0.9))
    meets = flat(on_radial(AIRLOCK['azimuth_deg'], SUIT_ROOM['lock_passage_radius_m'], AIRLOCK['x_m']))
    band(axes, meets, drum, SUIT_ROOM['lock_passage_clear_m']/2, fc='#dfe6ea', ec=INK, lw=0.9, zorder=2)
    way = [flat(p) for p in SUIT_ROOM['trunk_passage_m']]
    axes.plot(*zip(*way), color=STORE, lw=15, alpha=0.9, solid_joinstyle='round', zorder=3)
    axes.add_patch(Rectangle((AIRLOCK_OPENING['x_m'] - AIRLOCK_OPENING['clear_m']/2, TRUNK['clear_radius_m']), AIRLOCK_OPENING['clear_m'], 0.55, fc=NEW, ec=INK, lw=0.9, zorder=4))
    suit(axes, 98.6, 0.0)
    suit(axes, AIRLOCK['x_m'], 3.7, 90)
    label(axes, 'crew trunk ends here', (102.9, -0.6), (101.46, -0.3))
    label(axes, 'airlock', (100.85, 4.75))
    label(axes, 'suit room', (104.25, drum[1]))
    label(axes, 'widen to 1.10 m', (98.6, 1.9), (100.2, 1.1), NEW)
    label(axes, 'passage round the airlock, 0.75 m:\nonly for people who can bend', (103.7, 0.45), (101.9, 1.3))
    axes.set_title('The forward way today, seen from the side, passages laid flat', fontsize=10)
    axes.set_xlabel('m along the ship, bow to the right', fontsize=8)
    save(figure, 'forward_way')


if __name__ == '__main__':
    second_exit(sys.argv[1])
    refuge_ends()
    forward_way()
