"""Issue #23: coupled mass / propellant / tankage / thermal consequence of the structure choice on the released FDA configuration. STUDY.

Reuses the FDA Phase VI ship model function by function (lab/studies/fiji-drive-architecture/phase6/fda6.py: design, fixed_district,
FORTRESS FX-S8, recovered ve, R3 radiating share), so every number is on the FICTIONAL_PRODUCTION basis that data/architecture/fiji_crown.json
pins: 1,100 t district, 0.25 g departure sizing (thrust, fusion power and HOT scale with departure mass), FORTRESS inertial, surge 50 t.

Structure rows (mass counted once, lab/studies/mat2-evidence REPORT section 10, issue #20):
  booked   WSI-1.1 ledger as released: 1,764.3 it2 line + 110 R3 + 27.7 SH + 10.4 SH-03 + 2.5 R9-A + 2.25 R9-D
  CUR-F    hardened current materials with explicit flange ends: line 1,758.8 + R3 192.1 + R4 0.2 + 10.4 + 2.5 + R9-C 4 + 2.25
  MAT2-F   MAT2 with explicit flange ends:                       line 1,451.7 + R3 178.9 + R4 0.2 + 10.4 + 2.5 + R9-C 4 + 2.25
Bases:
  fixed tanks    the released geometry (tank envelope and propellant fixed): lower dry mass raises the four-burn velocity
  fixed mission  propellant and tankage resized so the four-burn velocity is the released 0.015703 c (same mission, lighter ship); and the
                 propellant at which 0.016 c four-burn full return closes. Geometry trades only: the released tanks are not changed.
Optional rows: the FORTRESS MAT2 core (fda6 mat2=True: 11.2 % of the braced core) and the first-order structure re-size the FE screening
(fe_fda.py) reports for a given thrust rating.

    python3 lab/studies/mat2-integration/scripts/mission_trade.py        # writes results/mission_trade.json
"""
import copy, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; REPO = HERE.parents[2]
FDA_DIR = REPO/'lab/studies/fiji-drive-architecture'
sys.path.insert(0, str(FDA_DIR/'phase6')); sys.path.insert(0, str(FDA_DIR/'phase5'))
import fda6  # noqa: E402
fda5, fda4, fda = fda6.fda5, fda6.fda4, fda6.fda
C = fda.C
S20 = json.loads((REPO/'lab/studies/mat2-evidence/results/summary.json').read_text())['designs']
PIN = json.loads((REPO/'data/architecture/fiji_crown.json').read_text())['configurations']['FICTIONAL_PRODUCTION']


def structure_rows():
    m, c = S20['MAT2'], S20['current materials (control)']
    common = dict(R4=0.2, SH03=10.4, R9A=2.5, R9C=4.0, R9D=2.25)
    booked = dict(line_it2=1764.3, R3=110.0, SH=27.7, SH03=10.4, R9A=2.5, R9D=2.25)
    cur = dict(line=c['structure_line']['total_t'], R3=c['r3_mass']['r3_increment_t']['mixed_single'], **common)
    mat = dict(line=m['structure_line']['total_t'], R3=m['r3_mass']['r3_increment_t']['mixed_single'], **common)
    tot = {k: sum(v.values()) for k, v in (('booked', booked), ('CUR-F', cur), ('MAT2-F', mat))}
    return dict(rows=dict(booked=booked, **{'CUR-F': cur, 'MAT2-F': mat}), total_t=tot,
                delta_vs_booked_t={k: tot[k]-tot['booked'] for k in tot})


def setup():
    s, base, ref, fw, g, PA, L1, sd = fda5.state()
    pref = [a for a in fda6.P5['root']['alternatives'] if a['id'] == 'R3'][0]
    fda4.GEO.update(R_sh=pref['R_outer_m'])
    return fda5.base_at_ve(base, fda6.VE_RECOVERED), fw, pref['radiating_area_share']


def ship(b0, fw, haf, d_struct=0.0, d_prop=0.0, mat2_core=False, a_g=0.25, district=1100.0):
    b = copy.deepcopy(b0)
    tank = b['tank_per_loaded']*d_prop; usable_share = b['propellant_usable_t']/b['propellant_loaded_t']
    b['dry_t'] += d_struct+tank; b['tankage_t'] += tank
    b['propellant_loaded_t'] += d_prop; b['propellant_usable_t'] += d_prop*usable_share
    b['residual_t'] += b['residual_per_usable']*d_prop*usable_share
    b['departure_t'] += d_struct+tank+d_prop
    fn, _ = fda6.fixed_district(district, False)
    sh = fda6.design(b, fw, a_g, fn, haf, mat2_core)
    return dict(departure_t=sh['departure_t'], dry_t=sh['dry_t'], end_t=sh['end_t'], propellant_loaded_t=b['propellant_loaded_t'],
                tankage_t=b['tankage_t'], thrust_MN=sh['thrust_N']/1e6, fusion_TW=sh['fusion_W']/1e12, hot_T_needed_K=sh['hot_T_needed_K'],
                hot_upgrade_t=sh['ledger_t']['hot_upgrade_ft15'], fortress_t=sh['fortress']['net_t'],
                fortress_mat2_credit_t=sh['fortress']['mat2_credit_t'], four_burn_v_c=sh['four_burn_v_c'], a_end_g=sh['a_end_g'],
                d_struct_t=d_struct, d_prop_t=d_prop)


