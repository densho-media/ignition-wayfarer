"""Collect the stamped results of this study into results/summary.json (one record per design: MAT2 and the current-material control,
both hardened on the WSI-1.1 it3 snapshot) and copy compact extracts of the archived-tool outputs next to it.

Reads the PSA result files written by the archived scripts (results/p3_closure, p3_failsafe, p4_transient, p4_joints, p4_robust,
p4_dyn, p4_r9, p3_handoff, p4_members) and this study's own results (r3_*, r4_*, pb_*). Run after every analysis has finished.

    PSA_ROOT=... python3 summarize.py
"""
import collections
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(os.environ.get('PSA_ROOT', Path(__file__).resolve().parents[2]/'primary-structural-architecture'/'frozen'/'work'/'primary-structural-architecture')).resolve()
R = ROOT/'results'
OUT = Path(__file__).resolve().parents[1]/'results'
DESIGNS = {'MAT2': ('P4_MAT2_WSI11h_byp', '56bcb3c'), 'current materials (control)': ('P4_CUR_WSI11h_byp', '56bcb3c')}
TR = ('sd_base', 'sd_td03', 'sd_td05', 'sd_ts5', 'sd_td10', 'nosd', 'sd_soft', 'sd_td03_states', 'sd_td03_z005')
IMPULSE = {'sd_base': 1.2, 'sd_td03': 1.3, 'sd_td05': 1.5, 'sd_ts5': 2.7, 'sd_td10': 2.0, 'nosd': None, 'sd_soft': 1.2,
           'sd_td03_states': 1.3, 'sd_td03_z005': 1.3}


def j(p):
    p = Path(p); return json.loads(p.read_text()) if p.exists() else None


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16] if Path(p).exists() else None


