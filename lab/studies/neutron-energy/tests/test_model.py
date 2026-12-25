import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import model  # noqa: E402


class NeutronEnergy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = model.build()

    def test_committed_result_is_current(self):
        committed = json.loads((model.HERE / 'results/neutron_energy.json').read_text())
        for name, run in self.result['runs'].items():
            self.assertAlmostEqual(run['neutron_share'], committed['runs'][name]['neutron_share'], places=6)

    def test_both_published_shares_are_reproduced(self):
        for name, share in self.result['published'].items():
            self.assertAlmostEqual(self.result['runs'][name]['neutron_share'], share, places=9)

    def test_neutron_lines_add_up_to_the_share(self):
        for run in self.result['runs'].values():
            self.assertAlmostEqual(sum(run['lines'].values()), run['neutron_share'], places=9)

    def test_energy_is_conserved(self):
        for run in self.result['runs'].values():
            self.assertLess(abs(run['residual_share']), 1e-3)

    def test_heat_parts_add_up_to_the_total(self):
        for bases in self.result['heat_per_engine'].values():
            for heat in bases.values():
                self.assertAlmostEqual(heat['neutron_heat_GW'] + heat['xray_heat_GW'] + heat['plasma_heat_GW'], heat['total_heat_GW'], places=6)

    def test_cross_sections_reproduce_the_rate_fit_in_its_range(self):
        for errors in self.result['checks']['reactivity_integral_vs_fit'].values():
            for error in errors.values():
                self.assertLess(abs(error), 0.02)

    def test_uncollided_escape_limits(self):
        self.assertAlmostEqual(model.uncollided_escape(1.01e-3), 1.0 - 0.75 * 1.01e-3, places=5)
        self.assertAlmostEqual(model.uncollided_escape(1000.0), 0.75 / 1000.0, places=8)


if __name__ == '__main__':
    unittest.main()
