"""Working wall plates for one habitat corridor (#350, PROTOTYPE, L4_VISUAL_CANDIDATE): shared fittings in three detail levels.

The corridor is ring A's first fill, from the berths to the workshop: rooms AC1a and AC1b. Every plate stands on a wall panel between two frame
ribs, closer to the wall than the handrail, and has a reason to be where it is: RULES names it. Display data only: the ship's model and its
baseline do not change. `python3 src/wayfarer/corridor_fittings.py <out dir>` writes corridor_fittings.json for
godot/scripts/excursion/corridor_fittings.gd; `--check` only runs the access check and `--stress` adds plates without a function on every free
place, for load tests alone. Frame of a plate: u to the reader's right, v up, z out of the wall, metres.
"""
import base64
import json
import math
import struct
import sys
import zlib
from pathlib import Path

import ring_circulation as circulation
import route_fitout
import spec

RING, FILL = 1, 1
PLATE_W_M, PLATE_H_M, PLATE_FRONT_M, PLATE_BACK_M = 0.176, 0.264, 0.009, -0.004
COLUMN_PITCH_M = 0.177
ROW_LOW_M, ROW_HIP_M, ROW_EYE_M, ROW_TOP_M = 0.34, 0.66, 1.53, 1.83
HAND_CLEAR_M = 0.045
DOOR_CLEAR_M = 0.30
AFT, FORWARD = 0, 1
SLOTS = 16
STATIC, LEVER, TURN, NEEDLE, LAMP_OK, PUSH, SLIDE, PRINT, LAMP_WATCH, LAMP_ALARM = range(10)
SEGMENTS = (24, 8)
ATLAS_PX_PER_M, ATLAS_COLUMNS = 1400, 4
UNIT_M = 1e-5

FITTINGS = {
    'breaker': ('circuit breaker', 'LEVER'), 'valve': ('quarter-turn valve', 'TURN'), 'gauge': ('dial gauge', 'NEEDLE'),
    'button': ('push button', 'PUSH'), 'lamps': ('status lamps', 'LAMP_OK'), 'socket': ('power socket', 'PUSH'),
    'data': ('data socket', 'PUSH'), 'coupling': ('quick coupling', 'PUSH'), 'sensor': ('air sensor', 'STATIC'),
    'latch': ('release latch', 'SLIDE'), 'ring': ('tether ring', 'STATIC'), 'speaker': ('speaker and microphone', 'STATIC'),
    'selector': ('selector switch', 'TURN'),
}

PLATES = {
    'DOOR': ('DOOR CONTROL', [('gauge', -.045, .072, 'THIS SIDE'), ('gauge', .045, .072, 'FAR SIDE'), ('valve', -.045, .004, 'EQUALIZE A'),
             ('valve', .045, .004, 'EQUALIZE B'), ('button', -.058, -.052, 'OPEN'), ('button', -.012, -.052, 'CLOSE'), ('lamps', .048, -.052, 'DOOR'),
             ('latch', -.038, -.102, 'HAND RELEASE'), ('breaker', .052, -.102, 'DRIVE')]),
    'FRAME': ('FRAME WATCH', [('sensor', -.045, .066, 'STRAIN'), ('sensor', .045, .066, 'SHAKE'), ('data', -.055, -.012, 'LOG'), ('data', -.010, -.012, 'TOOL'),
              ('button', .045, -.012, 'TEST'), ('lamps', .000, -.086, 'JOINT')]),
    'POWER': ('LIGHT POWER', [('breaker', -.062, .070, 'LIGHT 1'), ('breaker', -.021, .070, 'LIGHT 2'), ('breaker', .021, .070, 'SOCKETS'),
              ('breaker', .062, .070, 'HEATER'), ('selector', -.045, .010, 'DIM'), ('lamps', .040, .014, 'FEED'), ('socket', -.045, -.062, '120 V'),
              ('socket', .045, -.062, '28 V')]),
    'AIR': ('AIR WATCH', [('sensor', -.045, .072, 'OXYGEN'), ('sensor', .045, .072, 'CO2'), ('sensor', -.045, .008, 'SMOKE'), ('gauge', .045, .008, 'FLOW'),
            ('coupling', -.050, -.060, 'SAMPLE'), ('button', .010, -.060, 'TEST'), ('lamps', .038, -.104, 'AIR')]),
    'FIRE': ('FIRE', [('button', -.045, .070, 'ALARM'), ('lamps', .038, .074, 'ZONE'), ('coupling', -.040, .000, 'CO2 PORT'), ('latch', .042, .000, 'VENT SHUT'),
             ('sensor', -.042, -.070, 'HEAT'), ('speaker', .042, -.070, 'ALARM')]),
    'LOOP': ('WATER LOOP', [('valve', -.045, .072, 'SUPPLY'), ('valve', .045, .072, 'RETURN'), ('gauge', -.045, .004, 'BAR'), ('gauge', .045, .004, 'DEG C'),
             ('coupling', -.050, -.066, 'FILL'), ('coupling', .000, -.066, 'BLEED'), ('lamps', .052, -.108, 'LEAK')]),
    'CALL': ('CALL AND DATA', [('speaker', -.040, .064, 'SPEAK'), ('button', .028, .078, 'CALL'), ('button', .066, .078, 'MUTE'), ('selector', .045, .024, 'CHANNEL'),
             ('data', -.060, -.030, 'NET A'), ('data', -.020, -.030, 'NET B'), ('data', .020, -.030, 'SUIT'), ('data', .060, -.030, 'TOOL'),
             ('lamps', -.030, -.092, 'LINK')]),
    'HOLD': ('HOLD POINT', [('ring', -.045, .062, 'TETHER'), ('ring', .045, .062, 'TETHER'), ('ring', -.045, -.022, 'TOOL BAG'), ('ring', .045, -.022, 'TOOL BAG'),
             ('latch', .000, -.096, 'PANEL')]),
}

