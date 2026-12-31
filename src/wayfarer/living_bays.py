"""The galley and the long table of ring A and the wash rooms of both rings (issues #388, #390): their common bay frame, the physics each room shows, the places the crew
routines can use and the document the walk reads. Standard library only.

A place in a bay is (u, height, along): metres forward of the ring's centreline, above the corridor floor and round the ring from the bay's middle.

    python3 src/wayfarer/living_bays.py      # print the document and the numbers behind the rooms
"""
import json
import math
import sys
from pathlib import Path

import crew_dynamics
import habitat_ring
import production_detail as pd
import ring_circulation

FILE = 'wf_living_rooms.json'
SCHEMA = 'WF_LIVING_ROOMS'
GALLEY, TABLE, WASH, WASH_B = 'RA.GAL', 'RA.TBL', 'RA.WSH', 'RB.WSH'
RINGS = {1: 'RING_A', 2: 'RING_B'}
G0 = 9.80665
FORWARD = (1.0, 0.0, 0.0)
AIR_KG_M3 = 1.2
AIR_VISCOSITY_PA_S = 1.8e-5
WATER_KG_M3 = 1000.0
FLAT_FOOT_ON_A_CURVED_FLOOR_M = 0.006


# The frame ------------------------------------------------------------------------------------------------------------------------------------

def floor_radius_m(s):
    return ring_circulation.floor_r(s)


def down_at(along_m, radius_m):
    a = along_m/radius_m
    return (0.0, math.cos(a), math.sin(a))


def side_at(along_m, radius_m):
    a = along_m/radius_m
    return (0.0, -math.sin(a), math.cos(a))


def in_bay(radius_m, u, height, along):
    a = along/radius_m
    r = radius_m-height
    return (u, r*math.cos(a)-radius_m, r*math.sin(a))


class Fitting:
    """One upright piece of equipment, square to its own local floor. Its solids are gathered into one element per family and material."""

    def __init__(self, s, assembly, name, along):
        self.spec = s
        self.radius_m, self.assembly, self.name, self.along = floor_radius_m(s), assembly, name, along
        self.down, self.side = down_at(along, self.radius_m), side_at(along, self.radius_m)
        self.solids, self.words = {}, []

    def at(self, u, height, side):
        foot = in_bay(self.radius_m, u, height, self.along)
        return tuple(foot[i]+side*self.side[i] for i in range(3))

    def add(self, family, material, function, solid, bevel=0.0):
        self.solids.setdefault((family, material), []).append((solid, function, bevel))

    def block(self, family, material, function, u, height, side, bevel=0.0):
        middle = self.at(sum(u)/2, sum(height)/2, sum(side)/2)
        self.add(family, material, function, pd.box(middle, (FORWARD, self.down, self.side), (u[1]-u[0], height[1]-height[0], side[1]-side[0])), bevel)

    def bar(self, family, material, function, places, radius, sides=8):
        for a, b in zip(places, places[1:]):
            self.add(family, material, function, pd.rod(self.at(*a), self.at(*b), radius, sides))

    def turned(self, family, material, function, foot, profile, axis='up', sides=20, ring=False):
        """A solid turned about an axis through `foot`: profile [(radius, distance along the axis)], closed by a flat face at both ends, or with `ring`
        closed on itself around an open middle."""
        up = tuple(-x for x in self.down)
        along, e1, e2 = {'up': (up, FORWARD, self.side), 'forward': (FORWARD, self.down, self.side), 'side': (self.side, FORWARD, self.down)}[axis]
        base = self.at(*foot)
        points = [tuple(base[i]+along[i]*reach+radius*(math.cos(2*math.pi*k/sides)*e1[i]+math.sin(2*math.pi*k/sides)*e2[i]) for i in range(3))
                  for radius, reach in profile for k in range(sides)]
        last = (len(profile)-1)*sides
        faces = [(j*sides+k, j*sides+(k+1) % sides, (j+1)*sides+(k+1) % sides, (j+1)*sides+k) for j in range(len(profile)-1) for k in range(sides)]
        ends = [(last+k, last+(k+1) % sides, (k+1) % sides, k) for k in range(sides)] if ring else [tuple(range(sides-1, -1, -1)), tuple(range(last, last+sides))]
        self.add(family, material, function, (points, faces+ends))

    def arc(self, family, material, function, u, height, along, step=0.45):
        """A block that follows the floor's curve between two places along the ring."""
        r = self.radius_m
        n = max(1, math.ceil((along[1]-along[0])/step))
        points = [in_bay(r, x, h, along[0]+(along[1]-along[0])*k/n) for k in range(n+1) for x, h in ((u[0], height[1]), (u[1], height[1]), (u[1], height[0]), (u[0], height[0]))]
        faces = [(4*k+i, 4*k+(i+1) % 4, 4*k+4+(i+1) % 4, 4*k+4+i) for k in range(n) for i in range(4)]
        self.add(family, material, function, (points, faces+[(3, 2, 1, 0), (4*n, 4*n+1, 4*n+2, 4*n+3)]))

    def label(self, material, function, text, u, height, side, letters):
        """Words on a face that looks at the corridor, read upright from there."""
        self.words.append(pd.lettering(self.assembly, 'labels', f'{self.name}_Label_{len(self.words)+1}', material, function, text, self.at(u, height, side),
                                       tuple(-x for x in self.side), tuple(-x for x in self.down), letters, curve_steps=2))

    def elements(self):
        out = []
        for (family, material), rows in self.solids.items():
            points, faces = [], []
            for (vs, fs), _, _ in rows:
                faces += [tuple(len(points)+i for i in f) for f in fs]
                points += vs
            out.append(pd.element(self.assembly, family, f'{self.name}_{family}_{material}', material, 'ENGINEERING_FLEXIBLE',
                                  '; '.join(dict.fromkeys(row[1] for row in rows)), points, faces, bevel=max(row[2] for row in rows)))
        return out+self.words


