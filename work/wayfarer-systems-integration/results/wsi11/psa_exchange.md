# PSA exchange for WSI-1.1 (2026-12-03)

- Snapshot structure_line_t double-counted the casing and both rotating ring structures (PSA-owned bodies); fixed in wsi11.py. R3 not double-counted.
- SH-03 (PSA 21:44Z / 21:50Z): shelter shear path = 24 links r 0.30 x 30 mm at X 83.03 (~8 t) + 6 open spokes at X 81.43 (Al-Li r 0.30 x 30 mm,
  ring r 3.66 to spine wall, collar root like SH-02, ~2.4 t; 12 spokes at 30 deg ~4.7 t). Total ~10.4 t replaces the 6.4 t row at CP3.
  WSI fit: spokes at 30+60k deg (between seats at 15+30k), rack at 180 stays, refuge store moves 270 -> 240 (clear of the 270 spoke);
  check with survival_fit at CP3. I-section allowed if it fits the racks better.
- SH-01 saddles: N 2.9 MN, V 5.3 MN, M 12.5 MN m per leg (R3 fitting item). diag:16 / keel:17 portal spans resized by PSA (+0.1 t).
- R9-A stop gap 0.30 m (travel 244 mm + >= 50 mm); PSA recomputes FE travel on the WSI-1.1 closure.
- SH-09 + SH-10 K-braces go to PSA from the CP1 SHA.
- 2026-12-04 PSA 23b015f: hardened record P4_WSI11i2h_byp 1,756.5 t (SH inside, collar:18-20 x1.5 for the SH-03 lateral mode, lambda 2.97).
  WSI decision: keep the booked 1,764.3 + 27.7 + 10.4 t (bounds it by ~33 t; no re-convergence); collar fix and hardened sizes enter production
  with the next structure promotion (TODO A).
