# Runtime decision: the next optimization from comparable evidence (#120, C4 of program #114)

Study, ACTIVE. A decision record, not canon; nothing in production changed and no engine switch is adopted. Evidence classes as in
docs/WEB_GRAPHICS.md section 9.1 and the predecessor studies: **MEASURED** (bytes, file contents, check results), **DEPLOY** (the live
GitHub Pages site, read by CI), **EMU + SW** (emulated phone, SwiftShader in a 4-core cloud container: relative only, never device
performance), **ESTIMATE** (computed under stated assumptions), **SOURCE** (cited), **UNMEASURED**. No phone was available to this
run: **every HW row is PENDING (HW)**.

## 1. Answer

- **Next change (#122): adopt the C1 pack split in production (D1).** It is the only option with a measured visitor benefit, identical
  content and passing checks: a first interior visit fetches 8.5 MB gzip less (about 5.7 s on typical 4G, ESTIMATE), a first exterior
  visit 3.8 MB less (2.5 s), and a returning visitor after a code fix 35.8 MB less (about 24 s, -96 %). It touches protected paths
  (`tools/web_play.py`, `godot/scripts/session.gd`), so #122 goes through a pull request that needs the owner's `authorized` label,
  which also answers #85 D2.
- **Second, pending HW frames: the ship without LOD chains (D3),** -5.2 MB gzip for every first visit; its frame cost in distant views
  is unknown.
- **Memory and adaptive quality have no measured lever yet.** The split leaves tab memory unchanged (EMU + SW); SW frame times cannot
  rank quality settings. #122 measures the page-side pack copies (M1); #124 tunes adaptive quality on HW records (Q1).
- **Godot stays.** Frames are close between engines on the matched slice (route p50 350 against 317 ms, SW + EMU); the gaps are
  delivery and memory, mostly content. No migration is proposed.
- **One escalation is due, separately.** Bytes do not depend on the device, so the #85 cold-download row can be judged now: with every
  measured Godot lever (D1 + D3) the interior still needs **33.9 MB gzip** against the 25 MB keep band, and #85 section 8 then says to
  bring a browser-native visitor path to the owner. That is #85 D3 (a three.js first view, E1), escalated as its own owner decision;
  nothing is adopted here.

## 2. Inputs

| Input | What it gives | Pinned |
| --- | --- | --- |
| #85 `lab/studies/mobile-runtime` | the thresholds (REPORT section 8), raw and compressed GLB sizes | main 4a4dc1f |
| #115 `lab/studies/runtime-parity` | matched Godot and three.js route: frames, start, bytes, PSS, effort | main 9fc1ba8 |
| #116 `lab/studies/progressive-delivery` | split packs: bytes, timings, memory, identity, LOD-off and compression variants | main 9fc1ba8 |
| #118 `lab/studies/device-diagnostics` | the HW procedure and 18 SW validation records (interior, EVA, helm; cold, warm; 5 min) | main 9fc1ba8 |
| #94 `lab/studies/connected-experience` | the visitor paths verified end to end under the Pages subpath | main 43a2523 |
| live headers (`results/live_headers.json`) | what Pages actually sends | CI run 49388955840, main 02bbba5 |

**New evidence (DEPLOY).** #116 left open whether Pages compresses `.wasm` and `.pck`. The live check of CI run 49388955840 asked
with `Accept-Encoding: gzip, br` and got **gzip** for both: the engine wasm arrived as 10.25 MB and the pack as 37.37 MB, within 1.3 %
and 0.06 % of the studies' gzip -6 figures. The studies' gzip bytes are therefore the real wire bytes, and Pages offers no Brotli (D6).
Every path is served with `Cache-Control: max-age=600`.

## 3. Position against the #85 thresholds

| Measure (#85 section 8) | Now | Band | Class |
| --- | --- | --- | --- |
| Interior frame p50 / p95 at the 0.35 floor | 350 / 483 ms (SW) | PENDING (HW) | EMU + SW |
| Cold gzip before control | production 47.5 MB; split 39.0; split without LODs 33.9 | Godot-side work first (25-50 MB) in all three | MEASURED, DEPLOY |
| Tab memory (PSS) | 712-1,094 MB over the #118 phone records | PENDING (HW); the SW range reaches past 1,000 MB | EMU + SW |
| WebGPU | no official Godot web export | revisit trigger not met | SOURCE |

**Where the bytes go** (interior, split, gzip): engine 10.2 MB, core 1.5, newcomer 3.8, ship 23.5. Without the ship the start already
takes 15.5 MB, so the keep band leaves **9.5 MB for the ship**; its smallest measured Godot form is 18.4 MB (no LODs). Godot's
importer stores the ship zstd-compressed, and the single-threaded web template cannot load meshopt or Draco (#116). The raw GLB gzips
to 16.3 MB, meshopt to 4.8 MB in three.js (#85).

## 4. Ranked options

Benefit in gzip bytes (MEASURED) and typical-4G seconds (ESTIMATE, 12 Mbit/s); effort S/M/L/XL by the files and checks involved
(ESTIMATE). Details in `results/decision.json`.

| Rank | Option | Kind | Visitor benefit | Cost and risk | Effort | Compatibility | Gate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **D1** production pack split (C1 design) | delivery | first interior -8.5 MB (5.7 s), exterior -3.8 MB (2.5 s), code-fix revisit -35.8 MB (23.9 s) | first Outside fetches 8.5 MB (5.7 s) unless D2; memory unchanged | M | same engine, same paths, identical content | owner `authorized` on the #122 PR (protected paths; answers #85 D2) |
| 2 | **D3** ship import without LOD chains | delivery, memory | every first visit -5.2 MB (3.4 s); smaller mesh memory (UNMEASURED) | distant views lose LODs; vertex order differs on 1,942 meshes | S | same engine | HW frame times with and without LODs (H4) |
| 3 | **D2** prefetch the other perspective after first control | delivery | first switch to Outside -5.7 s | walk-only visitors fetch 8.5 MB more | S after D1 | same engine | owner visitor-flow choice (G2); off until then |
| 4 | **M1** free page-side pack copies after mount | memory | UNMEASURED | none expected | S | same engine | measured inside #122 |
| 5 | **Q1** adaptive quality with hysteresis | adaptive quality | UNMEASURED (SW cannot rank) | legibility; must keep user controls | M | same engine | #124, on HW records |
| 6 | **E1** three.js first view before the Godot start | engine, visitor flow | first view after 7.2 MB instead of 47.5 (26.9 s sooner) on a one-route slice | a second walk runtime to keep in step; Godot still downloads for the full experience | M-L | two runtimes | owner decision #85 D3 (G4), escalated separately |
| 7 | **D4** load the ship GLB at run time | delivery | at most -7.2 MB raw GLB; more with quantization (UNMEASURED in Godot) | run-time import on the phone CPU, no import LODs, IDs and materials to re-verify | L | same engine | lab measurement first |
| 8 | **D5** size-optimised engine template | delivery | part of the 10.1 MB wasm; module savings "very low to moderate" (SOURCE) | own template per Godot release; CI change | L | same engine | separate goal (workflow change) |
| 9 | **E2** migrate to three.js | engine | frames close (SW); bytes and memory gaps mostly content (#115) | several months, second physics and check stack | XL | switch | not proposed; HW numbers past #85 section 8 and a separate owner decision |
| - | **D6** Brotli or precompressed files | delivery | none | not offered by Pages (DEPLOY) | - | - | rejected |
| - | **E3** WebGPU or threaded Godot web | engine target | - | no official Godot WebGPU export; threads need COOP/COEP headers Pages cannot send | - | - | rejected for now |

Why D1 before D3: D1's gain is measured without a quality trade-off and its biggest effect (code fixes cost returning visitors 1.5
instead of 37.4 MB) holds on every device; D3 trades runtime LODs for bytes and is undecidable without HW frames. Why not E1 first: it
is the largest first-view gain but changes the visitor flow and adds a runtime, so it is the owner's call, not a reversible same-engine
step.

## 5. The #122 change (D1), specified

**What.** Ship the play package as the C1 split: a core pack (scripts, scenes, data) and content-hashed `ship`, `interior` and `eva`
packs that hold only their own imported files (`lab/studies/progressive-delivery/split.py` and `pck.py` are the reference). The page
preloads the start perspective's packs with the engine (`Engine.preloadFile`); a later perspective's pack is fetched by the page and
copied in (`Engine.copyToFS`); an autoload mounts each pack (`ProjectSettings.load_resource_pack`) and registers its UIDs before the
scene that needs it; the perspective switch in `session.gd` waits for its packs.

**Preserve.** Entry pages and URLs (`interior/`, `exterior/`, `play/`), input, transitions, appearance, export node IDs, the release
manifest's identity fields, every native and browser check. Packaged resources byte-identical to the one-pack build except the boot
settings, the switch line and caches (as #116 section 4). A pack that fails to load shows an error with a retry, never a half-loaded
scene.

**Reversible.** One packaging switch in `tools/web_play.py`; off rebuilds today's single pack. Rollback is that switch or the revert of
one commit.

**Acceptance on the same main build, before and after** (EMU + SW and MEASURED here; HW by PROCEDURE.md when the owner can):

| Check | Pass |
| --- | --- |
| Interior / exterior gzip before control | ≤ 39.1 / ≤ 43.9 MB (from 47.5) |
| Code-fix revisit | only the core and the page download; no pack |
| Repeat visit | 0 bytes; each pack mounted once |
| Native checks (walk, locomotion, worker, inspection, flight, EVA operations) | PASS with packs mounted; FAIL without (the control) |
| CI browser parts | all PASS unchanged |
| Matched stills interior / exterior | mean absolute difference ≤ 0.2 of 255 |
| Tab PSS at control | within 5 % of the one-pack build; M1 reports the page-side copy share |
| First Outside | switch time and bytes reported (no prefetch unless G2) |

**Gates.** The pull request changes protected paths (`tools/web_play.py`, `godot/scripts/session.gd`), so it merges only with the
owner's `authorized` label; #122 stops at that point, as its own text requires for packaging approval. D2 (prefetch) stays off unless
the owner chooses it (G2).

## 6. For #124 (adaptive quality)

The walk already adapts its render scale to the 0.35 floor on touch devices. SW cannot rank further levers, so #124 starts from HW
records of #118's PROCEDURE.md (interior, EVA, helm; cold and warm; a 10 min sustained run) and applies, in order of expected effect
and with hysteresis (step down after two 10 s windows with p95 over 50 ms, step up after 20 s with p95 under 28 ms): render scale
within the existing floor, the 16 nearest-lamp budget, and a 30 fps cap on touch devices for sustained thermals. HUD legibility and
the player's own settings always win over an automatic step. Compare against this record's bytes and the D1 build.

## 7. Engine options and the escalation

- Keep Godot (the #84/#114 default). #115 shows the exported data is engine-neutral enough that a second runtime reproduces a route in
  hours, but a migration costs months (18,904 lines of runtime GDScript plus Jolt and the checks) and the frame evidence does not favour
  it (SW).
- **Escalate G4 separately:** the cold-download row of #85 section 8 is past its keep band after every measured Godot lever (33.9 MB).
  The owner decides whether a three.js first view (7.2 MB on the one-route slice) may precede the Godot start (#85 D3). If not, D4 is
  the remaining same-engine route to the 9.5 MB ship budget and needs its own lab measurement. No adoption here.

## 8. Remaining hardware checks

| ID | Check | Needs |
| --- | --- | --- |
| H1 | Name the reference entry phone and one stronger phone | owner (#85 D1, G3) |
| H2 | PROCEDURE.md on production main: interior, EVA, helm, cold and warm, on H1 and one desktop | owner device, about 25 min |
| H3 | The same after #122 lands, same devices and network | owner device |
| H4 | Interior and exterior orbit frame p50/p95 with and without LODs (D3) | a local build reachable from the phone, or a lab page |
| H5 | Tab memory on Android (`dumpsys meminfo`) and the bookmarklet on iPhone Safari | owner device |
| H6 | 10 min sustained interior on the reference phone: drift and thermal throttling | owner device |
| H7 | Real-network first control on 4G against the ESTIMATE column | owner device on mobile data |

## 9. Limitations

- Every frame and memory figure is EMU + SW; benefit seconds are ESTIMATE from measured bytes at 12 Mbit/s; HW is pending.
- Effort ratings are judgment (ESTIMATE); the ranking would change if HW frames show the walk far from or well inside the bands.
- The live headers are from main 02bbba5 (one day before the inputs' newest commit); the engine and pack format are unchanged since.
- D4's and D5's benefits are not measured; they are ranked by their upper bounds and sources.
- lab/README.md is not edited (program #114 keeps pieces off shared indexes), so the entry is not yet on the Engineering pages.

## Run it

```bash
python3 -I lab/studies/runtime-decision/rank.py        # writes results/decision.json from the committed study results
```
