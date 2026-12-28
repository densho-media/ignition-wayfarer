"""The small drawing of each ship part: one idea, two to four numbered steps, as SVG (the side sheet of the Ship page and engineering/parts/).

Side views look at the ship with the bow to the right. Shapes, places and counts of the ship come from the pure geometry modules; people, grains,
light and heat are signs and not to scale. One colour means one thing in every drawing (COLOURS). `drawing(spec, part_id)` returns the SVG, its
description, the steps with the second at which each appears, and whether what it shows is fiction. Movement is CSS (web/part-drawing.css): it
plays once when the holder has the class `play`, and the SVG without that class is the complete still picture.
"""
import math
import sys
from html import escape as esc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
import dust_guns  # noqa: E402
import forward_shield as fsh  # noqa: E402
import front_lances  # noqa: E402
import fuel_storage  # noqa: E402
import habitat_ring  # noqa: E402
import layout  # noqa: E402
import radiator_zones  # noqa: E402
import reconciled  # noqa: E402

WIDTH, HEIGHT = 400, 176
COLOURS = {'heat': '#ff9a62', 'layer': '#8fc3c7', 'dust': '#ffffff', 'hydrogen': '#689af6', 'helium-3': '#c595f1', 'deuterium': '#27c6bf',
           'structure': '#8a96a4', 'dark': '#3a4552', 'shield': '#d9d4cb', 'push': '#9be28f', 'person': '#f2d27a', 'jet': '#d99ac9',
           'radiation': '#ff6b7a', 'field': '#8f9cff', 'light': '#fff0a8', 'cold': '#bfe6ff', 'power': '#a99cf0'}
FICTION = {'S10', 'S14', 'S15', 'S16', 'S18', 'S20'}


def num(value):
    return f'{value:.1f}'.rstrip('0').rstrip('.')


def points(pairs):
    return ' '.join(f'{num(x)},{num(y)}' for x, y in pairs)


def path_of(pairs):
    return 'M' + 'L'.join(f'{num(x)} {num(y)}' for x, y in pairs)


def shape(pairs, fill, extra=''):
    return f'<polygon points="{points(pairs)}" fill="{COLOURS.get(fill, fill)}"{extra}/>'


def rect(x, y, width, height, fill, radius=0, extra=''):
    rounding = f' rx="{num(radius)}"' if radius else ''
    return f'<rect x="{num(x)}" y="{num(y)}" width="{num(width)}" height="{num(height)}"{rounding} fill="{COLOURS.get(fill, fill)}"{extra}/>'


def line(pairs, colour, width=2, extra=''):
    return f'<path d="{path_of(pairs)}" fill="none" stroke="{COLOURS.get(colour, colour)}" stroke-width="{num(width)}"{extra}/>'


def curve(d, colour, width=2, extra=''):
    return f'<path d="{d}" fill="none" stroke="{COLOURS.get(colour, colour)}" stroke-width="{num(width)}"{extra}/>'


def dot(x, y, radius, fill, extra=''):
    return f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(radius)}" fill="{COLOURS.get(fill, fill)}"{extra}/>'


def head(x, y, angle_deg, colour, size=8):
    back = [(-size, -size * 0.6), (0, 0), (-size, size * 0.6)]
    turn = math.radians(angle_deg)
    return shape([(x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn)) for a, b in back], colour)


def arrow(x0, y0, x1, y1, colour, width=2.5, size=8):
    angle = math.atan2(y1 - y0, x1 - x0)
    neck = (x1 - 0.8 * size * math.cos(angle), y1 - 0.8 * size * math.sin(angle))
    return line([(x0, y0), neck], colour, width) + head(x1, y1, math.degrees(angle), colour, size)


def bend(d, x, y, angle_deg, colour, width=2.5, size=8):
    return curve(d, colour, width) + head(x, y, angle_deg, colour, size)


def label(x, y, text, anchor='middle'):
    return f'<text class="pd-name" x="{num(x)}" y="{num(y)}" text-anchor="{anchor}">{esc(text)}</text>'


def badge(number, x, y, at=0.0):
    return shown(f'<g class="pd-n"><circle cx="{num(x)}" cy="{num(y)}" r="10"/><text x="{num(x)}" y="{num(y + 4.3)}">{number}</text></g>', at)


def shown(content, at):
    return f'<g class="pd-show" style="--at:{num(at)}s">{content}</g>' if at else content


def moved(content, dx, dy, at=0.0, lasting=1.2):
    return f'<g class="pd-move" style="--dx:{num(dx)}px;--dy:{num(dy)}px;--at:{num(at)}s;--for:{num(lasting)}s">{content}</g>'


def grown(content, x, y, at, lasting=1.0):
    return f'<g class="pd-grow" style="transform-origin:{num(x)}px {num(y)}px;--at:{num(at)}s;--for:{num(lasting)}s">{content}</g>'


def turned(content, x, y, from_deg, at=0.0, lasting=2.0):
    return f'<g class="pd-turn" style="transform-origin:{num(x)}px {num(y)}px;--deg:{num(from_deg)}deg;--at:{num(at)}s;--for:{num(lasting)}s">{content}</g>'


def flowing(d, colour, width=4, at=0.0, lasting=3.0):
    """A dashed stream that runs along the path, in the direction it is drawn, and then rests as dashes."""
    return shown(f'<path class="pd-flow" style="--at:{num(at)}s;--for:{num(lasting)}s" d="{d}" fill="none" stroke="{COLOURS.get(colour, colour)}" stroke-width="{num(width)}" stroke-dasharray="9 6"/>', at)


def person(x, feet_y, height=22, colour='person'):
    """A standing figure with the feet at (x, feet_y)."""
    k = height / 22
    body = [(-3.4, -16), (3.4, -16), (3.4, -8), (2.4, 0), (0.5, 0), (0, -7), (-0.5, 0), (-2.4, 0), (-3.4, -8)]
    return dot(x, feet_y - 19 * k, 2.7 * k, colour) + shape([(x + a * k, feet_y + b * k) for a, b in body], colour)


class Side:
    """The ship from the side: metres along x (bow +) and z (up +) to drawing units."""

    def __init__(self, spec, scale, bow_x_m, bow_px, axis_px=HEIGHT / 2):
        self.spec, self.k, self.origin, self.axis = spec, scale, bow_px - bow_x_m * scale, axis_px

    def x(self, metres):
        return self.origin + metres * self.k

    def y(self, metres):
        return self.axis - metres * self.k

    def at(self, pairs):
        return [(self.x(x), self.y(z)) for x, z in pairs]

    def box(self, x0, x1, z0, z1, fill, radius=0, extra=''):
        return rect(self.x(x0), self.y(z1), (x1 - x0) * self.k, (z1 - z0) * self.k, fill, radius, extra)


