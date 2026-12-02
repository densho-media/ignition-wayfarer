"""WSI closeout (owner brief 2026-12-02): final coupled resizing of the approved bypass architecture (WSI-D1 TD-F bypass, D2 materials,
D3 T-A, D4 0.016 c sizing, D5 stiffness closure of I-08, D6 He-3 H1 with the bounded property check, D7 shutdown store, D8 LOW growth).

Loop (one authoritative configuration per iterate, superseding WSI-0.1):
  1 structure + machinery mass  -> 2 mission propellant -> 3 tank geometry and supports -> 4 cryo loads -> 5 electrical / radiators
  (consolidate.py via common.issa_point, He-3 at the H1 effective density)  -> 6 FE: thrust at the four nozzle pickups, strength
  envelope at every depletion state, strength re-fix, then the PSA closure (lambda >= 1.95 static and follower, f1 >= 0.095 Hz)
  -> 7 updated structure mass. Repeat until the structure used to size the ship is the structure sized on that ship (|d| < TOL t).
The PSA lead (D_byp_ring_HM_lead, dd6b3dd) is the start; ring-node results stay historical screening evidence (superseded).

    python3 work/wayfarer-systems-integration/wsi/final.py            # -> results/final/final_loop.json, results/final/cfg_<it>.json

STUDY / PROTOTYPE, Track F working configuration (WSI-1.0); noncanon; production geometry unchanged.
"""
import contextlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

import common
from common import PSA, R, STRUCT_LINE_T, THRUST_N, G0
import foundation as fd
import matlib
import analysis as an
import analysis3 as a3
import closure3 as c3
import c11 as pc11
import run3
import wsi_bodies as wb
import blades

blades.patch_psa()       # WSI radiator geometry correction: blade planes from production (30/150/270), WSI-1.0 radiator stations

OUT = R/'final'; OUT.mkdir(exist_ok=True)

# Deck aft layer clear of the ring sweep (WSI member check 2026-12-02): PSA places the TD-D aft layer 0.05 m forward of the sweep end
# (x 106.95) on member centre lines, so its 0.47 m radius chords reach 0.42 m into the sweep. WSI-1.0 moves the aft layer forward by
# DECK_SHIFT (radius + deformation/tolerance allowance); the deck gets shallower and the closure re-sizes it. Applied to every Build3.
DECK_SHIFT = 0.65
_orig_init = c3.m3.Build3.__init__


def _init(self, *a, **k):
    saved = c3.m3.K_RING; c3.m3.K_RING = (saved[0], saved[1]+DECK_SHIFT, saved[2])
    try:
        _orig_init(self, *a, **k)
    finally:
        c3.m3.K_RING = saved


c3.m3.Build3.__init__ = _init
# MRU lanes (SSI K-MRU-F flight r 2.9 +- 0.55, K-MRU-Y yard r 3.6 +- 0.85, az 255/285, x -92.7..92.0; ISSA owns them). Members whose
# tube would reach into a lane keep their area (mass, axial stiffness) but take a smaller radius and a thicker wall (WSI member check
# 2026-12-02: modframes 0.026 m, diag:14 -0.10 m, collar:14 -0.10 m). LANE_CLEAR = tolerance 0.025 + thermal + margin.
LANES = [(-92.7, 92.0, 2.9, 0.55), (-92.7, 92.0, 3.6, 0.85)]
LANE_AZ = (255.0, 285.0)
LANE_CLEAR = 0.05


