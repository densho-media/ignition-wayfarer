<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE; drawn on the ship as OF-1 (`data/architecture/outer_frame.json`) |
| Question | What structure holds the engines' full 46.1 MN, and how do three beams along the radiators' outer edges carry it past the rings and tanks? |
| Model base | main 5786e6d; structure of 72f6af6 |
| Open owner questions | None. |
| Review | Results below; owner note 88 (2026-12-27) |

# Outer frame (owner note 88)

`outer_frame.py` puts three laced box beams, an engine frame and a wheel in the heat shield plane onto the finite element model of the
production structure (`primary-structural-architecture`), sizes every tube and writes `results/<case>.json`. `export.py <case>` hands the
sized members to the ship. `heat.py` traces what the hot blades do to the beams. `fast_fe.py` is a faster solver with identical results.

## Load

46.1 MN is 0.25 g at departure and 0.56 g at the end of the last burn. Load cases: every fill state, thrust ramp factor 1.12, one engine off, steering;
ultimate factor 1.4. The "46.1 MN, 1.5 g" in earlier notes mixed two ratings: 1.5 g would need 277 MN.

## Result (case `chosen`)

| Check | Value |
| --- | --- |
| Structure | 2,683 t, 1,052 t more than today; 1,061.5 t were already reserved for it in the mass ledger |
| Sleeves where the tubes pass the hull skin | 7.4 t, so 1,060 t in all; they carry no load |
| Buckling factor at full thrust | 3.64 (needed: 2.2) |
| First natural frequency | 0.114 Hz (needed: 0.105) |
| Highest use of a tube's strength | 100 % |
| One beam cut through, six places | buckling factor at least 3.55, highest use 97 % |
| Share of the push in the beams, adjusters locked | 49 / 52 / 55 / 57 % at x -133, -73, -13 and 37 m |
| Share with the adjusters neutral | 41 / 44 / 46 / 48 % at the same places |

The adjusters extend each leg by 58 mm once, are then locked and need no power. All strength checks pass in both states, so the ship holds full thrust with
the smart system off.

## What did not work

| Tried | Outcome |
| --- | --- |
| Thicker main beam only (`thick`) | misses the buckling target (2.17 of 2.2) and overloads members by 25 % at 1,960 t |
| Beams of today's carbon-carbon (`cc2`) | 3,057 t, more than the reserve allows |
| Beams of silicon carbide composite (`sic`) | 3,029 t, and a cut leg overloads its neighbours by 24 % |
| Preload of 4 or 5 MN instead of 3 MN | moves 2 to 5 % more of the push into the beams, but the ship then exceeds the reserved mass |
| Struts across the blades in mid-span | not needed for buckling; they would cover glowing area |

So the beams are nanotube fibre in a carbon matrix, a fictional advance recorded in the technology register.

## Heat

The blades face the beams with 1,800 K. A closed box beam would cost 1.8 % of the radiators' cooling, the open lattice about 0.5 %. A bare beam reaches 1,155 K, one
with silver film on the inner side 773 K, which is why the inner side is drawn silver (`results/heat.json`).

## Open

Joints, fatigue, creep and dust hits are not designed. Loads faster than the ramp factor are not simulated. The LOW canopy tabs lose a small part of their outward view
to the beams (screened, not traced).

To rerun: the structure's drivers work at commit 72f6af6, so a full clone (`git fetch --unshallow`) and `scipy` are needed.