def measures(spec):
    """The ship's own dimensions the drawings use, in metres."""
    front = fsh.stations(spec)
    layers = [{'nose_x': fsh.layer_x(spec, q, 0.0)[1] + front_lances.layer_travel_m(spec, q),
               'rim_x': fsh.layer_x(spec, q, front['shield_r'])[1] + front_lances.layer_travel_m(spec, q)} for q in fsh.disruptor_layers(spec)]
    origins, ring = layout.origins(spec), spec['habitat']
    armour = next(p for p in reconciled.engine_armour(spec) if p['kind'] == 'ARMOUR')
    frame = reconciled.config(spec)['outer_frame']
    foils = radiator_zones.layers(spec)
    return {'front': front, 'layers': layers, 'spine_r': spec['radiators']['root_radius']['value'], 'blade_r': spec['radiators']['outer_radius']['value'],
            'blade_aft_x': origins['RADIATOR_AFT'], 'blade_front_x': origins['RADIATOR_FRONT'], 'cool_front_x': origins['RADIATOR_ZONE_FRONT'],
            'chamfer_m': spec['fiji_crown']['root']['chamfer_axial_m'], 'ring_x': origins['RING_A'], 'ring_r': ring['outer_radius']['value'],
            'floor_r': ring['floor_radius']['value'], 'ring_step_m': habitat_ring.plane_spacing_m(spec),
            'engine_x': armour['x'], 'engine_r': armour['r1'], 'engine_z': abs(armour['centre'][2]),
            'foils': foils, 'beam_r': frame['end_cover_centre_r_m'], 'beam_end_x': frame['bow_end_x_m'],
            'blade_deg': [30.0, 150.0, 270.0], 'tanks': fuel_storage.tanks(spec),
            'stern_x': reconciled.config(spec)['stern_shield']['x_m'], 'stern_r': reconciled.config(spec)['stern_shield']['bands_m'][-1],
            'cover_x': reconciled.rim_cover_x(spec), 'cover_r': reconciled.config(spec)['rim_cover']['bands_m'],
            'lances_z': sorted({round(a['z'], 2) for a in front_lances.axes(spec)}), 'lance_tip_x': front['lance_tip_extended']}


def shield_outline(m):
    front = m['front']
    return [(front['truss_aft'], front['shield_r']), (front['rim_face'], front['shield_r']), (front['face'], front['cone_r']), (front['face'], -front['cone_r']),
            (front['rim_face'], -front['shield_r']), (front['truss_aft'], -front['shield_r'])]


def layer_outline(m, layer):
    front = m['front']
    return [(layer['rim_x'], front['shield_r']), (layer['nose_x'], front['cone_r']), (layer['nose_x'], -front['cone_r']), (layer['rim_x'], -front['shield_r'])]


def front_end(side, m, lances=True, layers=True, shield='shield'):
    out = ''
    if lances:
        out += ''.join(line(side.at([(m['front']['face'], z), (m['lance_tip_x'], z)]), 'structure', 2) for z in m['lances_z'])
    if layers:
        out += ''.join(line(side.at(layer_outline(m, q)), 'layer', 3) for q in m['layers'])
    return out + shape(side.at(shield_outline(m)), shield)


def blades(side, m, hot='#8a4a32', cool='#5b6672'):
    """The three blades as the side view shows them: two overlap above the spine, one hangs below."""
    out = ''
    for direction, reach in sorted({(1 if math.sin(math.radians(a)) > 0 else -1, round(abs(math.sin(math.radians(a))), 3)) for a in m['blade_deg']}):
        root, tip = direction * m['spine_r'] * reach, direction * m['blade_r'] * reach
        out += shape(side.at([(m['blade_aft_x'], root), (m['blade_front_x'], root), (m['blade_front_x'], tip), (m['blade_aft_x'] + m['chamfer_m'], tip)]), hot)
        out += shape(side.at([(m['blade_front_x'] + 2, root), (m['cool_front_x'], root), (m['cool_front_x'], tip), (m['blade_front_x'] + 2, tip)]), cool)
    return out


def engines(side, m, fill='structure'):
    x, r = m['engine_x'], m['engine_r']
    out = ''
    for z in (m['engine_z'], -m['engine_z']):
        out += line(side.at([(x + 28, z), (m['blade_aft_x'] + 8, 0)]), 'dark', max(2, 5 * side.k))
        out += shape(side.at([(x, z + r), (x + 18, z + 0.5 * r), (x + 30, z + 0.4 * r), (x + 30, z - 0.4 * r), (x + 18, z - 0.5 * r), (x, z - r)]), fill)
    return out


def rings(side, m, fill='structure'):
    return ''.join(side.box(m['ring_x'] + i * m['ring_step_m'] - 2, m['ring_x'] + i * m['ring_step_m'] + 2, -m['ring_r'], m['ring_r'], fill, 1) for i in (0, 1))


def tanks(side, m, colour_of):
    """The tanks a viewer beside the ship sees, the far ones first."""
    near = sorted(m['tanks'], key=lambda t: -t['y'])
    return ''.join(side.box(t['x0'], t['x1'], t['z'] - t['a'], t['z'] + t['a'], colour_of(t['species']), 5 * side.k,
                            ' stroke="#000" stroke-width="1"') for t in near)


def beams(side, m, colour='dark', width=2):
    heights = sorted({round(m['beam_r'] * math.sin(math.radians(a)), 2) for a in m['blade_deg']})
    return ''.join(line(side.at([(m['engine_x'] + 24, math.copysign(m['engine_z'], z)), (m['blade_aft_x'] + m['chamfer_m'], z), (m['beam_end_x'], z)]), colour, width) for z in heights)


def ship(side, m, hot='#4a3a34', tank=lambda species: 'dark', ring='structure', engine='structure', shield='shield', beam='dark', layers=False):
    spine = side.box(m['blade_aft_x'], m['front']['spine_end'], -m['spine_r'], m['spine_r'], '#59646f')
    foil = m['foils'][0]
    disc = side.box(foil['x_rim'] - 0.8, foil['x_rim'] + 0.8, -foil['r1'], foil['r1'], '#b9a36a')
    return (engines(side, m, engine) + blades(side, m, hot, '#46505b') + spine + disc + rings(side, m, ring) + tanks(side, m, tank) + beams(side, m, beam)
            + front_end(side, m, lances=layers, layers=layers, shield=shield))


def whole(spec, axis=80, layers=False):
    m = measures(spec)
    left, right = 10, 390
    bow = m['lance_tip_x'] if layers else m['front']['face']
    scale = (right - left) / (bow - m['engine_x'])
    return Side(spec, scale, bow, right, axis), m


def cloud(x, y, reach, half_height, opacity=0.45):
    return shape([(x, y), (x - reach, y - half_height), (x - reach, y + half_height)], 'heat', f' opacity="{opacity}"')


def grain(x, y, tail=46):
    return line([(x + 5, y), (x + tail, y)], 'dust', 1.5, ' stroke-dasharray="5 5" opacity="0.7"') + dot(x, y, 3.5, 'dust')


# ---- one function per part: (drawing, description, steps) ----

def bow_body(side, m):
    return side.box(60, m['front']['truss_aft'], -m['spine_r'], m['spine_r'], '#59646f') + tanks(side, m, lambda _: 'dark') + rings(side, m)


