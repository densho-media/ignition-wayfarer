"""Four practices of getting out of the spine's heart: the trunk is blocked, smoke fills the next room, a part of the spine loses its air, and a
practice dummy is brought forward. Standard library only. data/getting_out.toml holds the choices; Godot repeats `do`
(godot/scripts/excursion/getting_out_air.gd) and must reproduce `checkpoints` before it offers a practice.

Physics. Every room's air is well mixed and stays at cabin temperature. Rooms joined by an open door share one pressure at once; smoke drifts
between them with the slow air of the cabin. A hole to space and a levelling valve are sharp-edged openings (the hole is always choked, as in
ring_leak). A door carries the difference in pressure over its leaf, so a hand opens it only when both sides are level. Soot dims the sight in
proportion to its density. The clock runs only while the visitor does something.

    python3 src/wayfarer/getting_out.py
"""
import json
import math
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
FILE = 'wf_getting_out.json'
TOLERANCE = 1e-9
STEP_S = 0.05
ROUTES = {
    'blocked': {'through the lock': ['level L1', 'open L1', 'go LOCK', 'shut L1', 'level L2', 'open L2', 'go FRONT'],
                'both doors open': ['level L1', 'open L1', 'go LOCK', 'level L2', 'open L2', 'go FRONT'],
                'into the dead end': ['open R', 'go MIDDLE', 'open H3', 'go REFUGE']},
    'smoke': {'door first': ['shut R', 'level L1', 'open L1', 'go LOCK', 'shut L1', 'level L2', 'open L2', 'go FRONT'],
              'door left open': ['level L1', 'open L1', 'go LOCK', 'shut L1', 'level L2', 'open L2', 'go FRONT'],
              'through the smoke': ['go MIDDLE'],
              'nobody moves': ['wait', 'wait', 'wait', 'wait', 'wait', 'wait', 'wait', 'wait', 'wait', 'wait', 'wait', 'wait']},
    'air': {'door first': ['shut R', 'level L1', 'open L1', 'go LOCK', 'shut L1', 'level L2', 'open L2', 'go FRONT'],
            'both doors open': ['shut R', 'level L1', 'open L1', 'go LOCK', 'level L2', 'open L2', 'go FRONT'],
            'door left open': ['level L1', 'open L1', 'go LOCK', 'shut L1', 'level L2', 'open L2', 'go FRONT'],
            'along the trunk': ['go MIDDLE', 'shut R', 'level H3'],
            'nobody moves': ['wait', 'wait', 'wait', 'wait']}}


def load(root=ROOT):
    return tomllib.loads((Path(root)/'data/getting_out.toml').read_text())


def cylinder_m3(radius_m, length_m):
    return math.pi*radius_m**2*length_m


def places_m(s):
    """Where the heart's rooms and doors stand along the ship and off its axis, for the to-scale drawing and the lengths of the ways."""
    import hull_geometry
    import human_entry
    import spine_ways
    import storeroom
    way, refuge, port = spine_ways.second_exit(s), hull_geometry.refuge(s), spine_ways.refuge_port(s)
    hatches = human_entry.trunk_hatches(s)
    store = storeroom.station(s)
    airlock_x = spine_ways.airlock_x(s)
    return {'trunk_r': spine_ways.trunk_r(s), 'hatches_x': [h['x'] for h in hatches], 'hatch_leaf_r': hatches[-1]['leaf_r'], 'hatch_clear_r': hatches[-1]['clear_r'], 'refuge_x': [refuge['cavity_x0'], refuge['cavity_x1']],
            'refuge_r': [refuge['inner'], refuge['pressure']], 'refuge_port_x': port['x'], 'port_clear_r': port['clear'],
            'store_port_x': storeroom.port(s)['x'], 'store_x': [store['xf'], store['xc']], 'store_out': [store['ui'], store['uo']],
            'exit_out': way['out'], 'lock_r': way['lock_r'], 'lock_x': [way['aft'], way['forward']], 'gallery_r': way['gallery_r'],
            'vestibule_x': [way['vestibule'], way['end']], 'bend_x': way['bend'], 'mouth_x': way['mouth'], 'on_axis_x': way['on_axis'],
            'airlock_opening_x': airlock_x}