def lane_caps(b):
    import numpy as np
    X = np.array(b.m.X); caps = {}
    for e, md in zip(b.m.el, b.meta):
        if e['kind'] == 'spring' or md['fam'] in ('iface', 'mount') or md['group'] not in b.sec:
            continue
        a, c = X[e['a']], X[e['b']]; P = np.outer(1-np.linspace(0, 1, 9), a)+np.outer(np.linspace(0, 1, 9), c)
        for x0, x1, rl, rr in LANES:
            if max(a[0], c[0]) < x0-1 or min(a[0], c[0]) > x1+1:
                continue
            for azl in LANE_AZ:
                q0 = np.array([x0, rl*math.cos(math.radians(azl)), rl*math.sin(math.radians(azl))]); q1 = q0.copy(); q1[0] = x1
                ab = q1-q0; t = np.clip(((P-q0) @ ab)/(ab @ ab), 0, 1); d = float(np.linalg.norm(P-(q0+np.outer(t, ab)), axis=1).min())-rr
                caps[md['group']] = min(caps.get(md['group'], 9.0), d-LANE_CLEAR)
    return caps


def apply_lane_caps(b, log=print):
    caps = lane_caps(b); done = {}
    for g, cap in caps.items():
        s = b.sec[g]
        if s['r'] > cap > 0.05:
            r0 = s['r']; s['t'] = s['t']*r0/cap; s['r'] = cap; done[g] = (round(r0, 3), round(cap, 3), round(s['t']*1e3, 1))
        s['rmax'] = min(s.get('rmax', 9.0), max(cap, 0.05))
    if done:
        b.update_sections(); log(f'  MRU lane caps (r0, r, t mm): {done}')
    return done


CONFIG_ID = 'WSI-1.0'
LEAD = PSA/'results/p3_closure/D_byp_ring_HM_lead.json'
NONFE = {'protective casing (secondary)': 22.446051191368355, 'rotating ring structure (2 rings)': 24.782270256551865}
TOL = 2.0
HE3 = dict(T_K=3.0, rho=61.6, ullage=0.08, band_K=0.15)       # WSI-D6 H1 (he3.py: band cut from +0.3 to +0.15 K by the non-linear check)


def wsi_rows(low_area_m2=556.6, store_t=2.95):
    return [dict(item='dedicated shutdown store (WSI-D7): high-power Li-ion / hybrid capacitor pack, services bus x -92..-80', t=store_t, owner='ISSA electrical',
                 cat='NEW (WSI)'),
            dict(item=f'LOW growth (WSI-D8): {low_area_m2:.0f} m2 planform ({2*low_area_m2:.0f} m2 faces) one-loop-lost, LOW/WARM boundary aft; allowance 5 kg/m2 '
                      'planform (panels converted from WARM, WARM loop pressure upgrade)', t=low_area_m2*5.0/1e3, owner='ISSA thermal', cat='NEW (WSI)'),
            dict(item='He-3 destratification pumps (WSI-D6), 6 vessels', t=0.3, owner='ISSA cryo', cat='NEW (WSI)'),
            dict(item='LOW tab split panels (radiator correction): second single-face panel per blade straddling the bypass collar truss', t=7.16,
                 owner='ISSA thermal', cat='NEW (WSI)')]


@contextlib.contextmanager
def he3_density():
    import fuel_storage as fs
    orig = fs.cfg

    def cfg(s):
        c = dict(orig(s)); d = dict(c['density_kg_m3']); d['helium_3'] = HE3['rho']*1.03/(1+HE3['ullage']); c['density_kg_m3'] = d; return c
    fs.cfg = cfg
    try:
        yield
    finally:
        fs.cfg = orig


def topology_bypass():
    t = fd.topology()
    t.update(concept='H, six paired CFRP-HM rails, TD-D deck, farm tie ring (WSI-D1/D2; hub variant kept as research alternative)',
             rotor_bay='TD-F bypass: the primary axial load path runs through the bypass collar outside the rotor bay; the stationary hub carries '
                       'the rings, crew transfer, utilities and ECLSS, not the thrust', deck='TD-D (PSA Phase III) with farm guide (tie) ring',
             materials=matlib.MATS, pickup='thrust at the four nozzle pickups (actual load points)')
    return t


