<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Where do the refuge, its second exit, the forward way, the storeroom and the trunk hatches stand in the ship of today, and do people, doors and stores fit? (#449, program #435) |
| Model base | main bbcfac5 |
| Open owner questions | None. |
| Review | `REPORT.md` |

# Spine heart

It gives the build goals #454 and #455 their places and sizes. It changes no ship value, runtime or page; every new size is PROTOTYPE.

- **Fixed:** the built ship's meshes, the spine loads in `data/architecture/wsi_1_0_structure.json`, 80 kPa, 15 cm between a new part and the ship, 5 cm
  walls, the 72-hour amounts in `data/life_support.toml`, and the suit passage circle of 0.857 m.
- **Chosen by judgment:** the lock's length, the 30° bend, the furniture's places, shell weights of 20 kg/m², ribbed leaves at half the weight of a plain plate.
- **Varied:** the exit's place round the spine every 15°, gallery width, bend angle, the clear size of every port.
- **Bodies are stiff.** A way that fits them fits a person strapped to a frame. People who can bend need less room. Limp people in a suit need 1.30 m (suit-room study).
- **Older studies replaced:** the side gallery of D03 and the forward way of D04 (2026-10-31) led to two suit rooms that the ship no longer has there.
- **Doors, seals, loads and shielding are hand checks, not proof.** Pressure flight and real spacewalks stay HOLD.

## Files

`plan.py` holds every position and size. `passage.py` finds the widest way for a stiff body, `ways.py` runs it on every way, `placing.py` measures the gaps to
the built ship, `shelter.py` traces the shielding, `hand_checks.py` holds doors, loads, stores and masses.

## Run it

Blender and a built ship are needed only for the first step; the rest needs numpy, scipy and matplotlib. Each step takes under a minute.

```
/snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --factory-startup --python lab/studies/spine-heart/export_ship.py -- SHIP.npz
python3 lab/studies/spine-heart/ways.py
python3 lab/studies/spine-heart/placing.py SHIP.npz
python3 lab/studies/spine-heart/shelter.py
python3 lab/studies/spine-heart/hand_checks.py
python3 lab/studies/spine-heart/figures.py SHIP.npz
```
