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

**Cruise (canon).** Constant heat-limited thrust, canon exhaust velocity, four burns of 0.016 c.

| Burn | Mass | Days | Acceleration | Natural crew, 8 h a day upright | Verdict |
| --- | --- | --- | --- | --- | --- |
| 1 | 4,300 to 3,349 t | 9.4 | 0.53 to 0.69 G | limit 1.47 G | fits |
| 2 | 3,349 to 2,609 t | 7.3 | 0.69 to 0.88 G | 1.47 G | fits |
| 3 | 2,609 to 2,032 t | 5.7 | 0.88 to 1.13 G | 1.47 G | fits |
| 4 | 2,032 to 1,583 t | 4.4 | 1.13 to 1.45 G | 1.47 G | fits, with no margin |

**Surge (FD-S1: the same jet power into more reaction mass).** At departure mass:

| Manoeuvre | Propellant | Velocity change | Exhaust velocity | Added mass carries the drive heat | Natural crew | Burn Stack crew |
| --- | --- | --- | --- | --- | --- | --- |
| 3 G for 10 min | 22 t | 18 km/s | 3,400 km/s | 14 % | yes | yes |
| 3 G for 1 h | 133 t (3 %) | 108 km/s | 3,400 km/s | 14 % | yes | yes |
| 3 G for a day | 3,200 t (74 %) | 4,660 km/s | 3,400 km/s | 14 % | no | yes |
| 5 G for 10 min | 62 t | 30 km/s | 2,050 km/s | 38 % | no | yes |
| 10 G for 60 s | 25 t | 6 km/s | 1,025 km/s | 152 % | no | yes |
| 10 G for 10 min | 247 t (6 %) | 61 km/s | 1,025 km/s | 152 % | no | no |

**Sprint (3 G for days at the canon exhaust velocity).** At departure it needs 5.6 times the drive: 1.2 PW of jet power, 1.1 GW per
kilogram of dry ship, and 61 GW of heat. The heat alone could be rejected by 120,000 m2 of blades at 1,800 K, or by the present
blades at 2,770 K (carbon near its sublimation limit), or by an absorbed fraction of 7e-6. A vessel of 765 t reaches 3 G on the
canon drive without any of this.

## Findings

1. **The canon mission is flown by natural humans, just.** The acceleration rises as the ship empties. The fourth burn ends at
   1.45 G after 4.4 days; a natural crew working 8 hours a day upright is limited to 1.47 G. Any lighter ship or stronger drive
   crosses that line: the Burn Stack is what gives the mission its margin, even before any 3 G requirement.
2. **Surges are cheap, and the 10 G surge cools itself.** One minute at 10 G costs 25 t and the added reaction mass can absorb
   one and a half times the drive's heat on its way to the nozzle. An hour at 3 G costs 3 % of the ship for 108 km/s.
3. **Hours, not days.** At fixed power a day at 3 G uses three quarters of the ship. "3 G for several days" is not a surge.
4. **Days at 3 G need a different drive, not a different crew.** 5.6 times the power on the same ship. The requirement is
   kept as a quantified gap (GAP-S1), not closed by decree. It buys little: cruise speed arrives in 1.9 days instead of 9.4.
5. **The crew envelope and the ship envelope now meet.** Burn Stack on couches: 9 G for an hour, 19 G for a minute. Ship with
   the Fortress keel: 10 G axial. Surge drive: 10 G for a minute, 3 to 5 G for tens of minutes. These are consistent with each
   other; before this study the three numbers had never been compared.

## Decisions (FORTRESS authority)

- **Acceleration doctrine of the ship, replacing the single 1.5 G number:** cruise up to 1.5 G for days (canon thrust);
  surge 3 G for up to an hour and 5 G for up to ten minutes; emergency 10 G for 60 s, once per cooling cycle; structure
  proofed at 10 G axial. The mandate's "3 G for several days" is revised to "3 G for up to an hour" for the Wayfarer; the
  multi-day case is recorded as the open delta FD-S2 with its price.
- **FD-S1 Surge injector** is adopted as a Fiction Delta at maturity M2: a mass injector downstream of the burn that loads
  stored hydrogen into the magnetic nozzle flow. Needs: momentum mixing without quenching the burn, nozzle currents for a
  heavier, slower flow, tankage for surge mass (300 to 500 t carried as reserve). Fails if mixing is poor (the thrust gain is
  lost, never the conservation laws). Cost: the reserve mass at departure and its tanks.
- **FD-S2 Sprint drive** (1.2 PW) is declared, classed SPECULATIVE, and not adopted for the ship.

## Unknowns

Mixing efficiency of the surge injector (taken as ideal: jet power conserved); how much of the added mass can really be used as
coolant before injection (40 MJ/kg assumed); blade temperature limits; the absorbed fraction 4e-5; thrust ramp rates and the
structural dynamics of a 10 G onset; surge at low tank levels.
