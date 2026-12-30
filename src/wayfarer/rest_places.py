"""Where the crew stands, holds on and lies in the quiet cabins, the gym and the clinic of ring A (issue #400). Standard library only.

The duties are written as in crew_routines and its rounds can take them up once the bays are open (#401): a standing place, the way to it from the
corridor, what the hands touch and for how long. Rooms are given as room_frame gives them: u towards the bow, a along the ring. Every contact is read
off the packs' own elements. A lying place says where head and feet are and what holds the sleeper with spin, under thrust and without either.
PROTOTYPE duties, times and words.

    python3 src/wayfarer/rest_places.py        # print the places and what stands in the way of one
"""
import json
import math
import sys
from pathlib import Path

import crew_routines

SCHEMA = 'WF_REST_PLACES'
CORRIDOR_U_M = -0.62
SHOULDER_H_M = 1.42
ARM_REACH_M = 0.76
PILLOW_M = 0.10                           # what the pillow stands above the pads the straps cross
CLEAR_BELOW_H_M = 0.10                    # what lies lower is stepped over
AT_DEG = {'RA15.QUIET': 15, 'RA75.GYM': 75, 'RA90.CLINIC': 90}
RING = 1


def at(name, u=None, h=None, a=None):
    """A place on a fitting: a share 0..1 of its extent, the middle where none is given."""
    return dict(on=name, share=(u, h, a))


DUTIES = [
    dict(id='cabin_door', name='cabin door', role='Fabricator', room='RA15.QUIET', by=[(CORRIDOR_U_M, -1.69), (0.24, -1.69)], stand=(0.34, -2.06), faces=(-1, 0), lasts_s=24.0,
         doing='I am sliding the door back and forth and listening to its seal.',
         why='One gap as thin as a finger lets the whole corridor in. Then nobody sleeps.',
         acts=[dict(hand='l', hold='upright_bar', to=at('Door_Pull_1'), radius_m=0.009, from_s=1.0, to_s=22.0),
               dict(hand='r', hold='wall', to=at('Door_1', u=1.0, h=0.62, a=0.92), sweep_m=(0.0, 0.10, 0.0), every_s=4.0, from_s=2.0, to_s=21.0)]),
    dict(id='flywheel', name='flywheel', role='Engineer', room='RA75.GYM', by=[(CORRIDOR_U_M, 2.95)], stand=(0.38, 2.95), faces=(1, 0), lasts_s=26.0,
         doing='I am feeling for the bearing of the flywheel. It should turn without a sound.',
         why='Half a weight makes lazy bones. The wheel pulls back whatever I weigh, so it has to work every day.',
         acts=[dict(hand='l', hold='top', to=at('Flywheel_Base', u=0.38, h=1.0, a=0.86), from_s=1.0, to_s=24.0)]),
    dict(id='wall_bars', name='wall bars', role='Fabricator', room='RA75.GYM', by=[(CORRIDOR_U_M, -0.625)], stand=(0.80, -0.625), faces=(1, 0), lasts_s=24.0,
         doing='I am stretching my back. Bending over a bench all day does that.',
         why='The bars also work when the ring stands still. Then they are a ladder to nowhere, and a good place to hang on.',
         acts=[dict(hand='r', hold='level_bar', to=at('Bars', h=0.60, a=0.16), radius_m=0.018, from_s=1.0, to_s=22.0),
               dict(hand='l', hold='level_bar', to=at('Bars', h=0.60, a=0.84), radius_m=0.018, from_s=1.4, to_s=22.0)]),
    dict(id='bed_straps', name='treatment bed', role='Medic', room='RA90.CLINIC', by=[(CORRIDOR_U_M, 1.06)], stand=(0.27, 1.06), faces=(1, 0), lasts_s=30.0,
         doing='I am checking the straps. All three, before every burn.',
         why='When the engines burn, the aft wall is down. The straps and the side boards carry the patient then.',
         acts=[dict(hand='l', hold='top', to=at('Bed_Straps', u=0.02, h=1.0, a=0.51), sweep_m=(0.05, 0.0, 0.0), every_s=3.2, from_s=1.0, to_s=28.0),
               dict(hand='r', hold='top', to=at('Bed_Straps', u=0.02, h=1.0, a=0.045), sweep_m=(0.05, 0.0, 0.0), every_s=2.7, from_s=1.8, to_s=28.0)]),
    dict(id='cabinet', name='medicine cabinet', role='Medic', room='RA90.CLINIC', by=[(CORRIDOR_U_M, 3.12)], stand=(0.36, 3.12), faces=(1, 0), lasts_s=22.0,
         doing='Counting bandages. Everything in here has its number and its latch.',
         why='We cannot send for more. What is used gets written down.',
         acts=[dict(hand='r', hold='button', to=at('Cabinet_Door', u=0.0, h=0.18, a=0.25), from_s=1.0, to_s=10.0),
               dict(hand='r', hold='button', to=at('Cabinet_Door', u=0.0, h=0.42, a=0.35), from_s=11.0, to_s=20.0)]),
]

