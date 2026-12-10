# DPA-1: Directional protection architecture and operating modes

Issue #46, program #45. Lab study, research only: no geometry, production, canon, Drive or register change. Every number below is in
`results/dpa1.json` (written by `model.py`) with its class: MODEL (read from the production model), SOURCE (canon or owner value through
the spec), THEORY, EXTRAPOLATION, CANDIDATE (an assumption of this study) or OPEN.

## Summary

- **Problem.** When G.U. WAYFARER 001 brakes, it flies engine first. The 90 m Brow then trails the ship, and the engine fronts and
  the whole stern disc lead into the dust with no stand-off. The EYE wells in the Brow face look backward. The Dust Lance also trails.
  On a single 0.016 c leg that brakes inbound to 1 AU through the Kuiper belt (NOMINAL environment, bare 5 mm faces, no plume or field
  credit), about **6,300 grains breach the engine fronts and 18,000 breach the rest of the stern disc**. Braking at 324 AU instead
  gives 9.5 and 27. The design rule is 0.1.
- **The marked assembly.** In the model, the aftmost annular hardware of every Fiji engine is the **L4 collimating loop**: 39 parts
  (segments, joints, winding, armour, leads, jumpers and eight seats) from x -31.87 to -29.12 m in the engine frame. Its coil can
  retract **1.46 m** toward L3 and keep 0.10 m clearance. It can extend only **0.31 m** before the ship passes its 390 m envelope.
- **Plume modes.** A shorter nozzle (L4 retracted) opens the field earlier and widens the plume. This is the real trend. At the
  candidate half-angles (10° narrow, 30° wide), the wide mode gives **94.0 % of the thrust**. One braking burn then takes **+161 t of
  propellant** and lasts a day longer. If both braking burns of the unadopted four-burn compromise fly wide, it drops from 0.0157 c to
  **0.0152 c**.
- **What a real plume does to dust (screen, EXTRAPOLATION).** At 136 TW per engine the exhaust deposits 1–20 MJ/m² on every grain
  it crosses, enough to vaporise grains up to about 0.3–1 mm. It removes less than 1e-5 of their momentum. The vapour reaches the ship
  still concentrated, 1e4–1e9 J/m² against a 1e4 J/m² wall allowance. **Destroyed is not removed.** A wider plume puts *less* energy
  on each grain (fluence ∝ 1/tan θ) and meets it closer to the ship, so widening alone makes the screen worse.
- **So the wide cyan plume is a declared Fiction Delta (FD-DPA-P),** not a physics result. The proposal: in wide mode the
  reconfigured nozzle field forms a magnetised umbrella. The plume ionises grains, and the umbrella and a stern Lance field turn the
  charged residue aside. The mechanism has to *remove* 99 % (outbound) to 99.998 % (inbound) of the breaching grains. That
  effectiveness stays **OPEN**, and nothing here credits it.
- **Recommendation.**
  - **X1:** L4 retracts forward on carriages, and moves only in the engines-off flip window.
  - **E1:** four aft-of-Brow EYE turrets, stowed at r 39 m behind the rim between the Crown bays, that deploy past the rim for
    forward survey and turn aft for braking views. The Brow wells stay until DPA-3 proves the turrets.
  - **L1:** a telescoping stern Lance on the cluster axis.
  - **Passive stern protection** stays necessary (decision D5).
  - Six owner decisions are in section 9. If the Fiction Delta is not accepted, no configuration closes the braking exposure.

## 1. What leads in each flight state

The study keeps three directions apart. The body axis is +X, toward the bow. The exhaust always leaves along body -X. The velocity, and
therefore the incoming dust, points along +X while the ship accelerates and coasts (bow first). After the flip, while it brakes, the
velocity points along -X (engine first). In braking, the exhaust goes *the same way as the velocity*: the plume runs ahead of the ship
into the dust it is about to meet. That is the only reason a plume can be a protection candidate at all.

