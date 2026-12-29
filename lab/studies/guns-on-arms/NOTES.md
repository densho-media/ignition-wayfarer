<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | PROMOTED into the ship by the review of 2026-12-29 (issues 95, 96) |
| Question | Can four dust guns on arms cover forward flight, the turn and braking, which tool answers which size, and how is a closed front plate exchanged? |
| Model base | main ce16ebd with the front of this change |
| Open owner questions | None. |
| Review | `REPORT.md` |

# guns-on-arms: notes

Track R for every count under `counts_without_fiction`, Track F for the guns, the curtain, the scouts and the drawn front. The dust, the flight
and the damage rules come unchanged from `lab/studies/front-protection`. `study.py` writes `results/guns.json`.

- **Fixed:** shield radius 45 m, layers 12 and 43 m ahead, a turn of 300 s with the engines off, 20 MJ of store for the light.
- **Varied:** distance and thickness of the curtain, distance of a hammer shot, number of missing plates.
- **Assumed (PROTOTYPE):** the table `assumed` in the result: head and arm masses, electron temperature of the jet, visible share of the burn,
  stray light of a telescope, carrying speed and handling times of the drones.
- **Not modelled:** the shape of the curtain while it opens, the plasma jet in detail, many hits at one place, bending of the arms.
