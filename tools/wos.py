#!/usr/bin/env python3
"""Wayfarer Operating System (WOS): the module registry, the generated ship-state record (wos.json) and the ship line baked
into every page of the site. docs/WOS.md is the standard.

Every value the shell shows comes from data/wayfarer_3d.toml through the pure modules, with its canon status and source; an
unknown stays OPEN. The ship line is static HTML written at build time (no layout shift, works without JavaScript).
`python3 tools/wos.py --out DIR` builds a preview of the site without Blender (the viewer opens without a model there)."""

import argparse
import functools
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
sys.path.insert(0, str(ROOT / 'tools'))
import equipment_cards  # noqa: E402
import marks  # noqa: E402
import set_cards  # noqa: E402
import site_frame  # noqa: E402
import stop_cards  # noqa: E402
import visitor_words  # noqa: E402

# The destination registry: the one list of what the ship's interface offers, by visitor intention (docs/WOS.md section 2). Three
# destinations (Ship, Experience, Engineering) carry the primary navigation; Engineering groups its pages in areas. The home page, About,
# News and the error page stand in front of them and belong to none. `paths` claims site paths (longest prefix wins); `sub` are the
# sections of a destination or area; `key` and `alias` are the `g` shortcut letters (the earlier module letters stay); `station` is the
# fictional station label (PROTOTYPE, published in wos.json only).
# The simulations in the order every list shows them. `title` is the question its page asks and its one name: cards, sections, the guided tour,
# page titles and headlines all read it from here; the next one of its group follows it (thumbnail names in web/thumbs/, tools/thumbs.py).
SIMS = [
    {'group': 'drive', 'href': 'engineering/fusion-ignition/', 'thumb': 'sim-fusion-ignition', 'icon': 'atom', 'flagship': True,
     'title': 'How does fusion push the ship?',
     'line': 'Six chapters from one nuclear reaction to the running engine, and where the drive still fails.', 'meta': '2-D stages at once · 3D engine on request, about 1.2 MB'},
    {'group': 'drive', 'href': 'engineering/fiji-drive/', 'thumb': 'sim-fiji', 'icon': 'propulsion',
     'title': 'What is inside one engine?',
     'line': 'Open a Fiji engine, light the four-engine crown and trip one, and see what a harder push costs.', 'meta': 'Drawn live · no model download'},
    {'group': 'drive', 'href': 'engineering/fusion/', 'thumb': 'sim-fusion', 'icon': 'power',
     'title': 'Where does the heat go?',
     'line': 'Where the energy of a fusion burn goes: thrust, neutrons, X-rays or heat.', 'meta': 'Drawn live · no model download'},
    {'group': 'drive', 'href': 'engineering/ignition/', 'thumb': 'sim-ignition', 'icon': 'alert',
     'title': 'What breaks first?',
     'line': 'Switch the drive on and see what breaks first.', 'meta': 'Engine parts in 3D · about 0.4 MB'},
    {'group': 'drive', 'href': 'engineering/first-ignition/', 'thumb': 'sim-first-ignition', 'icon': 'flame',
     'title': 'Can you stop the drive?',
     'line': 'Light the drive from a couch, and try to stop it when it will not shut down.', 'meta': 'First person · 3D · candidate scenario'},
    {'group': 'crew', 'href': 'engineering/human-g/', 'thumb': 'sim-human-g', 'icon': 'body',
     'title': 'How much push can a body take?',
     'line': 'How much acceleration a body can take, and what the seven Burnmods change.', 'meta': 'Drawn live · no model download'},
    {'group': 'crew', 'href': 'engineering/burn/', 'thumb': 'sim-burn', 'icon': 'body',
     'title': 'What does a hard burn feel like?',
     'line': 'Take a hard burn on a Wayfarer couch, look inside your chest, and fly it again with the first Burnmod.', 'meta': 'First person · 3D · sound optional'},
    {'group': 'crew', 'href': 'engineering/flight/', 'thumb': 'sim-flight', 'icon': 'flight',
     'title': 'Can you still fly under a heavy load?',
     'line': 'Fly the ship out of a debris cloud from the couch, and find out whether your body can still decide.', 'meta': 'First person · 3D · sound optional'},
    {'group': 'crew', 'href': 'engineering/fortress/', 'thumb': 'sim-fortress', 'icon': 'ship',
     'title': 'What bends first when the ship pushes harder?',
     'line': 'Push the released ship, the Fortress variant and the 3 g requirement, and see what gives way first.', 'meta': 'Drawn in 3D from the study numbers'},
    {'group': 'dust', 'href': 'engineering/dust/', 'thumb': 'sim-dust', 'icon': 'shield',
     'title': 'Why is a tiny grain so dangerous?',
     'line': 'One grain of dust at 0.016 c, and the shield that has to stop it.', 'meta': 'Drawn live · no model download'},
    {'group': 'dust', 'href': 'engineering/dust-watch/', 'thumb': 'sim-dust-watch', 'icon': 'eva',
     'title': 'How does the ship see dust?',
     'line': 'Let a piece come from near or far, and see what the ship can still do.', 'meta': '3D · about 1.5 MB when started'},
    {'group': 'dust', 'href': 'engineering/protection/', 'thumb': 'sim-protection', 'icon': 'shield',
     'title': 'How does it stop dust?',
     'line': 'Send dust at the ship and watch its guns, its layers and its shield.', 'meta': '3D · about 1.5 MB when started'},
    {'group': 'dust', 'href': 'engineering/leading-side/', 'thumb': 'sim-leading-side', 'icon': 'shield',
     'title': 'Which side meets the dust?',
     'line': 'Turn the ship through a whole flight and see which side takes the dust, and which part guards it.', 'meta': 'Drawn live · no model download'},
    {'group': 'dust', 'href': 'engineering/mission/', 'thumb': 'sim-mission', 'icon': 'mission',
     'title': 'How does the ship travel and stop?',
     'line': 'Speed up bow first, flip, brake engine first, and see what leads into the dust.', 'meta': 'Drawn live · candidate · about 0.3 MB of data'},
    {'group': 'design', 'href': 'engineering/build/', 'thumb': 'luna-yard', 'icon': 'build',
     'title': 'How is the ship built?',
     'line': 'Ride the Moon lift, cross the harbour and put the ship together, step by step.', 'meta': 'Ship model in 3D'},
    {'group': 'design', 'href': 'engineering/compare/', 'thumb': 'sim-compare', 'icon': 'compare',
     'title': 'What is still missing?',
     'line': 'What the design has, next to what each problem needs.', 'meta': 'Ship model in 3D'},
    {'group': 'design', 'href': 'engineering/breakthrough-lab/', 'thumb': 'sim-lab', 'icon': 'lab',
     'title': 'Which inventions does the ship need?',
     'line': 'Switch on assumed breakthroughs and see whether the design closes.', 'meta': 'Illustrative scenarios'},
]
SIM_GROUPS = [{'id': 'drive', 'label': 'The engines', 'icon': 'propulsion'}, {'id': 'crew', 'label': 'People under load', 'icon': 'body'},
              {'id': 'dust', 'label': 'Dust and the way there', 'icon': 'shield'}, {'id': 'design', 'label': 'Building the ship', 'icon': 'build'}]
