# Combined playable build (#315)

One playable build with the accepted parts of program #260, compared with control `550b8e0` and `main`. The decision record is the
report comment on issue #315; pictures, raw results and the lists of visible parts are kept with it, not here.

- **Function:** measure the parts together and choose what #316, #317 and #318 land. Nothing here goes to `main` as it stands.
- **Switches:** `godot/scripts/trial.gd` holds one switch per part; `--parts=none|<part>`, `--with-<part>`, `--without-<part>`.
- **Fixed:** official Godot 4.7.2, WebGL 2, geometry, voyage physics and the 90 MB limit.
- **Needs from outside:** the lists of visible parts (`seen_lists.json`) are generated for one ship model. Without them everything is drawn.

| Tool | Does |
| --- | --- |
| `stage.py` | puts a tree's scripts and data into an already built Godot project |
| `site.py` | exports that project as the web game and reports its size |
| `native.py` | runs the native checks of `tools/runtime_export.py`, with switches |
| `visit.mjs`, `web/play/phone-probe.js`, `ledger.js`, `calls.js` | walk the route in an emulated phone and measure it |
| `clock.mjs`, `clock.gd` | time a whole trip at the helm |
| `hidden.mjs` | counts wake-ups of a hidden tab |
| `passage_film.*`, `passage_strip.py` | film the airlock passage frame by frame |
| `web/play/phone-test.js`, `phone.mjs`, `phone.html` | the self-running test behind `?phone-test` |
