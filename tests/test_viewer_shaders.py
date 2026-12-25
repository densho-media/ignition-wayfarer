"""No page's shader uses a `flat` varying: with parts drawn in one submission it exhausts a Mac's graphics memory (docs/WEB_GRAPHICS.md 3.2)."""
import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'web'
FLAT_VARYING = re.compile(r'\bflat\s+(varying|in|out)\b')


class ViewerShaders(unittest.TestCase):
    def test_no_shader_uses_a_flat_varying(self):
        scripts = [p for p in WEB.rglob('*') if p.suffix in ('.js', '.mjs', '.html')]
        self.assertIn(WEB / 'viewer' / 'viewer.js', scripts)
        self.assertEqual([str(p.relative_to(WEB)) for p in scripts if FLAT_VARYING.search(p.read_text())], [])


if __name__ == '__main__':
    unittest.main()