SIM_BY_TITLE = {sim['title']: sim for sim in SIMS}
NEXT_SIM = {sim['title']: after for sim, after in zip(SIMS, SIMS[1:])}
SIM_NAME = {sim['href'].split('/')[1]: sim['title'] for sim in SIMS}
ENGINEERING_AREAS = [
    {'id': 'engineering', 'label': 'Engineering', 'icon': 'engineering', 'key': 'n', 'alias': 'r', 'href': 'engineering/',
     'station': 'Engineering Workstation', 'paths': ['engineering/'],
     'sub': [{'label': 'How the parts work', 'icon': 'info', 'href': 'engineering/parts/', 'paths': ['engineering/parts/']}]},
    {'id': 'sims', 'label': 'All questions', 'icon': 'sim', 'key': 'm', 'href': 'simulations/', 'station': 'Simulation Workstation',
     'paths': ['simulations/'] + [sim['href'] for sim in SIMS],
     'sub': [{'label': group['label'], 'icon': group['icon'], 'href': f'simulations/#{group["id"]}-simulations', 'paths': []} for group in SIM_GROUPS]},
    {'id': 'research', 'label': 'Research', 'icon': 'records', 'key': 't', 'alias': 'y', 'href': 'engineering/research/', 'station': 'OPS Console',
     'paths': ['engineering/research/', 'engineering/problems/', 'engineering/weakest-links/', 'engineering/baseline/', 'engineering/evolution/',
               'engineering/vertex/', 'engineering/studies/', 'engineering/variants/', 'status/', 'labels/'], 'sub': []},
]
MODULES = [
    {'id': 'ship', 'label': 'Ship', 'icon': 'ship', 'key': 'e', 'alias': 'sa', 'href': 'explore/', 'station': 'Engineering Workstation',
     'paths': ['explore/', 'viewer/'], 'sub': []},
    {'id': 'experience', 'label': 'Experience', 'icon': 'interior', 'key': 'x', 'href': 'experience/', 'station': 'Simulation Workstation',
     'paths': ['experience/', 'interior/', 'exterior/', 'helm/', 'sets/', 'play/'],
     'sub': [{'label': 'Walk inside', 'icon': 'interior', 'href': 'interior/', 'paths': ['interior/']},
             {'label': 'Go outside', 'icon': 'eva', 'href': 'exterior/', 'paths': ['exterior/']},
             {'label': 'Fly the ship', 'icon': 'flight', 'href': 'helm/', 'paths': ['helm/']},
             {'label': 'The rooms', 'icon': 'film', 'href': 'sets/', 'paths': ['sets/']}]},
    {'id': 'equipment', 'label': 'Equipment', 'icon': 'robot', 'key': 'q', 'href': 'equipment/', 'station': 'Engineering Workstation',
     'paths': ['equipment/'], 'sub': []},
    {'id': 'engineering', 'label': 'Engineering', 'icon': 'engineering', 'href': 'engineering/', 'station': 'Engineering Workstation',
     'paths': [p for area in ENGINEERING_AREAS for p in area['paths']], 'areas': ENGINEERING_AREAS, 'sub': []},
]
HOME = {'id': 'home', 'label': 'Home', 'key': 'o', 'href': ''}
# One icon family: 24 px grid, stroke 1.75, round caps, currentColor; one meaning per icon (docs/WOS.md section 7).
ICONS = {
    'overview': '<rect x="3.5" y="3.5" width="7" height="7" rx="1"/><rect x="13.5" y="3.5" width="7" height="7" rx="1"/><rect x="3.5" y="13.5" width="7" height="7" rx="1"/><rect x="13.5" y="13.5" width="7" height="7" rx="1"/>',
    'ship': '<path d="M4 12h15.5M19.5 6.5v11M4 9v6M6.5 10.5v3"/><ellipse cx="13.5" cy="12" rx="1.8" ry="5"/>',
    'explore': '<circle cx="12" cy="12" r="8.5"/><path d="M15.8 8.2l-2.3 5.3-5.3 2.3 2.3-5.3z"/>',
    'film': '<rect x="3" y="8" width="12" height="10" rx="2"/><path d="M15 12l6-3v8l-6-3M6 8l2-4h6"/>',
    'look': '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
    'model3d': '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
    'length': '<rect x="2.5" y="8" width="19" height="8" rx="1"/><path d="M6.5 8v3M10.2 8v4.5M13.8 8v3M17.5 8v4.5"/>',
    'speed': '<path d="M4.5 6l6 6-6 6M12 6l6 6-6 6"/>',
    'mission': '<circle cx="4.5" cy="12" r="1.5"/><circle cx="19.5" cy="12" r="1.5"/><path d="M5.5 9.5C8 5.5 16 5.5 18 9M18.5 14.5c-2.5 4-10.5 4-12.5.5M18.3 5.8L18 9l-3.2-.4M5.7 18.2L6 15l3.2.4"/>',
    'crew': '<circle cx="9" cy="8" r="3"/><path d="M3.5 19.5c.4-4 2.5-6 5.5-6s5.1 2 5.5 6"/><path d="M15.5 5.3a3 3 0 0 1 0 5.4M17 13.9c2.1.8 3.3 2.7 3.5 5.6"/>',
    'body': '<circle cx="12" cy="4.8" r="2"/><path d="M6 9.5h12M12 9.5v5M12 14.5l-3 6M12 14.5l3 6"/>',
    'atom': '<circle cx="12" cy="12" r="1.5"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(30 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="3.6" transform="rotate(150 12 12)"/>',
    'flame': '<path d="M12 3c.5 3.5 5.5 5.5 5.5 11a5.5 5.5 0 0 1-11 0c0-2.5 1.2-3.8 2.3-5 .4 1.5 1 2.2 1.9 2.5C10.5 8 10.8 5.5 12 3z"/>',
    'flight': '<path d="M20.5 3.5L3.5 11l6.5 3 3 6.5z"/><path d="M10 14l4-4"/>',
    'shield': '<path d="M12 3l7.5 2.5v6c0 4.5-3 7.7-7.5 9.5-4.5-1.8-7.5-5-7.5-9.5v-6z"/>',
    'build': '<rect x="3.5" y="13.5" width="7.5" height="7" rx="1"/><rect x="13" y="13.5" width="7.5" height="7" rx="1"/><rect x="8.2" y="4" width="7.5" height="7" rx="1"/>',
    'compare': '<path d="M12 4v16M5 8h4v8H5zM15 5.5h4v13h-4z"/>',
    'lab': '<path d="M9.5 3.5h5M10.5 3.5v6L5 18.5a1.4 1.4 0 0 0 1.2 2h11.6a1.4 1.4 0 0 0 1.2-2l-5.5-9v-6M8 15h8"/>',
    'interior': '<rect x="6" y="3.5" width="12" height="17" rx="5"/><circle cx="12" cy="12" r="2.2"/><path d="M3.5 20.5h17"/>',
    'eva': '<circle cx="12" cy="9.5" r="6"/><rect x="8.5" y="7.5" width="7" height="4.5" rx="2"/><path d="M5 20.5c.6-3 2.2-4.6 4-5.2M19 20.5c-.6-3-2.2-4.6-4-5.2"/>',
    'sim': '<path d="M3.5 4v16.5H20.5"/><path d="M7 16c2.5 0 3-8 6-8s3 5 6.5 5"/>',
    'robot': '<rect x="4" y="13.5" width="12" height="4.5" rx="1"/><circle cx="7" cy="19.5" r="1.5"/><circle cx="13" cy="19.5" r="1.5"/><path d="M7.5 13.5L6 8l7-3.5 4 3"/><circle cx="6" cy="8" r="1.2"/><path d="M17 5.2v4.2M17 5.2l3 .3M17 9.4l3 .3"/>',
    'engineering': '<circle cx="12" cy="5" r="1.8"/><path d="M11.2 6.6L6 20.5M12.8 6.6l5.2 13.9M8.2 15.5h7.6"/>',
    'status': '<path d="M4.5 17.5a8.5 8.5 0 1 1 15 0"/><path d="M12 14.5l4-5.5"/><circle cx="12" cy="14.5" r="1"/>',
    'help': '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.6a2.5 2.5 0 1 1 3.6 2.2c-.8.4-1.2 1-1.2 1.8M12 16.6v.2"/>',
    'records': '<path d="M6 3.5h8l4 4v13H6z"/><path d="M14 3.5v4h4M9 12h6M9 15.5h6"/>',
    'propulsion': '<path d="M8 3.5h8l-1 4 3.5 7h-13L9 7.5z"/><path d="M9 18v2.5M12 18v3M15 18v2.5"/>',
    'power': '<path d="M13 3l-7 10h5l-1 8 7-10h-5z"/>',
    'thermal': '<rect x="4" y="5" width="9" height="14" rx="1"/><path d="M6.5 9h4M6.5 12h4M6.5 15h4M16 8c1.5 1.3-1.5 2.7 0 4s-1.5 2.7 0 4M19 8c1.5 1.3-1.5 2.7 0 4s-1.5 2.7 0 4"/>',
    'habitat': '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="2"/><path d="M12 3.5V10M12 14v6.5M3.5 12H10M14 12h6.5"/>',
    'navigation': '<path d="M4 18c3-9 9-13 16-13"/><circle cx="4" cy="18" r="1.5"/><path d="M16.5 3.5L20 5l-1.5 3.5"/>',
    'alert': '<path d="M12 4l9 16H3z"/><path d="M12 10v4.5M12 17.2v.1"/>',
    'settings': '<path d="M4 7h10M18 7h2M4 12h4M12 12h8M4 17h12M20 17h0"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="17" r="2"/>',
    'info': '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.8v.1"/>',
    'lock': '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/>',
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
    'close': '<path d="M6 6l12 12M18 6L6 18"/>',
    'back': '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    'sections': '<path d="M8 6.5h12M8 12h12M8 17.5h12"/><circle cx="4.5" cy="6.5" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="17.5" r="1"/>',
    'parts': '<path d="M12 3.5l8.5 4.5-8.5 4.5L3.5 8z"/><path d="M3.5 12l8.5 4.5 8.5-4.5M3.5 16l8.5 4.5 8.5-4.5"/>',
    'turn': '<path d="M19.5 14a8 8 0 1 1-1.8-7.4L20.5 9"/><path d="M20.5 4v5h-5"/>',
    'move': '<path d="M12 3v18M3 12h18M9.5 5.5L12 3l2.5 2.5M9.5 18.5L12 21l2.5-2.5M5.5 9.5L3 12l2.5 2.5M18.5 9.5L21 12l-2.5 2.5"/>',
    'whole': '<path d="M3.5 5v14M20.5 5v14M6.5 12h11M9 9.5L6.5 12 9 14.5M15 9.5l2.5 2.5-2.5 2.5"/>',
    'restart': '<path d="M4.5 14a8 8 0 1 0 1.8-7.4L3.5 9"/><path d="M3.5 4v5h5"/>',
    'next': '<path d="M9 5.5l6.5 6.5L9 18.5"/>',
    'zoom': '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5M10.5 8v5M8 10.5h5"/>',
    'camera': '<path d="M4 8h3.5L9 5.5h6L16.5 8H20v11H4z"/><circle cx="12" cy="13.2" r="3.2"/>',
    'from-side': '<rect x="3.5" y="8.5" width="17" height="7" rx="1"/><circle cx="12" cy="12" r="1.3"/>',
    'from-top': '<rect x="3.5" y="13" width="17" height="7" rx="1"/><path d="M12 3v6.6M9.2 6.8L12 9.6l2.8-2.8"/>',
    'from-bow': '<rect x="3.5" y="8.5" width="10" height="7" rx="1"/><path d="M21 12h-4.6M19 9.2L16.2 12l2.8 2.8"/>',
    'from-aft': '<rect x="10.5" y="8.5" width="10" height="7" rx="1"/><path d="M3 12h4.6M5 9.2L7.8 12 5 14.8"/>',
    'scale': '<rect x="4" y="3.5" width="7" height="17" rx="1"/><rect x="15" y="15.5" width="4.5" height="5" rx="1"/>',
    'by-system': '<circle cx="9" cy="9.2" r="5"/><circle cx="15" cy="9.2" r="5"/><circle cx="12" cy="14.8" r="5"/>',
    'hologram': '<circle cx="12" cy="12" r="8.5"/><ellipse cx="12" cy="12" rx="3.6" ry="8.5"/><path d="M3.5 12h17"/>',
    'see-through': '<rect x="3.5" y="3.5" width="12" height="12" rx="1" stroke-dasharray="2.2 2.6"/><rect x="10" y="10" width="10.5" height="10.5" rx="1"/>',
    'fading': '<path d="M12 3.5a8.5 8.5 0 0 0 0 17z"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17" stroke-dasharray="1.6 2.8"/>',
    'works': '<circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2.2"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.2 2.2M16.2 16.2l2.2 2.2M5.6 18.4l2.2-2.2M16.2 7.8l2.2-2.2"/>',
    'flow': '<path d="M12 3.5c3 4 5.5 6.8 5.5 10.2a5.5 5.5 0 0 1-11 0C6.5 10.3 9 7.5 12 3.5z"/>',
    'beams': '<path d="M3.5 7h17M3.5 17h17M3.5 17L8 7l4 10 4-10 4.5 10"/>',
    'antenna': '<path d="M5 8.5A8.5 8.5 0 0 0 15.5 19z"/><path d="M10.3 13.7l4-4"/><circle cx="15.2" cy="8.8" r="1.2"/><path d="M16.5 4a4 4 0 0 1 3.5 3.5"/>',
    'expand': '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
}
MARK = re.compile(r'<!--wos:(bar|state|advisories|facts|sims-count|sims|sim|thumb|value|labels|news|key|sets|stops|equipment|journey|scene|icon)(?: ([a-z0-9_ -]+))?-->')
CLASS_NAMES = {'SPEC': 'Specification', 'NOM': 'Nominal operating condition', 'SIM': 'Simulation state', 'SCENARIO': 'Scenario state',
               'EXAMPLE': 'Illustrative value'}
