"""What the website's mission replay page (tools/story_mission.py, engineering/mission/) shows of the DPA-4 study. Standard library only.

Returns the committed results/leg_today.json (the leg on the ship shown today, written by today.py) with its page contract. It fails, and
stops the site build, when that result or results/dpa4.json (the earlier ship, which the films and other studies cite) is older than its
inputs. It never runs the model.

    python3 lab/studies/mission-replay/site.py --json
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import ship_today  # noqa: E402


def inputs_hash():
    """The same file list as replay.inputs_hash(), without importing the model."""
    h = hashlib.sha256()
    for p in [HERE / 'replay.py', ROOT / 'lab/studies/directional-protection/model.py', ROOT / 'lab/studies/directional-protection/results/dpa1.json',
              ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json', ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json',
              ROOT / 'data/architecture/fiji_crown.json', *sorted((ROOT / 'lab/studies/dust-impacts/imports/vertex_2_6_874dca7').glob('*.py'))]:
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def story():
    earlier = json.loads((HERE / 'results/dpa4.json').read_text())
    if earlier.get('inputs_hash') != inputs_hash():
        raise SystemExit('mission-replay: results/dpa4.json is stale; run python3 lab/studies/mission-replay/replay.py')
    d = json.loads((HERE / 'results/leg_today.json').read_text())
    if d.get('inputs_hash') != ship_today.inputs_hash():
        raise SystemExit('mission-replay: results/leg_today.json is stale; run python3 lab/studies/mission-replay/today.py')
    d['contract'] = 'WF_MISSION_REPLAY'
    return d


if __name__ == '__main__':
    if '--json' in sys.argv:
        print(json.dumps(story(), separators=(',', ':')))
