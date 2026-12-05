<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS (FX-S4b): what do cruise, surge and emergency loads demand of the released WSI-1.1 ship, load path by load path, and which structural principle carries them best? |
| Model base | main 01e395b (WSI-1.1, d4fbf6e) |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02, continued 2026-12-05). |
| Review | this note; the chosen principle becomes the Fortress-F research variant (FX-S5) |

# fortress-wsi: notes

Project FORTRESS package FX-S4b (TODO section X). `model.py` reads the released WSI-1.1 configuration (`data/architecture/wsi_1_0*.json`:
the PSA member export with each member's force at the operating thrust, the tank farm, the equipment, the closure criteria) and writes
`results/fortress_wsi.json`. It changes no geometry. **WSI-1.1 stays the production ship.** Everything below that goes beyond it is a
FORTRESS research variant (Track F, PROTOTYPE), never a change to WSI-1.1.

Method. The member forces of a linear static model scale with the acceleration for the same mass distribution, so the export gives
every member's force at any load. The alternatives are sized on the ship's own axial load profile, recovered from the export. Factors
(Fortress Principle: design from the operational load downward; the operational load is the limit load): ultimate 1.4 x limit (the
WSI-1.1 load rule, PSA-D01), proof 1.1 x limit, buckling factor 1.95 on the limit (WSI-D5), dynamic load factor (DLF) from the
structure's first axial mode and the thrust ramp. A 10 G operating requirement is therefore a 14 G ultimate and 19.5 G buckling design,
not a 10 G failure limit. Not a structural proof: no joints, fatigue, thermal stress or new FE run.

## What WSI-1.1 is

- **80 % of the departure mass sits forward of x 100 m**, on the farm's aft skirts 245 m from the thrust ring: the 13 propellant
  vessels (10.5 kt) stand forward of the radiators and the shadow cone, where 3 K helium-3 can be kept. The whole farm load runs through
  the full length of the core. This is the opposite of the earlier Fortress layout (propellant on the thrust frame), and it is there for
  good thermal and shielding reasons.
- **The released structure carries 0.19 G full and 0.51 G empty** (first member to reach its factor; 30 MN against the drive's 21.8 MN).
  It carries its own drive (0.14 to 0.37 G) with margin, and nothing more. Even the FORTRESS cruise of 1.5 G is eight times past it.
- f1 0.105 Hz full to 0.157 Hz empty (PSA). A 20 s ramp gives a DLF of 1.15; a DLF of 1.05 needs a 60 s ramp at this stiffness.

## Results (limit loads; masses include the DLF)

| Regime | A: WSI rails scaled (reshape / thicken) | B: wide stiffened core, QI carbon | C: braced core, UD carbon | D: C with the farm on the thrust frame |
| --- | --- | --- | --- | --- |
| Cruise 1.5 G | 1,858 / 2,097 t (members now 1,727 t) | 252 t, needs 20.5 m radius | **108 t** | 28 t |
| Surge 3 G | 2,072 / 2,836 t | 524 t | **226 t** | 59 t |
| Emergency 10 G | 3,157 / 7,163 t | 1,706 t | **734 t** | 207 t |

Beside the core, at 10 G: tanks +272 t of wall as single 95 m columns, **+68 t with four compartments per vessel**; skirt load 1,034 MN
into the farm deck; equipment mounts +25 t (977 t of machinery at 13.6 times its 0.74 G design envelope); burn stays for the two locked
rings 3 t; radiator blades 30 kN per metre of root in their own plane, and 0.6 % of blade mass in spars per 0.1 G lateral.

**Budget, architecture C with compartmented tanks:** +121 t dry for cruise, +253 t for surge, **+831 t (14 % of dry) for the 10 G
emergency**, which costs 2.3 kt at departure by the rocket equation alone and about 3.2 kt once tanks and radiators grow with it.

## Findings

1. **Do not scale the H-rails.** Resizing the released members for 10 G costs 3.2 to 7.2 kt of structure: the rails are short, thin
   carbon tubes governed by local buckling, and they grow with the load. A different principle is four to ten times lighter.
2. **The old Fortress keel does not transfer.** A wide stiffened shell is strength-light but must be 20 m in radius to stay stable over
   230 m (conservative cantilever bound), which collides with the radiator roots at 6.5 m and the casing. Its radius does not depend
   on the load: cruise would need it too.
3. **The principle that fits WSI-1.1 is a braced compression core:** unidirectional carbon struts (today's material, 1,600 MPa in
   compression) held at short intervals by tension stays and battens, so that each bay is strength-governed and global buckling is
   designed out by bracing, not by radius. It fits inside the present body radius, keeps the farm, radiators and shadow cone where WSI
   put them, and costs 734 t at 10 G (with DLF), 14 % of the dry ship with tanks, mounts and stays. No material Fiction Delta.
4. **Moving the farm aft would save 70 % again** (207 t), which is why the earlier study chose it, but it puts 3 K helium-3 next to the
   1,800 K hot section and inside the plume and shadow geometry. Recorded as the better load path for a future ship, rejected for this one.
5. **Onset is a stiffness requirement.** The DLF falls with ramp time x f1. The braced core raises f1 to about 0.13 Hz; the 0.5 G/s onset
   of The Burn (20 s to 10 G) then costs a DLF of 1.12, which is carried in the masses above. A faster emergency onset needs a stiffer
   ship (f1 0.32 Hz for DLF 1.05 at 20 s) or a jerk-limited ramp; the crew's tolerance is a separate limit (human-acceleration).
6. **Lateral loads stay small.** Blades and rings are cheap under axial load and expensive sideways: the doctrine "point, then push" of
   fortress-manoeuvre holds, with 0.1 G lateral for blades and rings and 0.5 G for the core and equipment.

## Subsystem classification

| Subsystem | Established physics | Today's engineering | Unresolved | Plausible advance | Adopted (Track F, Fortress-F) |
| --- | --- | --- | --- | --- | --- |
| Primary core | beam and shell buckling, inertial loads | UD carbon struts, stayed masts | 230 m braced core joints at 1.5 GN | none needed | braced UD carbon core, 734 t at 10 G |
| Tanks | hydrostatics | composite overwrapped vessels | 95 m cryogenic columns at 10 G | none needed | four compartments per vessel |
| Equipment | bracket sizing | 10 to 25 G unit qualification | 97 t machinery at 14 G ultimate | none needed | mounts +25 t |
| Dynamics | modal response to a ramp | DLF practice | coupled slosh and the farm modes | none needed | DLF in the limit load; ramp >= 20 s |

## Decisions (FORTRESS authority)

- **Fortress-F structure: architecture C** (braced UD carbon compression core inside the WSI body, compartmented farm vessels, burn
  stays on the locked rings, equipment mounts to 10 G limit). Factors: limit = regime x DLF, proof 1.1, ultimate 1.4, buckling 1.95.
- The released WSI-1.1 envelope is recorded as what it is: its own drive, 0.14 to 0.37 G, structure to 0.19 G full. FORTRESS surges and
  emergencies are flown only by the Fortress-F research variant, and the pages say so.

## Unknowns

Joints and nodes of a 1.5 GN braced core; slosh and the farm vessels' own modes at 10 G; the farm deck and skirts at 1 GN; thermal
stress between the 1,800 K hot section and a carbon core; fatigue under repeated surges; a new FE run of the variant (the masses here
are first order). Material values recalled, not re-read.
