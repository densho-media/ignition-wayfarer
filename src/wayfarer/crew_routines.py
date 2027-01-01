"""The crew's repeating duties in both habitat rings of the walk (issue #244). Standard library only.

Roles, never named persons, each go round their own cycle of work, maintenance and rest. A duty is a standing place, what the hands touch
there and how long it lasts; the way between two duties follows the ring's through-passage and the clear floor of the rooms. Every contact is
read off the fit-out's own elements (production_detail) and written in the vehicle frame at the index pose, like the rig's circuit. The duties in
the opened bays come from rest_places and living_bays by their id (`in_a_bay`);
godot/scripts/excursion/crew_shift.gd works out where everybody is from the ship's clock alone. Duties, times and words are PROTOTYPE.

    python3 src/wayfarer/crew_routines.py      # print the document and what stands in the way of a duty
"""
import json
import math
import sys
from pathlib import Path

FILE = 'wf_crew_routines.json'
SCHEMA = 'WF_CREW_ROUTINES'
WALKS_M_S = 1.18
BODY_RADIUS_M = 0.20
BODY_HEIGHT_M = 1.75
APART_AT_LEAST_M = 0.40
AISLE_Z_M = -0.32
HANDS_SEEN_FROM_M = (0.62, 0.42, -0.10)   # to the working hand's outer side, up and ahead, in the body's own axes
ROOMS = {1: 'BRT', 2: 'WRK', 3: 'GDN'}
FUNCTIONS = {1: 'HABITATION', 2: 'WORK_MEDICAL_OPS', 3: 'LIFE_SUPPORT_GARDEN_COMMON'}

# How a hand meets a thing, in the body's own axes (left, up, ahead): the fingers' direction and the palm's. Mirrored for the left hand.
HOLDS = {
    'upright_bar': dict(kind='GRIP', fingers=(0.55, 0.15, 0.85), palm=(0.80, 0.0, -0.45)),
    'level_bar': dict(kind='GRIP', fingers=(0.0, 0.10, 1.0), palm=(0.0, -1.0, 0.10)),
    'wall': dict(kind='PALM', fingers=(0.15, 0.95, 0.10), palm=(0.0, -0.10, 1.0)),
    'button': dict(kind='TOUCH', fingers=(0.15, 0.95, 0.10), palm=(0.0, -0.10, 1.0)),
    'top': dict(kind='PALM', fingers=(0.10, 0.0, 1.0), palm=(0.0, -1.0, 0.0)),
}


def at(name, x=None, h=None, z=None):
    """A place on a fit-out element: a share 0..1 of its extent along x, height or z, the middle where none is given."""
    return dict(on=name, share=(x, h, z))


def in_a_bay(duty):
    return dict(id=duty, in_a_bay=True)


