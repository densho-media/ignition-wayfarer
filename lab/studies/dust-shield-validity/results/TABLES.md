# Tables

Written by `validity.py`.

## Against the tests

### Grain broken up

| Prediction | Walls that held | wrongly called failed | Walls that failed | wrongly called safe |
| --- | --- | --- | --- | --- |
| NASA equations | 22 | 13 | 11 | 0 |
| ship rule, LOW | 22 | 8 | 11 | 5 |
| ship rule, NOMINAL | 22 | 15 | 11 | 1 |
| ship rule, HIGH | 22 | 21 | 11 | 0 |

### Bumper too thin for that

| Prediction | Walls that held | wrongly called failed | Walls that failed | wrongly called safe |
| --- | --- | --- | --- | --- |
| NASA equations | 44 | 19 | 66 | 9 |
| ship rule, LOW | 44 | 25 | 66 | 28 |
| ship rule, NOMINAL | 44 | 33 | 66 | 6 |
| ship rule, HIGH | 44 | 38 | 66 | 2 |

## Test range and ship

| Quantity | Tests, lowest | Tests, highest | Ship at 7 km/s | Ship at cruise |
| --- | --- | --- | --- | --- |
| speed_km_s | 3 | 8.06 | 7 | 4,797 |
| energy_per_kg_J | 4.5e+06 | 3.25e+07 | 2.45e+07 | 1.15e+13 |
| grain_mm | 0.18 | 19.1 | 13.8 | 0.177 |
| grain_mass_g | 2.52e-05 | 10.1 | 3.42 | 7.28e-06 |
| energy_J | 0.671 | 267,190 | 83,776 | 83,776 |
| spacing_m | 0.0111 | 0.762 | 2 | 2 |
| spacing_over_grain | 3.48 | 141 | 145 | 11,287 |
| bumper_over_grain | 0.0396 | 3.56 | 0.363 | 28.2 |

## Carried to cruise

| Limit | stops at 7 km/s (mg) | stops at cruise (µg) | grains per leg, LOW dust | NOMINAL dust | HIGH dust |
| --- | --- | --- | --- | --- | --- |
| rule, HIGH damage | 221 | 0.471 | 4,868 | 73,420 | 1.03e+06 |
| rule, as published | 3,419 | 7.28 | 153 | 7,203 | 149,580 |
| rule, LOW damage | 30,775 | 65.5 | 8.22 | 1,028 | 31,987 |
| NASA fit stretched to this shield, same energy | 79,251 | 169 | 2.53 | 393 | 16,464 |
| rule at 7 km/s, then same momentum | 3,419 | 4,990 | 0.0944 | 0.196 | 1,576 |
| NASA fit stretched to this shield, same momentum | 79,251 | 115,650 | 0.0015 | 0.003 | 137 |