def materials_d2():
    matlib.register(); import model as mdl
    out = []
    for mid in sorted(set(matlib.MATS.values()) | {'AL6061'}):
        m = mdl.MATS[mid]
        out.append(dict(id=mid, name=m['name'], track=m.get('track', 'R'), E_GPa=m['E'], rho=m['rho'], Fty_MPa=m['Fty'], Fcy_MPa=m['Fcy'], alpha_ppm_K=m['alpha'],
                        T_max_K=m['T_max_K'], families=[f for f, v in matlib.MATS.items() if v == mid] or ['spine', 'keel', 'tie', 'cone', 'guide'],
                        qualification=matlib.QUAL.get(mid, 'Al 6061: spine, keels, ties (unchanged)'), level='MATERIAL (laminate and assembled values in the PSA model)'))
    return out


def struct_record(clo):
    items = {'FE members (bypass HM, by family)': clo['members_t'], 'explicit joints and fittings (Ti-6Al-4V)': clo['joints_t']}
    items.update(NONFE)
    tot = sum(items.values())
    return dict(variant=f'H:bypass:TD-D:CFRP-HM ({clo["tag"]})', source=f'WSI final loop on PSA closure3 ({clo["tag"]})', items_t=items, total_t=tot,
                by_family_t=clo.get('by_family_t', {}), delta_vs_line_t=tot-STRUCT_LINE_T, status='closure run on this configuration')


def ring_stations():
    """Ring A and ring B rotor planes in the WSI frame (production layout: WF.STATION.ROTOR_A / ROTOR_B)."""
    import spec, layout
    sp = spec.load()[0]; st = {q['id']: q for q in sp['layout']['stations']}
    aft = layout.origin(sp, 'AFT')                       # WSI frame: drive end at -144.75 whatever the production length
    return tuple(layout.at(sp, st[k]['x'])-aft-144.75 for k in ('WF.STATION.ROTOR_A', 'WF.STATION.ROTOR_B'))


def extra_bodies(left, rows):
    """Masses not in the WSI-0.1 body set: PSA non-FE structure (casing, rotating ring structure) and the WSI hardware rows."""
    B = pc11.body; out = []
    m = NONFE['protective casing (secondary)']*1e3; out.append(B('PSA protective casing', m, (0, 0, 0), pc11.cyl_I(m, 6.0, 184.0, shell=True), 'line', 'PSA', 'WSI', x=(-92.0, 92.0), r=6.0))
    m = NONFE['rotating ring structure (2 rings)']*1e3/2
    for ring, xr in zip('AB', ring_stations()):          # at the ring planes (PSA handoff 2026-12-02 item 3: was the origin)
        out.append(B(f'PSA rotating ring structure {ring}', m, (xr, 0, 0), (m*900.0, m*450.0, m*450.0), 'rotor', 'PSA', 'WSI', ring=ring))
    place = [((-92.0, -80.0), 3.0), ((93.4, 106.4), 3.0), None, ((93.4, 106.45), 34.2)]
    for row, pl in zip(rows, place):
        mm = row['t']*1e3
        if pl is None:
            continue
        (x0, x1), r = pl; out.append(B(row['item'][:40], mm, ((x0+x1)/2, 0, 0), pc11.cyl_I(mm, r, x1-x0), 'line', row['owner'], 'WSI', x=(x0, x1), r=r))
    return out


def inject(cfg, cp, tag, rows):
    """Make the PSA body builder read this iterate's configuration (instead of the committed branch file) and add the extra bodies."""
    wb._W[wb.WSI_BRANCH] = (cfg, cp, tag)
    if not hasattr(wb, '_orig_config'):
        wb._orig_config = wb.config
    orig = wb._orig_config

    def config(left=1.0, carried=True, ref=None):
        c = orig(left, carried, ref); c['bodies'] = c['bodies'] + extra_bodies(left, rows); c['name'] = CONFIG_ID; return c
    wb.config = config


