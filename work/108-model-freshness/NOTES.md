# EC-4: model freshness and browser review (#108)

Program #104, piece EC-4, after EC-1..EC-3. Process and web only: no geometry, parameter, canon or ledger change. Deleted on landing.

## Function, fixed constraints, freedom

- Function: one model identity that every current-facing representation names, a check that keeps the model pictures on it, and a
  rule that model-affecting goals hand over a browser view of their exact revision.
- Fixed: Drive → parameters → generators → baseline → exports; the approved WOS shell; GitHub Pages as the only host; no new paid
  service; no public release of a candidate without the owner.
- Freedom: what the identity is computed from; where the check runs.

## Decisions

- Identity = current geometry baseline + a 12-hex SHA-256 of its fingerprint in canonical JSON. A local quick build reproduced the
  baseline's digest exactly (`e43e2da0e673`), so CI builds can record `built_digest` beside it. A source commit that leaves the
  geometry alone keeps the identity, so pictures are reused.
- Whole-ship digest only. A per-file scope (habitat files for the interior picture) was tried and dropped: the re-rendered interior
  differs from the old one although no habitat file changed, so the fingerprint does not cover everything a picture shows.
- The freshness check fails only release builds (`web --release`, main in CI). A branch build still produces its site, so a geometry
  candidate stays reviewable; its Status page and CI summary say which pictures are stale.
- A picture kept on purpose from an earlier configuration takes `model.historical` in thumbs.json; its chip names it.

## Candidate preview: what exists and what does not

- Every branch build already uploads the whole site (`wayfarer-web-site`, 14 days). It is a download, not a link.
- GitHub Pages serves one site per repository from main; a branch preview there is a public release of the candidate.
- A private claude.ai page of the viewer bundle was considered: the bundle holds the minified three.js build, the Draco WASM and the
  GLB, which cannot be read in full before publishing, so that route is not used.

## Checks

- `tests/test_model_identity.py`: geometry change (the #111 tab move, and a 1 cm shift) gives a new digest, key order does not,
  stale fails, historical passes, unrecorded fails. Unit tests 556 OK.
- Site build with `--release` from the quick pipeline run: no model problem (only the known `--no-play` play links). The same build
  with the Overview band's record set to the EC-1 (#105) model: `ship-side: STALE ... recapture it`.
- `model_identity.py --live` against the locally served release build: PASS; with a stale band picture it fails (exit 1).
- Status page shows the identity and the picture states (`figures/status_model.jpg`); before/after of the four refreshed pictures in
  `figures/pictures_before_after.jpg` (Go outside card now shows the LOW tabs over the farm; Build still and card from the current
  build page; interior re-rendered); the three viewer pictures recaptured from the same release build are unchanged
  (`figures/viewer_pictures_before_after.jpg`), so every model picture now records the identity it was captured from.
