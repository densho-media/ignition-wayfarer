"""WSI Phase I closeout: assembles the one versioned joint configuration WSI-1.0 and the closeout record from the final runs.

Reads (all written by the closeout run order in NOTES.md):
  results/final/final_loop.json, final_point.json, cfg_itfinal.json     final.py (coupled resize, bypass TD-F, D2 materials, D6/D7/D8 rows)
  results/final/wsi_members_final.json, wsi_members_hub.json           members.py --final (bypass and the hub research alternative)
  results/final/dynamics.json                                          dynamics.py (WSI-P08, I-08 spin scan, 5-state lambda)
  results/final/systems.json, he3_eos.json, profiles.json              systems.py, he3.py, profiles.py
  results/final/reproduce_D_byp_ring_HM_lead.json                      reproduce.py (the 2bc640a lead rebuilt)
Writes:
  results/wsi_config.json, results/wsi_cp1.json                        WSI-1.0 (WSI-0.1 kept in results/history/)
  results/wsi_closeout.json                                            closure, convergence, ledger, assessment, registers, readiness

    python3 work/wayfarer-systems-integration/wsi/closeout.py
"""
import json
import time

from common import R, PSA, J
import blades

FN = R/'final'
CONFIG_ID = 'WSI-1.0'


def lam_min(stab):
    return min(s['lam'] for s in stab)


def check(mem, name):
    return next((c for c in mem['checks'] if c['check'] == name), None)


def convergence():
    rows = []
    for t, note in (('D_byp_ring_HM_lead', 'PSA lead on WSI-0.1 (2bc640a), reproduced exactly by reproduce.py'),
                    ('WSI10_it0', 'WSI-1.0 loop 1 it0: D2 materials, sized on the 13,64x kt point (guide ring radius freed)'),
                    ('WSI10_it1', 'WSI-1.0 loop 1 it1'),
                    ('WSI10F_it0', 'loop 2: + D6/D7/D8 rows (store 2.95 t, LOW growth, He-3 pumps)')):
        c = J(PSA/'results/p3_closure'/f'{t}.json')
        rows.append(dict(tag=t, note=note, structure_fe_t=c['structure_t'], stiffening_t=c.get('stiffening_t', 0.0), lam_min=lam_min(c['stability']),
                         f1_Hz=c['f1_Hz'], closed=c['closed']))
    def add(lp, note):
        for h in lp['history']:
            rows.append(dict(tag=h['closure']['tag'], note=note, sized_for_structure_t=h['sized_for_structure_t'], departure_t=h['point']['departure_t'],
                             propellant_t=h['point']['propellant_t'], ship_length_m=h['point']['ship_length_m'], structure_fe_t=h['closure']['structure_fe_t'],
                             stiffening_t=h['closure']['stiffening_t'], lam_min=h['closure']['lam_min'], f1_Hz=h['closure']['f1_Hz'], closed=h['closure']['closed'],
                             delta_t=h['delta_t']))
    add(J(FN/'final_loop_WSI10G.json'), 'loop 3: TD-D aft deck layer 0.65 m forward, clear of the ring sweep (member check SPOKES-RING)')
    add(J(FN/'final_loop_WSI10H.json'), 'loop 4: MRU lane caps (constant area, smaller radius) on module frames, rails, diag:14, collar:14 (member check MRU); '
                                        'f1 governs again; it3 f1 0.0949999999993 Hz = target within 1e-6 (closure3 exact comparison)')
    add(J(FN/'final_loop_WSI10J.json'), 'loop 5: continuation from WSI10H_it3 to the 2 t tolerance')
    loop = J(FN/'final_loop.json')
    add(loop, 'loop 6: radiator geometry correction (blades on the production planes 30/150/270, H6a column, LOW tab split panels +7.16 t, EXT-TA az 210), from WSI10J_it1')
    return rows, loop


