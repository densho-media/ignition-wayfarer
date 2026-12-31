"""Fire practice in one machine bay: the bay closes, carbon dioxide drives its air out until no fire can burn, the bay waits, new air drives the
carbon dioxide out and the bay opens. Standard library only. data/bay_fire.toml holds the choices; Godot repeats `advance`
(godot/scripts/systems/bay_fire.gd) and must reproduce `checkpoints` before it offers a practice.

Physics. The bay stays at cabin pressure, because its front cannot carry a vacuum: what flows in drives the same volume of the well-mixed gas
overboard. With m kg of a gas of density d in a bay of V m3 the share of what was there before falls as exp(-m/(d V)). The carbon dioxide
left when the bay opens goes into the ring.

A bay goes OPEN -> CLOSING -> FLOODING -> WAITING -> AIRING -> OPEN. The front ends CLOSING; time ends the others.

    python3 src/wayfarer/bay_fire.py
"""
import json
import math
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
FILE = 'wf_bay_fire.json'
TOLERANCE = 1e-9
CO2_KG_MOL = 0.04401
O2_KG_MOL, N2_KG_MOL = 0.031998, 0.028014
REHEARSAL_S = (60.0, 200.0, 700.0, 300.0, 3600.0)


def load(root=ROOT):
    return tomllib.loads((Path(root)/'data/bay_fire.toml').read_text())


def machine_bays(s):
    import ring_bays
    return {p['id']: p for ring in (1, 2) for p in ring_bays.opened(s, ring) if p['kind'] == 'machine'}


def params(s, choices, breathing):
    import ring_bays
    import ring_circulation
    air = s['habitat']['atmosphere']
    air_kg_m3 = ring_circulation.gas_density(s)
    co2_kg_m3 = air_kg_m3*CO2_KG_MOL/(air['o2_fraction']*O2_KG_MOL+air['n2_balance_fraction']*N2_KG_MOL)
    gas, new_air = choices['gas'], choices['new_air']
    bays = {}
    for code, place in machine_bays(s).items():
        volume = ring_bays.clear_m3(s, place)
        flooded_share = 1-gas['oxygen_share_a_fire_dies_at']/air['o2_fraction']
        bays[code] = dict({k: v for k, v in choices['bays'][code].items() if k != 'source'}, volume_m3=volume,
                          co2_kg=-co2_kg_m3*volume*math.log(1-flooded_share),
                          new_air_kg=air_kg_m3*volume*math.log(flooded_share/new_air['opens_at_co2_share']))
    return {'oxygen_share': air['o2_fraction'], 'fire_dies_at_oxygen_share': gas['oxygen_share_a_fire_dies_at'],
            'masks_on_oxygen_share': breathing['masks_on_oxygen_kpa']/air['cabin_pressure_kpa'], 'low_oxygen_share': breathing['low_oxygen_kpa']/air['cabin_pressure_kpa'],
            'co2_kg_m3': co2_kg_m3, 'air_kg_m3': air_kg_m3,
            'co2_kg_s': gas['co2_kg_s'], 'waits_s': gas['fire_stays_out_after_s'], 'new_air_kg_s': new_air['kg_s'], 'bays': bays}


def ready():
    return {'phase': 'OPEN', 'co2_kg': 0.0, 'waited_s': 0.0, 'new_air_kg': 0.0}


def close_and_flood():
    return dict(ready(), phase='FLOODING')


def co2_share(p, bay, state):
    volume = bay['volume_m3']
    return (1-math.exp(-state['co2_kg']/(p['co2_kg_m3']*volume)))*math.exp(-state['new_air_kg']/(p['air_kg_m3']*volume))


def oxygen_share(p, bay, state):
    return p['oxygen_share']*(1-co2_share(p, bay, state))


def co2_left_kg(p, bay, state):
    return co2_share(p, bay, state)*p['co2_kg_m3']*bay['volume_m3']


def advance(p, bay, state, seconds):
    """Any time ahead in one go: a phase that ends on the way hands the rest of the time to the next one."""
    st = dict(state)
    for phase, amount, a_second, full, following in (('FLOODING', 'co2_kg', p['co2_kg_s'], bay['co2_kg'], 'WAITING'), ('WAITING', 'waited_s', 1.0, p['waits_s'], 'AIRING'),
                                                     ('AIRING', 'new_air_kg', p['new_air_kg_s'], bay['new_air_kg'], 'OPEN')):
        if st['phase'] == phase:
            needs_s = (full-st[amount])/a_second
            if seconds < needs_s:
                st[amount] += a_second*seconds
                break
            st[amount], st['phase'] = full, following
            seconds -= needs_s
    return st


def lasts_s(p, bay):
    return bay['co2_kg']/p['co2_kg_s']+p['waits_s']+bay['new_air_kg']/p['new_air_kg_s']


def rehearse(p, bay):
    state, out = close_and_flood(), []
    for seconds in REHEARSAL_S:
        state = advance(p, bay, state, seconds)
        out.append(dict(state, seconds=seconds, oxygen_share=oxygen_share(p, bay, state)))
    return out


def contract(root=ROOT):
    import ring_leak
    import spec
    p = params(spec.load(Path(root))[0], load(root), ring_leak.load(root)['air'])
    return {'schema': 'WF_BAY_FIRE', 'version': 1, 'status': 'PROTOTYPE', 'params': p, 'tolerance': TOLERANCE,
            'checkpoints': {code: rehearse(p, bay) for code, bay in p['bays'].items()}}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


if __name__ == '__main__':
    shown = contract()['params']
    for code, bay in shown['bays'].items():
        print(f"{code}: {bay['volume_m3']:.1f} m3, {bay['co2_kg']:.1f} kg of carbon dioxide, {bay['new_air_kg']:.1f} kg of new air, {lasts_s(shown, bay)/60:.0f} min")
