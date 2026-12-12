"""Invariants of the DUST-5 lab variant (#66; outside CI, like every lab test): the recorded results belong to the pinned inputs, the
candidate stays inside the fixed envelope and keeps the engine removal path and the Lance lane, every fictional layer carries zero
credit, nothing switches under thrust, and the stern meets its combined budget while the parts that cannot are named.

    python3 lab/variants/whole-ship-dust-protection/tests/test_variant.py          (~1 s; the sizing itself: variant.py, ~50 s)
"""
import json
import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import variant as V  # noqa: E402

R = json.loads((HERE / 'results' / 'dws.json').read_text())
ST = json.loads((HERE / 'results' / 'states.json').read_text())
CL = json.loads((HERE / 'results' / 'clearances.json').read_text())
G = R['geometry']


class Inputs(unittest.TestCase):
    def test_results_match_the_pinned_sources(self):
        mb = R['model_base']
        for key, path in (('architecture', V.ARCH), ('dpa1', V.DPA1), ('dpa2', V.DPA2), ('dpa3', V.DPA3), ('dpa4', V.DPA4),
                          ('hcb', V.HCB), ('closure', V.CLOSURE)):
            self.assertEqual(json.loads(Path(path).read_text())['inputs_hash'], mb[key], key)
        self.assertEqual(ST['inputs_hash'], R['inputs_hash'])

    def test_fixed_mission_values_untouched(self):
        d4 = json.loads(V.DPA4.read_text())
        self.assertLessEqual(d4['scenarios'][0]['summary']['max_accel_g'], 0.25)     # the unverified 0.25 g is a ceiling, not a value used
        self.assertLess(abs(R['budgets']['four_burn_change_c']), 1e-3)               # 0.016 c and the four-burn split stand


class Envelope(unittest.TestCase):
    def test_stern_inside_the_390_m_envelope(self):
        c = R['checks']['envelope']
        self.assertTrue(c['ok'])
        self.assertGreater(c['stern_x'], c['envelope_aft_x'])
        self.assertGreaterEqual(c['cowl_aft_face_x'], c['envelope_aft_x'])

    def test_engine_removal_path_and_lance_lane(self):
        self.assertGreater(G['port_r'], R['checks']['engine_ports']['envelope_r'])      # each engine still leaves aft through its port
        self.assertGreater(G['lance_port_r'], R['checks']['lance']['free_lane_r'])
        self.assertGreater(G['cowl']['r_in'], R['checks']['plume']['wide_plume_r_at_cowl'])   # the WIDE display envelope passes the cowl

    def test_segments_avoid_ports_and_overlap_the_skirt(self):
        eng = V.engine_axes(json.loads(V.DPA1.read_text()))
        for sg in V.segments_layout(eng, 11.44):
            for ra, rb, aa, ab in sg['cells']:
                for r, a in ((ra, aa), (rb, ab)):
                    y, z = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
                    # cells are kept by their centre, so the drawn port edge steps up to one 0.25 m cell inside the nominal port:
                    # the engine envelope still clears it by 0.3 m and the Lance lane by more than 0.05 m
                    self.assertGreaterEqual(V.r_engine(eng, y, z, G['stern_x'])[0], R['checks']['engine_ports']['envelope_r'] + 0.3)
                    self.assertGreaterEqual(math.hypot(y, z), R['checks']['lance']['free_lane_r'] + 0.05)
        self.assertLess(G['skirt']['r'][0], V.PV['bands'][-1])                       # the skirt overlaps the Stern Brow edge
        self.assertGreater(G['cowl']['lip_r'], G['port_r'])                          # the lip closes the port margin

    def test_new_parts_clear_the_built_ship(self):
        for group, rows in CL['clearances'].items():
            for r in rows:
                if r['min_clearance_m'] is not None and group != 'cowl_armour':        # the Crown-face facing sits on its face by design
                    self.assertGreater(r['min_clearance_m'], 0.3, (group, r['part'], r['nearest']))


class Budget(unittest.TestCase):
    def test_stern_meets_one_combined_budget(self):
        c = R['criterion']['combined_stern']
        self.assertLessEqual(c['bumper']['events'] + c['target_armour'], 0.1 + 1e-9)
        self.assertAlmostEqual(R['residual']['ref_NOMINAL']['disc'] + R['residual']['ref_NOMINAL']['armoured'], 0.1, places=3)

    def test_uncovered_parts_are_named_not_hidden(self):
        self.assertGreater(R['residual']['ref_NOMINAL']['bores'], 0.1)              # the bores cannot meet any budget
        zones = {u['zone'] for s in ST['states'] for u in s['uncovered']}
        self.assertTrue({'GAP-BOW', 'ENGINE_BORES', 'FLIP_SIDE'} <= zones)
        self.assertLess(R['map']['uncovered_disc_m2'], 10.0)                         # Lance annulus and cell edges only

    def test_recommended_option_is_lightest_fixed_and_inside_the_dust4_band(self):
        o = R['options']
        self.assertLess(o['C37K']['installed_t'], o['C45']['installed_t'])
        self.assertLess(o['C37K']['installed_t'], o['D']['installed_t'])
        self.assertLess(o['C37K']['installed_t'], o['U']['installed_t'])
        b = R['budgets']['dust4_band_t']
        self.assertTrue(b['LOW'] <= o['C37K']['installed_t'] <= b['HIGH'])
        self.assertLess(R['radiator']['hot_view_blocked']['C37K'], R['radiator']['hot_view_blocked']['C45'])


class States(unittest.TestCase):
    def test_every_fiction_layer_has_zero_credit(self):
        for s in ST['states']:
            for f in s['fiction']:
                self.assertEqual(f['credit'], 0, (s['id'], f['layer']))

    def test_eight_states_and_no_plume_mode_change_under_thrust(self):
        ids = [s['id'] for s in ST['states']]
        self.assertEqual(ids, ['STOWED', 'ACCELERATION', 'COAST', 'SURVEY', 'FLIP', 'BRAKING', 'ENGINE_OUT', 'POWER_LOSS'])
        burning = [s for s in ST['states'] if any(p != 'OFF' for p in s['mechanisms']['plumes'])]
        for s in burning:
            self.assertIn('LATCHED', s['mechanisms']['l4'], s['id'])                 # the L4 mode is latched while the engines burn

    def test_power_loss_keeps_the_passive_stern(self):
        pl = next(s for s in ST['states'] if s['id'] == 'POWER_LOSS')
        acts = {l['layer'] for l in pl['layers'] if l['cell'] == 'A'}
        self.assertTrue({'L02', 'L03'} <= acts)
        self.assertEqual(pl['fiction'], [])


if __name__ == '__main__':
    unittest.main()
