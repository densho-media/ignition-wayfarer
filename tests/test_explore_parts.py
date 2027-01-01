"""Explore parts (#161): a part's sheet shows the parameters' own values with their status and a mapped source, and an unknown as OPEN."""
from pathlib import Path
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
import explore_parts  # noqa: E402
import spec as spec_module  # noqa: E402


class ExploreParts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = spec_module.load(ROOT)[0]
        cls.parts = {p['id']: p for p in explore_parts.catalogue(cls.spec)}

    def test_every_value_is_sourced_and_unknowns_stay_open(self):
        source_map = tomllib.loads((ROOT / 'data' / 'source_map.toml').read_text())['sources']
        self.assertEqual(explore_parts.problems(list(self.parts.values()), source_map), [])
        fuel = self.parts['S05']['facts'][0]
        self.assertFalse(fuel['known'])
        self.assertNotIn('text', fuel)
        self.assertEqual(fuel['evidence'], 'open')

    def test_values_are_the_parameters(self):
        crew, _ = self.parts['S04']['facts']
        self.assertEqual(crew['text'], str(self.spec['crew']['rated_occupancy']['value']))
        nozzles, speed = self.parts['S10']['facts']
        self.assertEqual(nozzles['text'], str(self.spec['propulsion']['nozzle_count']))
        self.assertEqual(float(speed['text']), float(self.spec['mission']['target_speed']['value']))

    def test_every_subsystem_is_in_exactly_one_main_system(self):
        inside = sorted(sid for system in explore_parts.main_systems() for sid in system['parts'])
        self.assertEqual(inside, sorted(explore_parts.plain_names()))

    def test_node_runs_cover_exactly_the_classified_nodes(self):
        names = ['a', 'b', 'c', 'd', 'e', 'f']
        runs = explore_parts.node_runs(names, {'b': 'S01', 'c': 'S01', 'd': 'CTX', 'e': ['S01', [1, 0, 0]], 'f': 'S03'})
        decoded = {}
        for sid, flat in runs.items():
            index = 0
            for gap, length in zip(flat[::2], flat[1::2]):
                index += gap
                decoded.update({i: sid for i in range(index, index + length)})
                index += length
        self.assertEqual(decoded, {1: 'S01', 2: 'S01', 4: 'S01', 5: 'S03'})


if __name__ == '__main__':
    unittest.main()