def design(tag, wsi):
    c = j(R/'p3_closure'/f'{tag}.json')
    if c is None:
        return None
    rec = dict(closure=f'{tag}.json', closure_sha256=sha(R/'p3_closure'/f'{tag}.json'), snapshot=c['snapshot'], build=c['build'], mats=c['mats'],
               )
    h = R/'p3_handoff'/f'{tag}@{wsi}.json'; m = R/'p4_members'/f'{tag}@{wsi}_members.json'
    rec['handoff_package'] = dict(file=h.name, sha256=sha(h)) if h.exists() else None
    hp = j(h)
    if hp:
        rec['structure_line'] = {k: hp['structure'][k] for k in ('members_t', 'fittings_t', 'total_t')}
        rec['structure_line']['by_family_t'] = hp['structure']['by_family_t']
        rec['stability_hardened'] = [dict(left=r['left'], lam=min(r['lam_static'], r['lam_follower']), f1_Hz=r['f1_Hz']) for r in hp['stability']['rows']]
        rec['handoff_verification_ok'] = hp['verification_ok']; rec['handoff_provenance'] = hp['provenance']
    rec['member_export'] = dict(file=m.name, sha256=sha(m)) if m.exists() else None
    if c.get('bypass'):
        rec['bypass'] = {k: c['bypass'].get(k) for k in ('stations', 'sizing', 'added_members_t', 'closed')}
    dg = j(R/'p3_failsafe'/f'{tag}@{wsi}_damage_geo.json')
    if dg:
        st = collections.defaultdict(list)
        for r in dg['rows']:
            x = float(r['name'].split(' X ')[1].split()[0]); st[min((-111.25, -55.25, 0.75, 56.75), key=lambda s: abs(s-x))].append(r)
        rec['damage_sweep'] = dict(events=len(dg['rows']), classes=dict(collections.Counter(r['cls'] for r in dg['rows'])),
                                   by_station={str(k): dict(classes=dict(collections.Counter(r['cls'] for r in v)),
                                                            residual_lambda=[min(r['lam_residual_min'] for r in v), max(r['lam_residual_min'] for r in v)],
                                                            pair_loss_min_residual=min((r['lam_residual_min'] for r in v if r['cls'] != 'CATASTROPHIC'), default=None))
                                               for k, v in sorted(st.items())},
                                   catastrophic=[r['name'] for r in dg['rows'] if r['cls'] == 'CATASTROPHIC'], provenance=dg['provenance'])
    tr = {}
    for lab in TR:
        t = j(R/'p4_transient'/f'{tag}_{lab}.json')
        if t:
            tr[lab] = dict(settings=t['settings'], full_thrust_seconds=IMPULSE[lab],
                           events=[dict(event=e['event'], left=e['left'], static=e['u_static_damaged_max'], dynamic=e['u_dyn_max'],
                                        newly_over=[(x['group'], round(x['u'], 3)) for x in e['newly_over_dynamic']]) for e in t['events']])
    rec['transients'] = tr
    jt = j(R/'p4_joints'/f'{tag}@{wsi}.json')
    if jt:
        rec['joints4'] = dict(totals_t=jt['totals_t'], kinds=jt['joint_kinds'], worst_cte_adhesive_shear=jt['worst_cte_adhesive_shear'],
                              detail={k: dict(x=v['x'], sum_Pu_MN=v['sum_Pu_MN'], single_kg=v['single_kg'], split_kg=v['split_kg']) for k, v in jt['detail'].items()})
    rb = j(R/'p4_robust'/f'{tag}@{wsi}.json')
    if rb:
        rec['robust'] = dict(rows=[dict(case=r['case'], lam_min=r['lam_min'], f1_Hz=r['f1_Hz']) for r in rb['rows']],
                             imperfection=[{k: q[k] for k in ('e0_over_L', 'lam', 'amplification', 'util_max_imperfect', 'failing_groups')} for q in rb['imperfection']])
    dy = j(R/'p4_dyn'/f'{tag}@{wsi}.json')
    if dy:
        rec['control'] = [dict(left=r['left'], f_elastic_Hz=r['f_elastic_Hz'][:4],
                               nav_plate={k: dict(stable=v['nominal']['stable'], gain_margin_x=v['gain_margin_x'], delay_margin_x=v['delay_margin_x'],
                                                  zeta_0002=v['zeta_0.002']['stable'], delay3_zeta_0002=v['delay_x3_zeta_0.002']['stable'])
                                          for k, v in r['imu']['nav plate X 88.75'].items()},
                               aft_backup_stable=any(v['nominal']['stable'] and v['zeta_0.002']['stable'] for v in r['imu']['aft backup X -80'].values()),
                               shutdown_peak_m={round(h['t_ramp'], 1): h['peak_elastic_m'] for h in r['histories'] if h['profile'] == 'down'},
                               ring=[dict(harmonic=q['harmonic'], f_Hz=q['f_Hz'], peak_mm=q['peak_elastic_m']*1e3, nearest_mode_sep=q['nearest_mode_sep']) for q in r['ring']])
                          for r in dy['rows']]
    r9 = [j(R/'p4_r9'/f'{tag}_r9.json'), j(R/'p4_r9'/f'{tag}_s5_r9.json')]
    rows = [r for q in r9 if q for r in q['rows']]
    if rows:
        rec['r9'] = dict(events=[dict(name=r['name'], cls=r['cls'], lam=r['lam_min'], residual=r['lam_residual_min'], removed=r['groups'], note=r.get('note'))
                                 for r in rows],
                         stop_engagement=[dict(x_cut=q['x_cut'], freed_mass_t=q['freed_mass_t'], stations=q['stations'], accel=q['a'], F_peak_kN=q['F_peak_kN'])
                                          for q in (r9[0] or {}).get('drops', []) if q['gap_m'] == 0.3 and q['kind'] == 'absorber stroke 0.3 m after gap'])
    st = j(R/'p4_r9'/f'{tag}_slide_travel.json')
    if st:
        rec['slide_travel_m'] = dict(aft_full=st['1.0']['-87.25'], aft_empty=st.get('0.0', {}).get('-87.25'), x81_full=st['1.0'].get('80.75'))
    for k, f in (('r3_stiffness', f'r3_fittings_{tag}.json'), ('r3_mass', f'r3_mass_{tag}.json'), ('r4', f'r4_{tag}.json'), ('post_buckling', f'pb_{tag}.json')):
        q = j(OUT/f)
        if q:
            q.pop('provenance', None); rec[k] = q
    return rec


def main():
    out = dict(schema='mat2-evidence/1', note='research only; not canon; allowables PROTOTYPE; see REPORT.md', designs={})
    for name, (tag, wsi) in DESIGNS.items():
        out['designs'][name] = design(tag, wsi)
    (OUT/'summary.json').write_text(json.dumps(out, indent=1, default=float)); print('wrote', OUT/'summary.json')


if __name__ == '__main__':
    main()
