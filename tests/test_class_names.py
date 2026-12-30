"""Every class_name under godot/ is one name for the whole game: two branches can each add the same one and still merge cleanly."""
from collections import defaultdict
from pathlib import Path
import re
import unittest

GODOT = Path(__file__).resolve().parents[1]/'godot'


class ClassNames(unittest.TestCase):
    def test_no_two_scripts_share_a_class_name(self):
        scripts = defaultdict(list)
        for script in sorted(GODOT.rglob('*.gd')):
            for name in re.findall(r'^class_name\s+(\w+)', script.read_text(encoding='utf-8'), re.M):
                scripts[name].append(str(script.relative_to(GODOT)))
        self.assertTrue(scripts)
        self.assertEqual({}, {name: files for name, files in scripts.items() if len(files) > 1})


if __name__ == '__main__':
    unittest.main()