def rooms_m3(s, at):
    import pressure_volumes
    built = pressure_volumes.rooms(s)
    aft, middle, front = at['hatches_x']
    slant_m = math.hypot(at['on_axis_x']-at['bend_x'], at['exit_out'])
    gallery_m3 = cylinder_m3(at['lock_r'], at['vestibule_x'][1]-at['vestibule_x'][0])+cylinder_m3(at['gallery_r'], at['bend_x']-at['vestibule_x'][1]+slant_m)
    return {'MIDDLE': cylinder_m3(at['trunk_r'], front-middle), 'FRONT': cylinder_m3(at['trunk_r'], at['airlock_opening_x']-front)+gallery_m3,
            'REFUGE': built['Refuge_Storm_Shelter']['net_m3'], 'STORE': built['Storeroom_Shell']['net_m3'],
            'LOCK': cylinder_m3(at['lock_r'], at['lock_x'][1]-at['lock_x'][0])}


def doors(s, at):
    import spine_ways
    lock, refuge = spine_ways.table()['lock'], spine_ways.table()['refuge_door']
    lock_leaf_r, lock_clear_r = spine_ways.table()['lock_door']['leaf_m']/2, lock['door_clear_m']/2
    port_r = at['port_clear_r']
    made = {'R': (['REFUGE', 'MIDDLE'], refuge['leaf_m']/2, port_r), 'H3': (['MIDDLE', 'FRONT'], at['hatch_leaf_r'], at['hatch_clear_r']), 'S': (['STORE', 'MIDDLE'], port_r, port_r),
            'L1': (['REFUGE', 'LOCK'], lock_leaf_r, lock_clear_r), 'L2': (['LOCK', 'FRONT'], lock_leaf_r, lock_clear_r)}
    return {name: {'between': between, 'leaf_m2': math.pi*leaf_r**2, 'clear_m2': math.pi*clear_r**2} for name, (between, leaf_r, clear_r) in made.items()}


def ways_m(at):
    off_axis_m = at['exit_out']
    lock_middle_x = sum(at['lock_x'])/2
    return {'R': off_axis_m, 'H3': at['hatches_x'][2]-at['refuge_port_x'], 'S': off_axis_m,
            'L1': lock_middle_x-sum(at['refuge_x'])/2, 'L2': at['bend_x']-lock_middle_x+math.hypot(at['on_axis_x']-at['bend_x'], off_axis_m)}


def carry(s, choices, at, hand_n):
    """The dummy's way from behind the lock to the wide opening of the airlock, and what each answer comes to."""
    import crew_dynamics
    import spine_ways
    g0 = 9.80665
    thrust_g = crew_dynamics.demo_ship_accel_g(s, 'LOW_THRUST')
    dummy_kg, dummy_m = spine_ways.table()['check']['suited_kg'], spine_ways.table()['body']['carried']['length_m']
    rescuer_kg = choices['rescuer_kg']
    engine_x = (at['mouth_x']+at['airlock_opening_x'])/2
    stops = {'LOCK_DOOR': 0.0, 'BEND': at['bend_x']-at['vestibule_x'][0]}
    stops['MOUTH'] = stops['BEND']+math.hypot(at['on_axis_x']-at['bend_x'], at['exit_out'])
    stops['HALFWAY'] = stops['MOUTH']+engine_x-at['on_axis_x']
    stops['AIRLOCK'] = stops['MOUTH']+at['airlock_opening_x']-at['on_axis_x']
    both_kg = dummy_kg+rescuer_kg
    left = choices['hard_m_s']**2-2*hand_n*choices['brakes_within_m']/both_kg
    carried_on_m = choices['gentle_m_s']*choices['engine_warns_s']
    fall_m = engine_x-at['hatches_x'][2]-dummy_m
    falls = lambda metres: {'m': metres, 'at_m_s': math.sqrt(2*thrust_g*g0*metres), 'like_on_earth_m': thrust_g*metres}
    return {'dummy_kg': dummy_kg, 'rescuer_kg': rescuer_kg, 'thrust_g': thrust_g, 'hand_n': hand_n, 'stops_m': stops, 'engine_x': engine_x,
            'gentle_m_s': choices['gentle_m_s'], 'hard_m_s': choices['hard_m_s'],
            'gentle_stops_within_m': both_kg*choices['gentle_m_s']**2/2/hand_n, 'hard_stops_within_m': both_kg*choices['hard_m_s']**2/2/hand_n,
            'hard_hits_at_m_s': math.sqrt(max(left, 0.0)), 'dummy_weighs_n': dummy_kg*thrust_g*g0, 'both_weigh_n': both_kg*thrust_g*g0,
            'warns_s': choices['engine_warns_s'], 'carried_on_m': carried_on_m, 'fall': falls(fall_m), 'fall_when_carried_on': falls(fall_m+carried_on_m)}


