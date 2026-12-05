"""WSI-1.1 LOW margin (owner decision WSI-1.1-T1): the longer farm raises the cryocooler heat into LOW; options to restore the one-loop-lost
sizing rule of WSI-D8, with their consequences. First order, the WSI-D8 per-metre figures (low_growth in data/architecture/wsi_1_0.json).

    python3 work/wayfarer-systems-integration/wsi/low11.py      # -> results/wsi11/low_growth.json
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
C = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())
PRE = json.loads((ROOT/'work/wayfarer-systems-integration/results/wsi11/wsi_1_0_thermal_ledger_pre11.json').read_text())


def main():
    G = C['low_growth']; T = C['thermal_ledger']; lo = T['low']
    per_m = G['growth_W']/G['placement']['shift_m']                     # total LOW capacity per metre of boundary shift (both loops)
    one_frac = PRE['low']['one_loop_W']/PRE['low']['capacity_W']        # one-loop capacity share at the WSI-D8 sizing point
    deficit = -lo['one_loop_margin_W']
    need_total = deficit/one_frac; shift = need_total/per_m
    wx = G['placement']['warm_x']; w0 = wx[1]-wx[0]; w1 = w0-shift; Tw = G['placement']['T_warm_K'][1]*(w0/w1)**0.25
    cryo_pre = PRE['cryo_input_W']; cryo = T['cryo_input_W']
    res = dict(status='STUDY / PROTOTYPE (WSI-1.1 CP3)', cryo_input_W=dict(wsi10=cryo_pre, wsi11=cryo), one_loop_deficit_W=deficit,
               options=[
                   dict(id='T1-A', what='LOW/WARM boundary a further %.2f m aft (WSI-D8 method)' % shift, low_planform_added_m2=need_total/G['growth_W']*G['planform_m2'],
                        consequence='WARM shortens %.2f -> %.2f m and runs about %.0f K (FT-09 revision from 490 K; water saturation about 4 MPa, '
                                    'loop design pressure ~4.6 MPa); no length change' % (w0, w1, Tw), T_warm_K=Tw, mass_t=need_total/G['growth_W']*G['mass_t']),
                   dict(id='T1-B', what='thicker farm MLI: cut the cryogenic heat leak back to the WSI-1.0 total (-%.0f %% per m2)' % (100*(1-cryo_pre/cryo)),
                        consequence='no radiator change; more MLI layers and mass on 13 vessels (PROTOTYPE, Track F register entry for the leak rate)'),
                   dict(id='T1-C', what='accept the one-loop-lost deficit as a degraded mode',
                        consequence='with one LOW loop lost the coolers cap below the operating input: the farm boils off until the loop is repaired '
                                    '(rate set by the %.0f kW shortfall); not compliant with the WSI-D8 rule' % (deficit/1e3)),
               ],
               recommendation='T1-B, falling back to T1-A: it keeps the radiator layout, WARM temperature and FT-09 unchanged')
    out = ROOT/'work/wayfarer-systems-integration/results/wsi11/low_growth.json'; out.write_text(json.dumps(res, indent=1, default=float))
    print(f"deficit {deficit/1e3:.0f} kW one-loop; T1-A shift {shift:.2f} m, WARM {w0:.2f}->{w1:.2f} m at {Tw:.0f} K; T1-B leak -{100*(1-cryo_pre/cryo):.0f} %")


if __name__ == '__main__':
    main()