def configure(clo, it, rows):
    with he3_density():
        cfg, cp = fd.build(struct=struct_record(clo), config_id=CONFIG_ID, topo=topology_bypass(), mats=materials_d2(), extra_rows=rows)
    P = cp.pop('point')
    blades.apply(cfg)
    cfg['he3_storage'] = dict(HE3, effective_density=HE3['rho']*1.03/(1+HE3['ullage']), status='BOUNDED (he3.py); reference EOS check OPEN')
    inject(cfg, cp, f'{CONFIG_ID} it{it}', rows)
    (OUT/f'cfg_it{it}.json').write_text(json.dumps(dict(config=cfg, cp=cp), default=float))
    return cfg, cp, P


def size_on_point(clo, tag, passes=16, log=print):
    """Steps 6-7 on the injected configuration: strength envelope at every state with the previous sections, re-fix, closure."""
    matlib.register(); c3.THRUST_AT = 'noz'
    hs = run3.hist(3, 'wsi')
    b = c3.m3.Build3('H', hs[0]['cfg'], deck='D', rotor='bypass', guide_ring=True, mats=matlib.MATS)
    for g, s in clo['sections'].items():
        if g in b.sec:
            q = dict(s); fam = b.sec[g]['fam']; q['mat'] = matlib.MATS.get(fam, q['mat']); b.sec[g].update(q)
    b.update_sections(); apply_lane_caps(b, log); b.attach(hs[0]['cfg']['bodies'])
    cs = an.cases(b, hs); env = a3.envelope3(b, cs); u0, _ = a3.utilisation(b, env)
    fixed = c3.strength_fix(b, env); apply_lane_caps(b, log)
    cs = an.cases(b, hs); env = a3.envelope3(b, cs); u1, _ = a3.utilisation(b, env)
    still = sorted({b.meta[i]['group'] for i in range(len(u1)) if u1[i] > 1.0})
    if still:
        # thickness alone cannot pass these (slender, column-governed): cheapest passing section with radius free (endfit3 rule), all other
        # groups keep their sections (closure stiffening is not undone)
        keep = {g: dict(r=s['r'], t=s['t'], mat=s['mat']) for g, s in b.sec.items() if g not in still}
        for g in still:
            b.sec[g]['rmax'] = max(b.sec[g]['rmax'], 0.40)
        for _ in range(3):
            a3.size3(b, env)
            for g, q in keep.items():
                b.sec[g].update(q)
            b.update_sections(); cs = an.cases(b, hs); env = a3.envelope3(b, cs)
        apply_lane_caps(b, log); cs = an.cases(b, hs); env = a3.envelope3(b, cs); u1, _ = a3.utilisation(b, env)
        log(f'  resized (radius free): {still} -> ' + ', '.join(f"{g} r {b.sec[g]['r']:.3f} t {b.sec[g]['t']*1e3:.1f} mm" for g in still))
    fixed = dict(thickness=fixed, radius=still, max_util_after=float(u1.max()),
                 failing_after=sorted({b.meta[i]['group'] for i in range(len(u1)) if u1[i] > 1.0}))
    jt, _ = an.joints(b, env)
    start = OUT/f'{tag}_start.json'
    start.write_text(json.dumps(dict(sections={g: dict(r=s['r'], t=s['t'], mat=s['mat']) for g, s in b.sec.items()}, strength_joints_t=jt/1e3,
                                     strength_failing=[]), default=float))
    log(f'  {tag}: start utilisation max {u0.max():.3f}; strength re-fix {fixed}')
    out, b = c3.run(tag, 'H', 'D', 'bypass', ring=True, mats=matlib.MATS, f1_min=0.095, start=str(start), passes=passes, log=log)
    out['strength_refix'] = fixed; out['start_max_utilisation'] = float(u0.max())
    # closure3 compares f1 >= 0.095 exactly; its stiffening converges onto the target from below (0.0949999999993): accept within 1e-6 Hz
    if not out['closed'] and min(r['lam'] for r in out['stability']) >= 1.95 and min(out['f1_Hz'].values()) >= 0.095-1e-6:
        out['closed'] = True; out['closed_note'] = 'f1 at the 0.095 Hz target within 1e-6 Hz (closure3 exact comparison)'
        (PSA/'results/p3_closure'/f"{tag}.json").write_text(json.dumps(out, default=float))
    return out, b


