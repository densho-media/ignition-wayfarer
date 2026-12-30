# Can the empty bays be opened?

**Yes, all 41, but not exactly as planned.** The bays must be 19 cm shallower, the six bays at the spokes stay two small rooms each, three pairs
of rooms change, and the rings get heavier than expected: 472 t instead of 404 to 407 t. Three owner values must change first or be marked as open.
All numbers are hand checks, not proof of strength.

| | Plan | Checked |
| --- | --- | --- |
| Depth of a bay, forward edge | 1.60 m | **1.41 m** |
| Floor and air of a full bay | 13.4 m², 30.8 m³ | 12.1 m², 27.8 m³ |
| Cabin volume, both rings | 2,220 to 2,345 m³ | 2,154 m³ of rooms; **2,307 m³** with the space above the ceilings and below the floors |
| More cabin gas | about 1 t | 1.13 t |
| Turning mass, both rings | 404 to 407 t before equipment | **472 t** with equipment (436 to 513 t) |
| Load on one spoke at 1.5 g | not given | 579 kN (454 kN today) |

## Frames, hoops and spokes

- **Depth.** The lookout's rule keeps half a metre of fill in front of a bay. At 1.60 m only 0.31 m would be left. At 1.41 m the rule holds.
- **Between two frames: fits.** A full bay is 6.97 m long and cuts no frame and no hoop. The openings the corridor already makes in the frames
  rise from 130 to 166 MPa with the heavier ring; 200 MPa is allowed. The limit is reached at 285 t per ring, and the heavy case has 257 t.
- **At the spokes: no wide opening.** The forward rail of the spoke lands above the middle of the bay and can push with up to 6 MN. The block under
  it must stay. Left and right of it, two rooms of 1.47 m remain, with a pressure door between them.
- **Navigation room.** Its two bays are separated by a frame. They can become one room if that frame gets a 9 cm collar instead of 6 cm. Until a
  detailed calculation confirms this, they stay two rooms joined by the corridor.
- **Roof hatch.** A 1.20 m hatch in the inner hoop is easy to carry (21 MPa with a 10 cm collar).
- **Walls.** Cabin air pushes on one forward wall with 1.5 MN. That needs about 25 kg/m², not the corridor's 15.

## Ring exit

One small room beside the spoke is too short: two people in suits need 1.71 m side by side, the room has 1.47 m. The air lock therefore takes the
first 2.30 m of the neighbouring 75° bay. The roof hatch then sits 4.4 m from the spoke, on the same side of the pressure door. The two suits stand
in the air lock, so nobody in a suit has to walk through the corridor. The two small rooms at 60° hold spare parts and the control post. The gym and
the spin lab keep 4.67 m. An injured person hanging loose does not fit through a 1.20 m hatch (docs/EVA.md); a rescue stays open.

## Mass, and who pays

| Part | Mass |
| --- | --- |
| Rings today, allowance | 330 t |
| Corridors, not yet in the allowance | 40 t |
| Walls, floors and fronts of the new bays | 65 t |
| Equipment: life support, farms, clinic | 48 t, already in the 55 t line that turns today |
| Equipment: power, navigation, computers | 13 t, in the 50 t line that does not turn today |
| Equipment: workshop | 6 t, in the 60 t line that does not turn today |
| Food in the pantries | 5 t of the 10 t line that does not turn today |
| Gym, galley, tables, wash rooms and others | 13 t, no line today |

- The line "habitat pressure structure" has 90 t. Six sector shells (16 t), the corridors and the new bays need 121 t, **31 t more**. The whole
  design margin of the ship is 30 t.
- The corridor's own walls look too light by the same calculation. Sized the same way they need another 21 t. This is not in the 472 t.
- The four pantry rooms hold about 5 t of food at 300 kg/m³. The rest stays in the dry store of the spine.

## Balance

| Finished ring | Off balance | Water to move | Out of |
| --- | --- | --- | --- |
| A | 361,000 kg·m | 8.6 t (up to 10.7 t) | 80 t |
| B | 192,000 kg·m | 4.6 t (up to 6.3 t) | 80 t |

The ship's frame study worked with 15,000 kg·m. So balancing is needed, and there is enough water. In ring A the water moves towards the berths,
where it also protects the sleepers.