CREW = [
    dict(id='engineer', role='Engineer', ring=1, starts_s=0.0, duties=[
        dict(id='air_unit', name='air unit', sector=3, by=[(0.72, AISLE_Z_M)], stand=(0.72, -1.56), faces=(1, 0), lasts_s=34.0,
             doing='I am tightening the front of the air unit. It runs day and night, and running machines work their screws loose.',
             why='If this unit stops, nobody notices for hours. That is why I look before it does.',
             acts=[dict(hand='l', hold='upright_bar', to=at('ECLSS_TCC_Handle', h=0.35), radius_m=0.012, from_s=1.0, to_s=31.0),
                   dict(hand='r', hold='level_bar', to=at('ECLSS_O2_Fastener_1'), radius_m=0.012, from_s=3.0, to_s=29.0, wrench_m=0.19, swing_deg=16.0, every_s=2.6)]),
        dict(id='water_unit', name='water unit', sector=3, by=[(0.72, AISLE_Z_M)], stand=(0.72, -0.70), faces=(1, 0), lasts_s=24.0,
             doing='One hand on the water unit: I feel for the pump. A smooth hum is a good pump.',
             why='The water we breathe out comes back here and is cleaned. We drink it again.',
             acts=[dict(hand='r', hold='upright_bar', to=at('ECLSS_H2O_Handle', h=0.6), radius_m=0.012, from_s=1.0, to_s=22.0)]),
        dict(id='fab_filter', name='workshop filter', sector=2, by=[(0.30, AISLE_Z_M), (0.30, -1.36)], stand=(0.86, -1.36), faces=(0, -1), lasts_s=28.0,
             doing='I am seating a clean filter here. It catches the dust from the glove box beside it.',
             why='In a closed ring, dust that gets out stays in the air until something catches it.',
             acts=[dict(hand='r', hold='wall', to=at('Fab_Filter_Band', x=0.25, h=0.7, z=1.0), from_s=1.0, to_s=26.0),
                   dict(hand='l', hold='wall', to=at('Fab_Filter_Band', x=0.95, h=0.4, z=1.0), from_s=2.0, to_s=26.0)]),
        in_a_bay('flywheel'), in_a_bay('cabin_door'), in_a_bay('galley_bowls'),
    ]),
    dict(id='grower', role='Grower', ring=1, starts_s=9.0, duties=[
        dict(id='upper_tray', name='upper trays', sector=3, by=[], stand=(0.30, 0.10), faces=(0, 1), lasts_s=30.0, hands_seen_from_m=(0.42, 0.20, -0.62),
             doing='I am thinning the seedlings. The ones left get the light and the room.',
             why='The lamps stand in for the sun. Out here the plants would never see enough of it.',
             acts=[dict(hand='r', hold='top', to=dict(x=0.52, height_m=1.17, z=0.58), sweep_m=(0.05, 0.0, 0.03), every_s=3.4, from_s=1.0, to_s=28.0),
                   dict(hand='l', hold='top', to=dict(x=0.08, height_m=1.17, z=0.58), sweep_m=(0.0, 0.02, 0.04), every_s=2.2, from_s=2.0, to_s=27.0)]),
        dict(id='table', name='table', sector=3, by=[], stand=(-0.62, 1.19), faces=(-1, 0), lasts_s=30.0, sits=True,
             doing='This is my break. Sit down too, there is room.',
             why='The garden is next to the table on purpose. It is the one green thing in the ring.', acts=[]),
        dict(id='berth', name='berths', sector=1, by=[], stand=(0.16, 0.06), faces=(0, 1), lasts_s=26.0,
             doing='I am making up a berth. Everyone looks after the beds in turn.',
             why='The strap at the head end is for the times the ring stands still and nothing holds you down.',
             acts=[dict(hand='r', hold='top', to=at('Blanket_2', x=0.68, h=1.0, z=0.10), sweep_m=(0.10, 0.0, 0.0), every_s=3.0, from_s=1.0, to_s=24.0),
                   dict(hand='l', hold='top', to=at('Blanket_2', x=0.30, h=1.0, z=0.10), sweep_m=(-0.10, 0.0, 0.0), every_s=3.0, from_s=1.6, to_s=24.0)]),
        in_a_bay('wash_folding'), in_a_bay('table_2_corridor'), in_a_bay('galley_prep'), in_a_bay('galley_pot'),
    ]),
    dict(id='medic_a', role='Medic', ring=1, starts_s=15.0, duties=[
        in_a_bay('bed_straps'), in_a_bay('cabinet'), in_a_bay('wall_bars'), in_a_bay('wash_basin'), in_a_bay('table_5_corridor'),
    ]),
    dict(id='fabricator', role='Fabricator', ring=2, starts_s=4.0, duties=[
        dict(id='glove_box', name='glove box', sector=2, by=[(0.30, AISLE_Z_M), (0.30, -1.36)], stand=(1.28, -1.36), faces=(0, -1), lasts_s=36.0,
             doing='I am finishing a bracket. My hands go in through the two ports, and the dust stays inside.',
             why='We carry material, not every spare part. What breaks is made again here.',
             acts=[dict(hand='l', hold='top', to=at('Fab_Glove_Port_2', h=0.35), from_s=1.0, to_s=34.0, sweep_m=(0.02, 0.0, 0.02), every_s=2.8),
                   dict(hand='r', hold='top', to=at('Fab_Glove_Port_1', h=0.35), from_s=1.4, to_s=34.0, sweep_m=(-0.02, 0.0, 0.02), every_s=2.1)]),
        dict(id='bins', name='parts bins', sector=2, by=[(0.24, AISLE_Z_M)], stand=(1.02, -0.12), faces=(0, -1), lasts_s=22.0,
             doing='I am counting screws. A count that is wrong by one means one is loose somewhere.',
             why='When the ring stops, whatever is not put away floats off.',
             acts=[dict(hand='r', hold='button', to=at('Lab_Bench_Bin_Tab_2', z=1.0), from_s=1.0, to_s=9.0),
                   dict(hand='r', hold='button', to=at('Lab_Bench_Bin_Tab_3', z=1.0), from_s=10.0, to_s=20.0),
                   dict(hand='l', hold='button', to=at('Lab_Bench_Bin_Tab_4', z=1.0), from_s=4.0, to_s=18.0)]),
        dict(id='wash_door', name='wash-room door', sector=1, by=[(0.24, AISLE_Z_M)], stand=(0.94, -0.06), faces=(0, -1), lasts_s=24.0,
             doing='This door sticks. I am feeling where it drags.',
             why='Small repairs are most of my work. They keep the big ones away.',
             acts=[dict(hand='r', hold='upright_bar', to=at('Hygiene_Pull'), radius_m=0.012, from_s=1.0, to_s=22.0),
                   dict(hand='l', hold='wall', to=at('Hygiene_Door', x=0.58, h=0.68, z=1.0), sweep_m=(0.0, 0.10, 0.0), every_s=4.0, from_s=2.0, to_s=21.0)]),
    ]),
    dict(id='medic', role='Medic', ring=2, starts_s=0.0, duties=[
        dict(id='couch', name='treatment couch', sector=2, by=[], stand=(0.20, 0.10), faces=(0, 1), lasts_s=32.0,
             doing='I am checking the straps on the treatment couch. Every one, every day.',
             why='When the engines burn, down is somewhere else. A patient must not slide off then.',
             acts=[dict(hand='r', hold='top', to=at('Med_Strap_2', h=1.0, z=0.12), sweep_m=(0.0, 0.0, 0.05), every_s=3.2, from_s=1.0, to_s=30.0),
                   dict(hand='l', hold='top', to=at('Med_Strap_1', h=1.0, z=0.12), sweep_m=(0.0, 0.0, 0.05), every_s=2.7, from_s=1.8, to_s=30.0)]),
        dict(id='board', name='resource board', sector=3, by=[(0.72, AISLE_Z_M)], stand=(0.72, -2.06), faces=(1, 0), lasts_s=22.0, hands_seen_from_m=(0.36, 0.42, -0.50),
             doing='I read the air and water board on my round. Tired people often sit in tired air.',
             why='Too much carbon dioxide gives you a headache long before it is dangerous.',
             acts=[dict(hand='r', hold='button', to=at('Resource_Board', h=0.45, z=0.45, x=0.0), from_s=1.0, to_s=10.0),
                   dict(hand='r', hold='button', to=at('Resource_Board', h=0.45, z=0.72, x=0.0), from_s=11.0, to_s=20.0)]),
        dict(id='table', name='table', sector=3, by=[], stand=(-0.62, 1.19), faces=(-1, 0), lasts_s=28.0, sits=True,
             doing='Ten minutes off my feet. Doctor\'s orders, and I am the doctor.',
             why='Rest is part of the plan here, like repairs. Tired crews make mistakes.', acts=[]),
    ]),
]