def bow_shield(spec):
    m = measures(spec)
    side = Side(spec, 1.68, m['front']['face'], 262)
    behind = bow_body(side, m) + ''.join(line(side.at(layer_outline(m, q)), 'layer', 2, ' opacity="0.55"') for q in m['layers'])
    nose_x = side.x(m['front']['face'])
    y = side.axis - 10
    spread = shape([(nose_x + 92, y - 14), (nose_x + 92, y + 14), (nose_x, y + 32), (nose_x, y - 32)], 'heat', ' opacity="0.4"')
    hit = line([(nose_x + 1, y - 32), (nose_x + 1, y + 32)], 'heat', 5)
    slope = side.at([(181, 34)])[0]
    glance = moved(arrow(slope[0] + 62, slope[1], slope[0] + 6, slope[1], 'heat', 2, 7), 60, 0, 1.0, 0.8) + shown(arrow(slope[0] + 4, slope[1] - 3, slope[0] - 24, slope[1] - 26, 'heat', 2, 7), 1.8)
    drawing = (behind + front_end(side, m, lances=False, layers=False) + grown(spread, nose_x + 92, y, 0.2, 1.0) + shown(hit, 1.2) + glance
               + badge(1, nose_x + 112, y) + badge(2, side.x(180.5), side.y(0), 1.4) + badge(3, side.x(118), side.y(0), 2.2))
    return drawing, 'Side view: the cloud that is left of a dust grain spreads over the front of the cone, some of it glances off the slope, and the ship behind stays untouched.', [
        ('Cloud', 'all that is left of a grain', 0), ('Cone', 'takes it, the slope turns some aside', 1.4), ('Ship', 'stays safe behind', 2.2)]


def front_layers(spec):
    m = measures(spec)
    side = Side(spec, 1.7, m['front']['face'], 206)
    y = side.axis
    near, far = (side.x(q['nose_x']) for q in m['layers'])
    face = side.x(m['front']['face'])
    wide = grown(cloud(far, y, far - near, 17), far, y, 1.5) + grown(cloud(far, y, far - face, 27, 0.3), far, y, 1.5)
    drawing = (bow_body(side, m) + front_end(side, m) + wide + shown(dot(far, y, 7, '#ffd9a8'), 1.5) + shown(line([(face, y - 27), (face, y + 27)], 'heat', 5), 2.6)
               + moved(grain(far + 10, y, 58), 120, 0, 0, 1.5) + badge(1, far + 84, y) + badge(2, far + 19, y - 24, 1.6) + badge(3, face - 18, y, 2.8))
    return drawing, 'Side view: a dust grain hits the far layer and bursts into a cloud. The cloud spreads out before it reaches the shield.', [
        ('Grain', 'comes in fast', 0), ('Layers', 'burst it into a cloud', 1.6), ('Shield', 'takes it, spread out', 2.8)]


def dust_lances(spec):
    m = measures(spec)
    side = Side(spec, 1.7, m['front']['face'], 160)
    y, tip = side.axis, side.x(m['lance_tip_x'])
    face = side.x(m['front']['face'])
    field = ''.join(curve(f'M{num(face)} {num(y - s * 6)}C{num(face + 20)} {num(y - s * reach)} {num(tip + 6)} {num(y - s * reach)} {num(tip)} {num(y - s * 6)}', 'field', 1.6, ' stroke-dasharray="4 4"')
                    for reach in (62, 88) for s in (1, -1))
    charged = f'M348 {num(y - 24)}C304 {num(y - 24)} 282 {num(y - 34)} 262 {num(y - 72)}'
    straight = moved(line([(face + 6, y + 17), (346, y + 17)], 'dust', 1.5, ' stroke-dasharray="5 5" opacity="0.7"') + dot(face + 4, y + 17, 4, 'dust'), 190, 0, 1.6, 1.4)
    drawing = (bow_body(side, m) + front_end(side, m) + shown(field, 0.2) + shown(curve(charged, 'heat', 2.5) + head(262, y - 72, -120, 'heat'), 1.0) + label(396, y - 32, 'charged', 'end') + straight
               + label(396, y + 21, 'whole', 'end') + badge(1, 206, y - 60, 0.2) + badge(2, 314, y - 46, 1.2) + badge(3, 314, y + 36, 2.6))
    return drawing, 'Side view: a magnetic field surrounds the lances. It bends the path of charged fragments past the shield. A whole grain flies straight on to the shield.', [
        ('Field', 'surrounds the lances', 0.2), ('Charged bits', 'are bent aside', 1.2), ('Whole grains', 'fly straight on', 2.6)]


def dustbreak_guns(spec):
    crown, front = fsh.crown(spec), measures(spec)['front']
    scale = 11.0
    side = Side(spec, scale, front['rim_face'], 74, 84 + 40 * scale)
    r, half = crown['stowed_r'], dust_guns.head_radius_m(spec)
    stroke, door = dust_guns.stroke_m(spec), dust_guns.doors(spec)[0]
    skin_x = lambda radius: fsh.face_x_at(spec, radius)
    low, rim, aft = 33.5, front['shield_r'], front['truss_aft']
    body = shape(side.at([(aft, rim), (skin_x(rim), rim), (skin_x(low), low), (aft, low)]), 'shield')
    bay = shape(side.at([(aft - 1, door['r1']), (skin_x(door['r1']) + 0.2, door['r1']), (skin_x(door['r0']) + 0.2, door['r0']), (aft - 1, door['r0'])]), '#10161e')
    lid = lambda drop: line(side.at([(skin_x(radius - drop) + 0.35, radius - drop) for radius in (door['r1'], door['r0'])]), 'layer', 5)
    layers = ''
    for x in (232, 296):
        for outer, inner in ((46, door['r1']), (door['r0'], low)):
            layers += line([(x + (skin_x(radius) - skin_x(r)) * scale, side.y(radius)) for radius in (outer, inner)], 'layer', 3)
    muzzle = dust_guns.muzzle_x_stowed(spec) + stroke
    gun = side.box(muzzle - stroke - 2.5, muzzle - 0.8, r - 0.45, r + 0.45, 'structure') + side.box(muzzle - 0.8, muzzle, r - half, r + half, '#c9d2dc', 3)
    muzzle_px, y = side.x(muzzle), side.y(r)
    beam = shape([(muzzle_px, y - 0.8 * half * scale), (muzzle_px, y + 0.8 * half * scale), (358, y + 2), (358, y - 2)], 'light', ' opacity="0.55"')
    vapour = ''.join(dot(362 + 11 * math.cos(a), y + 11 * math.sin(a), 2, 'heat') for a in (0.3, 1.4, 2.4, 3.6, 4.7, 5.6))
    slide = door['r1'] - door['r0']
    drawing = (body + bay + layers + moved(lid(slide), -(skin_x(door['r1'] - slide) - skin_x(door['r1'])) * scale, -slide * scale, 0.1, 0.8) + moved(gun, -stroke * scale, 0, 0.9, 1.0)
               + shown(beam, 2.0) + dot(362, y, 3.5, 'dust') + shown(vapour, 2.2) + label(82, 171, 'edge of the Bow Shield', 'start') + label(284, 171, 'front layers')
               + badge(1, side.x(skin_x(39.4)) + 20, side.y(39.6), 0.3) + badge(2, muzzle_px + 2, side.y(r + half) - 14, 1.6) + badge(3, 362, y - 28, 2.2))
    return drawing, 'Cut through the edge of the shield: a door has slid aside, a light gun has moved out, and its light turns a small grain far ahead to vapour.', [
        ('Door', 'slides open', 0.3), ('Gun', 'moves out', 1.6), ('Light', 'turns the grain to vapour', 2.2)]