CLASS_WORDS = {'SPEC': 'specification', 'NOM': 'operating value', 'SIM': 'simulation', 'SCENARIO': 'scenario', 'EXAMPLE': 'example'}
ADVISORY_LEVEL = {'unresolved': 'warning', 'speculative': 'caution', 'assumed': 'caution', 'calculated': 'caution'}


def esc(s):
    return html.escape(str(s), quote=True)


def _claims(rel, p):
    return rel == p or (p.endswith('/') and rel.startswith(p))


def module_for(rel):
    """The module a site path belongs to (longest claimed prefix)."""
    best, size = None, -1
    for m in MODULES:
        for p in m['paths']:
            if _claims(rel, p) and len(p) > size:
                best, size = m, len(p)
    return best


def areas(module):
    """The areas of a destination: the groups of Engineering, or the destination itself as its one area."""
    return (module or {}).get('areas') or ([module] if module else [])


def _longest(items, rel):
    best, size = None, -1
    for t in items:
        for p in t['paths']:
            if _claims(rel, p) and len(p) > size:
                best, size = t, len(p)
    return best


def area_for(module, rel):
    """The area of a destination a site path belongs to."""
    return _longest(areas(module), rel)


def sub_for(area, rel):
    """The section of an area a site path belongs to, if any (longest claimed prefix)."""
    return _longest((area or {}).get('sub', []), rel)