LYING = [dict(id=f'cabin_bed_{n}', name='quiet cabin', room='RA15.QUIET', on=f'Mattress_{n}', head='low_a',
              held_by=dict(spin=f'Mattress_{n}', thrust=f'Lee_Board_{n}', neither=f'Straps_{n}')) for n in (1, 2, 3)]
LYING += [dict(id='treatment_bed', name='treatment bed', room='RA90.CLINIC', on='Bed_Pads', head='high_a',
               held_by=dict(spin='Bed_Pads', thrust='Bed_Lee_Boards', neither='Bed_Straps'))]


# Places -------------------------------------------------------------------------------------------------------------------------------------

def rooms(s):
    """{assembly: its furnished room_frame.Room}"""
    import importlib
    return {asm: importlib.import_module('detail.'+name).furnish(s)
            for asm, name in (('RA15.QUIET', 'pack_ra_quiet_cabins'), ('RA75.GYM', 'pack_ra_gym'), ('RA90.CLINIC', 'pack_ra_clinic'))}


def extent(room, name):
    """((u0, u1), (h0, h1), (a0, a1)) of a fitting."""
    places = [room.where(p) for q in room.elements if q['name'] == f'{room.prefix}_{name}' for p in q['vs']]
    if not places:
        raise KeyError(f'{room.assembly} has no {name}')
    return tuple((min(p[i] for p in places), max(p[i] for p in places)) for i in range(3))


def contact(room, to):
    return tuple(low+(0.5 if share is None else share)*(high-low) for share, (low, high) in zip(to['share'], extent(room, to['on'])))


def in_ship(s, room, place):
    """A place (u, h, a) of a room in the vehicle frame at the index pose."""
    import ring_circulation
    u, h, a = place
    angle, radius = math.radians(AT_DEG[room.assembly])+a/room.floor_r, room.floor_r-h
    return [round(v, 5) for v in ring_circulation.at_index(s, RING, (u, radius*math.cos(angle), radius*math.sin(angle)))]


def ship_direction(s, room, a, along):
    """A direction (u, down, a) at the place a along the ring, in the vehicle frame."""
    import ring_circulation
    n = math.hypot(*along)
    angle = math.radians(AT_DEG[room.assembly])+a/room.floor_r
    return [round(v, 5) for v in ring_circulation.at_index(s, RING, ring_circulation.sector_dir(angle, [v/n for v in along]), False)]


def act_record(s, room, duty, act):
    hold = crew_routines.HOLDS[act['hold']]
    mirror = 1.0 if act['hand'] == 'r' else -1.0
    place = contact(room, act['to'])
    turned = lambda v: ship_direction(s, room, duty['stand'][1], crew_routines.in_sector(duty['faces'], v[0]*mirror, v[1], v[2]))
    out = dict(hand=act['hand'], kind=hold['kind'], at_m=in_ship(s, room, place), fingers=turned(hold['fingers']), palm=turned(hold['palm']),
               from_s=act['from_s'], to_s=act['to_s'], radius_m=act.get('radius_m', 0.0))
    if 'sweep_m' in act:
        u, up, a = act['sweep_m']
        out['sweep_m'] = [round(c*math.hypot(u, up, a), 5) for c in ship_direction(s, room, place[2], (u, -up, a))]
        out['every_s'] = act['every_s']
    return out


