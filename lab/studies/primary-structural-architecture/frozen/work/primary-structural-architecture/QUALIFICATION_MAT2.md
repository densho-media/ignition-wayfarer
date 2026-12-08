# MAT2 at Luna Yard: development and qualification programme (working draft)

Owner brief, 2026-12-05 §6. This is a study, not canon, and not approved. Branch `claude/cloud/primary-structural-architecture`.

**Basis:** the hardened MAT2 structure on WSI-1.1 (`P4_MAT2_WSI11h_byp@56bcb3c`, 1,451.7 t structure line). It gets re-run on every
converged WSI-1.2m point, because the quantities below scale with the ship.

**Evidence classes**
- **C**: contemporary, published or flown.
- **A**: plausible industrial advance (scale, rate or process, no new physics).
- **F**: explicit fictional delta.
- **LIT**: a literature figure not re-verified in this study.

## 1. What has to be built

Material allocation of the members, by mass (FE member mass, without fittings):

| Material | Mass t | Where |
| --- | --- | --- |
| CFRP-HM (M55J class / cyanate ester, ρ 1,650) | **≈ 608** | deck 242, collar 188, rail 153, keel 25 |
| Al-Li 2195 | 302 | bypass-district diagonals 157, modframes 70, frames 50, WSI hardening 26 |
| Al 6061 | 270 | spine 125, modframes 77, diagonals 67 |
| Al 5083 | 108 | frames 85, guides 14, ties 10 |
| Ti-6Al-4V | 52 | thrust transfer 22, nozzle pickups 14, cone 10, ring 5 |
| Fittings (generic joints, mostly Ti) | 110 | every primary node; MAT2-specific re-derivation running |

**The CFRP need on WSI-1.1 is about 610 t, not the "≈ 500 t" quoted on WSI-1.0.** The heavier WSI-1.1 ship grew the deck and the
collar. The number will move again as WSI converges the lighter MAT2 ship (expected down).

The CFRP members in detail:

| Item | Value | Note |
| --- | --- | --- |
| Tubes | 1,894 members, 49 distinct sections | 4 families |
| Diameters | 0.18–1.50 m | rails 0.8–1.2 m, deck 0.3–0.9 m, collar up to 1.5 m |
| Lengths | mean 6.9 m, max 29.0 m (collar), 18 m (deck) | rail cassettes are 4 m bays |
| Walls | 2.2–82 mm; r/t 6–88 | thick walls are the bypass-adjacent rails and the deck roots |
| Peak axial load | 6.1 MN (deck), 5.3 MN (collar), 3.4 MN (rail) | compression governs: allowable 450 MPa (B-basis, notched), shell knockdown 0.33 |
| Fibre in the parts | ≈ 420 t | V_f 0.60, fibre mass fraction ≈ 0.69 |
| Fibre to procure | **≈ 550–600 t** | buy-to-fly 1.3–1.4 (AFP trim, test articles, spares) |
| Composite-to-metal ends | ≈ 3,800 | two Ti stepped sleeves per tube |

## 2. Capability gaps, quantified

| Topic | Contemporary capability (C) | Wayfarer need | Gap and class |
| --- | --- | --- | --- |
| HM PAN fibre supply | Producer capacity is not published per grade. Toray quotes ~29 kt/yr for all carbon fibre (2020 manual). A single Chinese M40-class high-modulus line is 600 t/yr (Zhongfu Shenying, 2026). M55J/M60J are niche grades (LIT) | ~600 t of M55J-class fibre | **About one dedicated HM line-year.** An allocation and scale problem, not a physics one: **A** (or C if bought over 3–5 years) |
| Earth-to-Luna logistics | Finished fibre or prepreg ships as spools. The Moon has no carbon source | 600 t fibre + ~250 t resin | Import finished fibre, not precursor: PAN precursor is ~2 kg per kg of carbon fibre, and HM graphitisation (>2,500 °C, inert gas) is energy- and gas-hungry where nitrogen and argon are scarce. **Recommendation: Track R imports fibre; Luna Yard winds and cures. A** |
| Orbital fibre production from imported precursor | Not demonstrated | optional | **F** if adopted. It is not needed for closure, so this is kept as a fiction option only |
| AFP / filament winding | Large-structure AFP runs at about 20–50 kg/h per cell (NCC, AMRC); filament winding of metre-class motor cases and 80 m+ wind-blade spars is routine | ~850 t of laminate | About **17,000–40,000 cell-hours**: 4–8 cells for one to two years. Size is within today's processes (C); the rate in a lunar yard is **A** |
| Cure | Out-of-autoclave cyanate ester exists for space hardware (C) | 1,894 tubes, ≤ 29 m long, cured in a lunar or orbital yard | Vacuum cure ovens at the yard; outgassing control. **A** |
| Large compression members | HM tubes fly as trusses and optical benches (C), but at kN to tens of kN, not MN | 3–6 MN compression, D ≤ 1.5 m | No full-scale data at this load. **Compression-after-impact is the governing unknown.** A coupon-to-cassette programme is required; until then the 450 MPa allowable is PROTOTYPE |
| Composite-to-metal transitions | Bonded + bolted Ti/CFRP stepped joints (C); 20.8 MPa CTE shear at +60 K (IV.2) | ≈ 3,800 sleeves, 1–6 MN each | Size and count are new; the joint is a known type. **A** |
| CTE and adhesive fatigue | Thin-ply, toughened-matrix laminates reduce microcracking (C/A) | thousands of thermal cycles, a decades-long life | Cycle count beyond flight heritage. **A** |
| Radiation | Organic matrices degrade at about 1e7–1e8 Gy (LIT) | the dose behind the drive shield is OPEN (shield owner) | Not a material gap until the dose is known; outboard members carry an Al/PE skin |
| NDI | FBG strain, acoustic emission, robotic UT C-scan (C) | in-service, robot-deployed, on 1,894 tubes and 3,800 ends | Automation and access, **A**. The paired-rail inner faces are not reachable (IV.5 repair) |
| Robotic replacement | MRU-class handling of ~0.65 t cassettes in coast (IV.5) | flanged Ti cassette ends, jury struts | **A** |