def clear_of_the_bay(s, pack, elements):
    """Every point behind the front's leaves and their housing, before the grab rail and under the ceiling."""
    q, r, wrong = pd.params(s, pack), floor_radius_m(s), []
    for e in elements:
        for x, y, z in [e['centre']] if 'text' in e else e['vs']:
            height = r-math.hypot(r+y, z)
            along = r*math.atan2(z, r+y)
            if not (q['clear_u_m'][0]-1e-6 <= x <= q['clear_u_m'][1]+1e-6 and -FLAT_FOOT_ON_A_CURVED_FLOOR_M <= height <= q['clear_height_m']+1e-6 and abs(along) <= q['clear_length_m']/2+1e-6):
                wrong.append(f"{e['name']}: stands out of the bay's clear space at u {x:.3f}, height {height:.3f}, along {along:.3f} m")
                break
    return wrong


# What falls in a spinning ring ----------------------------------------------------------------------------------------------------------------

def spin_rad_s(s):
    return habitat_ring.omega(s)


def falls(s, from_height_m, to_height_m, share=1.0, ring=1):
    """(height, metres round the ring toward growing angles) after `share` of the fall of a thing let go at rest in a ring: it flies straight on and
    the floor overtakes it, so it always lands behind its own "straight down". Ring A turns toward growing angles, ring B the other way."""
    top, bottom, rate = floor_radius_m(s)-from_height_m, floor_radius_m(s)-to_height_m, spin_rad_s(s)
    turned = share*math.sqrt((bottom/top)**2-1)
    radius = top*math.sqrt(1+turned**2)
    return floor_radius_m(s)-radius, crew_dynamics.ring_sign(s, ring-1)*(math.atan(turned)-turned)*radius


