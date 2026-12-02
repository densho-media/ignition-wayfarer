<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS: how does a 290 m ship manoeuvre at 0.016 c, what does an emergency 10 G push buy, and does the crew stay in control of it? |
| Model base | main d6357e9 |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). |
| Review | this note; the emergency profile becomes the High-G flight chapter of the journey (FX-E3) |

# fortress-manoeuvre: notes

Project FORTRESS package FX-S4 (TODO section X). A study: closed-form kinematics in `model.py`, results in
`results/manoeuvre.json`, the emergency profile flown through the human model. No geometry changes.

## Results

**Turning.** With the lateral load at the ship's ends held to 0.1 G (the blade and ring limit), a quarter turn takes 30 s and a
half turn 43 s, at up to 8 degrees per second. The torque is 203 MN m at departure mass; steering the canon thrust by 4.3
degrees supplies it. Spinning at that rate pulls 0.16 to 0.31 G outward at the ends, in tension.

**Pushing.** Thrust is ramped over 30 s (three periods of the 0.1 Hz first structural mode), so onset stays at or below 0.33 G/s.

| Push | Whole manoeuvre | Velocity change | Distance gained | Turns the course at cruise speed by |
| --- | --- | --- | --- | --- |
| 10 G for 60 s | 2 min | 8.8 km/s | 530 km | 0.1 degree |
| 5 G for 10 min | 11 min | 31 km/s | 10,200 km | 0.4 degree |
| 3 G for 10 min | 11 min | 19 km/s | 6,100 km | 0.2 degree |
| 3 G for 1 h | 61 min | 107 km/s | 195,000 km | 1.3 degrees |

**The emergency side-step.** Quarter turn, then 10 G across the track: 150 s from the alarm, 530 km to the side. At cruise speed
the ship covers 722,000 km in that time, 2.4 light-seconds, almost twice the distance from the Earth to the Moon.

**The crew in that emergency** (ramp 30 s, 10 G for 60 s, ramp down):

| Crew | Stays conscious | Lowest capability | Lowest blood oxygen |
| --- | --- | --- | --- |
| Natural, on the couch | yes | 40 % (cannot operate) | 73 % |
| Natural, upright | no, lost after 22 s of the ramp | 0 | |
| Burn Stack, on the couch | yes | 86 % | 94 % |
| Burn Stack, caught upright | yes | 86 % | 96 % |

## Findings

1. **At cruise speed the ship does not dodge, it corrects.** The hardest push it can make moves it 530 km while it travels
   722,000 km. Anything it must avoid has to be known 2.4 light-seconds ahead; dust and small bodies are the shield's problem
   (the dust study), not the engine's. A turn radius at 3 G is 5 AU.
2. **High G is for the ends of the journey.** Near a station, a planet or another ship, relative speeds are kilometres per
   second and 9 km/s in two minutes is decisive: abort from a failing approach, escape, capture, collision avoidance.
   This is where the 10 G requirement earns its structure.
3. **Point, then push.** The blades and rings tolerate 0.1 G sideways and 10 G along the axis. Every manoeuvre is a rotation
   at low load followed by an axial push. The crew therefore always takes the load chest-to-back if the couches face the bow.
4. **The emergency separates the two crews.** A natural crew survives the 10 G minute on couches but cannot act during it and
   anyone standing is unconscious before the ramp ends. A Burn Stack crew keeps working, even if caught upright. That is the
   operational meaning of the Burn Stack: the ship can use its emergency regime with people in control.
5. **Thirty seconds of ramp is the price of a long ship.** A stiffer keel (higher first mode) shortens it; the Fortress keel
   layout (short, wide) helps the crew's reaction time as well as the mass.

## Decisions (FORTRESS authority)

- Manoeuvre doctrine: point, then push. Lateral proof load stays 0.1 G for blades and rings.
- The emergency regime is defined as: alarm, automatic couch lock, quarter turn (30 s), ramp (30 s), 10 G for 60 s, ramp down.
- Thrust vectoring of at least 5 degrees at canon thrust is a requirement of the turn (today `propulsion.vectoring_range` is
  OPEN in the approved model); recorded, not written to canon.

## Unknowns

The real moment of inertia (uniform rod assumed); the first mode of a Fortress keel; propellant slosh during the turn;
detection ranges at 0.016 c; whether the couch lock can complete inside the 30 s turn.