DOOR, JOINT, LIGHT, SECOND_LIGHT, THIRD_LIGHT = 'both sides of each door', 'each joint of the ring', 'each light strip', 'every second light strip', 'every third light strip'
RULES = [
    ('DOOR', DOOR, FORWARD, ROW_EYE_M, 1, 'pressure on both sides, equalizing and hand release are read and worked at the door'),
    ('FIRE', THIRD_LIGHT, FORWARD, ROW_EYE_M, 1, 'one extinguishing port and alarm within 5 m of any place in the corridor'),
    ('CALL', SECOND_LIGHT, AFT, ROW_EYE_M, 1, 'one talk point every 6 m, at the height of the mouth'),
    ('POWER', LIGHT, AFT, ROW_HIP_M, 2, 'feeds the light strip above it, with two sockets for tools and cleaning'),
    ('AIR', LIGHT, AFT, ROW_TOP_M, 2, 'the corridor has no fan of its own while its doors are shut, so its air is sampled along its length'),
    ('LOOP', LIGHT, FORWARD, ROW_HIP_M, 2, 'isolates one stretch of the wall loop'),
    ('FRAME', JOINT, FORWARD, ROW_LOW_M, 2, 'reads the ring at the joint behind it'),
    ('HOLD', LIGHT, FORWARD, ROW_LOW_M, 3, 'tether and tool-bag points for work with the ring stopped'),
    ('HOLD', LIGHT, AFT, ROW_LOW_M, 3, 'the same on the other wall'),
    ('AIR', LIGHT, FORWARD, ROW_TOP_M, 3, 'second sampling string, on the other wall'),
    ('POWER', LIGHT, FORWARD, ROW_HIP_M, 3, 'second feed, on the other wall'),
    ('LOOP', LIGHT, AFT, ROW_HIP_M, 3, 'second loop, on the other wall'),
    ('CALL', SECOND_LIGHT, FORWARD, ROW_EYE_M, 3, 'second talk point, on the other wall'),
]
SECOND_STRING = 3
STRESS = 4
RULE_REACH_M = 1.6
SAME_PANEL_COST_M = 0.45


def paints(s):
    return {k: tuple(v[:4]) for k, v in s['production']['materials'].items() if isinstance(v, list)} | {
        'black': (.012, .012, .014, .55), 'red': (.42, .03, .025, .50), 'white': (.80, .80, .78, .45),
        'glass_ok': (.05, .55, .16, .30), 'glass_watch': (.85, .42, .03, .30), 'glass_alarm': (.70, .03, .02, .30)}


