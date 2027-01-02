import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import ship_glances   # noqa: E402

CLOSE = 1e-4


def same(now, kept):
    if isinstance(now, dict):
        return list(now) == list(kept) and all(same(now[k], kept[k]) for k in now)
    if isinstance(now, list):
        return len(now) == len(kept) and all(map(same, now, kept))
    return math.isclose(now, kept, rel_tol=CLOSE) if isinstance(now, float) else now == kept


class SampleMoments(unittest.TestCase):
    def test_every_moment_is_what_the_ship_state_gives(self):
        self.assertTrue(same(ship_glances.made(), json.loads(ship_glances.OUTPUT.read_text())), 'run python3 src/wayfarer/ship_glances.py')


if __name__ == '__main__':
    unittest.main()