def interfaces(mem, cfg):
    """I-07 (machinery excitation vs local member modes) and I-04 (EXT-TA lugs): bounded member checks on the final FE members."""
    import math
    import numpy as np
    import model as mdl
    import matlib
    matlib.register()
    X = np.array(mem['nodes'])

    def f_pinned(m):
        mt = mdl.MATS.get(m['mat'])
        if not mt:
            return None
        E = (mt['E'][1] if isinstance(mt['E'], list) else mt['E'])*1e9; L = float(np.linalg.norm(X[m['a']]-X[m['b']]))
        return math.pi/(2*L*L)*m['r']*math.sqrt(E/(2*mt['rho'])), L     # thin tube: EI/(rho A) = E r^2 / (2 rho)

    def seg(p, a, b):
        t = float(np.clip((p-a) @ (b-a)/max((b-a) @ (b-a), 1e-9), 0.0, 1.0)); return float(np.linalg.norm(a+t*(b-a)-p))

    eq = {e['id']: e for e in cfg['equipment']}; out = {}
    for name, ids, rad in (('L2 units (EM pumps 50-400 Hz)', [k for k in eq if k.startswith('PWR-L2U')], 6.0),
                           ('cryo stations (TAC 600-800 Hz)', [k for k in eq if k.startswith('CRYO-')], 3.0)):
        near = []
        for m in mem['members']:
            if m['fam'] == 'iface':
                continue
            mid = 0.5*(X[m['a']]+X[m['b']])
            for k in ids:
                c = np.array(eq[k]['cg']) if 'cg' in eq[k] else np.array(eq[k]['x'])
                env = eq[k].get('envelope', {})
                hit = (env.get('x') and env['x'][0]-2 <= mid[0] <= env['x'][1]+2 and math.hypot(mid[1], mid[2]) <= rad) or float(np.linalg.norm(mid-c)) <= rad
                if hit:
                    r = f_pinned(m)
                    if r:
                        near.append(dict(member=m['i'], fam=m['fam'], mat=m['mat'], L_m=r[1], f1_pinned_Hz=r[0], unit=k)); break
        near.sort(key=lambda d: d['f1_pinned_Hz'])
        band = (50.0, 400.0) if 'L2' in name else (600.0, 800.0)
        inband = [d for d in near if band[0]*0.8 <= d['f1_pinned_Hz'] <= band[1]*1.2]
        out[name] = dict(members=len(near), lowest=near[:5], band_Hz=band, in_band_pm20=len(inband),
                         verdict=(f'isolated mounts required (mount mode 5-10 Hz, transmissibility < 4 % at {band[0]:.0f} Hz); local member modes '
                                  f'{near[0]["f1_pinned_Hz"]:.0f}-{near[-1]["f1_pinned_Hz"]:.0f} Hz, {len(inband)} members within +-20 % of the band') if near else 'no members')
    ext = eq.get('EXT-TA'); lugs = []
    if ext:
        for q in [q for q in cfg['mounts'] if q['item'] == 'EXT-TA']:
            x, az = q['x'], q['az']
            if True:
                p = np.array([x, 6.6*math.cos(math.radians(az)), 6.6*math.sin(math.radians(az))])
                best = min(((seg(p, X[m['a']], X[m['b']]), m) for m in mem['members'] if m['fam'] in ('frame', 'rail', 'modframe', 'trans', 'ring', 'pickup', 'deck')),
                           key=lambda t: t[0])
                lugs.append(dict(lug=f'x {x:.1f} az {az:.0f}', nearest_member=best[1]['i'], fam=best[1]['fam'], mat=best[1]['mat'], distance_m=best[0]))
    out['I-04 EXT-TA lugs'] = dict(lugs=lugs, verdict=('CARRIED: each lug sits {:.1f}-{:.1f} m outboard of the nearest transition / rail node; a Ti-6Al-4V stub bracket per lug (tube r 0.10 m, '
                                    't 10 mm, ~45 kg each, ~0.2 t total, inside the explicit-joint allowance) takes it to the primary node; the rail is not '
                                    'drilled (CFRP: bonded/bolted Ti collar at the node)').format(min(l['distance_m'] for l in lugs), max(l['distance_m'] for l in lugs)) if lugs else 'n/a')
    return out


