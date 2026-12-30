"""A hole in one closed section of a habitat ring: how its air leaves, what foam and new air do about it, and when its doors can be opened.
Standard library only. data/ring_leak.toml holds the choices; Godot repeats `advance` (godot/scripts/systems/ring_leak.gd) and must
reproduce `checkpoints` before it shows a leak.

Physics. The section's walls keep the air at cabin temperature, and outside is vacuum, so the hole stays choked: the outflow is
proportional to the pressure and the gas decays as gas_kg(t) = gas_kg(0) exp(-t / tau), tau = full_kg / outflow at cabin pressure. Oxygen
keeps its share of what is left. New air of the cabin's mixture enters at a constant rate. A door between two sections carries the
difference in pressure over its whole leaf.

A section goes WHOLE -> LEAKING -> FOAMING (still leaking until the foam has set) -> SEALED -> REFILLING -> PATCHED -> WHOLE.

    python3 src/wayfarer/ring_leak.py
"""
import json
import math
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
FILE = 'wf_ring_leak.json'
TOLERANCE = 1e-9
LOSING = ('LEAKING', 'FOAMING')


def load(root=ROOT):
    return tomllib.loads((Path(root)/'data/ring_leak.toml').read_text())


def choked_flow_kg_s(area_m2, discharge, pressure_pa, density_kg_m3, heat_capacity_ratio):
    g = heat_capacity_ratio
    return discharge*area_m2*math.sqrt(g*pressure_pa*density_kg_m3)*(2/(g+1))**((g+1)/2/(g-1))


def params(s, leak):
    import ring_circulation
    air = s['habitat']['atmosphere']
    pressure_pa = air['cabin_pressure_kpa']*1000.0
    density = ring_circulation.gas_density(s)
    sections = {c['id']: c for ring in (1, 2) for c in ring_circulation.compartments(s, ring)}
    doors = [d for ring in (1, 2) for d in ring_circulation.doors(s, ring)]
    outflow = choked_flow_kg_s(math.pi*leak['hole']['diameter_m']**2/4, leak['hole']['discharge'], pressure_pa, density,
                               leak['air']['heat_capacity_ratio'])
    return {'pressure_kpa': air['cabin_pressure_kpa'], 'oxygen_share': air['o2_fraction'], 'full_outflow_kg_s': outflow,
            'hole_mm': leak['hole']['diameter_m']*1000.0, 'wall_panels': leak['kit']['wall_panels'],
            'foam_sets_s': leak['kit']['foam_sets_s'], 'new_air_kg_s': leak['kit']['new_air_kg_s'],
            'masks_on_oxygen_kpa': leak['air']['masks_on_oxygen_kpa'], 'low_oxygen_kpa': leak['air']['low_oxygen_kpa'],
            'door_opens_below_kpa': leak['door']['pull_by_hand_n']/(doors[0]['width']*doors[0]['height'])/1000.0,
            'kits': {k['id']: {'section': k['mends'], 't_rad': [sections[k['mends']][edge] for edge in ('t0', 't1')],
                               'full_kg': sections[k['mends']]['gross_m3']*density,
                               'doors': [d['id'] for d in doors if k['mends'] in d['between']]} for k in leak['kits']}}


def whole(full_kg):
    return {'phase': 'WHOLE', 'gas_kg': full_kg, 'spent_kg': 0.0, 'foam_left_s': 0.0}


def advance(p, full_kg, state, seconds):
    st = dict(state)
    if st['phase'] in LOSING:
        losing_s = min(seconds, st['foam_left_s']) if st['phase'] == 'FOAMING' else seconds
        st['gas_kg'] *= math.exp(-losing_s*p['full_outflow_kg_s']/full_kg)
        if st['phase'] == 'FOAMING':
            st['foam_left_s'] -= losing_s
            if st['foam_left_s'] <= 0.0:
                st['phase'] = 'SEALED'
    elif st['phase'] == 'REFILLING':
        new_kg = min(p['new_air_kg_s']*seconds, full_kg-st['gas_kg'])
        st['gas_kg'] += new_kg
        st['spent_kg'] += new_kg
        if new_kg < p['new_air_kg_s']*seconds:
            st['gas_kg'], st['phase'] = full_kg, 'PATCHED'
    return st


def oxygen_kpa(p, full_kg, state):
    return p['pressure_kpa']*p['oxygen_share']*state['gas_kg']/full_kg


def seconds_to_oxygen(p, full_kg, kpa):
    return full_kg/p['full_outflow_kg_s']*math.log(p['pressure_kpa']*p['oxygen_share']/kpa)


REHEARSAL = [('LEAKING', 1500.0), ('FOAMING', 300.0), ('REFILLING', 100.0), ('REFILLING', 1200.0)]


def rehearse(p, full_kg):
    st, out = whole(full_kg), []
    for phase, seconds in REHEARSAL:
        if phase == 'FOAMING':
            st['foam_left_s'] = p['foam_sets_s']
        st = advance(p, full_kg, dict(st, phase=phase), seconds)
        out.append({'does': phase, 'seconds': seconds, 'phase': st['phase'], 'gas_kg': st['gas_kg'], 'spent_kg': st['spent_kg']})
    return out


def contract(root=ROOT):
    import spec
    p = params(spec.load(Path(root))[0], load(root))
    return {'schema': 'WF_RING_LEAK', 'version': 1, 'status': 'PROTOTYPE', 'params': p, 'tolerance': TOLERANCE,
            'checkpoints': {kit: rehearse(p, q['full_kg']) for kit, q in p['kits'].items()}}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


if __name__ == '__main__':
    shown = contract()
    print(json.dumps(shown, indent=1))
    for kit_id, kit in shown['params']['kits'].items():
        minutes = seconds_to_oxygen(shown['params'], kit['full_kg'], shown['params']['low_oxygen_kpa'])/60
        print(f"kit {kit_id}: {kit['section']} holds {kit['full_kg']:.1f} kg; {minutes:.1f} min to low oxygen")
