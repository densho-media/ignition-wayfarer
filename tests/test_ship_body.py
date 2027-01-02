"""#444: the numbers the game flies engine, blades and power with are the ship state's own; its flight is the native `ship_body` check."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'tools')]
import ship_body
import ship_state

BODY = json.loads(ship_body.OUTPUT.read_text())


def alike(a, b):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(alike(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(map(alike, a, b))
    return math.isclose(a, b, rel_tol=1e-9) if isinstance(a, float) else a == b


class ShipBody(unittest.TestCase):
    def test_file_matches_the_ship_state(self):
        made = ship_body.package(ship_state.joined_parts(), json.loads(ship_state.OUTPUT.read_text()))
        self.assertTrue(alike(json.loads(json.dumps(made)), BODY), 'run python3 src/wayfarer/ship_body.py')

    def test_the_hot_loop_proof_loses_no_heat(self):
        heat, blades = BODY['heat'], BODY['blades']
        for row in BODY['proof']['hot_loop']:
            loop = ship_state.vf.HotLoop(heat, blades)
            loop.put_back(row['after'])
            self.assertLess(abs(loop.unaccounted_J()), 1e-9*loop.given_J)
        self.assertTrue(BODY['proof']['hot_loop'][-1]['after']['frozen'])


if __name__ == '__main__':
    unittest.main()
