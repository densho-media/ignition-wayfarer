<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | PROMOTED into the ship by the review of 2026-12-27 (issues 86, 90, 91, 92) |
| Question | How should the front of the ship stop dust: one lance or several, how far ahead a thin layer, how steep a shield, and what covers the back while braking? |
| Model base | main 5786e6d with the front of this change |
| Open owner questions | None. |
| Review | `REPORT.md` |

# front-protection: notes

Track R for the counts, Track F for the front that is drawn. The dust, the flight and the shield rule come unchanged from
`lab/studies/mission-replay` and `lab/studies/dust-impacts`; how far tests support that rule is the subject of `lab/studies/dust-shield-validity`.

- **Fixed:** shield radius 45 m, rim aft face at x 171.4 m, 390 m overall length stowed, 0.56 g along the ship with 0.05 g sideways, all
  fiction switched off in every count.
- **Varied:** number of lances, distance and number of front layers, slope of the shield, what covers the back of the rim.
- **Assumed (PROTOTYPE):** tube sizes, walls and frame mass of the lances, warning distances, gun and turret times, the ship's sidestep. They
  stand in `study.py` and in `results/response.json`, `assumed`.
- **Not modelled:** the shape of the debris cloud at cruise speed, many hits on the same place, joint play and wear in the sliding lances,
  the ship's own bending together with the lances.

| Script | Writes | Answers |
| --- | --- | --- |
| `study.py` | `TABLE.md`, `results/front_protection.json` | the variants with one dust model |
| `braking.py` | `BRAKING.md`, `results/braking.json` | the back of the rim while the ship flies tail first |
| `certainty.py` | `results/certainty.json` | how the count moves with the shield rule |
| `response.py` | `results/response.json` | which answer is still possible for each size, speed and warning |
| `views.py` | `results/views.json` | what the telescopes see past the layers |