| State | Leading face | What protects it today (released) |
| --- | --- | --- |
| Acceleration, coast (bow first) | Brow, r 45 m, 2 m disruptor stand-off | Brow stack, Lance field (charged matter only), Crown, Dustbreak Veil |
| Flip (300 s at cruise, engines off) | the whole side | nothing; blades take most hits (inbound flip at ~25 AU: 760 blade punctures, NOMINAL) |
| Braking (engine first) | four engine fronts (L4 loops lead), Brow aft face, blade and ring edges, hull end | nothing with a stand-off; the exhaust earns no credit |

![Ship modes](figures/ship_modes.svg)

## 2. The engine-end assembly (MODEL)

The study read `fiji_crown.parts` (the production Vertex generator on the Fiji overrides) and sorted all 405 parts of an engine by
their aftmost vertex. The 39 aftmost all belong to the L4 group (the 40th is the fixed cage hoop L4). The assembly that would translate is:

| Family | Parts | Category |
| --- | --- | --- |
| `VTX_L4_Segment_01..08`, `VTX_L4_Joint_01..08`, `VTX_L4_Winding` | 17 | magnetic nozzle |
| `VTX_L4_Armour_01..08`, `VTX_L4_Armour_Header` | 9 | shielding, hot thermal |
| `VTX_L4_Lead_Turret`, `VTX_L4_Lead_Branch`, `VTX_L4_Cryo_Branch`, two lithium jumpers | 5 | electrical, cryogenic, hot |
| `VTX_Loop_Seat_L4_1..8` | 8 | structure (they become the carriages) |

In the ship frame, the L4 aft faces sit at x -199.69 m at a 25.1 m radius. The four engines are canted 2° outward. The ship runs
389.69 m from these faces to the Lance tip, against the released 390 m envelope.

| Stroke | Limit | Value |
| --- | --- | --- |
| Retract the coil body toward L3 | L3 hardware aft face less 0.10 m clearance | **1.456 m** |
| Retract the whole group (seats included) | the seats already reach the hoop | 0.429 m (the seats must slide on the cage, not move with the coil) |
| Extend aft | the 390 m envelope | **0.312 m** |

![Engine end section](figures/engine_end_section.svg)

**Real basis for the trend (THEORY):** in a magnetic nozzle, the expansion length up to detachment sets the divergence. A longer,
more gradual expansion collimates the plume (narrow). A shorter one opens the field lines earlier (wide). Retracting L4 is therefore
the right direction for a wider plume, and extending it is the wrong one. The mapping from stroke to plume angle needs a field solve
(DPA-2) and stays **OPEN**. The 10° and 30° half-angles here are display and screening values.

**Load and timing (THEORY → design rule).** A magnetic nozzle produces its thrust as coil forces, so L4 carries part of each engine's
thrust (up to MN class at the rating; the share is OPEN). A carriage that drives under thrust would have to push against that load.
The rule is therefore: **latches carry the load, and the carriages move only at zero thrust.** The flip (300 s, engines off) is the
natural window. The narrow and wide positions are both latched. A fault latches L4 in place, and it never drives under thrust.

## 3. Plume modes, thrust and the mission (THEORY on the released ledger)

Divergence factor λ = (1 + cos θ)/2: λ(10°) = 0.9924, λ(30°) = 0.9330. The ratio, **0.940**, is the wide-mode share of the thrust and
of the effective exhaust velocity at the same flow and power (22.2 Mm/s instead of 23.6 Mm/s).

| Single 0.016 c leg, FICTIONAL_PRODUCTION (18,811 t departure, 1.952 kg/s) | Narrow | Wide |
| --- | --- | --- |
| Accelerate (bow first) | 3,457 t, 20.5 d | same |
| Brake (engine first) | 2,822 t, 16.7 d, 0.306 g at start | **2,983 t, 17.7 d, 0.288 g** |
| End mass | 12,533 t | 12,372 t |

- A single leg closes in both modes; it uses about a third of the four-burn budget.
- If both braking burns of the unadopted 0.0157 c four-burn compromise fly wide, it falls to **0.0152 c** (rocket equation on the fixed
  total mass ratio). That is a consequence, not a target change.
- Adding 20–50 t of mechanism costs 0.00003–0.00006 c on the four-burn compromise (−1.28e-6 c per t). The released compromise already
  misses 0.016 c by 215 t (FDA).

## 4. Dust exposure, Science Baseline (no plume or field credit)