# Places -------------------------------------------------------------------------------------------------------------------------------------

def elements(s, ring, sector):
    import production_detail
    code = f"R{'AB'[ring-1]}{sector}"
    return {q['name'].removeprefix(code+'_'): q['vs'] for q in production_detail.elements(s, f'{code}.{ROOMS[sector]}') if q.get('vs')}


def ship_point(s, ring, sector, x_m, height_m, z_m):
    import ring_circulation
    return _in_ship(s, ring, ring_circulation.sector_to_ring(s, _sector_angle(s, ring, sector), (x_m, -height_m, z_m)), True)


def ship_direction(s, ring, sector, x, y, z):
    import ring_circulation
    n = math.sqrt(x*x+y*y+z*z)
    return _in_ship(s, ring, ring_circulation.sector_dir(_sector_angle(s, ring, sector), (x/n, y/n, z/n)), False)


def _sector_angle(s, ring, sector):
    import habitat_ring
    return next(q['angle'] for q in habitat_ring.sectors(s) if q['ring'] == ring and q['index'] == sector)


def _in_ship(s, ring, local, point):
    import ring_circulation
    return [round(v, 5) for v in ring_circulation.at_index(s, ring, local, point)]


def in_sector(faces, left, up, ahead):
    """A direction in the body's axes, for somebody who faces (x, z) in the sector frame, whose y points down."""
    n = math.hypot(*faces)
    fx, fz = faces[0]/n, faces[1]/n
    return (-fz*left+fx*ahead, -up, fx*left+fz*ahead)


