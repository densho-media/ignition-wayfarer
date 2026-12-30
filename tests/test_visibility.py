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


class ChangedShip(unittest.TestCase):
    BEFORE = [f'P{i}' for i in range(PARTS)]
    NOW = ['new', *(n for n in BEFORE if n != 'P9'), 'P9 again']

    def again(self, places, **left_out):
        lists = visibility.pack(SURVEY, SEEN, {1}, PARTS, SCENE, **left_out)
        return visibility.places_again({'places': places}, lists, self.BEFORE, self.NOW, {'P9': ['P9 again']})

    def test_a_kept_file_opens_again(self):
        members, at = visibility.unpack(visibility.pack(SURVEY, SEEN, {1}, PARTS, SCENE))
        self.assertEqual(members[at['R', (4, -5, 6)]], {2, 9})
        self.assertEqual(members[at['R', (5, -5, 6)]], {2})
        self.assertNotIn(('R', (6, -5, 6)), at)

    def test_a_list_follows_its_parts_by_name(self):
        again = self.again({'R room 1': {'frame': 'R', 'voxels': [[4, -5, 6]]}})
        self.assertEqual({self.NOW[p] for p in again['base']['R room 1']}, {'P2', 'P9 again'})
        self.assertEqual(again['fresh'], {})

    def test_eye_positions_without_a_list_are_drawn_in_full(self):
        again = self.again({'R room 1': {'frame': 'R', 'voxels': [[4, -5, 6], [4, -5, 7]]}, 'R room 7': {'frame': 'R', 'voxels': [[9, 9, 9]]}})
        self.assertEqual(again['fresh'], {'R room 1': [[4, -5, 7]], 'R room 7': [[9, 9, 9]]})

    def test_a_new_place_starts_from_the_lists_next_door(self):
        places = {n: {'frame': 'R', 'voxels': [[4, -5, 6]] if i == 1 else [[9, 9, i]]} for i in range(10) for n in [f'R room {i}']}
        base = self.again(places)['base']
        self.assertEqual({self.NOW[p] for p in base['R room 3']}, {'P2', 'P9 again'})
        self.assertEqual(base['R room 5'], set())

    def test_an_unsafe_place_stays_without_a_list(self):
        places = {'R room 1': SURVEY['places']['R room 1'], 'STATIONARY 0 0 0': SURVEY['places']['STATIONARY 0 0 0']}
        self.assertEqual(self.again(places, rejected={'R room 1'})['base'], {})

    def test_what_is_found_again_only_adds_to_a_list(self):
        b = visibility.Bake.__new__(visibility.Bake)
        b.survey = {'places': {n: {'frame': 'R', 'voxels': [[0, 0, 0]]} for n in ('R room 1', 'R room 2', 'R room 9')}}
        b.frames, b.changed, b.base = ['R'] * 9, {8}, {'R room 1': {1}, 'R room 2': {2}, 'R room 9': {3}}
        b.seen = {'R room 1': {4}, 'R room 2': set(), 'R room 9': set()}
        for i in range(10, 20):
            b.survey['places'][f'R room {i}'], b.seen[f'R room {i}'] = {'frame': 'R', 'voxels': [[0, 0, 0]]}, set()
        shared = b.shared()
        self.assertEqual([shared['R room 1'], shared['R room 2'], shared['R room 9']], [{1, 4}, {2, 4}, {3}])
        b.seen['R room 1'] = {4, 8}
        shared = b.shared()
        self.assertEqual([shared['R room 1'], shared['R room 15'], shared['R room 16']], [{1, 4, 8}, set(), {8}])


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