class Mesh:
    def __init__(self, paint, segments=0):
        self.paint, self.segments, self.vertices, self.indices = paint, segments, [], []
        self.slot, self.pivot = 0, (0.0, 0.0)

    def face(self, points, normals, colour, role, uvs=None):
        base = len(self.vertices)
        for k, (p, n) in enumerate(zip(points, normals)):
            self.vertices.append((*p, *n, *(uvs[k] if uvs else self.pivot), role, self.slot, *self.paint[colour]))
        return base

    def quad(self, a, b, c, d, normal, colour, role=STATIC, uvs=None):
        k = self.face([a, b, c, d], [normal]*4, colour, role, uvs)
        self.indices += [k, k+2, k+1, k, k+3, k+2]

    def box(self, u, v, z0, w, h, z1, colour, role=STATIC):
        x0, x1, y0, y1 = u-w/2, u+w/2, v-h/2, v+h/2
        for a, b, c, d, n in (((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1)), ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0)),
                              ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (0, 1, 0)), ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (1, 0, 0)),
                              ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (-1, 0, 0))):
            self.quad(a, b, c, d, n, colour, role)

    def lathe(self, u, v, profile, colour, role=STATIC, sides=None, cap=True):
        """(radius, z) profile turned about the fitting's axis; one shading group per profile step keeps the edges crisp."""
        n = sides or self.segments; turn = [2*math.pi*k/n for k in range(n+1)]
        for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
            length = math.hypot(z1-z0, r1-r0) or 1.0; nr, nz = (z1-z0)/length, (r0-r1)/length
            k = self.face([(u+r*math.cos(a), v+r*math.sin(a), z) for a in turn for r, z in ((r0, z0), (r1, z1))],
                          [(nr*math.cos(a), nr*math.sin(a), nz) for a in turn for _ in (0, 1)], colour, role)
            for j in range(n):
                a, b, c, d = k+2*j, k+2*j+2, k+2*j+3, k+2*j+1
                self.indices += [a, c, b, a, d, c]
        if cap:
            r, z = profile[-1]
            k = self.face([(u, v, z)]+[(u+r*math.cos(a), v+r*math.sin(a), z) for a in turn[:-1]], [(0, 0, 1)]*(n+1), colour, role)
            for j in range(n):
                self.indices += [k, k+1+(j+1) % n, k+1+j]


