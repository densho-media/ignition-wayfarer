"""Asset reuse of the quick build (#183, src/wayfarer/build/reuse.py): an unchanged input keeps an asset, every kind of changed input rebuilds
what it reaches, and a record that is missing, corrupt or does not match its file keeps nothing. A fixture tree and plain files, no Blender."""
import contextlib
import importlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer/build')]
import reuse

TREE = {
    'data/wayfarer_3d.toml': 'a = 1\n',
    'src/wayfarer/fx_formula.py': 'def radius_m():\n    return 2\n',
    'src/wayfarer/fx_registry.py': 'BUILDERS = []\ndef builder(f):\n    BUILDERS.append(f)\n    return f\n',
    'src/wayfarer/fx_rig_only.py': 'MASS = 1\n',
    'src/wayfarer/fx_rig.py': 'import fx_formula\nimport fx_rig_only\n',
    'src/wayfarer/build/build.py': 'import fx_rig\n',
    'src/wayfarer/build/common.py': '',
    'src/wayfarer/build/reuse.py': '',
    'src/wayfarer/components/fx_drive.py': 'import fx_formula\nCOLOR = 1\ndef drive():\n    return fx_formula.radius_m()\ndef unused():\n    return 1\n',
    'src/wayfarer/components/fx_hull.py': 'import fx_drive\ndef hull():\n    return fx_drive.COLOR\n',
    'src/wayfarer/components/fx_drone.py': 'def drone():\n    import fx_drive\n    return 5\n',
    'src/wayfarer/detail/pack_fx.py': 'from fx_registry import builder\n@builder\ndef trim():\n    return 7\n',
}
MODULES = [Path(rel).stem for rel in TREE if Path(rel).stem.startswith(('fx_', 'pack_fx'))]
ASSETS = {'drive': 'fx_drive', 'hull': 'fx_hull', 'drone': 'fx_drone', 'trim': 'pack_fx'}
ALL = {*ASSETS, 'vehicle', 'rig'}