- **One tank cannot do it.** The balance bay holds the pumps. Tanks are needed at three places round the ring; the three sectors fit.
- **Do not add the mass step by step.** After step 2 ring A alone would be 711,000 kg·m off balance and turn with 14 % more momentum than ring B;
  after step 3 it is 27 %, and 0.1 % is allowed. The model should carry the finished mass from step 1. A bay that is still closed is a fitted room
  with its front shut.
- **Between the rings** 1.7 t remain. More water in ring A or 0.03 rpm of difference in speed closes that.
- **Everyday life.** Twelve people at one table move the ring by 26,900 kg·m, which needs 570 kg of water; six stay below the limit. Eating from
  one pantry reaches the limit after 50 days.

## Fire and leaks

- Every section keeps two doors. The farthest place is 15 m from one.
- The opened sections hold up to 159 m³ instead of 56 m³. That gives more time: with a hole of 25 mm the oxygen gets low after 9.7 minutes (3.5
  today), with 50 mm after 2.4 minutes. But one lost section also costs 150 kg of gas, so that much must be in store for each ring.
- **Three vital machines in one section are too many.** In the plan, one fire takes power, air and heat from ring A, or heat, air and water from
  ring B. Two swaps leave at most two together, and the other ring always keeps all four.
- Putting out a whole section takes about 200 kg of carbon dioxide, one bay 40 kg. Machine bays should be closed and flooded one at a time, after
  everybody has left.

## Noise at the berths

- With the door shut, a spinning washing machine next door stays 16 dB below the limit for sleep (NC-40). With the door open it is **21 dB above**.
  So the machine must not spin while the berths' door is open or during quiet hours.
- Vibration through the frame is open. As a target, the berths' walls may move at most 2 µm/s at 125 Hz and 0.4 µm/s at 1,000 Hz.
- The quiet cabins at 15° need fronts that stop about 35 dB if anything that loud ever stands in their corridor. No machine belongs in that section.

## Browser

No phone was measured. The numbers come from an emulated phone with software drawing.

| | At 15,000 triangles per bay | At 25,000 |
| --- | --- | --- |
| One bay in memory | 0.44 MB | 0.73 MB |
| One corridor half (up to 5 rooms) | 2.2 MB | 3.6 MB |
| Two corridor halves | 4.4 MB | 7.3 MB |
| All bays in the download, at most | 7.9 MB | 13.2 MB |
| Room left in the download | 22.8 MB | 22.8 MB |

- **Load two corridor halves at most, up to ten rooms:** the one the visitor is in and the one behind the next door. That stays inside the 10 MB
  reserve. One half takes about 0.9 s, so it must start before the door is touched.
- **The 3D view of the ship is the tight place.** It has 1.33 MB left. All bays fit there only with about 7,000 triangles each. It needs a simpler
  form of the rooms than the walk.
- The lists of visible parts become wrong with every step and must be drawn again (about 4 hours) or removed.

## Corridor fittings (#350)

In the first corridor of ring A, 42 of 52 m of forward wall and handrail go when step 3 is done. All 78 plates that are needed find a place, but
two door controls and four of six fire points move to the aft wall. The second set shrinks from 91 to 52 plates, and all fittings from 1,180 to 906.
The new fronts need their own handrail.

## Corrected bay table

Changes against the plan are bold. Every full bay is 6.97 m long and ends at 1.41 m. Mass is walls, floor, front and equipment.

