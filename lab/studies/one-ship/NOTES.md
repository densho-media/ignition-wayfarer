<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE; numbers for the one ship of #433, nothing on the ship or the website changed |
| Question | What does the ship weigh when every drawn part is counted once, and how does it then fly, steer and cool? |
| Model base | main 288b27c (`FICTIONAL_PRODUCTION`, outer frame OF-1, habitat-bays) |
| Open owner questions | O2 to O4 (REPORT, last section); O1 decided 2027-01-02: only helium-3 and deuterium |
| Review | `REPORT.md`; every row and every changed number in `TABLES.md` |

# One ship (#436)

- `ledger.toml`: what is taken out, moved and added, with source, class and position.
- `study.py`: builds the ledger from the released records and calculates flight, fuel, steering, ring loads and heat (about 10 s). It writes
  `results/one_ship.json` and `TABLES.md` and changes no ship file.
- `fly.gd`: flies the game's own voyage code with a given ship; results in `results/voyages.json`. Run it in a copy of the project:
  `godot-4 --headless --path <copy>/godot --script <this folder>/fly.gd -- --ship=<json with m0_kg, dry_kg, ve_m_s, thrust_n, mdot_kg_s>`.

Track F: FICTIONAL values. The drive's radiation gap and the 2,227 K cooling loop stay assumed technology. Research records keep their numbers.
