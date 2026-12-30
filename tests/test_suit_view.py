import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SuitView(unittest.TestCase):
    def test_values_called_open_are_unreleased(self):
        telemetry = tomllib.loads((ROOT / 'data/eva_suit.toml').read_text())['telemetry']
        layers = (ROOT / 'godot/scripts/suit/suit_layers.gd').read_text()
        called_open = [key for row in re.findall(r'"open": (\[\[.*?\]\])', layers) for key in re.findall(r'\["(\w+)"', row)]
        self.assertTrue(called_open)
        self.assertEqual([], [key for key in called_open if telemetry[key]['status'] != 'OPEN'])


if __name__ == '__main__':
    unittest.main()
