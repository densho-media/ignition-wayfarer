# Fortress-F conditional qualification (FX-S8)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | Does Fortress-F (WSI-1.1 plus the topology-verified braced core) close as a structure when the farm deck, joints, joint stiffness, dynamics, the Concept D pickups, equipment, propellant and proof and ultimate margins are all checked? | main 45ff7f7 (fortress-topology, fortress-wsi on WSI-1.1) | none blocking |

**Function.** Close what an isolated strength sum leaves out, each item against named load cases (limit loads are the maximum
operational loads; proof 1.1, ultimate 1.4, buckling 1.95), and end in a verdict per item. Track F research configuration; WSI-1.1
stays the released reference and Fortress-S stays a requirement. ESTIMATE class: reduced-order models with recalled handbook values.
A passing margin here is not evidence that the structure can be built, and nothing here is canon.

**Load cases.** LC1 cruise 1.5 G for days (creep and fatigue allowable 0.55 of strength), LC2 surge 3 G for an hour, LC3 emergency
10 G with a 20 s ramp, LC4 10 G at the drive's fastest jerk-limited onset (1.4 s, FDA R8), LC5 Concept D diagonal-pair trip at 10 G.

## Results (`results/qualification.json`)

| Item | Verdict | Basis |
| --- | --- | --- |
| Braced core | QUALIFIED | ultimate margins LC1 +2.74, LC2 +2.40, LC3 +0.02, LC4 +0.01; the sustained case at the creep allowable |
| Farm deck at 1.13 GN | QUALIFIED | 45 degree cone of 26 struts into the core nodes plus two tension rings, 191 t (a beam deck would be 859 t) |
| Nodes and joints | QUALIFIED | continuous struts in three-bay segments, clamp-collar nodes, bonded scarf sleeves: 33 t inside the 46 t allowance. Splicing every strut at every node in titanium would cost 429 t and is rejected |
| Structural dynamics | QUALIFIED with a requirement | first axial 4.24 Hz, first lateral 0.27 Hz at joint efficiency 0.8; onset factor 1.009 even at the 1.4 s ramp; holds down to joint efficiency 0.6 |
| Pair trip (Concept D) | QUALIFIED with a requirement | partner tripped by a hardware interlock within 0.05 s (hardwired, accepted by FDA): 0.34 GN m, +15 t of aft core, turn 0.03 deg |
| Equipment mounts and protection | QUALIFIED | 25 t of mounts at 10 G x 1.4, locks, isolators, burn checklist |
| Propellant management | QUALIFIED with a requirement | 0.69 m feed line per vessel at 8 m/s for the 10 G flow; forward-first draining keeps the outlet covered |
| Couch bay | see `lab/studies/acceleration-couch` | |
| Full FE with joints, damage and post-buckling | OPEN (Track R) | this is reduced-order; a shell and joint FE run remains an engineering requirement |

**Added mass of the qualified Fortress-F: 922 t** on WSI-1.1 (core 609, aft core for the pair trip 15, tank compartments 68,
mounts 25, ring stays 3, farm deck 191, feed lines 10). The 705 t of fortress-topology did not hold the deck; the deck is what grew.

## Findings

- **The onset excites the axial mode, not the lateral one.** The 0.105 Hz mode that fortress-wsi and fortress-topology used for the
  dynamic factor is a bending mode. Thrust onset drives the axial mode at 4.2 Hz, so any ramp of a second or more is quasi-static
  and the 705 t core was conservative on this count.
- **Pair trip governs the aft core.** At 10 G the core has no spare strength, so the trip moment is paid in strut area. With FDA's
  0.2 s partner lag the aft core thickens up to x1.44 (124 t). A hardwired partner interlock at 0.05 s (FDA: 0.39 GN m on its ship) cuts it to 15 t: adopted, accepted by FDA as a
  drive interface requirement (sent to FDA 2026-12-05).
- **Slosh crosses the first lateral mode near 1.02 G.** The slosh frequency grows with the square root of the acceleration. At the
  doctrine dwell levels (0.5, 1.5, 3, 10 G) ring baffles at 2 % keep the amplification at about 2. But long constant-thrust burns
  speed up as they drain, and both the canon burns (0.53 to 1.45 G) and the First Ignition runaway (0.83 to 1.80 G) pass 1.02 G
  slowly: the attitude control notches the slosh frequency and the draining compartments carry 5 % baffles.

## PROTOTYPE and ESTIMATE choices

Joint efficiency 0.8 (swept 0.6 to 1.0); farm and drive district stiffness factors 12 and 3; baffle damping 2 % (Saturn-era ring baffles
give 1 to 5 %); moment linear in partner lag; Ti-6Al-4V 4,430 kg/m3, 830 MPa; scarf sleeve mass; deck cone angle 45 degrees.

## Run

    python3 lab/studies/fortress-qualification/model.py
    python3 -m unittest discover -s lab/studies/fortress-qualification/tests