def draw(m, kind, u, v, full):
    """One fitting on the plate's front; `full` is the hand-distance level, otherwise the same outline with fewer parts and sides."""
    P = PLATE_FRONT_M; m.pivot = (u, v); box = lambda du, dv, z0, w, h, z1, c, role=STATIC: m.box(u+du, v+dv, P+z0, w, h, P+z1, c, role)
    turn = lambda du, dv, prof, c, role=STATIC, **k: m.lathe(u+du, v+dv, [(r, P+z) for r, z in prof], c, role, **k)
    bevel = lambda r, z, e=.001: [(r, 0.0), (r, z-e), (r-e, z)] if full else [(r, 0.0), (r, z)]
    if kind == 'breaker':
        box(0, 0, 0, .030, .042, .004, 'housing'); box(0, 0, .004, .011, .017, .013, 'service_ochre', LEVER)
        if full:
            box(-.0125, 0, .004, .003, .036, .0095, 'bracket'); box(.0125, 0, .004, .003, .036, .0095, 'bracket')
    elif kind == 'valve':
        turn(0, 0, bevel(.021, .003), 'bracket'); turn(0, 0, [(.009, .003), (.009, .008)], 'fastener', TURN); box(0, 0, .008, .012, .050, .0125, 'wayfinding_blue', TURN)
        if full:
            box(0, .021, .0125, .008, .004, .0129, 'white', TURN)
            for a in (.79, 2.36, 3.93, 5.50):
                turn(.017*math.cos(a), .017*math.sin(a), [(.0018, .003), (.0018, .004)], 'fastener', sides=6)
    elif kind == 'gauge':
        turn(0, 0, bevel(.0235, .007, .0015) if full else [(.0235, 0), (.0235, .007)], 'housing', cap=False)
        turn(0, 0, [(.022, .007), (.0205, .0045)] if full else [(.0235, .007), (.0205, .0068)], 'housing', cap=False)
        turn(0, 0, [(.0205, .0044), (.0204, .0045)] if full else [(.0205, .0067), (.0204, .0068)], 'white')
        z = .0045 if full else .0068
        box(0, .0065, z, .0016, .017, z+.0008, 'red', NEEDLE)
        if full:
            turn(0, 0, [(.0026, z), (.0026, z+.0015)], 'black', sides=10)
            for k in range(9):
                a = 2.2-4.4*k/8; c, d = .0178*math.sin(-a), .0178*math.cos(a); box(c, d, z, .0012 if k % 4 else .0022, .0012 if k % 4 else .0022, z+.0002, 'black')
    elif kind == 'button':
        turn(0, 0, bevel(.0145, .004), 'housing'); turn(0, 0, bevel(.0105, .010) if full else [(.0105, .004), (.0105, .010)], 'panel_service', PUSH)
    elif kind == 'lamps':
        box(0, 0, 0, .056, .020, .0035, 'housing')
        for du, colour, role in ((-.018, 'glass_ok', LAMP_OK), (0, 'glass_watch', LAMP_WATCH), (.018, 'glass_alarm', LAMP_ALARM)):
            turn(du, 0, [(.0062, .0035), (.0056, .0065), (.003, .0078)] if full else [(.0062, .0035), (.005, .0072)], colour, role)
    elif kind == 'socket':
        box(0, 0, 0, .046, .046, .003, 'bracket'); turn(0, 0, [(.018, .003), (.018, .0075), (.0145, .0075)], 'housing', cap=False)
        turn(0, 0, [(.0145, .0036), (.0144, .0037)], 'black')
        if full:
            for a in (math.pi/2, math.pi*7/6, math.pi*11/6):
                turn(.0075*math.cos(a), .0075*math.sin(a), [(.0018, .0037), (.0018, .0066)], 'service_ochre', sides=8)
            for a in (.79, 2.36, 3.93, 5.50):
                turn(.0265*math.cos(a), .0265*math.sin(a), [(.0018, .003), (.0018, .0038)], 'fastener', sides=6)
    elif kind == 'data':
        box(0, 0, 0, .028, .034, .003, 'housing'); box(0, .003, .003, .018, .013, .0034, 'black'); box(0, -.0105, .003, .016, .005, .0055, 'service_ochre', PUSH)
        if full:
            for k in range(6):
                box(-.0065+.0026*k, .0065, .0034, .0011, .004, .0038, 'service_ochre')
    elif kind == 'coupling':
        turn(0, 0, bevel(.0195, .004), 'bracket', sides=6); turn(0, 0, bevel(.0135, .010) if full else [(.0135, .004), (.0135, .010)], 'fastener', PUSH)
        turn(0, 0, [(.0085, .004), (.0085, .0128), (.006, .0128)], 'wayfinding_blue', cap=False); turn(0, 0, [(.006, .0105), (.0059, .0106)], 'black')
    elif kind == 'sensor':
        turn(0, 0, bevel(.0215, .006, .002), 'panel_service')
        for k in range(5 if full else 3):
            dv = (-.012+.006*k) if full else (-.009+.009*k); box(0, dv, .006, 2*math.sqrt(.018**2-dv**2), .0022 if full else .0035, .0062, 'black')
    elif kind == 'latch':
        box(0, 0, 0, .058, .026, .003, 'housing'); box(-.012, 0, .003, .020, .018, .0105, 'safety_orange', SLIDE)
        if full:
            box(0, .011, .003, .054, .002, .006, 'bracket'); box(0, -.011, .003, .054, .002, .006, 'bracket')
            for k in range(3):
                box(-.017+.005*k, 0, .0105, .0016, .014, .0113, 'housing', SLIDE)
    elif kind == 'ring':
        box(0, .017, 0, .024, .014, .005, 'bracket'); arc = 10 if full else 5; r0, r1 = .0135, .019
        for k in range(arc):
            a0, a1 = (math.pi*(1.0+k/arc) for k in (k, k+1)); at = lambda r, a, z: (u+r*math.cos(a), v+.010+1.25*r*math.sin(a), P+z)
            m.quad(at(r0, a0, .006), at(r1, a0, .006), at(r1, a1, .006), at(r0, a1, .006), (0, 0, 1), 'fastener')
            am = (a0+a1)/2; m.quad(at(r1, a0, .001), at(r1, a1, .001), at(r1, a1, .006), at(r1, a0, .006), (math.cos(am), math.sin(am), 0), 'fastener')
            m.quad(at(r0, a1, .001), at(r0, a0, .001), at(r0, a0, .006), at(r0, a1, .006), (-math.cos(am), -math.sin(am), 0), 'fastener')
        for side in (-1, 1):
            box(side*(r0+r1)/2, .0135, .001, r1-r0, .007, .006, 'fastener')
    elif kind == 'speaker':
        box(0, 0, 0, .052, .046, .004, 'housing')
        for i in range(6 if full else 3):
            box(0, (-.0165+.0066*i) if full else (-.012+.012*i), .004, .042, .0028 if full else .005, .0042, 'black')
    elif kind == 'selector':
        turn(0, 0, bevel(.0195, .003), 'housing'); turn(0, 0, [(.012, .003), (.0112, .012)], 'panel_machinery', TURN); box(0, .006, .012, .0022, .010, .0124, 'white', TURN)
    else:
        raise ValueError(kind)


