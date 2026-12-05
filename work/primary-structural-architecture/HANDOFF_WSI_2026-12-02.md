# PSA → WSI handoff, 2026-12-02 (PSA branch claude/cloud/primary-structural-architecture, c08369b)

## 1. Interface: psa-input/1 body snapshot
PSA rejects WSI-1.0 (e7871cd) under its own placement rules. The 'NEW (WSI)' ledger rows have no PSA placement path, so they are rejected rather than dropped silently.

**Proposal:** WSI publishes its placed bodies for each depletion state as a committed psa-input/1 JSON.
- The JSON holds `schema, config_id, source_sha, thrust_N, farm_x, brow_x, departure_t, structure_line_t, deck_shift_m, states[left, bodies[name, m, c, I, kind, owner, cls, placement keys]]`.
- Writer: `phase3/wsi_bodies.export_body_snapshot()`.
- PSA reads it with `load_body_snapshot(path, ref)` and checks that the non-PSA bodies equal departure minus the structure line, within 0.5 t.

In the meantime, PSA exported WSI10K_it0 itself. It ran `final.configure` unmodified from a detached worktree at e7871cd and wrote `results/p3_handoff/psa_input_WSI10K_e7871cd.json`. The masses reconcile: 12,501.25 t against 12,501.54 t.

## 2. Reproduction of WSI-1.0
- λ is 2.084 full, 2.066 half and 2.249 empty. f1 at departure is 0.098 Hz.
- Structure is 1,335.0 t, against WSI's 1,337.6 t. Fittings are 92.6 t against 95.2 t, because the joint envelope was recomputed on the snapshot states.
- These checks pass: thrust, attachment reactions (m·a), utilisation (max 0.91 on rail:02) and λ normalisation.

## 3. Defect to fix: ring-structure body centres
`extra_bodies()` gives 'PSA rotating ring structure A/B' (12.39 t each, kind rotor) the centre (0,0,0). The FE places them at the rings, near X 97 and 103, and so does the hardware.

Any WSI CG or inertia built from body centres therefore puts 24.8 t about 100 m too far aft. The true CG is further forward than that value by:
- 0.19 m at departure
- 0.30 m at half tanks
- 0.64 m dry

PSA's mass-placement check (rule: CG within 0.10 m) fails on this. Smaller offsets between body centre and FE placement add up to less than 0.03 m: the line bodies are about 1 m apart and the HOT fin manifolds 9.7 m.

**Action:** set `c` (and `I` about `c`) of the ring-structure bodies to their ring stations, then republish.

## 4. WSI runtime patches now handled inside PSA
- DECK_SHIFT is now the Build3 option `deck_shift` (0.65 m).
- Al-Li 2195 is adopted into PSA with WSI's values (`phase3/matlib3.py`).

Patching `model3.K_RING` is no longer needed. The MRU lane caps still come in through the section radii, and PSA will adopt them as a Build3 option next.

## 5. Return package: `results/p3_handoff/<tag>@<sha7>.json`
Each package contains:
- provenance (WSI sha, config id, PSA code sha)
- five verification checks
- structure by family and by zone
- stability for each state
- 8 modes with effective mass and mode shapes at the mounts
- beam-equivalent EA/EI/GJ for each station
- deformation: steady, engine-out and thermal
- constraints SC-01..SC-10

The lead at 2bc640a passes all five checks after the III.0 fix. Slice inertia and lever-rule propellant slices bring CG error to 6–19 mm (was 0.18 m) and inertia error to 0.02 % (was 1.6 %). The lead's numbers after the fix are 1,281 t, λ 1.99 and f1 0.100 Hz.

On WSI-1.0 the Brow's steady axial deflection is 412 mm, against 189 mm on the lead. Please check how the Brow is mounted.

## 6. Constraints affecting configuration
- **SC-06:** the paired rails of a sector need attachment planes more than 2.5 m apart. If they share a plane, local damage is catastrophic at 2 of 4 stations.
- **SC-07:** the spine/deck junction at X +107 needs a split fitting and a second shear path. Losing the whole node is catastrophic.
- **SC-08:** the CFRP rail to Al deck interfaces need CTE compliance. Under a uniform soak, utilisation is 1.89.
- **Material:** a CFRP-HM deck, collar and keel saves about 158 t. The end-fitting closure is being rerun.