def telescopes(spec):
    m, turret = measures(spec), reconciled.turrets(spec)[0]
    hinge_r = math.hypot(*turret['hinge'][1:])
    head_r = math.hypot(*turret['head'][0][1:])
    radius, scale = turret['head'][2], 7.0
    side = Side(spec, scale, m['front']['rim_face'], 186, 104 + 42 * scale)
    hinge_x = turret['hinge'][0]
    tube = lambda flip: side.box(min(turret['head'][0][0], turret['head'][1][0]), max(turret['head'][0][0], turret['head'][1][0]), head_r - radius, head_r + radius, '#c9d2dc', 3) + side.box(
        turret['window'][1][0] - 0.3, turret['window'][0][0], head_r - radius, head_r + radius, 'light')
    arm = side.box(hinge_x - 0.4, hinge_x + 0.4, head_r, hinge_r, 'structure')
    px, py = side.x(hinge_x), side.y(hinge_r)
    stowed = f'<g opacity="0.4">{tube(False)}{arm}</g>'
    deployed = turned(f'<g transform="rotate(180 {num(px)} {num(py)})">{tube(True)}{arm}</g>', px, py, -180, 0.5, 1.6)
    out_y = side.y(2 * hinge_r - head_r)
    front = m['front']
    shield = shape(side.at([(front['truss_aft'], 45), (front['rim_face'], 45), (fsh.face_x_at(spec, 33), 33), (front['truss_aft'], 33)]), 'shield')
    pylon = side.box(turret['pylon'][0][0], turret['pylon'][1][0], hinge_r - 0.45, hinge_r + 0.45, 'structure')
    view = shape([(px + 16, out_y - 5), (px + 16, out_y + 5), (398, out_y + 22), (398, out_y - 14)], 'light', ' opacity="0.28"')
    swing = bend(f'M{num(px - 26)} {num(side.y(head_r) - 2)}A46 46 0 0 1 {num(px - 26)} {num(out_y + 4)}', px - 24, out_y + 2, -35, 'light', 1.6, 7)
    dust = ''.join(dot(x, out_y + dy, 2.2, 'dust') for x, dy in ((330, -4), (352, 9), (374, 2), (386, 14)))
    drawing = (shield + pylon + stowed + shown(swing, 0.5) + deployed + dot(px, py, 4, '#e6edf5') + shown(view, 2.2) + dust + label(242, 160, 'edge of the Bow Shield', 'start')
               + badge(1, px - 46, side.y(head_r) + 6) + badge(2, px - 62, py, 0.9) + badge(3, 262, out_y - 18, 2.3))
    return drawing, 'Side view of the shield rim: an arm swings a telescope from its place behind the rim outwards, and the telescope looks ahead past the shield.', [
        ('Parked', 'behind the rim', 0), ('Arm', 'swings out', 0.9), ('Telescope', 'looks far ahead', 2.3)]


def braking_shields(spec):
    m = measures(spec)
    scale = 0.27
    colour = 'light'

    def small(x, y, turn):
        side = Side(spec, scale, 0, 0, 0)
        body = ship(side, m, hot='#6a4a3c', tank=lambda _: 'structure', shield=colour if turn == 180 else 'shield')
        stern = side.box(m['stern_x'] - 4, m['stern_x'] + 4, -m['stern_r'], m['stern_r'], colour)
        return f'<g transform="translate({x} {y}) rotate({turn})">{body}{stern if turn == 180 else ""}</g>'

    dust = ''.join(dot(x, y, 1.8, 'dust') for x, y in ((384, 30), (352, 44), (390, 56), (336, 22), (384, 106), (366, 114), (320, 62), (346, 84), (392, 88), (304, 36)))
    streaks = ''.join(line([(x, y), (x + 14, y)], 'dust', 1, ' opacity="0.5"') for x, y in ((352, 44), (346, 84), (304, 36), (366, 114)))
    turn = bend('M188 16C222 26 230 60 222 92', 221, 95, 104, 'cold', 2, 8)
    jet = shape([(341, 138), (392, 124), (392, 152)], 'jet', ' opacity="0.5"')
    drawing = (small(68, 34, 0) + shown(small(178, 78, 90), 0.9) + shown(turn, 0.9) + shown(small(284, 138, 180), 1.9) + shown(jet, 2.3) + dust + streaks
               + label(68, 68, 'bow first') + label(284, 172, 'stern first') + badge(1, 140, 34) + badge(2, 246, 60, 0.9) + badge(3, 218, 138, 2.0))
    return drawing, 'The ship flies bow first into the dust, turns round, and brakes with its stern in front. Now the Stern Shield meets the dust.', [
        ('Coast', 'the bow meets the dust', 0), ('Turn', 'the ship turns round', 0.9), ('Brake', 'the stern shields meet it', 2.0)]


def scouts(spec):
    m = measures(spec)
    side = Side(spec, 0.95, m['front']['face'], 60)
    y = 74
    rim = side.at([(m['front']['truss_aft'], 39)])[0]
    bus = rect(292, y - 7, 24, 14, '#c9d2dc', 3) + ''.join(shape([(312, y + s * 7), (322, y + s * 30), (330, y + s * 28), (318, y + s * 5)], '#e0b45c') for s in (1, -1)) + dot(290, y, 5, 'structure')
    laser = line([(284, y), (rim[0] + 12, rim[1] + 4)], 'radiation', 2, ' stroke-dasharray="10 4"')
    gap = line([(170, 26), (162, 60), (174, 90), (164, 124)], '#000', 9) + ''.join(line([(170 + dx, 26), (162 + dx, 60), (174 + dx, 90), (164 + dx, 124)], 'dark', 1.5) for dx in (-5, 5))
    dust = ''.join(dot(x, dy, 2, 'dust') for x, dy in ((346, 40), (362, 66), (380, 52), (352, 96), (374, 110), (388, 84), (340, 124)))
    drawing = (front_end(side, m) + dust + shown(laser, 2.2) + gap + moved(bus, -200, -12, 0, 1.6) + label(168, 146, 'far ahead of the ship') + badge(1, 304, y - 42)
               + badge(2, 366, 134, 1.6) + badge(3, 218, 38, 2.3))
    return drawing, 'A small probe flies far ahead of the ship, meets the dust first, and reports what it measures by laser.', [
        ('Scout', 'flies far ahead', 0), ('Dust', 'is measured there', 1.6), ('Laser', 'reports to the ship', 2.3)]


