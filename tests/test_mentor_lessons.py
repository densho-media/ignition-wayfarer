"""The systems engineer's lessons (web/play/mentor-lessons.js): their behaviour (mentor_lessons_check.mjs, run by Node), their numbers against
the ship's own formulas, their component IDs against the current baseline, and the words a visitor may read."""
from pathlib import Path
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src/wayfarer')]
import habitat_ring  # noqa: E402
import mentor_facts  # noqa: E402
import operating_point  # noqa: E402
import spec as ship_spec  # noqa: E402
import thermal_budget  # noqa: E402
import visitor_words  # noqa: E402

NODE = shutil.which('node')
MODULES = ('trainee-state.js', 'mentor-physics.js', 'mentor-lessons.js', 'mentor-facts.json')
LIST_LESSONS = '''
const L = await import(process.argv[1] + '/mentor-lessons.js'), P = await import(process.argv[1] + '/mentor-physics.js');
const f = L.factValues(JSON.parse((await import('node:fs')).readFileSync(new URL(process.argv[1] + '/mentor-facts.json'))));
const lessons = L.LESSONS.map(l => {
  const { min, max, start } = l.control;
  const settings = [min, start, L.nearestSetting(l.control, l.answer(f)), max];
  return { id: l.id, component: l.component, sources: l.sources ?? [], words: [l.title, l.prompt, l.control.label, L.goalText(l, f), l.learned(f), l.onShip, l.why, l.maths,
    ...l.claims.map(c => L.claimText(c, f)), ...settings.map(x => L.attempt(l, x, f).result)], sentence: [l.prompt, l.learned(f), l.why] };
});
const physics = {
  floor_g: P.spinGravity_m_s2(f.ringRate_rpm, f.floorRadius_m) / f.standardGravity_m_s2,
  thrust_N: P.thrust_N(f.jetPower_W, f.exhaustSpeed_m_s),
  propellant_kg: P.propellantFor_kg(f.departureMass_kg, f.cruiseSpeed_m_s, f.exhaustSpeed_m_s),
  radiated_W: P.radiatedHeat_W(f.stefanBoltzmann_W_m2K4, f.radiatorEmissivity, f.radiatorArea_m2, f.radiatorTemperature_K),
  moon_escape_km_s: P.escapeSpeed_m_s(f.moonGm_m3_s2, f.moonRadius_m) / 1000,
  moon_gravity_m_s2: P.gravityAt_m_s2(f.moonGm_m3_s2, f.moonRadius_m),
};
console.log(JSON.stringify({ lessons, physics }));'''
LUNAR_FACT_SHEET = {'moon_escape_km_s': 2.38, 'moon_gravity_m_s2': 1.62}
LONGEST_PASSAGE_WORDS = 60
STORY_WORDS = re.compile(r'\b(tale|captain|chapter|character)\b', re.I)


def current_component_ids():
    baseline = ROOT / json.loads((ROOT / 'references/baselines.json').read_text())['current']
    fingerprint = json.loads((baseline / 'geometry_fingerprint.json').read_text())
    return {item['component_id'] for file in fingerprint.values() for item in file['objects'].values() if item.get('component_id')} \
        | {name for file in fingerprint.values() for name in file['objects']}


class MentorFacts(unittest.TestCase):
    def test_the_numbers_are_the_ships_current_ones(self):
        self.assertEqual(json.loads(mentor_facts.OUTPUT.read_text()), json.loads(json.dumps(mentor_facts.document())),
                         'out of date: run python3 tools/mentor_facts.py')


@unittest.skipUnless(NODE, 'Node is not installed')
class MentorLessons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        for name in MODULES:
            shutil.copy2(ROOT / 'web/play' / name, cls.folder)
        (cls.folder / 'package.json').write_text('{"type": "module"}')
        listed = subprocess.run([NODE, '--input-type=module', '-e', LIST_LESSONS, cls.folder.as_uri()], check=True, capture_output=True, text=True)
        cls.listed = json.loads(listed.stdout)

    def test_behaviour(self):
        run = subprocess.run([NODE, '--test', str(ROOT / 'tests/mentor_lessons_check.mjs')], capture_output=True, text=True,
                             env={**os.environ, 'MENTOR_FOLDER': str(self.folder)})
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_the_formulas_agree_with_the_ships(self):
        spec, physics = ship_spec.load(ROOT)[0], self.listed['physics']
        burn, radiators = operating_point.burn(spec), spec['radiators']
        ship = {'floor_g': habitat_ring.floor_gravity_g(spec), 'thrust_N': burn['peak_thrust_N'], 'propellant_kg': burn['expelled_kg'],
                'radiated_W': thermal_budget.ideal_rejection_W(*(radiators[k]['value'] for k in ('effective_area', 'emissivity', 'temperature')))}
        for name, expected in ship.items():
            self.assertTrue(math.isclose(physics[name], expected, rel_tol=1e-6), (name, physics[name], expected))
        for name, published in LUNAR_FACT_SHEET.items():
            self.assertAlmostEqual(physics[name], published, delta=0.006, msg=name)

    def test_components_are_in_the_current_ship(self):
        known = current_component_ids()
        self.assertEqual([l['component'] for l in self.listed['lessons'] if l['component'] not in known], [])

    def test_the_words_are_a_visitors(self):
        for l in self.listed['lessons']:
            for text in l['words']:
                for kind, pattern in visitor_words.LEAKS.items():
                    self.assertIsNone(pattern.search(text), f'{l["id"]}: {kind} in {text!r}')
                self.assertIsNone(STORY_WORDS.search(text), l['id'])
            for text in l['sentence']:
                self.assertLessEqual(len(text.split()), LONGEST_PASSAGE_WORDS, l['id'])


if __name__ == '__main__':
    unittest.main()