def contact(parts, to):
    """(x, height, z) of a place given on an element, or given outright."""
    if 'on' not in to:
        return to['x'], to['height_m'], to['z']
    points = parts[to['on']]
    place = []
    for axis, share in ((0, to['share'][0]), (1, to['share'][1]), (2, to['share'][2])):
        values = [-p[1] if axis == 1 else p[axis] for p in points]
        place.append(min(values)+(0.5 if share is None else share)*(max(values)-min(values)))
    return tuple(place)


def lane_x_m(s):
    return sum(s['ring_circulation']['passage_x_m'])/2


def route_to(s, duty):
    """Floor points (x, z) from the through-passage to the duty's stand."""
    lane, by, stand = lane_x_m(s), list(duty['by']), tuple(duty['stand'])
    return [(lane, (by or [stand])[0][1]), *by, stand]


def joined(out, into, same_room):
    """The floor points from one stand back to the passage and on to the next stand; inside one room only as far back as the two ways part."""
    shared = 0
    while same_room and shared < min(len(out), len(into)) and out[shared] == into[shared]:
        shared += 1
    return [*reversed(out[max(shared-1, 0):]), *into[shared:]]


def way_between(s, here, there):
    """[(sector, x, z)] of the way from one duty's stand to the next one's, as far as it leads through the furnished sectors."""
    out, into = ([] if duty.get('in_a_bay') else [(duty['sector'], *p) for p in route_to(s, duty)] for duty in (here, there))
    return joined(out, into, here.get('sector') == there.get('sector'))


def duties_in_bays(s):
    """{id: a duty's record as rest_places and living_bays write it}"""
    import living_bays
    import rest_places
    furnished = rest_places.rooms(s)
    records = [rest_places.duty_record(s, furnished[q['room']], q) for q in rest_places.DUTIES]
    records += [living_bays.crew_place(s, q) for q in living_bays.CREW_PLACES+living_bays.seats(s)]
    return {q['id']: dict({'hands_seen_from_m': list(HANDS_SEEN_FROM_M)}, **{k: v for k, v in q.items() if k != 'role'}) for q in records}


# The document -------------------------------------------------------------------------------------------------------------------------------

def act_record(s, ring, duty, act, parts):
    hold = HOLDS[act['hold']]
    mirror = 1.0 if act['hand'] == 'r' else -1.0
    direction = lambda v: ship_direction(s, ring, duty['sector'], *in_sector(duty['faces'], v[0]*mirror, v[1], v[2]))
    x, h, z = contact(parts, act['to'])
    out = dict(hand=act['hand'], kind=hold['kind'], at_m=ship_point(s, ring, duty['sector'], x, h, z), fingers=direction(hold['fingers']),
               palm=direction(hold['palm']), from_s=act['from_s'], to_s=act['to_s'], radius_m=act.get('radius_m', 0.0))
    if 'sweep_m' in act:
        out['sweep_m'] = _length_kept(ship_direction(s, ring, duty['sector'], *act['sweep_m'][:1], -act['sweep_m'][1], act['sweep_m'][2]), act['sweep_m'])
    if 'wrench_m' in act:
        out['wrench_m'] = act['wrench_m']
        out['swing_deg'] = act['swing_deg']
    if 'every_s' in act:
        out['every_s'] = act['every_s']
    return out


def _length_kept(direction, v):
    n = math.sqrt(sum(c*c for c in v))
    return [round(c*n, 5) for c in direction]


