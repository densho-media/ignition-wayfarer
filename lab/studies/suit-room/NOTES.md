<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | What is the smallest room beside the main airlock that holds six spacesuits and the people putting them on, and do two suits fit at a ring exit? (#378, program #376) |
| Model base | main b31506f; bay limits from habitat-bays 7cade2d |
| Open owner questions | None. |
| Review | `REPORT.md` |

# Suit room

Results for #381 (suit room) and #382 (ring exit). It changes no ship value, runtime or page; every size here is PROTOTYPE.

- **Fixed:** the as-built suit hulls (`references/p1_eva_envelopes.json`), the built ship's meshes, 5 cm between bodies, 15 cm between a room
  and the ship, 5 cm walls, six suits in three pairs, back entry, one layout for weightlessness and for thrust with aft down.
- **Chosen by judgment:** the 36 body poses of climbing into a suit, the 5 cm wall, the passages' bends, the 0.96 m suited doorway.
- **Varied:** drum or two rows, room size, how far the stands turn, how far the back hatch opens; at the ring exit the place, the width, both stands and the roof hatch.
- **Not modelled:** forces on stands and hatches, gloves on handles, hoses, stowage, doors of the vestibule, air, power, heat and mass.
- **Stale input found:** the lengthwise positions of the two older suit rooms in `data/eva_suit.toml` (`[sp12]` x 133.0 to 137.1 m, `[sp13]` x 137.2 to
  139.35 m) belong to the airlock's earlier place at x 134.1 m. The airlock now stands at x 100.856 m.
- **Flight stays HOLD.** Nothing here releases a spacewalk or a ring exit.

## Run it

Blender and a built ship are needed only for the first step; the rest needs numpy, scipy and matplotlib. Each step takes about a minute or less.

```
/snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --factory-startup --python lab/studies/suit-room/export_ship.py -- SHIP.npz
python3 lab/studies/suit-room/rooms.py
python3 lab/studies/suit-room/siting.py SHIP.npz
python3 lab/studies/suit-room/ring_exit.py SHIP.npz
python3 lab/studies/suit-room/figures.py SHIP.npz
```
