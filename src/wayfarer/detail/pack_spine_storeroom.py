"""Detail pack spine_storeroom (docs/MODULES.md): SPN.STORE, the ship's spare parts in the racks of the storeroom (issue #453).

A part that a machine already has is drawn by that machine's pack. Every part that can be taken is an object of its own; under and behind it lies a
bright patch that shows when it is gone. Places, latches and nets stay. Owned with data/detail/spine_storeroom.toml.
"""
import math

import machine_bays
import pack_ring_a_air_bay as air_bay
import pack_ring_a_heat_bay as heat_bay
import pack_ring_a_power_bay as power_bay
import pack_ring_a_safety as safety
import pack_ring_a_water as water_bay
import pack_ring_b_survival as survival
import production_detail as pd
import spare_places
from ring_rooms import joined

ASM = 'SPN.STORE'
FUNCTION = 'spare parts of the ship: each in a place of its own, held by latches and a net'
CORD_SIDES = 3
CORD_END_GAP_M = 0.005
LATCH_M = 0.016


def lying(pieces):
    """Turned a quarter about the line of sight: what stood now lies along the shelf."""
    return [(name, material, [([(u, a, -h) for u, h, a in vs], fs) for vs, fs in solids]) for name, material, solids in pieces]


def sideways(pieces):
    """Turned a quarter about the upright: what pointed into the rack now lies along the shelf."""
    return [(name, material, [([(a, h, -u) for u, h, a in vs], fs) for vs, fs in solids]) for name, material, solids in pieces]


def water_pump(s, b):
    water_bay.pump(b, pd.params(s, water_bay.PACK))
    return lying([b.piece('Pump', name) for name in ('motor', 'fins', 'housing')])


def fan(s, b):
    side, bar, deep = 0.27, 0.012, (0.0, 0.07)
    edge, within = side/2, side/2-bar
    return [('wheel', 'ra5_blade', survival.fan_wheel(b, 0.0, 0.035, edge)),
            ('frame', 'st_grip', [b.block(deep, h, (-edge, edge)) for h in ((0.0, bar), (side-bar, side))]
             + [b.block(deep, (bar, side-bar), a) for a in ((-edge, -within), (within, edge))])]


def air_wheel(s, b):
    """The air unit's wheel in pieces, since whole it is wider than a shelf is high: nine blades laid out like a hand of cards behind their hub."""
    air_bay.fan(b, pd.params(s, air_bay.PACK))
    _, material, solids = b.piece('Fan_Wheel', 'blades')
    blades = []
    for k in range(len(solids)-1):
        angle = math.radians(5.5*(k-4))
        out, across = (0.0, math.cos(angle), math.sin(angle)), (0.0, -math.sin(angle), math.cos(angle))
        blades.append(pd.box((0.13+0.011*k, 0.10+0.25*out[1], 0.25*out[2]), (out, across, (1.0, 0.0, 0.0)), (0.34, 0.13, 0.008)))
    (hub_u, _), (hub_h, _), (hub_a, hub_a_end) = spare_places.extent([solids[-1]])
    hub = [(u-hub_u, h-hub_h, a-(hub_a+hub_a_end)/2) for u, h, a in solids[-1][0]], solids[-1][1]
    return [('blades', material, blades), ('hub', 'housing', [hub])]


def membrane(s, b):
    water_bay.spares(b, pd.params(s, water_bay.PACK))
    return sideways([b.piece('Spares', name, 0) for name in ('rolls', 'cores', 'windings')])


def circuit_cards(s, b):
    cards = range(5)
    return [('boards', 'ra7_pack', [b.slab(0.0, (0.055*k, 0.13, 0.0), (0.006, 0.20, 0.15)) for k in cards]),
            ('chips', 'gasket', [b.slab(0.0, (0.055*k-0.006, h, a), (0.008, 0.035, 0.045)) for k in cards[:1] for h, a in ((0.18, 0.035), (0.18, -0.035), (0.11, 0.0))]),
            ('contacts', 'ra7_copper', [b.slab(0.0, (0.055*k-0.004, 0.055, 0.0), (0.004, 0.02, 0.12)) for k in cards]),
            ('tray', 'st_grip', [b.block((-0.03, 0.25), (0.0, 0.03), (-0.09, 0.09))])]