def params(s, choices, leak):
    import ring_circulation
    import ring_leak
    import spine_ways
    air, density = s['habitat']['atmosphere'], ring_circulation.gas_density(s)
    pressure_kpa, oxygen_share = air['cabin_pressure_kpa'], air['o2_fraction']
    at = places_m(s)
    o2, n2 = oxygen_share*0.031998, air['n2_balance_fraction']*0.028014
    choked = ring_leak.choked_flow_kg_s(math.pi*choices['hole']['diameter_m']**2/4, leak['hole']['discharge'], pressure_kpa*1000, density, leak['air']['heat_capacity_ratio'])
    import bay_fire
    return {'step_s': STEP_S, 'people': s['crew']['rated_occupancy']['value'], 'pressure_kpa': pressure_kpa, 'air_kg_m3': density, 'oxygen_share': oxygen_share, 'oxygen_mass_share': o2/(o2+n2),
            'heat_capacity_ratio': leak['air']['heat_capacity_ratio'], 'valve_m2': leak['hole']['discharge']*math.pi*spine_ways.table()['hand']['valve_bore_m']**2/4,
            'full_outflow_kg_s': choked, 'hole_mm': choices['hole']['diameter_m']*1000, 'hand_n': leak['door']['pull_by_hand_n'],
            'masks_on_oxygen_kpa': leak['air']['masks_on_oxygen_kpa'], 'low_oxygen_kpa': leak['air']['low_oxygen_kpa'],
            'lock_rests_at_kpa': choices['lock']['rests_at_kpa'], 'fire_dies_at_oxygen_share': bay_fire.load()['gas']['oxygen_share_a_fire_dies_at'],
            'hands': {k: v for k, v in choices['hands'].items() if k != 'source'}, 'fire': {k: v for k, v in choices['fire'].items() if k != 'source'},
            'rooms_m3': rooms_m3(s, at), 'doors': doors(s, at), 'ways_m': ways_m(at), 'places_m': at,
            'practices': {q['id']: {k: v for k, v in q.items() if k not in ('id', 'source')} for q in choices['practices']},
            'carry': carry(s, choices['carry'], at, leak['door']['pull_by_hand_n'])}


def begin(p, practice):
    q = p['practices'][practice]
    kpa = {'LOCK': p['lock_rests_at_kpa'], **q.get('kpa', {})}
    st = {'practice': practice, 'at': q['at'], 'open': sorted(q['open']), 'clock_s': 0.0, 'ending': '',
          'gas_kg': {room: p['air_kg_m3']*volume*kpa.get(room, p['pressure_kpa'])/p['pressure_kpa'] for room, volume in p['rooms_m3'].items()},
          'burnt_kg': dict.fromkeys(p['rooms_m3'], 0.0)}
    if 'fire' in q:
        for _ in range(round(p['fire']['burned_before_s']/p['step_s'])):
            drift_smoke(p, q, dict(st, open=['S']))
    return st


def joined(p, st, room):
    found = [room]
    for here in found:
        for name in st['open']:
            between = p['doors'][name]['between']
            if here in between:
                beyond = between[1-between.index(here)]
                if beyond not in found:
                    found.append(beyond)
    return found


