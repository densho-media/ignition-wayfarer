<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE; proposed values for the one ship, nothing on the ship or the website changed |
| Question | How much power does the whole ship need, what makes it while the engine is off, what is switched off first, and how long do the stores last? |
| Model base | main 7e403b5 (`power_loads.py`, WSI-1.0 power plant, one-ship #436) |
| Open owner questions | O1 to O4 (REPORT, last section) |
| Review | `REPORT.md` |

# Whole-ship power (#441)

- `allowances.toml`: average power of the new ring rooms and the spine rooms, the switch-off order and the plant figures used, with sources.
- `study.py`: adds them to the ship's own load model and calculates rating, sources, stores and restart (about 10 s). It writes
  `results/whole_ship_power.json` and changes no ship file.

Loads, tanks, heat pumps and stores are read from the ship's own modules and records. Rooms whose load the model already carries add nothing.

Track F: FICTIONAL values, all PROTOTYPE.
