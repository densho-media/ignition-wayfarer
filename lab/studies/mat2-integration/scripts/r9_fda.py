"""Issue #23: R9 (Momentum Spine stops and slide travel) against the FDA acceleration envelope. STUDY.

The R9-A stop engagement is the archived PSA drop calculation (phase4/r9_4.py drop: F = m a + sqrt((m a)^2 + 2 m a g k)), with the freed
spine pieces, stations and stop stiffness of issue #20 (mat2-evidence summary.json r9.stop_engagement). The gap g is recovered from #20's
own peak. That gap comes out as zero: #20's 7-298 kN are the rate-lock case (shock-transmission unit, no gap, 2 m a), so the rate lock
is the reference row here and the rigid stop is shown at the 0.05 m and 0.30 m gaps of r9_4 for comparison; only the acceleration changes.
Slide travel (strain compatibility of rails and spine) is linear in thrust at a fixed structure: #20's 52.4 mm at 21.77 MN.
OD2 sets the stop case at 502 kN.

    python3 lab/studies/mat2-integration/scripts/r9_fda.py      # writes results/r9_fda.json
"""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; REPO = HERE.parents[2]
G0 = 9.80665; K_STOP = 5.0e7; F_CASE = 502e3; T_REL = 21.770763e6
S20 = json.loads((REPO/'lab/studies/mat2-evidence/results/summary.json').read_text())['designs']
FDA = json.loads((REPO/'data/architecture/fiji_crown.json').read_text())['configurations']['FICTIONAL_PRODUCTION']


def drop(m, a, g, k):
    return m*a+math.sqrt((m*a)**2+2*m*a*g*k)


def gap_from(m, a, k, F):
    lo, hi = 0.0, 2.0
    for _ in range(80):
        g = 0.5*(lo+hi); lo, hi = (g, hi) if drop(m, a, g, k) < F else (lo, g)
    return g


def run():
    dep = FDA['ship']['departure_t']*1e3
    accels = {'released WSI-1.1 (21.77 MN, #20)': None, 'FDA ship at 21.77 MN (structural rating)': T_REL/dep,
              'FDA economy 0.25 g (46.1 MN)': 0.25*G0, 'FDA ordinary 0.5 g (FD-S1)': 0.5*G0, 'FDA performance 1.5 g': 1.5*G0,
              'FDA surge 3 g': 3.0*G0, 'FDA emergency 10 g': 10.0*G0}
    out = dict(schema='mat2-integration/r9/1', stop_case_kN=F_CASE/1e3, k_stop=K_STOP, designs={})
    for name, d in S20.items():
        rows = d['r9']['stop_engagement']; worst = max(rows, key=lambda r: r['F_peak_kN'])
        m = worst['freed_mass_t']*1e3; k = K_STOP*worst['stations']; a0 = worst['accel']; g = gap_from(m, a0, k, worst['F_peak_kN']*1e3)
        tab = []
        for case, a in accels.items():
            a = a or a0
            tab.append(dict(case=case, accel_m_s2=a, accel_g=a/G0, rate_lock_kN=2*m*a/1e3, ok_rate_lock=2*m*a <= F_CASE,
                            rigid_gap_0_05_kN=drop(m, a, 0.05, k)/1e3, rigid_gap_0_30_kN=drop(m, a, 0.30, k)/1e3))
        out['designs'][name] = dict(worst_cut_x=worst['x_cut'], freed_mass_t=m/1e3, stations=worst['stations'], gap_m=g,
                                    recovered_gap_note='zero: #20 reported the rate-lock force', max_accel_g_rate_lock=F_CASE/(2*m)/G0, rows=tab)
    sl = S20['MAT2']['slide_travel_m']['aft_full']
    out['slide_travel'] = dict(at_21_77MN_m=sl, at_FDA_46_1MN_m=sl*FDA['operations']['rating']['plain_thrust_MN']*1e6/T_REL,
                               tie_budget_m=0.238, gap_m=0.30, note='linear in thrust at a fixed structure; MAT2 (control not reported in #20)')
    (HERE/'results/r9_fda.json').write_text(json.dumps(out, indent=1))
    for n, d in out['designs'].items():
        print(n, 'gap', round(d['gap_m'], 3), 'max g rate lock', round(d['max_accel_g_rate_lock'], 3))
        for r in d['rows']:
            print('   ', f"{r['case']:42s} {r['accel_g']:.3f} g lock {r['rate_lock_kN']:7.0f} kN {'ok' if r['ok_rate_lock'] else 'OVER'}  rigid 0.05 {r['rigid_gap_0_05_kN']:7.0f}  0.30 {r['rigid_gap_0_30_kN']:7.0f}")
    print('slide', out['slide_travel'])


if __name__ == '__main__':
    run()
