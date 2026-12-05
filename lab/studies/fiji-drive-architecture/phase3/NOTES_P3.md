# FDA Phase III: Compact Fiji Drive and FORTRESS Integration (working notes)

Owner brief 2026-12-05 10:10Z. Design-led Hard Science Fiction: WSI-1.1 (d4fbf6e/6654191) is the artistic and spatial
reference; the Phase II 61 kt / 764 m ship stays research, not selected. Nothing here changes production geometry or canon.

- **Function.** Drive a WSI-1.1-proportioned ship with one Fiji core, a magnetic distribution, four Vertex-derived assemblies and
  four magnetic nozzles; envelope cruise, ordinary 1.5 g, surge 3 g ~1 h, emergency 10 g ~60 s.
- **Fixed.** Farm and tank envelope (10,541 t loaded), blades (three, 172.3 m), rings, Brow, 12 crew, 0.016 c, ve canon,
  f_abs 4e-5, 7.1 % deposited, FT-12..15 approved working assumptions, FORTRESS-WSI braced core.
- **Unknown.** Mixing efficiency (0.92 taken), lattice working stress beyond 6 MJ/kg, high-beta core, HOT above 2,400 K.
- **Freedom.** The propulsion district aft of the thrust ring: core placement, shield, shadow collar, distribution, assemblies.
- **Model.** `fda3.py` -> `results/fda3.json`. Two passes: allocation, then Concept A's own drive mass and blade sweep.

CP1 headline: 0.5 g sustained = 19,684 t departure / 9,143 t dry; 1.5-10 g flown through FD-S1 at constant jet power; four
0.016 c burns no longer fit the fixed farm (outbound 0.016 c, return 0.0078 c; restoring four burns needs +7,490 t
propellant, a farm expansion the brief does not authorize). Concepts stand 12-41 m beyond the 390 m envelope.

CP2-CP4 decisions (Claude, for owner review): the concepts are drawn on the approved ship by collection instances; the
production Vertex engine is reused as the assembly. Concept A recommended. Fictional closure (`fictional_closure()`): at the
canon exhaust velocity no dry mass can be added without losing four 0.016 c burns. At the D-He3 ceiling (FT-P3-06) the dry
budget is 8,117 t and the drive district must weigh at most 780 t at 0.5 g or 1,224 t at 0.25 g (FT-P3-02). 0.25 g sustained is
recommended as the ordinary point. Radiation is a declared FT-12/13 gap (FT-P3-03 shadow crown), not closed.
