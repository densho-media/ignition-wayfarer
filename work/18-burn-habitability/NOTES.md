# 18 Burn care and habitability

Issue #18. Crew care, casualty evacuation and everyday habitability during multi-day burns, built on the production couch (#6).
Screen: `python3 src/wayfarer/burn_care.py` -> `references/p1_burn_care.json`; parameters `[burn_care]`; results in docs/MODEL.md
(Burn care with aft down). Review: `REVIEW_18_BURN_CARE.blend` (built by `review.py`), opens on the hatch exit view.

## Function

Move a nonambulant casualty from any occupied sector's couch to definitive care (Garden care couch, D02) or the refuge under up to
1.5 g aft down, decide when thrust is reduced for it, and let the crew live a multi-day burn without continuous confinement to the couch.

## Fixed constraints

- WSI-1.1 envelope up to 1.5 g; First Ignition 0 to 1.5 g over 7.55 d, rings locked from 0.1 g. Fortress-F levels above 1.5 g stay
  research and conditional.
- 15!A197:A199: a nonambulant casualty is restrained and treated in the couch and moves only after a safe reduction (hold time and trigger
  were the owner HOLD; this proposes PROTOTYPE values). 15!A221: ring A is a FAIL comparator and no suited casualty route (kept; the
  screen passes ring A rigid, so the owner may revisit).
- Production couch unchanged (no redesign), 1.85 m hatch-side seating limit unchanged, pressure boundaries and routes unchanged.
- HUM-002: medically appropriate extraction from all occupied sectors.

## Unknowns (OPEN)

- Anchor and capstan mount ratings (each anchor needs four times its line load, up to 6.7 kN).
- A 3D sweep of the out-of-plane (COMPOUND) drum bends; the corridor route avoids them.
- Suited casualty extraction (no route; stabilize in place or de-suit).
- Medical acceptance of the class limits (head-down tolerance, intervention and definitive-care windows).
- stretcher_geometry stays OPEN in canon; the wrap litter is PROTOTYPE.

## Design freedom used

- Carrier: SKED-type wrap litter round a vacuum mattress (rigid when evacuated; rolls to a locker). A rigid backboard would not pass the
  0.90 m ports; a flexed litter is not for spinal casualties.
- Haul: 9:1 kit per sector, battery rope capstan per ring (the medic brings it). Today's technology (rope rescue practice, NIOSH force
  limits); no Fiction Delta.
- Sector exit over the stowed hatch-side couch as a platform, in a band beside the Q47 step ladder.
- Non-port sectors route along the CIRC-001 corridor (doors 0.75 m high with aft down) rather than through their drum spokes.
- Thrust Hygiene Station: a cabinet on the aft bulkhead beyond the step, 2.10 m up in spin (above walking headroom), a floor seat under
  thrust; vacuum commode with canisters (ISS UWMS precedent).
- Burn day and routine-movement g-bands as PROTOTYPE answers to the open owner rows.

## Science Baseline / Fiction Delta

Everything here is today's technology except sustained 1.5 G for natural crew: the sustained-burn study keeps natural crew to 1.25 G and
needs the Burn Stack (Track F, existing register entry) above that. No new delta.