def plate_mesh(paint, layout, level):
    m = Mesh(paint, SEGMENTS[min(level, 1)]); w, h = PLATE_W_M, PLATE_H_M; e = .002 if level == 0 else 0.0; F, B = PLATE_FRONT_M, PLATE_BACK_M
    column, row = layout % ATLAS_COLUMNS, layout//ATLAS_COLUMNS; W, H = atlas_size(); pw, ph = plate_pixels()
    uv = lambda x, y: ((column*pw+(x/w+.5)*pw)/W, (row*ph+(.5-y/h)*ph)/H); x, y = w/2-e, h/2-e; m.slot = SLOTS-1
    m.quad((-x, -y, F), (x, -y, F), (x, y, F), (-x, y, F), (0, 0, 1), 'panel_service', PRINT, [uv(-x, -y), uv(x, -y), uv(x, y), uv(-x, y)])
    for (ax, ay), (bx, by), n in (((-1, -1), (1, -1), (0, -1)), ((1, -1), (1, 1), (1, 0)), ((1, 1), (-1, 1), (0, 1)), ((-1, 1), (-1, -1), (-1, 0))):
        outer = lambda sx, sy, z: (sx*w/2, sy*h/2, z); inner = lambda sx, sy, z: (sx*x, sy*y, z)
        m.quad(outer(ax, ay, B), outer(bx, by, B), outer(bx, by, F-e), outer(ax, ay, F-e), (*n, 0), 'housing')
        if e:
            m.quad(outer(ax, ay, F-e), outer(bx, by, F-e), inner(bx, by, F), inner(ax, ay, F), (n[0]*.7071, n[1]*.7071, .7071), 'bracket')
    if level == 0:
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.lathe(sx*(w/2-.0075), sy*(h/2-.0075), [(.0036, F), (.0036, F+.0012)], 'fastener', sides=8)
    for slot, (kind, u, v, _) in enumerate(PLATES[list(PLATES)[layout]][1]):
        m.slot = slot
        if level < 2:
            draw(m, kind, u, v, level == 0)
        elif kind == 'lamps':
            m.pivot = (u, v)
            for du, colour, role in ((-.018, 'glass_ok', LAMP_OK), (0, 'glass_watch', LAMP_WATCH), (.018, 'glass_alarm', LAMP_ALARM)):
                a = .0055; z = F+.004
                m.quad((u+du-a, v-a, z), (u+du+a, v-a, z), (u+du+a, v+a, z), (u+du-a, v+a, z), (0, 0, 1), colour, role)
    return m


FONT = {'A': '0E11111F111111', 'B': '1E11111E11111E', 'C': '0E11101010110E', 'D': '1E11111111111E', 'E': '1F10101E10101F', 'F': '1F10101E101010',
        'G': '0E11101711110F', 'H': '1111111F111111', 'I': '0E04040404040E', 'K': '11121418141211', 'L': '1010101010101F', 'M': '111B1515111111',
        'N': '11191513111111', 'O': '0E11111111110E', 'P': '1E11111E101010', 'Q': '0E11111115120D', 'R': '1E11111E141211', 'S': '0F10100E01011E',
        'T': '1F040404040404', 'U': '1111111111110E', 'V': '11111111110A04', 'W': '1111111515150A', 'X': '11110A040A1111', 'Y': '11110A04040404',
        'Z': '1F01020408101F', 'J': '0702020202120C', '0': '0E11131519110E', '1': '040C040404040E', '2': '0E11010204081F', '3': '1F02040201110E',
        '4': '02060A121F0202', '5': '1F101E0101110E', '6': '0608101E11110E', '7': '1F010204080808', '8': '0E11110E11110E', '9': '0E11110F01020C', ' ': '00'*7}


def plate_pixels():
    return round(PLATE_W_M*ATLAS_PX_PER_M), round(PLATE_H_M*ATLAS_PX_PER_M)


def atlas_size():
    w, h = plate_pixels()
    return w*ATLAS_COLUMNS, h*math.ceil(len(PLATES)/ATLAS_COLUMNS)


def srgb(colour):
    return tuple(round(255*(12.92*c if c <= .0031308 else 1.055*c**(1/2.4)-.055)) for c in colour[:3])


FAR_LOOK = {'breaker': ('housing', 'service_ochre'), 'valve': ('bracket', 'wayfinding_blue'), 'gauge': ('housing', 'white'), 'button': ('housing', 'panel_service'),
            'lamps': ('housing', None), 'socket': ('bracket', 'black'), 'data': ('housing', 'black'), 'coupling': ('bracket', 'wayfinding_blue'),
            'sensor': ('panel_service', 'black'), 'latch': ('housing', 'safety_orange'), 'ring': ('bracket', 'fastener'), 'speaker': ('housing', 'black'),
            'selector': ('housing', 'panel_machinery')}
FAR_SIZE_M = {'breaker': (.030, .042, .011, .017), 'valve': (.042, .042, .012, .050), 'gauge': (.047, .047, .041, .041), 'button': (.029, .029, .021, .021),
              'lamps': (.056, .020, 0, 0), 'socket': (.046, .046, .029, .029), 'data': (.028, .034, .018, .013), 'coupling': (.039, .039, .017, .017),
              'sensor': (.043, .043, .030, .014), 'latch': (.058, .026, .020, .018), 'ring': (.038, .038, .020, .020), 'speaker': (.052, .046, .042, .024),
              'selector': (.039, .039, .024, .024)}
ROUND = {'gauge', 'button', 'coupling', 'sensor', 'selector'}


