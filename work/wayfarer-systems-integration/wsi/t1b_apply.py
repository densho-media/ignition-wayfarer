"""WSI-1.1 T1-B into the production configuration (owner decision 2026-12-04): the insulation and cooler-head mass change of t1b.json
on the tankage and cryocooler rows and their bodies, the thermal ledger (cryo input, LOW cases) and the burn table.

The dry step is -8.5 t. The mission delta-v is fixed (architecture.mission: the same mass ratio per burn), so the end mass falls by the
same 8.5 t and the departure by 8.5 t x the mission mass ratio (2.72): about -23 t (0.14 %), far under the 0.5 % convergence criterion.
The vessels and structure stay as converged; the usable propellant falls by about 15 t, so the vessels load slightly less (fill drops
by 0.14 %; the residual reserve is unchanged).

    python3 work/wayfarer-systems-integration/wsi/t1b_apply.py      # edits data/architecture/wsi_1_0.json and wsi_1_0_bodies.json once
"""
import json
from pathlib import Path

import promote11 as pm

ROOT = Path(__file__).resolve().parents[3]
A = ROOT/'data/architecture'
T1B = json.loads((ROOT/'work/wayfarer-systems-integration/results/wsi11/t1b.json').read_text())
TAG = 'T1-B (owner 2026-12-04)'


