"""The engine of today's ship as a picture that explains itself: the ten groups of parts labelled on the model, how the push is made and where
the heat goes (engineering/vertex/anatomy/, and two pictures of the strip on the Engineering page).

Picture and 3D view come from the part geometry Explore Ship inspects (src/wayfarer/vertex_inspect.py). The flows are drawn between the
stations of the engine and are illustrative; web/engineering/engine-live.js turns the same scene in 3D when a visitor asks for it.
"""
import json
from html import escape as esc

import engine_picture
import ship_record
import story_fiji
import story_fold

GROUPS = {       # category of vertex_inspect: (name, what it does, where its label points in the picture, the side the label stands on)
    'MAGNETIC_NOZZLE': ('Magnetic nozzle', 'Four rings of magnets turn the burning gas into a jet that points backwards.', (547, 100), 'top'),
    'MAGNETIC_COILS': ('Fiji lattice', 'A magnetic cage. It holds the burn so that nothing solid touches it.', (867, 310), 'top'),
    'FUEL': ('Fuel lines', 'Bring in deuterium, helium-3 and the hydrogen that is thrown out with the jet.', (900, 470), 'bottom'),
    'SHIELDING': ('Shields', 'Two thick discs stop X-rays and neutrons before they reach the ship and the magnets.', (985, 240), 'top'),
    'ELECTRICAL': ('Field power', 'Starts the magnetic field and takes its energy back when the engine stops.', (1147, 305), 'top'),
    'STRUCTURE': ('Frame', 'Passes the push from the magnets on to the ship.', (893, 150), 'top'),
    'INSTRUMENTATION': ('Sensors', 'Watch the burn and show what the engine is doing.', (673, 525), 'bottom'),
    'HOT_THERMAL': ('Hot loop', 'Liquid lithium carries the heat to the radiators. Fins on the rims glow some of it away at once.', (905, 570), 'bottom'),
    'CRYOGENIC': ('Cold loop', 'Keeps the magnets at 20 to 40 degrees above absolute zero.', (1100, 560), 'bottom'),
    'SERVICE': ('Service points', 'Where the engine is mounted, connected and exchanged.', (1020, 540), 'bottom'),
}
STEPS = {
    'push': (('Fuel', 'Deuterium and helium-3 flow into the middle of the engine.'),
             ('Fusion', 'Magnets squeeze them until they fuse and glow hotter than the Sun.'),
             ('Magnetic nozzle', 'Four magnet rings bend the hot gas backwards.'),
             ('Jet', 'The gas leaves at {jet_percent:.0f} % of the speed of light, and the ship is pushed the other way.')),
    'heat': (('Engine', 'X-rays from the burn hit the shields and heat them.'),
             ('Hot loop', 'Liquid lithium picks the heat up and carries it into the ship.'),
             ('Radiators', 'It flows through the big blades until they glow.'),
             ('Space', 'The glow leaves as light. There is no air to cool the ship.')),
}
SPEED_OF_LIGHT_M_S = 299_792_458.0
TITLES = {'parts': 'What the engine is made of', 'push': 'How the push is made', 'heat': 'Where the heat goes'}
GROUP_COLOURS = {'MAGNETIC_NOZZLE': (208, 92, 178), 'MAGNETIC_COILS': (240, 178, 224), 'FUEL': (120, 176, 226), 'SHIELDING': (188, 146, 82), 'ELECTRICAL': (112, 98, 190),
                 'STRUCTURE': (146, 150, 156), 'INSTRUMENTATION': (64, 204, 200), 'HOT_THERMAL': (218, 78, 60), 'CRYOGENIC': (196, 230, 248), 'SERVICE': (238, 228, 180)}
NEUTRAL = (118, 128, 142)
HIGHLIGHTS = {'push': {'FUEL': (120, 176, 226), 'MAGNETIC_COILS': (168, 140, 222), 'MAGNETIC_NOZZLE': (208, 132, 190)},
              'heat': {'HOT_THERMAL': (232, 104, 62), 'SHIELDING': (188, 146, 82)}}
FLOW_COLOURS = {'fuel': '#8FC1F0', 'plasma': '#F3C9E6', 'jet': '#D99AC9', 'rays': '#F2D27A', 'lithium': '#FF8A4C', 'thrust': '#F4F8FC'}


def _round(points):
    return [[round(v, 2) for v in p] for p in points]


