"""Detail pack spine_refuge (docs/MODULES.md): the storm refuge, where twelve people wait out three days behind twenty centimetres of water.

The water wall is what the room is about, so its cells stay in view between the places, on the forward wall and behind the people. The aft wall is the
floor when the engine pushes: it is a mat, the toilet and the heavy stores stand on it, and every place has a seat that folds down toward it.
Owned with data/detail/spine_refuge.toml.
"""
import math

import human_entry
import production_detail as pd
import refuge_shapes as shape
import survival_fit

PACK, ROOM = 'spine_refuge', 'SPINE.REFUGE'
FUNCTION = 'storm refuge: twelve people wait three days behind the water wall'
G0 = 9.80665
LITHIUM_HYDROXIDE_PER_CO2 = 1.089
WATER_KG_L = 1.0
CABINET = 'rf_cabinet'


class Refuge:
    def __init__(self, s):
        self.q = pd.params(s, PACK)
        built = human_entry.refuge_station(s)
        self.aft, self.forward = built['cavity_x0'], built['cavity_x1']
        self.middle_x, self.inner_r, self.outer_r = built['x'], built['inner'], built['pressure']
        self.flat_face_r = self.outer_r*math.cos(math.pi/self.q['wall']['flat_faces'])
        self.hoops_x, self.seats_deg = built['hoop_x'], [math.degrees(a) for a in built['anchors']]
        self.racks = {item['name'].removeprefix('Survival_Refuge_'): item for item in survival_fit.refuge(s)}
        rack = self.racks['Service_Rack_Aft']
        self.gap, self.depth = rack['world_centre'][0]-rack['size'][0]/2-self.aft, rack['size'][0]
        self.elements = []

    def add(self, family, name, material, *solids, bevel=0.0):
        self.elements.append(pd.element(ROOM, family, f'SPINE_REFUGE_{family}_{name}', material, 'ENGINEERING_FLEXIBLE', FUNCTION, *shape.merged(solids), bevel))

    def text(self, name, text, angle_deg, x, t, r, height, facing, material='gasket'):
        along, around, out = shape.axes(angle_deg)
        minus = lambda v: tuple(-c for c in v)
        right, up = {'forward': (minus(around), out), 'aft': (around, out), 'inward': (minus(around), along), 'outward': (around, along)}[facing]
        self.elements.append(pd.lettering(ROOM, 'Lettering', f'SPINE_REFUGE_{name}', material, FUNCTION, text, shape.at(angle_deg, x, t, r), right, up, height, curve_steps=2))


class Box:
    """One box at an end wall: depth d counts from the wall into the room, whichever end it is."""
    def __init__(self, room, end, angle_deg, family):
        self.room, self.end, self.angle, self.family = room, end, angle_deg, family
        self.half, (self.r0, self.r1) = room.q['box']['half_width_m'], room.q['box']['radii_m']

    def x(self, d):
        return self.room.aft+self.room.gap+d if self.end == 'aft' else self.room.forward-self.room.gap-d

    def span(self, d0, d1):
        return tuple(sorted((self.x(d0), self.x(d1))))

    def block(self, d, t, r):
        return shape.box(self.angle, self.span(*d), t, r)

    def tube(self, points, radius, sides=8):
        return shape.tube(self.angle, [(self.x(d), t, r) for d, t, r in points], radius, sides)

    def round_to_the_room(self, t, r, profile, sides=20):
        sign = 1 if self.end == 'aft' else -1
        return shape.turned(self.angle, (self.x(0.0), t, r), 'x', [(radius, sign*d) for radius, d in profile], sides)

    def hoop(self, d, t, r, radius, tube_radius, axis='x', sides=24):
        return shape.hoop(self.angle, (self.x(d), t, r), axis, radius, tube_radius, sides)

    def add(self, name, material, *solids, bevel=0.0):
        self.room.add(self.family, name, material, *solids, bevel=bevel)

    def carcass(self, back=0.006, side=0.014):
        d = self.room.depth
        self.add('carcass', CABINET, self.block((0.0, back), (-self.half, self.half), (self.r0, self.r1)),
                 *[self.block((back, d), t, (self.r0, self.r1)) for t in ((-self.half, -self.half+side), (self.half-side, self.half))],
                 *[self.block((back, d), (-self.half+side, self.half-side), r) for r in ((self.r0, self.r0+side), (self.r1-side, self.r1))])

    def grab_bar(self, r, t0=-0.16, t1=0.16):
        d = self.room.depth
        self.add('grab_bar', 'safety_orange', self.tube([(d-0.01, t0, r), (d+0.045, t0, r), (d+0.045, t1, r), (d-0.01, t1, r)], 0.011))

    def name(self, title, t, r, d=None):
        d = self.room.depth if d is None else d
        height = self.room.q['name_height_m']
        half = 0.36*height*len(title)+0.02
        self.room.add('Name_Plates', f'{self.family}_{self.end}', 'placard', self.block((d, d+0.004), (t-half, t+half), (r-0.75*height, r+0.75*height)))
        self.room.text(f'{self.family}_{self.end}_name', title, self.angle, self.x(d+0.005), t, r, height, 'forward' if self.end == 'aft' else 'aft')


def grid(count, pitch):
    return [pitch*(k-(count-1)/2) for k in range(count)]