def atlas(paint):
    """The printed plates, RGB: lettering and lines, and under each fitting its own far look, so the third detail level needs no fitting mesh."""
    W, H = atlas_size(); pw, ph = plate_pixels(); base = srgb(paint['panel_service']); ink = srgb(paint['white']); dark = srgb(paint['housing']); px = bytearray(bytes(base)*(W*H))

    def fill(x0, y0, x1, y1, colour, circle=False):
        cx, cy, rx, ry = (x0+x1)/2, (y0+y1)/2, max((x1-x0)/2, .5), max((y1-y0)/2, .5)
        for y in range(max(0, round(y0)), min(H, round(y1))):
            for x in range(max(0, round(x0)), min(W, round(x1))):
                if not circle or ((x+.5-cx)/rx)**2+((y+.5-cy)/ry)**2 <= 1:
                    px[3*(y*W+x):3*(y*W+x)+3] = bytes(colour)

    def text(x, y, words, scale, colour):
        for ch in words:
            rows = bytes.fromhex(FONT[ch])
            for j, bits in enumerate(rows):
                for i in range(5):
                    if bits >> (4-i) & 1:
                        fill(x+i*scale, y+j*scale, x+(i+1)*scale, y+(j+1)*scale, colour)
            x += 6*scale
    for k, (title, items) in enumerate(PLATES.values()):
        ox, oy = k % ATLAS_COLUMNS*pw, k//ATLAS_COLUMNS*ph; at = lambda u, v: (ox+(u/PLATE_W_M+.5)*pw, oy+(.5-v/PLATE_H_M)*ph); q = ATLAS_PX_PER_M
        fill(ox, oy, ox+pw, oy+.026*q, dark); text(ox+.013*q, oy+.007*q, title, 2, ink)
        for kind, u, v, label in items:
            x, y = at(u, v); w, h, iw, ih = (a*q/2 for a in FAR_SIZE_M[kind]); outer, inner = FAR_LOOK[kind]
            fill(x-w, y-h, x+w, y+h, srgb(paint[outer]), kind in ROUND)
            if inner:
                fill(x-iw, y-ih, x+iw, y+ih, srgb(paint[inner]), kind in ROUND)
            text(x-(6*len(label)-1)/2, y+h+4, label, 1, srgb(paint['black']))
    return W, H, bytes(px)


def corridor(s):
    """The fill, its clear section and its rooms' angles; `along` turns an angle into metres of floor from the first door."""
    fill = next(f for f in circulation.fills(s, RING) if f['fill'] == FILL); section = circulation.section(s)
    runs = [g for g in circulation.segments(s, RING) if g['fill'] == FILL and g['kind'] == 'corridor']
    return fill, section, runs


def signs(s):
    """(wall, t0, t1, low, high) of the door plates and lookout plates on the corridor's walls."""
    out = []; fill, section, _ = corridor(s); floor = section['floor_r']
    for q in route_fitout.corridor_elements(s, RING):
        name = q['name']
        x, y, z = q['centre']; t = math.atan2(z, y) % math.tau; half = q['size'][0]/2/floor; high = floor-math.hypot(y, z)
        if not fill['t0'] < t < fill['t1'] or name.endswith('_Name') and '_Bay_' in name:
            continue
        out.append((AFT if abs(x-section['clear_u'][0]) < .1 else FORWARD, t-half, t+half, high-q['size'][1]/2, high+q['size'][1]/2))
    return out


def wall_places(s):
    """Every place a plate fits, as (wall, angle, height, stand-off, room, panel): three beside each other and four rows between two ribs."""
    _, section, runs = corridor(s); floor = section['floor_r']; out = []; c = circulation.p(s)['fitout']; taken = signs(s); rooms = circulation.openings(s, RING, FILL)
    for room, g in enumerate(runs):
        n = int((g['t1']-g['t0'])*floor/s['route_fitout']['sector_frame_pitch_m'])
        for i in range(n):
            middle = g['t0']+(g['t1']-g['t0'])*(i+.5)/n
            for wall in (AFT, FORWARD):
                for column in (0, -1, 1):
                    t = middle+column*COLUMN_PITCH_M/floor; lo, hi = t-PLATE_W_M/2/floor, t+PLATE_W_M/2/floor
                    if (lo-g['t0'])*floor < DOOR_CLEAR_M or (g['t1']-hi)*floor < DOOR_CLEAR_M or wall == FORWARD and any(lo < q['t1'] and q['t0'] < hi for q in rooms):
                        continue
                    for height in (ROW_EYE_M, ROW_HIP_M, ROW_TOP_M, ROW_LOW_M):
                        if any(w == wall and lo < b and a < hi and height-PLATE_H_M/2 < up and low < height+PLATE_H_M/2 for w, a, b, low, up in taken):
                            continue
                        off = 0.0 if wall == FORWARD else .010 if height < 1.0 else .006
                        out.append((wall, t, height, off, room, (wall, room, i, height > 1.0)))
    return out