**Bridging advance (one sentence).** MAT2 needs no new material physics. It needs (1) one industrial year of HM fibre production
set aside for one ship, (2) a lunar winding-and-cure yard of 4–8 production cells, and (3) a qualification database for MN-class HM
compression tubes and their Ti transitions, which does not exist today.

## 3. Qualification ladder

This follows the building-block practice: many cheap tests at the bottom, few expensive ones at the top, and each level fixes the
allowables that the next level uses. Test counts are PROTOTYPE planning numbers.

| Level | Articles | Purpose | Key tests | Exit criterion |
| --- | --- | --- | --- | --- |
| 1 Coupon | ~3,000–5,000 (fibre lot × environment × layup) | B-basis allowables, lot variability | UD/laminate tension, compression (CLC), in-plane shear, CAI after BVID, CTE, outgassing (ASTM E595), radiation-aged sets, thermal-cycled sets | Fc ≥ 450 MPa B-basis after CAI and thermal cycling; CTE within ±0.3e-6/K |
| 2 Laminate / sub-element | ~300 | ply drop-offs, thickness effects up to 82 mm, cure-cycle effects | thick-section compression, interlaminar, porosity by CT, fatigue | knockdowns for thickness and porosity fixed |
| 3 Structural element | ~60–100 | tube shell buckling and column, Ti sleeve joints | 0.3–0.6 m tubes in axial compression to failure (r/t 20–90), sleeve pull-off and fatigue, +60 K CTE soak | measured knockdown ≥ the 0.33 shell factor used in sizing; sleeve ≥ 1.5 × limit |
| 4 Complete cassette | ~8–12 full-scale (one per rail type plus deck and collar typicals) | 4 m rail cassette and a 6–18 m deck tube with both Ti ends | ultimate compression (3–6 MN), CAI at the cassette, thermal-vacuum cycling, robotic install and remove, FBG baseline | ultimate ≥ 1.5 × limit after BVID; repeatable install within tolerance |
| 5 Connected assembly | 1–2 bay assemblies (frame node + rails + diagonals) | load sharing, fitting slip, pair-loss redistribution | statically indeterminate bay under SC-06R damaged load, modal tap test vs FE | damaged-state stiffness within 10 % of FE; no progressive failure |

**Facilities.**
- Levels 1–3 run on Earth (C): existing test houses.
- Level 4 needs a 10 MN-class compression frame for 4–18 m articles (C on Earth). The lunar yard repeats acceptance tests only.
- Level 5 is a strongback test at the yard, the first structural assembly test in 1/6 g.

## 4. Five-way classification (owner rule 2026-11-27)

| | Content |
| --- | --- |
| Established physical principles | Specific stiffness of HM carbon (E/ρ ≈ 160 vs 26 MN·m/kg for Al) governs the stability-sized rails and deck; CTE ≈ 0 removes the SC-08 soak load |
| Contemporary capability | M55J-class fibre, AFP and filament winding at this size, cyanate-ester space laminates, Ti/CFRP bonded-bolted joints, FBG/AE/UT inspection |
| Unresolved challenges | MN-class HM compression with impact damage; ~3,800 large transition joints over decades of thermal cycling; dose behind the drive shield; inner-face access on paired rails |
| Plausible future advances (A) | Dedicated HM fibre allocation (~600 t), a lunar winding-and-cure yard, robotic NDI and cassette exchange at scale |
| Adopted fictional assumptions (F) | None needed for closure. Optional: in-orbit HM fibre line from imported precursor (Track F only) |

**What happens if qualification falls short.**
- If B-basis compression after impact comes in below about 350 MPa, the rails lose about 20 % of their strength margin. They are
  stability-sized, so their mass grows by less than about 5 % (IV.6).
- If the transition joints fail qualification, the fallback is MAT2-AL (CFRP deck, collar and keel; Al-Li rails). On WSI-1.0 that cost
  It needs no CFRP in compression rails. At the WSI-1.0 robust target it was 1,158 t against MAT2's 1,188 t, but it was never
  verified with the bypass or the hardening, so it is a fallback to re-close, not a result.
