<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS: what does a Wayfarer built for 10 G cost, load path by load path, and which layout carries it? |
| Model base | main d6357e9 |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). |
| Review | this note; the chosen layout becomes the variant `lab/variants/fortress` (FX-S5) |

**Which ship.** This study uses an earlier ship: the ship before WSI-1.1, 289.5 m long and 4,426 t at departure (1,629 t at the end of the mission). Its results stay as they are. Today's ship is 355.99 m long and departs at 16,356 t (`docs/MODEL.md`, "First Ignition operating point").

# fortress-architecture: notes

Project FORTRESS package FX-S2 (TODO section X). A study: `model.py` sizes each load path to first order as a function of the
design acceleration and writes `results/architecture.json`. It changes no geometry and proves no strength: no dynamics, joints,
fatigue or thermal stress. Materials are today's (carbon fibre, titanium, aluminium-lithium) with a safety factor of 1.5; their
handbook values are recalled, not re-read (same caveat as FX-H2).

## Science Baseline

10 G is ordinary for compact hardware and unknown for large structure. Satellites are built for 5 to 6 G quasi-static launch
loads, equipment brackets for 10 to 25 G, crewed capsules for 8 to 15 G abort and ballistic entry cases. Nothing 290 m long,
with 30 m rings and 180 m radiator blades, has been built for any acceleration. The question is therefore the large items.

## Results at 10 G (pre-WSI research ship: 4,300 t at departure, 1,100 t dry, 289.5 m)

Sized before WSI-1.1 (16,356 t, 5,815 t dry, 356 m) became the approved ship; the rerun on WSI-1.1 is FX-S4b in TODO X.

| Load path | Light way | Heavy way | What decides |
| --- | --- | --- | --- |
| Spine, dry ship carried over 250 m | 53 t stiffened carbon compression, 12 t in tension | 446 t thin monocoque shell (buckling) | stiffening, and where the mass sits |
| Spine if the whole departure mass were spread along the ship | 241 t | 1,023 t | propellant must sit on the thrust frame |
| Global stability of a strength-sized spine | radius at least 4.1 % of its length (10.3 m for 250 m) | | length; independent of the load |
| Two locked rings (330 t each, 30 m radius) | 3.4 t of burn stays from rim to spine | 205 t if the spokes carry it in bending | tension stays instead of bending |
| Tanks, 40 m column along the thrust | 1.2 % of the propellant mass | 2.3 % | column height; independent of the propellant density |
| Radiator blades, thrust in their plane | 30 kN per metre of root line | | harmless: the blades already run along the thrust |
| Radiator blades, lateral load | 0.5 % of blade mass in spars per 0.1 G | 14 % at 3 G | lateral loads must stay small |
| **Sum** | **about 95 t, 9 % of the dry ship** | **about 725 t, 66 %** | |

Each added dry tonne costs 2.7 t at departure by the rocket equation alone (four burns at 0.016 c), and about 3.9 t once tanks and
radiators grow with it (WSI Phase I).

## Findings

1. **A 10 G ship is affordable if it is designed as one, and ruinous if 10 G is added to the present ship.** The same loads cost
   9 % or 66 % of the dry mass depending on layout. The difference is layout, not material: no Fiction Delta is needed for the
   primary structure at 10 G.
2. **Mass on the thrust frame.** Three quarters of the departure mass is propellant. Standing on the thrust structure it loads
   only its own tank walls; spread along the ship it would quadruple the spine.
3. **Tension wherever possible.** A tension path is sized by strength alone and is 4 to 40 times lighter than the same path in
   compression or bending. The locked rings are the clearest case: 3.4 t of stays replace 205 t of spoke bending.
4. **Short and wide.** A strength-sized compression spine is globally stable only if its radius is about 4 % of its length. The
   present 289.5 m ship needs a 10 m radius load-carrying shell or truss, or three outboard keels at that radius. Every metre
   of length removed pays twice.
5. **Thrust is harmless to axial blades; turning is not.** The radiator blades already lie along the thrust. Lateral
   acceleration is their limit, so high-G manoeuvres are flown by pointing the ship first and then pushing along the axis.
   This fixes the manoeuvre doctrine for FX-S4: lateral load cases stay near 0.1 G, axial ones go to 10 G.
6. **The puller layout is rejected.** Hanging the ship behind a forward engine would put the whole spine in tension (12 t), but
   the exhaust and the neutron source would then face the ship, against the shadow-shield logic of the approved model. The
   gain over a stiffened compression spine (41 t) is not worth it.

## Decisions (FORTRESS authority)

- **Layout: Fortress keel.** Engine aft (as approved); propellant on the thrust frame; a wide, stiffened compression core no
  longer than needed; everything outboard of it (rings, blades, equipment, couches) hung in tension from forward attachment
  points. Proof load 10 G axial, 0.5 G lateral for the core and equipment, 0.1 G lateral for blades and rings.
- **Burn stays** are added to the ring concept: six tension stays per ring from rim to spine, engaged when the rings are
  stopped and locked. At 10 G each stay puts 5.4 MN of compression into its spoke and the ring hands 32 MN to the core at the forward anchor.
- **Couches** stay aligned with the thrust and close to the core (REQ-S1); crew mass is negligible, their mounting is equipment
  class (10 to 25 G, baseline practice).
- Carried to FX-S3: the structure can take 10 G for about a tenth of the dry mass; the drive and radiators cannot deliver it.

## Unknowns

Dynamic response and thrust ramp (a 10 G step doubles the static load); joints and the ring bearings under stay load; slosh
and feed at 10 G; thermal stress in a 1,800 K blade root under shear; the real blade areal mass (10 kg/m2 assumed); the mass
distribution of the dry ship (spread evenly here); fatigue under repeated surges.
