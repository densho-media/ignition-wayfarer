"""#74 step 3: reconcile the FDA thrust-structure ledger (~50 t) with the #57 screened Crown (~100 t at 21.77 MN). Pure, today's main.

The FDA rows (data/architecture/fiji_crown.json FICTIONAL_PRODUCTION ledger; formulas in lab/studies/fiji-drive-architecture phase4
fda4.ledger_D and phase5 fda5.cradle_t) are tension-volume estimates: mass = 1.4 x 1.25 x F x L x rho / sigma, F = the 10 g emergency
operation on the 18,811 t departure mass (1,845 MN), L = 31.93 m per engine (engine cage, collar, trunnions) and 12 m (cradle and
thrust struts), sigma 1.6 GPa carbon at 1,580 kg/m3, divided by 3 for the fictional 4.8 GPa class (FT-14B) and scaled by the district
factor 1.0749. The #57 screen sizes Ti-6Al-4V tubes of drawn radius member by member over five load cases at the rating, with Euler
buckling (knockdown 0.65).

This script rebuilds the #57 released frame (B) mass step by step, removing one difference at a time, so that the two numbers are
connected by named factors instead of compared bare:

  1  #57 B, all five cases, buckling                                    (the screened ~99 t)
  2  without LC5 (the OPEN Fiji field placeholder)
  3  LC1 only (no engine-out, no TVC, no two-engine mode)
  4  LC1 only, strength only (no buckling: walls may thin until stress governs)
  4a every wall at the 4 mm minimum gauge (the floor that the drawn outer radii alone set)
  5  the FDA tension-volume rule with Ti-6Al-4V at the 21.77 MN rating, over the FDA cradle scope (12 m)
  6  the same rule with the FDA calculated material (1.6 GPa carbon) at the FDA load (1,845 MN)          -> FDA calculated cradle
  7  /3 fictional material, x district scale                                                            -> FDA ledger cradle 13.7 t

    python3 lab/studies/crown-structural-reverification/scripts/ledger.py      # ~2 min, results/ledger.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'lab' / 'variants' / 'habitat-crown-bracing'))
import variant as hcb  # noqa: E402

G0 = 9.80665


def mass(s, design, T, cases, buckling=True):
    keep = hcb.util
    if not buckling:
        hcb.util = lambda f, el, sec: hcb.fe.stress(f, sec) / hcb.ALLOW
    try:
        w = hcb.size(s, design, T, cases=cases)
        M = hcb.Model(s, design, w); by = {}
        for e in M.el:
            if e['sized']:
                fam = next((m['fam'] for m in M.members if m['name'] == e['sized']), 'cradle')
                by[fam] = by.get(fam, 0.0) + M.F.elements[e['i']]['sec']['A'] * e['L'] * hcb.TI['rho'] / 1e3
        return dict(total_t=sum(by.values()), by_family_t=by)
    finally:
        hcb.util = keep


def main():
    s = hcb.load_spec()
    FDA = json.loads((ROOT / 'data/architecture/fiji_crown.json').read_text())['configurations']['FICTIONAL_PRODUCTION']
    L = FDA['ledger']; k = L['scale_from_fictional_ledger']; m_dep = FDA['ship']['departure_t']
    F_fda = 10 * G0 * m_dep * 1e3
    T = hcb.PARAMS['ratings_MN']['verified']; C = hcb.CASES
    rows = []
    for design in ('B', 'C'):
        r1 = mass(s, design, T, C); r2 = mass(s, design, T, C[:4]); r3 = mass(s, design, T, C[:1]); r4 = mass(s, design, T, C[:1], buckling=False)
        r5 = mass(s, design, 1e-3, C[:1], buckling=False)          # every wall at the 4 mm minimum gauge: the floor the drawn radii set
        rows.append(dict(design=design, all_cases=r1, no_field=r2, lc1_only=r3, lc1_strength_only=r4, min_gauge_floor=r5))
        print(design, [round(r['total_t'], 1) for r in (r1, r2, r3, r4, r5)], flush=True)
    sig_ti = hcb.ALLOW; rho_ti = hcb.TI['rho']
    rule_ti = 1.4 * 1.25 * T * 1e6 * 12.0 * rho_ti / (sig_ti * 1.4) / 1e3        # FS 1.4 is already inside the Ti allowable
    calc_cradle = 1.4 * 1.25 * F_fda / 1.6e9 * 12.0 * 1580 / 1e3
    calc_engine = 1.4 * F_fda / 4 / 1.6e9 * 31.93 * 1580 * 1.25 / 1e3
    out = dict(issue=74, status='ledger finding, nothing changed', rating_MN=T,
               fda=dict(source='data/architecture/fiji_crown.json FICTIONAL_PRODUCTION ledger', engine_thrust_structure_t=L['per_engine_t']['thrust_structure'],
                        engine_thrust_structure_4_t=4 * L['per_engine_t']['thrust_structure'], cradle_t=L['cradle_t'], hub_t=L['hub_t'],
                        thrust_structure_and_cradle_t=4 * L['per_engine_t']['thrust_structure'] + L['cradle_t'],
                        load_basis=dict(F_MN=F_fda / 1e6, rule='10 g emergency x 18,811 t departure', ratio_to_rating=F_fda / 1e6 / T),
                        calculated=dict(cradle_t=calc_cradle, engine_structure_each_t=calc_engine, material='1.6 GPa carbon, 1,580 kg/m3'),
                        fictional_divisor=3.0, district_scale=k,
                        scopes=dict(engine='engine cage, collar, trunnions (inside each engine; the #57 frame models trunnions as rigid links)',
                                    cradle='cradle rings and thrust struts (shared)', hub='hub machinery (mass only)',
                                    fortress='thrust ring and braced core belong to FORTRESS (fda5 scope table)')),
               screen=rows,
               ladder=dict(ti_rule_at_rating_cradle_scope_t=rule_ti, fda_calc_cradle_t=calc_cradle, fda_ledger_cradle_t=L['cradle_t'],
                           note='step 5 is the FDA formula with Ti-6Al-4V (allowable %.0f MPa incl. FS 1.4, 4430 kg/m3) at 21.77 MN x DLF 1.25 over 12 m' % (sig_ti / 1e6)))
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'ledger.json').write_text(json.dumps(out, indent=1, default=float))
    print('WF_CSR ledger written', round(rule_ti, 2), round(calc_cradle, 1))


if __name__ == '__main__':
    main()
