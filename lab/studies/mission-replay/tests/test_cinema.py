"""Cinematic edition checks (issue #59, not part of the pipeline): python3 lab/studies/mission-replay/tests/test_cinema.py

The cinematic film adds no number either: its shots run from rest to rest on the DPA-4 display clock, the flip is one continuous shot, replays
are labelled and lie inside spans already shown, the dust advances only while the ship moves, and the candidate mass it discloses is the lab
results' own."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE / 'film'))
import shots as S  # noqa: E402
import cinema as C  # noqa: E402


class Cinema(unittest.TestCase):
    def test_rest_to_rest_and_continuous_flip(self):
        C.check()
        main = [s for s in C.SHOTS if not s.get('replay')]
        self.assertEqual(main[0]['d'][0], 0.0)
        self.assertAlmostEqual(main[-1]['d'][1], S.END_S)
        flip = next(s for s in C.SHOTS if s['id'] == 'flip')
        self.assertAlmostEqual(S.yaw_deg(S.lerp_row(flip['d'][0])), 0.0, places=6)      # the whole turn lies inside the one shot
        self.assertAlmostEqual(abs(S.yaw_deg(S.lerp_row(flip['d'][1]))), 180.0, places=3)

    def test_replays_repeat_shown_time(self):
        shown = [s['d'] for s in C.SHOTS if not s.get('replay')]
        for s in C.SHOTS:
            if s.get('replay'):
                self.assertTrue(s['cap'].startswith('Replay'), s['id'])
                self.assertTrue(any(a <= s['d'][0] and s['d'][1] <= b for a, b in shown), s['id'])

    def test_frames_and_dust(self):
        fr = C.frames(); self.assertEqual(len(fr), int(round(C.film_s() * C.FPS)))
        self.assertEqual([f for f, *_ in fr], list(range(1, len(fr) + 1)))
        dt = C.dust_track(); self.assertEqual(len(dt), len(fr))
        self.assertEqual(dt[0][1], 0.0)
        self.assertLess(dt[-1][1], 1e-9)

    def test_candidate_mass_is_the_lab_results(self):
        import make_cinema_film as M
        cd = M.candidates()
        clo = json.loads((ROOT / 'lab/variants/brow-eye-closure/results/closure.json').read_text())['ledger']['net_vs_production_t']['value']
        self.assertEqual(cd['closure_t'], clo)
        self.assertLess(cd['share'], 0.002, 'the candidates stay far below the timeline resolution; otherwise the leg must be re-run')


if __name__ == '__main__':
    unittest.main()