def hose(s, b):
    r, tube = 0.19, 0.018
    loops = [0.04*k for k in range(4)]
    return [('loops', 'ra6_cold', [b.hoop(0.0, (u, r, 0.0), 'u', r, tube, 20, 6) for u in loops]),
            ('ends', 'ra6_shell', [b.rod([(loops[0]-0.02, r+0.05*way, 0.06*way), (loops[0]-0.02, r+0.05*way, 0.18*way)], 0.026, 6) for way in (-1, 1)]),
            ('ties', 'st_grip', [b.block((loops[0]-0.022, loops[-1]+0.022), (h-0.022, h+0.022), (-0.015, 0.015)) for h in (0.0, 2*r)])]


def converter(s, b):
    wide, high, deep = 0.40, 0.36, 0.42
    return [('case', 'ra7_shell', [b.block((0.05, deep), (0.03, high), (-wide/2, wide/2))]),
            ('fins', 'ra7_shell', [b.block((0.0, 0.05), (0.05, high-0.03), (a-0.005, a+0.005)) for a in (-0.18+0.04*k for k in range(10))]),
            ('feet', 'st_grip', [b.block((0.05, deep), (0.0, 0.03), (a-0.025, a+0.025)) for a in (-0.15, 0.15)]),
            ('insulators', 'st_pleat', [b.turned(0.0, (0.16, h, a), 'h', [(r, 0.0), (r, 0.016)], 10) for a in (-0.12, 0.0, 0.12) for h, r in ((high, 0.034), (high+0.02, 0.026), (high+0.04, 0.034), (high+0.06, 0.026))]),
            ('poles', 'ra7_copper', [b.turned(0.0, (0.16, high, a), 'h', [(0.012, 0.0), (0.012, 0.13)], 8) for a in (-0.12, 0.0, 0.12)])]


def cooling_pump(s, b):
    heat_bay.loops(b, pd.params(s, heat_bay.PACK))
    _, material, solids = b.piece('Pump_1', 'body')
    (_, _), (low, _), (_, _) = spare_places.extent(solids[:1])
    feet = [b.block((0.56+d, 0.62+d), (low-0.02, low+0.06), a) for d in (0.0, 0.30) for a in [(pd.params(s, heat_bay.PACK)['pumps_at_m']-0.22, pd.params(s, heat_bay.PACK)['pumps_at_m']-0.02)]]
    return sideways([('body', material, solids[:1]), ('feet', 'st_grip', feet)])


def shield_piece(s, b):
    side = next(spare['front_plate_side_m'] for spare in pd.params(s, spare_places.PACK)['spares'] if spare['id'] == 'shield_piece')
    sheet, thick = 0.008, 0.06
    hexagon = lambda u0, u1, r: b.turned(0.0, (0.0, 0.0, 0.0), 'u', [(r, u0), (r, u1)], 6)
    upright = lambda solid: ([(u, a, h) for u, h, a in solid[0]], solid[1])
    return [('sheets', 'st_plate', [upright(hexagon(0.0, sheet, side)), upright(hexagon(thick-sheet, thick, side))]), ('core', 'st_core', [upright(hexagon(sheet, thick-sheet, side-0.008))])]


def trace_filter(s, b):
    air_bay.trace_filter(b, pd.params(s, air_bay.PACK))
    return [b.piece('Trace_Filter', name, 0) for name in ('cartridges', 'grips')]


def valve(s, b):
    h = 0.17
    return [('body', 'ra6_shell', [b.turned(0.0, (0.15, h, 0.0), 'h', [(0.075, -0.17), (0.075, -0.145), (0.045, -0.145), (0.045, -0.07), (0.07, -0.04), (0.07, 0.04), (0.045, 0.07), (0.045, 0.145), (0.075, 0.145), (0.075, 0.17)], 14),
                                   b.rod([(0.15, h, 0.0), (0.02, h, 0.0)], 0.018, 8)]),
            ('wheel', 'safety_orange', machine_bays.hand_wheel(b, 0.0, 0.02, h, 0.095))]


