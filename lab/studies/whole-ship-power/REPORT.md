# How much power the whole ship needs

**The ship needs 4.3 MW while it coasts, and 5.7 MW if the loads nobody has settled yet are counted too. Rate it at 7 MW. The three small
fission plants that are already drawn in the ship can give that with one of them resting.** The new rooms hardly matter: 18 kW. Colder tanks
for more helium-3 add 240 kW. The battery runs the whole ship for 27 minutes, or keeps the crew alive for three and a half days.

Two things do not fit. The store that starts the main engine has no weight in any list, and it may be very heavy. And the restart reserve
does not fit in the battery unless the tank coolers rest.

Every value is PROTOTYPE. Ranges are low to high.

## What the ship needs

| State | Load model today | **With rooms and colder tanks** | Range |
| --- | --- | --- | --- |
| Coasting, dust field on | 3.99 MW | **4.26 MW** | 2.7 to 6.7 |
| The same, with the open loads | not counted | **5.67 MW** | 3.3 to 9.3 |
| Docked | 1.34 MW | **1.60 MW** | 1.2 to 2.9 |
| Repair with the 5 MW tools | 9.26 MW | **9.53 MW** | 5.3 to 12.2 |
| Active dust defence | 25.0 MW | **25.3 MW** | 16.7 to 35.3 |
| Hard burn with heat pumps and active defence | 108.8 MW | **109.0 MW** | 62 to 160 |
| Crew alive, nothing else | 17.9 kW | **22.2 kW** | 10 to 51 |

These are figures at the generator, with 5 % lost on the way. The issue's 3.8, 24 and 104 MW are the same loads before that loss.

- **New ring rooms, 11.5 kW** (4 to 28), and 2.3 kW more for the heat pumps that carry their heat away. Spine rooms: 3.7 kW (1.3 to 9.5).
- **Not added, because the model already has them:** farm lamps (13 kW on average, 22 kW when all are lit, inside the 40 kW garden line),
  water and waste machines, galley, metal printer, ship brain, clinic.
- **Colder tanks, 240 kW** (190 to 360). With only helium-3 and deuterium aboard, ten tanks hold helium-3 instead of six.
- **Open loads, 1.35 MW:** services of the dust field (they may already be inside its 2.5 MW) and keeping the engine's magnets cold.

Two loads make up most of the 4 MW: the dust field (2.5 MW) and the tank coolers (1.2 MW).

## One rating: 7 MW

Three units of 3.5 MW are drawn. Two run, one rests. That covers coasting with every open load at its middle value, with 1.3 MW to spare. At
the high end 2.3 MW would be missing: then the third unit runs too and the coolers rest.

- **All three together do not give 10.5 MW.** Their radiators let go of 46 MW of heat, enough for 8.5 MW of power. In a burn, heat from the hot
  blades leaks in and 7.7 MW remain.
- **One unit left, 3.5 MW:** comfort off and the coolers resting brings the ship to 2.9 MW. Before the tanks warm up, the dust field must make room
  for the coolers.
- **Repair tools:** 9.5 MW is too much. With the dust field off it is 6.9 MW and just fits.
- **Active dust defence** needs 18 MW more than the rating. Over a day it can run 13 % of the time if a store fills the gap. The drawn buffer
  lasts about ten seconds.
- **Hard burn:** the engine itself must give 102 MW; the technology register plans 100 MW. Without active defence it fits. Pumping the hot
  cooling loop (10 to 100 MW) is still in no total.

## What makes the power while the engine is off

| | **Three fission plants (drawn)** | Three small fusion plants | Main engine kept burning low |
| --- | --- | --- | --- |
| Weight | **370 t, already in the ship's list** | 376 t (119 to 1,030) | nothing extra |
| Heat to get rid of at 7 MW | **38 MW at 896 K** | 10.5 MW at 900 K (6 to 16) | at least 250 MW |
| Where the heat goes | **own strip on the blades, 9.4 m long, already drawn** | the same strip, a third of it | the hot blades |
| What speaks against it | poor efficiency (15 %), shield, nuclear fuel | nobody has built one; cannot start itself | the ship never coasts |
| | **Recommended** | keep as a later step | rejected |

- **Fission** works without the main engine, restarts from its own battery packs and costs no new weight. It needs one advance that the register
  has approved: turbines at 1,500 K.
- **Fusion** would save heat, not weight.
- **The main engine** would have to keep its cooling metal liquid. That takes about 1 % of full power, pushes the ship with 420 kN all the
  time and burns 1.5 t of fuel a day. It could never be repaired in flight.
- A battery alone would weigh 47,000 t for one year.

## What is switched off first

| Step | Switched off | Ship then needs | What it costs |
| --- | --- | --- | --- |
| 0 | nothing | 4.26 MW | |
| 1 | garden, workshop, comfort, laundry | 4.18 MW | comfort; after days the harvest |
| 2 | tank coolers | 2.90 MW | nothing for 58 to 77 hours, then the helium-3 tanks vent |
| 3 | dust field | 0.27 MW | front layer and Bow Shield stay, they need no power |
| 4 | watch ahead, loop pumps, water and oxygen making, ring drive | 22 kW | the ship is blind and only keeps its crew alive |

Air, heat, computers, radio and medical care are never on the list. Step 1 frees little, but it comes first because it harms nobody. The coolers
go before the dust field because sealed tanks wait and a grain does not.

