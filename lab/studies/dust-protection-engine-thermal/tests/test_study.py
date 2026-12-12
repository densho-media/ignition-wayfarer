"""Invariants of the DUST-7 lab study (#78; outside CI, like every lab test): the recorded results belong to the pinned inputs and a full
run, energy is conserved in every view screen, the fixed program values are untouched, nothing gets protection credit, and the findings
the report rests on still hold.

    python3 lab/studies/dust-protection-engine-thermal/tests/test_study.py          (~1 s; the screen itself: study.py, ~40 s)
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import study as S  # noqa: E402

R = json.loads((HERE / 'results' / 'det.json').read_text())


class Inputs(unittest.TestCase):
    def test_pinned_sources_and_full_run(self):
        self.assertEqual(R['model_base']['dws'], S.PINS['dws'])
        self.assertEqual(R['model_base']['dpa2'], S.PINS['dpa2'])
        self.assertEqual(R['inputs_hash'], S.digest([S.DWS, S.DPA2, S.FDA5, S.FIJI, HERE / 'study.py', S.ROOT / 'src/wayfarer/fiji_crown.py']))
        self.assertEqual(R['rays']['mode'], 'full')

    def test_fixed_values_untouched(self):
        self.assertEqual(R['params']['ceiling_K']['value'], 2400.0)
        dws = json.loads(S.DWS.read_text())
        self.assertEqual(dws['geometry']['stern_x'], -186.0)          # the #66 candidate is read, never changed


class Conservation(unittest.TestCase):
    def test_every_ray_lands_somewhere(self):
        for key, res in R['view'].items():
            for src in ('column', 'crown_rim', 'shield_rim', 'plume'):
                self.assertAlmostEqual(sum(res[src]['shares'].values()), 1.0, places=6, msg=(key, src))

    def test_binned_hits_match_totals(self):
        for key, res in R['view'].items():
            for src in ('column', 'crown_rim', 'shield_rim'):
                binned = sum(sum(b) for b in res[src]['stern_bins'].values())
                self.assertAlmostEqual(binned, res[src]['shares'].get('stern_brow', 0.0), places=9, msg=(key, src))


class Findings(unittest.TestCase):
    def test_stern_shield_sees_the_column_at_every_station(self):
        for key in ('C37K_WIDE', 'AFT_WIDE', 'UMBRA_WIDE'):
            self.assertGreater(R['view'][key]['column']['shares']['stern_brow'], 0.003, key)

    def test_curtain_loss_outruns_any_trip(self):
        t = [x for x in R['thermal']['C37K_WIDE']['stern_trip_survive_s'] if x is not None]
        self.assertLess(max(t), 0.01)                                  # milliseconds against the 1.4 s trip
        self.assertGreater(R['params']['trip_s']['value'], 100 * max(t))

    def test_cowl_inner_edge_above_ceiling_and_fixed_by_r5(self):
        self.assertGreater(R['thermal']['C37K_WIDE']['cowl_T_K_trackF'][0], 2400)
        self.assertLess(R['cowl_alt']['hottest_T_K_trackF'], 2400)
        self.assertGreater(R['cowl_alt']['WIDE']['margin_deg'], R['halo']['WIDE']['margin_deg'])

    def test_cfrp_frame_not_tenable(self):
        self.assertGreater(R['supports']['frame_T_K'], R['params']['cfrp_limit_K']['value'] + 500)
        self.assertGreater(R['sensors']['stern_T_K'][0], R['params']['pvdf_melt_K']['value'])

    def test_exhaust_gives_no_momentum_credit(self):
        self.assertLess(R['bore']['exhaust']['grain_dv_over_v'], 1e-4)

    def test_growth_inside_port_margin(self):
        self.assertLess(R['growth']['port_centre_shift_m'], R['growth']['port_margin_m'])

    def test_eye_table_keeps_interlocks(self):
        rules = ' '.join(R['eye_states']['rules_kept'])
        for must in ('engines off', 'before any burn', 'lid open only', 'fail-stowed', 'no switching under thrust'):
            self.assertIn(must, rules)
        acc = next(r for r in R['eye_states']['rows'] if r['state'] == 'ACCELERATION')
        self.assertIn('before the burn (engines off)', acc['proposed'])


if __name__ == '__main__':
    unittest.main()