def water_wall(room):
    """The shield's own water behind a clear skin, cell by cell. Lamps and the lock's door keep their places."""
    q, rows = room.q['wall'], {'rf_water': [], 'rf_water_deep': [], 'rf_water_light': []}
    keys = list(rows)
    shade = lambda i, j, k: keys[(3*i+5*j*j+7*k+i*j) % 11 % 3]
    x0, x1 = room.aft+0.06, room.forward-0.10
    step = (x1-x0)/q['cells_along']
    cylinder = lambda x, angle, r: shape.at(angle, x, 0.0, r)
    frames = []
    for k in range(12):
        middle, lamp = 30.0*k, 1.7 if k % 2 == 0 else 0.25
        for side, (a0, a1) in enumerate(((middle-8.4, middle-lamp), (middle+lamp, middle+8.4))):
            for i in range(q['cells_along']):
                solid = shape.cell(cylinder, (x0+step*i+0.008, x0+step*(i+1)-0.008), (a0+0.15, a1-0.15), q['back_radius_m'], q['skin_radius_m'], q['bulge_radius_m'])
                rows[shade(i, side, k)].append(solid)
        frames += [shape.shell((x0, x1), (2.850, 2.874), (middle+e-0.22, middle+e+0.22)) for e in (-8.6, 8.6)]
        frames += [shape.shell((x-0.006, x+0.006), (2.850, 2.874), (middle-8.6, middle+8.6)) for x in (x0, x1)]
    ends = end_wall_cells(room)
    for (i, j, k), solid in ends:
        rows[shade(i, j, k)].append(solid)
    for key, solids in rows.items():
        room.add('Water_Wall', key.removeprefix('rf_'), key, *solids)
    room.add('Water_Wall_Frame', 'bars', 'rf_frame', *frames)


def end_wall_cells(room):
    first, last = room.q['wall']['free_for_the_lock_deg']
    face = room.forward
    disc = lambda r, angle, depth: shape.at(angle, face-depth, 0.0, r)
    cells = []
    radii = (1.99, 2.25, 2.51, 2.77)
    for k in range(36):
        a0 = 10.0*k
        if first-9.0 < a0 < last:
            continue
        cells += [((i, 1, k), shape.cell(disc, (radii[i]+0.007, radii[i+1]-0.007), (a0+0.22, a0+9.78), 0.001, 0.007, 0.022)) for i in range(3)]
    return cells


def floor(room):
    """The aft wall underfoot while the engine pushes."""
    x = (room.aft+0.001, room.aft+0.018)
    room.add('Floor_Mat', 'mat', 'rf_mat', *[shape.shell(x, (1.99, 2.87), (30.0*k+0.3, 30.0*k+29.7)) for k in range(12)])
    loops = [30.0*k+side for k in range(12) for side in (-3.0, 3.0)]
    room.add('Floor_Mat', 'foot_loops', 'rf_strap', *[shape.tube(a, [(x[1]-0.004, -0.06, 2.16), (x[1]+0.05, -0.04, 2.16), (x[1]+0.05, 0.04, 2.16), (x[1]-0.004, 0.06, 2.16)], 0.007, 6) for a in loops])


def place(room, number, angle_deg):
    q = room.q['place']
    family = 'Places_At_The_Lock' if angle_deg in q['at_the_lock_deg'] else 'Places'
    tone = 'rf_oat' if number % 2 else 'rf_clay'
    half = q['half_width_m']
    foot, shoulder, head = (room.aft+q[k] for k in ('foot_x_m', 'shoulder_x_m', 'head_x_m'))
    backs = [(-half, -0.035), (0.035, half)]
    seat = (room.aft+q['seat_height_m'], room.aft+q['seat_height_m']+q['seat_length_m'])
    room.add('Backrests', f'pads_{number}', 'rf_felt', *[shape.box(angle_deg, (seat[1]+0.03, head+0.14), t, (2.820, 2.857)) for t in backs], bevel=0.008)
    swung = room.q['seats_folded_down']
    plates = [(shape.box(angle_deg, (seat[0]-0.03, seat[0]), t, (2.857-q['seat_length_m'], 2.857)) if swung else shape.box(angle_deg, seat, t, (2.825, 2.853))) for t in backs]
    room.add('Seats', f'plates_{number}', 'rf_frame', *plates, bevel=0.006)
    stays = [(t, [(seat[0]-0.01, t, 2.49), (seat[1]+0.12, t, 2.847)] if swung else [(seat[1], t, 2.850), (seat[1]+0.03, t, 2.850)]) for t in (-half+0.02, half-0.02)]
    room.add('Seats', f'stays_{number}', 'safety_orange', *[shape.tube(angle_deg, points, 0.006, 6) for _, points in stays])
    if not swung:
        bag(room, family, number, angle_deg, tone, foot, shoulder, head)
    beside = half+0.065
    lamp_x = room.forward-0.20
    room.add('Reading_Lamps', f'stalk_{number}', 'rf_strap', shape.tube(angle_deg, [(lamp_x, beside-0.03, 2.844), (lamp_x, beside-0.03, 2.81), (lamp_x-0.05, beside-0.05, 2.78)], 0.008, 6))
    room.add('Reading_Lamps', f'glass_{number}', 'rf_lamp', shape.turned(angle_deg, (lamp_x-0.05, beside-0.05, 2.775), 'r', [(0.022, -0.012), (0.032, 0.0), (0.022, 0.012)], 12))
    room.add('Name_Plates', f'place_{number}', 'placard', shape.box(angle_deg, (head+0.155, head+0.235), (-0.20, -0.10), (2.858, 2.862)))
    room.text(f'place_{number}', str(number), angle_deg, head+0.195, -0.15, 2.857, 0.06, 'inward')


