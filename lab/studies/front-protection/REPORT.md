# Which front stops the dust?

## Answer

Seven long lances carry a thin sacrificial layer 43 m ahead of the Bow Shield and a second one 12 m ahead. The Bow Shield is one
shallow dome, 12 m deep and 30 degrees steep at the rim. On the reference leg about **0.09** harmful grains are expected to get through instead of about **6,700**.
Nothing fictional is counted. The change adds **34 t** of ship and **42 t** of propellant.

Distance does the work. A grain that bursts on the thin layer has 43 m in which to spread, so the shield takes a wide, weak cloud instead of
a needle. The slope of the shield adds little, and the number of lances adds safety rather than stopping power.

The full table is in `TABLE.md`. Every variant uses the same dust, flight and shield rule.

## Why this variant

| Question | Finding | Choice |
| --- | --- | --- |
| How far ahead? | At 10 m about 330 grains still get through, at 43 m about 0.1. | 43 m |
| One lance or seven? | Both stop the same dust. With one lance, its loss is the loss of the layer. With seven, the other six still hold it and the lowest bending frequency only falls from 0.51 to 0.48 Hz. | seven |
| How steep? | 20, 30 and 45 degrees lower the count by 8, 17 and 38 percent, but a full cone makes the ship 394 to 423 m long and the 45 degree shield 41 t heavier. | 12 m deep, which stays at 390 m |
| Cone or dome? | A dome of the same depth lets through 5 percent more grains (0.092 instead of 0.088) and is 4 t lighter. It has no bend, so the same plates fit everywhere. | dome |
| How many layers? | A second layer changes nothing while the first is whole. With one panel of the far layer missing, 200 grains become 0.39. | two |
| Where is the second layer? | On the first lance stage, 12 m ahead, so it needs no mechanism of its own. | 12 m |

## Mass

| Part | t |
| --- | ---: |
| Two layers | 6.0 |
| Their frames | 8.7 |
| Seven lances | 13.2 |
| Growth of the Bow Shield | 6.8 |
| **Added dry mass** | **34.2** |
| Propellant to carry it on the leg | 41.7 |

## Strength and vibration

The lances are sized for 0.56 g along the ship and 0.05 g sideways, times 1.12 for the thrust ramp and 1.4 as reserve. The stress and
buckling reserves are about 40, because stiffness sets the size. The extended lance bends at 0.51 Hz, clear of the ship's own first
frequency of 0.114 Hz at full thrust, and its tip moves 5 cm. The lances would also hold a 1.5 g surge extended, but the flight rule stays
simple: **above 0.56 g, for docking and for spacewalks they are pulled in.** Joint play and wear are not calculated.

## Damage and repair

| Lost | Expected grains if the rest of the leg were flown like this |
| --- | ---: |
| Nothing | 0.09 |
| One panel of the far layer | 0.39 |
| One sixth of the far layer | 32 |
| The whole far layer | 190 |
| Both layers | 127,200 |

A lost panel is urgent but no emergency. Drones lift out the panel and set a spare one. A damaged lance is pulled in and its tip
exchanged; the base stays. A lost sixth is a reason to pull in the lances, repair and fly on with the near layer in the meantime.

## Room for telescopes, guns, docking and drones

- **Telescopes:** swung out past the rim, at least two of the four see every direction ahead, with the lances in or out (`views.py`).
- **Dust guns:** each fires through a door in the shield and one in each layer, closed at rest. The door is wider than the beam. Guns fire
  only along the flight path, with the lances extended, because at cruise speed the dust arrives within 0.4 degrees of it.
- **Docking:** the lances are pulled in. The nearest docking corridor is 73 m away from them.
- **Drones:** the scouts leave through doors in the cover behind the rim and stay at least 11 m clear of the outer beams.
- **Length:** 390 m pulled in, the project's limit. Extended the ship measures 430.5 m.

## Braking tail first

The free ring behind the shield is gone. The **Rim Back Cover** closes the back of the rim, and **Turret Guards** wrap the telescope arms.

| What faces the dust while braking | Expected harmful grains |
| --- | ---: |
| Bare rim | 25 |
| Removed ring | 0.0026 |
| **Rim Back Cover** (2.6 t) | **0.06** |
| Turret Guards with closed lids | 0.006 |
| Telescope windows left open | 0.25 |
| The three openings for the outer beams, if left bare | 1.1 |

The ring stopped more, because it stood farther away. The cover still meets the limit of 0.1 per region, weighs less and leaves the shield
visible. Two conditions belong to it. The end frames of the outer beams must close the three openings, and the telescopes' lids stay shut
while braking. For the whole stern the sum is 0.16.

## What remains a risk

1. **The worst dust still wins.** In the worst dust case about 12,000 grains get through. Only a route around thick dust helps there.
2. **The rule is stretched far beyond its tests.** With harsher damage the count on today's leg is about 270 instead of 0.1; with milder
   damage it is 0.005 (`certainty.py`). The ranking of the variants holds, the numbers are estimates.
3. **There is no reserve.** On today's flight plan the count is 0.111 per leg, slightly above the project's limit of 0.1. More legs add up.
4. **Large pieces go through.** A kilogram at cruise speed tears a hole about 11 m wide into the far layer. Seeing it early and stepping aside is the only answer.
5. **Seeing it early is fiction.** To find a one milligram grain at 10,000 km with its own light the ship would need about 5 million million
   joules for one look (`response.py`). Scouts, telescopes and dust map are therefore marked as future technology and count as zero.

## Reproduce

`python3 lab/studies/front-protection/study.py`, then `braking.py`, `certainty.py`, `response.py` and `views.py`.
