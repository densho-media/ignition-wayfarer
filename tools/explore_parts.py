"""Explore · First look parts (#161): what a visitor can tap on the ship, and what the sheet then says.

A part is one of the M5 functional subsystems (shots/m5_subsystems.toml), so the nodes it covers are exactly the ones the full
viewer's Subsystems style colours. `catalogue()` gives each part a plain name, two short sentences (what it is, what it does), its small
drawing (part_drawings.py), at most two values read from data/wayfarer_3d.toml with their canon status and source reference, an
evidence mark derived from that status, and the ways on: the first leads to the deeper explanation of the same part and is the
sheet's main button. `node_runs()` maps the first-look GLB's node indices to parts. Values are never typed here: a value comes from
its owner in the parameters, and an unknown stays OPEN.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
sys.path.insert(0, str(ROOT / 'tools'))
import marks  # noqa: E402
import part_drawings  # noqa: E402

EVIDENCE = {key: word for key, (_, word, *_) in marks.MARKS.items()}
STATUS_EVIDENCE = {'DERIVED': 'model', 'CALCULATED': 'model', 'OPEN': 'open', 'HOLD': 'open'}

PARTS = [
    {'id': 'S01', 'eyebrow': 'Shielding', 'name': 'Bow Shield',
     'line': 'The last wall at the front of the ship. Its steep cone stops what the layers ahead leave of a dust grain.',
     'facts': [('Shield diameter', 'forward_shield.diameter', '{:.0f}'), ('Slope of the cone', 'forward_shield.steep_cone.slope_deg', '{:.0f}', '°')],
     'actions': [('Run the dust test', 'engineering/dust/')]},
    {'id': 'S02', 'eyebrow': 'Structure', 'name': 'Spine',
     'line': 'The main beam of the ship, from the engines to the Bow Shield. It carries the push, together with the three outer beams.',
     'facts': [('Body length', 'ship.length', '{:.1f}'), ('Body diameter', 'ship.body_diameter', '{:.0f}')],
     'actions': [('How the push gets through', 'engineering/parts/#push'), ('See it assembled', 'engineering/build/')]},
    {'id': 'S03', 'eyebrow': 'Living', 'name': 'Living rings',
     'line': 'Two turning rings where the crew live. The turning presses their feet to the floor, and the ship itself does not spin.',
     'facts': [('Turning rate', 'habitat.rpm', '{:.1f}', 'rpm'), ('Gravity at the floor', 'spin_gravity', '{:.2f}')],
     'actions': [('How the rings work', 'engineering/#part-rings'), ('Walk inside', 'interior/'), ('Turning rate and gravity', 'status/#ship-state')]},
    {'id': 'S04', 'eyebrow': 'Living', 'name': 'Rooms and storm shelter',
     'line': 'The rooms in the rings and one shielded room in the middle of the ship. In a radiation storm the whole crew moves into the middle.',
     'facts': [('Crew', 'crew.rated_occupancy', '{:d}', 'people'), ('Cabin pressure', 'habitat.atmosphere.cabin_pressure_kpa', '{:.0f}', 'kPa')],
     'actions': [('How the storm shelter works', 'engineering/parts/#refuge'), ('Walk inside', 'interior/')]},
    {'id': 'S05', 'eyebrow': 'Fuel', 'name': 'Fuel tanks',
     'line': 'Tanks for the fuel that burns, helium-3 and deuterium. They keep it close to absolute zero until the engines need it.',
     'facts': [('Fuel for the whole trip', 'physics.fusion_fuel', None)],
     'actions': [('Where the fusion energy goes', 'engineering/fusion/')]},
    {'id': 'S06', 'eyebrow': 'Propellant', 'name': 'Hydrogen tanks',
     'line': 'Long tanks full of liquid hydrogen. The engines heat it and throw it out behind the ship, and that pushes the ship forward.',
     'facts': [('Hydrogen for the whole trip', 'physics.reaction_mass', None)],
     'actions': [('How the tanks set the trip', 'engineering/#part-tanks'), ('Fly the whole trip', 'engineering/mission/')]},
    {'id': 'S07', 'eyebrow': 'Fuel', 'name': 'Coolers and pumps',
     'line': 'Coolers, pumps and insulation round the tanks. They keep the fuel cold and move it to the engines.',
     'facts': [],
     'actions': [('How the fuel stays cold', 'engineering/parts/#cold'), ('What is not solved yet', 'engineering/problems/')]},
    {'id': 'S08', 'eyebrow': 'Power', 'name': 'Batteries',
     'line': 'Batteries and cables for the time when the engines are off. They keep the crew alive and start the engines again.',
     'facts': [('Electrical load', 'power.rating', None), ('Main battery', 'power.storage.main_battery.usable_energy_Wh', '{:.1f}')],
     'actions': [('Light the drive', 'engineering/first-ignition/')]},
    {'id': 'S09', 'eyebrow': 'Heat', 'name': 'Radiators',
     'line': 'Large blades that glow. In space heat can only leave as light, so they shine away what the engines and the crew produce.',
     'facts': [('Effective radiating area', 'radiators.effective_area', '{:,.0f}')],
     'actions': [('How the radiators work', 'engineering/#part-radiators'), ('Follow the fire to the push', 'engineering/fusion-ignition/')]},
    {'id': 'S10', 'eyebrow': 'Drive', 'name': 'Engines',
     'line': 'Four engines at the stern. In each one fuel fuses, and magnets send the hot gas out behind the ship.',
     'facts': [('Nozzles', 'propulsion.nozzle_count', '{:d}'), ('Cruise speed', 'mission.target_speed', '{:.3f}')],
     'actions': [('What an engine does', 'engineering/fiji-drive/')]},
    {'id': 'S11', 'eyebrow': 'Navigation', 'name': 'Antennas and thrusters',
     'line': 'Wheels, thrusters and antennas. They turn the ship and keep it in touch with home.',
     'facts': [],
     'actions': [('How the ship turns', 'engineering/parts/#turning'), ('Go outside', 'exterior/')]},
    {'id': 'S12', 'eyebrow': 'Access', 'name': 'Corridors and airlocks',
     'line': 'Tunnels, airlocks and outside rails. People and drones use them to reach what needs a check or a repair.',
     'facts': [],
     'actions': [('Follow a repair', 'engineering/parts/#repair'), ('Go outside', 'exterior/')]},
    {'id': 'S13', 'eyebrow': 'Shielding', 'name': 'Front layers',
     'line': 'Two closed layers of thin plates far ahead of the shield. A dust grain bursts on them and spreads out before it lands. Drones exchange a broken plate; 60 new ones wait behind the shield.',
     'facts': [('Far layer ahead of the shield', 'forward_shield.front_layers.extended_standoff_m.1', '{:.0f}'),
               ('Spare plates in each of three racks', 'forward_shield.plate_magazine.plates_per_rack', '{:d}', 'plates')],
     'actions': [('See a grain arrive', 'engineering/protection/')]},
    {'id': 'S14', 'eyebrow': 'Shielding', 'name': 'Dust lances',
     'line': 'Seven poles that hold the front layers. Their magnetic field guides charged fragments aside, but it cannot move whole grains.',
     'facts': [('Outer lances round the centre one', 'forward_shield.lance_set.outer_count', '{:d}', 'lances')],
     'actions': [('Look at it closely', 'engineering/protection/#part-lance'), ('How sure is this?', 'engineering/protection/#sure')]},
    {'id': 'S15', 'eyebrow': 'Shielding', 'name': 'Dust guns',
     'line': 'Four guns on arms beside the shield. They turn with the flight, also while the ship turns and brakes, and have three tools: a thin curtain, light and a hammer.',
     'facts': [('Time to swing an arm out', 'reconciled.front_arms.swing_s', '{:.0f}', 's'),
               ('Gun head, half its width', 'forward_shield.gun_arms.head_radius_m', '{:.1f}', 'm')],
     'actions': [('Look at it closely', 'engineering/protection/#part-gun'), ('How sure is this?', 'engineering/protection/#sure')]},
    {'id': 'S16', 'eyebrow': 'Sensing', 'name': 'Telescopes',
     'line': 'Four telescopes on arms behind the rim. They look far ahead for dust, rocks and ice.',
     'facts': [('Mirror width', 'eye.aperture', '{:.1f}')],
     'actions': [('Look at it closely', 'engineering/protection/#part-eye'), ('How sure is this?', 'engineering/protection/#sure')]},
    {'id': 'S17', 'eyebrow': 'Shielding', 'name': 'Braking shields',
     'line': 'Shields for the stern and the back of the bow rim. To brake, the ship flies tail first, and they meet the dust.',
     'facts': [('Stern Shield radius', 'reconciled.stern_shield.bands_m.6', '{:.1f}', 'm')],
     'actions': [('See a grain arrive', 'engineering/protection/')]},
    {'id': 'S18', 'eyebrow': 'Sensing', 'name': 'Scouts',
     'line': 'Six small probes parked in the rim. They fly far ahead, measure the dust there and report by laser.',
     'facts': [],
     'actions': [('Look at it closely', 'engineering/protection/#part-scout'), ('How sure is this?', 'engineering/protection/#sure')]},
    {'id': 'S19', 'eyebrow': 'Heat', 'name': 'Heat shield',
     'line': 'Three thin, shiny foils beside the hot radiators. They keep the glow away from the crew and the tanks.',
     'facts': [('Shield radius', 'radiators.outer_radius', '{:.0f}')],
     'actions': [('How the heat shield works', 'engineering/parts/#heat-shield'), ('See it assembled', 'engineering/build/')]},
    {'id': 'S20', 'eyebrow': 'Structure', 'name': 'Outer beams',
     'line': 'Three beams along the outer edge of the radiators. They carry part of the push past the rings and tanks to the Bow Shield.',
     'facts': [],
     'actions': [('How the push gets through', 'engineering/parts/#push'), ('See them assembled', 'engineering/build/')]},
]
MAIN_SYSTEMS = [
    {'id': 'structure', 'name': 'Structure', 'icon': 'beams', 'parts': ('S02', 'S20', 'CTX'),
     'line': 'The bones of the ship. Everything else hangs on them, and they carry the push of the engines from the stern to the bow.'},
    {'id': 'protection', 'name': 'Protection', 'icon': 'shield', 'parts': ('S01', 'S13', 'S14', 'S15', 'S17'),
     'line': 'What stops the dust. At this speed one grain hits like an explosion, so the ship meets it in several steps.'},
    {'id': 'living', 'name': 'Living', 'icon': 'habitat', 'parts': ('S03', 'S04', 'S12'),
     'line': 'Where people live, sleep and work, and the ways between the rooms and to the outside.'},
    {'id': 'propulsion', 'name': 'Propulsion', 'icon': 'propulsion', 'parts': ('S10', 'S05', 'S06', 'S07'),
     'line': 'What moves the ship: the four engines, the tanks that feed them, and the coolers and pumps between.'},
    {'id': 'power', 'name': 'Power and heat', 'icon': 'power', 'parts': ('S09', 'S19', 'S08'),
     'line': 'What keeps the ship running and cool. Batteries store power, and the glowing blades send the heat into space.'},
    {'id': 'sensing', 'name': 'Sensing and steering', 'icon': 'antenna', 'parts': ('S16', 'S18', 'S11'),
     'line': 'The eyes and the balance of the ship. They look ahead, talk to home and turn the ship.'},
]
UNSORTED_PART = {'plain': 'Hull and small parts', 'line': 'The outer hull and small pieces that belong to no other group.', 'pages': []}
FIRST_PARTS = ('S01', 'S03', 'S06', 'S05', 'S09', 'S10')      # the parts list opens with these, bow to stern
UNIT_TEXT = {'m2': 'm²', 'persons': 'people'}


def _node(spec, path):
    node = spec
    for key in path.split('.'):
        node = node[int(key)] if isinstance(node, list) else node[key]
    return node


def _owner(spec, path):
    """The table that carries the canon status and source of a value: the value's own table, else its nearest parent."""
    keys = path.split('.')
    for n in range(len(keys), 0, -1):
        node = _node(spec, '.'.join(keys[:n]))
        if isinstance(node, dict) and ('canon_status' in node or 'source_ref' in node or 'status' in node):
            return node
    return {}