def duty_record(s, ring, duty):
    parts = elements(s, ring, duty['sector'])
    return dict(
        id=duty['id'], name=duty['name'], room=f"{'AB'[ring-1]}{duty['sector']}", lasts_s=duty['lasts_s'], sits=duty.get('sits', False), doing=duty['doing'], why=duty['why'],
        faces=ship_direction(s, ring, duty['sector'], duty['faces'][0], 0.0, duty['faces'][1]),
        from_passage_m=[ship_point(s, ring, duty['sector'], x, 0.0, z) for x, z in route_to(s, duty)],
        acts=[act_record(s, ring, duty, a, parts) for a in duty['acts']],
        hands_seen_from_m=list(duty.get('hands_seen_from_m', HANDS_SEEN_FROM_M)))


def person_record(s, person, in_bays):
    ring = person['ring']
    records = [in_bays[q['id']] if q.get('in_a_bay') else duty_record(s, ring, q) for q in person['duties']]
    records = [dict(here, then_walks_m=joined(here['from_passage_m'], there['from_passage_m'], here['room'] == there['room']))
               for here, there in zip(records, records[1:]+records[:1])]
    return dict(id=person['id'], role=person['role'], ring='RING_'+'AB'[ring-1],
                starts_s=person['starts_s'], duties=records)


def document(s):
    in_bays = duties_in_bays(s)
    return dict(schema=SCHEMA, version=1, status='PROTOTYPE', walks_m_s=WALKS_M_S,
                note='Roles, not persons. Duties, times and words are a prototype; the places are read off the fit-out.',
                crew=[person_record(s, person, in_bays) for person in CREW])


def write(root, path):
    from spec import load
    Path(path).write_text(json.dumps(document(load(root)[0]), indent=1, ensure_ascii=False)+'\n')


# What stands in the way ----------------------------------------------------------------------------------------------------------------------

def _samples(points, step_m=0.05):
    for (sector, x0, z0), (other, x1, z1) in zip(points, points[1:]):
        if sector != other:
            continue
        n = max(1, math.ceil(math.hypot(x1-x0, z1-z0)/step_m))
        yield from ((sector, x0+(x1-x0)*k/n, z0+(z1-z0)*k/n) for k in range(n+1))


def _beside_a_block_m(block, x, z):
    dx = max(block['min'][0]-x, 0.0, x-block['max'][0])
    dz = max(block['min'][2]-z, 0.0, z-block['max'][2])
    return math.hypot(dx, dz)


def in_the_way(s):
    """[what is wrong]: a body that would walk or stand in the fit-out, stand in the through-passage at work, or come too close to a crew member."""
    import habitat_interior
    wrong = []
    ways = {}
    x0, x1 = s['ring_circulation']['passage_x_m']
    for person in CREW:
        duties = person['duties']
        for here, there in zip(duties, duties[1:]+duties[:1]):
            for sector, x, z in _samples(way_between(s, here, there)):
                ways.setdefault((person['ring'], sector), {}).setdefault(person['id'], set()).add((round(x, 2), round(z, 2)))
                for block in habitat_interior.zones(s, FUNCTIONS[sector]):
                    if -block['max'][1] < BODY_HEIGHT_M and _beside_a_block_m(block, x, z) < (0.0 if here.get('sits') or there.get('sits') else BODY_RADIUS_M)-1e-6:
                        wrong.append(f"{person['id']}: {block['name']} is {_beside_a_block_m(block, x, z):.2f} m from the way to {there['id']} at ({x:.2f}, {z:.2f})")
            if not here.get('sits') and not here.get('in_a_bay') and x0-BODY_RADIUS_M < here['stand'][0] < x1+BODY_RADIUS_M:
                wrong.append(f"{person['id']}: works in the through-passage at {here['id']}")
    for (ring, sector), people in ways.items():
        ids = sorted(people)
        for a, b in ((a, b) for a in ids for b in ids if a < b):
            nearest = min(math.dist(p, q) for p in people[a] for q in people[b])
            if nearest < APART_AT_LEAST_M:
                wrong.append(f"{a} and {b} come within {nearest:.2f} m in room {'AB'[ring-1]}{sector}")
    return sorted(set(wrong))


def main():
    from spec import load
    s = load()[0]
    print(json.dumps(document(s), indent=1, ensure_ascii=False))
    print('\n'.join(in_the_way(s)) or 'nothing in the way', file=sys.stderr)


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
