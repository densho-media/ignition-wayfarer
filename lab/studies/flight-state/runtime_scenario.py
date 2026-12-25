"""WF-9 (issue #93): export the #88 flight as the runtime's scenario, data/simulations/wf_flight_v1.json. Standard library only.

    python3 lab/studies/flight-state/runtime_scenario.py      # reads results/flight.json and this study's model, writes the scenario

An import, like data/simulations/wf_route_v1.json: the Godot runtime (godot/scripts/flight/) flies the ship from this file and never
reads lab/. It carries what the runtime needs and nothing it would have to recompute:
- the ship (SOURCE: the released Fiji ledger as #88 flies it) and the verified thrust;
- the ephemeris (REFERENCE: JPL approximate elements evaluated at the CANDIDATE epoch, as Kepler orbits the runtime solves itself);
- the CANDIDATE plan #88 solved (departure state, both burn directions and durations, the flip, the arrival target);
- reference checkpoints of the #88 flight (heliocentric states every day and at each phase end) the runtime check compares against.
Nothing here is canon. The state hash of the flight it came from is recorded so a re-export after a change of #88 is visible.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import flight_state as fs  # noqa: E402

OUT = fs.ROOT / 'data' / 'simulations' / 'wf_flight_v1.json'


def main():
    res = json.loads(fs.OUT.read_text())
    sh = fs.ship()
    sol = res['solution']
    u1, u2 = tuple(sol['burn1']['dir']), tuple(sol['burn2']['dir'])
    plan = fs.Plan(sh, u1, sol['burn1']['s'], u2, sol['burn2']['s'])
    s_dep = fs.departure_state(sh)
    r0, v0 = fs.to_hci('EARTH', 0.0, s_dep[0:3], s_dep[3:6])
    rT, vT = fs.target_state(plan)
    bodies = {}
    for name, b in fs.BODIES.items():
        bodies[{'EMB': 'EARTH'}.get(name, name)] = dict(
            a_m=b.a, e=b.e, n_rad_s=b.n, M0_rad=b.M0, P=list(b.P), Q=list(b.Q), mu_kin=b.mu_kin, gm=b.gm, soi_m=b.soi,
            radius_m=fs.RADII[{'EMB': 'EARTH'}.get(name, name)])
    # checkpoints: every day, each phase end, arrival; the rows are heliocentric (columns t_s, frame, x, y, z, vx, vy, vz, m_kg, tau_s, ...)
    want = {0.0, plan.t_arr, plan.t_end} | {d * fs.DAY for d in range(1, 11)}
    rows = {r[0]: r for r in res['rows']}
    cps = [dict(t_s=t, r=rows[t][2:5], v=rows[t][5:8], m_kg=rows[t][8]) for t in sorted(want) if t in rows]
    radii = {b: fs.RADII[b] for b in ('SUN', 'EARTH', 'MARS', 'JUPITER')}
    out = dict(
        schema='WF_FLIGHT', version=1, issue='#93 (runtime), from #88 (lab/studies/flight-state)',
        status='HISTORICAL: the #88 demonstration flight with the ship of that study, kept as the reference of check `flight`; today\'s ship flies wf_voyage_v1.json. '
               'CANDIDATE plan: no IGNITION epoch, route or destination is released',
        source=dict(study='lab/studies/flight-state', state_hash=res['summary']['state_hash'], fiji_inputs_hash=res['ship']['fiji_inputs_hash'],
                    exporter='lab/studies/flight-state/runtime_scenario.py'),
        classes=dict(ship='SOURCE of #88, not today\'s ship (data/architecture/fiji_crown.json selected configuration at source.fiji_inputs_hash; thrust: #22 verified rating)',
                     ephemeris='REFERENCE (JPL approximate elements, Standish Table 1, osculating at the epoch; GM JPL)',
                     plan='CANDIDATE (#88 solution: epoch, orbits, timing, burn directions and durations)',
                     checkpoints='MODEL (#88 headless flight, heliocentric ecliptic J2000)',
                     helm='PROTOTYPE (throttle range at constant exhaust velocity, course steps, guidance law, time warp steps)'),
        units=dict(length='m', time='s from the epoch (TDB)', mass='kg', frame='heliocentric ecliptic J2000 (HCI), +X bow and +Z dorsal in the ship body'),
        constants=dict(c=fs.C, gm_sun=fs.GM_SUN, au=fs.AU, ly=fs.LY, day=fs.DAY, sector_m=fs.SECTOR),
        epoch=res['epoch'],
        ship=dict(config=sh['config'], m0_kg=sh['m0'], dry_kg=sh['dry'], ve_m_s=sh['ve'], thrust_n=sh['F'], mdot_kg_s=sh['mdot'],
                  occupancy=sh['occupancy']),
        bodies=bodies, radii_m=radii,
        plan=dict(step_s=fs.cv('step_s'), t_ign=plan.t_ign, tau1=plan.tau1, u1=list(u1), tau2=plan.tau2, u2=list(u2),
                  flip_s=fs.cv('flip_s'), flip_lead_s=fs.cv('flip_lead_s'), t_arr=plan.t_arr, t_end=plan.t_end,
                  phases=[dict(phase=p[0], t0=p[1], t1=p[2], burning=p[3] is not None) for p in plan.phases],
                  departure=dict(r=list(r0), v=list(v0), m_kg=sh['m0'], frame='HCI'),
                  target=dict(r=list(rT), v=list(vT), t_s=plan.t_arr, orbit_r_m=fs.cv('arrival_r_km') * 1e3, about='MARS')),
        checkpoints=cps,
        approximations=['Planets on fixed Kepler orbits osculating at the epoch; the Earth is the Earth-Moon barycentre; the Sun fixed at the '
                        'origin; gravity from Sun, Earth-Moon, Mars and Jupiter only.',
                        'The ship is a point mass; thrust acts along the commanded direction; the attitude shown follows it (flip as #88).',
                        'Newtonian path; proper time to first order (#88).'],
    )
    OUT.write_text(json.dumps(out, indent=1) + '\n')
    print(f'wrote {OUT.relative_to(fs.ROOT)}: {len(cps)} checkpoints, state hash {out["source"]["state_hash"]}')


if __name__ == '__main__':
    main()
