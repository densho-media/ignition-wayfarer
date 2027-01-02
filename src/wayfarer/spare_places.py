"""SPARE-PLACES: where the ship's spare parts stand in the two racks of the storeroom (docs/MODULES.md, pack spine_storeroom; issue #453).

A shelf cell has the coordinates of a ring room seen from the aisle: u into the rack from its front face, h from the shelf towards the bow, a to the
visitor's left, metres. So the builders of the ring packs draw here unchanged. Standard library only.
"""
import math

import production_detail as pd
import ring_rooms
import storeroom

PACK = 'spine_storeroom'
G0 = 9.80665
THRUST_G = 1.5
TOUCH_M = 0.001
SHADOW_SHARE = 0.72
HOLLOW_SHADOW_SHARE = 0.96
SHADOW_THICK_M = 0.0015


class Bench(ring_rooms.Room):
    """A flat drawing board: points come out as (u, h, a), before the part is set down in its place. It keeps what a ring pack draws on it."""

    def __init__(self):
        self.floor_r = math.inf
        self.drawn = {}

    def add(self, family, name, material, *solids, bevel=0.0):
        self.drawn[family, name] = material, list(solids)

    def text(self, *_, **__):
        pass

    def piece(self, family, name, number=None):
        material, solids = self.drawn[family, name]
        return name, material, solids if number is None else [solids[number]]

    def axes(self, a):
        return (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)

    def point(self, u, h, a):
        return u, h, a

    def block(self, u, h, a):
        return [(x, y, z) for x in u for y in h for z in a], pd.BOX_FACES


class Cell:
    """One shelf cell, named by row, segment of the row, bay and shelf as storeroom.fixtures counts them."""

    def __init__(self, s, row, segment, bay, shelf):
        station, q = storeroom.station(s), storeroom.table(s)
        name, near_u, far_u, segments = next(r for r in storeroom.rows(s) if r[0] == row)
        first_t, last_t = segments[segment-1]
        bays = max(1, math.ceil((last_t-first_t)/q['bay_max_m']-1e-9))
        levels = q['shelf_levels_m']+[station['H']]
        self.s, self.row, self.key = s, row, (row, segment, bay, shelf)
        self.name = f'{row}_{segment}_{bay}_{shelf}'
        self.wide = (last_t-first_t)/bays
        self.deep = far_u-near_u
        self.middle_t = first_t+self.wide*(bay-0.5)
        self.shelf_x = station['xf']+levels[shelf-1]+q['shelf_thickness_m']
        self.high = levels[shelf]-levels[shelf-1]-q['shelf_thickness_m']
        self.way = 1 if row == 'Outer' else -1
        self.front_u = near_u if row == 'Outer' else far_u
        self.half_free = self.wide/2-2*q['upright_radius_m']-TOUCH_M

    def world(self, p):
        u, h, a = p
        return storeroom.world(self.s, self.shelf_x+h, self.front_u+self.way*u, self.middle_t+self.way*a)

    def direction(self, p):
        origin = self.world((0.0, 0.0, 0.0))
        return tuple(x-o for x, o in zip(self.world(p), origin))

    def solid(self, vs, fs):
        points = [self.world(p) for p in vs]
        return points, pd.outward(points, fs)


def cells(s):
    """Every shelf cell of both racks."""
    out = []
    shelves = range(1, len(storeroom.table(s)['shelf_levels_m'])+1)
    for row, _, _, segments in storeroom.rows(s):
        for segment, (first_t, last_t) in enumerate(segments, 1):
            bays = max(1, math.ceil((last_t-first_t)/storeroom.table(s)['bay_max_m']-1e-9))
            out += [Cell(s, row, segment, bay, shelf) for bay in range(1, bays+1) for shelf in shelves]
    return out


def drone_cells(s):
    """Cells that hold a drone's cassette."""
    return {(d['row'], d['segment'], d.get('bay', 1), shelf) for d in s['drones']['stations'] if d['anchor'] == 'storeroom' for shelf in d['shelves']}


def front_plate_kg_m2(s):
    """Weight of the front layers' plates for each square metre."""
    import front_facing
    import shield_plates
    return front_facing.whole_plate_mass_kg(s)/shield_plates.whole_area_m2(s)


def each_kg(s, spare):
    if 'front_plate_side_m' in spare:
        return front_plate_kg_m2(s)*1.5*math.sqrt(3)*spare['front_plate_side_m']**2
    return spare['each_kg']


def family(spare, number):
    """The object that leaves the shelf when the part is taken."""
    name = '_'.join(word.capitalize() for word in spare['id'].split('_'))
    return f'{name}_{number}'


