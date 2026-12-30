<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE; answer: yes with corrections, the owner decides on the new values |
| Question | Can the 41 empty bays of the two habitat rings be opened, and what must they look like, before any geometry changes (#377)? |
| Model base | main b31506f |
| Open owner questions | O1 cabin volume, O2 rooms outside the sectors, O3 turning mass and its budget lines, O4 ring exit at the start of the 75° bay (REPORT, last section) |
| Review | `REPORT.md` |

# habitat-bays: notes

Hand checks on the ship's own modules (Track R). `bays.toml` holds the planned bays of #376, the corrections and every assumption; `study.py`
writes `results/bays.json`. No ship file changes and nothing here is canon.

- **Fixed:** ring frame, hoops, spokes, corridor, doors and sections of CIRC-001, 80 kPa cabin, 1.5 g along the ship, 4 rpm, 12 people.
- **Method:** the lookout's check for the half metre of fill in front of a bay; the corridor's portal check for every opening in a frame; flat
  ribbed panels at the portal's working stress for the new pressure walls.
- **Assumed (PROTOTYPE):** the tables `assumed` and `equipment_t`. A machine bay is six racks; a rack weighs 104 kg empty and carries at most
  700 kg ([payload rack of the space station](https://en.wikipedia.org/wiki/International_Standard_Payload_Rack)). The laundry's sound power is
  that of a front loader at 800 rpm ([DAGA 2025, paper 25](https://pub.dega-akustik.de/DAS-DAGA_2025/files/upload/paper/25.pdf)), spread evenly over the octaves.
- **Noise limits:** NASA-STD-3001 Volume 2 Revision F, V2 6079 (NC-40 where people sleep) and V2 6082 (10 dB for single sounds).
- **Browser:** no new measurement. Bytes per triangle and loading times come from #289, #293, #320 and #346: emulated phone, software drawing.
- **Not modelled:** finite elements, fatigue, joints, buckling, vibration of the ring, how machine vibration travels through the frame, smoke
  movement, radiation dose in a bay with half a metre of fill in front of it, drag on a phone's graphics chip.