def evidence(canon_status, known, track=None):
    if not known:
        return 'open'
    if track == 'F':
        return 'fic'
    return STATUS_EVIDENCE.get(canon_status, 'target')


def _scaled(value, unit):
    if unit == 'Wh' and value >= 1e6:
        return value / 1e6, 'MWh'
    return value, unit


def fact(spec, label, path, fmt, unit_text=None, wos_items=()):
    if path in wos_items:
        item = wos_items[path]
        value, unit, status, source, track = item.get('value'), item.get('unit'), item['canon_status'], item.get('source_ref'), None
        known = item['known']
    else:
        node, owner = _node(spec, path), _owner(spec, path)
        if isinstance(node, dict):
            known = node.get('known', 'value' in node)
            value, unit = node.get('value') if known else None, node.get('unit')
        else:
            known, value, unit = True, node, owner.get('unit')
        status = owner.get('canon_status', owner.get('status', 'OPEN'))
        source = owner.get('source_ref') or owner.get('evidence_ref')
        track = owner.get('track')
    if unit is None and path.endswith('_Wh'):
        unit = 'Wh'
    unit = unit_text or unit
    out = {'label': label, 'known': bool(known), 'canon_status': status, 'source_ref': source}
    if known:
        value, unit = _scaled(value, unit)
        out['text'] = fmt.format(value) if fmt else str(value)
    out['unit'] = UNIT_TEXT.get(unit, unit) or ''
    out['evidence'] = evidence(status, known, track)
    return out