def scene(spec, manifest):
    """Everything drawn over the model, in the engine frame (metres, +X toward the bow, +Y dorsal)."""
    frame = story_fiji.data(spec)['geometry']
    stations = frame['engine_frame']
    aft_end, fore_end = stations['plasma']
    middle = (aft_end + fore_end) / 2
    panel = manifest['interfaces']['IF_VTX_TARGET_FEED']['at']
    lithium = manifest['interfaces']['IF_VTX_LITHIUM_RETURN']['at']
    crown, shield = stations['crown'][0], stations['shield'][0]
    crown_rim, shield_rim = frame['crown_radius_m'], frame['shield_radii_m'][1]
    exit_radius = stations['loops'][-1]['r']
    jet_end = -47.0
    jet = [[[aft_end, y * 0.4, z * 0.4], [crown, y * 1.2, z * 1.2], [stations['exit'], y * 2.8, z * 2.8], [jet_end, y * 5.0, z * 5.0]]
           for y, z in ((0.0, 0.0), (0.9, 0.0), (-0.9, 0.0), (0.0, 0.9), (0.0, -0.9))]
    rays = [[[middle, 0.0, 0.0], [x, y, z]] for x, y, z in (
        (shield, 5.6, -1.2), (shield, 2.8, -4.4), (shield, -4.6, 2.6), (shield, -6.4, -1.0), (crown, 4.6, -1.0), (crown, -3.8, 2.4), (crown, -4.4, -1.6))]
    return {
        'plasma': {'from': round(aft_end, 2), 'to': round(fore_end, 2), 'radius': frame['plasma_radius_m']},
        'jet': {'from': round(crown, 2), 'to': jet_end, 'radii': [frame['crown_inner_m'], round(exit_radius * 0.55, 2)]},
        'flows': {
            'push': [['fuel', _round([panel, [-8.6, -0.6, 3.0], [-9.4, 0.0, 0.0], [fore_end, 0.0, 0.0], [middle, 0.0, 0.0]])],
                     *(['jet', _round(path)] for path in jet), ['thrust', [[0.6, 0.0, 0.0], [8.0, 0.0, 0.0]]]],
            'heat': [*(['rays', _round(path)] for path in rays),
                     ['lithium', _round([[crown, -crown_rim * 0.7, crown_rim * 0.7], [shield, -shield_rim * 0.7, shield_rim * 0.7], [-9.6, -3.2, 5.8], lithium,
                                         [-2.0, -0.18, 5.8], [8.0, -0.18, 5.8]])]],
        },
        'marks': {'push': [[-9.2, 0.4, 5.8], [middle, 1.6, 0.0], [stations['loops'][1]['x'], 8.6, -1.0], [-41.0, 0.0, 0.0]],
                  'heat': [[middle, 1.6, 0.0], [-14.5, -6.6, 6.6], [6.4, 1.6, 5.8]]},
    }


def groups(drawing):
    return [{'id': key, 'slug': f'anatomy-{key.lower().replace("_", "-")}', 'name': name, 'line': line, 'colour': GROUP_COLOURS[key], 'side': side,
             'at': _round([drawing.point_near(key, *place)])[0]} for key, (name, line, place, side) in GROUPS.items()]


def publish(spec, out_dir):
    """Write the three pictures and the data of the 3D view beside the engineering pages; returns what the pages need."""
    import vertex_inspect
    manifest, geometry = vertex_inspect.manifest(spec)
    drawing = engine_picture.Drawing(manifest, geometry)
    labelled = groups(drawing)
    drawn = scene(spec, manifest)
    colours = {'parts': GROUP_COLOURS}
    for mode, highlights in HIGHLIGHTS.items():
        colours[mode] = {g['id']: highlights.get(g['id'], NEUTRAL) for g in labelled}
    for mode, palette in colours.items():
        (out_dir / f'engine-{mode}.png').write_bytes(drawing.png(palette))
    (out_dir / 'engine-geometry.bin').write_bytes(geometry)
    live = {'vertices': manifest['geometry']['vertices'], 'quantum': manifest['geometry']['quantum_m'], 'groups': labelled, 'colours': colours,
            'parts': [[p['category'], *p['geo']] for p in manifest['parts']], 'scene': drawn, 'flowColours': FLOW_COLOURS,
            'camera': {'centre': engine_picture.CENTRE_M, 'span': engine_picture.SPAN_M, 'yaw': engine_picture.YAW_DEG, 'pitch': engine_picture.PITCH_DEG,
                       'aspect': engine_picture.WIDTH / engine_picture.HEIGHT}, 'cutBehind': engine_picture.CUT_BEHIND_M}
    (out_dir / 'engine-live.json').write_text(json.dumps(live, separators=(',', ':')) + '\n')
    return {'manifest': manifest, 'groups': labelled, 'scene': drawn,
            'reach_m': story_fiji.data(spec)['geometry']['overall_length_m'],
            'jet_percent': 100 * ship_record.value(spec, 'exhaust_speed_m_s') / SPEED_OF_LIGHT_M_S}