def point_summary(P, st_total, rows):
    L = P['L']; T = P['T']
    return dict(structure_total_t=st_total, departure_t=L['departure_t'], propellant_t=L['propellant_t'], loaded_t=T['loaded_t'], carried_t=L['carried_t'],
                tankage_t=L['tankage_t'], end_t=L['end_t'], ship_length_m=T['ship_length_m'], farm_added_m=T['added_length_m'], farm_x=T['farm_x'],
                loaded_by_species_t=T['loaded_by_species_t'], a_start_g=THRUST_N/(L['departure_t']*1e3)/G0, a_end_g=THRUST_N/(L['end_t']*1e3)/G0,
                wsi_rows_t=sum(r['t'] for r in rows), cryo_input_W=P['C']['operating_input_W'])


def main(max_it=4, start=None, prefix='WSI10'):
    t0 = time.time(); clo = json.loads(Path(start).read_text() if start else LEAD.read_text()); hist = []; rows = wsi_rows()
    for it in range(max_it):
        st = clo['structure_t']+sum(NONFE.values())
        cfg, cp, P = configure(clo, it, rows)
        pt = point_summary(P, st, rows)
        print(f'it {it}: structure {st:,.1f} t -> departure {pt["departure_t"]:,.1f} t, propellant {pt["propellant_t"]:,.1f}, ship {pt["ship_length_m"]:.1f} m', flush=True)
        new, b = size_on_point(clo, f'{prefix}_it{it}')
        st_new = new['structure_t']+sum(NONFE.values())
        hist.append(dict(it=it, sized_for_structure_t=st, point=pt, closure=dict(tag=new['tag'], structure_fe_t=new['structure_t'], members_t=new['members_t'],
                                                                                joints_t=new['joints_t'], stiffening_t=new['stiffening_t'], closed=new['closed'],
                                                                                lam_min=min(r['lam'] for r in new['stability']), f1_Hz=new['f1_Hz'],
                                                                                strength_refix=new['strength_refix'], start_max_util=new['start_max_utilisation'],
                                                                                passes=len(new['passes'])),
                         structure_new_t=st_new, delta_t=st_new-st))
        (OUT/'final_loop.json').write_text(json.dumps(dict(history=hist, seconds=time.time()-t0), indent=1, default=float))
        print(f'  -> closure {new["tag"]}: FE {new["structure_t"]:,.1f} t, closed {new["closed"]}, d {st_new-st:+.1f} t', flush=True)
        clo = new
        if abs(st_new-st) < TOL and new['closed']:
            break
    # the converged configuration: rebuilt once more on the final structure so config, ledger and FE refer to the same ship
    cfg, cp, P = configure(clo, 'final', rows)
    pt = point_summary(P, clo['structure_t']+sum(NONFE.values()), rows)
    res = dict(start=str(start or LEAD), history=hist, final=dict(closure_tag=clo['tag'], point=pt, converged=abs(hist[-1]['delta_t']) < TOL and clo['closed']), seconds=time.time()-t0)
    (OUT/'final_loop.json').write_text(json.dumps(res, indent=1, default=float))
    (OUT/'final_point.json').write_text(json.dumps(pt, indent=1, default=float))
    print('final', {k: (round(v, 2) if isinstance(v, float) else v) for k, v in pt.items() if not isinstance(v, (dict, list))})


if __name__ == '__main__':
    main(4, *(sys.argv[1:3]))
