# The ship's state

One clock and one state for everything that ages on a voyage: flight, hot loop and blades, electric supply, both habitat rings with their
provisions, spare parts and faults. `src/wayfarer/ship_state.py` joins the models that exist and repeats none of them; its choices stand in
`data/ship_state.toml`. In the game only the rings follow it so far, switched off for visitors. All values are PROTOTYPE unless a link says PHYSICS.

| Part | Its one calculation | In the game |
| --- | --- | --- |
| Flight, hot loop | `voyage_flight.py`, the Python twin | `voyage.gd`, `cooling_voyage.gd` |
| Loads | `power_loads.py` | none yet |
| Rings | `ring_services.py` | `ring_services.gd` |
| Spare parts | counted in the storeroom, `data/detail/spine_storeroom.toml` | none yet |
| Water, waste, food | `ring_provisions.py` | `ring_provisions.gd` |
| Hour strides of the rings | `ring_strides.py` | `service_log.gd` (`Stride`), switched off |

## The clock

- Mission time is ship time at every speed. Each part steps on its own grid, and the length of a step depends on the state alone. A slow and a
  fast clock therefore end in the same bits.
- The flight steps 60 s near bodies, up to 3,600 s far out. The rings pass whole hours while nothing changes, and 300 s steps for two hours after an
  operation or fault, near the warm or carbon dioxide limit, and whenever an hour does not suit their machines.
- The flight may stand one step ahead of the clock. The rings follow once the flight has shown what power they have.
- An operation (`Ship.operate`) acts at the next whole second. The flight's step is taken back to that second and the rings step up to it.
- Ship time stops before people come to harm. `waits_for` then names `AIR.A`, `COOLING.B`, `WATER.A` or `FOOD`, and the next operation lets it run again.
  `back_to_port` takes up the last port as it was left.
- In one picture, take steps until 8 ms are spent. What is left waits for the next picture; the steps never grow.

## What a year costs

Measured in the cloud on one CPU core; a phone is not measured.

| Step | Python | Game scripts, no graphics |
| --- | --- | --- |
| Both rings, 300 s | 0.36 ms | 0.70 ms |
| Both rings, one hour | 0.52 ms | 0.9 ms |
| Flight, one step under way / in orbit | | 0.051 / 0.041 ms |

A year is 8,760 hours of the rings, about 9 s of calculation in the game, or some 1,100 pictures of 8 ms. The same year in orbit
takes 525,600 flight steps of 60 s and about 21 s, so the flight, not the rings, sets the pace there. `ship_state.py --year` flies it in Python: every
ledger closes within 4e-11 of its scale. Hour strides stay within about 1 % of the stocks and 0.4 K of the temperatures of 300 s steps over 14 days.

## The rings in the game

`WfRingVoyage` (`flight/ring_voyage.gd`, #443) flies the helm's voyage and carries both rings along. It is off for visitors; `--with-living-rings` switches it on.

- The flight goes first, the rings follow to its mission time in the same picture, and both share the 8 ms. At the Yard only the visitor's own
  time passes in the rings, so a wait for a departure does not empty the stores (PROTOTYPE).
- The clock slows when water or food run short, and stands before the step that would harm people. A page shows the ring, why, and the way to the
  bay that helps; the other way out is the last port, whose rings come back with it.
- A machine panel looks ahead on a copy at its own pace. What the visitor does there happens to the rings; the days it skips do not.
- `src/wayfarer/rings_under_way.py` flies five voyages of the rings in Python: half a year, clogged membranes, a stopped carbon dioxide trap, a stopped
  heat pump, an empty store. The game holds their stocks within a share of 2e-4 and 0.001 K and stops for the same people within 300 s, the
  module's step (check `rings_under_way`). Check `ring_voyage` flies to Saturn and stays, 40 days, at 1,000,000x and 100,000x: the same bits.
- Without fresh membranes ring B has one day of clean water left on day 61, with the farms full. Half a year needs a swap in each ring about every 40 days.

## Links

`[[link]]` in the data file lists what each part gives another, marked PHYSICS or PROTOTYPE, and `[[open]]` what nobody knows. Two carry the most:

- The fed blades limit the engine: with two of three, 69 % of full thrust once the loop is at 1,900 K.
- The blades also carry the strips that cool the power plant. With two of three fed in a burn the plant gives 5.1 of 7.0 MW, less than the 5.3 MW in use.
  Loads go off in the order COMFORT, COOLERS, DUST_FIELD until the rest fits, and come back only when someone switches them on.

## Two reference voyages

Twelve people, Luna Yard to Mars, three days there, and back. In the second voyage one blade stops half-way out and is not repaired; a day later the
crew switches the dust field off and everything else on again.

| | Calm | A blade stops |
| --- | --- | --- |
| Engine, most it may give | 21.8 MN | 15.0 MN |
| Arrival at Mars | day 5.1 | day 8.3 |
| Back at the Yard's orbit | day 12.9 | day 17.0 |
| Propellant | 907 t | 982 t |
| Plant output in the burn | 7.0 MW | 5.1 MW |
| Rings in the day after | 23.4 and 23.1 °C | 22.4 and 22.4 °C, lights and farm lamps dark |

The blade stops just as the ship turns to brake, its worst moment: it cannot brake in time, passes Mars and comes back.

`tests/test_ship_state.py` holds both against the game's own flight (`tests/fly_reference_voyage.gd`): every phase begins in the same second, the
number of steps is the same, and the ship is never more than 50 m from where the game has it.

## Building on it

`python3 src/wayfarer/ship_state.py` writes `data/simulations/wf_ship_state_v1.json`: the links, the open points, the loads, both voyages every three hours
(`columns`, `rows`), what happened, and whole saved states (`states`).

```python
parts = ship_state.joined_parts()
ship = ship_state.Ship.restored(parts, samples['voyages']['blade']['states']['after_blade_stops'])
ship.advance(ship.now_s + 6*3600)
ship.glance()                       # what a panel shows; None is a value nobody knows
ship.operate('loads_off', 'DUST_FIELD')
```

Operations: `go`, `berth`, `back_to_port`, `blade_stops`, `blades_start`, `loads_off`, `loads_back`, `part_fails`, `part_replaced`, `membranes_replaced`,
`machine_closed`, and `rings` for any other event of `ring_provisions.apply`. Each returns why it cannot be done, or an empty text.

A record carries `schema`, `version` and `source`, a hash of every number the models use. `restored` refuses a record of another ship. Raise `VERSION`
when the record's form changes. The flight's engine values in `glance()` belong to the end of its current step: at most an hour ahead, a day at the berth.
