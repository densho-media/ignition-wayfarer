"""Links between the pages of one subject: a simulation names the studies behind it, a study its simulations and its neighbours.

Written into the finished pages, so every record can be reached from more than the list on the Engineering page.
"""

import html
import re
from pathlib import Path

NEIGHBOURS = 3
SUBJECTS = {
    'The drive': (('fusion-ignition', 'fiji-drive', 'fusion', 'first-ignition', 'ignition'), (
        'studies/fiji-drive-architecture', 'studies/fusion-ignition', 'studies/selective-fusion', 'studies/neutron-energy', 'studies/first-ignition',
        'studies/first-ignition-d', 'studies/fortress-propulsion', 'studies/ignition-failures', 'studies/vertex-compact-engine', 'studies/vertex-closure',
        'studies/accelerator-fusion', 'studies/external-pulse', 'variants/fiji-exhaust-modes', 'variants/fiji-drive', 'variants/fdp1', 'variants/halo-vertex',
        'problems/fdp1-requirements')),
    'The Vertex engine': (('fusion-ignition', 'ignition', 'breakthrough-lab'), (
        'vertex/anatomy', 'vertex/structure', 'vertex/magnets', 'vertex/plasma', 'vertex/heat', 'vertex/fiji-lattice', 'vertex/fiji-materials', 'vertex/source',
        'vertex/moving-parts', 'vertex/adaptive')),
    'Crew and acceleration': (('human-g', 'burn', 'flight', 'fortress'), (
        'studies/human-acceleration', 'studies/human-sensitivity', 'studies/sustained-burn', 'studies/acceleration-couch', 'variants/acceleration-couch',
        'studies/fortress-flight', 'studies/burn-campaign', 'studies/fortress-manoeuvre', 'studies/fortress-sprint', 'studies/fortress-s',
        'studies/fortress-envelopes', 'studies/fortress-architecture', 'studies/fortress-topology', 'studies/fortress-qualification', 'studies/fortress-wsi',
        'variants/fortress')),
    'Dust and shields': (('dust', 'dust-watch', 'protection', 'mission'), (
        'studies/dust-impacts', 'studies/dust-shield-validity', 'studies/directional-protection', 'studies/dust-protection-system',
        'studies/dust-protection-engine-thermal', 'studies/dpa-integration', 'variants/whole-ship-dust-protection', 'variants/brow-eye-closure',
        'variants/eye-lance-modes', 'studies/mission-replay', 'studies/four-burn-mission')),
    'Building the ship': (('build', 'compare', 'breakthrough-lab'), (
        'studies/assembly-sequence', 'studies/wsi-architecture', 'studies/ship-systems-architecture', 'studies/primary-structural-architecture',
        'studies/crown-structural-reverification', 'studies/hardening-reconcile', 'studies/mat2-evidence', 'studies/mat2-integration',
        'variants/habitat-crown-bracing', 'variants/reconciled-wayfarer', 'variants/redesign-layout', 'studies/graded-thermal-blade', 'studies/fuel-propellant',
        'studies/deadship', 'studies/breakthrough-lab', 'studies/wayfarer-science-coherence')),
    'How this site works': ((), (
        'studies/connected-experience', 'studies/production-integration', 'studies/mobile-runtime', 'studies/flight-state', 'studies/route-lighting',
        'studies/viewer-performance', 'studies/journey-streaming', 'studies/apprenticeship-acceptance')),
}

AT_THE_HELM = {'burn': 'A first burn', 'mission': 'Come home again', 'dust': 'A grain of dust'}


def title_of(page):
    return re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', page.read_text(), re.S)[1]).strip()


def links(engineering, slugs, up):
    return ''.join(f'<li><a href="{up}{slug}/">{html.escape(html.unescape(title_of(engineering / slug / "index.html")))}</a></li>' for slug in slugs)


def insert(page, section):
    text = page.read_text()
    page.write_text(text.replace('<footer>', f'{section}\n<footer>', 1))


def connect(engineering):
    """Add the links to every page of every subject that this build wrote."""
    engineering, studies_behind = Path(engineering), {}
    written = lambda slugs: [slug for slug in slugs if (engineering / slug / 'index.html').exists()]
    for subject, (simulations, records) in SUBJECTS.items():
        simulations, records = written(simulations), written(records)
        for simulation in simulations:
            studies_behind.setdefault(simulation, {})[subject] = records
        for i, record in enumerate(records):
            neighbours = [records[(i + step) % len(records)] for step in range(1, min(NEIGHBOURS, len(records) - 1) + 1)]
            tried = f'<p>Try it in a simulation:</p><ul>{links(engineering, simulations, "../../")}</ul>' if simulations else ''
            insert(engineering / record / 'index.html', f'<nav class="related" aria-label="Related pages"><h2>{subject}</h2>{tried}'
                   f'<p>Read next:</p><ul>{links(engineering, neighbours, "../../")}</ul></nav>')
    for simulation, subjects in studies_behind.items():
        lists = ''.join(f'<p>{subject}:</p><ul>{links(engineering, records, "../")}</ul>' for subject, records in subjects.items())
        exercise = AT_THE_HELM.get(simulation)
        if exercise:
            insert(engineering / simulation / 'index.html', f'<p class="wos-alt">Try it at the helm: <a href="../../helm/#missions">{exercise}</a></p>')
        insert(engineering / simulation / 'index.html', f'<nav class="related" aria-label="Studies behind this simulation"><details class="fold">'
               f'<summary><h2>The studies behind this simulation</h2></summary><div class="fold-body">{lists}</div></details></nav>')
