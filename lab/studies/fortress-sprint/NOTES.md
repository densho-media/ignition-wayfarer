<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Project FORTRESS (FD-S2): what would 3 G held for days take on the released WSI-1.1 ship, which advances close it, and what do they cost elsewhere? |
| Model base | main 01e395b (WSI-1.1, d4fbf6e) |
| Open owner questions | None blocking (Project FORTRESS mandate 2026-12-02, continued 2026-12-05). |
| Review | this note; the operating envelope is shown on Human limits and in the flight simulation |

# fortress-sprint: notes

Project FORTRESS, the open delta FD-S2 (TODO section X), worked through the Science Baseline / Fiction Delta steps. `model.py` writes
`results/sprint.json`. It changes no geometry and adopts nothing into WSI-1.1.

## 1. The limit

The canon drive gives 21.8 MN at 209 TW of jet power: 0.14 G at departure (16,356 t) and 0.37 G at the end. 3 G at departure needs
481 MN, **22 times the drive** (8 times at the end). The power system (drive package 250 t, hot loop, manifolds and radiators 716 t)
delivers 216 MW of jet power per kilogram. At that specific power a 3 G power system would weigh 131 % of the ship.

## 2. Where the gap is

The jet energy of a burn does not depend on the acceleration: the same propellant gives the same delta-v whether it takes 37 days or
two. **Sustained G is a power and heat problem only**, not a propellant problem. For a mission of n burns of dv at constant
acceleration a the departure mass is m0 = m_rest R^n / (1 - (a ve / 2 alpha) R^n - f_t (R^n - 1)), R = exp(dv / ve). It closes only
while the power term stays below one.

## 3. Alternatives

| Architecture | Result |
| --- | --- |
| A vessel the canon drive pushes at 3 G | 740 t: 13 % of Wayfarer's dry ship. Not Wayfarer. |
| The surge trade (FD-S1) held for a day | three times the ship in reaction mass per day |
| Any exhaust velocity at the canon specific power | none closes the mission |
| 3 G only near the end of the mission | still 8 times the drive |
| A different exhaust velocity | the canon 19.2 Mm/s is already the value that needs the least specific power (n dv) |

## 4. The required advance

The mission at 3 G closes at 1.25 times the WSI-1.1 departure mass (20.4 kt, including the 253 t braced core for 3 G from fortress-wsi)
with a power system of **12.7 times the canon specific power**: 2.1 kt delivering 5.8 PW of jet power (7.2 PW fusion). 1.5 G for whole
burns needs 6 times. The bare closure limit (infinite ship) is 767 MW/kg, 3.5 times canon.

## 5. Fiction Deltas (declared; the smallest set found)

The factor is split between heat rejection (thermal mass per jet watt falls with T^4 and with the absorbed fraction) and the drive:

| Blade temperature | Absorbed fraction | Thermal gain | Drive power density needed |
| --- | --- | --- | --- |
| 2,600 K | 4e-5 (canon) | 4.4x | does not close |
| 2,600 K | 2e-5 | 8.7x | does not close |
| **2,600 K** | **1e-5** | **17x** | **7.2x** |
| 2,600 K | 5e-6 | 35x | 4.5x |

Adopted for the sprint tier: **FD-S2a** a drive delivering 7.2 times the canon jet power per kilogram of drive; **FD-S2b** refractory blades at 2,600 K on a pressurised lithium loop (today's
hot loop runs at 1,800 K; carbon sublimes near 3,900 K); **FD-S2c** an absorbed fraction of 1e-5, four times the canon 4e-5, which the
Vertex studies already found no mechanism for. FD-S2c is the weakest link: it is SPECULATIVE on top of a canon value that is itself
an open problem.

## 6. What it changes elsewhere

- Structure: the braced core for 3 G, +253 t (fortress-wsi). The departure mass rises to about 20.4 kt.
- Heat: 289 GW absorbed at the canon fraction would need to be rejected; at 1e-5 and 2,600 K it is 72 GW.
  The shadow shield and the L2 section see neutrons and photons in proportion to the fusion power: 28 times today.
- Propellant per tonne of ship: unchanged. Crew: a Burn Stack crew lying down (natural limit for a week lying 1.86 G, stack 5.2 G).
- What it buys: each burn takes about 2 days instead of 37 to 15; over the four burns the mission is about 100 days shorter on a
  journey of years. **The value of sustained 3 G is operational (response, intercept, escape), not mission time.**
- With that power system a higher exhaust velocity would shrink the ship further (twice the canon ve: 10.5 kt). The exhaust velocity is
  a canon value (64!B9), so this is recorded, not adopted.

## 7. Conditional IGNITION feasibility and the operating envelope (FORTRESS authority)

- **WSI-1.1 (production):** cruise at the canon drive, 0.14 to 0.37 G. No surge, no emergency: its structure carries 0.19 G full.
- **Fortress-F (research variant of WSI-1.1):** braced core and compartmented farm (fortress-wsi, +831 t dry), surge injector FD-S1
  and its reserve. Cruise at the canon drive; **surge 3 G for up to an hour; emergency 10 G for up to 60 s.** Conditionally feasible on
  FD-S1 alone.
- **Fortress-S (sprint tier):** Fortress-F plus FD-S2a/b/c. **3 G for whole burns (about 2 days each).** Conditionally feasible only
  if all three deltas hold; FD-S2c rests on an unresolved canon value. Declared, not the reference.

Unknowns: drive mass scaling with power (taken linear); blade emissivity at 2,600 K; lithium loop pressure and corrosion at that
temperature; whether the shadow shield survives 28 times the flux.
