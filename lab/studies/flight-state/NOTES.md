<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #88, WF-4 of program #84; flown in the play build by #93, WF-9, as a CANDIDATE scenario; nothing promoted to canon) |
| Question | Issue #88: can one engine-independent flight state carry G.U. WAYFARER 001 from an Earth parking orbit through departure, burn, coast, flip, braking and arrival in a Mars orbit, with consistent coordinates, units, clock and resource accounting, continuous across reference frames, repeatable without a renderer, unchanged by accelerated time, and still exact at a coordinate far beyond the planets? |
| Model base | main 47f0a68; `data/architecture/fiji_crown.json` FICTIONAL_PRODUCTION, inputs_hash 3940e6e3b638701d (as the mission replay flies it); verified rating 21.77 MN (#22) |
| Salvaged from | none |
| Open owner questions | none blocking; E1-E3 in REPORT.md section 7 are inputs for later program pieces (#89, #93) |
| Review | REPORT.md (section 9 for the helm, #93; section 10 for the faster integrator, #185); data `results/flight.json`, `results/integrator_scan.json`, `results/integrator_bench.json`, `data/simulations/wf_flight_v1.json` |

# Headless flight from Earth to Mars (#88, WF-4)

**Which ship.** This flight belongs to the ship of its model base: 18,811 t at departure, `fiji_crown.json` FICTIONAL_PRODUCTION, inputs 3940e6e3.
Its results are historical and stay as they are. Today's ship (WSI-1.1 ledger, 16,356 t) flies to Mars at the helm from
`data/simulations/wf_voyage_v1.json` (#202); do not compare the two flights as if they were one ship (#248).

Result: [REPORT.md](REPORT.md). Data: `results/flight.json` (inputs and their classes, the solved plan, phase table, hourly state rows
in the heliocentric frame, every check with its value and limit, the distant-coordinate table). Code: `flight_state.py` (standard
library only, about 10 s), lab tests in `tests/` (outside CI). Lab code: the build, CI and the site never read it.

## Function, fixed constraints, freedom

- Function: the flight state a later runtime piece (#89 shared session, #93 flying on a phone) samples, proven headless first: one
  authoritative state on one clock, any number of presentations.
- Fixed: the released ship numbers (departure 18,811 t, dry 8,269 t, exhaust 23.62 Mm/s) and the verified 21.77 MN at constant flow,
  exactly as `lab/studies/mission-replay` flies them; SI units; the coordinate contract (+X bow, +Z dorsal); nothing in `src/`,
  `data/`, the baseline or the site changes.
- Unknown: every IGNITION epoch, route and destination (no release; the navigator is SCHEMATIC, the route file a 1D diagnostic).
- Freedom (all CANDIDATE, listed in `results/flight.json` "assumptions"): the 2035-09-01 epoch, the lunar-distance parking orbit, the
  9-day transfer, the 20,000 km Mars orbit, the hold times, the fixed-direction burn law and the 60 s physics step.

## Decisions

- Authoritative state: heliocentric ecliptic J2000, float64 metres, a test particle with mass, thrust impulse and proper time. The
  planets are reference ephemerides (JPL approximate elements) on fixed Kepler orbits osculating at the epoch, so a planet-centred frame
  is exactly consistent with its planet (frame acceleration = the ephemeris's own second derivative).
- The runtime integrates in the dominant body's frame (Earth, Sun, Mars by sphere of influence) and hands over at a grid point; a
  second integration in the Sun frame alone is the reference it must match.
- Physics on a fixed 60 s grid counted from the epoch, split only at phase boundaries; presentation samples between knots (cubic
  Hermite). Time warp changes only how far each 30 fps frame advances, so the physics is bitwise the same at every warp.
- Burns hold one inertial direction each; six unknowns (two directions, two durations) are solved by Newton on the six arrival errors.
  A guidance law is a later choice; this shows the state and the ledger close, not optimal steering.
- Far from the Sun, positions are an integer sector (2^32 m cells) plus a float64 offset; presentation is float32 relative to a floating
  origin at the ship. Plain float64 metres keep 1 cm to about 300 AU and 2 m at one light-year.
- #93 runtime: the Godot port integrates the single heliocentric frame (the reference of section 5), which matches the checkpoints to
  1.5 cm in float64 and needs no frame handover; the player steers with throttle, a course offset and E-guidance to the fixed arrival.
- #185 runtime: Runge-Kutta-Nyström steps (three force evaluations) of 60 s, or 600 s where the gravity field turns by at most 0.002 rad in
  a stride and guidance is off. The choice depends only on the flight's own state, never on warp or device, so replays stay bitwise. A
  command cuts the step under way at the next whole second, which also lets a throttle change act within 1 s instead of 60 s.