def radiators(spec):
    side, m = whole(spec)
    side = Side(spec, 1.45, m['engine_x'], 14, 74)
    clip_front = m['cool_front_x']
    foil = m['foils'][0]
    hot_x0, hot_x1 = side.x(m['blade_aft_x'] + m['chamfer_m']), side.x(m['blade_front_x'])
    top, low = side.y(m['blade_r'] / 2), side.y(-m['blade_r'])
    glow = shown(blades(side, m, 'heat', '#5b6672'), 1.4)
    rays = ''.join(arrow(x, top - 5, x + 4, top - 30, 'light', 2, 7) + arrow(x, low + 5, x + 4, low + 30, 'light', 2, 7) for x in range(int(hot_x0) + 14, int(hot_x1) - 6, 34))
    pipe = path_of([(side.x(m['engine_x'] + 26), side.y(m['engine_z'])), (side.x(m['blade_aft_x'] + 6), side.y(0)), (hot_x1 - 6, side.y(0))])
    spine = side.box(m['blade_aft_x'], clip_front, -m['spine_r'], m['spine_r'], '#59646f')
    drawing = (engines(side, m) + blades(side, m) + glow + spine + side.box(foil['x_rim'] - 0.8, foil['x_rim'] + 0.8, -foil['r1'], foil['r1'], '#b9a36a') + rings(side, m)
               + flowing(pipe, 'heat', 5, 0.4, 3.0) + shown(rays, 2.2) + badge(1, side.x(m['engine_x'] + 18), side.y(m['engine_z']))
               + badge(2, side.x(-134), side.y(0), 0.6) + badge(3, side.x(-60), side.y(-22), 1.6) + badge(4, side.x(-96), 24, 2.4))
    return drawing, 'Side view of the stern: heat flows from the engines along the ship into the radiator blades. The blades glow, and the light carries the heat away.', [
        ('Engine', 'gets hot', 0), ('Hot loop', 'carries the heat', 0.6), ('Blades', 'glow', 1.6), ('Light', 'takes it away', 2.4)]


def heat_shield(spec):
    m = measures(spec)
    foils = m['foils']
    colours = ('#c9d2dc', '#c9d2dc', '#e0b45c')
    scale = 1.8
    y0 = 82
    places = [168, 188, 208]
    edges = [foil['r1'] * scale for foil in foils]
    drawing = shape([(0, y0 - 56), (146, y0 - 56), (146, y0 + 56), (0, y0 + 56)], 'heat', ' opacity="0.75"')
    drawing += rect(0, y0 - 12, 400, 24, '#59646f')
    drawing += ''.join(rect(x, y0 - edge, 5, 2 * edge, colour, 1) for x, edge, colour in zip(places, edges, colours))
    drawing += rect(246, y0 - 54, 62, 108, '#46505b') + rect(246, y0 - 12, 62, 24, '#59646f')
    drawing += rect(338, y0 - 54, 42, 108, 'dark', 3) + rect(338, y0 - 58, 42, 6, 'structure', 2) + rect(338, y0 + 52, 42, 6, 'structure', 2) + rect(338, y0 - 12, 42, 24, '#59646f') + person(359, y0 + 52, 28)
    out = ''.join(arrow(150, y0 + dy, 166, y0 + dy, 'light', 2.5, 7) for dy in (-42, 30))
    back = ''.join(bend(f'M164 {num(y0 + dy)}C150 {num(y0 + dy + 4)} 134 {num(y0 + dy + 8)} 112 {num(y0 + dy + 8)}', 108, y0 + dy + 8, 180, 'light', 3, 8) for dy in (-40, 32))
    left_over = arrow(194, y0 - 34, 206, y0 - 34, 'heat', 1.5, 5) + arrow(216, y0 - 34, 238, y0 - 34, 'heat', 1, 5)
    drawing += moved(out, -40, 0, 0.2, 0.9) + shown(back, 1.1) + shown(left_over, 1.7)
    drawing += label(277, 160, 'cool radiators') + label(359, 160, 'crew') + label(68, 160, 'hot radiators')
    drawing += badge(1, 46, y0 - 34) + badge(2, 188, y0 + 40, 1.2) + badge(3, 277, y0 - 34, 2.0)
    return drawing, 'Side view: the hot radiators glow at three thin foils. The foils send almost all of the glow back, so the crew side stays cool.', [
        ('Hot blades', 'glow at the foils', 0), ('Three foils', 'send the glow back', 1.2), ('Crew side', 'stays cool', 2.0)]


def fusion_drive(spec):
    y = 82
    wall = lambda s: curve(f'M96 {y + s * 58}C150 {y + s * 50} 176 {y + s * 32} 214 {y + s * 30}L276 {y + s * 30}', 'structure', 7)
    coils = ''.join(rect(x - 6, y + s * r - 8, 12, 16, '#c9824a', 3) for x, r in ((112, 66), (146, 58), (182, 46), (226, 42), (262, 42)) for s in (1, -1))
    field = ''.join(curve(f'M270 {y + s * 12}C214 {y + s * 12} 176 {y + s * 16} 104 {y + s * 42}', 'field', 1.6, ' stroke-dasharray="4 4"') for s in (1, -1))
    burn = f'<ellipse cx="238" cy="{y}" rx="30" ry="11" fill="{COLOURS["light"]}"/><ellipse cx="238" cy="{y}" rx="17" ry="5" fill="#fff"/>'
    jet = shape([(212, y - 8), (212, y + 8), (6, y + 34), (6, y - 34)], 'jet', ' opacity="0.55"')
    fuel = flowing(f'M392 {y - 10}L272 {y - 5}', 'helium-3', 4, 0.1, 2.4) + flowing(f'M392 {y + 10}L272 {y + 5}', 'deuterium', 4, 0.1, 2.4)
    push = shown(arrow(286, y + 66, 352, y + 66, 'push', 5, 13), 2.8) + shown(label(280, y + 71, 'push', 'end'), 2.8)
    drawing = (grown(jet, 212, y, 1.9, 0.8) + wall(1) + wall(-1) + coils + shown(field, 1.4) + fuel + grown(burn, 238, y, 1.0, 0.5)
               + label(392, y - 20, 'helium-3', 'end') + label(392, y + 30, 'deuterium', 'end') + badge(1, 316, y) + badge(2, 238, y - 24, 1.1) + badge(3, 146, y - 32, 1.5) + badge(4, 44, y, 2.4))
    return drawing, 'One of the four engines cut open: fuel flows in, fusion burns in the middle, magnets aim the hot gas, and the jet to the left pushes the ship to the right.', [
        ('Fuel', 'flows in', 0), ('Fusion', 'burns', 1.1), ('Magnets', 'aim the hot gas', 1.5), ('Jet', 'pushes the ship', 2.4)]


