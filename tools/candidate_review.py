#!/usr/bin/env python3
"""Candidate review (EC-6, issue #134): one self-contained HTML file that shows an unreleased revision's ship in the browser.

`bundle` turns a built site (tools/workflow.py web) into `wayfarer-candidate-<revision>-<digest>.html`: the Explore first-look model of
that build (meshopt GLB, embedded gzip-compressed with the SHA-256 of the GLB itself), the three.js modules it needs, and a header that names the candidate's model identity
and revision beside the released one (the model identity at `--against`, normally main) and, when the file is opened online, the live
site's. It opens from disk or from a GitHub Actions artifact link with nothing to run or install. Nothing is published.

The bundle refuses a site whose parts disagree (the first look built from another viewer GLB, another identity or revision than the
release record); the page itself refuses a model whose SHA-256 is not the recorded one and shows the mismatch instead.

    python3 tools/candidate_review.py bundle <site dir> --out <dir> [--against origin/main]
    python3 tools/candidate_review.py check <candidate.html> [<candidate.html> ...] --out <dir> [--chrome <binary>]

`check` opens each file in headless Chrome (software WebGL) as a desktop and as a phone: the header names its own revision and digest,
the model passes its integrity check and draws, the Bow, Stern and Habitat rings views frame the forward shield, the propulsion cluster
and the habitat assemblies, the mouse or one finger
turns and the wheel or two fingers zoom; a copy with one changed model byte must be refused. Two files must name different revisions.
"""
import argparse
import base64
import gzip
import hashlib
import html
import json
import math
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model_identity

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = Path(__file__).resolve().parent / 'candidate_review'
LIVE_URL = 'https://densho-media.github.io/ignition-wayfarer/'
THREE_MODULES = {
    'three': 'viewer/vendor/three/three.module.min.js',
    'three/addons/loaders/GLTFLoader.js': 'viewer/vendor/three/addons/loaders/GLTFLoader.js',
    'three/addons/controls/OrbitControls.js': 'viewer/vendor/three/addons/controls/OrbitControls.js',
    'three/addons/environments/RoomEnvironment.js': 'viewer/vendor/three/addons/environments/RoomEnvironment.js',
    'three/addons/utils/BufferGeometryUtils.js': 'viewer/vendor/three/addons/utils/BufferGeometryUtils.js',
    'meshopt': 'explore/vendor/meshopt_decoder.module.js',
}
RELATIVE_IMPORT = re.compile(r"""(from\s*|import\s*)(['"])(\.\.?/[^'"]+)\2""")
MODULE_IMPORT = re.compile(r"""^\s*(?:import|export)\b[^;'"]*?from\s*['"]([^'"]+)['"]""", re.M)
VIEWS = {'three_quarter': {'region': None}, 'bow': {'region': '^Assembly_FORWARD_SHIELD'},
         'stern': {'region': '^Assembly_PROPULSION_CLUSTER'}, 'ring': {'region': '^Assembly_HABITAT'}}