def drops_fall(s, from_height_m, to_height_m, drop_m, step_s=0.0005):
    """Where a round drop lands beside straight down when the ring's air, which turns with it, holds it back (Schiller-Naumann drag)."""
    rate, top, bottom = spin_rad_s(s), floor_radius_m(s)-from_height_m, floor_radius_m(s)-to_height_m
    mass, face = WATER_KG_M3*math.pi*drop_m**3/6, math.pi*drop_m**2/4
    x, y, vx, vy, t = top, 0.0, 0.0, rate*top, 0.0
    while math.hypot(x, y) < bottom:
        wx, wy = vx+rate*y, vy-rate*x
        speed = math.hypot(wx, wy)
        reynolds = max(AIR_KG_M3*speed*drop_m/AIR_VISCOSITY_PA_S, 1e-6)
        pull = 0.5*AIR_KG_M3*face*speed*max(24/reynolds*(1+0.15*reynolds**0.687), 0.44)/mass
        vx, vy = vx-pull*wx*step_s, vy-pull*wy*step_s
        x, y, t = x+vx*step_s, y+vy*step_s, t+step_s
    return dict(lands_m=(math.atan2(y, x)-rate*t)*bottom, after_s=t)


def felt_g(s, height_m):
    return spin_rad_s(s)**2*(floor_radius_m(s)-height_m)/G0


# The table that turns with "down" -------------------------------------------------------------------------------------------------------------

def cradle_stations(q):
    """Middles of the table's cradles along the ring: two blocks with a way through between them."""
    each, pitch = q['cradles']//2, q['cradle_pitch_m']
    block = [(k-(each-1)/2)*pitch for k in range(each)]
    beside = q['way_through_m']/2+each*pitch/2+q['post_m']/2
    return [-beside+x for x in block]+[beside+x for x in block]


def pivot(q):
    return q['pivot_u_m'], q['pivot_height_m']


def turned_about_the_pivot(q, u, height, share):
    """(u, height) of a point of a cradle after a share of the quarter turn that takes its floor from the ring's to the shut front."""
    pu, ph = pivot(q)
    a = share*math.pi/2
    du, dh = u-pu, height-ph
    return pu+du*math.cos(a)+dh*math.sin(a), ph-du*math.sin(a)+dh*math.cos(a)


def cradle_loads(q):
    """Newtons on one trunnion and on the lock pin with a cradle's two seats taken, and with one of them empty."""
    push = q['thrust_g']*G0
    return dict(trunnion_N=round((q['cradle_kg']+2*q['person_kg'])*push/2), one_sided_moment_Nm=round(q['person_kg']*q['seat_from_pivot_m']*push),
                lock_pin_N=round(q['person_kg']*q['seat_from_pivot_m']*push/q['lock_radius_m']))


def pin_stress_mpa(newtons, diameter_m, stands_out_m):
    """Hand check of a round pin in single shear that stands out between its two holes: (shear, bending), before joints and fatigue."""
    return newtons/(math.pi*diameter_m**2/4)/1e6, newtons*stands_out_m/2/(math.pi*diameter_m**3/32)/1e6


# Places for the crew --------------------------------------------------------------------------------------------------------------------------

