<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE; answer: the heat shield stays where it is and becomes clearly visible |
| Question | Can the heat shield move forward, close behind habitat ring A, if heat pumps lift the cooler radiators' heat into the hot loop? |
| Model base | main 5786e6d |
| Open owner questions | None. |
| Review | Results below; owner note 85 (2026-12-27) |

# Heat shield position (owner note 85)

Moving the disc forward puts the WARM (490 K) and LOW (320 K) radiators on the hot side, where they absorb more than they give off.
Their heat then has to be pumped into the 1,800 K loop. `pumps.py` calculates that with real machines at 50 % of the Carnot limit
and writes `results/pumps.json`.

| Loop | Heat | Pump power |
| --- | --- | --- |
| LOW, 320 K (crew, electronics, cryocoolers) | 1.6 MW | 14.7 MW |
| WARM, 490 K | 5.5 MW | 29.4 MW |
| L2, 896 K (cold side of the generators) | 46.1 MW | 93.2 MW |

**No.** LOW and WARM alone need 44 MW, 4.2 times what the generators deliver (10.5 MW). The generators themselves reject at L2: their
turbine inlet is 1,500 K, so they cannot give heat to an 1,800 K loop at all. If a pump stops, the crew loop overheats. The disc therefore stays
between the hot blades and the cooler sections.

**What changes instead (note 85, step 1).** The three foil layers get stepped rims, 0.6 m apart in radius, silver ribs and rims, and gaps that
can be seen from afar. `rims.py` traces what the steps let through (`results/rims.json`):

| Added heat from the shield | Equal rims | Steps of 0.6 m (built) | Steps of 1.2 m |
| --- | --- | --- | --- |
| L2 | 0.092 MW | 0.123 MW | 0.182 MW |
| WARM (sheds 5.5 MW) | 0.075 MW | 0.165 MW | 0.229 MW |
| LOW (sheds 1.6 MW) | 0.050 MW | 0.073 MW | 0.188 MW |
| Habitat ring A | 0.020 MW | 0.066 MW | 0.161 MW |

0.6 m costs the LOW section 1.5 % of its duty. 1.2 m would cost 9 %, so it was not used.
