# EC-6: review an exact candidate revision in the browser (#134)

Program #104, after #108 (model identity, PR #130) and #133 (Explore first look). Process and web only: no geometry, parameter,
canon or ledger change. Deleted on landing; the measurements stay in `references/evidence/ec6_candidate_review.json`.

## Function, fixed constraints, freedom

- Function: before release, the owner opens the exact candidate revision's ship in a browser, sees which revision and model it is,
  and cannot mistake it for the live one.
- Fixed: GitHub Pages serves only main (a branch there is a public release); no new hosting or service; no privileged execution of
  untrusted artifacts; the protected workflow change stays apart from the build job other goals are changing (#121).
- Freedom: the form of the review copy, where its link appears.

## Decisions

- One self-contained HTML file per branch run: the #133 first-look GLB (meshopt, gzip-embedded with the SHA-256 of the GLB), the
  three.js modules from the same site in an import map of data: URLs, and a header: CANDIDATE · NOT RELEASED, revision, the
  candidate's model identity, the released identity at `origin/main`, and (online) the live site's. 7.4 MB; opens from disk.
- The link: `actions/upload-artifact` v7 `archive: false` uploads it unzipped, and the run summary links it. A GitHub sign-in is
  needed (artifact links always need one); retention 14 days like the other branch artifacts. Branch artifacts already carried
  the whole candidate site, so this publishes nothing new.
- Asset agreement is checked twice: `bundle` refuses a site whose first look, viewer, release.json, revision or identity disagree;
  the page refuses a model whose SHA-256 is not the recorded one and says ASSET MISMATCH.
- Views: Whole ship, Bow (the forward shield assembly from ahead), Stern (the propulsion cluster from behind), Habitat rings (the
  habitat assembly). On a phone the identity block folds to the chip and one line; it opens on an error.
- The Explore page of a non-release build now labels its model CANDIDATE · not released with its revision
  (`model_identity.release_build`), so a branch site cannot read as the live one.

## Checks

- `candidate_review.py check` on two revisions, desktop 1280 × 800 and phone 390 × 844: 27/27 PASS
  (`references/evidence/ec6_candidate_review.json`). eae9662 = main, same geometry as released; 387aaf6 = a local-only fixture
  (main + bow truss rings at 4 × member radius, its quick-run fingerprint recorded as a local baseline, never pushed), geometry
  differs. Each names its own revision and model; a copy with one changed model byte is refused (`figures/mismatch.jpg`).
- Figures: `figures/two_revisions_bow.jpg` (the two files side by side), `figures/phone_views.jpg` (phone, four views).

## Limits

- The live-site line was not exercised here: this container cannot reach densho-media.github.io, so it showed its offline text.
- The fixture's change sits inside the shield, so the two bow pictures look alike; the identity lines are what differ.
- Artifact links need a GitHub sign-in and expire after 14 days. The file is a download that opens in the browser; on a real phone
  this is untested (the phone check is an emulated profile in headless Chrome).
- The candidate shows the first-look representation (the viewer's GLB, meshopt), not the full viewer's panels and assembly states.
