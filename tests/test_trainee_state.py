"""The visitor's apprenticeship state (web/play/trainee-state.js): its behaviour (trainee_state_check.mjs, run by Node) and that every
checkpoint and stop still names something that exists on the site or in the game."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import wos  # noqa: E402

NODE = shutil.which('node')
LIST_CHECKPOINTS = ('const {CHECKPOINTS} = await import(process.argv[1]); console.log(JSON.stringify(CHECKPOINTS.map(c => '
                    '({id: c.id, stops: c.stops, opens: (c.stops.length ? c.stops : [undefined]).map(s => c.open(s))}))))')


@unittest.skipUnless(NODE, 'Node is not installed')
class TraineeState(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.module = Path(folder.name) / 'trainee-state.mjs'
        shutil.copy2(ROOT / 'web/play/trainee-state.js', cls.module)
        shutil.copy2(ROOT / 'web/play/visit.js', folder.name)
        route = (ROOT / 'web/play/trainee-route.js').read_text()
        (Path(folder.name) / 'trainee-route.mjs').write_text(route.replace("'./trainee-state.js'", "'./trainee-state.mjs'"))
        listed = subprocess.run([NODE, '--input-type=module', '-e', LIST_CHECKPOINTS, cls.module.as_uri()], check=True, capture_output=True, text=True)
        cls.checkpoints = {c['id']: c for c in json.loads(listed.stdout)}

    def stops(self, *ids):
        return [s for i in ids for s in self.checkpoints[i]['stops']]

    def test_behaviour(self):
        run = subprocess.run([NODE, '--test', str(ROOT / 'tests/trainee_state_check.mjs')], capture_output=True, text=True,
                             env={**os.environ, 'TRAINEE_STATE_MODULE': str(self.module)})
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_lunar_and_yard_stops_are_the_build_pages_stages_in_order(self):
        trace = tomllib.loads((ROOT / 'lab/studies/assembly-sequence/sequence.toml').read_text())['trace']
        stages = [s['id'] for s in trace['stage']]
        self.assertEqual(self.stops('luna', 'lift', 'harbor', 'yard'), stages[:stages.index('install') + 1])
        self.assertIn(f"FIXTURE_ID = '{trace['component']}'", self.module.read_text())

    def test_inspection_stops_are_the_games_steps(self):
        steps = re.search(r'const STEPS := (\[.*?\])', (ROOT / 'godot/scripts/inspection.gd').read_text()).group(1)
        self.assertEqual(self.stops('inspection'), json.loads(steps))

    def test_inspection_steps_are_worded_as_in_the_game(self):
        labels = r'"?(\w+)"?: ["\']([^"\']+)["\']'
        game = re.search(r'const LABELS := \{(.*?)\}', (ROOT / 'godot/scripts/inspection.gd').read_text(), re.S).group(1)
        page = re.search(r'INSPECTION_LABELS = \{(.*?)\}', (ROOT / 'web/play/trainee-route.js').read_text(), re.S).group(1)
        self.assertEqual(re.findall(labels, page), re.findall(labels, game))

    def test_habitat_stops_are_the_tours_checkpoints(self):
        tour = (ROOT / 'godot/scripts/excursion/tour.gd').read_text()
        fixed = [s for s in self.stops('habitats') if not s.startswith(('SECTOR_', 'LAP_'))]
        self.assertEqual(sorted(fixed), sorted(re.findall(r'\{"id": "(\w+)", "title"', tour)))
        self.assertIn('"SECTOR_" + sid', tour)
        self.assertIn('"LAP_" + "AB"[k]', tour)

    def test_experiments_are_the_registered_simulations(self):
        self.assertEqual(self.stops('experiments'), [slug for slug in wos.SIM_NAME if slug != 'build'])

    def test_every_launcher_start_is_a_button_of_that_page(self):
        for c in self.checkpoints.values():
            for target in c['opens']:
                if target['start']:
                    page = (ROOT / 'web' / target['href'] / 'index.html').read_text()
                    self.assertIn(f'data-start-hash="{target["start"]}"', page, c['id'])


if __name__ == '__main__':
    unittest.main()
