<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE (issue #116, C1 of program #114; prototype only, no production packaging edit) |
| Question | Issue #116: if the Godot Web package of the merged #111 ship is split into a core pack and content-hashed packs for the ship, the walk's character and the spacewalk's suit and drone, with the ship scene optionally stored compressed, what do cold and repeat interior, EVA and drone paths cost in bytes to first control, decode, switch latency and memory against the #85 single pack, with identical content? |
| Model base | main 9fc1ba8 (EC-H, #111); Godot 4.7.2 web_nothreads_release; package from `workflow.py web` on that commit |
| Salvaged from | lab/studies/mobile-runtime (#85, #89): its protocol, `session_bench.mjs` and section 7 levers 1-2 |
| Open owner questions | none blocking; the production change (D2 of #85) stays a separate decision |
| Review | REPORT.md; data `results/` |

# Progressive delivery of the Godot package (#116, C1 of #114)

Result: [REPORT.md](REPORT.md). Code: `split.py` (stages the split build beside a built site from the walk's own imported workspace),
`godot/` (the lab autoload `WfPacks`, the boot scene and `compare.gd`, copied into the staged project only), `web/packs.js` (the page
side of the loader, injected into the staged shell), `pck.py` (reads and repacks a pack's directory), `identity.py` (production pack
against the split packs), `native.py` (the production native checks on the split), `serve.py` (a Pages-like cache on loopback),
`path_bench.mjs` (one visitor path cold and repeated on the emulated phone), `summarize.py` (results/summary.json). Lab code: the build, CI and the site never read it.

## Function, fixed constraints, freedom

- Function: evidence for program #114's delivery lever (smaller first-control bytes, cheaper code fixes for returning visitors)
  before any production packaging change.
- Fixed: the approved geometry and the published walk; identical content (the same imported resources, byte for byte, in either
  build; only the reimport variants change the ship scene); Godot 4.7.2 single-threaded web export on GitHub Pages; free
  tools only.
- Unknown: real phones and networks (SW and EMU only here); how GitHub Pages compresses `.pck` and `.wasm` (gzip figures are
  computed, not observed on Pages).
- Freedom: where the pack boundaries fall, how packs are fetched and mounted, the importer options of the ship resource.

## Decisions

- Boundaries follow how often content changes and who needs it: core (engine-side scripts, scenes, data JSON: changes with every
  code fix), ship (the imported DOCKED scene: changes with geometry), interior (the newcomer), eva (the suit and drone).
- The page downloads the packs (the start perspective's with the engine through `Engine.preloadFile`, later ones with `fetch` and
  `Engine.copyToFS`, so the HTTP cache applies) and `WfPacks` mounts them with `ProjectSettings.load_resource_pack` before the scene
  that needs them opens. Fetching in GDScript (`HTTPRequest`) was tried first and dropped: in the single-threaded build it reads once
  per frame (REPORT section 3). The production scripts are unchanged except one line in
  the staged `session.gd`: a perspective switch waits for its packs (`WfPacks.switch_to`).
- Compressed geometry: the importer already stores the ship zstd-compressed, so a lossless re-save gains nothing; importer variants
  (no tangents, no LODs) are built and compared node by node but not adopted. Meshopt and Draco need decoders the single-threaded web
  template cannot load (no GDExtension).
- Each pack is rewritten to hold only its own imported files so its content-hash name changes only with its content.
