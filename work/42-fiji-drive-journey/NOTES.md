# 42 Fiji Drive journey step (XD-1)

Function: journey step 3 of 8 (`engineering/fiji-drive/`) between The engine and Spacecraft: how the four Fiji engines and the hub turn a
fusion burn into a push. Fixed: every value from `data/architecture/fiji_crown.json` (FICTIONAL_PRODUCTION), part text from
`src/wayfarer/fiji_crown.py` ANATOMY; no geometry, canon, register or Drive change. Design freedom: SVG schematic (no WebGL, no download),
three tabs (One engine, The crown, Thrust and mass); the 3D look is the existing Explore Ship engine drawer (`viewer/#eng=N1&cat=...`).

Decisions: journey marks keyed by page (old position marks moved once in `web/wos.js`); the thrust readout recomputes F = 2 eta P / v and
the phone check compares the plain modes with the study. Open: the First Ignition beat "Control fight" still tells the locked one-core
canon (#25, not touched).

Screenshots (local preview of the WOS site, Chromium, software rendering) at commit f761fa6; the CI run of the pull request adds
`phone_fiji.png` from the full site.
