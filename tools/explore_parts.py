"""Explore · First look parts (#161): what a visitor can tap on the ship, and what the sheet then says.

A part is one of the fourteen M5 functional subsystems (shots/m5_subsystems.toml), so the nodes it covers are exactly the ones the full
viewer's Subsystems style colours. `catalogue()` gives each part a plain name, one sentence, at most two values read from
data/wayfarer_3d.toml with their canon status and source reference, an evidence mark derived from that status, and the ways on into
Explore and Science. `node_runs()` maps the first-look GLB's node indices to parts. Values are never typed here: a value comes
from its owner in the parameters, and an unknown stays OPEN.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
sys.path.insert(0, str(ROOT / 'tools'))
import marks  # noqa: E402

EVIDENCE = {key: word for key, (_, word, *_) in marks.MARKS.items()}
STATUS_EVIDENCE = {'DERIVED': 'model', 'CALCULATED': 'model', 'OPEN': 'open', 'HOLD': 'open'}

PARTS = [
    {'id': 'S01', 'eyebrow': 'Shielding', 'name': 'Bow Shield and EYE',
     'line': 'The plate that meets dust and gas first, with the EYE telescopes in its rim and the Dust Lance ahead of it.',
     'facts': [('Shield diameter', 'forward_shield.diameter', '{:.0f}'), ('Dust Lance length', 'forward_defense.dust_lance.length', '{:.0f}')],
     'actions': [('Run the dust test', 'engineering/dust/')]},
    {'id': 'S02', 'eyebrow': 'Structure', 'name': 'Spine and thrust structure',
     'line': 'The central spine carries the drive’s push from the thrust ring to every other part of the ship.',
     'facts': [('Body length', 'ship.length', '{:.1f}'), ('Body diameter', 'ship.body_diameter', '{:.0f}')],
     'actions': [('See it assembled', 'engineering/build/')]},
    {'id': 'S03', 'eyebrow': 'Habitat', 'name': 'Habitat rings',
     'line': 'Two rings turn in opposite directions, so the crew stand on the floor while the ship itself does not spin.',
     'facts': [('Ring rate', 'habitat.rpm', '{:.1f}', 'rpm'), ('Gravity at the floor', 'spin_gravity', '{:.2f}')],
     'actions': [('Walk inside', 'interior/'), ('Ring rate and gravity', 'status/#ship-state')]},
    {'id': 'S04', 'eyebrow': 'Habitat', 'name': 'Crew spaces and storm refuge',
     'line': 'The pressurized rooms in the rings, and the shielded refuge the whole crew retreats to in a radiation storm.',
     'facts': [('Crew', 'crew.rated_occupancy', '{:d}', 'people'), ('Cabin pressure', 'habitat.atmosphere.cabin_pressure_kpa', '{:.0f}', 'kPa')],
     'actions': [('Walk inside', 'interior/')]},
    {'id': 'S05', 'eyebrow': 'Fuel', 'name': 'Fusion fuel cryostats',
     'line': 'Deuterium and helium-3 kept a few degrees above absolute zero until the drive burns them.',
     'facts': [('Fuel for the whole mission', 'physics.fusion_fuel', None)],
     'actions': [('Where the fusion energy goes', 'engineering/fusion/')]},
    {'id': 'S06', 'eyebrow': 'Propellant', 'name': 'Hydrogen tanks',
     'line': 'The long tank farm holds the hydrogen the drive heats and throws out of the nozzles as reaction mass.',
     'facts': [('Reaction mass for the whole mission', 'physics.reaction_mass', None)],
     'actions': [('Fly the 0.016 c leg', 'engineering/mission/')]},
    {'id': 'S07', 'eyebrow': 'Fuel', 'name': 'Refrigeration and transfer',
     'line': 'Coolers, pumps, vents and insulation that keep the cold fuel cold and move it to the drive.',
     'facts': [],
     'actions': [('Open problems', 'engineering/#problems')]},
    {'id': 'S08', 'eyebrow': 'Power', 'name': 'Power and auxiliary equipment',
     'line': 'Batteries and distribution that keep the ship alive with the drive off and restart it from cold.',
     'facts': [('Electrical load', 'power.rating', None), ('Main battery', 'power.storage.main_battery.usable_energy_Wh', '{:.1f}')],
     'actions': [('Light the drive', 'engineering/first-ignition/')]},
    {'id': 'S09', 'eyebrow': 'Heat', 'name': 'Radiators',
     'line': 'In vacuum heat can only leave as light, so the radiator blades glow away what the drive and the crew produce.',
     'facts': [('Effective radiating area', 'radiators.effective_area', '{:,.0f}')],
     'actions': [('Fusion drive, end to end', 'engineering/fusion-ignition/')]},
    {'id': 'S10', 'eyebrow': 'Drive', 'name': 'Fusion drive',
     'line': 'One fusion core feeds a magnetic manifold and four magnetic nozzles that push the ship.',
     'facts': [('Nozzles', 'propulsion.nozzle_count', '{:d}'), ('Cruise speed', 'mission.target_speed', '{:.3f}')],
     'actions': [('Open the Fiji Drive', 'engineering/fiji-drive/')]},
    {'id': 'S11', 'eyebrow': 'Navigation', 'name': 'Communications and attitude',
     'line': 'Antennas, thrusters and momentum wheels that keep the ship pointed and in touch with home.',
     'facts': [('EYE telescope aperture', 'eye.aperture', '{:.1f}')],
     'actions': [('Go outside', 'exterior/')]},
    {'id': 'S12', 'eyebrow': 'Access', 'name': 'Corridors and service routes',
     'line': 'The routes people and drones use to reach every system for inspection and repair.',
     'facts': [],
     'actions': [('Go outside', 'exterior/')]},
    {'id': 'S13', 'eyebrow': 'Heat', 'name': 'Heat shield',
     'line': 'Three thin foils of silver and gold keep the glow of the radiators away from the crew, the tanks and the cooler radiators.',
     'facts': [('Radius of the first foil', 'radiators.outer_radius', '{:.0f}')],
     'actions': [('Why it stands here', 'engineering/#studies')]},
    {'id': 'S14', 'eyebrow': 'Structure', 'name': 'Outer beams',
     'line': 'Three beams carry the push of the engines along the outer edge of the radiators, past the crew rings and the tanks, to the Bow Shield.',
     'facts': [],
     'actions': [('How they are sized', 'engineering/#studies')]},
]
UNIT_TEXT = {'m2': 'm²', 'persons': 'people'}


def _node(spec, path):
    node = spec
    for key in path.split('.'):
        node = node[key]
    return node


def _owner(spec, path):
    """The table that carries the canon status and source of a value: the value's own table, else its nearest parent."""
    keys = path.split('.')
    for n in range(len(keys), 0, -1):
        node = _node(spec, '.'.join(keys[:n]))
        if isinstance(node, dict) and ('canon_status' in node or 'source_ref' in node):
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
        status = owner.get('canon_status', 'OPEN')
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
                      'color': [round(c, 3) for c in sub['color']],
                      'facts': [fact(spec, *f, wos_items=wos_items) for f in p['facts']],
                      'actions': [{'label': label, 'href': href} for label, href in p['actions']],
                      'maturity': sub.get('maturity', ''), 'sources': sub.get('sources', '')})
    return parts


def problems(parts, source_map):
    out = []
    for part in parts:
        if not part['line'] or len(part['facts']) > 2:
            out.append(f"part {part['id']}: needs one sentence and at most two values")
        for f in part['facts']:
            if f['source_ref'] and f['source_ref'] not in source_map:
                out.append(f"part {part['id']} {f['label']}: source_ref {f['source_ref']!r} is not in data/source_map.toml")
            if not f['known'] and 'text' in f:
                out.append(f"part {part['id']} {f['label']}: an unknown carries a value")
    return out


def plain_names():
    """Subsystem id -> the plain name, the sentence and the pages the first look and Ship 3D show for its parts."""
    return {p['id']: {'plain': p['name'], 'line': p['line'], 'pages': [{'label': label, 'href': href} for label, href in p['actions']]} for p in PARTS}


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