class Reuse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name).resolve(); self.path = list(sys.path)
        for rel, text in TREE.items():
            path = self.root/rel; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)
        sys.path[:0] = [str(self.root/folder) for folder in reuse.SEARCH_DIRS]
        self.assertEqual(self.build(), ALL)

    def tearDown(self):
        sys.path[:] = self.path; self.forget(); self.tmp.cleanup()

    def forget(self):
        for name in MODULES:
            sys.modules.pop(name, None)
        importlib.invalidate_caches()

    def build(self, keep=True, tool='Blender 5', during=None):
        """One build of the fixture ship, as build.py runs it; returns the outputs that were built."""
        self.forget(); sys.dont_write_bytecode, before = True, sys.dont_write_bytecode
        try:
            sources = reuse.Sources(self.root); sources.read_data(self.root, tool)
            build = reuse.Build(self.root, sources, reuse=keep)
            with contextlib.redirect_stdout(io.StringIO()), build.tracing(lambda: [importlib.import_module(m) for m in ASSETS.values()]):
                for name, module in ASSETS.items():
                    build.output(self.root/f'{name}.blend', lambda: self.write(name, getattr(sys.modules[module], name)()))
                    if during:
                        during()
                build.output(self.root/'vehicle.blend', lambda: self.write('vehicle', 0), entries=['src/wayfarer/build/build.py'])
                build.computed(self.root/'rig.blend', 'src/wayfarer/fx_rig.py', lambda: self.write('rig', 0))
        finally:
            sys.dont_write_bytecode = before
        self.assertEqual(len(build.built) + len(build.reused), len(ALL))
        return {Path(rel).stem for rel in build.built}

    def write(self, name, value):
        (self.root/f'{name}.blend').write_text(f'{name} {value}')

    def edit(self, rel, old, new):
        path = self.root/rel; text = path.read_text(); self.assertIn(old, text); path.write_text(text.replace(old, new))

    def test_unchanged_inputs_keep_everything_and_a_clean_build_never_does(self):
        self.assertEqual(self.build(), set())
        self.assertEqual(self.build(keep=False), ALL)

    def test_each_edit_rebuilds_what_it_reaches(self):
        for rel, old, new, expected in (
                ('src/wayfarer/components/fx_drone.py', 'return 5', 'return 6', {'drone'}),
                ('src/wayfarer/components/fx_drive.py', 'radius_m()', 'radius_m()+1', {'drive'}),
                ('src/wayfarer/components/fx_drive.py', 'COLOR = 1', 'COLOR = 2', {'drive', 'hull'}),
                ('src/wayfarer/detail/pack_fx.py', 'return 7', 'return 8', {'trim', 'rig'}),
                ('src/wayfarer/fx_rig_only.py', 'MASS = 1', 'MASS = 2', {'vehicle', 'rig'}),
                ('src/wayfarer/fx_formula.py', 'return 2', 'return 3', ALL),
                ('src/wayfarer/build/common.py', '', '# shared\n', ALL-{'rig'}),
                ('data/wayfarer_3d.toml', 'a = 1', 'a = 2', ALL)):
            with self.subTest(rel=rel, new=new):
                self.edit(rel, old, new)
                self.assertEqual(self.build(), expected)
                self.assertEqual(self.build(), set())
        self.assertEqual((self.root/'hull.blend').read_text(), 'hull 2')
        self.assertEqual((self.root/'drive.blend').read_text(), 'drive 4')

    def test_added_data_a_new_pack_and_another_blender_rebuild_everything(self):
        (self.root/'data/added.toml').write_text('b = 1\n')
        self.assertEqual(self.build(), ALL)
        (self.root/'src/wayfarer/detail/pack_added.py').write_text('EXTRA = 1\n')
        self.assertEqual(self.build(), ALL)
        self.assertEqual(self.build(tool='Blender 6'), ALL)

    def test_a_missing_or_altered_asset_is_built_again(self):
        (self.root/'drive.blend').unlink(); (self.root/'hull.blend').write_text('hand edit')
        self.assertEqual(self.build(), {'drive', 'hull'})

    def test_a_missing_or_corrupt_record_keeps_nothing(self):
        for text in (None, '{truncated', '[]', '{"outputs": 3}', '{"outputs": {"drive.blend": 1}}'):
            with self.subTest(record=text):
                path = self.root/reuse.RECORD; path.unlink()
                if text is not None:
                    path.write_text(text)
                self.assertEqual(self.build(), ALL)

    def test_an_edit_during_the_build_is_not_recorded_as_current(self):
        self.edit('src/wayfarer/components/fx_drone.py', 'return 5', 'return 6')
        self.build(during=lambda: (self.root/'data/wayfarer_3d.toml').write_text('a = 1  # saved while building\n'))
        self.assertEqual(self.build(), ALL)

    def test_a_cached_function_counts_whole(self):
        path = self.root/'src/wayfarer/components/fx_hull.py'
        path.write_text('import functools\n@functools.lru_cache\ndef frames():\n    return 1\ndef hull():\n    return frames()\n')
        (self.root/'src/wayfarer/components/fx_drone.py').write_text('import fx_hull\ndef drone():\n    return fx_hull.frames()\n')
        self.assertEqual(self.build(), {'hull', 'drone'})
        self.edit('src/wayfarer/components/fx_hull.py', 'return 1', 'return 2')
        self.assertEqual(self.build(), {'hull', 'drone'})


class GeneratorSelection(unittest.TestCase):
    def test_every_generator_edit_offers_the_whole_ship_to_the_records(self):
        sys.path[:0] = [str(ROOT/'tools')]
        import checks
        for path in sorted((ROOT/'src/wayfarer/components').glob('*.py')):
            with self.subTest(generator=path.name):
                self.assertEqual(checks.plan(ROOT, [str(path.relative_to(ROOT))])['build_target'], 'all')


if __name__ == '__main__':
    unittest.main()
