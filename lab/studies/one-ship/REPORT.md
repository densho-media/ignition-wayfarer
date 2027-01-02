# The numbers of the one ship

**The ledger closes: 19,121 t at departure, 8,786 t with empty tanks. Four equal burns reach 0.0153 c, not 0.016 c.** The ship pushes twice as
hard as the one in the game, so planet flights get about a quarter shorter, but its blades run at 2,227 K and a failed blade leaves 22 seconds
instead of 76. One surprise needed a decision (O1, taken): the faster exhaust leaves no room for the hydrogen that a third of the tanks hold today.

| | Game and website today | Planned (`FICTIONAL_PRODUCTION`) | **One ship** | Range |
| --- | --- | --- | --- | --- |
| Departure | 16,356 t | 18,811 t | **19,121 t** | 19,002 to 19,283 t |
| After the last burn | 6,022 t | 8,476 t | **8,786 t** | 8,667 to 8,948 t |
| Push | 21.8 MN | 46.1 MN | **46.1 MN** | kept |
| Push felt, first to last burn | 0.14 to 0.37 g | 0.25 to 0.56 g | **0.246 to 0.535 g** | |
| Four equal burns | 0.0160 c | 0.0157 c | **0.0153 c** | 0.0151 to 0.0155 c |
| Burns, days | 36.9, 28.7, 22.4, 17.4 | | **20.0, 16.5, 13.6, 11.2** | |
| With the 260 t emergency reserve kept | | | **0.0147 c** | |
| Hot blades | 1,800 K | 2,227 K | **2,227 K** | limit 2,400 K, assumed |

The program expected 0.0155 c from heavier rings alone. The collars, which are drawn solid, and the protection parts take the rest.

## The ledger

Every row with its source, class and range is in [TABLES.md](TABLES.md). In short:

- **Added:** rings 473 t instead of 330 t; outer frame with the whole ship structure 2,895 t (joints, sleeves and R3 included); tank collars
  135 t; the other protection parts, helm room and suit room 67 t.
- **Taken out because counted twice:** the 1,062 t structure reserve, 1,792 t of older frame, joints and hardening, the corridors and ring rows
  (370 t), the 250 t drive lump, 24 t of equipment that stands in the ring rooms, and the 14 t engine cradle.
- **Checked:** the parts with a position add up to the ledger within 0.3 t (helium-3 pumps that have no body).
- **Main uncertainty:** the rings (436 to 513 t) and the collars. Solid collars weigh 135 t, the earlier hollow form 75 t.

## Fuel: the surprise

An exhaust of 23,623 km/s is exactly what helium-3 and deuterium give with nothing mixed in. Today's 3,663 t of hydrogen would slow it.

| Choice | Exhaust | Four burns |
| --- | --- | --- |
| Only fuel: 6,321 t helium-3, 4,221 t deuterium, no hydrogen | 23,623 km/s | **0.0153 c** |
| The same, with the hydrogen curtain of the engine, 95 % of it caught and used again | 23,468 km/s | 0.0152 c |
| The same, curtain hydrogen lost | 20,304 km/s | 0.0132 c |
| Today's tank filling | 19,201 km/s | 0.0125 c |

The curtain protects the engine with 0.51 kg of hydrogen per second, a quarter of the whole flow. The technology register and the exhaust speed
therefore contradict each other today. Keeping the 138 t of hydrogen that the second line needs takes one inner tank; helium-3 then lacks 58 t
of room, 1 % of its load.

The tanks are large enough for the new mix. Helium-3 in ten tanks and deuterium in three (O4, I3, I4) balances without any side moment.
At least four more tanks then need helium-3 insulation at 3 K: about 8 t, coolers open.

**Loading today's mix.** Helium-3 alone pulls 476 t·m to one side and hydrogen alone 449 t·m. Loaded against each other they cancel, as long as
all tanks empty in step. So the known gap is a rule for loading, not a fault in the tanks.

## Steering, rings and heat

| | Game or plan today | One ship |
| --- | --- | --- |
| Centre of mass, full to empty | X 85 to 21 m | X 56 to -19 m |
| Side offset, full to empty | 45 to 32 mm | 33 to 72 mm (estimate) |
| Difference between engines to hold course | 1.7 to 1.2 % | 1.3 to 2.8 % (5 % allowed) |
| Half turn on the small jets | 110 to 83 min | 156 to 116 min |
| Load on a spoke at 1.5 g | 454 kN | 577 and 582 kN |
| One lock pin at 1.5 g | not stated | 1.16 MN, 19 MPa |
| Starting the rings, torque | 28 kN·m | 40 kN·m |
| Water to balance ring A and ring B | none | 8.6 and 4.6 t, from ring water |
| Heat left in the ship | 10.5 GW | 27.2 GW |
| Brightness of the blades to the eye | 1 | about 16 |

