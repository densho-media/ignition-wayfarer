"""A ring's balance: three water stores a third of a turn apart, the people, and the pull on the axle when they do not cancel.
Standard library only. data/ring_trim.toml holds the choices; Godot repeats `fill` and `trim` (godot/scripts/systems/ring_trim.gd) and must
reproduce `checkpoints` before it shows a balance.

Physics. Every mass pulls outward with m r w^2. The pulls cancel when the sum of m r over the ring, as vectors in its plane, is zero; what is
left over (kg m) turns with the ring and shakes the ship once each turn with the force e w^2. The ring itself is taken as balanced while its
people are spread out and its stores are equally full. Water only moves between stores, so its mass is conserved.

Emptying the imbalance e: with unit vectors u_k a third of a turn apart, the store changes d_k = -2/3 (e . u_k) / r add up to zero and cancel e.

    python3 src/wayfarer/ring_trim.py
"""
import json
import math
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
FILE = 'wf_ring_trim.json'
TOLERANCE = 1e-9
SPREAD_OUT = -1


def load(root=ROOT):
    return tomllib.loads((Path(root)/'data/ring_trim.toml').read_text())


def params(s, balance):
    import habitat_ring
    import mass_model
    water, wobble, people = balance['water'], balance['wobble'], balance['people']
    ring_water_kg = habitat_ring.water_item(s)['rotating_allowance_kg']/habitat_ring.ring_count(s)
    sectors = len(water['tank'])
    return {'tanks': [{'name': t['name'], 'angle_deg': (t['sector']-1)*360.0/sectors} for t in water['tank']],
            'tank_kg': ring_water_kg/sectors, 'radius_m': water['radius_m'], 'pump_kg_s': water['pump_kg_s'],
            'spin_rad_s': habitat_ring.dynamics(s)['omega_rad_s'], 'floor_radius_m': habitat_ring.floor(s), 'limit_kg_m': wobble['limit_kg_m'], 'at_limit_mm': wobble['at_limit_mm'],
            'smooth_kg_m': wobble['smooth_kg_m'], 'shown_to_kg_m': wobble['shown_to_kg_m'], 'people': people['count'],
            'people_kg_m': people['count']*mass_model.q(s)['person_kg']*habitat_ring.floor(s), 'places': people['place']}


def rings(s, balance):
    """What differs between the rings: which way each turns (1 toward growing angles) and where its people gather."""
    import crew_dynamics
    return {'RING_A': {'turns': crew_dynamics.ring_sign(s, 0), 'places': balance['people']['place']},
            'RING_B': {'turns': crew_dynamics.ring_sign(s, 1), 'places': balance['people']['place_in_ring_b']}}


def even(p):
    return {'kg': [p['tank_kg'] for _ in p['tanks']], 'place': SPREAD_OUT}


def toward(angle_deg):
    return math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))


def imbalance_kg_m(p, state):
    pulls = [(kg*p['radius_m'], toward(tank['angle_deg'])) for kg, tank in zip(state['kg'], p['tanks'])]
    if state['place'] != SPREAD_OUT:
        pulls.append((p['people_kg_m'], toward(p['places'][state['place']]['angle_deg'])))
    return sum(m*u[0] for m, u in pulls), sum(m*u[1] for m, u in pulls)


def fill(p, state, tank, seconds):
    """Water from the other two stores, half from each, for as long as both have some."""
    others = [i for i in range(len(state['kg'])) if i != tank]
    moved = min([p['pump_kg_s']*seconds]+[state['kg'][i]*len(others) for i in others])
    return dict(state, kg=[kg+(moved if i == tank else -moved/len(others)) for i, kg in enumerate(state['kg'])])


def trim(p, state, seconds):
    e = imbalance_kg_m(p, state)
    changes = [-2/3*(e[0]*u[0]+e[1]*u[1])/p['radius_m'] for u in (toward(t['angle_deg']) for t in p['tanks'])]
    to_move = sum(c for c in changes if c > 0.0)
    done = min(1.0, p['pump_kg_s']*seconds/to_move) if to_move > 0.0 else 0.0
    return dict(state, kg=[kg+done*c for kg, c in zip(state['kg'], changes)])


def pull_on_axle_n(p, state):
    return math.hypot(*imbalance_kg_m(p, state))*p['spin_rad_s']**2


def wobble_mm(p, state):
    return math.hypot(*imbalance_kg_m(p, state))*p['at_limit_mm']/p['limit_kg_m']


REHEARSAL = [('people', 0, 0.0), ('fill', 1, 200.0), ('trim', 0, 100.0), ('trim', 0, 3600.0), ('people', 1, 0.0), ('fill', 0, 300.0)]


def rehearse(p):
    st, out = even(p), []
    for does, which, seconds in REHEARSAL:
        if does == 'people':
            st = dict(st, place=which)
        else:
            st = fill(p, st, which, seconds) if does == 'fill' else trim(p, st, seconds)
        out.append({'does': does, 'which': which, 'seconds': seconds, 'kg': st['kg'], 'imbalance_kg_m': list(imbalance_kg_m(p, st))})
    return out


def contract(root=ROOT):
    import spec
    s, balance = spec.load(Path(root))[0], load(root)
    p = params(s, balance)
    return {'schema': 'WF_RING_TRIM', 'version': 2, 'status': 'PROTOTYPE', 'params': p, 'rings': rings(s, balance), 'tolerance_kg': TOLERANCE*p['tank_kg'],
            'checkpoints': rehearse(p)}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


if __name__ == '__main__':
    shown = contract()
    print(json.dumps(shown, indent=1))
    crowd = dict(even(shown['params']), place=0)
    print(f"all at one table: {wobble_mm(shown['params'], crowd):.1f} mm, {pull_on_axle_n(shown['params'], crowd):.0f} N on the axle")
