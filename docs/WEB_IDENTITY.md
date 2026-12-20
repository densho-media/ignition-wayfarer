# Website visual identity (WEB-005)

The look of the public site: the start page, the launchers, the status page, the Engineering section (including Engineering 2.0:
Baseline, Weakest Links, Breakthrough Lab, Ship Evolution, and the 3D comparison) and the chrome of Explore Ship. The Godot shell
(`web/play/shell.html`) and the game scenes keep their own look. Presentation only: nothing here changes geometry, a material, a
calculation, a research record or lore.

**Principle.** Dark, restrained foundations; precise luminous accents; materially believable engineering colours. Light and colour
mark state, energy and function. No neon, glowing borders, glass or decorative circuitry.

The shell (ship line, modules, layout profiles, the class and status marks) is specified in `docs/WOS.md`; this document keeps
colour, components and the scene.

## One source

`tools/web_identity.py` owns every colour value. It writes the generated block between the `<wf-identity>` markers of
`web/site.css` and `web/viewer/viewer.css`; all other CSS uses the tokens only. `python3 tools/web_identity.py` rewrites the
blocks, `--check` reports a stale one, and `web_export.verify_site` fails the site build while a block is stale. The generator
also gives `tools/story.py` and `tools/story_lab.py` the topic chips and material swatches.

## Four colour layers

They are kept apart on purpose. A component may carry more than one; the hierarchy is: **status** decides a chip's colour, the
**function** marks the card edge and its labelled chip, a **material** shows only in a swatch, and the **identity** colours
everything else.

| Layer | Tokens | Source | Used for |
| --- | --- | --- | --- |
| 1 UI identity | `--wf-*`, `--bg`, `--surface-0..3`, `--line*`, `--ink*`, `--muted`, `--accent*`, `--link`, `--action*`, `--focus`, `--selected` | `IDENTITY` in the generator | surfaces, text, navigation, buttons, focus and selection |
| 2 Engineering function | `--fn-<KEY>` (class `fn-<KEY>` sets `--fn`) | `src/wayfarer/functional_colors.py` PALETTE | the subsystem a topic, card, problem, weakest link or breakthrough is about |
| 2b M5 subsystem | `--sub-S01..S12` | `shots/m5_subsystems.toml` | legends that refer to the viewer's subsystem holograms |
| 3 Material | inline `--mat` on a swatch | `data/materials/appearances.toml` base colour | PMDS material codes (`.mat`) |
| 4 Status | `--good`, `--info`, `--warn`, `--bad` | `IDENTITY` | status chips (`.st-*`, `.bt-*`, `.tag`), errors |

### 1 · Identity: near-black space, amber actions, cyan science

The shell's roles since #159 (program #155, design study `work/wayfarer-mobile-design/`): near-black space, restrained amber for
actions, cyan for science detail, violet for fiction. The five First Ignition colours stay as named colours (`--wf-*`) for the drive,
plasma and radiator marks and the ignition-white focus ring; the plasma pink is no longer a UI accent.