def _pixels(points):
    return ' '.join(f'{x:.0f},{y:.0f}' for x, y, _ in map(engine_picture.project, points))


def _disc(x_m, radius_m):
    import math
    return [(x_m, radius_m * math.cos(a), radius_m * math.sin(a)) for a in (i * math.tau / 24 for i in range(24))]


def _hull(points):
    """The outline of projected points (Andrew's monotone chain), as an SVG point list."""
    flat = sorted((round(x, 1), round(y, 1)) for x, y, _ in map(engine_picture.project, points))
    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return ' '.join(f'{x:g},{y:g}' for x, y in half(flat) + half(flat[::-1]))


def overlay(engine, mode):
    """The animated drawing laid over the engine picture."""
    drawn = engine['scene']
    plasma, jet = drawn['plasma'], drawn['jet']
    glow = _hull(_disc(plasma['from'], plasma['radius']) + _disc(plasma['to'], plasma['radius']))
    flows = ''.join(f'<polyline class="flow {kind}" points="{_pixels(path)}"/>' for kind, path in drawn['flows'][mode])
    cone = _hull(_disc(jet['from'], jet['radii'][0]) + _disc(jet['to'], jet['radii'][1])) if mode == 'push' else ''
    left, right = engine_picture.project((jet['to'], 0, 0))[0], engine_picture.project((jet['from'], 0, 0))[0]
    return (f'<svg class="eng-over" viewBox="0 0 {engine_picture.WIDTH} {engine_picture.HEIGHT}" aria-hidden="true">'
            f'<defs><linearGradient id="jet-{mode}" gradientUnits="userSpaceOnUse" x1="{right:.0f}" x2="{left:.0f}" y1="0" y2="0">'
            f'<stop offset="0" stop-color="#F3C9E6" stop-opacity=".75"/><stop offset="1" stop-color="#D99AC9" stop-opacity="0"/></linearGradient>'
            f'<marker id="tip-{mode}" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="context-stroke"/></marker></defs>'
            + (f'<polygon points="{cone}" fill="url(#jet-{mode})"/>' if cone else '')
            + f'<polygon class="glow" points="{glow}"/><g style="--tip:url(#tip-{mode})">{flows}</g></svg>')


def _percent(point):
    x, y, _ = engine_picture.project(point)
    return f'left:{100 * x / engine_picture.WIDTH:.1f}%;top:{100 * y / engine_picture.HEIGHT:.1f}%'


def badges(engine, mode):
    return ''.join(f'<b class="eng-n" style="{_percent(at)}" aria-hidden="true">{i}</b>' for i, at in enumerate(engine['scene']['marks'][mode], 1))


def picture(engine, mode, up, alt):
    return (f'<img src="{up}engine-{mode}.png" width="{engine_picture.WIDTH}" height="{engine_picture.HEIGHT}" alt="{esc(alt)}" loading="lazy" decoding="async">'
            f'{overlay(engine, mode) + badges(engine, mode) if mode != "parts" else ""}')


def steps(engine, mode):
    return '<ol class="eng-steps">' + ''.join(f'<li><b>{esc(name)}</b> {esc(line.format(jet_percent=engine["jet_percent"]))}</li>' for name, line in STEPS[mode]) + '</ol>'


def label_rows(labels, width, height):
    """Labels above and below a picture, each in its own column, with a thin line to the thing it names."""
    top, bottom = (sorted((l for l in labels if l['side'] == side), key=lambda l: l['x']) for side in ('top', 'bottom'))
    lines, rows = '', []
    for row, edge in ((top, 0), (bottom, height)):
        for i, label in enumerate(row):
            column = (i + 0.5) * width / len(row)
            lines += (f'<line data-label="{esc(label["key"])}" x1="{column:.0f}" y1="{edge}" x2="{label["x"]:.0f}" y2="{label["y"]:.0f}"/>'
                      f'<circle data-label="{esc(label["key"])}" cx="{label["x"]:.0f}" cy="{label["y"]:.0f}" r="7"/>')
        rows.append('<p class="eng-labels">' + ''.join(f'<a href="{label["href"]}">{esc(label["name"])}</a>' if label['href'] else f'<span>{esc(label["name"])}</span>' for label in row) + '</p>')
    return rows[0], f'<svg class="eng-lines" viewBox="0 0 {width} {height}" aria-hidden="true">{lines}</svg>', rows[1]