def hydrogen_tanks(spec):
    side, m = whole(spec)
    colour = lambda species: 'hydrogen' if species == 'hydrogen' else 'dark'
    z = m['engine_z']
    side = Side(spec, side.k * 0.92, m['front']['face'], 390, 80)
    aft = side.x(m['engine_x'])
    pipe = lambda s: path_of([(side.x(74), side.y(0)), (side.x(m['blade_aft_x'] + 8), side.y(0)), (side.x(m['engine_x'] + 24), side.y(s * z))])
    jets = ''.join(shape([(aft, side.y(s * z) - 6), (aft, side.y(s * z) + 6), (0, side.y(s * z) + 14), (0, side.y(s * z) - 14)], 'jet', ' opacity="0.7"') for s in (1, -1))
    warm = ''.join(dot(side.x(m['engine_x'] + 16), side.y(s * z), 5, 'light') for s in (1, -1))
    drawing = (ship(side, m, tank=colour) + flowing(pipe(1), 'hydrogen', 4, 0.4, 3.0) + flowing(pipe(-1), 'hydrogen', 4, 0.4, 3.0) + shown(warm, 1.8) + shown(jets, 2.4)
               + badge(1, side.x(122), side.y(-11)) + badge(2, side.x(-40), side.y(0), 0.6) + badge(3, side.x(m['engine_x'] + 38), side.y(z) - 20, 1.8) + badge(4, 14, side.y(0), 2.5))
    return drawing, 'Side view of the ship: hydrogen flows from the tanks in front along the ship to the engines, gets hot there and leaves as a jet.', [
        ('Tanks', 'hold the hydrogen', 0), ('Long pipe', 'takes it to the stern', 0.6), ('Engines', 'heat it', 1.8), ('Jet', 'pushes the ship', 2.5)]


def cryostats(spec):
    y = 78
    outer, inner = rect(150, y - 46, 236, 92, '#e0b45c', 44), rect(158, y - 38, 220, 76, '#10161e', 37)
    fuel = rect(168, y - 28, 200, 56, 'helium-3', 28, ' opacity="0.9"')
    warm = lambda x, s: arrow(x, y + s * 82, x, y + s * 52, 'heat', 2.5, 8)
    bounced = lambda x, s: bend(f'M{x} {y + s * 52}C{x + 4} {y + s * 58} {x + 12} {y + s * 64} {x + 22} {y + s * 66}', x + 25, y + s * 67, s * 12, 'heat', 2, 7)
    heat = ''.join(moved(warm(x, 1), 0, 14, 0.4, 0.9) for x in (190, 262, 330)) + ''.join(shown(bounced(x, 1), 1.3) for x in (190, 262, 330))
    pipe = flowing(f'M152 {y}L62 {y}', 'helium-3', 5, 2.0, 2.4)
    drawing = (outer + inner + fuel + heat + pipe + rect(100, y - 9, 12, 18, 'structure', 2) + dot(40, y, 20, 'dark') + shown(dot(40, y, 10, 'light'), 2.6)
               + label(40, y + 38, 'engine') + badge(1, 268, y) + badge(2, 226, y + 47, 1.3) + badge(3, 82, y - 20, 2.2))
    return drawing, 'A tank cut open: the fuel in the middle is close to absolute zero, a wrapping of foil turns the warmth from outside away, and a pipe takes fuel to the engine when it is needed.', [
        ('Cold fuel', 'near absolute zero', 0), ('Foil', 'keeps warmth out', 1.3), ('Valve', 'lets fuel to the engine', 2.2)]


def refrigeration(spec):
    y = 118
    tank = rect(272, y - 44, 170, 88, '#e0b45c', 42) + rect(280, y - 36, 170, 72, '#10161e', 34) + rect(288, y - 28, 170, 56, 'hydrogen', 26, ' opacity="0.9"')
    leak = moved(arrow(352, 40, 352, y - 30, 'heat', 2, 7), 0, -20, 0.1, 0.9)
    cooler = rect(186, 40, 46, 40, '#c9d2dc', 4) + f'<g stroke="#46505b" stroke-width="2" fill="none"><circle cx="209" cy="60" r="12"/><path d="M209 48V72M197 60H221"/></g>'
    lift = curve(f'M292 {y - 14}C264 {y - 14} 262 60 234 60', 'heat', 3.5) + head(231, 60, 180, 'heat', 9)
    reject = arrow(184, 60, 112, 60, 'heat', 5, 12)
    panel = shape([(38, 22), (104, 22), (104, 92), (38, 92)], '#5b6672') + ''.join(line([(38, py), (104, py)], '#46505b', 1.5) for py in (40, 57, 74))
    rays = ''.join(arrow(34, py, 12, py, 'light', 2, 7) for py in (32, 57, 82))
    pipe = flowing(f'M286 {y + 14}L8 {y + 14}', 'hydrogen', 5, 1.9, 2.6)
    pump = dot(178, y + 14, 15, 'structure') + shape([(171, y + 14), (185, y + 6), (185, y + 22)], '#fff')
    drawing = (tank + leak + panel + cooler + shown(lift, 0.9) + shown(reject, 1.2) + shown(rays, 1.7) + pipe + pump + label(71, 110, 'cool radiator') + label(20, y + 40, 'to the engines', 'start')
               + badge(1, 376, 52) + badge(2, 209, 26, 1.0) + badge(3, 210, y + 30, 2.1))
    return drawing, 'A little warmth creeps into a cold tank. A cooler lifts it out and sends it to a cool radiator. A pump moves the fuel to the engines.', [
        ('Warmth', 'creeps into the tank', 0), ('Cooler', 'lifts it out again', 1.0), ('Pump', 'moves the fuel', 2.1)]


def power(spec):
    y = 76
    battery = rect(150, y - 34, 84, 68, '#10161e', 6, f' stroke="{COLOURS["power"]}" stroke-width="4"') + ''.join(rect(160 + 17 * i, y - 24, 12, 48, 'power', 2) for i in range(4))
    house = rect(306, y - 52, 84, 104, 'dark', 8) + person(348, y + 40, 40) + rect(322, y - 44, 52, 6, 'light', 3)
    engine = lambda fill: shape([(20, y - 34), (56, y - 16), (92, y - 14), (92, y + 14), (56, y + 16), (20, y + 34)], fill)
    pulse = flowing(f'M148 {y}L96 {y}', 'light', 5, 2.0, 1.6)
    feed = flowing(f'M236 {y}L302 {y}', 'power', 5, 0.7, 2.4)
    lit = shown(dot(70, y, 8, 'light') + shape([(20, y - 26), (20, y + 26), (0, y + 32), (0, y - 32)], 'jet', ' opacity="0.7"'), 2.7)
    drawing = (engine('structure') + battery + house + feed + pulse + lit + label(56, y + 58, 'engines') + label(192, y + 58, 'battery') + label(348, y + 74, 'crew, air, light')
               + badge(1, 192, y - 50) + badge(2, 270, y - 20, 0.8) + badge(3, 122, y - 22, 2.1))
    return drawing, 'With the engines off, a battery feeds light and air for the crew. Then it gives the push of power that starts the engines again.', [
        ('Battery', 'full when the engines stop', 0), ('Crew', 'keep light and air', 0.8), ('Restart', 'lights the engines again', 2.1)]


