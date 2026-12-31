"""engineering/parts/: "How the parts work", the parts of the ship that no experiment explains (issue 93 of the 2026-12-28 review).

Each section is one drawing of tools/part_drawings.py in the large, a few sentences, three numbers and what is still open. The side sheet of the
Ship page leads here. Numbers come from the parameters, the pure geometry modules and the outer beams' frame record; none is typed.
"""
import json
import sys
from html import escape as esc
from pathlib import Path

import part_drawings
import story_fold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
import body_equipment  # noqa: E402
import fuel_storage  # noqa: E402
import layout  # noqa: E402
import radiator_zones  # noqa: E402

FRAME_RECORD = 'data/architecture/outer_frame.json'
HEAD = '''
<link rel="stylesheet" href="../../part-drawing.css">
<link rel="stylesheet" href="../parts.css">
<script type="module" src="../parts.js"></script>'''


def _beam_share_beside_radiators(frame, spec):
    front = layout.origins(spec)['RADIATOR_ZONE_FRONT']
    shares = [q['share'] for q in frame['share'] if q['x_m'] <= front]
    return f'{100 * min(shares):.0f} to {100 * max(shares):.0f} %'


def sections(spec):
    frame = json.loads((ROOT / FRAME_RECORD).read_text())['summary']
    storage, refuge, outside = spec['physics']['fuel_loads']['storage_K'], spec['shielding']['refuge'], spec['exterior_hardware']
    wheels = body_equipment.cmgs(spec)
    coolers = fuel_storage.cryocoolers(spec)
    foils = radiator_zones.layers(spec)
    fleet = spec['drones']['fleet']
    return [
        {'id': 'push', 'title': 'How the push gets through the ship', 'drawings': ('S02', 'S20'), 'look': 'S20',
         'text': ('The engines push at the stern, and the whole ship has to move as one. The main beam carries the push through the middle.',
                  'Three outer beams carry a large part of it along the edge of the radiators, past the rings and tanks, to the Bow Shield. If one of them breaks, the '
                  'others still hold at full thrust.'),
         'numbers': ((f'{frame["full_thrust_MN"]:.0f} MN', 'push of the four engines at full thrust'),
                     (_beam_share_beside_radiators(frame, spec), 'of it runs through the outer beams beside the radiators'),
                     (f'{frame["buckling_factor"]:.1f} times', 'the full push before the frame would buckle')),
         'open': 'The beams need a carbon fibre stronger than anything made today. This is fiction, built on fibres that exist in the laboratory.',
         'way': ('../build/', 'See the ship assembled'),
         'source': f'{FRAME_RECORD} (lab/studies/outer-frame), technology register FT-17 and FT-18.'},
        {'id': 'cold', 'title': 'How the fuel stays cold', 'drawings': ('S07',), 'look': 'S07',
         'text': ('The fuel is liquid only while it is extremely cold. A little warmth still creeps in, through the insulation and along the supports.',
                  'Coolers lift this warmth out and send it to the coolest part of the radiators. Pumps move the fuel along the ship to the engines.'),
         'numbers': ((f'{storage["helium_3"]:.0f} K', 'helium-3, close to absolute zero'), (f'{storage["hydrogen"]:.0f} K', 'hydrogen, a little warmer'),
                     (f'{len(coolers)} coolers', f'for {len(fuel_storage.tanks(spec))} tanks, two for each kind of fuel')),
         'open': 'How strong the coolers must be, and how much power they take, is not decided yet.', 'way': ('../problems/', 'See the open problems'),
         'source': 'physics.fuel_loads.storage_K, fuel_storage.farm (fuel_storage.py).'},
        {'id': 'refuge', 'title': 'Where the crew go in a radiation storm', 'drawings': ('S04',), 'look': 'S04',
         'text': ('A storm of fast particles can last for days. Water stops many of them, so one small room in the middle of the ship sits behind a wall of water.',
                  'The room does not turn. The crew can reach it from the rings whether those turn or stand still.'),
         'numbers': ((f'{refuge["capacity_persons"]} people', 'fit inside, the whole crew'), (f'{refuge["volume_per_person_m3"]:.0f} m³', 'for each of them'),
                     (f'{refuge["areal_density_g_cm2"]:.0f} g/cm²', f'of shielding, as much as {refuge["areal_density_g_cm2"]:.0f} cm of water')),
         'open': 'The exact build of the wall is not decided yet.', 'way': ('../../interior/', 'Walk inside the ship'),
         'source': 'shielding.refuge.'},
        {'id': 'turning', 'title': 'How the ship turns and stays in touch', 'drawings': ('S11',), 'look': 'S11',
         'text': ('Heavy wheels spin fast inside the ship. Tilt them, and the ship turns the other way without using any propellant.',
                  'For a large turn the thrusters at both ends push in opposite directions. The antennas swivel, so they stay on home while the ship turns.'),
         'numbers': ((f'{len(wheels)} wheels', 'in the body, just behind the middle'), (f'{len(outside["hga_deg"])} dishes', f'for radio, {outside["hga_dish_diameter_m"]:.0f} m wide'),
                     ('1 telescope', 'to send by laser')),
         'open': 'How fast the ship can turn is not decided yet.', 'way': ('../../exterior/', 'Go outside'),
         'source': 'body_equipment.cmg, exterior_hardware.'},
        {'id': 'repair', 'title': 'The way to a repair', 'drawings': ('S12',), 'look': 'S12',
         'text': ('Each room has a way to the middle of the ship: up a tube in the ring, then along a tunnel to the airlock.',
                  'The airlock sits on the part that does not turn, so nobody steps outside from a moving ring. Rails lead on from there. Drones help, and go where people should not.'),
         'numbers': ((f'{spec["human_entry"]["trunk_hatch_clear_m"]:.1f} m', 'wide: the hatches in the tunnel'), (f'{spec["service"]["docking"]["port_count"]} ports', 'for visiting ships'),
                     (f'{fleet["total"]} drones', f'planned, {fleet["eva"]} of them for outside')),
         'open': 'The size of the drone fleet is a plan, not a decision.', 'way': ('../../exterior/', 'Go outside'),
         'source': 'human_entry.trunk_hatch_clear_m, service.docking, drones.fleet (OPEN).'},
        {'id': 'heat-shield', 'title': 'How the heat shield works', 'drawings': ('S19',), 'look': 'S19',
         'text': ('The radiators glow so brightly that they would cook the crew rings and the tanks. Three thin foils stand in between.',
                  'Each foil sends most of the glow back and grows cooler than the one before it. Nothing but empty space lies between them, so very little heat gets through.'),
         'numbers': ((f'{spec["radiators"]["temperature"]["value"]:,.0f} K', 'the hot radiators in front of the foils'), (f'{len(foils)} foils', 'thin and shiny'),
                     (f'{2 * foils[0]["r1"]:.0f} m', 'across, as wide as the radiators')),
         'open': 'Nobody has kept foils this large smooth and tight for years.', 'way': ('../build/', 'See the ship assembled'),
         'source': 'radiators.temperature, radiators.zones.bulkhead (radiator_zones.py).'},
    ]