This uses the dust-impacts environment and impact rules, unchanged, on a single Fiji leg. Every face is 5 mm bare (PROTOTYPE, from
the dust study). The Brow has its canon 2 m stand-off.

| Leg (NOMINAL) | Brow breaches | Engine-front breaches | Rest of stern disc | Braking days |
| --- | --- | --- | --- | --- |
| Outbound, brake at 324 AU | 8,156 | 9.5 | 27 | 16.7 |
| Outbound, wide braking | 8,157 | 10.1 | 29 | 17.7 |
| Outbound, engine out (diagonal pair) | 8,161 | 19.0 | 55 | 33.5 |
| Inbound, brake to 1 AU | 7,430 | **6,269** | **18,010** | 16.7 |
| Inbound, wide braking | 7,348 | 6,604 | 18,972 | 17.7 |
| Inbound, engine out | 4,582 | 14,645 | 42,076 | 33.5 |

![Braking exposure](figures/braking_exposure.svg)

- **LOW to HIGH bracket:** inbound engine fronts 793 to 88,000; stern disc 2,300 to 254,000. Outbound braking at 324 AU is clean
  only in LOW.
- **The Brow numbers are the existing bow-first gap** of the dust-impacts study (grains above 7 µg defeat the 2 m stand-off at
  cruise in the Kuiper belt). DPA does not change them. They are listed so that the two attitudes can be compared.
- **Wide mode makes exposure slightly worse** (+5–6 %): the braking burn is longer, so the ship spends more time at speed.
- **Engine out halves the braking acceleration.** The braking path and the exposure double. The safed pair's fronts lead without
  their own plumes.
- **Removal a Fiction Delta must supply to meet the 0.1 rule:** outbound 98.9 % (engine fronts) and 99.6 % (stern disc); inbound
  99.998 % and 99.999 %. The protective mode would meet about 4e6 (outbound) to 3e8 (inbound) grains above 1e-15 kg per braking burn
  across the 45 m disc.

## 5. What a real plume does to a grain (EXTRAPOLATION, never credited)

A grain at rest in the dust frame crosses a ballistic conical plume on a line parallel to the engine axis, at distance d from it. With
the ship at V and the exhaust at ve, the energy it receives per area is

  Φ = P_jet (1 + V/ve)³ / (π V tan θ d)   per engine (summed over the four engines),

with P_jet = 136 TW per engine at the rating. Range-limited heating uses a proton range of about 100 µm and 10 MJ/kg to vaporise.
Expansion uses the excess energy. The smallest grain that breaches 5 mm at cruise is 56 µm.

| Point in the stern disc | Narrow Φ (MJ/m²) | Wide Φ | Largest grain vaporised, narrow / wide | 56 µm residue at the face, narrow / wide (J/m²) |
| --- | --- | --- | --- | --- |
| L4 face of N1, 10 m off axis | 14.5 | 4.4 | 0.87 / 0.27 mm | 1.1e5 / 4.4e6 |
| Hub axis between engines | 14.2 | 4.3 | 0.85 / 0.26 mm | 1.1e4 / 4.5e5 |
| HOT blade aft edge, r 20 m | 19.2 | 5.9 | 1.15 / 0.35 mm | 1.8e5 / 6.2e6 |
| Brow aft face behind N1, r 44 m | 9.5 | 2.9 | 0.57 / 0.17 mm | 3.5e4 / 1.9e6 |

What this says:

- **The plume vaporises the grains that matter.** The Vertex T02 credit of "only grains below 1e-15 kg" was for a different plume.
  The Fiji jet power is far higher.
- **Vaporising does not protect.** The vapour keeps its momentum: the plume removes 1e-7 to 1e-6 of it. The vapour spreads only by its
  own expansion (km/s) over the 8–105 m it still travels at 4,800 km/s. It arrives as a concentrated jet, above the 1e4 J/m² allowance
  in every case except the smallest breaching grain on the hub axis in narrow mode (marginal). It is the opposite of a Whipple bumper,
  whose cloud spreads over a 30° cone.
- **Widening lowers the fluence and shortens the spreading distance.** On both counts, the wide plume protects *less* than the narrow
  one in a purely ballistic picture.
