"""DUST-2 (#63) inventory: source pins hold, the committed outputs match a rebuild, and the record is complete and credits nothing.

    python3 lab/studies/dust-protection-system/evidence/inventory/tests/test_inventory.py
Lab test, outside CI (owner D-T00-1).
"""
import csv
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import inventory as I  # noqa: E402


class Record(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = I.build()
        cls.E = {e['id']: e for e in cls.r['elements']}

    def test_pins(self):
        for k, (path, pin) in I.SOURCES.items():
            self.assertEqual(json.loads((I.ROOT / path).read_text())['inputs_hash'], pin, path)

    def test_toml_drift_reported(self):
        if self.r['toml']['sha256_16'] != I.TOML_SHA256:
            print(f'\nnote: {I.TOML} changed since {I.MODEL_BASE}; canon statuses were re-read', file=sys.stderr)

    def test_committed_outputs_current(self):
        committed = json.loads((I.HERE / 'inventory.json').read_text())
        fresh = json.loads(json.dumps(self.r))
        committed['toml'].pop('sha256_16')
        fresh['toml'].pop('sha256_16')
        self.assertEqual(committed, fresh, 'run inventory.py')

    def test_required_elements(self):
        names = ' '.join(e['name'] for e in self.r['elements'])
        for word in ('Brow', 'Disruptor', 'Bumper', 'Forward Dust Lance', 'Stern Dust Lance', 'Crown', 'Veil', 'EYE turrets',
                     'EYE/Seraph', 'Emergency awareness', 'L4', 'Protective plume', 'Passive stern'):
            self.assertIn(word, names)

    def test_states_complete(self):
        for e in self.r['elements']:
            self.assertIn(e['released'], I.STANDINGS + [None], e['id'])
            self.assertIn(e['candidate'], I.STANDINGS + [None], e['id'])
            for s in I.STATES:
                if e['released']:
                    self.assertTrue(e['states'].get(s), (e['id'], s, 'released'))
                if e['candidate']:
                    self.assertTrue(I._cell(e, s, 'CANDIDATE'), (e['id'], s, 'candidate'))
            self.assertTrue(e['function'] and e['interfaces'] and e['areas'] and e['evidence'] and e['gates'], e['id'])

    def test_records_kept_apart(self):
        retired = [e['id'] for e in self.r['elements'] if e['candidate'] == 'RETIRES_IN_CANDIDATE']
        self.assertEqual(sorted(retired), ['E09', 'E10'])                       # wells and the local EYE lances
        new = [e['id'] for e in self.r['elements'] if e['released'] is None]
        self.assertEqual(sorted(new), ['E11', 'E12', 'E15', 'E16', 'E17'])
        self.assertEqual(self.E['E15']['candidate'], 'PROPOSED_FD')
        self.assertEqual(self.E['E17']['candidate'], 'OPEN')

    def test_canon_order_covered(self):
        steps = {e['order'] for e in self.r['elements'] if e['order']}
        self.assertEqual(steps, set(self.r['toml']['order']))

    def test_no_efficacy_credit(self):
        text = json.dumps(self.r).lower()
        for banned in ('efficacy":', 'removal_fraction', 'credited": 1', 'effectiveness": 0.'):
            self.assertNotIn(banned, text)
        for e in self.r['elements']:
            if e['layer'] == 'FIELD':
                self.assertTrue(any('OD-018' in g or 'credit' in g or 'OPEN' in g for g in e['gates']), e['id'])

    def test_gap_numbers_traceable(self):
        for g in self.r['gaps']:
            for v in g['numbers'].values():
                self.assertIn(v['inputs_hash'], {h for _, h in I.SOURCES.values()})
                self.assertTrue(isinstance(v['value'], (int, float, list)))
            for eid in g['elements'].split():
                self.assertIn(eid, self.E)
        g = {x['id']: x for x in self.r['gaps']}
        self.assertAlmostEqual(g['GAP-STERN']['numbers']['reference_engine_fronts']['value'], 21.317, places=2)
        self.assertAlmostEqual(g['GAP-STERN']['numbers']['reference_stern_disc']['value'], 61.243, places=2)
        self.assertGreater(g['GAP-STERN']['numbers']['inbound_stern_disc']['value'], 0.1)    # far above the 0.1 rule

    def test_interfaces_referenced(self):
        ids = {i['id'] for i in self.r['interfaces']}
        used = {x.split(' ')[0] for e in self.r['elements'] for x in e['interfaces']}
        for name in ('PROTECTION_STATE', 'DFC_L4_CARRIAGE', 'EYE_TURRET_0j', 'STERN_LANCE', 'BROW_CLOSURE'):
            self.assertIn(name, ids)
            self.assertIn(name, used)

    def test_csv_shapes(self):
        with open(I.HERE / 'states.csv') as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ['id', 'record'] + I.STATES)
        self.assertEqual(len(rows), 2 + 2 * len(self.r['elements']))
        self.assertTrue((I.HERE / 'architecture.svg').read_text().startswith('<svg'))


if __name__ == '__main__':
    unittest.main(verbosity=1)