def hatch_seal(s, b):
    """The long soft ring of a door, laid in two loops."""
    return [('loops', 'st_seal', [b.hoop(0.0, (0.03*k, 0.16, 0.0), 'u', r, 0.017, 20, 4) for k, r in enumerate((0.155, 0.125))])]


def dust_filter(s, b):
    wide, high, bar, deep = 0.46, 0.40, 0.022, 0.05
    edge = wide/2
    pleats = [pd.box((deep/2, high/2, -edge+bar+0.016+0.032*k), ((math.cos(t), 0.0, math.sin(t)), (0.0, 1.0, 0.0), (-math.sin(t), 0.0, math.cos(t))), (0.040, high-2*bar, 0.004))
              for k, t in ((k, math.radians(36 if k % 2 else -36)) for k in range(13))]
    return [('frame', 'st_grip', [b.block((0.0, deep), h, (-edge, edge)) for h in ((0.0, bar), (high-bar, high))] + [b.block((0.0, deep), (bar, high-bar), a) for a in ((-edge, -edge+bar), (edge-bar, edge))]),
            ('pleats', 'st_pleat', pleats)]


def battery(s, b):
    power_bay.survival_pack(b, pd.params(s, power_bay.PACK))
    cell = b.piece('Survival_Pack', 'cells', 0)
    (front, _), (low, high), (left, right) = spare_places.extent(cell[2])
    middle, top = (left+right)/2, high-0.05
    return lying([cell, ('poles', 'ra7_copper', [b.block((front-0.012, front), (top-0.03, top), (middle+d-0.03, middle+d+0.03)) for d in (-0.13, 0.13)]),
            ('grip', 'housing', [b.block((front-0.014, front), (low+0.07, low+0.10), (middle-0.10, middle+0.10))])])


def leak_plate(s, b):
    safety.plates(b, pd.params(s, safety.PACK), 0.0)
    return [b.piece('Repair_Plates', 'plates', 0)]


def foam(s, b):
    safety.foam(b, pd.params(s, safety.PACK), 0.0)
    (name, material, _), strap = b.piece('Foam_Gun', 'strap'), b.drawn['Foam_Gun', 'strap'][1][0]
    return [b.piece('Foam_Gun', piece) for piece in ('can', 'gun', 'nozzle')]+[(name, material, [strap])]


def cable(s, b):
    r, half = 0.20, 0.19
    return [('flanges', 'st_grip', [b.turned(0.0, (r, r, way*half), 'a', [(r, -0.01), (r, 0.01)], 20) for way in (-1, 1)]),
            ('windings', 'service_ochre', [b.turned(0.0, (r, r, 0.0), 'a', [profile for k in range(8) for profile in ((0.135, -half+0.01+0.045*k), (0.155, -half+0.0325+0.045*k))]+[(0.135, half-0.01)], 16)])]


def tool_chest(s, b):
    wide, high, deep = 0.66, 0.42, 0.40
    drawers = [(0.03, 0.15), (0.16, 0.28), (0.29, 0.39)]
    return [('chest', 'wayfinding_blue', [b.block((0.03, deep), (0.0, high), (-wide/2, wide/2))]),
            ('drawers', 'housing', [b.block((0.012, 0.03), h, (-wide/2+0.02, wide/2-0.02)) for h in drawers]),
            ('grips', 'st_grip', [b.block((0.0, 0.012), (high_edge-0.035, high_edge-0.015), (-0.14, 0.14)) for _, high_edge in drawers])]


def helmet(s, b):
    r, middle = 0.15, 0.19
    ball = [(r*math.cos(t), r*math.sin(t)) for t in (math.radians(d) for d in range(-50, 86, 15))]
    dish = [(0.135*math.sin(t), -0.05-0.115*math.cos(t)) for t in (math.radians(d) for d in (8, 30, 52, 74, 90))]
    return [('shell', 'st_suit', [b.turned(0.0, (0.0, middle, 0.0), 'h', ball, 20)]), ('visor', 'rs_visor', [b.turned(0.0, (0.0, middle+0.015, 0.0), 'u', dish, 18)]),
            ('neck', 'rs_steel', [b.turned(0.0, (0.0, 0.0, 0.0), 'h', [(0.125, 0.0), (0.125, 0.05), (0.105, 0.08)], 20)])]