- **The ionised residue is charged matter.** A field can act on it: for singly ionised 20 u ions at 4,800 km/s, the rigidity is
  about 1 T·m. Canon already uses this principle for the forward Lance (charged and ionised debris only; neutral dust is not diverted,
  LOCKED). That is where the Fiction Delta goes.

**Proposed Fiction Delta FD-DPA-P, plume-coupled umbrella (PROPOSED, not registered).**
- *Mechanism:* in braking mode, L4 retracts. Its field opens into a wide magnetised flare ahead of the stern (the cyan envelope). The
  narrow core vaporises and ionises incoming grains. The flare, together with the stern Lance field (L1), turns the ionised residue
  outward before it reaches r 45 m.
- *Envelope:* braking only, four engines lit (two in a fault), at the speeds of the braking burn.
- *Needs:* ionisation of the whole residue (the neutral fraction is OPEN), a field geometry that diverts a dense high-beta vapour jet
  rather than being pushed aside by it, and stability of a flared nozzle field at 0.94 thrust.
- *Failure:* engine-out halves the cover. Power loss removes all cover, leaving only passive stern protection. Unionised fragments get
  through.
- *Cost:* 6 % thrust, +161 t per braking burn, glare, and a wider plume-exclusion cone for observation.
- *Effectiveness:* OPEN. It must reach the removal of section 4. The Science Baseline credits zero.
- *Evidence class:* SPECULATIVE. Maturity: M0.

## 6. EYE and Dust Lance concepts

| ID | Concept | Verdict |
| --- | --- | --- |
| E0 | Brow wells at r 31 m (released) | Best protected bow first. Blind along the velocity in braking: the whole ship is in the way. |
| **E1** | **Aft-of-Brow turrets**: four turrets stowed at r 39 m, 2.5 m aft of the rim, at the EYE azimuths (15° from the nearest Crown bays, inside the Crown housing at r 41 m, outside the blades at r 37 m); they deploy outboard to r 47.5 m for forward survey and turn aft for braking | **Recommended.** One set serves both attitudes. |
| E2 | Stern EYE at the thrust ring | Rejected: it sits in the plume glare and heat, and trails bow first. |
| E3 | Mid-body masts outboard of the blades | Rejected: exposed in both attitudes, with booms through the ring sweep. |
| L0 | Forward Lance (released) | Kept. Bow first only. |
| **L1** | **Stern Lance**: telescoping from the hub along the cluster axis, in the clear lane between the four engines (r < 12.6 m); deployed 8 m past the L4 faces for braking, retracted for service, docking and engine removal | **Recommended.** The plume cores reach the axis only 156 m (narrow) or 41 m (wide) aft. |
| L2 | Plume-field umbrella alone | Part of FD-DPA-P. Not enough alone: the residue is not all charged. |
| L3 | Pivoting forward Lance | Rejected: the ship is in the way. |

**Observation geometry (MODEL + CANDIDATE angles).**
- In braking, no EYE can look along the velocity while the engines burn: every line of sight along -X runs into the plumes. From the
  stowed turret radius (r 39 m) the line enters the nearest plume 52 m (narrow) or 18 m (wide) aft of the L4 plane.
- A target is clear of the plumes only beyond **12°** off the velocity in narrow mode and **32°** in wide mode (half-angle + cant).
- Observation along the velocity in braking therefore needs a short engines-off window, or narrow mode at 12° or more off axis.
- When stowed behind the rim, a turret sees forward only beyond 67° from the axis. Forward survey means deploying it outside the Brow
  shadow.

**EYE window exposure.** Four open 2.5 m windows facing the stream at cruise, with no lid and no layer, take **10–13 grains above
100 J per hour at 5–40 AU** and 0.005 per hour beyond 100 AU (NOMINAL). This applies to any open window, in a turret or at the bottom
of a Brow well, since the 4.5 m port is open. Forward survey at cruise is a budgeted, window-by-window activity: lids open only in
thin dust or briefly. The turret's additional cost is its body and boom, exposed outside the Brow shadow when deployed.

## 7. Recommended architecture and the operating-state matrix