def main():
    rows, loop = convergence()
    fin = loop['final']; tag = fin['closure_tag']; pt = J(FN/'final_point.json')
    clo = J(PSA/'results/p3_closure'/f'{tag}.json')
    cc = J(FN/'cfg_itfinal.json'); cfg = cc['config']; cp = cc['cp']
    sysd = J(FN/'systems.json'); he3 = J(FN/'he3_eos.json'); prof = J(FN/'profiles.json'); dyn = J(FN/'dynamics.json')
    mem = J(FN/'wsi_members_final.json'); hub = J(FN/'wsi_members_hub.json'); rep = J(FN/'reproduce_D_byp_ring_HM_lead.json')
    hubc = J(PSA/'results/p3_closure/D_hub_ring_HM_noz.json')

    # ---- configuration WSI-1.0 -------------------------------------------------------------------------------------------------
    pl = sysd['low']['placement']; env = cfg['dimensions']['radiator_envelope']
    blades.apply(cfg)
    env.update(warm_x=pl['warm_x'], low_x=pl['low_x'], warm_low_boundary_x=pl['boundary_x'], T_warm_K=pl['T_warm_K'][1],
               note='WSI-D8 (O6): LOW/WARM boundary moved aft; WARM at 489 K is revision WSI-D9 of FT-09 (owner option A, 2026-12-02); blade planes and '
                    'stations from blades.py (radiator geometry correction)')
    cfg['id'] = CONFIG_ID
    cfg['status'] = ('STUDY / PROTOTYPE, Track F working configuration, structurally accepted candidate for owner review; noncanon; '
                     'production geometry, canon and Drive unchanged')
    cfg['supersedes'] = dict(id='WSI-0.1', kept='results/history/wsi_config_WSI-0.1.json', commit='2bc640a')
    cfg['closure'] = dict(psa_run=tag, structure_fe_t=clo['structure_t'], lam_min=lam_min(clo['stability']), f1_Hz=clo['f1_Hz'],
                          thrust_at='4 nozzle pickups (ring-node results historical and superseded)', criteria='lambda >= 1.95 and f1 >= 0.095 Hz at all depletion states (WSI-D5)',
                          deck_shift_m=0.65)
    cfg['he3_storage'] = dict(cfg.get('he3_storage', {}), eos=dict(status=he3['status'], findings=he3['findings'], hold=he3['hold']))
    cfg['shutdown_store'] = sysd['store']; cfg['low_growth'] = {k: v for k, v in sysd['low'].items() if k != 'placement'} | dict(placement=pl)
    cfg['mission']['profiles'] = prof['rows']
    (R/'wsi_config.json').write_text(json.dumps(cfg, indent=1, default=float))
    (R/'wsi_members.json').write_text((FN/'wsi_members_final.json').read_text())   # WSI-0.1 members kept in results/history/
    cp['config'] = cfg
    cp['history'][CONFIG_ID] = rows
    (R/'wsi_cp1.json').write_text(json.dumps(cp, indent=1, default=float))

    # ---- ledger and point --------------------------------------------------------------------------------------------------------
    L = cp['ledger']; cat = L['by_category_t']
    dry = pt['departure_t']-pt['loaded_t']
    mp = mem['mass_properties']
    ledger = dict(departure_t=pt['departure_t'], ledger_total_t=L['total_t'], dry_t=dry,
                  dry_definition='departure minus all loaded propellant (usable + residual/reserve); includes structure, tankage, machinery, habitats, payload',
                  end_of_mission_t=pt['end_t'], payload_t=cat.get('PAYLOAD', 0.0),
                  payload_note='the ledger payload category is the ECLSS CO2 reserve only; crew, habitats and science are ship systems (HISTORICAL rows)',
                  structure_installed_t=pt['structure_total_t'], structure_fe_t=clo['structure_t'], structure_items=cfg['structure']['items_t'],
                  propellant_usable_t=pt['propellant_t'], propellant_loaded_t=pt['loaded_t'], residual_reserve_t=pt['carried_t'],
                  loaded_by_species_t=pt['loaded_by_species_t'], tankage_t=pt['tankage_t'], by_category_t=cat, rows=len(L['rows']),
                  duplicates=L['duplicates'], check=L['check'], wsi_rows_t=pt['wsi_rows_t'],
                  dimensions=dict(ship_length_m=pt['ship_length_m'], farm_x=pt['farm_x'], brow_x=cfg['dimensions']['brow_x'],
                                  body_radius_m=cfg['dimensions']['body_radius_m'], ring_radius_m=30.0, radiator_r_max_m=env['r_max_m']),
                  mass_properties=mp,
                  mass_properties_note='FE assembled mass (structure + attached bodies) about its own CG; the FE body set lumps the ledger, so totals differ from the ledger by the unattached rows',
                  acceleration_g=dict(departure=pt['a_start_g'], end=pt['a_end_g']), burns=prof['rows'][0].get('burns'))

    # ---- structure and dynamics -------------------------------------------------------------------------------------------------
    dfl = check(mem, 'DEFLECTION'); refix = clo.get('strength_refix') or loop['history'][-1]['closure']['strength_refix']
    structure = dict(variant=f"H:bypass(TD-F):TD-D deck:CFRP-HM rails/Al-Li 2195 frames/Ti-6Al-4V fittings ({tag})", by_family_t=clo['by_family_t'],
                     members=mem['summary']['members'], stability=clo['stability'], lam_min=lam_min(clo['stability']), f1_Hz=clo['f1_Hz'],
                     stability_5_states=dyn['stability_5_states'], max_utilisation=refix.get('max_util_after', clo.get('start_max_utilisation')),
                     deflection_departure=dfl, checks=[c for c in mem['checks'] if not c['verdict'].startswith('INTENDED')],
                     reproduction=dict(run='D_byp_ring_HM_lead', structure_t=rep['structure_t'], saved_structure_t=rep['saved_structure_t'],
                                       f1_Hz=rep['f1_Hz'], saved_f1_Hz=rep['saved_f1_Hz'], max_utilisation=rep['max_utilisation'],
                                       reproduced=abs(rep['structure_t']-rep['saved_structure_t']) < 0.01))
    sc = dyn.get('spin_scan', [])
    dynamics = dict(tag=dyn['tag'], ring_rpm=dyn['ring_rpm'], f_spin_1x=dyn['f_spin_1x'], f_spin_2x=dyn['f_spin_2x'], spin_scan=sc,
                    crossing_2x=dyn.get('crossing_2x'), band15_2x_left=dyn.get('band15_2x_left'),
                    states=[dict(left=s['left'], f_elastic_Hz=s['f_elastic_Hz'][:4], node_imu_x=s['node_imu_x'],
                                 baseline_zeta0002=s['psa_baseline']['uncertainty']['zeta0.002']['stable'],
                                 baseline_aft_imu=s['psa_baseline']['degradation']['imu_aft']['stable'],
                                 notch_imu40=s['notch_imu40']['all_pass'], node_imu=s['node_imu']['all_pass'], notch_node_imu=s['notch_node_imu']['all_pass'],
                                 notch_node_detail=s['notch_node_imu'], node_detail=s['node_imu'],
                                 node_fails=[k for k, v in {**s['node_imu']['uncertainty'], **s['node_imu']['degradation']}.items() if not v['stable']]
                                            + ([] if s['node_imu']['nominal']['stable'] else ['nominal']), notch_aft_imu=s['notch_aft_imu']['stable']) for s in dyn['states']])
    notch_ok = all(s['notch_node_imu'] for s in dynamics['states']) if dynamics['states'] else None
    dynamics['node_imu_summary'] = {f"{s['left']:.2f}": s['node_fails'] for s in dynamics['states']}

    # ---- bypass vs hub ----------------------------------------------------------------------------------------------------------
    def row(name, c, m):
        d = check(m, 'DEFLECTION') or {}
        return dict(name=name, structure_fe_t=c['structure_t'], stiffening_t=c.get('stiffening_t'), lam_min=lam_min(c['stability']), f1_Hz=c['f1_Hz'], closed=c['closed'],
                    radial_mm=d.get('max_radial_mm'), lateral_mm=d.get('max_lateral_mm'),
                    checks={k: (check(m, k) or {}).get('verdict') for k in ('COLLAR-RING radial', 'SPOKES-RING axial', 'MRU swept tubes', 'HUB bore free (crew transfer, rotary couplings, ECLSS)')})
    compare = [row('Bypass TD-F (WSI-1.0, approved D1)', clo, mem), row('Hub path (research alternative, D_hub_ring_HM_noz on WSI-0.1)', hubc, hub)]

    itf = interfaces(mem, cfg)
    out = dict(config=CONFIG_ID, interfaces=itf, closure_tag=tag, written=time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()), converged=fin['converged'], convergence=rows,
               ledger=ledger, structure=structure, dynamics=dynamics, notch_node_all_states=notch_ok, systems=sysd, he3=he3, profiles=prof, compare=compare)
    (R/'wsi_closeout.json').write_text(json.dumps(out, indent=1, default=float))
    print(f'{CONFIG_ID}: {tag}, departure {pt["departure_t"]:,.1f} t, dry {dry:,.1f} t, structure {pt["structure_total_t"]:,.1f} t, '
          f'lambda {structure["lam_min"]:.3f}, f1 {min(clo["f1_Hz"].values()):.4f} Hz, util {structure["max_utilisation"]:.3f}, notch+node {notch_ok}')


if __name__ == '__main__':
    main()