def catalogue(spec=None):
    import representation
    import wos
    if spec is None:
        import spec as spec_module
        spec = spec_module.load(ROOT)[0]
    items = wos.status(spec)['items']
    wos_items = {'spin_gravity': items['spin_gravity']}
    subsystems = {s['id']: s for s in representation.load_subsystems(ROOT, 'm5_subsystems.toml')}
    parts = []
    for p in PARTS:
        sub = subsystems[p['id']]
        parts.append({'id': p['id'], 'eyebrow': p['eyebrow'], 'name': p['name'], 'subsystem': sub['name'], 'line': p['line'],
                      'drawing': part_drawings.drawing(spec, p['id']),
                      'color': [round(c, 3) for c in sub['color']],
                      'facts': [fact(spec, *f, wos_items=wos_items) for f in p['facts']],
                      'actions': [{'label': label, 'href': href} for label, href in p['actions']],
                      'maturity': sub.get('maturity', ''), 'sources': sub.get('sources', '')})
    return parts


def problems(parts, source_map):
    out = []
    for part in parts:
        if not part['line'] or len(part['facts']) > 2:
            out.append(f"part {part['id']}: needs its sentences and at most two values")
        for f in part['facts']:
            if f['source_ref'] and f['source_ref'] not in source_map:
                out.append(f"part {part['id']} {f['label']}: source_ref {f['source_ref']!r} is not in data/source_map.toml")
            if not f['known'] and 'text' in f:
                out.append(f"part {part['id']} {f['label']}: an unknown carries a value")
    return out