The recommended architecture is X1 + E1 + L1, with FD-DPA-P declared and not credited, plus passive stern protection (D5). The three
moving systems are independent: each has its own carriage, boom or mast, its own latch and its own safe state. They are coordinated by
one protection state that DPA-4 will carry.

| State | Leading face | Engines / plume | L4 | Brow wells | Aft turrets | Fwd Lance field | Stern Lance | Exposure gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Stowed / docked / EVA | none (low speed) | off | narrow, latched | lids closed | stowed, lids closed | off (canon DOCKED/EVA) | retracted | none at docking speeds |
| Acceleration | Brow | 4, narrow | narrow, latched | open | stowed | on | retracted | blades and rings rely on the Brow shadow and 0.2° attitude |
| Coast | Brow | off | free (no load) | open | deployed in windows only | on | retracted | open-window exposure per hour (section 6) |
| Flip | broadside | off | **moves to wide** | lids closed | stowed | on | **deploys** | whole side exposed; inbound flip 760 blade punctures |
| Braking | engine fronts, stern disc | 4, wide (candidate) | wide, latched | closed (look backward) | aft view outside the plume cone | trailing | deployed, field on | the stern disc leads with no stand-off |
| Off-axis observation | either | narrow, or a short engines-off pause | narrow | open (bow first) | deployed to the target side | on | as braking | along the velocity in braking: never visible |
| Engine out (diagonal pair) | engine fronts | 2, lit pair wide | lit wide, safed latched | closed | aft view | on | deployed | half the cover; braking time and path ×2 |
| Fault / power loss | whatever leads | down or holding | latched where it is | fail closed | retract on stored energy, else latch | decays (stored energy OPEN) | retract on stored energy, else latch | only passive protection remains |

## 8. Consequences

- **Mass.** The mechanism band is 20–50 t (CANDIDATE): four L4 carriages and latches, four turrets with booms, one stern Lance. EYE,
  Lance and Crown masses are OPEN in canon. Passive stern protection (D5) is the larger term: the dust study's armour and bumper
  rules give it per face. It belongs in DPA-3/DPA-4.
- **Thrust and efficiency.** Wide mode gives 0.940 of the thrust and +161 t of propellant per braking burn. It does not change the
  rating, the 0.25 g sizing or the 21.77 MN envelope: the thrust is lower, not higher.
- **Thermal.** The engine exit plane (x -199.7 m) lies 33 m aft of the HOT blade aft edge (x -166.5 m), so no plume core reaches
  forward structure in either mode. Plume wings, backflow and radiation onto the stern, with a wider flare, are OPEN; they are the
  first thermal item of DPA-2. The 2,400 K ceiling is not touched by geometry. L4 moves closer to the crown, so the L4 armour heat
  load changes (OPEN).
- **Structure.** Thrust is carried through latches; moving parts never carry it. The cage hoop L4 and longerons are unchanged. The
  stern Lance adds a cantilever at the hub, sized in DPA-3. Nothing approaches the Fortress-F decision.
- **Mission.** The single-leg 0.016 c demonstration closes in both modes. The four-burn compromise falls to 0.0152 c if wide mode is
  used on both braking burns. The four-burn and single-leg cases are kept apart (DPA-4).
- **MAT2 / FORTRESS.** Every added tonne costs 1.3e-6 c on the four-burn speed. MAT2's structure saving (#23) would more than pay for
  the mechanisms. Neither is adopted here. An emergency surge or 10 g push in braking would point the plume and its cover in the same
  direction, but the fronts would lead faster. OPEN for XR-2.

## 9. Owner decisions

| # | Decision | Recommended |
| --- | --- | --- |
| D1 | L4 translation: retract forward toward L3 (X1); mode change only in the engines-off flip window; latches carry thrust | X1 |
| D2 | Treat the wide braking plume as the declared Fiction Delta FD-DPA-P (plume-coupled umbrella) with effectiveness OPEN and no credit until a model supports it | declare, OPEN |
| D3 | Aft-of-Brow EYE turrets (E1) for DPA-3; keep the Brow wells in the production model until DPA-3 shows the turret survey | E1, wells kept |
| D4 | Telescoping stern Lance (L1) for DPA-3, retracted for engine removal and docking | L1 |
| D5 | Braking needs passive stern protection: armour or petals on the engine fronts and Brow aft face (mass), or residual risk accepted. No active mode removes the need today | study in DPA-3/DPA-4 |
| D6 | 10° and 30° half-angles as display and screening values for DPA-2 and DPA-5, not physics results | confirm |

