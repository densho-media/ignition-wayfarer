<!-- lab entry -->
| Lab entry | |
| --- | --- |
| Kind | Study |
| Status | ACTIVE |
| Question | Do the site's science pages and experiments agree with the ship's formulas and with public sources, and what has to be corrected? (#190, program #182) |
| Model base | main 9866414 |
| Open owner questions | None. |
| Review | `REPORT.md`: the register of corrections and the table of reference cases |

# wayfarer-science-coherence: notes

A study: it reads the pages, the formulas behind them and public sources. Its scripts change none of them; #198 and #248 applied its corrections. It adds no model of its own. Each
reference case puts a closed form or a published value beside the number that the existing owner (`src/wayfarer/`, `data/` or another
study) gives. `REPORT.md` holds the result.

## How to use it

- `python3 lab/studies/wayfarer-science-coherence/check.py --list` prints all cases and entries.
- `python3 lab/studies/wayfarer-science-coherence/check.py` also writes `results/coherence.json` and the report's tables.
- `python3 lab/studies/wayfarer-science-coherence/views.py <built site>` compares the numbers shown on the pages with their owners and with
  each other, and exits 1 on a disagreement. `--write` also writes `results/views.json` and the report's table.
- `python3 -m unittest discover -s lab/studies/wayfarer-science-coherence/tests` runs the study's tests.

What each file holds:

- `cases.py`: the reference cases. A case agrees when the two values are within its stated tolerance.
- `views.py`: the shown numbers, each with its owner and the sentence it stands in. A reworded sentence reads as a disagreement: change
  the pattern with the page.
- `references.toml`: public constants and values, with source, evidence class and how each was checked.
- `register.toml`: the corrections. Each entry quotes the text it is about; `check.py` reports OPEN while that text is still in the
  file and TEXT CHANGED once somebody has edited it.

**When you fix an entry:** change the page or study it names, run `check.py --list`, and delete the entry here once it reads TEXT CHANGED
and its case agrees. A case that differs without an open entry fails the tests, so a new disagreement cannot pass unseen.

## Scope and limits

- Covered: dust, shielding, fusion, ignition, gravity, propulsion, flight, relative speed, the 0.016 c target, energy against damage, and
  gravity against radius. The pages were read as built from the model base. The older engine studies and the human body models were read
  only where these pages quote them.
- Agreement means that the arithmetic and the published physics are right. It does not make the assumed exhaust speed, thrust or drive real.
- Several cases check a formula against its own closed form. They catch wrong units, wrong ships and later regressions, not wrong
  assumptions. The cases with a source other than `mechanics` or `si` are the ones that test against outside data.
- The machine that ran the study could open NASA's report server but not the pages of NIST, NRL, arXiv or IAEA. `references.toml` says
  for each source how far it was checked.