BACK_U_M = 0.30
CREW_PLACES = [
    dict(id='galley_pot', name='soup pot', room=GALLEY, stand=(BACK_U_M, 0.80), faces=(1, 0), lasts_s=32.0, sits=False,
         doing='I am stirring the soup. The pot is clamped, and the clamp stays shut.', why='When the engines burn, this wall is the ceiling.',
         acts=[dict(hand='r', hold='level_bar', to=dict(x=0.86, height_m=1.13, z=0.82), radius_m=0.010, sweep_m=(0.03, 0.0, 0.05), every_s=2.4, from_s=1.0, to_s=30.0)]),
    dict(id='galley_prep', name='cutting board', room=GALLEY, stand=(BACK_U_M, -0.80), faces=(1, 0), lasts_s=30.0, sits=False,
         doing='I am cutting vegetables from the ring farm.', why='Crumbs go into the board\'s tray. Loose ones would float when the ring stops.',
         acts=[dict(hand='r', hold='top', to=dict(x=0.86, height_m=0.97, z=-0.70), sweep_m=(0.0, 0.02, 0.05), every_s=1.4, from_s=1.0, to_s=28.0),
               dict(hand='l', hold='top', to=dict(x=0.86, height_m=0.96, z=-0.96), from_s=1.0, to_s=28.0)]),
    dict(id='galley_bowls', name='bowl rack', room=GALLEY, stand=(BACK_U_M, 2.30), faces=(1, 0), lasts_s=20.0, sits=False,
         doing='I am counting the bowls. Twelve out, twelve back.', why='A bowl left on the table would fall to the front when the engines start.',
         acts=[dict(hand='l', hold='wall', to=dict(x=0.99, height_m=1.45, z=2.20), from_s=1.0, to_s=18.0)]),
    dict(id='wash_basin', name='wash basin', room=WASH, stand=(0.40, 0.30), faces=(1, 0), lasts_s=22.0, sits=False,
         doing='I am washing my hands. The water leans a little to the side.', why='It falls straight. The floor is what turns.',
         acts=[dict(hand='r', hold='top', to=dict(x=0.98, height_m=0.93, z=0.36), from_s=1.0, to_s=20.0), dict(hand='l', hold='top', to=dict(x=0.98, height_m=0.93, z=0.20), from_s=1.0, to_s=20.0)]),
    dict(id='wash_folding', name='folding counter', room=WASH, stand=(0.40, -1.50), faces=(1, 0), lasts_s=30.0, sits=False,
         doing='I am folding towels while the machine waits.', why='It only spins while the door to the berths is shut. People sleep there.',
         acts=[dict(hand='r', hold='top', to=dict(x=0.88, height_m=0.99, z=-1.40), sweep_m=(0.04, 0.0, 0.06), every_s=2.8, from_s=1.0, to_s=28.0),
               dict(hand='l', hold='top', to=dict(x=0.88, height_m=0.99, z=-1.64), sweep_m=(0.04, 0.0, -0.06), every_s=2.8, from_s=1.0, to_s=28.0)]),
]


def seats(s):
    """The twelve places at the table as duties: the same words for every seat, nobody's own."""
    q = pd.params(s, pack_of(s, TABLE))
    out = []
    for k, along in enumerate(cradle_stations(q), 1):
        for side, faces in ((-1, (1, 0)), (1, (-1, 0))):
            u = q['pivot_u_m']+side*q['seat_from_pivot_m']
            between_two_seats = along+q['cradle_pitch_m']/2
            out.append(dict(id=f"table_{k}_{'corridor' if side < 0 else 'wall'}", name='long table', room=TABLE, by=[(u, between_two_seats)], stand=(u, along), faces=faces, lasts_s=40.0, sits=True,
                            doing='I am eating. There are twelve places, and none of them is mine.', why='The table bends with the floor, so every bowl stands level.', acts=[]))
    return out


def pack_of(s, assembly):
    return pd.pack_assemblies(s)[assembly]['pack']


def bay_angle_deg(s, assembly):
    return int(pd.pack_assemblies(s)[assembly]['anchor'].rsplit('.', 1)[1])


def ring_of(s, assembly):
    return int(pd.pack_assemblies(s)[assembly]['anchor'].rsplit('.', 2)[1])


def in_ring(s, room, u, height, along):
    middle, r = math.radians(bay_angle_deg(s, room)), floor_radius_m(s)
    return ring_circulation.radial(u, r-height, middle+along/r)


def in_ship(s, room, u, height, along):
    return [round(v, 5) for v in ring_circulation.at_index(s, ring_of(s, room), in_ring(s, room, u, height, along))]


def direction_in_ship(s, room, along, u, up, side):
    angle = math.radians(bay_angle_deg(s, room))+along/floor_radius_m(s)
    return [round(v, 5) for v in ring_circulation.at_index(s, ring_of(s, room), ring_circulation.sector_dir(angle, (u, -up, side)), False)]


