# Mobile regression baseline (#157, program #155)

| | |
| --- | --- |
| Kind | Study (verification only; no production file changed) |
| Status | ACTIVE until program #155 closes; the matrix is the regression contract for its pieces |
| Question | What must the Discover / Explore / Science migration keep, and what does the current site do on a phone today? |
| Model base | main `489608d`, release `20261220-489608d`, geometry diff 0 (`pipeline --quick`) |
| Open owner questions | none |

Result: [MATRIX.md](MATRIX.md) (entry points, URL contracts, lazy-load boundaries, phone findings, ownership), per page
[results/PAGES.md](results/PAGES.md), data [results/baseline.json](results/baseline.json).

## Function, constraints, freedom

- Function: a reusable before-picture. Later pieces rerun the same three commands on their branch build and compare.
- Fixed (#155): no production change, no hardware claim, existing open-source tooling only.
- Freedom: which measurements make a regression visible. Chosen: transfer at open, heavy files without a click, overflow, shell share,
  section-row tabs out of view, primary action above the fold, sub-44 px targets, journey and guide strips, counters, clipped rows,
  script errors, and every internal link with its fragment.

## Rerun

```bash
python3 tools/workflow.py pipeline --quick --previews none
python3 tools/workflow.py web --pipeline-run runs/<that run> --out runs/web-site --no-play   # fails only on the missing play/ links
python3 lab/studies/device-diagnostics/serve.py --site runs/web-site --port 8766 &           # Pages-like: prefix, gzip, max-age
python3 work/wayfarer-mobile-baseline/links.py runs/web-site --out runs/mobile-baseline
node work/wayfarer-mobile-baseline/capture.mjs --base http://127.0.0.1:8766/ignition-wayfarer/ --site runs/web-site \
  --out runs/mobile-baseline [--pages index.html,explore/] [--shots phone-portrait,phone-landscape]
python3 work/wayfarer-mobile-baseline/summarize.py runs/mobile-baseline --out <dir>
python3 tools/explore_check.py runs/web-site --out runs/explore-check      # First look, pose transfer, Back/Forward (53 checks)
```

`python3 tools/wos.py --out runs/wos-preview` is enough for shell-only changes, but it has no `release.json`, three.js, models or
meshopt decoder, so transfers and 3D pages read wrong there. The full capture (90 pages × 3 profiles) takes about 8 minutes here.

## Decisions

- Built with `--no-play`: the Godot export is the slowest part of a site build and its loads are already measured (device-diagnostics REPORT §7).
  So `interior/` and `exterior/` show "Not in this release" and request a missing `play/launch.js` in this capture; a full
  `web --native` build removes both.
- Capture in Node Playwright (like `lab/studies/device-diagnostics/drive.mjs`): the `web_check` pipe classes dropped the browser pipe
  under this harness. Layout probe in `layout.js`, shared by any later rerun.
- DPR 1 for all profiles: layouts are in CSS pixels and screenshots stay small. Wire bytes are Pages-like gzip with the cache off.
- "Heavy at open" counts three.js modules as well as models, so the 3D simulations show up; the table names which.

## Results in short

- 90 pages, 3,914 internal links, 0 broken; 331 stateful fragments, all on script-routed pages; 0 sideways overflow in any profile.
- Overview start code 95,442 B of the 96,000 B budget: any Discover change to `index.html`, `site.css` or `wos.js` has 558 B.
- Phone: 89 of 90 pages have section tabs out of view (Simulations 12 of 16), shell takes 13 % upright and 21 % in landscape, the
  advisory counter is on every page, Status is 9.9 screens with a three-column table, Engineering 40 screens.
- Not covered automatically: `play/#eva` forward, Compare and Breakthrough Lab pages, most simulation hash states, `wos.v1`, record
  pages in a browser. `explore_check.py` (pose transfer) runs on demand only.