| Place | Ring A | Step | Mass | Ring B | Step | Mass |
| --- | --- | --- | --- | --- | --- | --- |
| 0° | Berths | built | | Berths | built | |
| 15° | Quiet cabins | 3 | 2.7 t | Robocrat dock | 4 | 2.7 t |
| 30° | Lookout | built | | Signal room | 4 | 2.7 t |
| 45° | Atlas | 3 | 2.7 t | Ship brain | 4 | 5.0 t |
| 60° before the spoke, 1.47 m | **Exit stores** | 1 | 0.9 t | **Exit stores** | 4 | 0.9 t |
| 60° after the spoke, 1.47 m | **Exit control post** | 1 | 0.9 t | **Exit control post** | 4 | 0.9 t |
| 75°, first 2.30 m | **Ring exit A** | 1 | 2.3 t | **Ring exit B** | 4 | 2.3 t |
| 75°, other 4.67 m | **Gym, shorter** | 3 | 1.9 t | **Spin lab, shorter** | 4 | 1.9 t |
| 90° | Clinic | 3 | 2.7 t | Navigation room, chart | 1 | 2.7 t |
| 105° | **Power bay** | 2 | 5.0 t | Navigation room, watch | 1 | 2.7 t |
| 120° | Workshop, medical, operations | built | | Workshop, medical, operations | built | |
| 135° | **Balance bay** | 2 | 5.0 t | Fabrication bay | 4 | 5.0 t |
| 150° | Air bay | 1 | 5.0 t | Lattice lab | 4 | 2.7 t |
| 165° | Heat bay | 2 | 5.0 t | Drone dock | 4 | 2.7 t |
| 180°, two rooms of 1.47 m | **Safety kit in each** | 2 | 1.8 t | **Safety kit in each** | 4 | 1.8 t |
| 195° | Water bay | 2 | 5.0 t | Heat bay | 4 | 5.0 t |
| 210° | Waste bay | 2 | 5.0 t | Air bay | 4 | 5.0 t |
| 225° | Culture bay | 3 | 5.0 t | **Culture bay** | 4 | 5.0 t |
| 240° | Garden and mess | built | | Garden and mess | built | |
| 255° | Leaf and fruit farm | 3 | 3.6 t | Leaf and fruit farm | 4 | 3.6 t |
| 270° | Staple farm | 3 | 3.6 t | **Water bay** | 4 | 5.0 t |
| 285° | Mushroom bay | 3 | 5.0 t | Power bay | 4 | 5.0 t |
| 300°, two rooms of 1.47 m | **Pantry in each** | 3 | 3.6 t | **Pantry in each** | 4 | 3.6 t |
| 315° | Galley | 3 | 2.7 t | Burn deck | 4 | 2.7 t |
| 330° | Long table | 3 | 2.7 t | Balance bay | 4 | 5.0 t |
| 345° | Wash and laundry | 3 | 2.7 t | Wash and laundry | 4 | 2.7 t |

## Go or no-go

| Step | Answer | Conditions |
| --- | --- | --- |
| The plan as written | **No** | too deep, wide rooms at the spokes, too little mass counted |
| 1: air bay, ring exit A, navigation room | **Go** | depth 1.41 m, spoke blocks untouched, exit in the 75° bay, finished mass in the model from the start, fire and door plates moved, simple rooms in the ship's 3D view |
| 2: water, waste, heat, power, safety, balance | **Go** | power and balance bay change places, three balance tanks, each machine bay closes and floods alone |
| 3: food, living, clinic, gym, Atlas | **Go** | laundry locked while the berths' door is open, quiet fronts for the cabins, only 5 t of food in the rings, second set of corridor plates given up |
| 4: ring B | **Go** | water and culture bay change places, rings matched by 1.7 t of water or by speed |

Go means: it may be built as a PROTOTYPE. It is not proof of strength. The ring still has no detailed calculation (OD-016).

## Values the owner has to decide

| | Value today | Proposal |
| --- | --- | --- |
| O1 | Cabin volume of the habitat 400 to 460 m³ (corridors already bring it to 1,111 m³) | 2,310 m³ gross; 2,150 m³ without the space behind ceilings and floors |
| O2 | Pressurized rooms only in the three sectors of a ring | also in the 18 bays between the frames and in the small rooms beside the spokes |
| O3 | Turning mass 330 t | 472 t, range 436 to 513 t. New budget lines: habitat pressure structure 121 t instead of 90 t; 24 t of power, workshop and food equipment turns with the rings; 13 t for living rooms |
| O4 | Ring exit at 60° | air lock at the start of the 75° bay, controls and spare parts at 60° |

From O3 follow 236 t and 72 MN·m·s for each ring, 3.5 MN along the ship at 1.5 g, and 579 kN on each spoke. Hub, locks and bearings must be checked
against these. Until the owner decides, the pieces may show the new values only as PROTOTYPE beside the present ones.

## Still open

Detailed strength and vibration of the ring, the corridor walls (21 t), how vibration reaches the berths, radiation in a bay behind half a metre of
fill, rescue of an injured person through the ring exit, and every number on a real phone (#144).