def gloves(s, b):
    hands = (-0.085, 0.085)
    finger = lambda a, d, top: b.rod([(0.03, 0.20, a+d), (0.02, top, a+1.25*d)], 0.013, 6)
    return [('hands', 'st_suit', [b.block((0.008, 0.052), (0.10, 0.21), (a-0.048, a+0.048)) for a in hands] + [finger(a, d, top) for a in hands for d, top in ((-0.036, 0.285), (-0.012, 0.305), (0.012, 0.30), (0.036, 0.27))]
             + [b.rod([(0.03, 0.13, a+math.copysign(0.04, -a)), (0.02, 0.19, a+math.copysign(0.072, -a))], 0.014, 6) for a in hands]),
            ('cuffs', 'rs_steel', [b.turned(0.0, (0.05, 0.0, a), 'h', [(0.05, 0.0), (0.05, 0.03)], 14) for a in hands]), ('wrists', 'st_grip', [b.turned(0.0, (0.05, 0.0, a), 'h', [(0.042, 0.03), (0.040, 0.10)], 12) for a in hands])]


def suit_gas(s, b):
    """The suit's reserve bottle at its true size (data/eva_suit.toml)."""
    return [('bottle', 'rs_air', [b.turned(0.0, (0.0, 0.0, 0.0), 'h', [(0.035, 0.0), (0.05, 0.02), (0.05, 0.28), (0.018, 0.33)], 16)]), ('band', 'rs_oxygen', [b.turned(0.0, (0.0, 0.0, 0.0), 'h', [(0.0515, 0.22), (0.0515, 0.26)], 16)]),
            ('tap', 'rs_steel', [b.turned(0.0, (0.0, 0.0, 0.0), 'h', [(0.016, 0.33), (0.016, 0.36), (0.032, 0.36), (0.032, 0.38)], 10)])]


def suit_seals(s, b):
    return [('rings', 'st_seal', [b.hoop(0.0, (0.022*k, 0.13, 0.0), 'u', r, 0.008, 20, 4) for k, r in enumerate((0.122, 0.095, 0.068, 0.041))])]


def suit_battery(s, b):
    return [('case', 'st_suit', [b.block((0.02, 0.17), (0.0, 0.28), (-0.11, 0.11))]), ('poles', 'ra7_copper', [b.block((0.008, 0.02), (0.20, 0.25), (a-0.02, a+0.02)) for a in (-0.06, 0.06)]),
            ('grip', 'st_grip', [b.rod([(0.06, 0.28, -0.07), (0.06, 0.33, -0.05), (0.06, 0.33, 0.05), (0.06, 0.28, 0.07)], 0.010, 6)]), ('band', 'safety_orange', [b.block((0.016, 0.02), (0.06, 0.10), (-0.11, 0.11))])]


def wrench(s, b):
    return [('shaft', 'rs_steel', [b.block((0.0, 0.016), (0.10, 0.32), (-0.016, 0.016)), b.hoop(0.0, (0.008, 0.055, 0.0), 'u', 0.042, 0.013, 12, 4), b.block((0.0, 0.016), (0.31, 0.36), (-0.05, 0.05)),
                                   *[b.slab(0.0, (0.008, 0.385, way*0.043), (0.016, 0.07, 0.026)) for way in (-1, 1)]])]


def driver(s, b):
    return [('body', 'wayfinding_blue', [b.turned(0.0, (0.05, 0.26, 0.0), 'a', [(0.030, -0.10), (0.042, -0.08), (0.042, 0.06), (0.028, 0.09)], 12), b.block((0.03, 0.07), (0.07, 0.24), (-0.075, -0.025))]),
            ('battery', 'st_grip', [b.block((0.01, 0.09), (0.0, 0.07), (-0.10, 0.02))]), ('bit', 'rs_steel', [b.turned(0.0, (0.05, 0.26, 0.0), 'a', [(0.022, 0.09), (0.016, 0.12), (0.006, 0.12), (0.006, 0.17)], 8)])]


