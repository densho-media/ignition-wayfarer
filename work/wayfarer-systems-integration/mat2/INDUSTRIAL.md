# MAT2 industrial qualification programme (Luna Yard), draft 1

Owner brief 2026-12-05 07:08Z, section 6. Basis: the MAT2 it0 structure, i.e. PSA P4_MAT2_WSI11h_byp. The member split is in
`results/mat2/material_split_it0.json`. Masses come from member geometry at nominal densities, so the split totals 1,388 t against
PSA's 1,341.6 t. PSA's own CFRP-HM figure on WSI-1.1 is about 610 t. Every figure below changes as convergence proceeds.

Evidence classes:
- **SCIENCE**: established material science.
- **INDUSTRY+**: a plausible industrial advance, beyond today's capacity but with no new physics.
- **DELTA**: a fictional technology requirement.
- **OPEN**: not yet computed.

## 1. What has to be made

| Material | Mass | Members | Length | Longest | Over 15 m | Main uses |
| --- | --- | --- | --- | --- | --- | --- |
| CFRP-HM (M55J-class, about 540 GPa fibre) | about 610-630 t | 1,894 | 13.1 km | 29.0 m | 123 | deck 251, collar 194, rail 157, keel 27 |
| Al-Li 2195 | 316 t | 1,299 | 3.1 km | 4.8 m | 0 | bypass diagonals 165, module frames 73, frames 51, SH hardening 27 |
| Al 6061 / 5083 | 277 + 113 t | 1,673 | 7.7 km | 18.1 m | 14 | spine 128, frames, ties, guide |
| Ti-6Al-4V | 54 t members + about 110 t fittings | 100 | 0.3 km | 4.1 m | 0 | pickups, cone, transitions; every joint fitting |

- **Fibre.** A 60 % fibre volume fraction gives about 370 t of fibre in the laminate. With 1.5-2.0x buy-to-fly (scrap, trim, test
  articles), the programme needs **550-750 t of high-modulus fibre**.
  - World carbon-fibre demand was about 225 kt in 2025 (CompositesWorld / ATA market report), so the amount is small against all
    grades. The constraint is the grade: high-modulus PAN and pitch fibres are a niche aerospace product. Their annual output is not
    published in open sources; it is estimated at hundreds of tonnes per year.
  - A dedicated HM line, or several years of a supplier's HM output, is therefore required. INDUSTRY+.
- **Joints.** Every CFRP member needs a metal transition at both ends: about **3,800 composite-to-titanium transitions**, inside PSA's
  110 t fitting line, with sizes from joints4 (PSA, queued).

## 2. Where it is made: Earth to Luna, or in orbit

- **Carbon has to come from Earth.**
  - Lunar regolith carries carbon at roughly 100 ppm (solar-wind implanted). Making fibre in situ would mean processing on the order
    of 10^7 t of regolith per tonne-scale fibre batch. Rejected: physics allows it, but the logistics are absurd (SCIENCE).
  - Fibre and resin therefore come from Earth as precursor-free product: tow or prepreg, plus resin systems.
  - Aluminium can be lunar: anorthite highlands, molten-salt or carbothermal reduction (INDUSTRY+).
  - Lithium is scarce on the Moon, so Al-Li 2195 needs imported lithium, about 1 % by mass, or about 3 t (small).
  - Titanium can come from ilmenite (INDUSTRY+).
- **Moving the product rather than the parts.**
  - Imported mass is about the same either way: the laminate weighs what the tow plus resin weighs.
  - What moving the product saves is volume and handling. Spooled tow packs densely, whereas 29 m tubes and cassettes ship as
    near-empty volume and need launch-load design they never see in service.
  - **Recommendation: import tow and resin, and fabricate at Luna Yard.** Imported CFRP mass is about 750 t including scrap (OPEN:
    launch count depends on the Earth-Moon transport assumed by the IGNITION canon).

## 3. Processes

| Process | What it makes | State today | Class |
| --- | --- | --- | --- |
| Automated fibre placement (AFP) on rotating mandrels | rail, deck and collar tubes up to 29 m, r 0.2-0.4 m | AFP of 8 m-plus barrels exists on Earth (NASA MSFC, Rocket Lab Neutron); long slender tubes are filament-winding territory | INDUSTRY+ for vacuum or low-g operation |
| Filament winding | long constant-section tubes (the 123 members over 15 m) | mature on Earth | SCIENCE / INDUSTRY+ in vacuum |
| Out-of-autoclave cure (OOA prepreg, or e-beam / UV-assisted cure) | everything CFRP | OOA is mature for aerospace; vacuum-bag cure works in a vacuum chamber | INDUSTRY+ |
| Large compression members | deck and collar columns, buckling-governed | no 29 m HM tube flown | INDUSTRY+ (needs straightness and porosity control) |
| Composite-to-Ti transitions | 3,800 bonded and bolted end fittings | mature for trusses (e.g. space-telescope structures) | SCIENCE; scale is INDUSTRY+ |

