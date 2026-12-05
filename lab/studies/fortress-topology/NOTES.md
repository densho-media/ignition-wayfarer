# Fortress-F topology: can the 831 t come down without adding mass? (FX-S6)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Study | ACTIVE | Which topology, load-application and envelope levers lower the braced core of Fortress-F, and does the chosen core verify (bays, nodes, onset, lateral, slosh)? | main c1a7672 (fortress-wsi on WSI-1.1) | none blocking |

**Function.** The core of `fortress-wsi` (architecture C, 734 t of the 831 t) is rho / sigma x a x DLF x the integral of the forward
mass along the 245 m compression path x (1 + brace share). Only four factors are open without new material: the brace share (which
members already exist), the dynamic factor (how the load is applied), the load (which mass gets the full acceleration) and the path
(where the mass sits). Same rule set as fortress-wsi: ultimate 1.4, buckling 1.95, UD carbon 1,600 MPa with a 0.85 knock-down.

## Levers (core mass at 10 G, `results/topology.json`)

| Lever | Core | Saves | How |
| --- | --- | --- | --- |
| C, as sized | 734 t | | fortress-wsi |
| T1 rails as battens | 670 t | 64 t | the WSI H-rails run the core's length at its radius; tied at each bay they replace most new battens (brace share 0.15 to 0.05, ESTIMATE) |
| T2 jerk-limited onset | 667 t | 67 t | a smoothstep ramp over the same 20 s gives a peak response of 1.02 instead of 1.12 at f1 0.13 Hz |
| **T1 + T2 (chosen)** | **609 t** | **125 t** | no change to the operating envelope |
| T3 force envelope | 519 t | 215 t | sized for a force: full 10 G from 60 % propellant down, 7.4 G at departure |
| T1 + T2 + T3 | 430 t | 304 t | with the departure emergency limited to 7.4 G |
| D farm on the thrust frame | 201 t | 533 t | bound only: rejected for this ship (3 K helium-3 beside the hot section) |

**Result.** Fortress-F's addition falls from 831 t to **705 t** by topology and onset shaping alone (-15 %), with the envelope
unchanged. A further 90 t needs an operating decision (T3: a departure emergency of 7.4 G). The farm's place, chosen for thermal and
shielding reasons, is what keeps the core heavy: moving it would save 70 %, and is the better load path for a future ship.
Note for the Fiji Drive study: its 831 t already takes an integration credit for the rails on its 1.2-scaled ship; T2 is new there.

## Verification of the chosen core

- **Struts and bays.** Six UD carbon struts, 266 MN limit each at the root, 0.6 m tubes with a 73 mm wall, 1,360 MPa at ultimate;
  local buckling 3,590 MPa (thin-tube with a 0.3 knock-down) clears. Euler at the buckling factor gives bays of 12.4 m: 20 bays,
  120 nodes along the path, each batten carrying 6.6 MN (2.5 % stability rule). Nodes are titanium fittings (PSA practice).
- **Onset.** 20 s linear ramp: 1.12; jerk-limited: 1.02. The drive must follow a shaped ramp (Fiji Drive R8 interface).
- **Lateral.** Turns at 0.1 G at the ends (fortress-manoeuvre doctrine); blades and rings sized there, the core for 0.5 G.
- **Slosh.** Four compartments per vessel (23.8 m head, 6.45 m radius): the first slosh mode is 0.19 Hz at 0.5 G, 0.33 at 1.5 G,
  0.46 at 3 G and 0.84 at 10 G, always at least 1.45 times the core's 0.13 Hz; about 12 % of each compartment's liquid takes part.
  Baffles are still needed for the 0.5 G case nearest the core mode.

Not a structural proof: no FE run, no joint stiffness in the global mode, no fatigue spectrum, no thermal stress.

    python3 lab/studies/fortress-topology/model.py
    python3 -m unittest discover -s lab/studies/fortress-topology/tests