def crew_place(s, duty):
    """A duty in the form crew_routines writes, but for the way on to the next one, which depends on the round it joins."""
    import crew_routines
    room, along = duty['room'], duty['stand'][1]
    on_the_floor = [*duty.get('by', []), duty['stand']]
    from_the_lane = [(crew_routines.lane_x_m(s), on_the_floor[0][1]), *on_the_floor]
    acts = []
    for act in duty['acts']:
        hold, mirror, to = crew_routines.HOLDS[act['hold']], 1.0 if act['hand'] == 'r' else -1.0, act['to']
        turned = lambda v: direction_in_ship(s, room, to['z'], *_body_to_bay(duty['faces'], v[0]*mirror, v[1], v[2]))
        row = dict(hand=act['hand'], kind=hold['kind'], at_m=in_ship(s, room, to['x'], to['height_m'], to['z']), fingers=_unit(turned(hold['fingers'])), palm=_unit(turned(hold['palm'])),
                   from_s=act['from_s'], to_s=act['to_s'], radius_m=act.get('radius_m', 0.0))
        if 'sweep_m' in act:
            row |= dict(sweep_m=direction_in_ship(s, room, to['z'], *act['sweep_m']), every_s=act['every_s'])
        acts.append(row)
    return dict(id=duty['id'], name=duty['name'], room=room, lasts_s=duty['lasts_s'], sits=duty['sits'], doing=duty['doing'], why=duty['why'],
                faces=direction_in_ship(s, room, along, duty['faces'][0], 0.0, duty['faces'][1]),
                from_passage_m=[in_ship(s, room, u, 0.0, beside) for u, beside in from_the_lane], acts=acts, hands_seen_from_m=list(crew_routines.HANDS_SEEN_FROM_M))


def _body_to_bay(faces, left, up, ahead):
    import crew_routines
    u, down, side = crew_routines.in_sector(faces, left, up, ahead)
    return u, -down, side


def _unit(v):
    n = math.sqrt(sum(x*x for x in v))
    return [round(x/n, 5) for x in v]


# The document ---------------------------------------------------------------------------------------------------------------------------------

def spill(s, room, u, from_height_m, to_height_m, along, node):
    height, beside = falls(s, from_height_m, to_height_m, ring=ring_of(s, room))
    return dict(node=node, from_m=in_ship(s, room, u, from_height_m, along), straight_down_m=in_ship(s, room, u, to_height_m, along),
                lands_m=in_ship(s, room, u, to_height_m, along+beside), beside_m=round(abs(beside), 4), catch_radius_m=round(floor_radius_m(s)-to_height_m, 5))


def rooms_of_ring_a(s):
    rooms = {}
    if pd.enabled(s, GALLEY):
        q = pd.params(s, pack_of(s, GALLEY))
        rooms['galley'] = dict(use_at_m=in_ship(s, GALLEY, 0.45, 1.2, q['pour_along_m']),
                               pour=spill(s, GALLEY, q['pour_u_m'], q['spout_height_m'], q['bowl_soup_height_m'], q['pour_along_m'], pd.object_name(GALLEY, 'soup')))
    if pd.enabled(s, TABLE):
        q = pd.params(s, pack_of(s, TABLE))
        pu, ph = pivot(q)
        rooms['table'] = dict(use_at_m=in_ship(s, TABLE, 0.0, 1.0, 0.0), turns_in_s=q['turns_in_s'], swings_m=q['swing_m'],
                              cradles=[dict(node=pd.object_name(TABLE, f'cradle_{k}'), bowls=pd.object_name(TABLE, f'bowls_{k}'), pivot_m=in_ship(s, TABLE, pu, ph, along),
                                            axis=direction_in_ship(s, TABLE, along, 0.0, 0.0, 1.0)) for k, along in enumerate(cradle_stations(q), 1)])
    if pd.enabled(s, WASH):
        rooms['wash'] = wash_room(s, WASH, pd.params(s, pack_of(s, WASH)))
    return rooms