| Role | Token | Value | Contrast on `--surface-1` #0C1118 |
| --- | --- | --- | --- |
| Page, space | `--bg` | `#05070B` | — |
| Panel, raised, selected | `--surface-1`, `--surface-2`, `--surface-3` | `#0C1118`, `#131A24`, `#1B2532` | — |
| Hairline, card edge | `--line`, `--line-strong` | `#222D3B`, `#34445A` | — |
| Secondary control edge | `--control-edge` | `#5A6E88` | 3.6:1 (WCAG 1.4.11 needs 3:1) |
| Text, titles | `--ink`, `--ink-strong` | `#E6EDF5`, `#F4F8FC` | 16.0:1 |
| Secondary text | `--muted` | `#9BA9B9` | 7.9:1 |
| Primary action fill, its label | `--action`, `--action-ink` | `#F2A93B`, `#14100A` | label 9.5:1 (pressed `--action-pressed` #C9852A, 6.2:1) |
| Links and text actions | `--link` | `#FFC56E` | 12.1:1, underlined in running text |
| Science detail: eyebrows, rules, the identity mark, selected edges | `--accent`, `--selected` | `#74D7E8` | 11.4:1 |
| Fiction | `--accent-2` | `#B9A9F2` | 9.0:1 |
| Focus ring | `--focus` | `#D8EAFF` (ignition) | 2 px |

Full-strength accents appear only as small marks: the ignition rule under a page title, eyebrows, the current destination's amber
edge, the action button. One primary (amber, filled) action per screen; everything else is a secondary (outlined) control or a link.

Status (on a panel): good `#7FD39B`, info `#8FC1F0`, warn `#E9B85A`, bad `#FF7F73`. Status never borrows a function colour: an error is
`--bad`, not the hot-radiator red, and PROTOTYPE is `--warn`. Amber action and amber warn stay apart by shape (#158 O1): the action is
always a filled button, warn always an outlined chip or text with the ○ glyph. OPEN and LOCKED chips also carry a ○ / ● glyph so state
never depends on colour alone.

### 2 · Engineering functions

The registry values are Blender scene-linear viewport colours (`obj.color`). The site shows their **sRGB encoding**, the hue the
Blender viewport shows under the Standard view transform. Every mark carries its name (`.fnchip`): colour is never the only cue.

| Key | Site label | Registry label | Site colour |
| --- | --- | --- | --- |
| `STRUCTURE` | Structure | Primary structure and supports | `#C5C5C8` |
| `SHIELD` | Shielding | Shield and dust protection | `#E7C876` |
| `SENSORS_COMMS` | EYE and sensors | EYE, sensors and communications | `#59E7EF` |
| `HABITAT` | Habitat and crew | Habitat and crew transfer | `#86DA95` |
| `HYDROGEN` | Hydrogen | Hydrogen storage and feed | `#6999F6` |
| `DEUTERIUM` | Deuterium | Deuterium storage and feed | `#27C5BF` |
| `HELIUM3` | Helium-3 | Helium-3 storage and feed | `#C595F1` |
| `HOT_RADIATOR` | Hot radiators | Hot radiator circuit (1800 K drive) | `#EF6159` |
| `WARM_RADIATOR` | Warm radiators | Warm radiator circuit (440 K machinery) | `#FABC59` |
| `LOW_RADIATOR` | Low-temperature radiators | Low-temperature radiator circuit (300 K) | `#D4ECFD` |
| `MAIN_PROPULSION` | Fusion propulsion | Main propulsion | `#EF6FE2` |
| `RCS` | Manoeuvring | RCS and manoeuvring (incl. momentum storage) | `#FAF169` |
| `POWER` | Electrical power | Electrical power and storage | `#8E81D1` |
| `SERVICE` | Docking and service | Docking, EVA and service equipment | `#FAF5E2` |
| `SHIP` (site only) | Whole ship | a topic with no single subsystem: mass loop, mission, layout | `--wf-ignition` |

**Topics.** `TOPICS` in the generator files each engineering topic under one function:

| Function | Topics |
| --- | --- |
| Fusion propulsion | lab `fdp1`, `fiji-drive`, `fdp1-requirements`; P01, P03, P04; WL-001, WL-002, WL-004, WL-007, WL-009; BT-001, BT-003, BT-005 |
| Hot radiators | P07; WL-005; BT-004 |
| Warm radiators | lab `graded-thermal-blade`; P06 |
| Structure | P09; WL-006; BT-002, BT-007 |
| Shielding | P05, P11; WL-008 |
| Electrical power | P02; BT-006 |
| Hydrogen | P08 |
| Whole ship | lab `breakthrough-lab`, `four-burn-mission`, `redesign-layout`; P10; WL-003 |

Known overlaps, accepted because every mark is labelled: `POWER` and the identity violet are near twins (the identity violet is
never used as a category mark); `HELIUM3` and `POWER` share Blender's violet tag; `SERVICE` and `LOW_RADIATOR` are both near-white.

Charts keep their own categorical colours where the categories are not subsystems (problem-map elevation, envelope plots). Only a
mark that *is* a subsystem takes its function colour: the radiator wings in the Ship Evolution envelopes are now the hot-radiator
colour.

**M5 subsystems.** Explore Ship's Subsystems and Hybrid holograms (and the Blender M5 shots) use the twelve overlay colours of
`shots/m5_subsystems.toml`, set in three.js with `SRGBColorSpace`. Since WEB-005 (owner, 2026-11-10) each is the sRGB value of
its function, so a hologram, the Blender review colour and a page chip agree. The site carries them as `--sub-*`.

| Subsystem | Function |
| --- | --- |
| S01 Forward protection, EYE and Dust Lance | Shielding |
| S02 Central spine and primary load paths | Structure |
| S03 Counter-rotating habitat rings and transfer | Habitat and crew, at 72 % value (the rotating structure, so it stays apart from S04) |
| S04 Pressurized crew and survival spaces | Habitat and crew |
| S05 D-3He fusion-fuel cryostats | Helium-3 (He-3 cryostats) and Deuterium (D2 cryostats) |
| S06 Hydrogen reaction-mass storage | Hydrogen |
| S07 Refrigeration, isolation and transfer | Low-temperature radiators (the cold side; insulation keeps its cream) |
| S08 Power distribution and auxiliary equipment | Electrical power |
| S09 Heat rejection, coolant routing and radiator interfaces | Warm radiators (the blades are the warm and low circuits) |
| S10 Reactor, magnetic manifold and four-nozzle propulsion | Fusion propulsion |
| S11 Communications, navigation and attitude | EYE and sensors |
| S12 Access corridors, service interfaces and maintenance | Docking and service |

S01 (pale gold) and S09 (amber) are the closest pair; they sit at opposite ends of the ship and the legend names them.

### 3 · Materials

A PMDS material code on a page shows a swatch of its first appearance's base colour (linear → sRGB), a brushed gradient when the
appearance is metallic, and its level letter (A/B/C). A material without an appearance shows its parent's swatch, marked
"inherited" in the tooltip (for example `MAT-W-ADV01` shows `MAT-W`'s tungsten), or a hatched blank when neither has one. Appearance
colours are presentation (`docs/MATERIALS.md`): they are never brightened or tinted for the UI.

## Background

Plain near-black space (`--bg`). The lunar scene (an original SVG illustration of the lunar horizon and Earth) was retired with the
three-destination shell (#159, design study #158 O2): it did not fit near-black space and cost 28 kB of the start page's code budget.
Its generator lives on in Git history (before #159). Explore Ship has no background: its canvas is the scene.

## Components

`.wos-bar` (the WOS ship line on every page: vessel mark, destinations, sections and help sheets; `docs/WOS.md`), `.wos-cls`
(data class mark: SPEC, NOM, SIM, SCENARIO, EXAMPLE), `.wos-adv` (advisories), `.ignite` (the title rule), `.choice` and `.card` (navigation cards; `.topic`
adds the function edge), `.fnchip` (function mark + name), `.mat` (material swatch + code + level), `.st-*` / `.bt-*` / `.tag`
(status), `.toc` and `.subnav` (pill navigation), `.panel`, `.figure`, `.scroll` (focusable, for wide tables), the compare
`.pairs` (each problem button carries its function dot), and the button family (`button` = action, `.secondary`).

## Accessibility

Text contrast is at least 7:1 for body and secondary text and 4.5:1 for every small label; control edges at least 3:1; focus is a 2 px ignition ring on every
focusable element; links in running text are underlined; status and function never rely on colour alone; wide tables scroll in
focusable regions; the compare problem buttons are tabs. axe-core 4.10 (WCAG 2 A and AA rules) reports no violations on the start,
Engineering, Engineering 2.0, compare, problem map, status and launcher pages; with the WOS shell (2026-11-21) it reports none on
the Overview, System, Records, Dust and Interior pages at 1366 × 768 and 390 × 844.
