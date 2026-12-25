<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Why does the Fusion drive show both 2.9 % and 5.5 % of its energy in neutrons, what heat does each mean, and which should be shown? (#241, program #240) |
| Model base | main c248723 |
| Open owner questions | None. |
| Review | `REPORT.md` |

# neutron-energy: notes

Track R. The study reads the drive's burn and pulse ledger (`lab/studies/fusion-ignition/ledger.py`) and runs them unchanged with other reaction
rates. It changes no ship value, page or result of another study; `REPORT.md` recommends what to show.

- **Fixed:** the target, start temperature, areal density, C1 nozzle, 63 % pickup and radiator share of the published ledger.
- **Changed:** only the reaction rates above the limits of the published fits.
- **Finer time step:** `finer_burn` compiles the ledger's own `burn()` with its step literal replaced, and stops if that literal is no longer there.
- **Not modelled:** neutron transport in the target, fast tritium, the birth energy of neutrons from hot nuclei, compression.
- **Next, as separate work:** rerun the drive ledger and the engine studies that read it with the cross-section rates.
