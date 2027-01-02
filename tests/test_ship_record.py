"""The ship is read from one place (#437): switching the record moves calculations, game data and pages together, and a ship figure typed
anywhere else is found."""
import ast
import io
import json
import re
import subprocess
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'tools')]
import attitude
import blade_inspection
import cooling_exercise
import flight_exercises
import heat_rejection
import mass_model
import mentor_facts
import operating_point
import science_values
import ship_record
import spec
import story
import voyage_scenario

SHIP = spec.load(ROOT)[0]
OTHER = 'FICTIONAL_PRODUCTION'
CROWN = json.loads((ROOT/SHIP['fiji_crown']['configurations']).read_text())['configurations'][OTHER]
EVA = json.loads(cooling_exercise.EVA_OPERATIONS.read_text())

SCANNED = ('src/wayfarer', 'tools', 'web', 'godot', 'data')
SUFFIXES = {'.py', '.gd', '.js', '.mjs', '.html', '.toml'}
UNITS = {'t': {'t': 1, 'kt': 1e-3, 'kg': 1e3}, 'N': {'N': 1, 'kN': 1e-3, 'MN': 1e-6}, 'm/s': {'m/s': 1, 'km/s': 1e-3, 'Mm/s': 1e-6}}
NUMBER = re.compile(r'(?<![\w.#])(\d[\d,_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*(?:&nbsp;)?(kt|t|MN|kN|N|kg|km/s|Mm/s|m/s)?(?![\w.])')
DIGITS_WITH_UNIT, DIGITS_ALONE = 3, 5
OWNERS = {'data/wayfarer_3d.toml': 'holds the parameters the record reads, and the basis of each',
          'data/technology_register.toml': 'declares the technologies with the values they were adopted for',
          'data/architecture/deviations.toml': 'the history of the differences from the workbooks',
          'src/wayfarer/fiji_crown.py': 'the exhaust speed that technology FT-P3-06 was declared for',
          'src/wayfarer/outer_frame.py': 'the push the outer beams were calculated for, in the record of OF-1'}

STUDIES = re.compile(r'vertex_\w+')
HANDED_THE_SHIP = {'architecture', 'fuel_loads', 'fuel_storage', 'fuel_system', 'ship_record'}


def fly(name):
    science_values.ship.cache_clear()
    return mock.patch.object(ship_record, 'FLOWN', name)


def figures():
    return {(name, unit, row.value*factor) for configuration in ship_record.configurations(SHIP)
            for name, row in ship_record.record(SHIP, configuration).items() for unit, factor in UNITS.get(row.unit, {}).items()}


def significant_digits(number):
    return len(re.sub(r'[eE].*|[.,_]', '', number).strip('0'))


def typed_figures(text, known):
    for match in NUMBER.finditer(text):
        number, unit = match[1].rstrip(',_'), match[2]; digits = significant_digits(number)
        if digits < (DIGITS_WITH_UNIT if unit else DIGITS_ALONE):
            continue
        typed = float(re.sub('[,_]', '', number))
        for name, known_unit, figure in known:
            if unit in (None, known_unit) and float(f'{figure:.{digits}g}') == typed:
                yield text.count('\n', 0, match.start())+1, match[0].strip(), name
                break


def without_remarks(path):
    """The file's code and visible text; comments and docstrings become empty lines."""
    text = path.read_text(errors='replace')
    if path.suffix in ('.gd', '.toml'):
        return re.sub(r'(^|\s)#.*', r'\1', text)
    if path.suffix in ('.js', '.mjs'):
        return re.sub(r'(^|\s)//.*', r'\1', re.sub(r'/\*.*?\*/', lambda m: '\n'*m[0].count('\n'), text, flags=re.S))
    if path.suffix != '.py':
        return text
    lines = text.splitlines(keepends=True)
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            row, column = token.start
            lines[row-1] = lines[row-1][:column]+'\n'
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            lines[node.lineno-1:node.end_lineno] = ['\n']*(node.end_lineno-node.lineno+1)
    return ''.join(lines)


def scanned_files():
    listed = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard', *SCANNED], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [name for name in listed.splitlines() if Path(name).suffix in SUFFIXES and (ROOT/name).exists()]


