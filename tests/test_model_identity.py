"""EC-4 model identity: a geometry change gives a new identity, a non-geometry change keeps it, and a model picture of another model
fails the freshness check unless it names the configuration it shows."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import model_identity  # noqa: E402

BEFORE_TABS_MOVED = ROOT / 'references/baseline_ec1_reconciled_105_viewer'
AFTER_TABS_MOVED = ROOT / 'references/baseline_ech_low_tabs_111'


def thumbs(digest, **model):
    return {'thumbs': {'ship-side': {'class': 'MODEL', 'model': {'identity': {'baseline': 'b', 'digest': digest}, **model}},
                       'sim-dust': {'class': 'SIM'}}}


class ModelIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fingerprint = json.loads((AFTER_TABS_MOVED / 'geometry_fingerprint.json').read_text())

    def test_geometry_change_gives_a_new_identity(self):
        self.assertNotEqual(model_identity.baseline_identity(BEFORE_TABS_MOVED)['digest'],
                            model_identity.baseline_identity(AFTER_TABS_MOVED)['digest'])
        moved = copy.deepcopy(self.fingerprint)
        record = next(iter(moved['subsystems/WF_THERMAL.blend']['objects'].values()))
        record['matrix_world'][0][3] += 0.01
        self.assertNotEqual(model_identity.fingerprint_digest(moved), model_identity.fingerprint_digest(self.fingerprint))

    def test_non_geometry_change_keeps_the_identity(self):
        reordered = dict(reversed(list(self.fingerprint.items())))
        self.assertEqual(model_identity.fingerprint_digest(reordered), model_identity.fingerprint_digest(self.fingerprint))

    def test_picture_freshness(self):
        identity = model_identity.baseline_identity(AFTER_TABS_MOVED)
        old = model_identity.baseline_identity(BEFORE_TABS_MOVED)['digest']
        self.assertTrue(model_identity.freshness(thumbs(identity['digest']), identity)['fresh'])
        stale = model_identity.freshness(thumbs(old), identity)
        self.assertFalse(stale['fresh'])
        self.assertEqual([r['state'] for r in stale['pictures']], ['STALE'])
        self.assertEqual(len(model_identity.problems(stale)), 1)
        self.assertTrue(model_identity.freshness(thumbs(old, historical='EC-1 before EC-H'), identity)['fresh'])
        unrecorded = {'thumbs': {'ship-side': {'class': 'MODEL'}}}
        self.assertEqual(model_identity.freshness(unrecorded, identity)['pictures'][0]['state'], 'UNRECORDED')

    def test_a_new_suit_makes_the_pictures_of_people_stale(self):
        crew = {'human': {'newcomer': {'stature': 1.7}}, 'outfit': {}, 'crew_palette': {'panel': '#1F4E79'}, 'actions': {'walk_speed_m_s': 1.2}}
        recoloured = {**crew, 'crew_palette': {'panel': '#7A1F1F'}}
        faster = {**crew, 'actions': {'walk_speed_m_s': 1.4}}
        before, after = (model_identity.figure_digest(c, {}, []) for c in (crew, recoloured))
        self.assertNotEqual(before, after)
        self.assertEqual(before, model_identity.figure_digest(faster, {}, []))
        pictures = {'thumbs': {'sim-flight': {'class': 'SIM', 'figure': before}, 'sim-dust': {'class': 'SIM'}}}
        identity = {**model_identity.baseline_identity(AFTER_TABS_MOVED), 'figure': before}
        self.assertTrue(model_identity.freshness(pictures, identity)['fresh'])
        stale = model_identity.freshness(pictures, {**identity, 'figure': after})
        self.assertEqual([(r['picture'], r['state']) for r in stale['pictures']], [('sim-flight', 'STALE')])
        self.assertEqual(len(model_identity.problems(stale)), 1)


if __name__ == '__main__':
    unittest.main()
