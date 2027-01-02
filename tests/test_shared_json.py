"""#352: a compact package holds exactly its JSON, comes out the same every time, and is refused when its JSON has moved on."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import shared_json  # noqa: E402
import web_play  # noqa: E402

LOOKALIKES = {'whole': 1, 'real': 1.0, 'text': '1', 'yes': True, 'none': None, 'empty': [[], {}, ''], 'minus': [0.0, -0.0],
              'order': [{'a': 1, 'b': 2}, {'b': 2, 'a': 1}], 'twice': [{'m': [1.5, 2.5]}, {'m': [1.5, 2.5]}], 'sign': 'Tür ⚠ "A1"\n'}


def source(value):
    return json.dumps(value, ensure_ascii=False).encode()


class SharedJsonTest(unittest.TestCase):
    def test_unpacks_to_the_same_package(self):
        packages = [source(LOOKALIKES), *((ROOT / 'data/simulations' / name).read_bytes() for name in ('wf_sim_rig.json', 'wf_eva_ops.json'))]
        for raw in packages:
            _, back = shared_json.unpack(shared_json.pack('p.json', raw))
            self.assertEqual(json.dumps(back), json.dumps(json.loads(raw)))

    def test_same_source_same_bytes_and_smaller(self):
        raw = (ROOT / 'data/simulations/wf_sim_rig.json').read_bytes()
        packed = shared_json.pack('wf_sim_rig.json', raw)
        self.assertEqual(packed, shared_json.pack('wf_sim_rig.json', raw))
        self.assertLess(len(packed), len(raw) / 2)

    def test_wide_numbers_when_there_are_many_values(self):
        many = source(list(range(70_000)))
        header, back = shared_json.unpack(shared_json.pack('p.json', many))
        self.assertEqual((header['word_bytes'], len(back), back[-1]), (4, 70_000, 69_999))

    def test_refuses_what_it_would_change(self):
        for raw in (b'{"a": 1.50}', b'{"a": 1, "a": 2}', b'7'):
            with self.assertRaises(ValueError):
                shared_json.pack('p.json', raw)

    def test_the_browser_gets_the_one_form_its_game_reads(self):
        project = Path(tempfile.mkdtemp())
        self.assertIn('generated/wf_sim_rig.shared', web_play.left_out_of_the_browser(project))
        (project / web_play.COMPACT_READER).parent.mkdir()
        (project / web_play.COMPACT_READER).touch()
        self.assertEqual(web_play.left_out_of_the_browser(project), 'generated/manifest_docked.json, generated/wf_sim_rig.json, generated/wf_eva_ops.json, generated/wf_service_log_cases.json, generated/wf_ring_provisions_cases.json, generated/wf_rings_under_way_cases.json')

    def test_stale_and_damaged_files_are_named(self):
        folder = Path(tempfile.mkdtemp())
        path = folder / 'wf_eva_ops.json'
        self.assertIn('wf_eva_ops.shared', shared_json.stale(path) if path.write_bytes(source({'v': 1})) else '')
        packed = shared_json.pack(path.name, path.read_bytes())
        path.with_suffix('.shared').write_bytes(packed)
        self.assertEqual(shared_json.stale(path), '')
        path.with_suffix('.shared').write_bytes(packed[:-1])
        self.assertIn('expected', shared_json.stale(path))
        path.with_suffix('.shared').write_bytes(packed)
        path.write_bytes(source({'v': 2}))
        self.assertIn('another', shared_json.stale(path))


if __name__ == '__main__':
    unittest.main()