Spokes, hub and locks are hand checks on the load, not proof of strength.

## What visitors will see change

Selected; the complete list with the file behind each number is in [TABLES.md](TABLES.md).

| | Today | One ship |
| --- | --- | --- |
| Mars | 4.9 days | 3.6 days |
| Jupiter | 16.4 days | 12.3 days |
| Pluto | 47.6 days | 35.4 days |
| Oort cloud | 1,204 days | 1,186 days |
| Venus on day 0 | opens in 6 days | opens in 12 days |
| First burn to 0.016 c | 36.9 days | 20.8 days |
| A blade stops: time to 100 K above normal | 76 s | 22 s (51 s to 2,400 K) |
| Oort cloud at 0.016 c: way home | 0.0160 c, 6.1 years | 0.0146 c, 6.3 years |
| Blades | 1,800 K, orange | 2,227 K, yellow-white |

The game's own voyage check was run with the new ship: all eleven parts pass, and every planet keeps a way home. The cooling and exercise checks
need the built ship and were not run. The blade times assume today's 565 t of lithium; a vapour loop holds less, so they are upper limits.

## What no longer works

1. **0.016 c with a full return.** Show 0.0153 c as what the ship does and 0.016 c as the target.
2. **"Out and home at 0.016 c"** in the way home exercise, and texts built on it.
3. **Hydrogen** as third propellant: tank names and signs, the fuel pages, pipe sizes, the emergency and surge supply, and the balance check B02,
   which looks at each propellant alone.
4. **Hard burns at 1.5, 3 and 10 g.** The reserve that held their braced core now holds the outer frame, which is sized for 46.1 MN.
5. **The cooling lesson.** With one blade out the other two settle at 2,464 K, above the 2,400 K limit: full power is no longer possible on two
   blades. The steps and their times must be set again.
6. **Push derived from exhaust speed.** `operating_point.power_cap_N` has its own formula and does not give 46.1 MN; push must be read from the record.
7. **Pinned numbers** in `test_operating_point`, `test_stale_operating_point`, `test_mass_model`, `test_owner_targets`, `test_voyage_scenario`,
   `test_flight_exercises`, `test_flight_scenario`, `test_fiji_crown`, `test_habitat_ring`, `test_mentor_lessons`, `test_shared_json`, `test_spec`;
   DEV-01 to 03, 06, 07, 09, 10 and 12 in `deviations.toml`; MODEL.md, FUEL_SYSTEM.md, BASELINE.md and TODO.

Research pages (Fortress, Fiji, the mission replay at 21.77 MN) keep their numbers and need a label where they stand beside the one ship.

## Only for comparison: keeping the speed

| | More propellant | More tank | Tanks longer by |
| --- | --- | --- | --- |
| 0.0157 c | 454 t | 63 t | 4.1 m |
| 0.016 c | 815 t | 113 t | 7.4 m |

## Recommendation, and what stays open

Recommended: take 19,121 t, 46.1 MN and 23,623 km/s as the one ship, show 0.0153 c, and keep tanks and length. The owner chooses:

- **O1, hydrogen. Decided 2027-01-02: only helium-3 and deuterium.** "Curtain hydrogen is caught and used again" becomes a named assumption
  (0.0152 to 0.0153 c). Today's filling would have given 0.0125 c.
- **O2, collars.** Draw the walls hollow and save up to 60 t (recommended, later), or keep them solid.
- **O3, hard burns.** Mark 1.5, 3 and 10 g as not verified (recommended), or plan a braced core and its mass.
- **O4, blade limit.** Use 2,400 K as the limit in the cooling lesson (recommended), or keep "100 K above normal" and 22 seconds.

Open: R3 fittings could add 82 t; pressure walls of the rings are inside the rings' range; the vapour loop's 493 t is a scaling rule; the
side offset scales the new frame onto the old structure's places; dust gun stores, robot entries, drone stations and coatings have no mass yet
(below 5 t together); coolers for more helium-3 tanks.
