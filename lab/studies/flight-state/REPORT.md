# Headless flight from Earth to Mars (#88, WF-4)

Program #84, depends on #85. Study, CANDIDATE: nothing here is canon or production. Numbers come from `results/flight.json`, written
by `python3 lab/studies/flight-state/flight_state.py` (state hash `45b2d4dc777f3694`).

**Historical ship (#248).** All numbers here belong to the 18,811 t ship of section 2. Today's ship leaves at 16,356 t (WSI-1.1 ledger) and flies its own
scenario at the helm (#202).

## 1. Result

One headless flight state carries G.U. WAYFARER 001 from a lunar-distance Earth parking orbit to a 20,000 km Mars orbit in 9 days on
the released ship numbers at the verified 21.77 MN, with no renderer. All 16 checks pass: arrival within 1.2 mm and 1.2e-8 m/s of the
target orbit, the mass and thrust-impulse ledgers closed to 2 mg and 1.4e-11, patched Earth/Sun/Mars frames within 1.9 mm of a single
heliocentric integration after 10.25 days, bitwise identical physics at time warps from 1x to 86,400x and in a fresh process, and
millimetre positions at 4.24 light-years with sector coordinates.

## 2. Inputs and their classes

| Input | Value | Class |
| --- | --- | --- |
| Ship | FICTIONAL_PRODUCTION, departure 18,811 t, dry 8,269 t, exhaust 23.62 Mm/s (`fiji_crown.json` 3940e6e3) | SOURCE (the released ledger, itself a candidate awaiting approval) |
| Thrust | 21.77 MN at constant flow 0.922 kg/s, narrow plume; 0.118 g at departure | SOURCE (#22 verified rating, as the mission replay) |
| Crew | rated occupancy 12, O2 0.84 kg per person-day | SOURCE (`wayfarer_3d.toml`) |
| Ephemeris | JPL approximate planetary elements (Standish, Table 1), GM values, Sun, Earth-Moon barycentre, Mars, Jupiter | REFERENCE |
| Body radii | NASA fact sheets via `data/space_navigator.toml` | REFERENCE |
| Epoch, orbits, timing | 2035-09-01 00:00 TDB; parking orbit 384,400 km; 6 h hold; 9 d transfer; 300 s flip 1 h before braking; 20,000 km arrival orbit; 1 d after arrival | CANDIDATE |

No epoch, route or destination is released: the space navigator is SCHEMATIC ("EPOCH / SHIP POSITION UNRESOLVED") and
`wf_route_v1.json` is a 1D diagnostic of the first ignition, not a heliocentric path. The flight is therefore a demonstration of the
state machinery on approved ship inputs, not a mission plan.

## 3. The flight

| Phase | Duration | Frame | Sun distance (AU) | Speed vs Sun (km/s) |
| --- | --- | --- | --- | --- |
| DEPARTURE (parking orbit) | 6.0 h | Earth | 1.009 | 29.5 |
| BURN_1 | 19.42 h | Earth, then Sun at 16.35 h | 1.009 to 1.027 | 29.5 to 91.7 |
| COAST | 176.0 h | Sun | 1.027 to 1.363 | 91.7 to 89.3 |
| FLIP (engines off, 176.9 deg) | 300 s | Sun | 1.363 | 89.3 |
| COAST | 1.0 h | Sun | 1.363 to 1.365 | 89.3 |
| BURN_2 (engine first) | 19.48 h | Sun, then Mars at 213.42 h | 1.365 to 1.384 | 89.3 to 25.2 |
| ARRIVAL (Mars orbit) | 24.0 h | Mars | 1.384 | 25.2 |

Peak speed 81.0 km/s relative to the Earth (beta 2.7e-4); path 0.456 AU; Earth-Mars distance at arrival 0.381 AU, one-way light
time 3.16 min. Thrust delta-v 162.6 km/s. Spheres of influence: Earth 929,184 km, Mars 577,242 km.

## 4. Resource accounting

| Quantity | Value | Check |
| --- | --- | --- |
| Exhaust (propellant) | 129.04 t, 1.22 % of the 10,541 t above dry mass | flow x burn time to 1.9 mg |
| Thrust delta-v | 162.61 km/s | integrated F/m = ve ln(m0/m1) to 1.4e-11 |
| Jet energy / fusion energy | 36.0 EJ / 45.0 EJ at 257 TW jet power (47 % of the drive rating) | 0.5 ve^2 per kg; fusion/jet from the ledger |
| D-3He burned | 127.8 t | fusion energy / 18.353 MeV per reaction |
| Crew O2 demand | 103 kg (12 persons, 10.25 days) | occupancy x rate x days |
| Ship clock | 0.039 s behind mission time | velocity and solar potential, first order |

At this exhaust speed nearly all exhaust mass is fusion products (fusion energy per kg exhausted is 99 % of the D-3He specific
energy), so the D-3He burned and the exhaust are almost the same mass; that is the ledger's own property, not a new result.

## 5. Checks

| Check | Value | Limit |
| --- | --- | --- |
| Arrival position / velocity | 1.16 mm / 1.2e-8 m/s | 1 m / 1 mm/s |
| Mars orbit holds (lowest periapsis over the arrival day) | 19,999.5 km | bound, above 3,596 km |
| Departure orbit bound | e = 0 | e < 1 |
| Mass = flow x burn time | 1.9e-6 kg | 1 g |
| Thrust impulse = rocket equation | 1.4e-11 relative | 1e-9 |
| Propellant within the tanks | 129 t | 10,541 t |
| Clock monotonic, lag within the bound | 0.039 s | speed and potential bound |
| Patched frames = single Sun-frame integration | 1.9 mm, under 1 mm/s | 50 m, 1 mm/s |
| Frame handovers continuous (Earth to Sun, Sun to Mars) | 0 mm | 1 mm |
| Frame round trips | 4.8e-7 m | 1 mm |
| Attitude continuous | 35.4 deg per minute, only in the flip | flip rate |
| Time warp leaves physics unchanged (1,054 frames, 1x to 86,400x) | hash equal | bitwise |
| Presentation sampling (Hermite between 60 s knots) | 1.1 mm, 3.0e-5 m/s | 1 cm, 1e-4 m/s |
| Repeatable in a fresh process | hash equal | bitwise |
| Distant coordinate, sector + offset | 7.6e-6 m at 4.24 ly | 1 mm |

Independent ephemeris check (lab tests): at the published Mars oppositions of 2018, 2020, 2022 and 2025 the Earth and Mars
heliocentric longitudes agree within 1 degree; the Mars period is 687 days.

## 6. Distant coordinates

One hour of the same burn at 0.016 c, stored three ways:

| Where | float64 step (ulp) | Plain float64 error | Sector + offset error | float32 absolute error for a part 120 m ahead |
| --- | --- | --- | --- | --- |
| 1 AU | 3.1e-5 m | 8.8e-5 m | 0 | 120 m (the part collapses onto the ship) |
| 324.33 AU (mission replay end) | 7.8 mm | 6.4 mm | 3.8e-6 m | 120 m |
| 1 light-year | 2 m | 1.95 m | 3.8e-6 m | 120 m |
| 4.24 light-years | 8 m | 0.05 m (by chance; ulp 8 m) | 7.6e-6 m | 120 m |

Float32 relative to a floating origin at the ship is exact for the same part at every distance. Rules for a runtime: never hand an
engine absolute heliocentric coordinates; rebase to the ship every frame; keep the authoritative state in float64 inside the solar
system and in sector + offset beyond a few hundred AU. A naive per-step rocket formula also loses about 5 cm per second-long step at
this exhaust speed (cancellation); `burn_gap` evaluates it as a series.

## 7. Approximations and what later pieces need

Approximations (also in `results/flight.json`):

- Planets on fixed Kepler orbits osculating at the epoch (JPL approximate elements; Mars thousands of km from a DE ephemeris); the
  Earth is the Earth-Moon barycentre; the Sun fixed at the origin; gravity from Sun, Earth-Moon, Mars and Jupiter only; no radiation
  pressure or oblateness.
- The ship is a point mass; the flip is a prescribed 300 s turn with the engines off; each burn holds one inertial direction.
- Newtonian path (relativistic path corrections below a metre at beta 2.7e-4); proper time to first order; light time straight-line.
- Crew resources are O2 only; water, food and power stay OPEN for this flight.

Inputs for later program pieces (not owner gates):

- E1 (#89, #93): the runtime takes this state model (fixed physics grid, sampled presentation, floating origin, dominant-frame
  handover) rather than engine physics; ports must reproduce the state hash.
- E2: a released epoch and route would replace the candidate epoch and orbits; the solver needs only target states.
- E3: a steering law (and attitude dynamics) replaces the fixed-direction burns when the player flies (#93).

## 8. Repeat

    python3 lab/studies/flight-state/flight_state.py            # about 10 s, writes results/flight.json
    python3 -m unittest discover -s lab/studies/flight-state/tests

## 9. Flying it on a phone (#93, WF-9)

The play build now flies this state. `runtime_scenario.py` exports the solved plan, the ship ledger, the Kepler elements and 13
checkpoints to `data/simulations/wf_flight_v1.json` (CANDIDATE, state hash `45b2d4dc777f3694`); the Godot `WfFlightModel` integrates it
on the same 60 s grid from the epoch (heliocentric single frame, the reference integration of section 5) and `WfSession` ticks it, so
one mission clock runs while the visitor is at the helm, in the walk or outside. The helm (`#helm`, or Helm in the walk and EVA) has
throttle, a course offset (yaw and pitch, ±30°), time warp 1x to 100,000x, Guide (E-guidance to the fixed arrival: a = 6 ZEM/tgo² −
2 ZEV/tgo), a camera, a Sun-centred map and the distance test. Commands act from the next un-integrated grid step and are logged at
that grid time, so a flight flown at any warp replays bitwise.

Native check (`check_flight.gd`, runtime-export `flight`, headless, `--fixed-fps 60`; SW, times relative only):

| Check | Result |
| --- | --- |
| Plan replay vs the #88 checkpoints (14,764 steps) | worst 1.5 cm (1.6 mm or less to arrival; the 1.5 cm is in the Mars orbit after it) |
| Warp invariance: the same commands at 1x, 1,000x and 100,000x, then replayed in one call | three hash pairs equal |
| Helm by touch: Warp +, Thr −, Left, Guide; EVA refused while thrusting | throttle 0.7, yaw 2°, 130,000 km off the plan after burn 1 |
| Walk away at 100,000x for 248 ticks, back at the helm | bitwise the same as a reference flown without the walk; Mars 54.6 → 15.5 million km meanwhile |
| Guided arrival after the deviation | 4.1 cm and 2.0 mm/s from the target state, periapsis 19,999.8 km, circular; propellant 164.1 t (plan 129.0 t) |
| Spacewalk in the Mars orbit, back at the helm | Mars 9.6° across at 19,999.8 km in the EVA sky; flight bitwise the same |
| Reload from the session store (1,947 bytes, float64 as hex) | same state now and a day later |
| Distance test, 300 frames each: Jupiter, 40 AU, 324 AU, 4.24 ly | marker 400 m ahead: error ≤ 0.044 mm, frame jump ≤ 0.034 mm; plain float32 would be off by 65 km at Jupiter, 262 km at 40 AU, the whole 400 m beyond |
| Cost at 100,000x for 300 ticks | 27.8 steps per tick, 31 µs per step, tick median 1.5 ms, no lag |
| Perspective switches helm ↔ walk ↔ helm ↔ EVA ↔ helm | 139-235 ms |

Sustained, on an emulated phone (`helm_bench.mjs`, Chromium 844 x 390 CSS px at DPR 3, touch, SwiftShader on 4 container cores;
EMU+SW, relative only; `results/helm_bench.json`): ten minutes at the helm at 10,000x through burn 1, coast, braking and the Mars
orbit held 7.4-7.6 fps with no drift, 55 µs median per physics step, no flight lag, and 950-1,040 MB browser PSS with no growth.
At that frame rate Godot's per-frame physics cap lets the mission clock run at about 3,200 s per wall second instead of 10,000; the
flight stays exact because it steps on mission time, not on frames. Helm to walk 4.9 s, walk to helm 4.1 s, and back at the helm the
flight had moved on 113,000 s in the Mars orbit. The browser walk check (CI) runs the same touch flow on every push: Helm, Warp + to
10,000x, Inside while the ship flies on, Helm again to the same flight.

The Python prototype of the port and the guidance (`guidance_proto.py`) gives the same: replay 2 mm, the deviated flight misses Mars by
15.5 million km without guidance and arrives within 1 mm and 2 mm/s with it.

Limits: the walk and EVA keep their gravity while the drive burns (EVA is held during thrust instead, and E-guidance thrusts until
arrival); the solar scene shows only the Sun, Earth, Mars and Jupiter as impostors at true angular size, with no stars or moons; the
walk keeps its 1x crew clock; guidance, epoch and orbits stay CANDIDATE/PROTOTYPE. Real-phone frame rate and heat are PENDING (HW).

    python3 lab/studies/flight-state/runtime_scenario.py        # writes data/simulations/wf_flight_v1.json
    python3 lab/studies/flight-state/guidance_proto.py          # the port and guidance in Python, about 1 min
    node lab/studies/flight-state/helm_bench.mjs --base <site>/ignition-wayfarer/ --out <dir> --minutes 10

## 10. A faster integrator for the runtime (#185)

The runtime flight costs a fifteenth of what it did, stays within 0.1 m of the earlier path over the whole 10.25 days, and a helm
command acts within 1 s of mission time instead of up to 60 s. The session API (`tick`, `sample`, `command_helm`, `save`, `restore`)
is unchanged, and flights saved before the change resume.

**Methods compared** (`integrator_scan.py`; the plan flown on the runtime's planets, largest distance from the 60 s RK4 path):

| Method, step | Force evaluations | To arrival | To the end of the Mars orbit day |
| --- | --- | --- | --- |
| RK4, 60 s (before) | 59,056 | reference | reference |
| RK4, 600 s everywhere | 5,920 | 10 m | 305 m |
| RK4, 600 s in weak fields | 12,004 | 0.55 m | 9.0 m |
| Leapfrog, 60 s | 14,764 | 36 m | 854 m |
| Yoshida order 4, 600 s | 4,440 | 22 m | 661 m |
| Nyström order 4, 600 s everywhere | 4,440 | 1.7 m | 15 m |
| Nyström order 4, 1,800 s in weak fields | 9,219 | 1.9 m | 21 m |
| **Nyström order 4, 600 s in weak fields (chosen)** | **9,003** | **0.016 m** | **0.095 m** |

Gravity and thrust depend on time and place but not on velocity, so the Nyström form needs three evaluations where RK4 needs four, and
two of the three planet positions a step needs are new. "Weak field" means the local gravity turns the path by at most 0.002 rad in a
stride (`sqrt(sum GM/d^3) x 600 s`): the lunar-distance parking orbit, both burns away from Mars, and the coast qualify; the
20,000 km Mars orbit does not and keeps 60 s. Guidance keeps 60 s because it steers every step. The choice depends only on the flight's
state, never on warp or device, which is what keeps replays bitwise equal.

**Cost** (`integrator_bench.py`, before = main 7e61177, same process; SW: headless container CPU, relative only):

| | Before | Now |
| --- | --- | --- |
| Whole flight: steps, time | 14,764, 438 ms | 3,001, 29 ms |
| One step | 29.7 µs | 9.7 µs |
| 60 Hz tick at 100,000x: burn, coast (median) | 845 µs, 826 µs | 30 µs, 29 µs |
| 60 Hz tick at 100,000x: Mars orbit | 802 µs | 254 µs |
| 60 Hz tick at 100,000x: guided and off the plan (two flights) | 1,821 µs | 320 µs |

**Error of what is shown** (every 97 s, interpolation included):

| Phase | Now against before | Before against a 15 s step | Now against a 15 s step |
| --- | --- | --- | --- |
| Parking orbit | 0.2 mm | 1.1 mm | 1.0 mm |
| Burn 1 | 4.9 mm | 1.3 mm | 5.6 mm |
| Coast and flip | 5.9 mm | 11 mm | 14 mm |
| Braking burn | 49 mm | 14 mm | 37 mm |
| Mars orbit | 99 mm | 237 mm | 264 mm |

Velocity stays within 0.2 mm/s, mass within 2 mg and the ship clock within 50 ns; the thrust delta-v shown between knots is up to
2.6 mm/s off in a burn (of 162.6 km/s) because it is interpolated linearly, and exact at the knots. A flight thrown off the plan and then
guided arrives 4.3 cm and 2.1 mm/s from the target, as before.

**Warp and commands** (24 random flights, 36,000 ticks, 738 warp changes, 278 commands across burns, coast and arrival):

| Check | Result |
| --- | --- |
| Mission clock moves by tick x warp | within 1e-10 s, never backward |
| Ship shown before and after a command | same place to 2.9 mm, same velocity to 0.03 mm/s |
| Path shown at 1x and 10x against its own velocity | within 2 mm a tick |
| Same commands replayed in one call | 24 of 24 bitwise equal |
| Command takes effect, mission time (wall time at 1x) | at most 1 s, was at most 60 s |

`check_flight.gd` now also fails when a command moves the ship shown by more than 1 cm or acts more than 1 s late.

Limits: no phone or browser timing was taken, so the gain in the browser is expected in proportion but PENDING. Guided flight and the
Mars orbit gain three to six times rather than twenty-eight. Section 9 records the integrator and command timing as #93 left them.

    python3 lab/studies/flight-state/integrator_scan.py         # methods and steps, about 5 s
    python3 lab/studies/flight-state/integrator_bench.py        # before and after in Godot, about 30 s