**If D2 is declined, no configuration closes the braking exposure.** The Science Baseline gives about 6,300 engine-front breaches on
an inbound braking burn, against the 0.1 rule. The bounded candidate assumption then becomes passive stern protection (D5) plus
operational avoidance: brake in thin dust where the mission allows, and hold 0.2° attitude.

## 10. Interfaces and state data for DPA-2 to DPA-4

- **`DFC_L4_CARRIAGE` (DPA-2).**
  - Parts: the 39 L4 parts. The eight seats become carriages on the longeron ends; `VTX_Cage_Hoop_L4` stays fixed.
  - Axis: engine -X, canted 2° outward.
  - State: `l4_position` in m, from -stroke (toward L3) to 0 (the released position); `plume_mode` NARROW, WIDE, TRANSIT or
    FAULT_LATCHED; `latch` LATCHED or FREE.
  - Interlock: it moves only at zero engine thrust.
  - Services: the lithium, cryogen and current leads flex over the stroke; the jumpers already loop.
  - Production geometry stays unchanged until a separate release.
- **`EYE_TURRET_0j` (DPA-3).**
  - Location: the Brow rim aft face, r 39 m, at 45°, 135°, 225° and 315°.
  - State: `eye_mode` STOWED, FORWARD, AFT, OFF_AXIS or FAULT_STOWED; azimuth and elevation pointing; `lid` OPEN or CLOSED.
  - Clearances: the Crown housing (r 41–44.5 m, x 171.9–174.9 m), the bypass collar chords (r 33–35 m in the blade planes) and the
    ring sweep (r 30 m).
- **`STERN_LANCE` (DPA-3).**
  - Location: the hub aft face, along the cluster axis.
  - State: `lance_extension` in m; `field_on`; `field_strength` OPEN (OD-018 class).
  - Clearances: the engine removal passage, the MRU rail and the hub crawlers. It is retracted inside the hub when stowed.
- **`PROTECTION_STATE` (DPA-4).**
  - State: `attitude` BOW_FIRST, BROADSIDE or ENGINE_FIRST; velocity, thrust and dust-incidence vectors in the body frame, kept
    separate; and the protection mode (section 7 rows).
  - DPA-4 replays it against the dust model: the Science Baseline credits zero; FD-DPA-P runs only as a labelled candidate case.

## 11. Open

- The stroke-to-angle mapping and a field solve of the flared nozzle.
- The L4 share of the thrust.
- Plume wings, backflow and radiation onto the stern.
- The ionised fraction of the residue, and diversion of a high-beta vapour jet.
- Field strengths and stored energy (OD-018).
- EYE FOV, mass and loads.
- The stern Lance length and the engine-removal conflict.
- Passive stern protection mass.
- Window lid duty.
- The 5 mm face thicknesses (OPEN in canon).
- The braking location of any real mission (no destination canon).

## Sources

- Production model on main: `src/wayfarer/fiji_crown.py`, `vertex_engine.py`, `vertex_cluster.py`, `architecture.py`,
  `forward_shield.py`, `data/wayfarer_3d.toml` `[forward_defense]`.
- `data/architecture/fiji_crown.json` (FDA Phase VI, inputs_hash 3940e6e3b638701d).
- Baseline fingerprint `references/baseline_hardening_reconcile_22`.
- `lab/studies/dust-impacts` (T02 environment, Vertex 2.6 impact rules).
- docs/MODEL.md "Distributed Fiji Crown" and the forward-defense rows.
- TODO H02–H04, FSE, XR-2.
- Magnetic-nozzle detachment literature as summarised in `lab/studies/breakthrough-lab` (Ahedo and Merino; steady low-beta plumes,
  not validated for fusion plumes).
- The conical-nozzle divergence factor (classic rocket-nozzle theory).