def kpa_in(p, st, room):
    return p['pressure_kpa']*st['gas_kg'][room]/(p['air_kg_m3']*p['rooms_m3'][room])


def oxygen_kpa(p, st, room):
    used_kg = st['burnt_kg'][room]*p['fire']['oxygen_per_kg']
    return kpa_in(p, st, room)*p['oxygen_share']*(1-used_kg/(st['gas_kg'][room]*p['oxygen_mass_share']))


def sight_m(p, st, room):
    soot_kg_m3 = st['burnt_kg'][room]*p['fire']['soot_share']/p['rooms_m3'][room]
    return p['fire']['lit_sign_contrast']/(p['fire']['soot_dims_m2_kg']*soot_kg_m3) if soot_kg_m3 > 0.0 else math.inf


def presses_kn(p, st, door):
    one, other = p['doors'][door]['between']
    return abs(kpa_in(p, st, one)-kpa_in(p, st, other))*p['doors'][door]['leaf_m2']


def is_level(p, st, door):
    return presses_kn(p, st, door)*1000 <= p['hand_n']


def valve_kg_s(p, high_kpa, low_kpa):
    k = p['heat_capacity_ratio']
    ratio = max(low_kpa/high_kpa, (2/(k+1))**(k/(k-1)))
    density = p['air_kg_m3']*high_kpa/p['pressure_kpa']
    return p['valve_m2']*math.sqrt(2*k/(k-1)*high_kpa*1000*density*(ratio**(2/k)-ratio**((k+1)/k)))


def share_out(p, st, rooms, gas_kg):
    volume = sum(p['rooms_m3'][r] for r in rooms)
    for r in rooms:
        st['gas_kg'][r] = gas_kg*p['rooms_m3'][r]/volume


def drift_smoke(p, q, st):
    """One step of the fire and of the slow air that carries its smoke through the open doors."""
    if 'fire' not in q:
        return
    st['burnt_kg'][q['fire']] += p['fire']['burns_kg_s']*p['step_s']
    for name in st['open']:
        one, other = p['doors'][name]['between']
        through_m3 = p['fire']['air_through_an_open_door_m_s']*p['doors'][name]['clear_m2']/2*p['step_s']
        moved = through_m3*(st['burnt_kg'][one]/p['rooms_m3'][one]-st['burnt_kg'][other]/p['rooms_m3'][other])
        st['burnt_kg'][one] -= moved
        st['burnt_kg'][other] += moved


def step(p, q, st, valve=''):
    """The world one step on, with one levelling valve open or none."""
    if 'hole' in q:
        rooms = joined(p, st, q['hole'])
        full_kg = p['air_kg_m3']*sum(p['rooms_m3'][r] for r in rooms)
        share_out(p, st, rooms, sum(st['gas_kg'][r] for r in rooms)*math.exp(-p['step_s']*p['full_outflow_kg_s']/full_kg))
    drift_smoke(p, q, st)
    if valve:
        high, low = sorted(p['doors'][valve]['between'], key=lambda r: -kpa_in(p, st, r))
        high_kpa, low_kpa = kpa_in(p, st, high), kpa_in(p, st, low)
        sides = [joined(p, st, high), joined(p, st, low)]
        held = [sum(st['gas_kg'][r] for r in side) for side in sides]
        room_m3 = [sum(p['rooms_m3'][r] for r in side) for side in sides]
        to_level_kg = (high_kpa-low_kpa)/p['pressure_kpa']*p['air_kg_m3']*room_m3[0]*room_m3[1]/(room_m3[0]+room_m3[1])
        moved_kg = min(valve_kg_s(p, high_kpa, low_kpa)*p['step_s'], to_level_kg)
        smoke_kg = moved_kg*st['burnt_kg'][high]/st['gas_kg'][high]
        st['burnt_kg'][high] -= smoke_kg
        st['burnt_kg'][low] += smoke_kg
        share_out(p, st, sides[0], held[0]-moved_kg)
        share_out(p, st, sides[1], held[1]+moved_kg)
    st['clock_s'] += p['step_s']
    st['ending'] = harm(p, st)