def bag(room, family, number, angle_deg, tone, foot, shoulder, head):
    """A sleeping bag that hangs on the place's rail: it holds a sleeper without weight and by the rail when the engine pushes."""
    q = room.q['place']
    middle, half, deep = q['middle_radius_m'], q['half_width_m'], q['half_depth_m']
    lobes = 8
    length = shoulder-foot
    grown = lambda f: 0.72+0.28*math.sin(math.pi/2*min(1.0, 1.5*f))
    ripple = lambda f: 1.0-0.055*(1-abs(math.sin(math.pi*lobes*f)))
    sections = [(foot, 0.0, middle+0.05, 0.13, 0.10)]
    for k in range(1, 3*lobes):
        f = k/(3*lobes)
        wide, thick = half*grown(f)*ripple(f), deep*grown(f)*ripple(f)
        sections.append((foot+length*f, 0.0, middle+deep-thick, wide, thick))
    sections.append((shoulder, 0.0, middle, half, deep))
    room.add(family, f'bag_{number}', tone, shape.soft(angle_deg, sections, 16))
    room.add(family, f'inside_{number}', 'rf_dark', shape.soft(angle_deg, [(shoulder-0.01, 0.0, middle, half-0.045, deep-0.045), (shoulder+0.003, 0.0, middle, half-0.045, deep-0.045)], 16))
    room.add(family, f'lining_{number}', 'rf_linen', opening(angle_deg, shoulder, middle, half, deep),
             shape.soft(angle_deg, [(shoulder-0.05, 0.0, middle+0.155, half-0.02, 0.055), (shoulder+0.1, 0.0, middle+0.160, half-0.02, 0.050), (head-0.06, 0.0, middle+0.160, half-0.05, 0.048), (head, 0.0, middle+0.175, half-0.13, 0.030)], 16),
             shape.soft(angle_deg, [(head-0.28, 0.0, middle+0.075, 0.10, 0.030), (head-0.24, 0.0, middle+0.070, 0.17, 0.055), (head-0.12, 0.0, middle+0.070, 0.17, 0.055), (head-0.08, 0.0, middle+0.075, 0.10, 0.030)], 16))
    crests = [(x, 0.0, r-b-0.002) for x, _, r, _, b in sections[4::3]]
    room.add(family, f'zip_{number}', 'rf_strap', shape.tube(angle_deg, crests, 0.007, 6))
    room.add(family, f'hand_loops_{number}', 'safety_orange', *[shape.tube(angle_deg, [(x, side*(half-0.01), middle+0.06), (x, side*(half+0.045), middle+0.03), (x+0.13, side*(half+0.045), middle+0.03), (x+0.13, side*(half-0.01), middle+0.06)], 0.009, 6) for side in (-1, 1) for x in (foot+0.95,)])
    bands = (foot+0.52, foot+1.16)
    room.add(family, f'straps_{number}', 'rf_strap', *[shape.soft(angle_deg, [(x-0.022, 0.0, middle, half+0.004, deep+0.004), (x+0.022, 0.0, middle, half+0.004, deep+0.004)], 16) for x in bands])
    room.add(family, f'buckles_{number}', 'safety_orange', *[shape.box(angle_deg, (x-0.03, x+0.03), (0.05, 0.11), (middle-deep-0.018, middle-deep+0.004)) for x in bands], bevel=0.004)


def opening(angle_deg, x, middle_r, half, deep):
    """The turned-down edge of a sleeping bag."""
    sides, power = 16, 2.0/shape.SUPERELLIPSE
    bend = lambda v: math.copysign(abs(v)**power, v)
    edge = lambda k, inward, along: shape.at(angle_deg, x+along, (half-inward)*bend(math.cos(math.tau*k/sides)), middle_r+(deep-inward)*bend(math.sin(math.tau*k/sides)))
    section = ((-0.030, -0.008), (-0.004, -0.012), (0.014, 0.010), (0.014, 0.030), (0.002, 0.048), (-0.010, 0.040))
    return shape.skinned([[edge(k, inward, along) for along, inward in section] for k in range(sides)], closed=True)


def air_unit(room, angle_deg):
    unit = Box(room, 'aft', angle_deg, 'Air_Unit')
    q, d = room.q['stores'], room.depth
    unit.carcass()
    width, tall, long = q['cartridge_m']
    columns, rows = grid(q['cartridges'][0], width+0.004), grid(q['cartridges'][1], tall-0.002)
    middle_r, cartridge_t = (unit.r0+unit.r1)/2, 0.155
    room.add('Air_Cartridges', 'cans', 'rf_cartridge', *[unit.block((d-long, d-0.004), (cartridge_t+t-width/2+0.004, cartridge_t+t+width/2-0.004), (middle_r+r-tall/2+0.005, middle_r+r+tall/2-0.005)) for t in columns for r in rows], bevel=0.006)
    room.add('Air_Cartridges', 'pulls', 'rf_strap', *[unit.tube([(d-0.006, cartridge_t+t-0.03, middle_r+r), (d+0.016, cartridge_t+t-0.02, middle_r+r), (d+0.016, cartridge_t+t+0.02, middle_r+r), (d-0.006, cartridge_t+t+0.03, middle_r+r)], 0.006, 6) for t in columns for r in rows])
    fan_t, fan_r = -0.325, middle_r-0.10
    unit.add('throat', 'rf_dark', unit.block((d-0.16, d-0.05), (-0.48, -0.17), (unit.r0+0.02, unit.r1-0.02)))
    room.add('Air_Fan', 'wheel', 'rf_steel', *[fan_blade(unit, fan_t, fan_r, math.tau*k/7) for k in range(7)], unit.round_to_the_room(fan_t, fan_r, [(0.034, d-0.05), (0.034, d-0.02), (0.015, d-0.012)], 14))
    unit.add('fan_guard', 'rf_strap', *[unit.hoop(d-0.004, fan_t, fan_r, radius, 0.004) for radius in (0.05, 0.085, 0.12)], *[unit.tube([(d-0.004, fan_t, fan_r-0.135), (d-0.004, fan_t, fan_r+0.135)], 0.004, 6), unit.tube([(d-0.004, fan_t-0.135, fan_r), (d-0.004, fan_t+0.135, fan_r)], 0.004, 6)])
    unit.add('fan_ring', CABINET, unit.hoop(d-0.008, fan_t, fan_r, 0.142, 0.012, sides=28))
    unit.grab_bar(unit.r1-0.045, -0.44, -0.21)
    unit.name('AIR', -0.325, unit.r1-0.13, d-0.05)
    duct_t, duct_r = -0.300, 2.780
    duct_x = room.aft+0.17
    ring_x, ring_r = room.forward-0.055, 2.815
    room.add('Fresh_Air', 'duct', 'rf_bottle', shape.tube(angle_deg, [(duct_x, duct_t, unit.r1-0.01), (duct_x, duct_t, duct_r), (ring_x, duct_t, duct_r)], 0.036, 12), shape.turned(angle_deg, (duct_x, duct_t, duct_r), 't', [(0.036, -0.036), (0.036, 0.036)], 12))
    room.add('Fresh_Air', 'ring', 'rf_bottle', shape.bow(ring_x, ring_r, (0.0, 360.0), 0.030, 5.0, 10))
    room.add('Fresh_Air', 'nozzles', 'rf_frame', *[nozzle(a, ring_x, ring_r) for a in room.seats_deg])


