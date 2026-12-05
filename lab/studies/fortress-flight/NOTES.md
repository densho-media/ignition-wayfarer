<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS (FX-E3): one coupled loop from ship to acceleration to body to pilot and back; does the human decide the outcome of an emergency? |
| Model base | main 01e395b (WSI-1.1, d4fbf6e) |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-05). |
| Review | the page High-G flight (`engineering/flight/`) |

# fortress-flight: notes

`model.py` writes `results/flight.json`; `web/engineering/flight-model.js` is its browser mirror and the site check runs both on the
same cases. It changes no geometry. The ships come from the studies they cite: WSI-1.1 (its member export allows 30.1 MN, 0.19 G full),
Fortress-F (fortress-wsi architecture C, surge FD-S1, a 600 t reserve), Fortress-S (fortress-sprint power factor and blade deltas).

## The loop

Each 0.1 s: the pilot's command or the committed plan sets the attitude and thrust; the attitude turns bang-bang under the 0.1 G lateral
limit at the ship's ends; the thrust ramps at the ship's onset and is capped by the structure's limit and the drive (the surge trade:
constant jet power, lower exhaust velocity, reaction mass from the reserve); mass, velocity, path, Heat Debt and structure use follow;
the load goes into the human acceleration model, whose capability decides whether the pilot can command. A pilot below capability 0.5
for 3 s hands control to the flight computer, which **flies the committed plan and never changes a crew decision on its own**.

Structure use is the peak compression (load plus the ramp's overshoot dg / (pi f1 T)) over the limit the core is sized for, which
already includes the design ramp's dynamic load factor (fortress-wsi). The momentum check (impulse against momentum) holds to 1 %.

## The scenario (TRAINING SIMULATION, not canon)

STN-002 approach at 2 km/s; a fragment cloud crosses the corridor 150 s after detection; its edge is first estimated 300 km out and
updated to 405 km at 105 s. Decision 3 s; couch lock 8 s (caught upright 25 s); a quarter turn takes 34 s. The committed emergency holds
10 G for 45 s; doctrine allows 60 s, but extending is a crew decision. The widths and times are chosen so that the human decides the
outcome; they are not a forecast.

| Ship | Crew | Plan | Off track at crossing | Result |
| --- | --- | --- | --- | --- |
| WSI-1.1 | natural | its own limit (0.37 G) | 16 km | hit: the released ship cannot avoid it |
| Fortress-F | natural | 3 G surge to the crossing | 149 km | hit: 3 G is too little, too late |
| Fortress-F | natural, couch | 10 G | 390 km | hit by 15 km: capability 0.47 at the update, the computer holds the plan |
| Fortress-F | Burn Stack, couch | 10 G | 421 km | clear by 16 km: the pilot extends the burn |
| Fortress-F | natural / Burn Stack, upright | 10 G | 282 / 290 km | hit: 17 s lost getting secured |
| Fortress-S | Burn Stack | sprint 3 G | 149 km | hit: sustained 3 G is not an emergency answer |

Costs of the 10 G emergency: 74 t (committed) to 93 t (extended) of reaction mass, the core at 98 % of its limit including the ramp,
the ends at the 0.1 G lateral limit during the turn, no Heat Debt (the injected coolant carries the surge heat; FD-S1's own assumption).

## Findings

1. **Rotation, thrust, velocity and path are four different things** and the scenario shows each: the quarter turn alone takes a third
   of the warning time and changes nothing about the path.
2. **The ship's structure, not the drive, decides what WSI-1.1 can do**: 0.37 G is useless against a hazard minutes away.
3. **At 10 G the natural pilot is conscious but cannot decide.** The ship had the thrust; the body could not ask for it. The Burn Stack
   matters most in the seconds when the plan has to change.
4. **Where the crew is when the alarm sounds** costs more than either body: the doctrine needs crew on couches before a manoeuvre window.

## Unknowns and assumptions (ESTIMATE unless named)

Decision time 3 s and handover 3 s; reserve 600 t; Heat Debt buffer = hot-loop lithium 565 t x 4.2 kJ/kg K x 100 K; coolant routing 25 %;
slosh, sensor error and the cloud's own structure are not modelled. Margins of 15 km on a 400 km offset are small: the outcome is
sensitive to the decision time and the update time, which is why the page lets the visitor fly it.

## First Ignition: which limit comes first (`first_ignition` in the results)

The Tale's event (13_FIRST_IGNITION, read 2026-12-04): the drive enters a self-reinforcing state at departure and cannot be shut down;
acceleration, a thermal crisis, a turn and the loss of the reaction mass for a direct return follow. **The story sets no numbers and is not
rewritten here**; the sweep asks what the engineering says about each way a drive can run away, on the 16,356 t departure mass.

- **Power runaway (k times the canon jet power, same exhaust velocity).** Heat and structure fail together near k = 1.38: the radiators
  reject 14.4 GW against 10.4 GW absorbed at the canon power, and the released structure allows 30.1 MN against 21.8. Above that, the
  hot loop's buffer lasts 37 s at k = 2 and 3 s at k = 10, while the acceleration is still only 0.27 to 1.36 G. **A power runaway is a
  thermal event, not a high-G event**: no crew limit is reached.
- **Flow runaway (canon power, collapsing exhaust velocity: FD-S1's surge physics without control).** The thrust rises without more heat.
  At 6 G the propellant (10.5 kt) lasts 79 min; at 10 G, 29 min. A natural crew on the couch keeps working 10.5 min at 6 G and 45 s at
  10 G; the full Burn Stack 17 h and 23 min. The reaction mass is gone within the hour: the story's "reaction-mass reveal" follows
  directly from this mechanism.
- **The released WSI-1.1 structure carries 0.19 G.** A flow runaway at 1 G loads it 5.3 times past its limit, at 6 G 32 times. The story's
  acceleration beat needs a Fortress-class structure (Fortress-F: 53 % at 6 G, 89 % at 10 G including the ramp). Logged as
  STORY_DEPENDENT (ship first: the geometry is not bent to the story; the conflict is recorded for the story owner).
- A half turn under the 0.1 G end limit takes 48 s: turning the ship round does not reverse the velocity, the thrust does, at the cost
  of the same reaction mass again.
