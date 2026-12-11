"""DPA-5 film checks (not part of the pipeline): python3 lab/studies/mission-replay/tests/test_film.py

The film adds no number: its shots cover the DPA-4 display clock without gaps, the ship turns exactly once (0 to -180 deg) during the
flip span with the velocity fixed, the illustrative dust stops when the ship is at rest, and the totals on the end card are the study's."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'film'))
import shots as S  # noqa: E402


class DPA5(unittest.TestCase):
    def test_shots_cover_timeline(self):
        S.check()
        self.assertEqual(S.FRAMES, round(S.END_S * S.FPS) + 1)

    def test_turn_only_in_flip(self):
        flip = next(s for s in S.FILM['spans'] if s['phase'] == 'FLIP')
        k = [d for m, d in S.FILM['knots']]
        i = [s['phase'] for s in S.FILM['spans']].index('FLIP'); d0, d1 = k[i], k[i + 1]
        for (f, y), r in zip(S.yaw_track(), S.ROWS):
            t = r['display_s']
            if t < d0 - 1e-9:
                self.assertAlmostEqual(y, 0.0, places=6)
            if t > d1 + 1e-9:
                self.assertAlmostEqual(y, -180.0, places=3)
        ys = [y for _, y in S.yaw_track()]
        self.assertTrue(all(b <= a + 1e-9 for a, b in zip(ys, ys[1:])), 'one monotonic turn')
        self.assertEqual(flip['t1'] - flip['t0'], 300.0)

    def test_dust_rests_with_ship(self):
        off = S.dust_offsets()
        self.assertEqual(off[0][2], 0.0)
        self.assertLess(off[-1][2], 1e-9)
        self.assertAlmostEqual(max(u for _, _, u in off), 1.0, places=3)

    def test_end_card_totals_are_the_study(self):
        hl = json.loads((HERE / 'results' / 'dpa4.json').read_text())['headline']
        first, last = S.ROWS[0], S.ROWS[-1]
        self.assertAlmostEqual(first['mass_t'] - last['mass_t'], hl['propellant_t'], delta=1.0)
        self.assertAlmostEqual(last['exposure_nominal']['stern_disc'], hl['stern_disc'], places=2)
        self.assertEqual(S.FILM['inputs_hash'], json.loads((HERE / 'results' / 'dpa4.json').read_text())['inputs_hash'])


if __name__ == '__main__':
    unittest.main()