def wanted(s):
    """(plate, angle, wall, height, rule) in order of need: the first ones are the last to be left out."""
    fill, section, runs = corridor(s); floor = section['floor_r']; count = max(1, int((fill['t1']-fill['t0'])*floor/circulation.p(s)['light_pitch_m']))
    lights = [fill['t0']+(fill['t1']-fill['t0'])*(k+.5)/count for k in range(count)]
    where = {DOOR: [t for g in runs for t in (g['t0']+.45/floor, g['t1']-.45/floor)], JOINT: fill['joints'], LIGHT: lights, SECOND_LIGHT: lights[::2],
             THIRD_LIGHT: lights[1::3]}
    out = [(need, plate, t, wall, height, rule) for rule, (plate, at, wall, height, need, _) in enumerate(RULES) for t in where[at]]
    return [w[1:] for w in sorted(out, key=lambda w: w[0])]


def placed(s, stress=False):
    """Plates as (wall, angle, height, stand-off, room, layout, rule); a wish without a free place within reach is dropped, and STRESS plates fill the rest."""
    free = wall_places(s); layouts = list(PLATES); out = []; dropped = 0; used = {}; floor = corridor(s)[1]['floor_r']
    for plate, angle, wall, height, rule in wanted(s):
        cost = lambda p: abs(p[1]-angle)*floor+3*abs(p[2]-height)+2*(p[0] != wall)+SAME_PANEL_COST_M*used.get(p[5], 0)
        near = [p for p in free if abs(p[1]-angle)*floor < RULE_REACH_M and abs(p[2]-height) < .35 and (p[0] == wall or RULES[rule][4] < SECOND_STRING)]
        if not near:
            dropped += 1
            continue
        best = min(near, key=cost); free.remove(best); used[best[5]] = used.get(best[5], 0)+1; out.append((*best[:5], layouts.index(plate), rule))
    functional = len(out); step = 0
    while free and stress:
        step = (step*7+3) % len(free); p = free.pop(step); out.append((*p[:5], len(out) % len(layouts), len(RULES)))
    return out, functional, dropped


def stands(s, plate):
    """(middle on the wall, right, up) of a plate in the vehicle frame with the ring at its index pose."""
    wall, t, height, off, *_ = plate; _, section, _ = corridor(s); u = section['clear_u'][wall]+(off if wall == AFT else -off)
    up = (0.0, -math.cos(t), -math.sin(t)); side = -1.0 if wall == AFT else 1.0; right = (0.0, side*math.sin(t), -side*math.cos(t))
    at = circulation.at_index(s, RING, circulation.radial(u, section['floor_r']-height, t))
    return [round(c, 5) for v in (at, circulation.at_index(s, RING, right, False), circulation.at_index(s, RING, up, False)) for c in v]


def needs(plates):
    return [RULES[p[6]][4] if p[6] < len(RULES) else STRESS for p in plates]


def proud_m():
    return max(v[2] for k in range(len(PLATES)) for v in plate_mesh(paints_cache(), k, 0).vertices)


def paints_cache(_={}):
    if not _:
        _.update(paints(spec.load()[0]))
    return _


def today(s):
    """What a visitor can tell apart in this corridor without the plates: panels, lamps, rail brackets, light strips, doors, signs, handrails."""
    fill, section, _ = corridor(s); parts = circulation.fitout(s, RING, FILL); lights = int((fill['t1']-fill['t0'])*section['floor_r']/circulation.p(s)['light_pitch_m'])
    return sum(len(parts[k]) for k in ('floor_light', 'cover', 'bezel', 'rail'))+lights+3+len(signs(s))+len(circulation.handrail_runs(s, fill))