def main():
    C = json.loads((A/'wsi_1_0.json').read_text()); B = json.loads((A/'wsi_1_0_bodies.json').read_text())
    L = C['ledger']
    if any(TAG in r.get('note', '') for r in L['rows']):
        raise SystemExit('T1-B already applied')
    m = T1B['mass']; d_tank = (m['blanket_20K_t']+m['inner_3K_t']+m['intercepts_3K_t']); d_cool = m['cooler_heads_t']; d = d_tank+d_cool
    for r in L['rows']:
        if r['item'].startswith('tankage (all vessels'):
            r['t'] += d_tank; r['note'] = (f'{TAG}: 20 K blanket 40 MLI -> 50 IMLI-class layers ({m["blanket_20K_t"]:+.1f} t), 3 K inner blanket '
                                         f'({m["inner_3K_t"]:+.1f} t) and support intercepts ({m["intercepts_3K_t"]:+.1f} t) on the helium-3 vessels')
        elif r['item'].startswith('cryocooler stations'):
            r['t'] += d_cool; r['note'] = f'{TAG}: heads re-sized to the {T1B["after"]["input_W"]/1e3:.0f} kW input ({d_cool:+.1f} t)'
    for k, v in (('TANKAGE', d_tank), ('REPLACEMENT', d_cool)):
        L['by_category_t'][k] += v
    L['tankage_t'] += d_tank
    old_dep = L['departure_t']; R4 = L['departure_t']/L['end_of_mission_t']
    end = L['end_of_mission_t']+d; dep = end*R4; du = (dep-end)-L['propellant_usable_t']     # usable propellant change (negative)
    U0 = L['propellant_usable_t']; f_u = (U0+du)/U0
    L.update(departure_t=dep, end_of_mission_t=end, dry_t=L['dry_t']+d, ledger_total_t=L['ledger_total_t']+d+du, rows_total_t=L['rows_total_t']+d+du,
             propellant_usable_t=U0+du, propellant_loaded_t=L['propellant_loaded_t']+du)
    L['by_category_t']['PROPELLANT'] += du
    for r in L['rows']:
        if r.get('cat') == 'PROPELLANT':
            r['t'] *= f_u; r['note'] = f'{TAG}: usable propellant at the lighter ship (same delta-v)'
    P = C['propellant']; sp_u = P['species_t']; carried = P['carried_t']; Ltot = P['loaded_t']
    for sp in sp_u:
        L['loaded_by_species_t'][sp] += sp_u[sp]*(f_u-1)
        sp_u[sp] *= f_u
    P['mission_t'] *= f_u; P['loaded_t'] = sum(sp_u.values())+carried
    for v in C['tanks']['vessels']:            # each vessel's usable share falls by f_u, its residual share stays
        g = v['loaded_t']; v['loaded_t'] = g-g*(1-carried/Ltot)*(1-f_u); v['fill'] *= v['loaded_t']/g
    L['t1b_propellant'] = dict(usable_change_t=du, departure_change_t=dep-old_dep, mass_ratio_mission=R4,
                               note='vessels keep their converged volume; the fill falls slightly, the residual reserve is unchanged')
    L['acceleration_g'] = dict(departure=pm.THRUST_N/(dep*1e3*pm.G0), end=pm.THRUST_N/(end*1e3*pm.G0))
    L['burns'] = pm.burns(dep*1e3, (dep/end)**(1/pm.BURNS))
    L['check'] = f'ledger total {L["ledger_total_t"]:,.1f} t vs coupled departure {dep:,.1f} t ({TAG}: {d:+.1f} t on the it3 point, propellant unchanged)'
    L['t1b'] = dict(step_t=d, step_fraction=d/old_dep, rule='under the 0.5 % convergence criterion: vessels, propellant and structure stay as converged',
                    mass=m, source='work/wayfarer-systems-integration/results/wsi11/t1b.json')
    # bodies: the vessel shells carry the insulation, the CRYO stations the heads
    he3 = {v['id'] for v in C['tanks']['vessels'] if v['species'] == 'helium-3'}
    full = next(st for st in B['states'] if st['left'] == 1.0); empty = next(st for st in B['states'] if st['left'] == 0.0)
    e = {b['name']: b['m'] for b in empty['bodies'] if b.get('owner') == 'propellant'}
    PROP_U = {b['name']: b['m']-e[b['name']] for b in full['bodies'] if b.get('owner') == 'propellant'}
    for st in B['states']:
        shells = [b for b in st['bodies'] if b['name'].startswith('vessel ') and b['name'].endswith(' shell')]
        cryo = [b for b in st['bodies'] if b['name'].startswith('cryocooler stations')]
        tot = sum(b['m'] for b in shells)
        for b in shells:
            vid = b['name'].split()[1]
            add = m['blanket_20K_t']*1e3*b['m']/tot+((m['inner_3K_t']+m['intercepts_3K_t'])*1e3/len(he3) if vid in he3 else 0.0)
            f = (b['m']+add)/b['m']; b['m'] += add; b['I'] = [[x*f for x in row] for row in b['I']]
        for b in st['bodies']:
            if b.get('owner') == 'propellant':
                usable = PROP_U[b['name']]
                b['m'] += st['left']*usable*(f_u-1)
        for b in cryo:
            f = (b['m']+d_cool*1e3/len(cryo))/b['m']; b['m'] *= f; b['I'] = [[x*f for x in row] for row in b['I']]
    B['provenance']['t1b'] = f'{TAG}: vessel shells and cryocooler stations re-massed ({d:+.2f} t in every state)'
    # thermal ledger
    T = C['thermal_ledger']; a = T1B['after']; low = T['low']; cap2 = T1B['capacity']['both_loops_W']; cap1 = T1B['capacity']['one_loop_W']
    T['cryo_input_W'] = a['input_W']; T['cryo_reject_W'] = a['reject_W']
    low.update(one_loop_W=a['low_load_W'], nominal_margin_W=cap2-a['low_load_W'], one_loop_margin_W=cap1-a['low_load_W'],
               recovery_load_W=a['recovery_reject_W']+T1B['capacity']['avionics_and_other_W'],
               recovery_both_loops_margin_W=a['cases']['both_recovery_margin_W'],
               recovery_rule=(f'both loops: the full 125 % re-cool fits; one loop lost: coolers at 100 % plus a '
                              f'{100*a["cases"]["one_loop_recovery"]["surge_fraction_of_nominal"]:.1f} % surge, re-cool at '
                              f'{100*a["cases"]["one_loop_recovery"]["rate_vs_full_recovery"]:.0f} % of the full rate, no boil-off'),
               t1b_note=(f'{TAG}: farm insulation cuts ingress x{T1B["factors"]["ingress_total"]:.3f} (20 K x{T1B["factors"]["leak_20K"]:.3f}, '
                         f'3 K x{T1B["factors"]["leak_3K"]:.3f}); cryo input {T1B["before"]["input_W"]/1e3:.0f} -> {a["input_W"]/1e3:.0f} kW, LOW one-loop margin '
                         f'{T1B["before"]["cases"]["one_loop_nominal_margin_W"]/1e3:.0f} -> {a["cases"]["one_loop_nominal_margin_W"]/1e3:.0f} kW (results/wsi11/t1b.json)'))
    low.pop('wsi11_note', None)
    (A/'wsi_1_0.json').write_text(json.dumps(C, indent=1)+'\n'); (A/'wsi_1_0_bodies.json').write_text(json.dumps(B))
    print(f'T1-B applied: dry {d:+.2f} t, departure {dep-old_dep:+.2f} t ({100*(dep-old_dep)/old_dep:+.3f} %) to {dep:,.1f} t, a0 {L["acceleration_g"]["departure"]:.4f} g, '
          f'burns {[round(b["days"], 1) for b in L["burns"]]}')


if __name__ == '__main__':
    main()
