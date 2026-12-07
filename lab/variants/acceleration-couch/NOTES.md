# Acceleration couch in the berth sector (variant)

| Kind | Status | Question | Model base | Open owner questions |
| --- | --- | --- | --- | --- |
| Variant | ACTIVE | Does the acceleration couch of `lab/studies/acceleration-couch` fit the ring A berth sector in place of the two generated burn couches? | main 45ff7f7 (WF_RING_SECTOR, WF_INTERIOR_HABITATION) | none blocking |

`make_review.py` appends the sector and its habitation fit-out (sector frame), hides `Burn_Couch_1/2` (not deleted), draws both couches
from `results/couch.json` in `VAR_ACCELERATION_COUCH` (couch 1 at the 10 G emergency trim with an ILLUSTRATIVE figure in
`VAR_ACCELERATION_COUCH_FIGURE`) and checks the fit against the berth fittings by bounding boxes (`WF_FIT clear`). Cameras: aisle, the
crew member's eye, and a section with the pressure envelope, the near lockers and the upper bunks hidden for that render only.
Review file and renders: project files `fortress/couch/` (`REVIEW_COUCH.blend` opens on its own, nothing to run).

    /snap/bin/blender -b --factory-startup --python lab/variants/acceleration-couch/make_review.py -- --render runs/couch-review

Open: the couch as a production generator (`src/wayfarer/components`) with a full pipeline and a new baseline; materials from PMDS.
