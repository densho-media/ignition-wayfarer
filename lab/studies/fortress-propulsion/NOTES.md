<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS: what must the drive and the radiators do for cruise, for short high-G surges and for 3 G held for days, and can the crew fly each? |
| Model base | main d6357e9 |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02). |
| Review | this note; the regimes feed the flight chapters of the journey (FX-E) |

# fortress-propulsion: notes

Project FORTRESS package FX-S3 (TODO section X). A study: `model.py` reuses the drive relations of `fortress-envelopes` and the
crew model of `human-acceleration`, writes `results/propulsion.json`, changes no geometry.

## Science Baseline

The canon drive is already the largest declared advance of the ship: 216 TW of jet power on a 1,100 t dry ship is about 200 MW
per kilogram of ship. The best chemical engines reach about 2 MW per kilogram of engine alone, a tested nuclear thermal engine
about 0.15, electric propulsion with its power supply about 0.0001 (recalled values). The drive also keeps only 4e-5 of its
fusion power as heat; the Vertex studies found no mechanism for a fraction that small. Both stay canon here and are named as
deltas, not hidden.

## Three regimes

**Cruise (canon).** Constant thrust at the drive's power cap (21.8 MN), canon exhaust velocity, four burns of 0.016 c, on the
approved WSI-1.1 ship.

| Burn | Mass | Days | Acceleration | Natural crew, 8 h a day upright | Verdict |
| --- | --- | --- | --- | --- | --- |
| 1 | 16,356 to 12,740 t | 36.9 | 0.14 to 0.17 G | limit 1.43 G | fits |
| 2 | 12,740 to 9,924 t | 28.7 | 0.17 to 0.22 G | 1.47 G | fits |
| 3 | 9,924 to 7,730 t | 22.4 | 0.22 to 0.29 G | 1.47 G | fits |
| 4 | 7,730 to 6,022 t | 17.4 | 0.29 to 0.37 G | 1.47 G | fits, four times over |

**Surge (FD-S1: the same jet power into more reaction mass).** At departure mass:

| Manoeuvre | Propellant | Velocity change | Exhaust velocity | Added mass carries the drive heat | Natural crew | Burn Stack crew |
| --- | --- | --- | --- | --- | --- | --- |
| 3 G for 10 min | 332 t (2 %) | 18 km/s | 870 km/s | 2.1 times | yes | yes |
| 3 G for 1 h | 1,994 t (12 %) | 113 km/s | 870 km/s | 2.1 times | yes | yes |
| 3 G for a day | 47,900 t: three times the ship | not possible | 870 km/s | 2.1 times | no | yes |
| 5 G for 10 min | 923 t (6 %) | 30 km/s | 520 km/s | 5.7 times | no | yes |
| 10 G for 60 s | 369 t (2 %) | 6 km/s | 260 km/s | 23 times | no | yes |
| 10 G for 10 min | 3,693 t (23 %) | 67 km/s | 260 km/s | 23 times | no | no |

**Sprint (3 G for days at the canon exhaust velocity).** At departure it needs 22 times the drive: 4.6 PW of jet power and 231 GW of
heat. The heat could be rejected by 440,000 m2 of blades at 1,800 K, or by the present blades at 3,870 K (beyond carbon's
sublimation limit). A vessel of 740 t reaches 3 G on the canon drive without any of this.

## Findings

1. **The canon mission is easy on the crew of the approved ship.** The acceleration rises as the ship empties, from 0.14 G to
   0.37 G at the end of the fourth burn; a natural crew working 8 hours a day upright is limited to about 1.47 G. On the 4.4 kt
   research ship the fourth burn ended at 1.45 G, with no margin; the heavier WSI-1.1 trades that margin back for 105 days of burning.
2. **Surges cost more on a heavy ship, and they cool themselves.** The propellant of a surge grows with the square of the mass: one
   minute at 10 G costs 369 t (27 t on the research ship), an hour at 3 G 12 % of the ship for 113 km/s. The added reaction mass
   can absorb two to twenty times the drive's heat on its way to the nozzle.
3. **Hours, not days.** At fixed power a day at 3 G needs three times the ship's mass in reaction mass. "3 G for several days" is
   not a surge.
4. **Days at 3 G need a different drive, not a different crew.** 22 times the power on the approved ship. The requirement is kept
   as a quantified gap (GAP-S1), not closed by decree. It buys little: cruise speed arrives in 1.9 days instead of 37.
5. **The crew envelope and the ship envelope now meet.** Burn Stack on couches: 8.5 G for an hour, 18 G for a minute. Ship with
   the Fortress keel: 10 G axial. Surge drive: 10 G for a minute, 3 to 5 G for tens of minutes. These are consistent with each
   other; before this study the three numbers had never been compared.

## Decisions (FORTRESS authority)

- **Superseded 2026-12-05 by the envelope per ship in `lab/studies/fortress-sprint` (section 7): on WSI-1.1 the canon drive gives 0.14 to 0.37 G, so the regimes below belong to the Fortress-F research variant.** Earlier wording: **acceleration doctrine of the ship, replacing the single 1.5 G number:** cruise up to 1.5 G for days (canon thrust);
  surge 3 G for up to an hour and 5 G for up to ten minutes; emergency 10 G for 60 s, once per cooling cycle; structure
  proofed at 10 G axial. The mandate's "3 G for several days" is revised to "3 G for up to an hour" for the Wayfarer; the
  multi-day case is recorded as the open delta FD-S2 with its price.
- **FD-S1 Surge injector** is adopted as a Fiction Delta at maturity M2: a mass injector downstream of the burn that loads
  stored hydrogen into the magnetic nozzle flow. Needs: momentum mixing without quenching the burn, nozzle currents for a
  heavier, slower flow, tankage for surge mass (300 to 500 t carried as reserve on the 4.4 kt research ship; on WSI-1.1 one 10 G minute
  alone is 369 t and an hour at 3 G about 2 kt, so the reserve sets how many surges a mission holds, FX-M3). Fails if mixing is poor (the thrust gain is
  lost, never the conservation laws). Cost: the reserve mass at departure and its tanks.
- **FD-S2 Sprint drive** (4.6 PW on WSI-1.1, 1.2 PW on the research ship) is declared, classed SPECULATIVE, and not adopted for the ship.

## Unknowns

Mixing efficiency of the surge injector (taken as ideal: jet power conserved); how much of the added mass can really be used as
coolant before injection (40 MJ/kg assumed); blade temperature limits; the absorbed fraction 4e-5; thrust ramp rates and the
structural dynamics of a 10 G onset; surge at low tank levels.