def stage(engine, mode, up):
    alt = {'parts': 'One Fiji engine with its upper front quarter cut away, each group of parts in its own colour',
           'push': 'The engine cut open: fuel flows in from the right, burns in the middle and leaves to the left as a jet',
           'heat': 'The engine cut open: light from the burn hits the shields, and a hot loop carries the heat forward into the ship'}[mode]
    top = lines = bottom = ''
    if mode == 'parts':
        labels = []
        for g in engine['groups']:
            x, y, _ = engine_picture.project(g['at'])
            labels.append({'key': g['id'], 'name': g['name'], 'href': f'#{g["slug"]}', 'x': x, 'y': y, 'side': g['side']})
        top, lines, bottom = label_rows(labels, engine_picture.WIDTH, engine_picture.HEIGHT)
    return (f'<figure class="eng" data-engine="{mode}" data-src="{up}">{top}<div class="eng-view">{picture(engine, mode, up, alt)}{lines}'
            f'</div>{bottom}<button type="button" class="eng-turn" hidden>Turn it in 3D</button></figure>')


HEAD = '''
<link rel="stylesheet" href="../../engine.css">
<link rel="stylesheet" href="../../view-bar.css">
<script type="importmap">
{ "imports": { "three": "../../../viewer/vendor/three/three.module.min.js", "three/addons/": "../../../viewer/vendor/three/addons/" } }
</script>
<script type="module" src="../../engine-live.js"></script>'''


def anatomy_page(engine):
    """engineering/vertex/anatomy/: the labelled engine, its two flows, and one line for each group with the record behind it."""
    records = {c['id']: c for c in engine['manifest']['categories']}
    names = {}
    for part in engine['manifest']['parts']:
        names.setdefault(part['category'], {})[part['label']] = part['units']
    cards = ''
    for g in engine['groups']:
        c = records[g['id']]
        parts = ', '.join(f'{esc(label)}{f" ×{n}" if n > 1 else ""}' for label, n in names[g['id']].items())
        links = ', '.join([f'<a href="../../weakest-links/#{w}">{w}</a>' for w in c['weakest_links']] + [f'<a href="../../breakthrough-lab/#{b}">{b}</a>' for b in c['breakthroughs']])
        source = (f'<p>{esc(c["purpose"])} {esc(c["how"])}</p><p><b>Physics:</b> {esc(c["physics"])} <b>Speculative:</b> {esc(c["speculative"])} <b>Open:</b> {esc(c["open"])}</p>'
                  f'<p><b>Parts:</b> {parts}</p><p><b>Interfaces:</b> {", ".join(map(esc, c["interfaces"])) or "none"} · <b>Research records:</b> {links or "none"}</p>')
        cards += (f'<article class="eng-group" id="{g["slug"]}"><h3><i style="background:rgb{g["colour"]}" aria-hidden="true"></i>{esc(g["name"])}</h3><p>{esc(g["line"])}</p>'
                  f'<p class="meta">{c["parts"]} parts · <a href="../../../viewer/#view=aft&amp;eng=N1&amp;cat={g["id"]}">See them on the ship</a></p>'
                  f'{story_fold.fold("Source", source, basis=True, heading="h4")}</article>')
    return f'''<section id="anatomy">{stage(engine, "parts", "../../")}
<p class="meta">One of the four engines, drawn from the ship model with its upper front quarter cut away. The bow is to the right. The colours only tell the groups apart.</p>
<div class="eng-groups">{cards}</div></section>
<section id="push"><h2>{TITLES["push"]}</h2>{stage(engine, "push", "../../")}{steps(engine, "push")}
<p class="meta">The moving lines are drawn, not simulated. The ship has {len(engine["manifest"]["engines"])} engines like this one.</p></section>
<section id="heat"><h2>{TITLES["heat"]}</h2>{stage(engine, "heat", "../../")}{steps(engine, "heat")}
<p><a class="go" href="../../../viewer/#blade=3.heat">Follow the heat into a radiator blade</a></p>
<p class="meta">The radiators are on the ship, not on the engine. With today's physics the engine takes far more heat than they can lose:
<a href="../../fusion/">see where the energy goes</a>.</p></section>'''