def cutter(s, b):
    joint = 0.27
    return [('grips', 'safety_orange', [b.rod([(0.015, 0.012, way*0.11), (0.015, 0.16, way*0.075)], 0.014, 6) for way in (-1, 1)]), ('arms', 'rs_steel', [b.rod([(0.015, 0.16, way*0.075), (0.015, joint, 0.0)], 0.010, 6) for way in (-1, 1)]),
            ('blades', 'rs_steel', [b.turned(0.0, (0.015, joint, 0.0), 'u', [(0.026, -0.015), (0.026, 0.015)], 10), *[b.slab(0.0, (0.015, joint+0.055, way*0.027), (0.014, 0.10, 0.030)) for way in (-1, 1)]])]


def tape(s, b):
    return [('roll', 'rs_steel', [b.hoop(0.0, (0.03, 0.09, 0.0), 'u', 0.066, 0.024, 20, 4)]), ('core', 'st_core', [b.hoop(0.0, (0.03, 0.09, 0.0), 'u', 0.040, 0.005, 16, 4)])]


def lamp(s, b):
    half = 0.32
    return [('tube', 'st_pleat', [b.turned(0.0, (0.03, 0.05, 0.0), 'a', [(0.026, -half+0.03), (0.026, half-0.03)], 10)]), ('back', 'housing', [b.block((0.0, 0.06), (0.0, 0.03), (-half+0.03, half-0.03))]),
            ('ends', 'st_grip', [b.block((0.0, 0.06), (0.0, 0.08), ends) for ends in ((-half, -half+0.03), (half-0.03, half))])]


PARTS = {part.__name__: part for part in (
    water_pump, fan, air_wheel, membrane, circuit_cards, hose, converter, cooling_pump, shield_piece, trace_filter, valve, hatch_seal, dust_filter, battery, leak_plate, foam, cable,
    tool_chest, helmet, gloves, suit_gas, suit_seals, suit_battery, wrench, driver, cutter, tape, lamp)}


def standing_parts(s):
    """Every part set down in its place: (spare, number, cell, pieces in the cell, their extent)."""
    for spare in pd.params(s, spare_places.PACK)['spares']:
        cell, pieces = spare_places.Cell(s, *spare['cell']), PARTS[spare['id']](s, spare_places.Bench())
        u, h, a = spare_places.extent([solid for _, _, solids in pieces for solid in solids])
        for number, (at_a, at_u, lift) in enumerate(spare['places'], 1):
            shift = at_u-u[0], lift-h[0], at_a-(a[0]+a[1])/2
            moved = [(name, material, [([tuple(x+d for x, d in zip(p, shift)) for p in vs], fs) for vs, fs in solids]) for name, material, solids in pieces]
            yield spare, number, cell, moved, [(low+d, high+d) for (low, high), d in zip((u, h, a), shift)]