## How long the stores last

The time if one store had to carry the whole state alone. Battery: all 2 MWh, range in brackets.

| State | Battery, 2 MWh | Ring packs in the game, 2 x 8 kWh | Ring stores planned, 2 x 138 kWh | Refuge, 72 kWh |
| --- | --- | --- | --- | --- |
| Everything on | **27 min** (17 to 41) | 14 s | 3 min | 52 s |
| Step 1 | 27 min (18 to 42) | 14 s | 3 min | 53 s |
| Step 2 | 39 min (25 to 67) | 20 s | 5 min | 76 s |
| Step 3 | **7 h** (2.7 to 11) | 4 min | 52 min | 14 min |
| Step 4, crew alive | **86 h** (37 to 183) | 43 min | 11 h | 2.8 h |
| Docked | 71 min (39 to 99) | 36 s | 9 min | 2 min |
| Active defence | 4.5 min (3 to 7) | 2 s | 33 s | 9 s |
| Hard burn without the engine's power | 63 s (43 to 110) | less than 1 s | 8 s | 2 s |

The small stores are not made for the whole ship. For what they are made for:

| Store | Carries | Lasts |
| --- | --- | --- |
| Ring pack in the game, 8 kWh | every survival machine of one ring, 1.9 kW | **4.2 h** |
| Ring store planned, 138 kWh | air, lights, medical care and radio of one ring, 1.6 kW | **72 h** |
| Refuge, 72 kWh | air, lights, radio and heat for twelve, 0.85 kW | **72 h** |

If the spine must be heated with electricity too (10.7 kW), the battery keeps the crew alive for 58 hours instead of 86.

## What a restart needs

1. **Wake a fission unit:** about 250 kWh for half an hour. Each unit has its own 500 kWh pack, so the main battery may be empty.
2. **Hold the ship's services for an hour and fill the pulse bank:** 770 kWh from the battery, if the tank coolers rest. The model's rule keeps them
   running and needs 2,470 kWh, more than the battery holds.
3. **Fill the start store of the engine.** The field of one engine takes 136 MWh, all four 270 batteries' worth. It comes from a store of
   197 MWh per engine that must be full before the engine goes dark.
   - Normally full: the field flows back after each burn. Topping up all four takes 45 hours.
   - If empty: 36 hours for one engine, 3 days for the two that are lit first.
4. **Warm the engine's inner lattice and thaw the cooling metal.** Energy for today's four engines is open.

So the crew survives a dark ship, but it cannot restart the engine from the battery. It needs the fission plants or full start stores.

## Values for the owner

| Value | Proposal |
| --- | --- |
| `power.rating` | 7.0 MW continuous for the ship, engine off or on; three units of 3.5 MW, two running; 8.5 MW for short times while coasting. The burn supply is separate, 102 MW |
| `power.hotel_source` | The three fission plants. Not the main engine |
| `power.storage.survival_reserve` | Three stores, 348 kWh together (138 in each ring, 72 in the refuge), 72 hours, 2.2 t |
| `power.degraded_modes`, loads only | the four steps above |
| Battery during a restart | coolers rest; 770 kWh held back, 1,230 kWh free (16 minutes with everything on) |

## Recommendation, and what stays open

Recommended: take the values above. The owner chooses:

- **O1, rating.** 7 MW with one unit resting (recommended), or 8.5 MW with all three running and no spare.
- **O2, coolers in an emergency.** They rest first, for at most 58 hours (recommended), or the dust field goes first.
- **O3, ring stores.** 138 kWh per ring as the separation study planned (recommended), or the 8 kWh that the game uses today.
- **O4, engine start store.** Give it a real weight. The engine hub weighs 37 t in all and books 4 t for charging, but no store. Built like the main
  battery, the four stores would weigh 986 t. The register needs a new entry, or the engine a smaller field.

Open:

- **Heat of the coolers.** 240 kW more must leave through the coldest strip of the blades. It has 350 kW to spare, but only 90 kW with one of its
  two loops lost.
- **After a burn** the hot loop keeps circulating. Its pumps (about 12 MW at first) are in no total; the drawn shutdown store lasts 30 seconds.
- **Battery output.** An older study gave the battery 2 MW. Carrying everything takes 4.3 MW, so step 2 alone is not enough; step 3 is.
- **Hotter blades** (2,227 K) leak more heat into the strip of the fission plants. 7.7 MW is calculated for 1,800 K.
- **Ring heat pumps** move at most 16 kW per ring in the game; the load model puts about 30 kW into each ring.
- **The room figures** are mostly judgment. Ten times as much would still fit.
- **Ages.** The battery figures are for a new battery.

## Sources

[EOS M 290](https://www.eos.info/en/industrial-3d-printer/metal/eos-m-290): metal printer, 2.4 kW on average, 8.5 kW at most.
[ESA, MELFI](https://wsn.spaceflight.esa.int/docs/Factsheets/16%20MELFI%20HR_WEB.pdf): freezer, 550 to 900 W.
[NASA SBIR H3.09-1873](https://www.sbir.nasa.gov/SBIR/abstracts/22/sbir/phase1/SBIR-22-1-H3.09-1873.html): washer and dryer, 4.5 kg in 3 hours at 300 W.
All three were read through search summaries, not in full. Ship figures: `allowances.toml` names each record.
