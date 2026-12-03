"""WSI-P18/P19 (hardening brief 2026-12-03 section 13): T-A vessel seats, forward slide travel and species lateral balance against the flight
envelope and the 1.5 g design envelope. Reads the production modules (fuel_loads, mass_model, fuel_storage, architecture); writes
results/hardening/p18_p19.json. The skirt strut radius and the forward slide travel it selects are set in data/wayfarer_3d.toml.

    python3 work/wayfarer-systems-integration/wsi/p18_p19.py [radius_m]
"""
import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import spec, fuel_loads, fuel_storage, mass_model, architecture  # noqa: E402

OUT = ROOT/'work/wayfarer-systems-integration/results/hardening/p18_p19.json'


def skirt_case(s, radius):
    s2 = copy.deepcopy(s); fuel_storage.farm_cfg(s2)['skirt']['radius_m'] = radius
    rows = fuel_loads.skirts(s2); kg = sum(fuel_loads.skirt_mass(s2).values())
    return dict(radius_m=radius, worst_margin=min(min(r['stress_margin'], r['buckling_margin']) for r in rows), mass_kg=kg,
                heat_W=sum(r['heat_W'] for r in rows), per_vessel={r['name']: round(min(r['stress_margin'], r['buckling_margin']), 3) for r in rows})


def main():
    s = spec.load()[0]; k = fuel_storage.farm_cfg(s)['skirt']
    base = skirt_case(s, k['radius_m'])
    scan = [skirt_case(s, r/1000) for r in range(110, 161, 5)]
    pick = next(c for c in scan if c['worst_margin'] >= 0.05)
    sch = fuel_loads.schedule(s); peak_g = max(r['accel_m_s2'] for r in sch)/9.80665
    ct = fuel_loads.contraction(s)
    # P19: lateral CG from the species residuals (the balance model), whole ship at departure, and the steering it needs
    R = mass_model.report(s); res = {sp: R['loads'][sp]['residual_kg_m'] for sp in R['loads']} if 'loads' in R else {}
    m0 = architecture.ledger(s)['departure_t']*1e3; F = 21.8e6
    he, h2 = res.get('helium-3', 0.0), res.get('hydrogen', 0.0)
    e_sum, e_rss = (he+h2)/m0, math.hypot(he, h2)/m0
    off = s['prototype']['nozzle_offset_m']; worst = R['trimmed_worst']; lim = mass_model.q(s)['max_differential_thrust']
    out = dict(problem='WSI-P18/P19', design_accel_g=fuel_loads.design_accel(s)/9.80665, flight_peak_g=peak_g,
               skirts=dict(base=base, scan=[{k2: c[k2] for k2 in ('radius_m', 'worst_margin', 'mass_kg', 'heat_W')} for c in scan], selected=pick),
               slide=dict(cold_contraction_m=ct['worst_axial_m'], guide_dishing_m=0.20, selected_stroke_m=0.60,
                          note='stroke >= contraction + PSA guide-plane dishing under thrust (BROW_DISPLACEMENT_P3)'),
               lateral=dict(residual_kg_m={'helium-3': he, 'hydrogen': h2}, departure_kg=m0, cg_offset_bound_m=e_sum, cg_offset_rss_m=e_rss,
                            thrust_N=F, steering_torque_bound_Nm=F*e_sum, nozzle_offset_m=off, differential_thrust_fraction=e_sum/off,
                            balanced_burn_worst=worst, differential_thrust_limit=lim,
                            disposition='flight-control interface requirement: the drive trims a lateral CG of <= %.3f m (%.1f %% differential '
                                     'thrust across the cluster at %.1f m nozzle offset), RCS backs it; load order and D2 trim reduce it. The '
                                     'balance model per species is kept (no relaxation).' % (e_sum, 100*e_sum/off, off)))
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps({k2: out[k2] for k2 in ('design_accel_g', 'flight_peak_g')}, indent=1)); print('base', base['worst_margin'], 'pick', pick['radius_m'], pick['worst_margin'], round(pick['mass_kg']-base['mass_kg']), 'kg')
    print('lateral', json.dumps(out['lateral'], indent=1))


if __name__ == '__main__':
    main()