def duty_record(s, room, duty):
    floor = lambda points: [in_ship(s, room, (u, 0.0, a)) for u, a in points]
    return dict(id=duty['id'], name=duty['name'], role=duty['role'], room=duty['room'], lasts_s=duty['lasts_s'], sits=False, doing=duty['doing'], why=duty['why'],
                faces=ship_direction(s, room, duty['stand'][1], (duty['faces'][0], 0.0, duty['faces'][1])),
                from_passage_m=floor([*duty['by'], duty['stand']]), acts=[act_record(s, room, duty, act) for act in duty['acts']])


def lying_record(s, room, bed):
    (u0, u1), (_, top), (a0, a1) = extent(room, bed['on'])
    ends = [in_ship(s, room, ((u0+u1)/2, top, a)) for a in ((a0, a1) if bed['head'] == 'low_a' else (a1, a0))]
    return dict(id=bed['id'], name=bed['name'], room=bed['room'], head_m=ends[0], feet_m=ends[1], held_by=bed['held_by'])


def document(s):
    furnished = rooms(s)
    return dict(schema=SCHEMA, version=1, status='PROTOTYPE', ring='RING_A',
                duties=[duty_record(s, furnished[q['room']], q) for q in DUTIES],
                lying=[lying_record(s, furnished[q['room']], q) for q in LYING])


# What stands in the way ----------------------------------------------------------------------------------------------------------------------

def _walked(points, step_m=0.04):
    for (u0, a0), (u1, a1) in zip(points, points[1:]):
        n = max(1, math.ceil(math.hypot(u1-u0, a1-a0)/step_m))
        yield from ((u0+(u1-u0)*k/n, a0+(a1-a0)*k/n) for k in range(n+1))


def _aside_m(u, a, solid):
    return math.hypot(max(solid[0][0]-u, 0.0, u-solid[0][1]), max(solid[2][0]-a, 0.0, a-solid[2][1]))


def _shoulder(duty, hand):
    fu, fa = (v/math.hypot(*duty['faces']) for v in duty['faces'])
    left = 0.19 if hand == 'l' else -0.19
    return duty['stand'][0]-fa*left, SHOULDER_H_M, duty['stand'][1]+fu*left


def in_the_way(s):
    """[what is wrong]: a body that would walk or stand in a fitting, a hand that does not reach what it holds, a bed that lets go of its sleeper."""
    furnished, wrong = rooms(s), []
    for duty in DUTIES:
        room = furnished[duty['room']]
        solids = [(name, [tuple(f(room.where(p)[i] for p in vs) for f in (min, max)) for i in range(3)]) for name, vs in room.solids]
        for name, solid in solids:
            if solid[1][1] > CLEAR_BELOW_H_M and solid[1][0] < crew_routines.BODY_HEIGHT_M:
                nearest = min(_aside_m(u, a, solid) for u, a in _walked([*duty['by'], duty['stand']]))
                if nearest < crew_routines.BODY_RADIUS_M-1e-6:
                    wrong.append(f"{duty['id']}: {name} is {nearest:.2f} m from the way")
        for act in duty['acts']:
            reach = math.dist(_shoulder(duty, act['hand']), contact(room, act['to']))
            if reach > ARM_REACH_M:
                wrong.append(f"{duty['id']}: the {act['hand']} hand is {reach:.2f} m from {act['to']['on']}")
            if not 0.0 <= act['from_s'] < act['to_s'] < duty['lasts_s']:
                wrong.append(f"{duty['id']}: a hand is still busy when the person walks on")
    for bed in LYING:
        room = furnished[bed['room']]
        (u0, u1), (_, top), _ = extent(room, bed['on'])
        if extent(room, bed['held_by']['thrust'])[1][1] < top+0.04 or extent(room, bed['held_by']['thrust'])[0][0] > u0+0.03:
            wrong.append(f"{bed['id']}: nothing stands aft of the sleeper under thrust")
        strap = extent(room, bed['held_by']['neither'])
        if strap[1][1] < top-PILLOW_M or strap[0][0] > u0+0.03 or strap[0][1] < u1-0.03:
            wrong.append(f"{bed['id']}: no strap crosses the sleeper")
    return sorted(set(wrong))


def main():
    from spec import load
    s = load()[0]
    print(json.dumps(document(s), indent=1, ensure_ascii=False))
    print('\n'.join(in_the_way(s)) or 'nothing in the way', file=sys.stderr)


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