def access(s, plates):
    """What the plates leave free: the way between the walls against the doors' width, the hand's room at the rails, and no plate on a rib, a sign,
    in front of a room or on another plate."""
    fill, section, _ = corridor(s); floor = section['floor_r']; reach = proud_m(); faults = []; rail_high = circulation.p(s)['handrail_height_m']; taken = signs(s)
    off = {w: max((p[3] for p in plates if p[0] == w), default=0)+reach for w in (AFT, FORWARD)}; width = section['clear_u'][1]-section['clear_u'][0]
    rail_reach = circulation.HANDRAIL_OFF_WALL_M+circulation.HANDRAIL_RADIUS_M; hand = min(abs(p[2]-rail_high) for p in plates)-PLATE_H_M/2-circulation.HANDRAIL_RADIUS_M
    rooms = circulation.openings(s, RING, FILL); half = PLATE_W_M/2/floor
    if max(off.values()) > rail_reach:
        faults.append('plates stand further out than the handrail')
    if width-sum(off.values()) < section['door_width']:
        faults.append('the way is narrower than the doors')
    if hand < HAND_CLEAR_M:
        faults.append(f'only {hand:.3f} m beside a handrail')
    for i, (wall, t, height, *_) in enumerate(plates):
        if any(w == wall and t-half < b and a < t+half and height-PLATE_H_M/2 < up and low < height+PLATE_H_M/2 for w, a, b, low, up in taken):
            faults.append(f'plate {i+1} on a sign')
        if wall == FORWARD and any(t-half < q['t1'] and q['t0'] < t+half for q in rooms):
            faults.append(f'plate {i+1} in front of a room')
        if any(w == wall and abs(a-t)*floor < PLATE_W_M and abs(h-height) < PLATE_H_M for w, a, h, *_ in plates[:i]):
            faults.append(f'plate {i+1} on another plate')
    return dict(faults=faults, way_m=round(width-sum(off.values()), 4), way_at_the_rails_m=round(width-2*rail_reach, 4), door_m=round(section['door_width'], 4),
                proud_of_wall_m=round(max(off.values()), 4), rail_proud_m=round(rail_reach, 4), hand_clear_m=round(hand, 4))


def packed_vertex(v, colours):
    units = [round(c/UNIT_M) for c in v[:3]]; role, slot = v[8], v[9]
    uv = [round(c*65535)-32768 for c in v[6:8]] if role == PRINT else [round(c/UNIT_M) for c in v[6:8]]
    return struct.pack('<5h3b3B', *units, *uv, *(round(127*c) for c in v[3:6]), role, slot, colours.index(tuple(v[10:])))


def pack(s, stress=False):
    paint = paints(s); plates, functional, dropped = placed(s, stress); need = needs(plates); layouts = list(PLATES.items()); colours = sorted(set(paint.values()))
    blob = b''; meshes = []
    for level in range(3):
        for k in range(len(layouts)):
            m = plate_mesh(paint, k, level); blob += b''.join(packed_vertex(v, colours) for v in m.vertices)+struct.pack(f'<{len(m.indices)}H', *m.indices)
            meshes.append([level, k, len(m.vertices), len(m.indices)])
    w, h, px = atlas(paint); art = zlib.compress(px, 9); shapes = zlib.compress(blob, 9)
    return dict(status='PROTOTYPE', maturity='L4_VISUAL_CANDIDATE', issue=350, slots=SLOTS, plate_m=[PLATE_W_M, PLATE_H_M, PLATE_FRONT_M], proud_m=round(proud_m(), 4),
                unit_m=UNIT_M, colours=colours, kinds={k: dict(name=n, moves=r) for k, (n, r) in FITTINGS.items()},
                layouts=[dict(id=k, title=t, fittings=[dict(kind=q, u=u, v=v, label=label) for q, u, v, label in items]) for k, (t, items) in layouts],
                rules=[dict(plate=p, where=w_, need=n, why=y) for p, w_, _, _, n, y in RULES], ring=RING, ceiling_r_m=round(corridor(s)[1]['ceiling_r'], 4), rooms=[f'AC{FILL}a', f'AC{FILL}b'],
                plates=[[*stands(s, p), p[4], p[5], p[6]] for p in plates], today=today(s), functional=functional, dropped=dropped,
                through_need=[sum(1 for n in need if n <= k) for k in range(1, STRESS+1)], meshes=meshes,
                shapes=dict(bytes=len(blob), zlib=base64.b64encode(shapes).decode()), atlas=dict(size=[w, h], bytes=len(px), zlib=base64.b64encode(art).decode())), plates


def fittings_in(plates):
    counts = [len(items) for _, items in PLATES.values()]
    return sum(counts[p[5]] for p in plates)


def write(s, out, stress=False):
    head, plates = pack(s, stress); out = Path(out); out.mkdir(parents=True, exist_ok=True); file = out/'corridor_fittings.json'
    file.write_text(json.dumps(head, separators=(',', ':'))+'\n')
    return head, plates, file


def main(args):
    s = spec.load()[0]
    stress, check = '--stress' in args, '--check' in args
    plates = placed(s, stress)[0] if check else None; result = {}
    if not check:
        head, plates, file = write(s, next(a for a in args if not a.startswith('-')), stress)
        result = dict(dropped=head['dropped'], through_need=[(n, fittings_in(plates[:n])) for n in head['through_need']], bytes=file.stat().st_size,
                      triangles=[[m[3]//3 for m in head['meshes'] if m[0] == level] for level in range(3)])
    result = access(s, plates) | dict(today=today(s), plates=len(plates), fittings=fittings_in(plates)) | result
    print(json.dumps(result)); return 1 if result['faults'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