def fan_blade(unit, t, r, turn):
    d = unit.room.depth
    c, s = math.cos(turn), math.sin(turn)
    corner = lambda radius, across, depth: shape.at(unit.angle, unit.x(depth), t+radius*c-across*s, r+radius*s+across*c)
    section = lambda radius, across: [corner(radius, -across, d-0.046), corner(radius, across, d-0.022), corner(radius, across, d-0.018), corner(radius, -across, d-0.042)]
    return shape.skinned([section(0.03, 0.014), section(0.125, 0.040)])


def nozzle(angle_deg, x, r):
    """Blows along a sleeper's face: without weight, breath stays where it is."""
    circle = lambda along, out, radius: [shape.at(angle_deg, along+radius*math.sin(math.tau*k/12)*0.55, 0.16+radius*math.cos(math.tau*k/12), out+radius*math.sin(math.tau*k/12)*0.83) for k in range(12)]
    return shape.skinned([circle(x-0.01, r-0.005, 0.020), circle(x-0.07, r-0.045, 0.018), circle(x-0.10, r-0.065, 0.034)])


def oxygen(room, angle_deg):
    box = Box(room, 'aft', angle_deg, 'Oxygen_Bottles')
    q, d = room.q['stores'], room.depth
    outer = q['bottle_bore_m']/2+0.0045
    layers, rows = q['bottles']
    depths = [0.008+outer+(2*outer+0.003)*k for k in range(layers)]
    places = [(depth, (box.r0+box.r1)/2+r) for depth in depths for r in grid(rows, 2*outer+0.0025)]
    half = q['bottle_length_m']/2
    bottle = lambda depth, r, profile: shape.turned(angle_deg, (box.x(depth), -0.02, r), 't', profile, 18)
    box.add('bottles', 'rf_bottle', *[bottle(depth, r, [(0.030, -half-0.025), (outer*0.8, -half-0.010), (outer, -half+0.02), (outer, half-0.06)]) for depth, r in places])
    box.add('shoulders', 'rf_oxygen', *[bottle(depth, r, [(outer, half-0.06), (outer, half-0.02), (outer*0.8, half+0.010), (0.030, half+0.025), (0.016, half+0.035), (0.016, half+0.055)]) for depth, r in places])
    valve_t = -0.02+half+0.045
    box.add('manifold', 'rf_steel', *[box.tube([(depth, valve_t, box.r0+0.02), (depth, valve_t, box.r1-0.01)], 0.008) for depth in depths], *[shape.turned(angle_deg, (box.x(depths[-1]), valve_t, r), 'x', [(0.020, 0.008), (0.020, 0.022)], 10) for depth, r in places if depth == depths[-1]])
    box.add('bands', 'rf_strap', *[box.block((0.004, d-0.002), (t-0.02, t+0.02), r) for t in (-0.27, 0.17) for r in ((box.r0-0.004, box.r0), (box.r1, box.r1+0.004))], *[box.block((d-0.002, d+0.004), (t-0.02, t+0.02), (box.r0-0.004, box.r1+0.004)) for t in (-0.27, 0.17)])
    box.add('fixing', 'frame_structural', *[box.block((0.0, 0.006), (t-0.05, t+0.05), (box.r0-0.03, box.r1+0.03)) for t in (-0.27, 0.17)])
    room.add('Oxygen_Line', 'line', 'rf_oxygen', shape.bow(room.aft+0.045, 2.035, (angle_deg-room.seats_deg[0]*4+19.0, angle_deg-13.0), 0.012, 4.0), box.tube([(0.025, 0.462, box.r1-0.02), (0.025, 0.462, 2.03)], 0.010))
    box.name('OXYGEN', -0.05, (box.r0+box.r1)/2, d+0.004)


def food(room, end, angle_deg):
    """One carton holds a day's food for one person; half of them at each end."""
    locker = Box(room, end, angle_deg, 'Food')
    q, d = room.q['stores'], room.depth
    locker.carcass()
    wide, tall, long = q['food_carton_m']
    columns, rows = grid(q['food_cartons'][0], wide+0.008), grid(q['food_cartons'][1], tall+0.007)
    middle = (locker.r0+locker.r1)/2
    tones = {'rf_linen': [], 'rf_oat': [], 'rf_cartridge': []}
    stripes = []
    for i, t in enumerate(columns):
        for j, r in enumerate(rows):
            list(tones.values())[(i+2*j+(end == 'aft')) % 3].append(locker.block((d-0.012-long, d-0.012), (t-wide/2, t+wide/2), (middle+r-tall/2, middle+r+tall/2)))
            stripes.append(locker.block((d-0.012, d-0.010), (t-wide/2, t+wide/2), (middle+r-0.065, middle+r-0.045)))
    for tone, solids in tones.items():
        locker.add(f'cartons_{end}_{tone}', tone, *solids, bevel=0.005)
    locker.add(f'stripes_{end}', 'rf_clay', *stripes)
    net = [locker.tube([(d-0.002, t, locker.r0+0.01), (d-0.002, t, locker.r1-0.01)], 0.0035, 5) for t in grid(7, 0.155)]
    net += [locker.tube([(d-0.002, -0.49, middle+r), (d-0.002, 0.49, middle+r)], 0.0035, 5) for r in (-0.19, 0.0, 0.19)]
    locker.add(f'net_{end}', 'rf_strap', *net)
    locker.grab_bar(locker.r1-0.01)
    if end == 'forward':
        fixings(locker)
    locker.name('FOOD', 0.0, middle-0.19+0.10, d+0.002)


