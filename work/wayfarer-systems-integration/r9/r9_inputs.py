"""R9 input numbers for PSA (owner brief 2026-12-03 15:02Z, PSA Phase IV section 5). Reads the WSI-1.0 data only; changes nothing.

    python3 work/wayfarer-systems-integration/r9/r9_inputs.py   # prints JSON, writes results/r9_inputs.json next to this file
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DX = -26.21725                       # production X = WSI X + DX (architecture.dx at ship length 341.93 m)
G0 = 9.80665
A_SP = 23.6e-6                       # AL6061 spine (wsi_1_0.json structural_materials)
A_RAIL = -0.5e-6                     # CFRP-HM rails set the cage's axial length
T_INT, T_LO, T_HI = 293.0, 200.0, 340.0   # ESTIMATE band: integration, cold soak, LOW-loop zone + margin (no owner row yet)

cfg = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())
st = json.loads((ROOT/'data/architecture/wsi_1_0_structure.json').read_text())
n = st['nodes']
sp = sorted((q for q in st['members'] if q['group'] == 'spine'), key=lambda q: n[q['a']][0])
thrust = cfg['mission']['thrust_N']
mp = st['mass_properties']
m_full, m_empty = mp['left 1.0']['mass_t'], mp['left 0.0']['mass_t']
states = {'1.0': m_full, '0.5': (m_full+m_empty)/2, '0.0': m_empty}
acc = {k: thrust/(m*1e3) for k, m in states.items()}

# node loads (full state, FE WSI10K_it0): change of axial force between adjacent spine segments
nodes = []
for q0, q1 in zip(sp, sp[1:]):
    x = n[q0['b']][0]
    dN = q1['N_MN']-q0['N_MN']
    nodes.append({'x_wsi': round(x, 2), 'x_prod': round(x+DX, 2), 'dN_MN_full': round(dN, 4)})
shell = sum(2*math.pi*q['r']*q['t']*math.dist(n[q['a']], n[q['b']])*2700/1e3 for q in sp)
aft = [q for q in sp if n[q['b']][0] <= 93.6+1e-6]
shell_aft = sum(2*math.pi*q['r']*q['t']*math.dist(n[q['a']], n[q['b']])*2700/1e3 for q in aft)

# hub-span lumped masses implied by the FE (constant: nothing on the spine holds propellant)
hub = {}
for nd in nodes:
    if 93.6 < nd['x_wsi'] < 107.0:
        m = abs(nd['dN_MN_full'])*1e6/acc['1.0']/1e3
        hub[nd['x_wsi']] = round(m, 1)

per_state = {}
for k, a in acc.items():
    per_state[k] = {'ship_t': round(states[k], 1), 'accel_g': round(a/G0, 4),
                    'aft_span_tension_at_datum_MN': round(shell_aft*1e3*a/1e6, 3),
                    'hub_node_loads_MN': {str(x): round(m*1e3*a/1e6, 3) for x, m in hub.items()}}

# thermal travel of the spine relative to the cage at each tie station (datum x 93.6 WSI)
ties = sorted({round(n[q['a']][0], 2) for q in st['members'] if q['group'].startswith('tie')})
def travel(x, T):
    return (A_SP-A_RAIL)*(T-T_INT)*(x-93.6)*1e3
trav = [{'x_wsi': x, 'x_prod': round(x+DX, 2), 'cold_mm': round(travel(x, T_LO), 1), 'hot_mm': round(travel(x, T_HI), 1)} for x in ties]

out = {'frame': {'psa_x': 'PSA X = WSI X (structure JSON)', 'production_x': f'WSI X {DX:+.5f}'},
       'spine': {'x_wsi': [n[sp[0]['a']][0], n[sp[-1]['b']][0]], 'r_m': sp[0]['r'], 't_m': sp[0]['t'], 'shell_t': round(shell, 1),
                 'aft_of_datum_t': round(shell_aft, 1), 'mm_per_K_at_aft_end': round((A_SP-A_RAIL)*(93.6-n[sp[0]['a']][0])*1e3, 2)},
       'segments_full_MN': [{'x_wsi': [round(n[q['a']][0], 2), round(n[q['b']][0], 2)], 'N_MN': q['N_MN']} for q in sp if n[q['a']][0] >= 88.0],
       'nodes_full': [nd for nd in nodes if nd['x_wsi'] >= 92.0],
       'hub_lumped_t': hub, 'states': per_state, 'thermal_band_K': [T_LO, T_INT, T_HI], 'tie_travel': trav,
       'cage_axial_shortening_mm_full_burn': next(c['axial_span_mm'] for c in st['checks'] if c['check'] == 'DEFLECTION')}
(Path(__file__).parent/'results').mkdir(exist_ok=True)
(Path(__file__).parent/'results'/'r9_inputs.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