def harm(p, st):
    for room in dict.fromkeys([st['at'], 'REFUGE']):
        if oxygen_kpa(p, st, room) <= p['low_oxygen_kpa']:
            return 'THIN_AIR'
    if sight_m(p, st, 'REFUGE') < p['fire']['lost_below_m']:
        return 'SMOKE_IN_THE_REFUGE'
    return ''


def verdict(p, q, st):
    """What a place the visitor has come to means for everybody."""
    if sight_m(p, st, st['at']) < p['fire']['lost_below_m']:
        return 'LOST_IN_SMOKE'
    if st['at'] != 'FRONT':
        return ''
    danger = q.get('hole', q.get('fire'))
    if danger and 'REFUGE' in joined(p, st, danger):
        return 'REFUGE_LEFT_OPEN'
    return 'BOTH_DOORS_OPEN' if {'L1', 'L2'} <= set(st['open']) else 'OUT'


def door_to(p, st, room):
    return next(name for name, door in p['doors'].items() if set(door['between']) == {st['at'], room})


def lasts_steps(p, st, verb, target):
    seconds = {'go': lambda: p['ways_m'][door_to(p, st, target)]/p['hands']['float_m_s'], 'wait': lambda: p['hands']['wait_s'],
               'level': lambda: p['hands']['level_at_most_s']}.get(verb, lambda: p['hands']['door_s'])()
    return round(seconds/p['step_s'])


def do(p, st, told):
    """One thing the visitor does, for as long as it takes; a harm ends it early."""
    q, (verb, _, target) = p['practices'][st['practice']], told.partition(' ')
    if verb == 'go' and door_to(p, st, target) not in st['open']:
        raise ValueError(f'{told}: the door is shut')
    gives_way = verb == 'open' and target not in q.get('jammed', []) and is_level(p, st, target)
    for _ in range(lasts_steps(p, st, verb, target)):
        step(p, q, st, target if verb == 'level' else '')
        if st['ending'] or verb == 'level' and presses_kn(p, st, target)*1000 <= p['hand_n']*p['hands']['level_to_share']:
            break
    if st['ending']:
        return st
    if gives_way:
        st['open'] = sorted({*st['open'], target})
        rooms = joined(p, st, p['doors'][target]['between'][0])
        share_out(p, st, rooms, sum(st['gas_kg'][r] for r in rooms))
    elif verb == 'shut':
        st['open'] = [name for name in st['open'] if name != target]
    elif verb == 'go':
        st['at'] = target
        st['ending'] = verdict(p, q, st)
    return st


def snapshot(st):
    return dict(st, gas_kg=dict(st['gas_kg']), burnt_kg=dict(st['burnt_kg']), open=list(st['open']))


def rehearse(p, practice, route):
    st, out = begin(p, practice), []
    for told in route:
        st = do(p, st, told)
        out.append(dict(snapshot(st), does=told))
        if st['ending']:
            break
    return out


def contract(root=ROOT):
    import ring_leak
    import spec
    p = params(spec.load(Path(root))[0], load(root), ring_leak.load(root))
    return {'schema': 'WF_GETTING_OUT', 'version': 1, 'status': 'PROTOTYPE', 'use': 'SIMULATION_ONLY', 'params': p, 'tolerance': TOLERANCE,
            'checkpoints': {practice: {name: rehearse(p, practice, route) for name, route in routes.items()} for practice, routes in ROUTES.items()}}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


if __name__ == '__main__':
    shown = contract()
    print(json.dumps({k: v for k, v in shown['params'].items() if k != 'practices'}, indent=1))
    for practice, routes in shown['checkpoints'].items():
        for name, points in routes.items():
            print(f'{practice}, {name}: {points[-1]["ending"] or "goes on"}')
            for point in points:
                told = [f"{room} {kpa_in(shown['params'], point, room):.1f} kPa, oxygen {oxygen_kpa(shown['params'], point, room):.1f}, sight {sight_m(shown['params'], point, room):.1f} m"
                        for room in ('REFUGE', 'MIDDLE', 'LOCK', 'FRONT')]
                print(f"  {point['clock_s']:6.1f} s  {point['does']:10} {' | '.join(told)}")