def section(spec, q):
    figures = ''.join(part_drawings.figure(spec, part) for part in q['drawings'])
    numbers = ''.join(f'<li><b>{esc(value)}</b>{esc(words)}</li>' for value, words in q['numbers'])
    return (f'<section class="how-part" id="{q["id"]}" aria-labelledby="{q["id"]}-h"><h2 id="{q["id"]}-h">{esc(q["title"])}</h2>{figures}'
            f'<div class="how-part-words">{"".join(f"<p>{esc(p)}</p>" for p in q["text"])}<ul class="keynums">{numbers}</ul><p><b>Still open:</b> {esc(q["open"])}</p>'
            f'<p class="wos-alt"><a href="../../explore/#part={q["look"]}">Show it on the ship</a> · <a href="{q["way"][0]}">{esc(q["way"][1])}</a></p></div></section>')


def build(spec, out_dir, revision, built, page):
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = sections(spec)
    ways = ''.join(f'<a href="#{q["id"]}">{esc(q["title"])}</a>' for q in parts)
    sources = ''.join(f'<li>{esc(q["title"])}: <code>{esc(q["source"])}</code></li>' for q in parts)
    body = f'''<header><p class="eyebrow">Engineering</p><h1>How the parts work</h1>
<p class="lead">Six short explanations with a drawing each.</p></header>
<nav class="toc" aria-label="On this page">{ways}</nav>
{''.join(section(spec, q) for q in parts)}
{story_fold.fold('Where the numbers come from', f'<ul class="plain">{sources}</ul>', 'sources', basis=True)}'''
    (out_dir / 'index.html').write_text(page('How the parts work · Wayfarer engineering', 'How the push, the cold fuel, the storm refuge, the turning, the repairs and the heat '
                                             'shield of the Wayfarer work, with a drawing each.', body, 2, revision, built, HEAD, crumb=('Engineering', 'engineering/')))