def spine(spec):
    side, m = whole(spec, 78)
    aft = side.x(m['engine_x'])
    z = m['engine_z']
    beam = side.box(m['blade_aft_x'], m['front']['spine_end'], -m['spine_r'], m['spine_r'], 'push', 0, ' opacity="0.55"')
    marks = ''.join(head(side.x(x), side.y(0), 0, '#fff', 9) for x in range(-130, 170, 36))
    pushes = ''.join(arrow(side.x(m['engine_x'] + 14), side.y(s * z), side.x(m['blade_aft_x'] + 12), side.y(s * 5), 'push', 4, 10) for s in (1, -1))
    drawing = (ship(side, m) + shown(pushes, 0.3) + shown(beam, 0.9) + moved(shown(marks, 0.9), -36 * side.k * 2, 0, 0.9, 1.4) + label(side.x(16), 150, 'main beam (the outer beams carry the rest)')
               + badge(1, aft + 9, side.y(0), 0.0) + badge(2, side.x(-68), side.y(-26), 1.0) + badge(3, side.x(140), side.y(-40) + 8, 2.0))
    return drawing, 'Side view of the ship: the push of the engines enters the main beam at the stern and runs forward through the whole ship.', [
        ('Engines', 'push from behind', 0), ('Main beam', 'carries the push', 1.0), ('Ship', 'is moved as one', 2.0)]


def outer_beams(spec):
    side, m = whole(spec, 78)
    aft = side.x(m['engine_x'])
    heights = sorted({round(m['beam_r'] * math.sin(math.radians(a)), 2) for a in m['blade_deg']})
    marks = ''.join(head(side.x(x), side.y(z), 0, '#fff', 8) for z in heights for x in range(-120, 165, 40))
    end_x = side.x(m['front']['rim_face'])
    drawing = (ship(side, m) + shown(beams(side, m, 'push', 5), 0.6) + moved(shown(marks, 0.6), -40 * side.k * 2, 0, 0.6, 1.6)
               + ''.join(shown(dot(end_x - 4, side.y(z), 5, 'push'), 2.0) for z in heights) + label(side.x(-20), 34, 'two beams, one behind the other') + label(side.x(-20), 146, 'third beam')
               + badge(1, aft + 9, side.y(0)) + badge(2, side.x(-128), side.y(heights[0]) + 15, 0.8) + badge(3, side.x(150), side.y(heights[-1]) - 26, 2.0))
    return drawing, 'Side view of the ship: three beams carry part of the push along the outer edge of the radiators, past the rings and tanks, to the Bow Shield.', [
        ('Engines', 'push from behind', 0), ('Outer beams', 'carry almost half', 0.8), ('Bow Shield', 'is held from the edge', 2.0)]


def ring_front(m, cx, cy, scale, turn_deg, colour='structure'):
    """A habitat ring seen along the ship: rim, floor, six spokes and people with their heads to the middle."""
    outer, floor = m['ring_r'] * scale, m['floor_r'] * scale
    spokes = ''.join(rect(cx - 2, cy - floor, 4, 2 * floor, 'dark', 0, f' transform="rotate({a} {num(cx)} {num(cy)})"') for a in (0, 60, 120))
    crew = ''.join(f'<g transform="rotate({a} {num(cx)} {num(cy)})">{person(cx, cy + floor - 1, 15)}</g>' for a in (0, 120, 240))
    rim = f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num((outer + floor) / 2)}" fill="none" stroke="{COLOURS[colour]}" stroke-width="{num(outer - floor + 2)}"/>'
    return turned(spokes + rim + dot(cx, cy, 11, '#59646f') + crew, cx, cy, -turn_deg, 0.1, 3.0)


def habitat_rings(spec):
    m = measures(spec)
    cy, scale = 84, 2.2
    left, right, r = 88, 312, m['ring_r'] * scale
    turn = lambda cx, s: bend(f'M{num(cx - s * 44)} {num(cy - r + 2)}A{num(r + 10)} {num(r + 10)} 0 0 {1 if s > 0 else 0} {num(cx + s * 44)} {num(cy - r + 2)}', cx + s * 46, cy - r + 4, 35 if s > 0 else 145, 'cold', 2.5, 9)
    push = arrow(left + 16, cy + m['floor_r'] * scale - 2, left + 16, cy + 26, 'push', 4, 10)
    drawing = (ring_front(m, left, cy, scale, 120) + ring_front(m, right, cy, scale, -120) + turn(left, 1) + turn(right, -1) + shown(push, 1.6)
               + shown(label(200, cy + 4, 'turns cancel') + line([(160, cy + 12), (240, cy + 12)], 'cold', 1.5), 2.6)
               + badge(1, left, cy) + badge(2, left + 34, cy + 36, 1.7) + badge(3, right, cy, 2.6))
    return drawing, 'Both rings seen along the ship: each turns, so its floor pushes up on the feet of the crew. The rings turn in opposite directions, so the ship does not start to spin.', [
        ('Ring', 'turns', 0), ('Floor', 'pushes up on the feet', 1.7), ('Second ring', 'turns the other way', 2.6)]


def refuge(spec):
    y = 116
    ring = rect(72, 12, 34, 40, 'dark', 5) + rect(72, 12, 34, 6, 'structure', 2)
    spoke = rect(82, 52, 14, 52, 'dark')
    trunk = rect(40, y - 12, 320, 24, 'dark', 4)
    water = rect(214, y - 52, 110, 104, 'hydrogen', 16, ' opacity="0.85"')
    room = rect(228, y - 38, 82, 76, '#10161e', 6) + rect(210, y - 9, 24, 18, 'dark')
    storm = ''.join(moved(arrow(396, py, 334, py, 'radiation', 2, 7), 40, 0, 0.2, 0.9) for py in (78, 100, 122, 144)) + ''.join(arrow(x, 6, x - 6, 50, 'radiation', 2, 7) for x in (256, 292))
    route = curve(f'M89 44L89 {y}L222 {y}', 'person', 3, ' stroke-dasharray="6 5"') + head(230, y, 0, 'person', 9)
    crowd = ''.join(person(244 + 12.5 * i, y + dy, 24) for dy in (-6, 32) for i in range(6)) if spec['crew']['rated_occupancy']['value'] == 12 else ''
    drawing = (ring + spoke + trunk + storm + water + room + shown(route, 1.0) + shown(crowd, 1.8) + label(112, 28, 'ring', 'start') + label(130, y + 28, 'middle of the ship')
               + badge(1, 372, 58) + badge(2, 89, 78, 1.1) + badge(3, 330, y + 46, 1.9))
    return drawing, 'In a radiation storm the crew leave the turning rings, float along the middle of the ship and gather in a small room behind a wall of water.', [
        ('Storm', 'radiation arrives', 0), ('Crew', 'leave the rings', 1.1), ('Water wall', 'shields all twelve', 1.9)]