def rooms_of_ring_b(s):
    if not pd.enabled(s, WASH_B):
        return {}
    import pack_ring_b_survival
    return {'wash': wash_room(s, WASH_B, pack_ring_b_survival.params(s, WASH_B))}


def wash_room(s, room, q):
    return dict(shower=dict(use_at_m=in_ship(s, room, 0.30, 1.2, q['shower_along_m']+q['shower_use_beside_m']),
                            **spill(s, room, q['shower_u_m'], q['shower_head_height_m'], q['tray_height_m'], q['shower_along_m'], pd.object_name(room, 'rain'))),
                washer=dict(use_at_m=in_ship(s, room, 0.45, 1.0, q['washer_along_m'][1]), quiet_door=q['quiet_door'], turns_per_s=q['shown_turns_per_s'], runs_s=q['runs_s'],
                            drums=[dict(node=pd.object_name(room, f'drum_{k}'), middle_m=in_ship(s, room, q['drum_u_m'], q['drum_height_m'], along),
                                        axis=direction_in_ship(s, room, along, 1.0, 0.0, 0.0)) for k, along in enumerate(q['washer_along_m'], 1)]))


def document(s):
    """What the walk shows in the switched-on rooms; {} while all of them are off."""
    rings = {ring: rooms for ring, rooms in ((RINGS[1], rooms_of_ring_a(s)), (RINGS[2], rooms_of_ring_b(s))) if rooms}
    if not rings:
        return {}
    in_ring_b = [dict(duty, id=f"{duty['id']}_b", room=WASH_B) for duty in CREW_PLACES if duty['room'] == WASH]
    places = [crew_place(s, duty) for duty in CREW_PLACES+(seats(s) if pd.enabled(s, TABLE) else [])+in_ring_b if pd.enabled(s, duty['room'])]
    return dict(schema=SCHEMA, version=2, status='PROTOTYPE', note='Rooms of the rings at half weight. Places for roles, not persons.', rings=rings, crew_places=places)


def write(s, path):
    """Whether there was anything to write."""
    doc = document(s)
    if doc:
        Path(path).write_text(json.dumps(doc, indent=1, ensure_ascii=False)+'\n')
    return bool(doc)


def numbers(s):
    galley, table, wash = (pd.params(s, pack_of(s, a)) for a in (GALLEY, TABLE, WASH))
    pour = galley['spout_height_m'], galley['bowl_soup_height_m']
    rain = wash['shower_head_height_m'], wash['tray_height_m']
    reach = max(abs(x) for x in cradle_stations(table))
    return dict(spin_rad_s=round(spin_rad_s(s), 5), felt_g=dict(floor=round(felt_g(s, 0.0), 4), counter=round(felt_g(s, 0.9), 4), shower_head=round(felt_g(s, rain[0]), 4)),
                soup_beside_m=round(-falls(s, *pour)[1], 4), soup_from_m=round(pour[0]-pour[1], 3),
                shower_beside_m=round(-falls(s, *rain)[1], 4), shower_drops_beside_m={f'{mm:g} mm': round(-drops_fall(s, *rain, mm/1000)['lands_m'], 4) for mm in (1.5, 2.0, 4.0)},
                floor_bends_m_at_the_last_cradle=round(floor_radius_m(s)*(1-math.cos(reach/floor_radius_m(s))), 4),
                tilt_deg_between_first_and_last_cradle=round(math.degrees(2*reach/floor_radius_m(s)), 2), cradle_loads=cradle_loads(table))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from spec import load
    spec = load()[0]
    for q in spec['detail_packs'].values():
        if set(q['assembly']) & {GALLEY, TABLE, WASH, WASH_B}:
            q['pack']['enabled'] = True
    print(json.dumps(document(spec), indent=1, ensure_ascii=False))
    print(json.dumps(numbers(spec), indent=1), file=sys.stderr)