def plain_names():
    """Subsystem id -> the plain name, the two sentences and the pages the first look and Ship 3D show for its parts."""
    return {p['id']: {'plain': p['name'], 'line': p['line'], 'pages': [{'label': label, 'href': href} for label, href in p['actions']]} for p in PARTS} | {'CTX': UNSORTED_PART}


def main_systems():
    """The six main systems More views opens with, each with the subsystems inside it (ids of plain_names)."""
    return [{**system, 'parts': list(system['parts'])} for system in MAIN_SYSTEMS]


def node_runs(node_names, node_subsystem):
    """Per part, the first-look GLB's node indices it covers (the GLB keeps the viewer's node order), as alternating gaps and run
    lengths: [gap, length, gap, length, ...], each gap counted from the end of the run before it (the first from index 0)."""
    runs = {}
    for index, name in enumerate(node_names):
        entry = node_subsystem.get(name)
        sid = entry[0] if isinstance(entry, list) else entry
        if not sid or sid == 'CTX':
            continue
        part = runs.setdefault(sid, [])
        if part and part[-1][1] == index - 1:
            part[-1][1] = index
        else:
            part.append([index, index])
    encoded = {}
    for sid, part in runs.items():
        flat, end = [], 0
        for first, last in part:
            flat += [first - end, last - first + 1]
            end = last + 1
        encoded[sid] = flat
    return encoded