def attitude(spec):
    m = measures(spec)
    side = Side(spec, 0.7, 0, 206, 100)
    antenna_x = side.x(spec['exterior_hardware']['beam_comms_x_m'])
    body, wheels_x = ship(side, m), side.x(-31)
    wheel = lambda x: f'<circle cx="{num(x)}" cy="{num(side.axis)}" r="9" fill="#10161e" stroke="{COLOURS["power"]}" stroke-width="3"/>' + line([(x - 5, side.axis), (x + 5, side.axis)], 'power', 2) + line([(x, side.axis - 5), (x, side.axis + 5)], 'power', 2)
    bow, stern = side.x(m['front']['truss_aft']), side.x(spec['exterior_hardware']['beam_rcs_x_m'])
    jets = shape([(bow, side.y(45) - 1), (bow - 6, side.y(45) - 20), (bow + 6, side.y(45) - 20)], 'light') + shape([(stern, side.y(-24)), (stern - 6, side.y(-24) + 19), (stern + 6, side.y(-24) + 19)], 'light')
    swing = bend(f'M{num(bow + 24)} 74C{num(bow + 32)} 92 {num(bow + 32)} 104 {num(bow + 25)} 122', bow + 23, 126, 112, 'cold', 2.5, 9) + bend(f'M{num(stern - 34)} 118C{num(stern - 42)} 100 {num(stern - 42)} 88 {num(stern - 35)} 70', stern - 33, 66, -68, 'cold', 2.5, 9)
    dish = curve(f'M{num(antenna_x - 9)} 60A11 11 0 0 1 {num(antenna_x + 8)} 56', '#e6edf5', 4) + line([(antenna_x, 62), (antenna_x + 2, 80)], 'structure', 2)
    beam = line([(antenna_x - 3, 52), (30, 16)], 'light', 2, ' stroke-dasharray="8 5"')
    drawing = (body + wheel(wheels_x - 11) + wheel(wheels_x + 11) + shown(jets, 1.2) + shown(swing, 1.5) + dish + shown(beam, 2.2) + dot(22, 13, 7, '#6f9fd0') + label(34, 14, 'home', 'start')
               + badge(1, wheels_x, 72) + badge(2, bow - 22, side.y(45) - 10, 1.3) + badge(3, antenna_x + 24, 46, 2.3))
    return drawing, 'Side view of the ship: spinning wheels inside turn it a little, thrusters at both ends turn it a lot, and the antenna stays pointed at home.', [
        ('Wheels', 'turn the ship a little', 0), ('Thrusters', 'turn it a lot', 1.3), ('Antenna', 'stays on home', 2.3)]


def service_routes(spec):
    y = 96
    room = rect(18, 8, 56, 42, 'dark', 6) + rect(18, 44, 56, 6, 'structure', 2) + person(36, 44, 22)
    spoke, trunk = rect(40, 50, 14, 36, 'dark'), rect(26, y - 12, 224, 24, 'dark', 5)
    lock = rect(250, y - 24, 44, 48, '#10161e', 5, ' stroke="#8a96a4" stroke-width="4"')
    hull = rect(294, y + 30, 106, 10, 'structure', 2) + line([(294, y + 22), (396, y + 22)], 'light', 2.5) + ''.join(line([(x, y + 22), (x, y + 30)], 'light', 1.5) for x in range(302, 398, 18))
    fault = dot(378, y + 35, 7, 'heat')
    drone = rect(322, 32, 24, 14, '#c9d2dc', 4) + ''.join(line([(334 + s * 12, 39), (334 + s * 20, 39)], '#c9d2dc', 2) + rect(334 + s * 24 - 4, 34, 8, 10, 'power', 2) for s in (1, -1)) + line([(338, 46), (350, 60)], '#c9d2dc', 2)
    walk = curve(f'M47 48L47 {y}L250 {y}', 'person', 3, ' stroke-dasharray="6 5"') + head(256, y, 0, 'person', 9)
    out = curve(f'M296 {y}C316 {y} 324 {y + 6} 330 {y + 8}', 'person', 3, ' stroke-dasharray="6 5"') + person(350, y + 22, 24)
    drawing = (room + spoke + trunk + lock + hull + fault + shown(walk, 0.4) + person(272, y + 14, 24) + shown(out, 1.8) + moved(drone, -30, -20, 1.8, 0.9)
               + label(84, 30, 'ring room', 'start') + label(268, y + 40, 'airlock') + label(334, 24, 'drone')
               + badge(1, 26, 70) + badge(2, 150, y - 26, 0.6) + badge(3, 272, y - 40, 1.2) + badge(4, 380, y + 6, 2.1))
    return drawing, 'The way to a repair: from a room in the ring to the middle of the ship, along the tunnel to the airlock, and outside along a rail to the fault. A drone helps.', [
        ('Room', 'in a ring', 0), ('Tunnel', 'through the middle', 0.6), ('Airlock', 'opens to space', 1.2), ('Repair', 'by hand or drone', 2.1)]


DRAWINGS = {'S01': bow_shield, 'S02': spine, 'S03': habitat_rings, 'S04': refuge, 'S05': cryostats, 'S06': hydrogen_tanks, 'S07': refrigeration, 'S08': power,
            'S09': radiators, 'S10': fusion_drive, 'S11': attitude, 'S12': service_routes, 'S13': front_layers, 'S14': dust_lances, 'S15': dustbreak_guns,
            'S16': telescopes, 'S17': braking_shields, 'S18': scouts, 'S19': heat_shield, 'S20': outer_beams}


def drawing(spec, part_id):
    content, description, steps = DRAWINGS[part_id](spec)
    fiction = part_id in FICTION
    mark = f'<text class="pd-fic" x="8" y="{HEIGHT - 7}">✦ Fiction</text>' if fiction else ''
    svg = f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{esc(("Fiction. " if fiction else "") + description)}">{content}{mark}</svg>'
    return {'svg': svg, 'steps': [{'name': name, 'words': words, 'at': at} for name, words, at in steps], 'fiction': fiction}


def figure(spec, part_id):
    """The drawing with its steps as a page shows it (engineering/parts/); the Ship page builds the same elements from `drawing()`."""
    d = drawing(spec, part_id)
    steps = ''.join(f'<li class="pd-show" style="--at:{num(q["at"])}s"><b>{i} {esc(q["name"])}</b><span>{esc(q["words"])}</span></li>' for i, q in enumerate(d['steps'], 1))
    return f'<div class="pd" data-part="{part_id}">{d["svg"]}<ol class="pd-steps" style="--steps:{len(d["steps"])}">{steps}</ol></div>'


if __name__ == '__main__':
    import spec as spec_module
    loaded = spec_module.load(ROOT)[0]
    for key in DRAWINGS:
        print(key, len(drawing(loaded, key)['svg']))
