"""WSI-1.1 promotion (owner brief 2026-12-03 20:58Z, sections 4, 11, 14 CP3): writes the converged WSI-1.1 point into the production
architecture files, in place of WSI-1.0.

    python3 work/wayfarer-systems-integration/wsi/promote11.py [tag]      # default it3

Inputs (all in results/wsi11/ unless noted):
  point_<tag>.json                          wsi11.py: the coupled point and ledger (final.configure) on the PSA closure
  psa_input_WSI-1.1_<tag>.json              the placed bodies per depletion state (psa-input/1)
  psa_<closure>_handoff.json, _members.json PSA's closure package and member export (P4_WSI11i2_robust_byp, PSA 6534fd5)
  results/final/cfg_itwsi11_<tag>.json      the configuration that point was solved on
Writes data/architecture/wsi_1_0.json (file name kept: every production reader names it; provenance.config_id says WSI-1.1),
wsi_1_0_bodies.json and wsi_1_0_structure.json.

Merge rule: production wsi_1_0.json keeps every promotion-only section and every value the study code does not own (H6a column and mounts,
radiator layout, hot reserve, owner decisions). From the solved configuration it takes only what the WSI-1.1 mass change moves: the farm
and Brow stations, ship length, tanks, propellant, the farm and cryocooler equipment, the ledger and the cryogenic heat. STUDY / PROTOTYPE.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
W = ROOT/'work/wayfarer-systems-integration/results'
OUT = ROOT/'data/architecture'
THRUST_N = 21770763.000706356
G0 = 9.80665
VE = 19201172.08
BURNS = 4
CLOSURE = 'P4_WSI11i2_robust_byp'
PSA_COMMIT = '6534fd5'
SH_TABLE = W/'wsi11'


def burns(m0, Rb):
    mdot = THRUST_N/VE; out = []; m = m0
    for i in range(BURNS):
        m1 = m/Rb; out.append(dict(burn=i+1, m_start_t=m/1e3, m_end_t=m1/1e3, a_start_g=THRUST_N/m/G0, a_end_g=THRUST_N/m1/G0, days=(m-m1)/mdot/86400))
        m = m1
    return out


def main(tag='it3'):
    C = json.loads((OUT/'wsi_1_0.json').read_text())
    pt = json.loads((W/'wsi11'/f'point_{tag}.json').read_text()); P = pt['point']; CPL = pt['cp']['ledger']
    cfg = json.loads((W/'final'/f'cfg_itwsi11_{tag}.json').read_text())['config']
    snap = json.loads((W/'wsi11'/f'psa_input_WSI-1.1_{tag}.json').read_text())
    H = json.loads((W/'wsi11'/f'psa_{CLOSURE}_handoff.json').read_text())
    MEM = json.loads((W/'wsi11'/f'psa_{CLOSURE}_members.json').read_text())
    sep = json.loads((W/'wsi11'/'separation.json').read_text())
    old = dict(departure_t=C['ledger']['departure_t'], ship_length_m=C['dimensions']['ship_length_m'], dry_t=C['ledger']['dry_t'],
               propellant_loaded_t=C['ledger']['propellant_loaded_t'], tankage_t=C['ledger']['tankage_t'],
               structure_installed_t=C['ledger']['structure_installed_t'], cryo_input_W=C['thermal_ledger']['cryo_input_W'])

    # ---- dimensions, tanks, propellant, farm / Brow / cryocooler equipment
    for k in ('ship_length_m', 'farm_x', 'brow_x'):
        C['dimensions'][k] = cfg['dimensions'][k]
    C['tanks'] = cfg['tanks']; C['propellant'] = cfg['propellant']
    new_eq = {e['id']: e for e in cfg['equipment']}
    moved = []
    for i, e in enumerate(C['equipment']):
        if e['id'].startswith(('FARM-', 'CRYO-', 'BROW-')):
            C['equipment'][i] = new_eq[e['id']]; moved.append(e['id'])

    # ---- ledger
    L = C['ledger']; dep = P['departure_t']; end = P['end_t']; loaded = P['loaded_t']; usable = P['propellant_t']
    st = H['structure']; nonfe = {'protective casing (secondary)': 22.446051191368355, 'rotating ring structure (2 rings)': 24.782270256551865}
    L.update(departure_t=dep, ledger_total_t=CPL['total_t'], rows_total_t=CPL['total_t'], dry_t=dep-loaded, end_of_mission_t=end,
             structure_fe_t=st['total_t'], structure_installed_t=st['total_t']+sum(nonfe.values()),
             structure_items={'FE members (P4_WSI11i2_robust_byp: R1 robust + per-event bypass, by family)': st['members_t'],
                              'generic joints and fittings (Ti-6Al-4V)': st['fittings_t'], **nonfe},
             propellant_usable_t=usable, propellant_loaded_t=loaded, residual_reserve_t=loaded-usable,
             loaded_by_species_t=P['loaded_by_species_t'], tankage_t=P['tankage_t'], by_category_t=CPL['by_category_t'],
             duplicates=CPL['duplicates'], overlap_checks=CPL['overlap_checks'], check=CPL['check'], rows=CPL['rows'], wsi_rows_t=P['wsi_rows_t'],
             acceleration_g=dict(departure=THRUST_N/(dep*1e3*G0), end=THRUST_N/(end*1e3*G0)),
             burns=burns(dep*1e3, (dep/end)**(1/BURNS)))
    L['dimensions'] = dict(L['dimensions'], ship_length_m=cfg['dimensions']['ship_length_m'], farm_x=cfg['dimensions']['farm_x'],
                           brow_x=cfg['dimensions']['brow_x'])
    L['mass_properties'] = {f"left {r['left']}": dict(mass_t=r['mass_fe_t'], cg_m=r['cg_src'])
                            for r in H['verification']['mass_placement']['rows'] if r['left'] in (1.0, 0.0)}
    L['mass_properties_note'] = ('PSA FE assembled mass (bodies attached to the members, structure excluded) and its CG, WSI frame, from the '
                                 f'{CLOSURE} handoff verification; inertia in the PSA package')
    wsi11_rows = P['rows']                                                     # the WSI-1.0 D6-D8 / tab rows and every WSI-1.1 row
    L['hardening_rows'] = [dict(item=r['item'], t=round(r['t'], 3), cat=r['cat'], owner=r['owner']) for r in wsi11_rows]
    hm = L['hardening_mass']
    hm.update(adopted=True, status=('ADOPTED in WSI-1.1 (owner brief 2026-12-03 20:58Z): the rows are flown ledger rows; the T-A vessels are '
                                    'stretched for the propellant and PSA re-closed the structure at the converged load'),
              departure_t=dep, dry_t=dep-loaded, propellant_loaded_t=loaded, end_of_mission_t=end,
              acceleration_g=L['acceleration_g'], convergence=convergence())
    hm['consequences'] = [f"departure {old['departure_t']:,.1f} -> {dep:,.1f} t (+{100*(dep/old['departure_t']-1):.1f} %)",
                          f"ship {old['ship_length_m']:.2f} -> {cfg['dimensions']['ship_length_m']:.2f} m (T-A vessels stretched forward, farm +{P['farm_added_m']:.2f} m)",
                          f"first burn {L['burns'][0]['days']:.1f} days at 21.8 MN, 0.136-0.368 g"]

    # ---- cryogenic heat into LOW (farm grows): recompute the LOW margins; no area change here (owner decision WSI-1.1-T1)
    T = C['thermal_ledger']; r = T['cryo_reject_W']/T['cryo_input_W']; rec = (T['low']['recovery_load_W']-T['low']['one_loop_W'])/T['cryo_input_W']
    cryo = P['cryo_input_W']; d_rej = cryo*r-T['cryo_reject_W']
    one_cap = T['low']['one_loop_W']-T['low']['one_loop_margin_W']        # one-loop capacity (the WSI-D8 sizing point)
    load = T['low']['one_loop_W']+d_rej
    T.update(cryo_input_W=cryo, cryo_reject_W=cryo*r)
    T['low'] = dict(T['low'], one_loop_W=load, nominal_margin_W=T['low']['capacity_W']-load, one_loop_margin_W=one_cap-load,
                    recovery_load_W=load+rec*cryo, recovery_both_loops_margin_W=T['low']['capacity_W']-load-rec*cryo,
                    wsi11_note=('WSI-1.1: the longer farm raises the cryocooler input to %.3f MW (+%.0f kW rejected into LOW); the LOW area is '
                                'unchanged, so the one-loop-lost case is %.0f kW short. Owner decision WSI-1.1-T1 (results/wsi11/low_growth.json).')
                    % (cryo/1e6, d_rej/1e3, (load-one_cap)/1e3))

    # ---- structure summary and provenance
    rows = H['stability']['rows']
    C['structure_summary'] = dict(fe_t=st['total_t'], lam_min=min(min(q['lam_static'], q['lam_follower']) for q in rows),
                                  f1_Hz={str(q['left']): q['f1_Hz'] for q in rows}, max_utilisation=0.97, closure=CLOSURE,
                                  source=f'PSA {PSA_COMMIT} results/p3_handoff/{CLOSURE}@56bcb3c.json')
    pv = C['provenance']
    pv['supersedes'] = dict(config_id=pv['config_id'], closure_tag=pv['closure_tag'], source_commit=pv['source_commit'],
                            departure_t=old['departure_t'], ship_length_m=old['ship_length_m'])
    pv.update(config_id='WSI-1.1', closure_tag=f'{CLOSURE} / point {tag}', source_commit='claude/cloud/wayfarer-systems-integration CP3',
              generated_by='work/wayfarer-systems-integration/wsi (wsi11.py, promote11.py) on the WSI-1.0 promotion; research pin 6b863dd',
              owner_acceptance=pv['owner_acceptance']+'; 2026-12-03 20:58Z WSI-1.1 Final Structural and Systems Integration: converge and promote '
                                                      'on the WSI branch (no squash, no deploy, no canon change)')
    pv['wsi11'] = dict(old=old, utility_separation_t=sep['dry_mass_t'], equipment_moved=moved,
                       note='mass, tanks, farm and Brow stations from the converged point; H6a, mounts, radiator layout and reserves unchanged')

    # ---- bodies and structure
    B = json.loads((OUT/'wsi_1_0_bodies.json').read_text())
    B['provenance'] = dict(B['provenance'], config_id='WSI-1.1', source=f'work/wayfarer-systems-integration/results/wsi11/psa_input_WSI-1.1_{tag}.json '
                           '(psa-input/1, frame wsi-research)', source_commit=snap['source_sha'][:7])
    B['states'] = snap['states']
    S = json.loads((OUT/'wsi_1_0_structure.json').read_text())
    S.update(provenance=dict(S['provenance'], config_id='WSI-1.1', closure_tag=CLOSURE, source_commit=PSA_COMMIT,
                             source=f'PSA {CLOSURE}@56bcb3c members export (5,591 members; R1 robust + per-event pair-loss bypass)',
                             psa=MEM['provenance']),
             structure_t=MEM['structure_t'], nodes=MEM['nodes'], members=MEM['members'],
             mass_properties=L['mass_properties'])
    S['structure_note'] = MEM['structure_note']
    for f, d in (('wsi_1_0.json', C), ('wsi_1_0_bodies.json', B), ('wsi_1_0_structure.json', S)):
        (OUT/f).write_text(json.dumps(d, indent=1 if f == 'wsi_1_0.json' else None, default=float)+('\n' if f == 'wsi_1_0.json' else ''))
    print(f"WSI-1.1 promoted: departure {dep:,.1f} t, ship {cfg['dimensions']['ship_length_m']:.4f} m, structure {st['total_t']:,.1f} t, "
          f"cryo {cryo/1e6:.3f} MW, LOW one-loop margin {(one_cap-load)/1e3:+.0f} kW, burns {[round(b['days'], 1) for b in L['burns']]}")


def convergence():
    rows = []
    for tag, clo in (('byp4', 'P4_WSI10_robust_byp4'), ('it1', 'P4_WSI11_robust_byp'), ('it2', 'P4_WSI11i1_robust_byp'), ('it3', 'P4_WSI11i2_robust_byp')):
        p = json.loads((SH_TABLE/f'point_{tag}.json').read_text())['point']
        rows.append(dict(point=tag, structure_closure=clo, structure_line_t=p['structure_total_t'], departure_t=p['departure_t'],
                         ship_length_m=p['ship_length_m']))
    return dict(rows=rows, rule='iterate WSI point <-> PSA robust closure until the departure step is under 0.5 %',
                last_step_pct=100*(rows[-1]['departure_t']/rows[-2]['departure_t']-1))


if __name__ == '__main__':
    main(*sys.argv[1:2])
