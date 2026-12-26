"""Invariants of the visibility lists: they come back as written, and lists that do not fit never reach the game."""
import base64
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
import unittest.mock
import zlib

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('visibility', ROOT / 'tools/visibility.py')
visibility = importlib.util.module_from_spec(spec)
spec.loader.exec_module(visibility)

SURVEY = {'managed': [0, 1, 2, 9], 'model_key': 'm', 'outside_box_m': [-1, -1, -1, 2, 2, 2], 'helm_centre_m': [0, 0, 0], 'screens_within_m': 1.0,
          'places': {'STATIONARY 0 0 0': {'frame': 'STATIONARY', 'voxels': [[0, 0, 0]]},
                     'STATIONARY 9 0 0': {'frame': 'STATIONARY', 'voxels': [[20, 0, 0], [21, 0, 1]]},
                     'R room 1': {'frame': 'R', 'voxels': [[4, -5, 6]]}, 'R room 2': {'frame': 'R', 'voxels': [[5, -5, 6]]}}}
SEEN = {'STATIONARY 0 0 0': {0}, 'STATIONARY 9 0 0': {1, 5}, 'R room 1': {2, 9}, 'R room 2': {2}}
PARTS = 10
SCENE = {'model': 'a', 'scene': 'b', 'moved': [['door', [0.0, 1.5]]]}


def listed_at(lists, frame, voxel):
    """What the game's reader does: None is 'draw everything'."""
    for g in lists['grids']:
        x, y, z = (voxel[i] - round(g['from'][i] / g['voxel_m']) for i in range(3))
        size = g['size']
        if g['frame'] == frame and 0 <= x < size[0] and 0 <= y < size[1] and 0 <= z < size[2]:
            n, = struct.unpack_from('<H', zlib.decompress(base64.b64decode(g['cells'])), 2 * (x + size[0] * (y + size[1] * z)))
            if n:
                row = (lists['parts'] + 7) // 8
                bits = zlib.decompress(base64.b64decode(lists['bits']))[(n - 1) * row:n * row]
                return {p for p in range(lists['parts']) if bits[p >> 3] >> (p & 7) & 1}
    return None


def write_ship(project, x_m, generator='Blender'):
    (project / 'generated').mkdir(exist_ok=True)
    points = struct.pack('<9f', 0, 0, 0, x_m, 0, 0, 0, 1, 0)
    doc = json.dumps({'asset': {'generator': generator}, 'bufferViews': [{'byteLength': len(points)}],
                      'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 3, 'type': 'VEC3'}],
                      'meshes': [{'primitives': [{'attributes': {'POSITION': 0}}]}], 'nodes': [{'name': 'WF_A', 'mesh': 0}]}).encode()
    doc += b' ' * (-len(doc) % 4)
    body = struct.pack('<II', len(doc), visibility.GLB_JSON) + doc + struct.pack('<II', len(points), 0x4E4942) + points
    (project / 'generated/wayfarer_docked.glb').write_bytes(b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body)