## 4. Environment and life

- **Thermal expansion.** CFRP-HM is about -0.5 to +0.5 ppm/K axially, against Ti 8.6 and Al 22-23. The mismatch sits in the
  transitions and the CFRP-Al nodes, and repeats with every thermal cycle.
  - Cycle count and temperature range per zone are OPEN: they need the thermal history of the drive burns, the shadowed rotor bays
    and the farm proximity (20 K vessels nearby).
  - Adhesive fatigue at the transitions is the leading life item.
- **Radiation.**
  - GCR dose in deep space is about 0.3-0.5 Gy/yr, many orders below the 10^6-10^7 Gy at which epoxy matrices degrade. Not a
    structural concern (SCIENCE).
  - Drive neutron and gamma dose to the aft rail, keel and pickups is OPEN. It depends on the Fiji Drive shielding (FDA Phase I) and
    is the only plausible radiation-life driver.
- **Cryogenic proximity.** Members near the T-A vessels see cold-side microcracking risk; qualify at the minimum zone temperature (OPEN
  per zone).
- **Vacuum outgassing and moisture.** Cured in vacuum, so there is no moisture-desorption distortion after launch, an advantage of
  making the structure at Luna (SCIENCE).

## 5. Qualification ladder (building-block approach, CMH-17 practice)

| Level | Articles (first estimate) | Purpose |
| --- | --- | --- |
| Coupon | each property x each environment (cold, RT, hot-aft) x 3+ fibre and resin batches; A-basis for single-load-path members, B-basis for redundant | allowables at Luna process conditions, not Earth data |
| Laminate | each layup family (rail, deck, collar, keel) | layup, porosity, cure-cycle sensitivity |
| Structural element | tube + Ti end fitting per family and size class; the longest compression members tested for buckling and imperfection | the joint and column behaviour PSA's model assumes (realistic joint stiffness feeds back into closure) |
| Complete cassette | one deck bay, one collar bay, one rail segment, built on the production tooling | process repeatability, NDI calibration, ORU interfaces |
| Connected assembly | two cassettes + a rail joint + a bypass district (Al-Li) | load redistribution after member loss: the damage sweep in hardware |

## 6. Inspection, installation, replacement

- **Non-destructive inspection.** In-process: AFP inline laser profilometry. Each element: phased-array ultrasound and thermography;
  CT for the Ti transitions. In service: embedded fibre-Bragg strain sensing on the primary rails and columns, so damage shows as
  load redistribution (SCIENCE / INDUSTRY+).
- **Robotic installation and replacement.**
  - Cassettes and members are the replaceable units, with every joint bolted at the Ti end (no structural bond made in service).
  - The largest replaceable unit and its handling envelope are OPEN; they need PSA's connection architecture (joints4).
  - R9-A stops and the R9-D sleeve are also replaceable units.

## 7. What is required beyond today

| Need | Gap | Class |
| --- | --- | --- |
| 550-750 t of HM fibre | supplier HM output is the bottleneck | INDUSTRY+ |
| 29 m HM compression tubes made in vacuum or low g | no precedent at that length in HM | INDUSTRY+ |
| Out-of-autoclave cure in a lunar yard, with allowables generated there | process and allowables chain off-Earth | INDUSTRY+ |
| 3,800 transitions with fatigue life under the mission thermal history | life data at the zone temperature ranges | OPEN (cycle history) |
| Drive radiation life of aft CFRP | depends on Fiji Drive shielding | OPEN (FDA) |

None of these needs new physics, so MAT2 needs **no fictional technology delta**. It needs industrial scale and an off-Earth
qualification chain. Track F may assume both as established at Wayfarer's construction, as long as they are named; a technology-register
entry is proposed as a manufacturing capability, not a material property. The owner's rule stands: today's capacity is no reason to
drop the architecture.

Sources:
- [CompositesWorld, ATA 2025 carbon fibre market report](https://www.compositesworld.com/news/ata-2025-global-carbon-fiber-composites-market-report-documents-record-demand)
- [NASA MSFC composite manufacturing robot](https://www.nasa.gov/technology/manufacturing-materials-3-d-printing/robotic-manufacturing-system-will-build-biggest-composite-rocket-parts-ever-made-2)
- [Rocket Lab AFP machine](https://3dprintingindustry.com/news/3d-printing-worlds-largest-carbon-composite-rocket-on-rocket-labs-90-ton-3d-printer-233751/)