class Stock:
    def __init__(self, s):
        self.q, self.s, self.elements, self.b = pd.params(s, spare_places.PACK), s, [], spare_places.Bench()

    def add(self, family, name, material, cell, solids):
        vs, fs = joined([cell.solid(*solid) for solid in solids])
        self.elements.append(pd.element(ASM, family, f'SPN_STORE_{family}_{name}', material, 'ENGINEERING_FLEXIBLE', FUNCTION, vs, fs))

    def board_u(self, cell, deepest_u):
        """Front of the board that stands close behind a shelf's parts."""
        return min(deepest_u+0.004, cell.deep-self.q['back_board_m'])

    def bed(self, cell, board_u):
        q, side = self.q, cell.half_free
        self.add('Places', f'bed_{cell.name}', 'st_foam', cell, [self.b.block((0.012, board_u), (0.0, q['bed_m']-0.002), (-side, side)),
                                                                self.b.block((board_u, board_u+0.006), (0.0, cell.high-0.02), (-side, side))])

    def empty_place(self, spare, number, cell, size, pieces, board_u):
        """The bright shadow that the part hides, under it and on the board behind it, and the block under a part of the second row."""
        q, (u, h, a) = self.q, size
        inset = lambda ends, share: (ends[0]+(ends[1]-ends[0])*share, ends[1]-(ends[1]-ends[0])*share)
        key = f"{spare['id']}_{number}"
        if h[0] > q['bed_m']+spare_places.TOUCH_M:
            self.add('Places', f'step_{key}', 'st_foam', cell, [self.b.block(u, (q['bed_m'], h[0]-0.002), inset(a, 0.12))])
        solids = [vs for _, _, drawn in pieces for vs, _ in drawn]
        traced = solids if spare.get('traced') else [[p for vs in solids for p in vs]]
        shadows = [spare_places.shadow(spare_places.outline([(p[1], p[2]) for p in vs]), board_u, spare.get('hollow', 0.0)) for vs in traced]
        self.add('Places', f'shadow_{key}', 'safety_orange', cell, [self.b.block(inset(u, 0.25), (h[0]-0.002, h[0]-0.0005), inset(a, 0.25)), *shadows])

    def latches(self, spare, number, cell, size):
        u, h, a = size
        middle, top = (u[0]+u[1])/2, h[0]+0.6*(h[1]-h[0])
        sides = [(a[0]-LATCH_M, a[0]), (a[1], a[1]+LATCH_M)]
        key = f"{spare['id']}_{number}"
        self.add('Latches', f'posts_{key}', 'st_grip', cell, [self.b.block((middle-0.014, middle+0.014), (self.q['bed_m']-0.002, top-0.05), side) for side in sides])
        self.add('Latches', f'jaws_{key}', 'housing', cell, [self.b.block((middle-0.018, middle+0.018), (top-0.05, top), side) for side in sides])

    def label(self, spare, cell):
        q, title = self.q, spare['title']
        middle, half = sum(place[0] for place in spare['places'])/len(spare['places']), 0.0135*len(title)+0.02
        self.add('Labels', spare['id'], 'placard', cell, [self.b.block((0.006, 0.0095), (0.0, 0.052), (middle-half, middle+half))])
        self.elements.append(pd.lettering(ASM, 'Lettering', f"SPN_STORE_{spare['id']}", 'gasket', FUNCTION, title, cell.world((0.0055, 0.026, middle)), cell.direction((0.0, 0.0, -1.0)), cell.direction((0.0, 1.0, 0.0)), q['name_height_m'], curve_steps=2))

    def net(self, cell):
        """Real cords across one shelf; the nets of a bay hang together and open as one."""
        q, side, r = self.q, cell.half_free, self.q['net_cord_m']/2
        along, up = (max(2, round(length/q['net_mesh_m'])) for length in (2*side, cell.high))
        bay = '_'.join(map(str, cell.key[:3]))
        cords = [pd.rod((0.003, 0.0, -side+2*side*k/along), (0.003, cell.high-CORD_END_GAP_M, -side+2*side*k/along), r, CORD_SIDES) for k in range(along+1)]
        cords += [pd.rod((0.003, cell.high*k/up, -side), (0.003, cell.high*k/up, side), r, CORD_SIDES) for k in range(1, up)]
        self.add(f'Net_{bay}', str(cell.key[3]), 'st_cord', cell, cords)


@pd.builder(ASM)
def stocked_racks(s):
    stock, standing = Stock(s), list(standing_parts(s))
    cells = {cell.key: cell for _, _, cell, _, _ in standing}
    boards = {key: stock.board_u(cell, max(size[0][1] for _, _, other, _, size in standing if other.key == key)) for key, cell in cells.items()}
    for spare, number, cell, pieces, size in standing:
        family = spare_places.family(spare, number)
        for name, material, solids in pieces:
            stock.add(family, name, material, cell, solids)
        stock.empty_place(spare, number, cell, size, pieces, boards[cell.key])
        stock.latches(spare, number, cell, size)
        if number == 1:
            stock.label(spare, cell)
    for key, cell in cells.items():
        stock.bed(cell, boards[key])
        stock.net(cell)
    return stock.elements


pd.CHECKS[ASM] = lambda s, elements: spare_places.failures(s, {(spare['id'], number): size for spare, number, _, _, size in standing_parts(s)})