class Lists(unittest.TestCase):
    def packed(self, **more):
        return visibility.pack(SURVEY, SEEN, {1}, PARTS, SCENE, **more)

    def test_lists_come_back_as_written(self):
        lists = self.packed()
        self.assertEqual(listed_at(lists, 'STATIONARY', (20, 0, 0)), {1})
        self.assertEqual(listed_at(lists, 'STATIONARY', (21, 0, 1)), {1})
        self.assertEqual(listed_at(lists, 'R', (4, -5, 6)), {2, 9})

    def test_unbaked_and_rejected_places_draw_everything(self):
        self.assertIsNone(listed_at(self.packed(), 'STATIONARY', (21, 0, 0)))
        self.assertIsNone(listed_at(self.packed(), 'STATIONARY', (500, 0, 0)))
        self.assertIsNone(listed_at(self.packed(rejected={'R room 1'}), 'R', (4, -5, 6)))

    def test_eyes_near_the_helm_screens_also_draw_what_the_screens_show(self):
        self.assertEqual(listed_at(self.packed(), 'STATIONARY', (0, 0, 0)), {0, 1})

    def test_places_next_door_share_what_they_see_round_the_ring_and_at_the_hub(self):
        seen = {f'R corridor {i}': {i} for i in range(8)} | {'R room 1': {20}, 'R tube 0': {30}, 'R tube 9': {31}, 'STATIONARY 5 99 99': {40}, 'STATIONARY 9 99 99': {41},
                                                             'STATIONARY 5 0 0': {42}, 'STATIONARY 7 2 1': {43}}
        places = {name: {'voxels': [[0, 0, 0]]} for name in seen} | {'STATIONARY 9 99 99': {'voxels': [[40, 0, 0]]}}
        shared = visibility.with_neighbours(seen, places)
        self.assertEqual(shared['R corridor 0'], {6, 7, 0, 1, 2, 20})
        self.assertEqual(shared['R room 1'], {7, 0, 1, 2, 3, 20})
        self.assertEqual(shared['R tube 0'], {30, 40})
        self.assertEqual(shared['STATIONARY 5 99 99'], {30, 40})
        self.assertEqual(shared['STATIONARY 5 0 0'], {42, 43})
        self.assertEqual(shared['R tube 9'], {31})

    def test_what_a_turning_ring_passes_is_listed_all_round_it(self):
        frames = ['STATIONARY', 'STATIONARY', 'R', 'R']
        seen = {'R room 1': {2, 0}, 'R room 2': {3, 1}, 'R room 3': {2}, 'STATIONARY 0 0 0': {1}}
        places = {name: {'frame': name.split()[0]} for name in seen}
        self.assertEqual(visibility.spread_round_the_ring(seen, places, frames),
                         {'R room 1': {0, 1, 2}, 'R room 2': {0, 1, 3}, 'R room 3': {2}, 'STATIONARY 0 0 0': {1}})


class Staleness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        (self.project / 'generated').mkdir()
        self.lists = self.project / 'baked.json'
        self.lists.write_text(json.dumps(visibility.pack(SURVEY, SEEN, {1}, PARTS, SCENE)))
        self.installed = self.project / visibility.LISTS

    def install(self, now):
        with unittest.mock.patch.object(visibility, 'scene_record', return_value=now):
            return visibility.install(self.project, self.lists, self.tmp.name)

    def test_fitting_lists_are_installed_without_their_record(self):
        self.assertEqual(self.install(SCENE), '')
        self.assertEqual(json.loads(self.installed.read_text()), {k: v for k, v in json.loads(self.lists.read_text()).items() if k != 'drawn_from'})

    def test_rounding_on_another_machine_keeps_them(self):
        self.assertEqual(self.install({**SCENE, 'moved': [['door', [0.0001, 1.4999]]]}), '')

    def test_any_change_removes_installed_lists(self):
        for change in ({'model': 'x'}, {'scene': 'x'}, {'moved': [['door', [0.0, 1.51]]]}, {'moved': [['hatch', [0.0, 1.5]]]}, {'moved': []}):
            with self.subTest(change):
                self.assertEqual(self.install(SCENE), '')
                self.assertNotEqual(self.install({**SCENE, **change}), '')
                self.assertFalse(self.installed.exists())

    def test_the_model_digest_follows_the_mesh_and_not_the_exporter(self):
        digest = lambda *how: write_ship(self.project, *how) or visibility.model_digest(self.project / 'generated/wayfarer_docked.glb')
        self.assertEqual(digest(1.0), digest(1.0, 'another exporter version'))
        self.assertNotEqual(digest(1.0), digest(1.001))

    def test_missing_or_damaged_lists_never_fit(self):
        self.assertNotEqual(visibility.status(self.project / 'none.json', SCENE), '')
        for text in ('{"format"', '[]', '{"format": 0}', '{"format": 1}'):
            self.lists.write_text(text)
            self.assertNotEqual(self.install(SCENE), '')


if __name__ == '__main__':
    unittest.main()
