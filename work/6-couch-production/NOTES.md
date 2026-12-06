# Issue #6: the acceleration couch in production geometry

**Function.** Replace the whitebox burn couch in every `burn_couch` block of the ring sectors with the FX-C1 acceleration couch of
`lab/studies/acceleration-couch`, shaped round a real occupant, and show that it works with the berth and the CIRC-001 passage.

**Fixed constraints.** The CIRC-001 through-passage (x -1.15 to -0.40 m, 0.75 m), the 0.30 m couch free strip, the route
keep-outs, pressure boundaries and every other interface stay. The ceiling at 2.9 m.

**Finding that shaped the form (owner 2026-12-05 18:44Z review, Codex mannequin finding).** The study couch was drawn for a body
of about 2.3 m: its head cradle sat 0.2 to 0.3 m too far headward and its legs 45 degrees up. The standing mannequin went through
the folded arch, the bolsters and the seat.

**Decisions (PROTOTYPE).**
- Body from Drillis and Contini proportions (ESTIMATE), statures 1.55 to 1.95 m, design 1.75 m.
- Head cradle adjusts 0.16 m along the back; in burn the couch slides headward on its yoke by 0.06 to 0.29 m so the feet stay
  0.02 m off the deck.
- Burn pose: thighs 20 degrees, shins level, feet on a 45 degree plate (legs near heart level). Coast: legrest flat as the lower
  backrest, seat pan flat.
- Blocks widened from 0.70 to 0.74 m: console gap 0.56 m fits a pressurized IVA suit (hip breadth P95 0.43 + 0.12 m).
- The display arch has no stowed pose that clears a standing occupant (every rotation and telescoping searched); it clips on for
  burns and lives in the locker in coast.
- Ear sensors recessed into the bolsters; standing figure stands 0.03 m off the gel.

**Verification** (`python3 src/wayfarer/acceleration_couch.py`, all six blocks): coast inside the block; standing figure clears
every part by at least 8 mm; deployed reach 0.287 m leaves 0.463 m of passage (sidestep 0.40 passes, litter 0.55 and walk 0.60
fail while deployed); aft floor strip 1.02 m; head-end access 0.741 m; 0.73 m over the chest; suits all pass.

**Operating rules (PROTOTYPE).** Arm couches on burn warning, close sector doors, no sector transit during the warning. Up to 1.5 g
unstrapped crew walk the aft floor strip and the crew tubes; above 1.5 g everyone couched; above 1.9 g no whole-arm reach. Empty
couches stay stowed. Patients are treated in their couch; litter evacuation under thrust is not verified (canon stretcher geometry
OPEN).

**Casualty access refinement (issue #6, resume of 2026-12-06).** The open decision was the 0.46 m of passage left by a deployed couch.
Finding: the passage band is a walking floor only in spin. Under thrust the floor is the aft wall and the 1.02 x 2.9 m strip between the
couches, which the deployed couches stand beside, not over; in 0 g the band is a float route. So the fix is sequencing, not geometry:
- Poses stowed / recline (arch off) / burn; release to stowed 6 s from recline, 16 s from burn (`RELEASE_S`, judgment), on the damped
  drive or an attendant's foot-end lever, never against gravity.
- Couches deploy only after the ring-stop lock; spin-up waits until no nonambulant casualty is in a couch (it would stand at 0.5 g);
  recovering crew stay reclined (0.51 m, sidestep) and can be stowed in 6 s.
- Casualties move in 0 g (drive off, rings locked): stowing the couches on the way gives 0.60 m or more, the litter takes the door and
  the D02 corridor. Hatch-tube-trunk casualty chain stays ACCESS-005 OPEN.
- Under thrust (to 1.5 g) crew use the strip (walking, litter, suited 0.70 m pass) and reach the Q47 hatch step along couch 2's head end:
  climber clearance 0.48 m (suited 0.42), approach 0.73 m up to 1.80 m occupants, 0.70 at 1.85, 0.60 at 1.95. Seating rule: the
  hatch-side couch takes occupants up to 1.85 m. No geometry change, so no new baseline.
- Bounded: loaded litter under thrust (stretcher geometry OPEN); thrust-reduction trigger and hold time (owner HOLD); hygiene
  compartment unreachable aft-down (floor 2.3 m up), a floor-level provision for multi-day burns is a follow-up outside this issue.