def contents(s):
    """The stock: one row for each part that can be taken, with the object that shows it, its weight, its place and what it mends."""
    q = pd.params(s, PACK)
    assembly = next(iter(s['detail_packs'][PACK]['assembly']))
    out = []
    for spare in q['spares']:
        cell = Cell(s, *spare['cell'])
        for number, (a, u, lift) in enumerate(spare['places'], 1):
            out.append(dict(id=f"{spare['id']}_{number}", spare=spare['id'], title=spare['title'], node=pd.object_name(assembly, family(spare, number)),
                            cell=cell.name, kg=each_kg(s, spare), mends=spare['mends'], at_m=cell.world((u, lift, a))))
    return out


def extent(solids):
    points = [p for vs, _ in solids for p in vs]
    return [(min(p[i] for p in points), max(p[i] for p in points)) for i in range(3)]


def outline(points):
    """The convex outline of flat points, in order round it."""
    points = sorted({(round(x, 4), round(y, 4)) for x, y in points})
    def half(ordered):
        chain = []
        for p in ordered:
            while len(chain) > 1 and (chain[-1][0]-chain[-2][0])*(p[1]-chain[-2][1]) <= (chain[-1][1]-chain[-2][1])*(p[0]-chain[-2][0]):
                chain.pop()
            chain.append(p)
        return chain[:-1]
    return half(points)+half(points[::-1])


def shadow(edge, at_u, hollow):
    """A part's outline on the board behind it, a little smaller than the part; hollow leaves that share of it open, as a ring does."""
    middle = [(min(p[i] for p in edge)+max(p[i] for p in edge))/2 for i in (0, 1)]
    ring = lambda u, share: [(u, *(m+(x-m)*share for m, x in zip(middle, p))) for p in edge]
    n, full = len(edge), SHADOW_SHARE if not hollow else HOLLOW_SHADOW_SHARE
    front, back = at_u-SHADOW_THICK_M, at_u
    turn = range(n)
    if not hollow:
        return ring(front, full)+ring(back, full), [tuple(turn), tuple(range(2*n-1, n-1, -1))]+[(k, n+k, n+(k+1) % n, (k+1) % n) for k in turn]
    loops = ring(front, full)+ring(back, full)+ring(back, hollow)+ring(front, hollow)
    return loops, [(n*j+k, n*((j+1) % 4)+k, n*((j+1) % 4)+(k+1) % n, n*j+(k+1) % n) for j in range(4) for k in turn]


def overlap(one, other):
    return all(p[0] < q[1]-TOUCH_M and p[1] > q[0]+TOUCH_M for p, q in zip(one, other))


def failures(s, standing):
    """What is wrong with the stock. standing: {(spare id, number): extent in its cell}."""
    q, out = pd.params(s, PACK), []
    taken = drone_cells(s)
    by_cell = {}
    for spare in q['spares']:
        cell, kg = Cell(s, *spare['cell']), each_kg(s, spare)
        if cell.key in taken:
            out.append(f"{spare['id']}: a drone's cassette stands in {cell.name}")
        if kg >= q['heavy_from_kg'] and cell.key[3] != 1:
            out.append(f"{spare['id']}: {kg:.0f} kg belong on the shelf at the aft wall")
        load_N = kg*THRUST_G*G0/q['latches_per_part']
        if load_N > q['latch_rated_N']:
            out.append(f"{spare['id']}: each latch carries {load_N:.0f} N under thrust")
        for number in range(1, len(spare['places'])+1):
            u, h, a = size = standing[spare['id'], number]
            if u[0] < q['behind_net_m']-TOUCH_M or u[1] > cell.deep-q['back_board_m']+TOUCH_M or h[0] < q['bed_m']-TOUCH_M or h[1] > cell.high or max(-a[0], a[1]) > cell.half_free:
                out.append(f"{spare['id']} {number}: leaves {cell.name}: u {u[0]:.3f} to {u[1]:.3f}, h {h[0]:.3f} to {h[1]:.3f}, a {a[0]:.3f} to {a[1]:.3f}")
            out += [f"{spare['id']} {number} stands in {name}" for name, other in by_cell.get(cell.key, []) if overlap(size, other)]
            if math.hypot(*sorted(high-low for low, high in size)[:2]) >= storeroom.table(s)['port_clear_m']:
                out.append(f"{spare['id']}: does not pass the storeroom's hatch")
            by_cell.setdefault(cell.key, []).append((f"{spare['id']} {number}", size))
    mended = {job for spare in q['spares'] for job in spare['mends']}
    return out+[f'nothing mends {job}' for job in q['must_mend'] if job not in mended]