def fixings(box):
    """What hangs from the forward wall is bolted to it."""
    rows = range(box.room.q['hanging']['fixings_each']//2)
    box.add(f'fixings_{box.end}', 'safety_orange', *[box.block((0.0, 0.02), t, (box.r0+0.10+0.34*k, box.r0+0.18+0.34*k)) for k in rows for t in ((-box.half-0.035, -box.half), (box.half, box.half+0.035))])


def water(room, angle_deg):
    store = Box(room, 'forward', angle_deg, 'Drinking_Water')
    q, d = room.q['stores'], room.depth
    store.carcass()
    outer, half = q['tank_bore_m']/2+0.004, q['tank_length_m']/2
    middle, depth = (store.r0+store.r1)/2-0.01, 0.006+q['tank_bore_m']/2+0.008
    places = grid(q['tanks'], 2*outer+0.012)
    tank = lambda t, profile: shape.turned(angle_deg, (store.x(depth), t-0.03, middle), 'r', profile, 22)
    store.add('tanks', 'rf_water_light', *[tank(t, [(outer*0.35, -half-0.028), (outer*0.8, -half-0.015), (outer, -half+0.01), (outer, half-0.01), (outer*0.8, half+0.015), (outer*0.35, half+0.028)]) for t in places])
    store.add('bands', 'rf_frame', *[tank(t, [(outer+0.003, along-0.012), (outer+0.003, along+0.012)]) for t in places for along in (-0.15, 0.15)])
    tap_t = 0.45
    store.add('pipe', 'rf_steel', store.tube([(d-0.03, tap_t, store.r0+0.03), (d-0.03, tap_t, store.r1-0.03)], 0.010))
    store.add('taps', 'rf_steel', *[shape.turned(angle_deg, (store.x(d-0.03), tap_t, r), 'x', [(0.018, -0.040), (0.018, 0.0)], 12) for r in (1.50, 1.65, 1.80)])
    store.add('mouthpieces', 'rf_amber', *[shape.turned(angle_deg, (store.x(d-0.03), tap_t, r), 'x', [(0.010, -0.085), (0.013, -0.040)], 10) for r in (1.50, 1.65, 1.80)])
    store.grab_bar(store.r1-0.01)
    fixings(store)
    store.name('WATER', -0.03, middle, d+0.002)


def toilet(room, angle_deg):
    """It stands on the aft wall, so that one sits on it while the engine pushes. Bars and loops hold a person without weight."""
    wc = Box(room, 'aft', angle_deg, 'Toilet')
    d, seat_t, seat_r = room.depth, -0.10, 1.62
    wc.add('body', CABINET, wc.block((0.0, d-0.06), (-0.46, 0.14), (wc.r0+0.01, wc.r1-0.01)), bevel=0.025)
    wc.add('bowl', 'rf_bottle', wc.round_to_the_room(seat_t, seat_r, [(0.19, d-0.062), (0.205, d-0.02), (0.185, d-0.012)], 28))
    wc.add('seat', 'rf_dark', wc.hoop(d-0.008, seat_t, seat_r, 0.150, 0.026, sides=28))
    wc.add('opening', 'rf_strap', wc.round_to_the_room(seat_t, seat_r, [(0.125, d-0.014), (0.125, d-0.010)], 28))
    wc.add('canister', 'rf_bottle', shape.turned(angle_deg, (wc.x(0.16), 0.32, 1.65), 'r', [(0.10, -0.27), (0.13, -0.24), (0.13, 0.20), (0.10, 0.23)], 20))
    wc.add('canister_lid', 'rf_amber', shape.turned(angle_deg, (wc.x(0.16), 0.32, 1.65), 'r', [(0.105, 0.23), (0.105, 0.26)], 20))
    wc.add('hose', 'rf_strap', wc.tube([(0.16, 0.19, 1.86), (0.27, 0.16, 1.87), (0.30, 0.12, 1.80), (0.29, 0.13, 1.66)], 0.014, 8))
    wc.add('funnel', 'rf_amber', shape.turned(angle_deg, (wc.x(0.29), 0.13, 1.64), 'r', [(0.032, -0.05), (0.014, 0.02)], 12))
    wc.add('thigh_bars', 'safety_orange', *[wc.tube([(d-0.07, t, 1.44), (d+0.10, t, 1.44), (d+0.10, t, 1.70)], 0.012) for t in (-0.36, 0.15)])
    wc.add('foot_loops', 'rf_strap', *[wc.tube([(0.0, seat_t+t-0.06, 2.06), (0.05, seat_t+t-0.04, 2.06), (0.05, seat_t+t+0.04, 2.06), (0.0, seat_t+t+0.06, 2.06)], 0.007, 6) for t in (-0.15, 0.15)])
    wc.name('TOILET', seat_t, wc.r1-0.055, d-0.06)
    screens(room, angle_deg)


def screens(room, angle_deg):
    """Two soft screens pulled out from the aft wall, as far as the way round the spine allows."""
    first, last = room.aft+0.03, room.q['free']['way_round_x_m'][0]-0.03
    folds = 16
    for side in (-1, 1):
        t = side*0.545
        wave = [(first+(last-first)*k/folds, t+side*(0.010 if k % 2 else -0.010)) for k in range(folds+1)]
        ends = [[shape.at(angle_deg, x, y-side*0.002, 1.34), shape.at(angle_deg, x, y+side*0.002, 1.34), shape.at(angle_deg, x, y+side*0.002, 2.12), shape.at(angle_deg, x, y-side*0.002, 2.12)] for x, y in wave]
        room.add('Toilet_Screens', f'cloth_{side+2}', 'rf_linen', shape.skinned(ends))
        room.add('Toilet_Screens', f'bars_{side+2}', 'rf_steel', shape.tube(angle_deg, [(last, t, 1.335), (last, t, 2.125)], 0.009), *[shape.tube(angle_deg, [(room.aft+0.002, t, r), (last, t, r)], 0.006, 6) for r in (1.335, 2.125)])


def built_racks(room):
    """Doors for the boxes the ship already has at 180 and 240 degrees."""
    for name, rack in room.racks.items():
        kind, _, end = name.rpartition('_')
        if kind not in ('Service_Rack', 'Energy_Store'):
            continue
        angle = math.degrees(math.atan2(rack['world_centre'][2], rack['world_centre'][1])) % 360.0
        r0, r1 = (room_r+math.hypot(*rack['world_centre'][1:]) for room_r in (-rack['size'][2]/2, rack['size'][2]/2))
        front = Box(room, 'aft' if end == 'Aft' else 'forward', angle, 'Rack_Fronts')
        d, tag = room.depth, name.lower()
        if kind == 'Service_Rack':
            front.add(f'doors_{tag}', CABINET, *[front.block((d+0.001, d+0.014), (t-0.160, t+0.160), (r0+0.012, r1-0.012)) for t in (-0.333, 0.0, 0.333)], bevel=0.005)
            front.add(f'latches_{tag}', 'safety_orange', *[front.block((d+0.014, d+0.026), (t+0.09, t+0.13), ((r0+r1)/2-0.05, (r0+r1)/2+0.05)) for t in (-0.333, 0.0, 0.333)], bevel=0.003)
            front.name('STORES', -0.05, r1-0.09, d+0.014)
        else:
            front.add(f'plate_{tag}', 'panel_machinery', front.block((d+0.001, d+0.010), (-0.495, 0.495), (r0+0.005, r1-0.005)), bevel=0.004)
            front.add(f'cells_{tag}', 'rf_bottle', *[front.block((d+0.010, d+0.022), (t-0.075, t+0.075), (r-0.115, r+0.115)) for t in grid(5, 0.165) for r in ((r0+r1)/2-0.13,)], bevel=0.005)
            front.add(f'charge_{tag}', 'rf_green', *[front.block((d+0.010, d+0.016), (t-0.035, t+0.035), (r1-0.215, r1-0.185)) for t in grid(5, 0.085)])
            front.name('POWER', 0.0, r1-0.09, d+0.010)
    triage = room.racks['Triage_Kit']
    angle = math.degrees(math.atan2(triage['world_centre'][2], triage['world_centre'][1]))
    x, r = triage['world_centre'][0]+triage['size'][0]/2, math.hypot(*triage['world_centre'][1:])
    room.add('First_Aid', 'rescue_cover', 'rf_bottle', shape.box(angle, (x+0.001, x+0.010), (-0.14, 0.14), (r-0.21, r+0.21)), bevel=0.004)
    room.add('First_Aid', 'rescue_cross', 'rf_green', *cross(lambda a, b: shape.box(angle, (x+0.010, x+0.013), a, tuple(r+v for v in b)), 0.10, 0.035))


def cross(block, reach, half):
    return [block((-reach, reach), (-half, half)), block((-half, half), (half, reach)), block((-half, half), (-reach, -half))]


def inner_wall(room):
    """Beside the ship's own panel: radio and dose meter, first aid a step further. Felt covers the wall people lean on."""
    r, panel = room.inner_r, 300.0
    felt_x = (room.hoops_x[0]+0.055, room.hoops_x[1]-0.055)
    room.add('Inner_Wall_Felt', 'felt', 'rf_felt', *[shape.shell(felt_x, (r+0.002, r+0.022), (a+0.5, a+29.5)) for a in range(90, 240, 30)])
    room.add('Inner_Wall_Felt', 'seams', 'rf_clay', *[shape.shell(felt_x, (r+0.002, r+0.018), (a-0.35, a+0.35)) for a in range(90, 241, 30)])
    pocket = (room.middle_x-0.16, room.middle_x+0.16)
    room.add('Pocket', 'books', 'rf_clay', shape.box(195.0, (pocket[0]+0.02, pocket[0]+0.15), (-0.10, 0.09), (r+0.016, r+0.050)), bevel=0.004)
    room.add('Pocket', 'cards', 'rf_water', shape.box(195.0, (pocket[0]+0.18, pocket[0]+0.29), (-0.05, 0.05), (r+0.022, r+0.050)), bevel=0.004)
    room.add('Pocket', 'net', 'rf_strap', *[shape.tube(195.0, [(x, -0.15, r+0.012), (x, -0.11, r+0.055), (x, 0.11, r+0.055), (x, 0.15, r+0.012)], 0.0035, 5) for x in (pocket[0], pocket[0]+0.08, pocket[0]+0.16, pocket[0]+0.24, pocket[1])],
             *[shape.tube(195.0, [(pocket[0], t, r+0.055), (pocket[1], t, r+0.055)], 0.0035, 5) for t in (-0.11, 0.0, 0.11)])
    radio(room, panel, (room.hoops_x[0]+0.055, room.middle_x-0.315), r)
    dose_meter(room, panel, (room.middle_x+0.315, room.hoops_x[1]-0.055), r)
    aid, x = 264.0, room.middle_x
    room.add('First_Aid', 'case', 'rf_bottle', *on_the_inner_wall(room, aid, (x-0.20, x+0.20), 0.15, 0.11), bevel=0.012)
    room.add('First_Aid', 'case_cross', 'rf_green', *cross(lambda a, b: shape.box(aid, tuple(x+v for v in b), a, (r+0.11, r+0.113)), 0.085, 0.029))
    room.add('First_Aid', 'case_latches', 'safety_orange', *[shape.box(aid, (x+e-0.02, x+e+0.02), (0.148, 0.162), (r+0.05, r+0.085)) for e in (-0.11, 0.11)])


def on_the_inner_wall(room, angle_deg, x, half_width, high, skirt=0.02):
    """A flat case on the round wall: it touches in its middle and stands on a skirt along both edges."""
    r = room.inner_r
    foot = math.sqrt(r**2-(half_width-skirt)**2)+0.001
    return [shape.box(angle_deg, x, (-half_width, half_width), (r+0.001, r+high))]+[shape.box(angle_deg, x, t, (foot, r+0.02)) for t in ((-half_width, -half_width+skirt), (half_width-skirt, half_width))]


def radio(room, angle_deg, x, r):
    middle = sum(x)/2
    room.add('Radio', 'case', 'housing', *on_the_inner_wall(room, angle_deg, x, 0.21, 0.070), bevel=0.010)
    room.add('Radio', 'speaker', 'rf_steel', *[shape.box(angle_deg, (middle-0.10+0.025*k, middle-0.09+0.025*k), (-0.19, -0.05), (r+0.070, r+0.073)) for k in range(9)])
    room.add('Radio', 'handset', 'rf_amber', shape.box(angle_deg, (middle-0.10, middle+0.10), (0.00, 0.045), (r+0.078, r+0.100)), *[shape.box(angle_deg, (middle+e-0.03, middle+e+0.03), (-0.008, 0.053), (r+0.070, r+0.100)) for e in (-0.08, 0.08)], bevel=0.008)
    room.add('Radio', 'knob', 'rf_steel', shape.turned(angle_deg, (middle+0.07, 0.14, r+0.070), 'r', [(0.030, 0.0), (0.026, 0.022)], 16))
    room.add('Radio', 'call_lamp', 'rf_lamp', shape.turned(angle_deg, (middle-0.07, 0.14, r+0.070), 'r', [(0.014, 0.0), (0.010, 0.008)], 12))


def dose_meter(room, angle_deg, x, r):
    """A dial with three colours and a hand. It shows no measured value."""
    middle, face = sum(x)/2, r+0.070
    room.add('Dose_Meter', 'case', 'housing', *on_the_inner_wall(room, angle_deg, x, 0.21, 0.070), bevel=0.010)
    room.add('Dose_Meter', 'dial', 'placard', shape.turned(angle_deg, (middle, -0.03, face), 'r', [(0.135, 0.0), (0.135, 0.004)], 32))
    for name, material, first, last in (('low', 'rf_green', -120.0, 20.0), ('watch', 'rf_amber', 24.0, 80.0), ('high', 'rf_red', 84.0, 120.0)):
        arc = [math.radians(first+(last-first)*k/8) for k in range(9)]
        on_dial = lambda radius, a, lift: shape.at(angle_deg, middle+radius*math.cos(a), -0.03+radius*math.sin(a), face+lift)
        room.add('Dose_Meter', name, material, shape.skinned([[on_dial(0.095, a, 0.004), on_dial(0.122, a, 0.004), on_dial(0.122, a, 0.007), on_dial(0.095, a, 0.007)] for a in arc]))
    room.add('Dose_Meter', 'hand', 'rf_dark', shape.tube(angle_deg, [(middle, -0.03, face+0.010), (middle+0.030, -0.110, face+0.010)], 0.005, 6), shape.turned(angle_deg, (middle, -0.03, face+0.004), 'r', [(0.014, 0.0), (0.012, 0.012)], 12))
    room.add('Dose_Meter', 'lamp', 'rf_lamp', shape.turned(angle_deg, (middle, 0.155, face), 'r', [(0.020, 0.0), (0.014, 0.010)], 14))


def wall_pump(room):
    """Stirs the shield's water, so that all of it takes up the room's heat; the dial beside it shows how warm it has become."""
    angle, x0 = 330.0, room.aft+0.002
    room.add('Wall_Pump', 'foot', 'frame_structural', shape.box(angle, (x0, x0+0.012), (-0.17, 0.17), (1.52, 1.94)))
    room.add('Wall_Pump', 'body', 'rf_steel', shape.turned(angle, (x0+0.13, 0.0, 1.73), 'r', [(0.055, -0.13), (0.070, -0.11), (0.070, 0.06), (0.095, 0.065), (0.095, 0.12), (0.06, 0.13)], 20), *[shape.box(angle, (x0+0.012, x0+0.08), (-0.05, 0.05), (r, r+0.02)) for r in (1.64, 1.76)])
    room.add('Wall_Pump', 'pipes', 'rf_water_light', shape.tube(angle, [(x0+0.012, 0.13, 1.58), (x0+0.13, 0.13, 1.58), (x0+0.13, 0.13, 1.82), (x0+0.13, 0.07, 1.82)], 0.020, 12), shape.tube(angle, [(x0+0.13, -0.07, 1.82), (x0+0.13, -0.13, 1.82), (x0+0.012, -0.13, 1.82)], 0.020, 12))
    room.add('Wall_Pump', 'collars', 'rf_amber', *[shape.turned(angle, (x0+0.012, t, r), 'x', [(0.032, 0.0), (0.032, 0.014)], 14) for t, r in ((0.13, 1.58), (-0.13, 1.82))])
    room.add('Wall_Pump', 'dial', 'placard', shape.turned(angle, (x0+0.012, -0.09, 1.60), 'x', [(0.062, 0.0), (0.062, 0.030)], 24))
    room.add('Wall_Pump', 'dial_hand', 'rf_dark', shape.tube(angle, [(x0+0.046, -0.09, 1.60), (x0+0.046, -0.125, 1.635)], 0.004, 6))
    room.add('Wall_Pump', 'dial_cold', 'rf_water_light', shape.box(angle, (x0+0.042, x0+0.044), (-0.135, -0.115), (1.58, 1.62)))
    room.add('Wall_Pump', 'dial_warm', 'rf_red', shape.box(angle, (x0+0.042, x0+0.044), (-0.065, -0.045), (1.58, 1.62)))


def soft_light(room):
    """Opal covers over the ship's six light strips."""
    x = (room.middle_x-0.84, room.middle_x+0.84)
    covers = [60.0*k for k in range(6)]
    room.add('Soft_Light', 'covers', 'rf_lamp', *[shape.shell(x, (2.855, 2.861), (a-1.35, a+1.35), 1.0) for a in covers])
    room.add('Soft_Light', 'rims', 'rf_frame', *[shape.shell(x, (2.852, 2.874), (a+side*1.45-0.10, a+side*1.45+0.10)) for a in covers for side in (-1, 1)])


def furnish(s):
    room = Refuge(s)
    aft, forward = room.q['box']['aft_deg'], room.q['box']['forward_deg']
    water_wall(room)
    floor(room)
    for number, angle in enumerate(room.seats_deg, 1):
        place(room, number, round(angle, 6))
    food(room, 'aft', aft['food'])
    air_unit(room, aft['air'])
    oxygen(room, aft['oxygen'])
    toilet(room, aft['toilet'])
    food(room, 'forward', forward['food'])
    water(room, forward['water'])
    built_racks(room)
    inner_wall(room)
    wall_pump(room)
    soft_light(room)
    return room


def in_the_way_round(free, p):
    return free['way_round_x_m'][0] < p[0] < free['way_round_x_m'][1] and free['way_round_r_m'][0] < math.hypot(p[1], p[2]) < free['way_round_r_m'][1]


def in_the_trunk_doors_swing(free, p):
    """The leaf turns about a line along the ship at its edge, from the port to where it lies open on the inner wall."""
    door = free['trunk_door']
    half, seat = door['leaf_m']/2, door['seat_radius_m']
    across = math.sqrt(max(0.0, half**2-(p[0]-door['x_m'])**2))
    _, t, r = shape.in_frame(0.0, p)
    reach = math.hypot(t-half, r-seat)
    return abs(p[0]-door['x_m']) < half and half-across < reach < half+across and r > seat-half and math.degrees(math.atan2(t, r)) < door['parked_to_deg'] and math.hypot(t, r) > seat


def in_the_lock_doors_swing(room, p):
    """The leaf turns about a line out from the spine, half way between its seat in the forward wall and where it lies open beside it."""
    door = room.q['free']['lock_door']
    half_turn = (door['angle_deg']-door['parked_deg'])/2
    _, t, r = shape.in_frame((door['angle_deg']+door['parked_deg'])/2, p)
    arm, height = door['radius_m']*math.sin(math.radians(half_turn)), door['radius_m']*math.cos(math.radians(half_turn))
    reach = math.hypot(t, room.forward-p[0])
    return (reach-arm)**2+(r-height)**2 < (door['leaf_m']/2)**2


def in_the_way_to_the_lock(room, p):
    door = room.q['free']['lock_door']
    _, t, r = shape.in_frame(door['angle_deg'], p)
    return p[0] > room.forward-door['approach_m'] and math.hypot(t, r-door['radius_m']) < door['clear_m']/2


def litres(bore_m, length_m):
    return 1000.0*math.pi/4*bore_m**2*length_m


def stores_held(q):
    """What the furniture holds, in kilograms."""
    n = lambda key: math.prod(q[key])
    return {'O2': n('bottles')*litres(q['bottle_bore_m'], q['bottle_length_m'])*q['oxygen_kg_l'],
            'LIOH': n('cartridges')*1000.0*math.prod(q['cartridge_m'])*q['lithium_hydroxide_kg_l'],
            'POTABLE': q['tanks']*litres(q['tank_bore_m'], q['tank_length_m'])*WATER_KG_L,
            'RATIONS': 2*n('food_cartons')*1000.0*math.prod(q['food_carton_m'])*q['food_kg_l']}


def stores_needed(q):
    import life_support
    need = {row['id'].removesuffix('_72H_12'): next(v for k, v in row.items() if k != 'id' and isinstance(v, (int, float)))
            for table in life_support.load().values() if isinstance(table, list) for row in table if isinstance(row, dict) and str(row.get('id', '')).endswith('_72H_12')}
    return {'O2': q['oxygen_spare']*need['O2'], 'LIOH': need['CO2']*LITHIUM_HYDROXIDE_PER_CO2/q['lithium_hydroxide_used_share'], 'POTABLE': need['POTABLE'], 'RATIONS': need['RATIONS']}


def failures(s, elements):
    room, out = Refuge(s), []
    q, free = room.q, room.q['free']
    at_the_lock = ('SPINE_REFUGE_Places_At_The_Lock',)
    spaces = (('the way round the spine', lambda p: in_the_way_round(free, p), ()), ('the swing of the trunk door', lambda p: in_the_trunk_doors_swing(free, p), ()),
              ('the swing of the lock door', lambda p: in_the_lock_doors_swing(room, p), at_the_lock), ('the way to the lock door', lambda p: in_the_way_to_the_lock(room, p), ()))
    for e in elements:
        points = [e['centre']] if 'text' in e else list(shape.surface_points(e))
        if any(not (room.inner_r-0.02 <= math.hypot(p[1], p[2]) <= room.flat_face_r and room.aft <= p[0] <= room.forward) for p in points):
            out.append(f"{e['name']} leaves the room")
        out += [f"{e['name']} stands in {name}" for name, inside, allowed in spaces if not e['name'].startswith(allowed or ('-',)) and any(inside(p) for p in points)]
    held, needed = stores_held(q['stores']), stores_needed(q['stores'])
    out += [f'{key}: {held[key]:.1f} kg held, {needed[key]:.1f} kg needed' for key in needed if held[key] < needed[key]]
    hanging = q['hanging']
    for name, load_kg in hanging['loaded_kg'].items():
        each_N = load_kg*hanging['design_g']*G0/hanging['fixings_each']
        if each_N > hanging['fixing_rated_N']:
            out.append(f'Each fixing of the {name} at the forward wall carries {each_N:.0f} N')
    if len(room.seats_deg) != 12:
        out.append(f'{len(room.seats_deg)} places for twelve people')
    return out


pd.builder(ROOM)(lambda s: furnish(s).elements)
pd.CHECKS[ROOM] = failures
