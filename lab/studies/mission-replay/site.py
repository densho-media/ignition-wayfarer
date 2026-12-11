"""What the website's mission replay page (tools/story_mission.py, engineering/mission/) shows of the DPA-4 study. Standard library only.

Returns the committed results/dpa4.json (written by replay.py) with its page contract. It fails, and stops the site build, when the
result is older than its inputs (replay.py, the DPA-1 model and results, the DPA-2 and DPA-3 results, the released Fiji ledger and the
dust-impacts imports). It never runs the model.

    python3 lab/studies/mission-replay/site.py --json
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def inputs_hash():
    """The same file list as replay.inputs_hash(), without importing the model."""
    h = hashlib.sha256()
    for p in [HERE / 'replay.py', ROOT / 'lab/studies/directional-protection/model.py', ROOT / 'lab/studies/directional-protection/results/dpa1.json',
              ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json', ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json',
              ROOT / 'data/architecture/fiji_crown.json', *sorted((ROOT / 'lab/studies/dust-impacts/imports/vertex_2_6_874dca7').glob('*.py'))]:
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def story():
    d = json.loads((HERE / 'results/dpa4.json').read_text())
    if d.get('inputs_hash') != inputs_hash():
        raise SystemExit('mission-replay: results/dpa4.json is stale; run python3 lab/studies/mission-replay/replay.py')
    d['contract'] = 'WF_MISSION_REPLAY'
    return d


if __name__ == '__main__':
    if '--json' in sys.argv:
        print(json.dumps(story(), separators=(',', ':')))