def _root(href):
    return href.split('#', 1)[0]


def _is_page(href, rel):
    """Whether a registry href is this very page (an anchor link to a page is not the page)."""
    return '#' not in href and (rel == href or rel == href + 'index.html' or (href == '' and rel == 'index.html'))


def place(rel, page_title=''):
    """Where a page sits: its destination, area, section, the title the compact line shows and the parent its back link opens."""
    module = module_for(rel)
    area = area_for(module, rel)
    sub = sub_for(area, rel)
    if module is None:
        front = _is_page(HOME['href'], rel)
        return {'module': None, 'area': None, 'sub': None, 'title': '' if front else page_title.split(' · ')[0], 'parent': None if front else HOME}
    if _is_page(module['href'], rel):
        title, parent = module['label'], None
    elif area is not module and _is_page(area['href'], rel):
        title, parent = area['label'], module
    else:
        title = sub['label'] if sub and _is_page(sub['href'], rel) else (page_title.split(' · ')[0].split(' — ')[0].strip() or area['label'])
        parent = area if area['href'] != module['href'] else module
    return {'module': module, 'area': area, 'sub': sub, 'title': title, 'parent': parent}


def icon(name, cls='wos-i'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'


# ---------------------------------------------------------------------------------------------------------------- the record
def _item(label, value, unit, status, source, cls='SPEC', fmt=None, basis=None):
    out = {'label': label, 'class': cls, 'known': value is not None, 'unit': unit, 'canon_status': status, 'source_ref': source}
    if value is not None:
        out['value'] = value
        out['text'] = fmt.format(value) if fmt else str(value)
    if basis:
        out['basis'] = basis
    return out


def _open(label, field):
    return {'label': label, 'class': 'SPEC', 'known': False, 'canon_status': field.get('canon_status', 'OPEN'),
            'source_ref': field.get('source_ref') or field.get('evidence_ref'), 'reason': field.get('reason', '')}


def status(spec=None, register=None):
    """wos.json: the reference configuration, the sourced figures the ship line shows and the standing advisories."""
    import forward_scenario
    import habitat_ring
    if spec is None:
        import spec as spec_module
        spec = spec_module.load(ROOT)[0]
    s = spec
    ref = s['vehicle']['saved_preset']
    cfg = s['configuration'][ref]
    h, atm, mission, crew = s['habitat'], s['habitat']['atmosphere'], s['mission'], s['crew']
    items = {
        'configuration': _item('Reference configuration', ref, None, cfg['canon_status'], cfg['source_ref'], 'NOM'),
        'model': _item('Model geometry', f'{s["reconciled"]["id"]} reconciled ship', None, s['reconciled']['status'], None, 'NOM', None,
                       'steep Bow Shield with front layers on seven lances, EYE turrets, engine frame with three outer beams, Stern Shield, Rim Back Cover, Engine Armour, Strike Net and stern Lance '
                       '(data/wayfarer_3d.toml [reconciled]); not canon, no mass booked'),
        'drive': _item('Drive', cfg['drive'], None, cfg['canon_status'], cfg['source_ref'], 'NOM'),
        'habitat': _item('Living rings', cfg['habitat'], None, cfg['canon_status'], cfg['source_ref'], 'NOM'),
        'thermal_load': _item('Thermal load', cfg['thermal_load'], None, cfg['canon_status'], cfg['source_ref'], 'NOM'),
        'ring_rpm': _item('Ring rate', float(h['rpm']), 'rpm', h['canon_status'], h['source_ref'], 'SPEC', '{:.1f}'),
        'spin_gravity': _item('Gravity at the ring floor', round(habitat_ring.floor_gravity_g(s), 3), 'g', 'DERIVED', h['floor_radius']['source_ref'],
                              'SPEC', '{:.2f}', f'ω² r / g0 with ω = {h["rpm"]:g} rpm and r = {h["floor_radius"]["value"]:g} m, the floor under the feet (habitat_ring.floor_gravity_g)'),
        'floor_radius': _item('Ring floor radius', float(h['floor_radius']['value']), 'm', h['floor_radius']['canon_status'],
                              h['floor_radius']['source_ref'], 'SPEC', '{:.0f}'),
        'cabin_pressure': _item('Cabin pressure', float(atm['cabin_pressure_kpa']), 'kPa', atm['canon_status'], atm['source_ref'], 'NOM', '{:.0f}'),
        'cabin_o2': _item('Cabin O2 partial pressure', float(atm['o2_partial']['value']), 'kPa', atm['o2_partial']['canon_status'],
                          atm['o2_partial']['source_ref'], 'NOM', '{:.0f}'),
        'target_speed': _item('Cruise speed', float(mission['target_speed']['value']), 'c', mission['target_speed']['canon_status'],
                              mission['target_speed']['source_ref'], 'SPEC', '{:.3f}'),
        'cruise_speed_km_s': _item('Cruise speed', round(forward_scenario.speed_m_s(s) / 1000), 'km/s', 'DERIVED',
                                   mission['target_speed']['source_ref'], 'SPEC', '{:,.0f}', 'cruise speed times the speed of light'),
        'max_reach_au': _item('Farthest reach (upper bound)', round(forward_scenario.speed_m_s(s) * float(mission['duration']['value']) / 2
                                                                     * JULIAN_YEAR_S / ASTRONOMICAL_UNIT_M, -2), 'AU', 'DERIVED',
                              mission['duration']['source_ref'], 'SPEC', '{:,.0f}', 'cruise speed for half the mission time; '
                              'acceleration and braking make the real reach shorter'),
        'cruise_hours_per_au': _item('Time to cross one AU at cruise', round(ASTRONOMICAL_UNIT_M / forward_scenario.speed_m_s(s) / 3600), 'hours',
                                     'DERIVED', mission['target_speed']['source_ref'], 'SPEC', '{:.0f}', 'one astronomical unit at cruise speed'),
        'kuiper_belt_days': _item('Kuiper belt outer edge at cruise', round(KUIPER_BELT_OUTER_AU * ASTRONOMICAL_UNIT_M / forward_scenario.speed_m_s(s)
                                                                            / 86_400), 'days', 'DERIVED', mission['target_speed']['source_ref'],
                                  'SPEC', '{:.0f}', f'{KUIPER_BELT_OUTER_AU:.0f} AU at cruise speed; speeding up adds time'),
        'oort_cloud_years': _item('Oort cloud inner edge at cruise', round(OORT_CLOUD_INNER_AU * ASTRONOMICAL_UNIT_M / forward_scenario.speed_m_s(s)
                                                                          / JULIAN_YEAR_S, 1), 'years', 'DERIVED', mission['target_speed']['source_ref'],
                                  'SPEC', '{:.0f}', f'{OORT_CLOUD_INNER_AU:,.0f} AU at cruise speed; speeding up adds time'),
        'voyager_factor': _item('Speed compared with Voyager 1', round(forward_scenario.speed_m_s(s) / 1000 / VOYAGER_1_SPEED_KM_S, -1), 'times',
                                'DERIVED', mission['target_speed']['source_ref'], 'SPEC', '{:.0f}', f'Voyager 1 leaves the Sun at {VOYAGER_1_SPEED_KM_S:.0f} km/s'),
        'mission_duration': _item('Mission duration', float(mission['duration']['value']), 'yr', mission['duration']['canon_status'],
                                  mission['duration']['source_ref'], 'SPEC', '{:.1f}'),
        'length': _item('Body length', float(s['ship']['length']['value']), 'm', s['ship']['length']['canon_status'],
                        s['ship']['length']['source_ref'], 'SPEC', '{:.1f}', 'aft end to shield face; selection PROTOTYPE'),
        'crew_rated': _item('Crew (design occupancy)', int(crew['rated_occupancy']['value']), 'persons',
                            crew['rated_occupancy']['canon_status'], crew['rated_occupancy']['source_ref']),
        'power_rating': _open('Electrical load', s['power']['rating']),
    }
    reg = register or []
    by_status = {}
    for r in reg:
        by_status[r['status']] = by_status.get(r['status'], 0) + 1
    holds = ['Real spacewalks are not cleared yet. The spacewalk here is a training simulation.']
    advisories = {'problems': len(reg), 'by_status': by_status, 'holds': holds, 'total': len(reg) + len(holds),
                  'items': [{'id': r['id'], 'title': r['title'], 'status': r['status'], 'level': ADVISORY_LEVEL.get(r['status'], 'caution')}
                            for r in reg]}
    return {'contract': 'WF_WOS_STATUS', 'version': 1, 'vessel': 'G.U. WAYFARER 001', 'reference_configuration': ref,
            'classes': CLASS_NAMES, 'items': items,
            'surfaces': {'viewer': ref, 'play': 'DOCKED'},
            'advisories': advisories,
            'modules': [{k: m[k] for k in ('id', 'label', 'href', 'station')} | {'station_status': 'PROTOTYPE'} for m in MODULES],
            'examples': {}}


def validate(st, source_map):
    """Every shown item carries a status and a source the source map names; an unknown carries no value."""
    problems = []
    for key, it in st['items'].items():
        if not it.get('canon_status'):
            problems.append(f'wos.json {key}: no canon status')
        if it.get('source_ref') and it['source_ref'] not in source_map:
            problems.append(f'wos.json {key}: source_ref {it["source_ref"]!r} is not in data/source_map.toml')
        if not it['known'] and 'value' in it:
            problems.append(f'wos.json {key}: an unknown carries a value')
    return problems


# ---------------------------------------------------------------------------------------------------------------- rendering
def _chip(cls):
    return f'<span class="wos-cls cls-{cls}" title="{esc(CLASS_NAMES[cls])}">{CLASS_WORDS[cls]}</span>'


def _status(st):
    word = re.sub(r'[^A-Z_]', '', str(st).upper()) or 'NONE'
    return f'<span class="st st-{word}">{esc(st)}</span>'


def state_table(st, caption=True):
    rows, sources = [], []
    for key, it in st['items'].items():
        if it['known']:
            unit = f' <small>{esc(it["unit"])}</small>' if it.get('unit') else ''
            val = f'<span class="num">{esc(it["text"])}</span>{unit}'
        else:
            val = f'<span class="wos-open" title="{esc(it.get("reason", ""))}">not decided yet</span>'
        sources.append(f'<tr><th scope="row">{esc(it["label"])}</th><td>{esc(it.get("basis") or it.get("reason") or "")}</td>'
                       f'<td><code class="src">{esc(it.get("source_ref") or "")}</code></td></tr>')
        rows.append(f'<tr data-item="{key}"><th scope="row">{esc(it["label"])}</th><td class="v">{val}</td>'
                    f'<td>{_status(it["canon_status"])} {_chip(it["class"])}</td></tr>')
    cap = (f'<caption>Reference configuration {esc(st["reference_configuration"])}: the state the published model is built in. '
           'Generated from the spec; no live telemetry.</caption>') if caption else ''
    return (f'<div class="scroll wos-table" tabindex="0"><table>{cap}<thead><tr><th scope="col">Item</th><th scope="col">Value</th>'
            f'<th scope="col">Status · kind</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            f'<details class="wos-facts-src"><summary>Sources</summary><div class="scroll wos-table" tabindex="0"><table><thead><tr><th scope="col">Item</th>'
            f'<th scope="col">Where it comes from</th><th scope="col">Entry</th></tr></thead><tbody>{"".join(sources)}</tbody></table></div></details>')


def advisories_list(st, prefix):
    a = st['advisories']
    items = ''.join(f'<li class="adv-{i["level"]}"><a href="{prefix}engineering/problems/#{esc(i["id"])}">{esc(i["title"])}</a>'
                    f' <span class="st st-{esc(i["status"].upper())}">{esc(i["status"])}</span></li>' for i in a['items'])
    holds = ''.join(f'<li class="adv-hold"><span class="st st-OPEN">OPEN</span> {esc(h)}</li>' for h in a['holds'])
    return f'<ul class="wos-adv">{holds}{items}</ul>'


# Thumbnails (web/thumbs/, written by tools/thumbs.py): what each picture is, so an illustration is never read as the model.
THUMBS = {
    'home': ('MODEL', 'Wayfarer whole against the stars, lit from one side: the Bow Shield on one end, the engines on the other'),
    'home-tall': ('MODEL', 'Wayfarer whole against the stars, for an upright screen'),
    'ship-side': ('MODEL', 'Wayfarer from the side: the engines behind the Stern Shield on the left, the radiators, the two living rings, the hydrogen tanks and the closed Bow Shield on the right'),
    'ship-3d': ('MODEL', 'Wayfarer in the 3D viewer from three-quarter view: the closed Bow Shield in front, the tank farm, the rings and radiators, the Stern Shield behind'),
    'first-look': ('MODEL', 'Wayfarer from low beside the bow: the Bow Shield close in front, the tank farm, rings and radiators running back to the engines'),
    'interior': ('MODEL', 'The garden on ring A: four shelves of tomatoes, lettuce and herbs under grow lights, beside the doorway to the berths'),
    'aboard-inside': ('MODEL', 'Inside ring A: the newcomer in the light grey crew suit with blue shoulders and the instructor in the same '
                      'suit with a blue upper body, both hooded and gloved, standing in the habitation aisle'),
    'aboard-outside': ('MODEL', 'Outside on the hull: the instructor in the white Y155 EVA suit standing on a fuel tank in mag boots, the '
                       'companion drone hovering beside the shoulder'),
    'engines': ('MODEL', 'The four fusion engines from behind, set round the Stern Shield, with the radiators running forward along the spine'),
    'radiators': ('MODEL', 'The radiators along the spine: rows of dark panels on both sides of the white walkway with the name G.U. WAYFARER 001'),
    'fly-ship': ('MODEL', 'The pilot\'s place in the helm room: the console, the wide window with the stars, the ship and the Moon at the sides'),
    'film-sets': ('MODEL', 'The workshop and care bay: the treatment table with its patient lights, tool wall and instruments'),
    'luna-yard': ('MODEL', 'Luna Yard on the Moon: a cargo pod at the foot of the lift, inside a ring of lattice towers under a black sky'),
    'exterior': ('MODEL', 'The two living rings from outside, with the hydrogen tanks in front of them and the bulkhead and radiators behind'),
    'sim-fusion-ignition': ('SIM', 'The Fusion Ignition simulation: the four engines with their field lines and particle paths'),
    'sim-fusion': ('SIM', 'The Energy budget simulation: fuel enters the burn, charged particles leave as exhaust, X-rays and neutrons strike the shield'),
    'sim-fiji': ('SCHEMATIC', 'The Fiji Drive: a schematic cutaway of one Fiji engine with its fusion region, lattice, shield and magnetic nozzle'),
    'sim-ignition': ('SIM', 'The Ignition simulation: the engine cluster at the moment of overload'),
    'sim-mission': ('SIM', 'The 0.016 c leg: Wayfarer braking engine first, the wide cyan plumes leading, turrets out and the stern Lance deployed'),
    'sim-leading-side': ('SIM', 'The leading side simulation: Wayfarer from the side, with the dust coming at the end that flies first'),
    'sim-dust-watch': ('SIM', 'The dust watch simulation: the telescopes on arms behind the front of Wayfarer look far ahead'),
    'sim-protection': ('SIM', 'The dust protection simulation: a grain bursts on the front layer of Wayfarer and spreads out before it reaches the Bow Shield'),
    'sim-dust': ('SIM', 'The Dust simulation: one grain hitting the shield layer at test speed and at cruise speed'),
    'sim-burn': ('ILLUSTRATIVE', 'The Burn: a chest lying on a burn couch at 6 g in 3D, ribs, lungs with air and blood, heart and vessels'),
    'sim-fortress': ('SIM', 'Three ships: the Fortress-F braced core inside the released ship, coloured by load at 1.5 g'),
    'sim-first-ignition': ('SIM', 'First Ignition from couch 4: the drive display over the chest while the four lattices run away (candidate scenario)'),
    'sim-flight': ('SIM', "High-g flight from outside: the ship turning in front of the red debris cloud"),
    'sim-human-g': ('SIM', 'The Human limits chart: tolerable acceleration against duration for a natural human and the full Burn Stack'),
    'sim-build': ('MODEL', 'The ship partly assembled at Luna Yard'),
    'sim-compare': ('MODEL', 'The Compare view: the ship next to what one problem needs, at one scale'),
    'sim-lab': ('MODEL', 'The four engines from astern, the part of the ship that the breakthroughs would change most'),
    'engineering': ('MODEL', 'The whole ship with each subsystem in its own colour: structure, drive, thermal, habitat, forward and service'),
}
DISPLAY_UNIT = {'persons': '', 'yr': 'years'}
EIFFEL_TOWER_HEIGHT_M = 330.0
EARTH_MOON_DISTANCE_KM = 384_400.0
JULIAN_YEAR_S = 365.25 * 86_400
ASTRONOMICAL_UNIT_M = 149_597_870_700.0
KUIPER_BELT_INNER_AU = 30.0
KUIPER_BELT_OUTER_AU = 50.0
OORT_CLOUD_INNER_AU = 2_000.0
VOYAGER_1_SPEED_KM_S = 17.0
THUMB_CLASS = {'MODEL': 'Model', 'SIM': 'Simulation', 'SCHEMATIC': 'Schematic', 'ILLUSTRATIVE': 'Illustrative'}


THUMBS_DIR = ROOT / 'web/thumbs'
STANDS_IN_FOR = {}       # a picture shown until another is rendered (tools/thumbs.py)


def shown_as(name):
    """The picture shown for a name: itself, or its substitute while it has not been rendered."""
    return name if (THUMBS_DIR / f'{name}-480.webp').exists() else STANDS_IN_FOR.get(name, name)


def thumb(prefix, name, sizes='(min-width: 1100px) 25vw, (min-width: 700px) 50vw, 160px', band=False, eager=False):
    """A responsive thumbnail with its representation chip (docs/WOS.md section 7): its blurred stand-in shows at once, the picture over it."""
    name = shown_as(name)
    cls, alt = THUMBS[name]
    w, h, big = (960, 320, 1920) if band else (480, 270, 960)
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    stand_in = f' style="background-image:url({stand_ins()[name]})"' if name in stand_ins() else ''
    return (f'<span class="wos-thumb{" band" if band else ""}"{stand_in}><img src="{prefix}thumbs/{name}-{w}.webp" '
            f'srcset="{prefix}thumbs/{name}-{w}.webp {w}w, {prefix}thumbs/{name}-{big}.webp {big}w" sizes="{sizes}" width="{w}" '
            f'height="{h}" alt="{esc(alt)}" {load} decoding="async"><span class="wos-tc tc-{cls}">{chip_label(name, cls)}</span></span>')


SCREEN_SIZES = 'max(100vw, 178vh)'
CARD_SIZES = '(min-width: 1000px) max(34vw, 90vh), max(50vw, 60vh)'


def scene_picture(prefix, name, *flags):
    """The picture that fills one screen of a main page, or one card of a wall (site.css, .scene, .wall). It carries no label: the visitor has not
    chosen anything yet."""
    name = shown_as(name)
    widths = sorted(int(f.stem.rsplit('-', 1)[1]) for f in THUMBS_DIR.glob(f'{name}-*.webp') if f.stem.rsplit('-', 1)[0] == name)
    sources = ', '.join(f'{prefix}thumbs/{name}-{w}.webp {w}w' for w in widths)
    load = 'fetchpriority="high"' if 'eager' in flags else '' if 'card' in flags else 'loading="lazy"'
    return (f'<img class="scene-pic" style="background-image:url({stand_ins()[name]})" src="{prefix}thumbs/{name}-{widths[-1]}.webp" srcset="{sources}" '
            f'sizes="{CARD_SIZES if 'card' in flags else SCREEN_SIZES}" width="1600" height="900" alt="{esc(THUMBS[name][1])}" {load} decoding="async">')


@functools.cache
def stand_ins():
    """Every thumbnail as a few pixels in a data URI, written with the thumbnails by tools/thumbs.py."""
    return json.loads((THUMBS_DIR / 'stand-ins.json').read_text())


@functools.cache
def thumb_records():
    return json.loads((ROOT / 'web/thumbs/thumbs.json').read_text())['thumbs']


def chip_label(name, cls):
    """The class chip; a model picture kept from an earlier configuration names it (tools/model_identity.py, HISTORICAL)."""
    historical = (thumb_records().get(name, {}).get('model') or {}).get('historical')
    return f'{THUMB_CLASS[cls]} · {esc(historical)}' if historical else THUMB_CLASS[cls]


def _thumb_mark(prefix, args):
    name, *flags = args.split()
    if 'band' in flags:
        return thumb(prefix, name, sizes='(min-width: 1100px) 58vw, 100vw', band=True, eager=True)
    if 'small' in flags:
        return thumb(prefix, name, sizes='160px', eager=True)
    return thumb(prefix, name, eager='eager' in flags)


def facts(st, prefix):
    """The ship in numbers: the values a newcomer asks for first, from wos.json; status and sources behind a disclosure."""
    it, adv = st['items'], st['advisories']
    km_s = it['cruise_speed_km_s']['value']
    tiles = [('length', 'length', 'Length', f'Bow Shield to engines; the Eiffel Tower is {EIFFEL_TOWER_HEIGHT_M:.0f} m'),
             ('crew_rated', 'crew', 'Crew', 'design occupancy'),
             ('target_speed', 'speed', 'Cruise speed', f'c is light speed: {it["cruise_speed_km_s"]["text"]} km/s, '
                                                            f'Earth to Moon in {EARTH_MOON_DISTANCE_KM / km_s:.0f} s'),
             ('mission_duration', 'mission', 'Mission', 'out and back'),
             ('spin_gravity', 'habitat', 'Gravity on the ring', f'{it["ring_rpm"]["text"]} rpm, floor {it["floor_radius"]["text"]} m from the axis')]
    out = []
    for key, ic, label, sub in tiles:
        i = it[key]
        u = DISPLAY_UNIT.get(i['unit'], i['unit']) or ''
        out.append(f'<li>{icon(ic)}<span class="k">{label}</span><span class="v"><b>{esc(i["text"])}</b> {esc(u)}</span>'
                   f'<span class="s">{esc(sub)}</span></li>')
    out.append(f'<li class="warn"><a href="{prefix}engineering/problems/">{icon("alert")}<span class="k">Open problems</span>'
               f'<span class="v"><b>{adv["problems"]}</b></span><span class="s">where the design still fails</span></a></li>')
    rows = ''.join(f'<tr><th scope="row">{esc(it[k]["label"])}</th><td class="v">{esc(it[k]["text"])} {esc(it[k]["unit"] or "")}</td>'
                   f'<td>{_status(it[k]["canon_status"])} {_chip(it[k]["class"])}</td><td><code class="src">{esc(it[k]["source_ref"])}</code></td></tr>'
                   for k, *_ in tiles + [('ring_rpm',)])
    return (f'<ul class="wos-facts">{"".join(out)}</ul>'
            f'<details class="wos-facts-src"><summary>Status and sources</summary><div class="scroll wos-table" tabindex="0"><table>'
            f'<thead><tr><th scope="col">Item</th><th scope="col">Value</th><th scope="col">Status · kind</th><th scope="col">Source</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="note">Specification and operating values come from the '
            f'design parameters; nothing here is live telemetry. <a href="{prefix}status/#ship-state">Full ship state</a></p></details>')


def value(st, key):
    """One ship value in running text, from wos.json with its class and status; an unknown reads "not decided yet"."""
    i = st['items'][key]
    if i.get('text') is None:
        return '<span class="wos-val" title="Not known yet">not decided yet</span>'
    unit = DISPLAY_UNIT.get(i['unit'], i['unit'])
    return (f'<span class="wos-val" title="{CLASS_NAMES[i["class"]]} · {esc(i["canon_status"])}">{esc(i["text"])}'
            f'{" " + esc(unit) if unit else ""}</span>')


def sims_cards(prefix):
    """The simulations as pictured cards (the page of all questions)."""
    card = lambda x: (f'<li><a class="wos-card" href="{prefix}{x["href"]}">{thumb(prefix, x["thumb"])}<span class="wos-card-b">'
                    f'<strong>{icon(x["icon"])}{esc(x["title"])}</strong><span class="l">{esc(x["line"])}</span>'
                    f'<span class="act">Open {icon("arrow")}</span><span class="meta">{esc(x["meta"])}</span></span></a></li>')
    return ''.join(f'<h3 id="{g["id"]}-simulations">{esc(g["label"])}</h3><ul class="wos-cards">'
                   f'{"".join(card(x) for x in SIMS if x["group"] == g["id"])}</ul>' for g in SIM_GROUPS)


# The journey (TODO FX-E1): one guided path through existing pages, from the fusion burn to first ignition. It is a guidance strip
# under the section row (docs/WOS.md section 6), never a navigation of its own: every step is a page of the Simulations module.
JOURNEY = [(f'engineering/{slug}/', SIM_NAME[slug], line) for slug, line in (
    ('fusion-ignition', 'how a fusion burn becomes thrust'),
    ('fusion', 'where the energy of the burn goes'),
    ('fiji-drive', 'four engines turn the burn into a push'),
    ('fortress', 'what a harder push asks of the ship'),
    ('human-g', 'the whole envelope, and the working week'),
    ('burn', 'feel a hard burn, then change the body'),
    ('flight', 'fly the ship with the body you built'),
    ('first-ignition', 'light the drive, and try to stop it when it will not shut down'),
)]


def journey(prefix, rel):
    """The journey strip of a page: its step, the step before and after, progress dots (wos.js remembers the visited steps)."""
    here = rel[:-len('index.html')] if rel.endswith('index.html') else rel
    n = len(JOURNEY)
    i = next((k for k, x in enumerate(JOURNEY) if x[0] == here), None)
    if i is None:
        return ''
    key = lambda k: JOURNEY[k][0].rstrip('/').rsplit('/', 1)[-1]          # a step is keyed by its page, not its position (wos.js)
    dots = ''.join(f'<i data-j="{key(k)}"{" class=cur" if k == i else ""}></i>' for k in range(n))
    prev = f'<a class="jp" href="{prefix}{JOURNEY[i - 1][0]}" aria-label="Previous step: {esc(JOURNEY[i - 1][1])}">{icon("arrow")}</a> ' if i else ''
    nxt = (f'<a class="jn" href="{prefix}{JOURNEY[i + 1][0]}">Next: {esc(JOURNEY[i + 1][1])} {icon("arrow")}</a>' if i + 1 < n
           else f'<a class="jn" href="{prefix}simulations/">End of the tour: all questions {icon("arrow")}</a>')
    return (f'<aside class="wos-guide wos-journey" data-guide="journey" data-step="{key(i)}" aria-label="Guided tour"><p>{prev}<b>Guided tour, stop {i + 1} of {n}</b> '
            f'<span class="dots" aria-hidden="true">{dots}</span> <span class="jl">{esc(JOURNEY[i][1])}: {esc(JOURNEY[i][2])}.</span> {nxt}</p>'
            '<button type="button" class="secondary" data-wos-dismiss>Hide</button></aside>')


def _simulation_slug(rel):
    slug = rel.removeprefix('engineering/').removesuffix('/index.html')
    return slug if slug in SIM_NAME and slug != 'build' else None


def place_link(prefix, rel):
    """The way back to the place left aboard, in the ship line of a simulation; web/play/trainee-route.js shows it to a visitor who left one."""
    if not _simulation_slug(rel):
        return ''
    return f'<a class="wos-place" id="ship-place" href="{prefix}interior/" hidden>{icon("interior")}<span>Back aboard</span></a>'


def trainee_strip(prefix, rel):
    """On a simulation: the trainee's route (web/play/trainee-route.js); hidden for anyone else."""
    slug = _simulation_slug(rel)
    if not slug:
        return ''
    return ('<div id="trainee-route" hidden></div><div id="trainee-engineer" hidden></div><script type="module">'
            f"import {{ showRouteOnSimulation }} from '{prefix}play/trainee-route.js';"
            "showRouteOnSimulation({ root: document.getElementById('trainee-route'), engineerRoot: document.getElementById('trainee-engineer'), placeLink: document.getElementById('ship-place'), "
            f"slug: '{slug}', siteRoot: '{prefix}' }});</script>")


def _tab(prefix, t, current, cls=''):
    cur = ' aria-current="page"' if current else ''
    ic = icon(t['icon']) if t.get('icon') else ''
    return f'<a href="{prefix}{t["href"]}"{cls}{cur}>{ic}<span>{esc(t["label"])}</span></a>'


def sections_sheet(prefix, where, rel):
    """The pages of the current destination behind one button, on every screen: each area and section, the current one marked."""
    module = where['module']
    if not module or not (module.get('sub') or module.get('areas')):
        return ''
    groups = []
    for a in areas(module):
        entry = lambda t: f'<li>{_tab(prefix, t, _is_page(t["href"], rel))}</li>'
        links = ''.join(entry(t) for t in a['sub'])
        head = (f'<p class="wos-sheet-h"><a href="{prefix}{a["href"]}"{" aria-current=page" if _is_page(a["href"], rel) else ""}>{esc(a["label"])}</a></p>'
                if module.get('areas') else '')
        groups.append(head + (f'<ul class="wos-secl">{links}</ul>' if links else ''))
    label = f'More in {esc(module["label"])}'
    return (f'<details class="wos-secs"><summary aria-label="{label}" title="{label}">{icon("sections")}<span>{label}</span></summary>'
            f'<div class="wos-sheet" role="group" aria-label="{label}">{"".join(groups)}</div></details>')


def _shortcut(prefix, target, label):
    alias = f' data-wos-alias="{target["alias"]}"' if target.get('alias') else ''
    return f'<a href="{prefix}{target["href"]}" data-wos-key="{target["key"]}"{alias}><kbd>g</kbd> <kbd>{target["key"]}</kbd> {esc(label)}</a>'


def destinations(prefix, where, rel):
    """The destinations. The home page has none: its buttons are the same choice."""
    if _is_page(HOME['href'], rel):
        return ''
    current = (where['module'] or {}).get('id')
    links = ''.join(_tab(prefix, m, m['id'] == current) for m in MODULES)
    return f'<nav class="wos-nav" aria-label="Destinations">{links}</nav>'


def bar(prefix, rel, page_title='', app=False):
    """The ship line, the one row of navigation on every screen: the back link and the vessel mark, the destinations, the scenario
    chip, the sheet with the pages of this destination, and the help sheet."""
    where = place(rel, page_title)
    shortcuts = [(HOME, HOME['label'])] + [(m, m['label']) for m in MODULES if m.get('key')] + [(a, a['label']) for a in ENGINEERING_AREAS]
    keys = ' · '.join(_shortcut(prefix, m, label) for m, label in shortcuts)
    help_sheet = (f'<div class="wos-sheet wos-help" role="group" aria-label="Help">'
                  f'<p><b>G.U. WAYFARER 001</b> is a fictional spacecraft of the IGNITION universe, designed with real physics. It is a '
                  f'model of an evolving design, not a real or operating ship.</p>'
                  f'<p><a href="{prefix}about/">About the ship and the project</a> · <a href="{prefix}news/">News</a></p>'
                  f'<p><a href="{prefix}labels/">What is real, what is fiction</a></p>'
                  f'<p><button type="button" class="secondary" data-wos-reset-guides>Show the guidance again</button></p>'
                  f'<details class="wos-more"><summary>Keys</summary><p class="wos-keys">{keys} · <kbd>\\</kbd> full screen · <kbd>Esc</kbd> close</p></details>'
                  f'<p><a href="https://github.com/densho-media/ignition-wayfarer" rel="noopener">Source</a> · '
                  f'<a href="https://densho.media" rel="noopener">Densho</a></p></div>')
    parent = where['parent']
    back = (f'<a class="wos-back" href="{prefix}{parent["href"]}" aria-label="Back to {esc(parent["label"])}">{icon("back")}</a>' if parent else '')
    title = f'<span class="wos-title">{esc(where["title"])}</span>' if where['title'] else ''
    immersive = (f'<button type="button" class="wos-imm" data-wos-focus aria-label="Full screen" title="Full screen">{icon("expand")}</button>'
                 if app else '')
    exit_button = (f'<button type="button" class="wos-exit" data-wos-focus aria-label="Leave full screen">{icon("close")}</button>'
                   if immersive else '')
    return (f'<a class="wos-skip" href="#wos-work">Skip to the workspace</a>'
            f'<header class="wos-bar" id="wos-bar"{" data-back" if parent else ""}>{back}'
            f'<a class="mark" href="{prefix}" title="G.U. WAYFARER 001 · Home"><span class="wos-logo" aria-hidden="true"></span>'
            f'<span class="wos-vessel">G.U. WAYFARER 001</span></a>{title}'
            f'{destinations(prefix, where, rel)}'
            f'<span class="wos-scn" role="status" hidden></span>{place_link(prefix, rel)}{sections_sheet(prefix, where, rel)}{immersive}'
            f'<details class="wos-util"><summary aria-label="Help" title="Help">{icon("help")}</summary>{help_sheet}</details>'
            f'</header>{exit_button}'
            f'{trainee_strip(prefix, rel)}')


def bake(site, st, skip=('play/',)):
    """Replace the WOS markers in every page of the built site; returns the pages and any page left without a bar."""
    site = Path(site)
    baked, problems = [], []
    for page in sorted(site.rglob('*.html')):
        rel = page.relative_to(site).as_posix()
        if '/vendor/' in rel:
            continue
        text = page.read_text()
        if any(rel.startswith(p) for p in skip):
            page.write_text(site_frame.preview_tags(text, rel))
            continue
        if '<!--wos:' not in text:
            continue
        prefix = site_frame.prefix(rel)
        title = re.search(r'<title>(.*?)</title>', text, re.S)
        page_title = html.unescape(title.group(1)) if title else ''
        app = 'data-kind="app"' in text
        out = MARK.sub(lambda m: {'bar': lambda: bar(prefix, rel, page_title, app), 'state': lambda: state_table(st),
                                  'advisories': lambda: advisories_list(st, prefix), 'facts': lambda: facts(st, prefix),
                                  'sims': lambda: sims_cards(prefix), 'journey': lambda: journey(prefix, rel), 'sims-count': lambda: str(len(SIMS)), 'thumb': lambda: _thumb_mark(prefix, m.group(2)),
                                  'value': lambda: value(st, m.group(2).strip()), 'sim': lambda: SIM_NAME[m.group(2).strip()],
                                  'labels': site_frame.labels, 'news': lambda: site_frame.news_list(prefix), 'key': lambda: marks.key_line(prefix),
                                  'scene': lambda: scene_picture(prefix, *m.group(2).split()), 'sets': set_cards.cards, 'stops': stop_cards.cards,
                                  'equipment': lambda: equipment_cards.cards(icon),
                                  'icon': lambda: icon(m.group(2).strip())}[m.group(1)](), text)
        if out.count('class="wos-bar"') != 1:
            problems.append(f'{rel}: {out.count(chr(60) + "header class=" + chr(34) + "wos-bar")} ship lines (one expected)')
        nav = re.search(r'<nav class="wos-nav" aria-label="Destinations">(.*?)</nav>', out, re.S)
        if nav and (nav.group(1).count('<a ') != len(MODULES) or nav.group(1).count('aria-current') != (module_for(rel) is not None)):
            problems.append(f'{rel}: the destinations bar needs {len(MODULES)} destinations, the one of this page marked')
        page.write_text(site_frame.preview_tags(out, rel))
        baked.append(rel)
    return baked, problems


def write(site, st):
    text = json.dumps(st, indent=1, ensure_ascii=False) + '\n'
    (Path(site) / 'wos.json').write_text(text)
    return len(text.encode())


def build(site, register=None):
    """Write wos.json and bake every page; returns a summary for release.json."""
    import tomllib
    st = status(register=register)
    source_map = tomllib.loads((ROOT / 'data/source_map.toml').read_text())['sources']
    problems = validate(st, source_map)
    size = write(site, st)
    pages, bake_problems = bake(site, st)
    site_frame.write_site_files(site, pages)
    visitor_words.settle(site)
    wording = visitor_words.leaks(site) + visitor_words.broken_pictures(site)
    return {'entry': 'wos.json', 'bytes': size, 'pages': len(pages), 'problems': problems + bake_problems + wording}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', type=Path, required=True, help='preview site directory (replaced)')
    args = ap.parse_args()
    import story
    out = args.out.resolve()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / 'web', out, ignore=shutil.ignore_patterns('README.md', 'shell.html'))
    eng = story.build(ROOT, out, play=False)
    print(json.dumps({'engineering_pages': len(eng['pages']), **build(out, eng.get('register'))}, indent=1))


if __name__ == '__main__':
    main()
