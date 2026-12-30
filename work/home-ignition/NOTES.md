# Home ignition

Owner ask 2026-12-30: show the engines starting on the start page, so that the dark panels read as radiators and not as solar panels,
with an Ignite button. The look waits for the owner; nothing here is on `main`.

**Function.** The page opens on its dark picture. Ignite plays the start; the picture then stands at full glow until Shut down, after
which the panels cool back to the dark picture.

**How.** The camera is the one of `home_picture.py` and never moves. `light_passes.py` renders each light source once; `ignition.py` mixes
them per moment with grey-body colours, so stills and film come from the same dozen renders. `make_film.sh` writes the film.
The page expects `web/ignition/wide.mp4` and `upright.mp4`; they are added after the look is approved.

**Fixed (from the model).** HOT blades 1,800 K at emissivity 0.90; L2 896 K, WARM 490 K and LOW 320 K stay dark; engine rim radiators
3,000 K (`fiji_crown.py`); sunlight calibration of `[look.exterior]`; hot-face directional emissivity and coating spread of `hero_set.py`.

**PROTOTYPE.** Rim and armour emissivity 0.85; temperature follows power to the 1/4; the order of warming (engine end first) and all
times (the real ramp and cooling are OPEN, the film compresses them); the camera closes 2.7 stops as the glow builds; lens glare;
extra colour saturation on the glowing panels only.

**Exhaust.** The jet is invisible; its thin edge glow (light budget in `references/evidence/first_ignition_render.json`, spread over
today's wider nozzles) is computed and added, and is lost beside the 3,000 K rims from this camera, which looks from ahead.

**Open for the owner.** The look of the three stills; whether the page stays dark until the button is pressed.
