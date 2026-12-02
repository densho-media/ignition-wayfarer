"""What the website's Human limits page (tools/story.py, engineering/human-g/) shows of the human-acceleration study. Standard library only.

Returns the committed results/human_g.json (written by model.py) with the page contract. It fails, and stops the site build, when
the result is older than model.py.

    python3 lab/studies/human-acceleration/site.py --json
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def story():
    d = json.loads((HERE / 'results/human_g.json').read_text())
    if d.get('inputs_hash') != hashlib.sha256((HERE / 'model.py').read_bytes()).hexdigest()[:16]:
        raise SystemExit('human-acceleration: results/human_g.json is stale; run python3 lab/studies/human-acceleration/model.py')
    d['contract'] = 'WF_HUMAN_G'
    return d


if __name__ == '__main__':
    if '--json' in sys.argv:
        print(json.dumps(story(), separators=(',', ':')))
