"""The repair of Godot's generated JavaScript (web_play.reuse_deleted_graphics_names) on a stand-in with the replaced text: a deleted
object's number is used again, 0 and numbers already free are never handed out, and any other text stops the build."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools')]
import web_play  # noqa: E402

TABLES = web_play.ENGINE_REUSED_TABLES
ENGINE_JS = ('var GL={counter:1,' + ','.join(f'{t}:[]' for t in TABLES)
             + ',getNewId:table=>{var ret=GL.counter++;for(var i=table.length;i<ret;i++){table[i]=null}return ret}};'
             + 'var remove={' + ','.join(f'{t}:id=>{{GL.{t}[id]=null}}' for t in TABLES) + '};')
USE = '''
const make = table => { const id = GL.getNewId(GL[table]); GL[table][id] = {}; return id; };
const seen = {};
for (const table in remove) {
  const first = make(table), second = make(table);
  remove[table](0); remove[table](first); remove[table](first);
  const third = make(table), fourth = make(table);
  seen[table] = { reused: third === first, distinct: new Set([second, third, fourth]).size === 3 && fourth !== 0 };
}
console.log(JSON.stringify(seen));
'''


class ReuseDeletedGraphicsNames(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.engine = Path(tmp.name) / 'wayfarer.js'

    def repaired(self, text):
        self.engine.write_text(text)
        web_play.reuse_deleted_graphics_names(self.engine)
        return self.engine.read_text()

    @unittest.skipUnless(shutil.which('node'), 'needs Node.js')
    def test_a_deleted_objects_number_is_used_again_and_never_twice(self):
        run = subprocess.run(['node', '-e', self.repaired(ENGINE_JS) + USE], capture_output=True, text=True, timeout=60, check=True)
        self.assertEqual(json.loads(run.stdout), {t: {'reused': True, 'distinct': True} for t in TABLES})

    def test_changed_or_repeated_engine_text_stops_the_build(self):
        for text in (web_play.ENGINE_NEW_NAME, *(f'GL.{t}[id]=null' for t in TABLES)):
            for changed in (ENGINE_JS.replace(text, text.replace('=', ' = ', 1)), ENGINE_JS + text):
                with self.subTest(changed[-60:]), self.assertRaisesRegex(ValueError, 'Godot changed its generated JavaScript'):
                    self.repaired(changed)
                self.assertEqual(self.engine.read_text(), changed)


if __name__ == '__main__':
    unittest.main()