READY_SECONDS = 300
PROFILES = {
    'desktop': {'width': 1280, 'height': 800, 'deviceScaleFactor': 1, 'mobile': False, 'touch': False},
    'phone': {'width': 390, 'height': 844, 'deviceScaleFactor': 3, 'mobile': True, 'touch': True},
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def identity_at(ref, root=ROOT):
    """The model identity the given git ref approves: its current baseline and the digest of that baseline's fingerprint."""
    show = lambda path: subprocess.check_output(['git', '-C', str(root), 'show', f'{ref}:{path}'], text=True)
    baseline = json.loads(show(model_identity.BASELINES))['current']
    digest = model_identity.fingerprint_digest(json.loads(show(f'{baseline}/geometry_fingerprint.json')))
    name = Path(baseline).name
    revision = subprocess.check_output(['git', '-C', str(root), 'rev-parse', ref], text=True).strip()
    return {'ref': ref, 'revision': revision, 'baseline': name, 'digest': digest, 'id': f'{name}@{digest}'}


def module_source(site, specifier, path):
    """A vendored module with its relative imports turned into the import map's bare names, so it can load from a data: URL."""
    text = (site / path).read_text()
    if not specifier.startswith('three/addons/'):
        return text
    folder = posixpath.dirname(specifier)
    return RELATIVE_IMPORT.sub(lambda m: f'{m[1]}{m[2]}{posixpath.normpath(posixpath.join(folder, m[3]))}{m[2]}', text)


def import_map(site):
    imports = {}
    for specifier, path in THREE_MODULES.items():
        source = module_source(site, specifier, path)
        imports[specifier] = 'data:text/javascript;base64,' + base64.b64encode(source.encode()).decode()
    return json.dumps({'imports': imports})


def resolve_addon_paths(site):
    """Every relative import of the vendored addons resolves to a module the import map names."""
    missing = []
    for specifier, path in THREE_MODULES.items():
        if not specifier.startswith('three/addons/'):
            continue
        for match in MODULE_IMPORT.finditer(module_source(site, specifier, path)):
            if match[1] not in THREE_MODULES:
                missing.append(f'{specifier} imports {match[1]}')
    return missing


def geometry_state(candidate, released):
    if not candidate.get('verified'):
        return 'UNVERIFIED', 'unverified', 'Geometry NOT verified', ('NOT VERIFIED: this build\'s geometry was not checked against its own baseline '
                                             f'(built {candidate.get("built_digest") or "unknown"}); treat the view as unconfirmed.')
    if released is None:
        return 'NOT_COMPARED', 'differs', 'Not compared with a release', 'Not compared with a released model (no --against ref).'
    if released['id'] == candidate['id']:
        return 'SAME_AS_RELEASED', 'same', 'Same geometry as released', f'The same geometry as the released model (digest {candidate["digest"]}).'
    return 'DIFFERS_FROM_RELEASED', 'differs', 'Geometry differs from released', f'Differs from the released model: candidate {candidate["digest"]}, released {released["digest"]}.'


def site_problems(site, viewer, first_look, release):
    problems = []
    glb = (site / 'explore' / first_look['glb_file']).read_bytes()
    if sha256(glb) != first_look['glb_sha256']:
        problems.append('explore GLB does not match explore/build.json glb_sha256')
    insides = first_look.get('insides')
    if insides and sha256((site / 'explore' / insides['file']).read_bytes()) != insides['sha256']:
        problems.append('the insides of the ring bays do not match explore/build.json')
    if first_look['source_glb'] != viewer['glb_file']:
        problems.append(f'first look encoded {first_look["source_glb"]}, the viewer shows {viewer["glb_file"]}')
    if first_look['model_identity'] != viewer['model_identity']:
        problems.append('first look and viewer name different model identities')
    if release.get('git_revision') != viewer['git_revision']:
        problems.append(f'release.json is {release.get("git_revision")}, the viewer was built at {viewer["git_revision"]}')
    if (release.get('model') or {}).get('identity', {}).get('id') != viewer['model_identity']['id']:
        problems.append('release.json names another model identity than the viewer')
    return problems + resolve_addon_paths(site)


def embedded(model):
    return base64.b64encode(gzip.compress(model, compresslevel=9, mtime=0)).decode()


def render(template, values):
    return re.sub(r'\{\{(\w+)\}\}', lambda m: values[m[1]], template)


def bundle(site, out, against=None, root=ROOT, live_url=LIVE_URL):
    site, out = Path(site), Path(out)
    viewer = json.loads((site / 'viewer/build.json').read_text())
    first_look = json.loads((site / 'explore/build.json').read_text())
    release = json.loads((site / 'release.json').read_text())
    problems = site_problems(site, viewer, first_look, release)
    if problems:
        return {'result': 'FAIL', 'problems': problems}
    candidate = viewer['model_identity']
    released = identity_at(against, root) if against else None
    state, css, short_text, text = geometry_state(candidate, released)
    revision = viewer['git_revision']
    glb = (site / 'explore' / first_look['glb_file']).read_bytes()
    insides = first_look.get('insides')
    manifest = {'contract': 'WF_CANDIDATE_REVIEW', 'version': 1, 'revision': revision, 'dirty': viewer['git_dirty'],
                'built_utc': viewer['built_utc'], 'release': release.get('release'), 'candidate': candidate, 'released': released,
                'geometry': state, 'glb': {'sha256': first_look['glb_sha256'], 'bytes': len(glb), 'source': f"explore/{first_look['glb_file']}"},
                'insides': insides and {'sha256': insides['sha256'], 'bytes': insides['bytes'], 'source': f"explore/{insides['file']}"},
                'hidden_nodes': first_look['hidden_nodes'], 'views': VIEWS, 'live_url': live_url}
    released_text = (f"{released['id']} at {released['ref']} ({released['revision'][:7]})" if released
                     else 'not compared (built without --against)')
    page = render((TEMPLATE_DIR / 'review.html').read_text(), {
        'revision_short': revision[:7], 'revision': revision, 'dirty': ' (uncommitted changes)' if viewer['git_dirty'] else '',
        'built_utc': html.escape(viewer['built_utc']), 'candidate_id': html.escape(candidate['id']), 'geometry_class': css, 'geometry_short': html.escape(short_text),
        'geometry_text': html.escape(text), 'released_text': html.escape(released_text),
        'importmap': import_map(site), 'manifest': json.dumps(manifest).replace('</', '<\\/'),
        'glb_base64': embedded(glb), 'insides_base64': embedded((site / 'explore' / insides['file']).read_bytes()) if insides else '',
        'review_js': (TEMPLATE_DIR / 'review.js').read_text()})
    out.mkdir(parents=True, exist_ok=True)
    digest = candidate.get('built_digest') or candidate['digest']
    path = out / f'wayfarer-candidate-{revision[:7]}-{digest}.html'
    path.write_text(page)
    return {'result': 'PASS', 'file': str(path), 'bytes': path.stat().st_size, 'revision': revision, 'candidate': candidate['id'],
            'geometry': state, 'released': released and released['id']}


def tampered_copy(path, folder):
    """The same review with one byte of the embedded model changed (a mismatched asset)."""
    text = path.read_text()
    start = text.index('id="glb">') + len('id="glb">')
    end = text.index('</script>', start)
    model = bytearray(gzip.decompress(base64.b64decode(text[start:end])))
    model[len(model) // 2] ^= 0xFF
    copy = folder / f'tampered-{path.name}'
    copy.write_text(text[:start] + base64.b64encode(gzip.compress(bytes(model), mtime=0)).decode() + text[end:])
    return copy


def check(files, out, chrome_binary):
    from web_check import Chrome, Page
    from explore_check import emulate, touch_drag, pinch, camera_distance

    out.mkdir(parents=True, exist_ok=True)
    results = []

    def record(name, ok, **detail):
        results.append({'check': name, 'ok': bool(ok), **detail})
        print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f' {json.dumps(detail)[:600]}'), flush=True)

    def settle(page):
        last = None
        for _ in range(60):
            page.js('new Promise(r => setTimeout(r, 1000))', timeout=120)
            now = page.js('window.wayfarerReview.camera()')
            if last and math.dist(now[:3], last[:3]) < 0.01:
                return now
            last = now
        return last

    def open_file(page, path):
        page.send('Page.navigate', {'url': path.resolve().as_uri()})
        page.wait('!!(window.wayfarerReview && (window.wayfarerReview.ready || window.wayfarerReview.error))', READY_SECONDS)
        return page.js('({ready: window.wayfarerReview.ready, error: window.wayfarerReview.error, integrity: window.wayfarerReview.integrity, '
                       'header: document.querySelector("header").innerText, identity: document.querySelector("dl").textContent, title: document.title})')

    manifests = []
    profile_dir = Path(tempfile.mkdtemp(prefix='candidate-check-'))
    with open(out / 'chrome.log', 'w') as log:
        chrome = Chrome(chrome_binary, profile_dir, log)
        try:
            for path in files:
                text = path.read_text()
                manifest = json.loads(re.search(r'id="manifest">(.*?)</script>', text, re.S)[1].replace('<\\/', '</'))
                manifests.append(manifest)
                short, digest = manifest['revision'][:7], manifest['candidate'].get('built_digest') or manifest['candidate']['digest']
                for name, profile in PROFILES.items():
                    label = f'{short} {name}'
                    page = Page(chrome)
                    emulate(page, profile)
                    state = open_file(page, path)
                    record(f'{label}: the model passes its integrity check and draws', state['ready'] and state['integrity'] == 'match', **state)
                    if not state['ready']:
                        continue
                    record(f'{label}: the header says CANDIDATE, not released, and names its own revision and model',
                           'CANDIDATE · NOT RELEASED' in state['header'] and short in state['header'] and short in state['title']
                           and manifest['candidate']['id'] in state['identity'] and manifest['revision'] in state['identity'], header=state['header'][:400])
                    regions = page.js('window.wayfarerReview.regionsFound')
                    record(f'{label}: the bow shield, propulsion cluster and habitat assemblies are found', all(regions.values()), regions=regions)
                    cameras = {}
                    for view in ('bow', 'stern', 'ring', 'three_quarter'):
                        page.click(*page.centre_of(f'[data-view="{view}"]'))
                        page.wait(f'window.wayfarerReview.view === "{view}"', 30)
                        cameras[view] = settle(page)
                        page.screenshot(out / f'{short}_{name}_{view}.png')
                    whole = cameras['three_quarter']
                    bow, stern = cameras['bow'], cameras['stern']
                    record(f'{label}: Bow frames the bow from ahead, Stern the drive from behind, each view closer than the whole ship',
                           bow[3] > whole[3] and bow[0] > bow[3] and stern[3] < whole[3] and stern[0] < stern[3]
                           and all(camera_distance(cameras[v]) < camera_distance(whole) for v in ('bow', 'stern', 'ring')),
                           cameras={k: [round(v, 1) for v in c] for k, c in cameras.items()})
                    centre = page.js("(() => { const r = document.getElementById('view').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")
                    before = settle(page)
                    if profile['touch']:
                        touch_drag(page, centre, (centre[0] + 120, centre[1] + 30))
                        turned = settle(page)
                        pinch(page, centre, 40, 130)
                    else:
                        page.drag(centre, (centre[0] + 160, centre[1] + 40))
                        turned = settle(page)
                        page.mouse('mouseWheel', *centre, deltaX=0, deltaY=-600)
                    zoomed = settle(page)
                    record(f'{label}: {"one finger" if profile["touch"] else "the mouse"} turns, {"two fingers" if profile["touch"] else "the wheel"} zoom',
                           math.dist(before[:3], turned[:3]) > 1 and camera_distance(zoomed) < camera_distance(turned) * 0.98)
                    record(f'{label}: every view button is on screen, no horizontal overflow',
                           page.js("[...document.querySelectorAll('[data-view]')].every(b => { const r = b.getBoundingClientRect(); "
                                   "return r.bottom <= innerHeight && r.right <= innerWidth && r.height >= 44; }) && document.documentElement.scrollWidth <= innerWidth"))
                copy = tampered_copy(path, out)
                page = Page(chrome)
                emulate(page, PROFILES['desktop'])
                state = open_file(page, copy)
                record(f'{short} mismatch: a changed model byte is refused and named', state['error'] == 'mismatch' and not state['ready']
                       and 'ASSET MISMATCH' in state['header'], **state)
                page.screenshot(out / f'{short}_mismatch.png')
                copy.unlink()
        finally:
            chrome.close()
            shutil.rmtree(profile_dir, ignore_errors=True)
    if len(manifests) > 1:
        record('revisions: each file names a different revision', len({m['revision'] for m in manifests}) == len(manifests),
               revisions=[m['revision'][:7] for m in manifests], models=[m['candidate']['id'] for m in manifests])
    report = {'result': 'PASS' if results and all(r['ok'] for r in results) else 'FAIL', 'renderer': 'SwiftShader software WebGL',
              'files': [{'file': Path(f).name, 'revision': m['revision'], 'candidate': m['candidate']['id'], 'geometry': m['geometry'],
                         'released': (m['released'] or {}).get('id'), 'bytes': Path(f).stat().st_size} for f, m in zip(files, manifests)],
              'checks': results}
    (out / 'check.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='command', required=True)
    b = sub.add_parser('bundle')
    b.add_argument('site', type=Path)
    b.add_argument('--out', type=Path, required=True)
    b.add_argument('--against', help='git ref whose model identity is the released one (normally origin/main)')
    c = sub.add_parser('check')
    c.add_argument('files', type=Path, nargs='+')
    c.add_argument('--out', type=Path, required=True)
    c.add_argument('--chrome', default=shutil.which('google-chrome') or shutil.which('chromium') or '/opt/pw-browsers/chromium')
    a = ap.parse_args()
    if a.command == 'bundle':
        report = bundle(a.site, a.out, a.against)
    else:
        report = check(a.files, a.out, a.chrome)
        report = {k: report[k] for k in ('result', 'files')}
    print(json.dumps(report, indent=1))
    return 0 if report['result'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