def solve_prop(b0, fw, haf, d_struct, v_target, mat2_core=False):
    """Propellant change (t, tankage follows) that gives the target four-burn velocity."""
    lo, hi = -4000.0, 6000.0
    for _ in range(50):
        mid = 0.5*(lo+hi)
        lo, hi = (lo, mid) if ship(b0, fw, haf, d_struct, mid, mat2_core)['four_burn_v_c'] >= v_target else (mid, hi)
    return ship(b0, fw, haf, d_struct, hi, mat2_core)


def run():
    b0, fw, haf = setup()
    st = structure_rows(); dS = st['delta_vs_booked_t']
    ref = ship(b0, fw, haf)
    check = dict(departure_t=ref['departure_t']-PIN['ship']['departure_t'], v4=ref['four_burn_v_c']-PIN['ship']['four_burn_v_c'])
    v_rel = ref['four_burn_v_c']
    cases = {}
    designs = [('released ledger (booked)', 0.0, False), ('CUR-F (ledger corrected)', dS['CUR-F'], False), ('MAT2-F', dS['MAT2-F'], False),
               ('MAT2-F + FORTRESS MAT2 core', dS['MAT2-F'], True), ('CUR-F + FORTRESS MAT2 core', dS['CUR-F'], True)]
    fe = {}
    for d in ('CUR', 'MAT2'):
        p = HERE/f'results/fe_{d}_S2.json'
        if p.exists():
            fe[d] = json.loads(p.read_text())['fda_rating']['resize']['added_t']
    if fe:
        designs += [('CUR-F re-sized to the FDA 46.1 MN rating (first order)', dS['CUR-F']+fe.get('CUR', 0.0), False),
                    ('MAT2-F re-sized to the FDA 46.1 MN rating (first order)', dS['MAT2-F']+fe.get('MAT2', 0.0), False)]
    for name, d, core in designs:
        ft = ship(b0, fw, haf, d, 0.0, core)
        same = solve_prop(b0, fw, haf, d, v_rel, core)
        close = solve_prop(b0, fw, haf, d, 0.016, core)
        cases[name] = dict(d_struct_vs_booked_t=d, fortress_mat2_core=core, fixed_tanks=ft, fixed_mission_released_v=same, closes_0_016c=close,
                           departure_change_fixed_tanks_t=ft['departure_t']-ref['departure_t'],
                           departure_change_same_mission_t=same['departure_t']-ref['departure_t'],
                           multiplier_same_mission=(same['departure_t']-ref['departure_t'])/d if d and not core else None,
                           propellant_change_same_mission_t=same['d_prop_t'], propellant_to_close_0_016c_t=close['d_prop_t'])
    # how much dry mass would close 0.016 c at the released tanks (FORTRESS's "needed" basis, but as any dry-mass change)
    lo, hi = -2000.0, 0.0
    for _ in range(50):
        mid = 0.5*(lo+hi)
        lo, hi = (mid, hi) if ship(b0, fw, haf, mid)['four_burn_v_c'] >= 0.016 else (lo, mid)
    out = dict(schema='mat2-integration/mission/1', basis='FDA FICTIONAL_PRODUCTION (fiji_crown.json, inputs_hash ' +
                                                        json.loads((REPO/'data/architecture/fiji_crown.json').read_text())['inputs_hash'] + ')',
               evidence='THEORY (rocket equation, fixed-point ship sizing of fda6); structure rows from #20 PSA FE (PROTOTYPE allowables)',
               reproduction_check=check, structure=st, reference=ref, cases=cases,
               dry_change_to_close_0_016c_at_released_tanks_t=lo,
               note='fixed mission and 0.016 c rows resize tanks: geometry trades, not changes to the released ship')
    (HERE/'results/mission_trade.json').write_text(json.dumps(out, indent=1, default=float))
    print('check', check, 'structure', {k: round(v, 1) for k, v in st['total_t'].items()}, 'dS', {k: round(v, 1) for k, v in dS.items()})
    print('dry change to close 0.016c at fixed tanks', round(lo, 1))
    for k, c in cases.items():
        print(f"{k:58s} dS {c['d_struct_vs_booked_t']:7.1f}  fixed tanks dep {c['departure_change_fixed_tanks_t']:7.1f} v4 {c['fixed_tanks']['four_burn_v_c']:.5f}"
              f"  same mission dep {c['departure_change_same_mission_t']:7.1f} (x{(c['multiplier_same_mission'] or 0):.2f}) prop {c['propellant_change_same_mission_t']:7.1f}"
              f"  0.016c prop {c['propellant_to_close_0_016c_t']:7.1f} dep {c['closes_0_016c']['departure_t']:8.1f}")
    return out


if __name__ == '__main__':
    run()