class ShipRecord(unittest.TestCase):
    def tearDown(self):
        science_values.ship.cache_clear()

    def test_every_figure_names_its_source_and_status(self):
        for configuration in ship_record.configurations(SHIP):
            for name, row in ship_record.record(SHIP, configuration).items():
                self.assertTrue(row.label and row.source and row.status, name)
                self.assertGreater(row.value, 0, name)

    def test_the_released_ship_is_the_one_in_the_parameters(self):
        self.assertEqual(ship_record.FLOWN, ship_record.RELEASED)
        flown = ship_record.flown(SHIP)
        for calculation in (operating_point.burn, operating_point.mission, operating_point.species, operating_point.check):
            self.assertEqual(calculation(flown), calculation(SHIP), calculation.__name__)

    def test_propellant_by_kind_adds_up(self):
        rows = ship_record.record(SHIP)
        self.assertAlmostEqual(sum(rows[k].value for k in ship_record.SPECIES.values()), rows['propellant_loaded_t'].value, delta=1e-3)
        self.assertAlmostEqual(rows['dry_t'].value+rows['propellant_loaded_t'].value, rows['departure_t'].value, places=6)

    def test_switching_the_ship_moves_the_calculations(self):
        ship = CROWN['ship']
        with fly(OTHER):
            flown = ship_record.flown(SHIP); burn, mission = operating_point.burn(flown), operating_point.mission(flown)
            self.assertAlmostEqual(burn['departure_mass_kg'], ship['departure_t']*1e3, delta=1.0)
            self.assertAlmostEqual(burn['peak_thrust_N'], ship['thrust_MN']*1e6, delta=1.0)
            self.assertAlmostEqual(burn['peak_fusion_power_W']/(ship['fusion_TW']*1e12), 1, places=6)
            self.assertAlmostEqual(mission['end_mass_kg'], ship['end_t']*1e3, delta=1.0)
            self.assertIn(OTHER, mission['source'])
            self.assertAlmostEqual(mass_model.burn_states(SHIP, steps=1)[0]['mass_kg'], ship['departure_t']*1e3, delta=500.0)
            self.assertEqual(attitude.report(SHIP)['burn_trim']['states'][0]['thrust_N'], burn['peak_thrust_N'])
            self.assertEqual(heat_rejection.report(SHIP)['hot_T_K'], ship['hot_T_needed_K'])

    def test_switching_the_ship_moves_the_game_data(self):
        ship = CROWN['ship']
        with fly(OTHER):
            helm = voyage_scenario.ship(SHIP)
            self.assertAlmostEqual(helm['m0_kg'], ship['departure_t']*1e3, delta=1.0)
            self.assertEqual((helm['ve_m_s'], helm['dry_kg']), (CROWN['ve_m_s'], ship['end_t']*1e3))
            heat = cooling_exercise.exercise(SHIP, EVA)['heat']
            self.assertEqual((heat['thrust_n'], heat['sheet_K']), (helm['thrust_n'], ship['hot_T_needed_K']))
            trips = flight_exercises.exercises(SHIP)['return']['trips']
            self.assertEqual(trips[0]['out']['start_kg'], helm['m0_kg'])
            lesson = mentor_facts.facts()
            self.assertAlmostEqual(lesson['departureMass_kg']['value'], helm['m0_kg'], delta=1.0)
            self.assertAlmostEqual(lesson['exhaustSpeed_m_s']['value'], helm['ve_m_s'], delta=1.0)

    def test_switching_the_ship_moves_the_pages(self):
        ship = CROWN['ship']
        with fly(OTHER):
            pages = science_values.ship()
            self.assertAlmostEqual(pages['departure_t'], ship['departure_t'], places=6)
            self.assertAlmostEqual(pages['thrust_MN'], ship['thrust_MN'], places=6)
            self.assertAlmostEqual(story.ship_numbers(SHIP)['mission']['departure_mass_kg'], ship['departure_t']*1e3, delta=1.0)
            self.assertEqual(blade_inspection.web(SHIP)['heat']['sheet_K'], ship['hot_T_needed_K'])

    def test_heavier_rings_reach_balance_and_spokes(self):
        before = mass_model.ring_balance(SHIP)['ring_inertia_kg_m2'], mass_model.spokes(SHIP)['axial_per_spoke_N']
        rows = ship_record.record(SHIP); built = rows['rings_built_t'].value/rows['rings_t'].value
        with mock.patch.object(ship_record, 'record', return_value={**rows, 'rings_t': rows['rings_built_t']}):
            heavier = ship_record.flown(SHIP)
        self.assertAlmostEqual(mass_model.spokes(heavier)['axial_per_spoke_N']/before[1], built, places=9)
        self.assertGreater(mass_model.ring_balance(heavier)['ring_inertia_kg_m2'], before[0])
        self.assertAlmostEqual(heavier['physics']['rotor_dynamics']['mass_each_kg'], rows['rings_built_t'].value*500, places=3)

    def test_every_live_reader_goes_through_the_record(self):
        other_goal = {'power_loads'}
        reads_the_point = re.compile(r'\b(?:import|from)\b[^\n]*\boperating_point\b')
        for path in sorted([*(ROOT/'src/wayfarer').glob('*.py'), *(ROOT/'tools').glob('*.py')]):
            code = without_remarks(path)
            if path.stem in HANDED_THE_SHIP | other_goal or STUDIES.fullmatch(path.stem) or not reads_the_point.search(code):
                continue
            self.assertIn('ship_record', code, f'{path.relative_to(ROOT)} reads operating_point without the ship record')


class TypedFigures(unittest.TestCase):
    def test_no_ship_figure_is_typed_elsewhere(self):
        known = figures(); found = []; still_needed = set()
        for name in scanned_files():
            for line, number, figure in typed_figures(without_remarks(ROOT/name), known):
                still_needed.add(name)
                if name not in OWNERS:
                    found.append(f'{name}:{line}: {number} is {figure}; read it from ship_record')
        self.assertEqual(found, [])
        self.assertEqual(set(OWNERS)-still_needed, set(), 'these files no longer type a ship figure: take them off OWNERS')

    def test_a_typed_figure_is_found_in_every_kind_of_file(self):
        known = figures()
        typed = {'a.py': "MASS_KG = 16355927.8\n", 'b.gd': 'const PUSH := 21770763.0\n', 'c.js': 'const line = `leaves with 16,356 t`;\n',
                 'd.html': '<b>21.8 MN</b>', 'e.toml': 'speed_km_s = 19201.17\n', 'f.py': "TEXT = 'the next ship weighs 18,811 t'\n"}
        remarks = {'a.py': '"""Once 16,356 t."""\nx = 1  # 21.8 MN\n', 'b.gd': '# 16356 t\n', 'c.js': '// 16,356 t\n/* 21.8 MN */\n'}
        with tempfile.TemporaryDirectory() as folder:
            for texts, expected in ((typed, 1), (remarks, 0)):
                for name, text in texts.items():
                    path = Path(folder)/name; path.write_text(text)
                    self.assertEqual(len(list(typed_figures(without_remarks(path), known))), expected, text)


if __name__ == '__main__':
    unittest.main()
