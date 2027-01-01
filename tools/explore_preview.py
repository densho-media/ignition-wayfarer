"""Explore · First look (#133): the viewer's own ship, re-encoded with meshopt, for a light three.js view before any Godot download.

`build(site, cache)` runs after the viewer and the play package are in the site. It encodes `viewer/<glb>` with the pinned
gltf-transform tools in `tools/meshopt/` (installed once per lockfile into the cache), checks that the encoded copy holds the same
nodes, meshes, materials and triangles, each at Ship 3D's place and size (encode.mjs), and writes `explore/model/ship-<sha12>.glb`, the meshopt decoder and `explore/build.json`
(with the viewer's Brow shield pattern, which the page draws through `viewer/shield.js`), and `explore/parts-<sha12>.json`: the parts a
visitor can tap, with the GLB nodes each covers and its sourced values (tools/explore_parts.py, #161).
The insides of the ring bays, which the viewer keeps in a file of their own, are encoded the same way as `explore/model/insides-<sha12>.glb`;
the page fetches them when the camera comes near a ring.
The first look's cold transfer (gzip, as Pages serves it) must stay within WIRE_BUDGET_BYTES; the insides are counted apart from it.
"""
import gzip
import hashlib
import json
import shutil
import struct
import subprocess
import tarfile
import tomllib
from pathlib import Path

import explore_parts
import wos

ENCODER_SOURCE = Path(__file__).resolve().parent / 'meshopt'
ENCODER_FILES = ('package.json', 'package-lock.json')
ENCODER_SCRIPTS = ('encode.mjs', 'ship3d.mjs')
MESHOPT_DECODER = 'package/examples/jsm/libs/meshopt_decoder.module.js'
WIRE_BUDGET_BYTES = 5_000_000
VIEW_PAGE_FILES = ('explore/index.html', 'explore/explore.css', 'explore/explore.js', 'explore/batch.js', 'part-drawing.js', 'part-drawing.css', 'explore/vendor/meshopt_decoder.module.js',
                   'explore/build.json', 'site.css', 'wos.js', 'viewer/shield.js', 'viewer/hero-look.js', 'viewer/skin.js', 'viewer/bay-insides.js')
THREE_MODULES = ('three.module.min.js', 'addons/loaders/GLTFLoader.js', 'addons/controls/OrbitControls.js',
                 'addons/environments/RoomEnvironment.js', 'addons/utils/BufferGeometryUtils.js')
FIRST_LOOK_THUMB = f'thumbs/{wos.shown_as("first-look")}-480.webp'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def gzip_bytes(path):
    return len(gzip.compress(Path(path).read_bytes(), compresslevel=6, mtime=0))


def encoder(cache):
    """The pinned encoder, installed with `npm ci` from the committed lockfile into a cache folder named by the lockfile's hash."""
    lock_hash = sha256(ENCODER_SOURCE / 'package-lock.json')[:12]
    home = Path(cache) / f'meshopt-{lock_hash}'
    if not (home / 'node_modules/.package-lock.json').exists():
        shutil.rmtree(home, ignore_errors=True)
        home.mkdir(parents=True)
        for name in ENCODER_FILES:
            shutil.copy2(ENCODER_SOURCE / name, home / name)
        subprocess.run(['npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund'], cwd=home, check=True, capture_output=True, text=True)
    for script in ENCODER_SCRIPTS:
        shutil.copy2(ENCODER_SOURCE / script, home / script)
    return home


def gltf_json(path):
    data = Path(path).read_bytes()
    length = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + length])


def model_summary(path):
    gltf = gltf_json(path)
    accessors = gltf.get('accessors', [])
    triangles = sum(accessors[p['indices']]['count'] // 3 for m in gltf.get('meshes', []) for p in m['primitives'] if 'indices' in p)
    return {'nodes': sorted(n.get('name', '') for n in gltf.get('nodes', [])), 'meshes': len(gltf.get('meshes', [])),
            'materials': len(gltf.get('materials', [])), 'triangles': triangles,
            'extensions_required': sorted(gltf.get('extensionsRequired', []))}


def parity_problems(viewer_glb, explore_glb):
    viewer, explore = model_summary(viewer_glb), model_summary(explore_glb)
    problems = [f'{key}: viewer {viewer[key]}, first look {explore[key]}' for key in ('meshes', 'materials', 'triangles') if viewer[key] != explore[key]]
    if viewer['nodes'] != explore['nodes']:
        problems.append(f'node names differ: {len(set(viewer["nodes"]) ^ set(explore["nodes"]))} not shared')
    if 'KHR_draco_mesh_compression' in explore['extensions_required']:
        problems.append('the first look still needs the Draco decoder')
    return problems, {k: explore[k] for k in ('meshes', 'materials', 'triangles', 'extensions_required')} | {'nodes': len(explore['nodes'])}


def display_only_nodes(site, viewer_build):
    packed = json.loads((site / 'viewer' / viewer_build['nodes_file']).read_text())
    return [node for node, (_, kind, *_) in packed['nodes'].items() if packed['table'][kind] in viewer_build['hero']['display_kinds']]


def drive_effect_nodes(site, viewer_build):
    if not viewer_build.get('drive_file'):
        return []
    drive = json.loads((site / 'viewer' / viewer_build['drive_file']).read_text())
    return sorted({node for nodes in drive['nodes'].values() for node in nodes})


def walk_files(site):
    play = site / 'play/play.json'
    if not play.exists():
        return []
    return sorted([play, *(site / 'play' / f for f in json.loads(play.read_text())['loads']['interior'])])


def view_files(site, glb_file, viewer_build, parts_file):
    three = [site / 'viewer/vendor/three' / m for m in THREE_MODULES]
    return [site / f for f in VIEW_PAGE_FILES] + three + [site / FIRST_LOOK_THUMB, *(site / 'viewer' / f for f in (viewer_build['shield_file'], viewer_build['skin']['glsl_file'], viewer_build['skin']['grain_file'])), site / 'explore' / glb_file,
                                                          site / 'explore' / parts_file]


def encode(home, source, staged):
    done = subprocess.run(['node', str(home / 'encode.mjs'), str(source), str(staged)], cwd=home, capture_output=True, text=True)
    lines = done.stdout.strip().splitlines()
    placement = json.loads(lines[-1]) if lines and lines[-1].startswith('{') else {'problems': [done.stderr[-2000:]]}
    if placement['problems']:
        raise ValueError(f"{staged.stem}: {'; '.join(placement['problems'])}")
    return {key: value for key, value in placement.items() if key != 'problems'}


def encoded(home, source, folder, name):
    """`source` with meshopt as folder/<name>-<sha12>.glb, how it differs from the source, and its summary."""
    staged = folder / f'{name}.glb'
    placement = encode(home, source, staged)
    named = staged.rename(folder / f'{name}-{sha256(staged)[:12]}.glb')
    problems, parity = parity_problems(source, named)
    return named, [f'{name}: {problem}' for problem in problems], parity | {'placement': placement}


def write_parts(site, explore, glb_file, viewer_build, insides_file=None):
    """explore/parts-<sha12>.json: the tappable parts (one per M5 subsystem), their nodes in the first look's files and their sheets."""
    holo = json.loads((site / 'viewer' / viewer_build['holo_file']).read_text())
    runs_in = lambda file: explore_parts.node_runs([n.get('name', '') for n in gltf_json(explore / file).get('nodes', [])], holo['nodes'])
    parts = explore_parts.catalogue()
    runs = runs_in(glb_file)
    source_map = tomllib.loads((explore_parts.ROOT / 'data/source_map.toml').read_text())['sources']
    problems = explore_parts.problems(parts, source_map) + [f"part {p['id']}: covers no node of the first-look GLB" for p in parts if p['id'] not in runs]
    text = json.dumps({'contract': 'WF_EXPLORE_PARTS', 'version': 1, 'evidence': explore_parts.EVIDENCE, 'first': explore_parts.FIRST_PARTS, 'parts': parts, 'nodes': runs,
                       'insides_nodes': runs_in(insides_file) if insides_file else {}},
                      separators=(',', ':'), ensure_ascii=False)
    parts_file = f"parts-{hashlib.sha256(text.encode()).hexdigest()[:12]}.json"
    (explore / parts_file).write_text(text)
    return parts_file, problems


def build(site, cache, three_tarball):
    site = Path(site)
    viewer_build = json.loads((site / 'viewer/build.json').read_text())
    explore = site / 'explore'
    (explore / 'model').mkdir(parents=True, exist_ok=True)
    (explore / 'vendor').mkdir(exist_ok=True)
    with tarfile.open(three_tarball) as tar:
        (explore / 'vendor/meshopt_decoder.module.js').write_bytes(tar.extractfile(MESHOPT_DECODER).read())
    viewer_glb = site / 'viewer' / viewer_build['glb_file']
    home = encoder(cache)
    ship, problems, parity = encoded(home, viewer_glb, explore / 'model', 'ship')
    glb_sha, glb_file = sha256(ship), f'model/{ship.name}'
    insides = None
    if viewer_build.get('insides'):
        rooms, room_problems, room_parity = encoded(home, site / 'viewer' / viewer_build['insides']['file'], explore / 'model', 'insides')
        problems += room_problems
        insides = {'file': f'model/{rooms.name}', 'sha256': sha256(rooms), 'bytes': rooms.stat().st_size, 'rings': viewer_build['insides']['rings'], 'parity': room_parity}
    parts_file, part_problems = write_parts(site, explore, glb_file, viewer_build, insides and insides['file'])
    problems += part_problems
    walk = walk_files(site)
    record = {'contract': 'WF_EXPLORE_FIRST_LOOK', 'version': 1, 'glb_file': glb_file, 'glb_bytes': (explore / glb_file).stat().st_size,
              'glb_sha256': glb_sha, 'insides': insides, 'source_glb': viewer_build['glb_file'], 'git_revision': viewer_build['git_revision'], 'model_identity': viewer_build['model_identity'],
              'hidden_nodes': sorted({*drive_effect_nodes(site, viewer_build), *display_only_nodes(site, viewer_build)}), 'parity': parity,
              'shield': viewer_build['shield'], 'hero': viewer_build['hero'], 'skin': viewer_build['skin'], 'shield_file': f"../viewer/{viewer_build['shield_file']}", 'parts_file': parts_file,
              'wire': {'view_gzip_bytes': None, 'insides_gzip_bytes': gzip_bytes(explore / insides['file']) if insides else 0, 'walk_gzip_bytes': sum(gzip_bytes(p) for p in walk) or None}}
    loads = view_files(site, glb_file, viewer_build, parts_file)
    record['wire']['view_gzip_bytes'] = sum(gzip_bytes(p) for p in loads if p.name != 'build.json')
    (explore / 'build.json').write_text(json.dumps(record, separators=(',', ':')))
    wire_bytes = sum(gzip_bytes(p) for p in loads)
    loads = [p.relative_to(site).as_posix() for p in loads]
    if wire_bytes > WIRE_BUDGET_BYTES:
        problems.append(f'first look {wire_bytes} bytes on the wire, over its {WIRE_BUDGET_BYTES} budget')
    return {'problems': problems, 'record': record, 'loads': loads, 'wire_gzip_bytes': wire_bytes}
