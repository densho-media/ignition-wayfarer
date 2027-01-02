"""Wayfarer website (WEB-001 explorer, WEB-002 site): a start page and independently loaded experiences, from the saved assets.

`run()` (workflow.py web) assembles a static site from `web/`:
  index.html, site.css   start page: two choices, the release line; loads no engine, model or library
  explore/               Explore · First look (#133): the viewer's GLB re-encoded with meshopt in a light three.js page, within 5 MB
                         on the wire, with the ways into the walk, the spacewalk and the full viewer; no Godot file before Start
  viewer/                Explore Ship: the saved COAST vehicle as a Draco GLB (export/godot.py --out --draco, checked against its
                         manifest) in a pinned three.js viewer; build.json names the content-addressed model files
  interior/, exterior/   Explore Interior (the walk, EXC-001) and Explore Exterior (EVA Operations, EVA-OPS-001): one launcher each
  play/                  the shared Godot Web export of both scenes (tools/web_play.py), the launchers' script; its own address redirects to explore/
  status/                technical status page over release.json
  engineering/           the engineering story: goal, constraints, the ship today, lab/ work and open problems (tools/story.py)
  release.json           release manifest: identity, toolchain, inputs, every file's size and SHA-256, the experiences, checks
Every path in the site is relative, so it serves from any subpath (GitHub Pages /ignition-wayfarer/) or another static host.
It never builds or edits geometry: build first (pipeline), and pass that run with `--pipeline-run` to record its geometry diff.
Before returning PASS it checks that every local reference in the site resolves and that files and the start page stay in budget.
"""
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request

import explore_parts
import explore_preview
import model_identity
import play_characters
import pipeline
import room_files
import story
import web_identity
import web_play
import wos
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/wayfarer'))
import blade_inspection
import habitat_ring
import production_detail
import representation
import fuel_system
import ship_skin
import vertex_cluster
import vertex_inspect
import vertex_magnet
from spec import load as load_spec
from workflow import write_lock

THREE = {'version': '0.170.0', 'url': 'https://registry.npmjs.org/three/-/three-0.170.0.tgz',
         'integrity': 'sha512-FQK+LEpYc0fBD+J8g6oSEyyNzjp+Q7Ks1C568WWaoMRLW+TkNNWmenWeGgJjV105Gd+p/2ql1ZcjYvNiPZBhuQ=='}
# The module files the viewer imports, from the npm package: (package path, site path under vendor/three/).
THREE_FILES = [('build/three.module.min.js', 'three.module.min.js'), ('LICENSE', 'LICENSE'),
               *[(f'examples/jsm/{p}', f'addons/{p}') for p in (
                   'controls/OrbitControls.js', 'loaders/GLTFLoader.js', 'loaders/DRACOLoader.js',
                   'utils/BufferGeometryUtils.js', 'environments/RoomEnvironment.js')],
               *[(f'examples/jsm/libs/draco/gltf/{p}', f'draco/{p}') for p in ('draco_decoder.wasm', 'draco_wasm_wrapper.js')]]
CACHE = Path.home() / '.cache/wayfarer/web'
COUCH_FIGURE = f'engineering/{play_characters.COUCH_FILE}'
YARD_WORKER = f'engineering/{play_characters.YARD_WORKER_FILE}'
GLB_LIMIT = 95_000_000          # GitHub Pages refuses files over 100 MB
SITE_LIMIT = 900_000_000        # GitHub Pages: a published site may be at most 1 GB
# Download budgets per experience (bytes before compression), set from the 2026-10-22 measurement with headroom: start page 6.6 kB,
# viewer 7.35 MB, play 62.9 MB (engine 39.5 MB, pack 23.1 MB). A larger build fails here instead of silently slowing the site.
START_BUDGET = 96_000            # index.html + site.css + wos.js raw (WOS shell, Overview cards and fact tiles, owner briefs 2026-11-21; 88.8 kB = 21.4 kB gzip)
# The Overview's pictures (committed WebP thumbnails, tools/thumbs.py), counted apart from the code at the largest size each
# srcset can pick, one source of the hero's <picture> per device (153 kB with the doors' pictures on 2026-12-25); lazy cards below the fold load only when scrolled to.
START_IMAGE_BUDGET = 160_000
VIEWER_BUDGET = 12_000_000
PLAY_BUDGET = 90_000_000
# Explore Ship's engine part inspection (Vertex Engine 1.1), fetched only when someone opens it: the part records and their meshes.
INSPECT_BUDGET = 600_000
# The insides of the ring bays, fetched only when a visitor comes near a ring or looks into it.
INSIDES_BUDGET = 3_000_000
# The suited workers of the Luna Yard visit (164 kB on 2026-12-25), fetched only when someone opens the visit.
YARD_WORKER_BUDGET = 200_000
LIMITATIONS = [
    'REP_PROXY geometry throughout: a display model generated from the parameters, not a measurement source (Draco quantizes '
    'viewer positions to about 1.5 cm).',
    'Inside is the walk (EXC-001): from the development station into Wayfarer and round either living ring. '
    'Outside is EVA Operations (EVA-OPS-001), a TRAINING SIMULATION on finite nitrogen; flight EVA stays HOLD (S&E 45 O-07).',
    'Outside has touch controls (MOB-002), not yet tested on a real phone; the suit and drone are proxies in the browser package.',
    'The MPFB characters are not in the browser package: a proxy body stands in (presentation only).',
    'The browser build is single-threaded WebGL 2 (Godot Compatibility); the native Godot build stays the gameplay and physics reference.',
    'Key labels in the browser show US key positions (the Web display server cannot map physical keys to the layout).',
    'Tested automatically in headless Chromium with software WebGL; Firefox, Safari, phones and real-GPU frame rates are not verified '
    'by CI (see docs/wayfarer-web-experience-plan.md).',
    'GitHub Pages caches each file for 10 minutes; engine, pack and model files are content-named so a new release never mixes files.',
]
INSIDES = 'insides.glb'
INSIDES_NEAR_M = 45.0            # a camera this far from a ring's floor asks for them, a flight or two of the wheel before it could look into a bay
BAY_ANCHOR = re.compile(r'WF-RING-[AB]\.BAY\.')
SKIP = {'README.md', 'play/shell.html'}      # in the repository, not the site (the shell is a Godot export input)
ALLOWED_EXTENSIONS = {'KHR_draco_mesh_compression', 'KHR_materials_emissive_strength'}


def three_package():
    """The pinned npm tarball, downloaded once into the cache and checked against its registry integrity."""
    path = CACHE / Path(THREE['url']).name
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(THREE['url'], timeout=120) as response:
            path.with_suffix('.part').write_bytes(response.read())
        path.with_suffix('.part').rename(path)
    algorithm, expected = THREE['integrity'].split('-', 1)
    if base64.b64encode(hashlib.new(algorithm, path.read_bytes()).digest()).decode() != expected:
        path.unlink()
        raise ValueError(f'three {THREE["version"]}: tarball integrity mismatch (deleted the cached copy)')
    return path


def vendor_three(site):
    with tarfile.open(three_package()) as tar:
        for src, dst in THREE_FILES:
            target = site / 'vendor/three' / dst
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(tar.extractfile(f'package/{src}').read())


def slim_glb(path):
    """GFX-WSI11 (2026-12-04): the browser copy's JSON chunk without bytes the viewer never reads, lossless for the drawn model. Every
    number is written as the shortest decimal that reads back as the same float32 (Blender writes float32 values with float64 digits),
    the node extras (wf_runtime_id repeats the node name), mesh names (the viewer picks by node) and default primitive modes go. The
    binary chunk (Draco geometry) is untouched; the Godot package keeps the full GLB. Returns (json_bytes_before, json_bytes_after)."""
    def f32(v):
        return struct.unpack('<f', struct.pack('<f', v))[0]
    def short(v):
        if v != v or v in (float('inf'), float('-inf')):
            return v
        t = f32(v)
        for p in range(1, 10):
            s = float(f'{t:.{p}g}')
            if f32(s) == t:
                return int(s) if s == int(s) and abs(s) < 2**53 else s
        return t
    def walk(o):
        if isinstance(o, float):
            return short(o)
        if isinstance(o, list):
            return [walk(x) for x in o]
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        return o
    data = Path(path).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    gltf, rest = json.loads(data[20:20 + n]), data[20 + n:]
    for node in gltf.get('nodes', []):
        node.pop('extras', None)
    for mesh in gltf.get('meshes', []):
        mesh.pop('name', None)
        for prim in mesh.get('primitives', []):
            if prim.get('mode') == 4:
                prim.pop('mode')
    text = json.dumps(walk(gltf), separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, 20 + len(text) + len(rest)) + struct.pack('<II', len(text), 0x4E4F534A) + text + rest)
    return n, len(text)


def bay_insides(s, manifest):
    """The nodes a visitor sees only from inside a ring: the fit-out packs that stand in the bays."""
    in_a_bay = {assembly for assembly, record in production_detail.pack_assemblies(s).items() if BAY_ANCHOR.match(record['anchor'])}
    return sorted(r['node'] for r in manifest['nodes'] if r.get('assembly') in in_a_bay)


def ring_places(s):
    """The circles the bays lie on, in the runtime frame, and how near a camera has to come before it could look into one."""
    return dict(x_m=habitat_ring.centers(s), radius_m=habitat_ring.floor(s), near_m=INSIDES_NEAR_M)


def encode_ship3d(root, work, log, insides=(), surface=True):
    """work/wayfarer.glb, the plain export, as Ship 3D's Draco file with the Brow's inspection surface (surface=False: the same encoding of
    the export alone), and the nodes of `insides` as work/insides.glb. ship3d.mjs compares both with the export; its report comes back, and the
    plain file stays if it finds a problem."""
    drawn = []
    if surface:
        code = pipeline.subprocess_runner(pipeline.blender(root / 'src/wayfarer/export/ship3d_surface.py', root, work / 'ship3d_surface'),
                                          log, root, pipeline.STEP_TIMEOUT)
        if code:
            return {'problems': [f'ship3d_surface.py: exit {code}', *pipeline.failure_tail(log)]}
        drawn = [work / 'ship3d_surface']
    encoded, listed = work / 'ship3d.glb', work / 'insides.json'
    listed.write_text(json.dumps(list(insides)))
    done = subprocess.run(['node', explore_preview.encoder(CACHE) / 'ship3d.mjs', work / 'wayfarer.glb', work / 'manifest.json', encoded, listed, work / INSIDES, *drawn],
                          capture_output=True, text=True)
    lines = done.stdout.strip().splitlines()
    report = json.loads(lines[-1]) if lines and lines[-1].startswith('{') else {'problems': [done.stderr[-2000:]]}
    if not report['problems']:
        encoded.replace(work / 'wayfarer.glb')
    return report


def check_glb(path, manifest, nodes=None):
    """Header, JSON chunk, extensions, node identities and assembly groups against the export manifest, or against the `nodes` of it the file holds."""
    data = path.read_bytes()
    magic, version, length = struct.unpack('<4sII', data[:12])
    chunk_length, chunk_type = struct.unpack('<II', data[12:20])
    problems = []
    if magic != b'glTF' or version != 2 or length != len(data) or chunk_type != 0x4E4F534A:
        problems.append(f'not a glTF 2.0 binary: magic {magic!r}, version {version}, length {length}/{len(data)}')
        return {'ok': False, 'problems': problems}
    gltf = json.loads(data[20:20 + chunk_length])
    names = [n.get('name', '') for n in gltf.get('nodes', [])]
    meshes = {n for n in names if n.startswith('WF_')}
    whole = nodes is None
    expected = {r['node'] for r in manifest['nodes']} if whole else set(nodes)
    groups = sorted({n.split('.')[0] for n in names if n.startswith('Assembly_')})
    unknown = set(gltf.get('extensionsRequired', [])) - ALLOWED_EXTENSIONS
    if meshes != expected:
        problems.append(f'mesh nodes differ from the manifest: {len(meshes - expected)} extra, {len(expected - meshes)} missing')
    if whole and groups != sorted(g for g in manifest['groups'] if g.startswith('Assembly_')):
        problems.append(f'assembly groups differ from the manifest: {groups}')
    if unknown:
        problems.append(f'required extensions the viewer does not load: {sorted(unknown)}')
    if not 0 < len(data) < GLB_LIMIT:
        problems.append(f'GLB size {len(data)} bytes outside (0, {GLB_LIMIT})')
    if min(manifest['bounds_runtime_m']['size']) <= 0:
        problems.append('empty export bounds')
    return {'ok': not problems, 'problems': problems, 'bytes': len(data), 'nodes': len(names), 'mesh_nodes': len(meshes),
            'meshes': len(gltf.get('meshes', [])), 'materials': len(gltf.get('materials', [])), 'assemblies': groups,
            'extensions_required': gltf.get('extensionsRequired', [])}


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def pipeline_record(root, run_dir):
    """The geometry check this site rests on: a PASS pipeline run on the current inputs with an empty geometry diff."""
    summary = json.loads((Path(run_dir) / 'summary.json').read_text())
    diff = summary.get('geometry_diff') or {}
    record = {'run': Path(run_dir).name, 'result': summary.get('result'), 'verification': summary.get('verification'),
              'steps': summary.get('steps'), 'seconds': summary.get('seconds'), 'geometry_diff': {
                  'baseline': Path(diff.get('baseline', '')).name, 'result': diff.get('result'),
                  **{k: diff.get(k) for k in ('changed', 'added', 'removed', 'links_changed')}}}
    fingerprint = Path(run_dir) / 'fingerprint.json'
    if fingerprint.exists():
        record['built_digest'] = model_identity.fingerprint_digest(json.loads(fingerprint.read_text()))
    if summary.get('result') != 'PASS' or diff.get('result') != 'PASS':
        raise ValueError(f'pipeline run {record["run"]} is not a PASS with a passing geometry diff')
    if summary.get('input_sha256') != pipeline.input_hashes(root):
        raise ValueError(f'pipeline run {record["run"]} was built from other inputs than the current data')
    return record


def run(root, out=None, pipeline_run=None, draco=True, with_play=True, native=False, native_check=True, characters=None, release_build=False):
    started = time.monotonic()
    with write_lock(root) as lock:
        if lock is None:
            return {'result': 'BUSY'}
        run_dir = root / 'runs' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-web')
        work, site = run_dir / 'work', Path(out).resolve() if out else run_dir / 'site'
        if site.exists():
            shutil.rmtree(site)
        work.mkdir(parents=True)
        site.mkdir(parents=True)
        vehicle = root / 'assets/wayfarer/WF_WAYFARER_001.blend'
        if not vehicle.exists():
            return {'result': 'FAIL', 'step': 'assets', 'reason': 'no saved vehicle; run the pipeline (full build) first'}
        built = pipeline_record(root, pipeline_run) if pipeline_run else None
        revision, changed_tracked = git(root, 'rev-parse', 'HEAD'), git(root, 'diff', '--name-only', 'HEAD').splitlines()
        dirty = bool(changed_tracked)
        if release_build and dirty:
            return {'result': 'FAIL', 'step': 'clean-tree', 'changed': changed_tracked[:20],
                    'reason': f'tracked files differ from {revision[:7]}, so release.json could not prove the site matches its commit; '
                              'a build step wrote a tracked file'}
        identity = {'git_revision': revision, 'git_dirty': dirty, 'build': 'saved assets, browser copy (WEB-001)',
                    'inputs': pipeline.input_hashes(root)}
        (work / 'build_identity.json').write_text(json.dumps(identity, indent=2) + '\n')
        # The Godot package (its own Blender export, import, native checks, Web export) needs only the saved assets and the identity,
        # so it builds alongside the viewer export into a staging folder; its files join site/play after the pages are assembled,
        # exactly where the sequential build put them.
        staged, play_box, play_job = run_dir / 'play-out', {}, None
        if with_play:
            def build_play():
                try:
                    play_box['play'] = web_play.build(root, run_dir, staged, work / 'build_identity.json',
                                                      native=native, native_check=native_check, characters=characters,
                                                      reuse=not release_build)
                except (RuntimeError, ValueError, OSError) as error:
                    play_box['error'] = error
            staged.mkdir()
            play_job = threading.Thread(target=build_play, name='play-build')
            play_job.start()
        try:
            return _assemble(root, run_dir, work, site, built, revision, dirty, draco, with_play, play_job, play_box, staged, started, release_build, characters)
        finally:
            if play_job:
                play_job.join()


def _assemble(root, run_dir, work, site, built, revision, dirty, draco, with_play, play_job, play_box, staged, started, release_build=False, characters=None):
    """The viewer export and the site around it (run holds the write lock); the play build runs meanwhile in play_job."""
    log = run_dir / 'export.log'
    t0 = time.monotonic()
    code = pipeline.subprocess_runner(pipeline.blender(root / 'src/wayfarer/export/godot.py', '--root', root, '--out', work,
                                                       '--identity', work / 'build_identity.json'),
                                      log, root, pipeline.STEP_TIMEOUT)
    export_s = round(time.monotonic() - t0, 1)
    if code:
        return {'result': 'FAIL', 'step': 'export', 'log': str(log), 'tail': pipeline.failure_tail(log)}
    manifest = json.loads((work / 'manifest.json').read_text())
    spec = load_spec(root)[0]
    insides = bay_insides(spec, manifest) if draco else []
    ship3d = encode_ship3d(root, work, log, insides) if draco else None
    if ship3d and ship3d['problems']:
        return {'result': 'FAIL', 'step': 'ship3d-model', 'problems': ship3d['problems'], 'log': str(log)}
    slim = slim_glb(work / 'wayfarer.glb')
    glb = check_glb(work / 'wayfarer.glb', manifest, sorted({r['node'] for r in manifest['nodes']} - set(insides)) if insides else None)
    rooms = None
    if insides:
        slim_glb(work / INSIDES)
        rooms = check_glb(work / INSIDES, manifest, insides)
    problems = glb['problems'] + [f'{INSIDES}: {problem}' for problem in (rooms or {'problems': []})['problems']]
    if problems:
        return {'result': 'FAIL', 'step': 'check-glb', 'problems': problems, 'run_dir': str(run_dir)}
    for src in sorted((root / 'web').rglob('*')):
        rel = src.relative_to(root / 'web').as_posix()
        if src.is_file() and rel not in SKIP:
            (site / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, site / rel)
    try:
        engineering = story.build(root, site, revision=revision, built=pipeline.utc_now()[:10], play=with_play)
    except (RuntimeError, ValueError, OSError, KeyError) as error:
        return {'result': 'FAIL', 'step': 'engineering', 'reason': str(error)[-2000:], 'run_dir': str(run_dir)}
    if characters:
        shutil.copy2(Path(characters) / play_characters.COUCH_FILE, site / COUCH_FIGURE)
        shutil.copy2(Path(characters) / play_characters.YARD_WORKER_FILE, site / YARD_WORKER)
    # The Wayfarer Operating System: wos.json and the ship line baked into every page (tools/wos.py, docs/WOS.md).
    shell = wos.build(site, engineering.pop('register', None))
    if shell['problems']:
        return {'result': 'FAIL', 'step': 'wos', 'problems': shell['problems'][:20], 'run_dir': str(run_dir)}
    viewer = site / 'viewer'
    vendor_three(viewer)
    (viewer / 'model').mkdir()
    glb_sha = pipeline.sha256(work / 'wayfarer.glb')
    glb_file = f'model/wayfarer-{glb_sha[:12]}.glb'
    shutil.copy2(work / 'wayfarer.glb', viewer / glb_file)
    if rooms:
        rooms = {'file': f"model/insides-{pipeline.sha256(work / INSIDES)[:12]}.glb", 'sha256': pipeline.sha256(work / INSIDES), 'rings': ring_places(spec),
                 **{k: rooms[k] for k in ('bytes', 'mesh_nodes', 'meshes', 'materials')}}
        shutil.copy2(work / INSIDES, viewer / rooms['file'])
    # The pick labels: node -> component, kind and statuses (the manifest's records without placements and lights).
    # GFX-WSI11: kinds and statuses as indices into one table ({"table": [...], "nodes": {node: [component, k, c, g]}}; viewer.js expands it).
    rows = {r['node']: [r['component_id'], r['kind'], r['canon_status'], r['geometry_status']] for r in manifest['nodes']}
    table = sorted({v for row in rows.values() for v in row[1:]}); at = {v: i for i, v in enumerate(table)}
    nodes_text = json.dumps({'table': table, 'nodes': {k: [row[0], *(at[v] for v in row[1:])] for k, row in rows.items()}}, separators=(',', ':'))
    nodes_file = f'model/nodes-{hashlib.sha256(nodes_text.encode()).hexdigest()[:12]}.json'
    (viewer / nodes_file).write_text(nodes_text)
    # WEB-003: the hologram styles' overlay colours per node (the M5 subsystem table and the engine hologram colour).
    holo = representation.holo_style(root, manifest['nodes'])
    plain_names = explore_parts.plain_names()
    for subsystem in holo['subsystems']:
        subsystem.update(plain_names.get(subsystem['id'], {}))
    holo['systems'] = explore_parts.main_systems()
    holo_text = json.dumps(holo, separators=(',', ':'))
    holo_file = f'model/holo-{hashlib.sha256(holo_text.encode()).hexdigest()[:12]}.json'
    (viewer / holo_file).write_text(holo_text)
    # The fractal shielding: the shared GLSL (the Godot runtime's include) and its uniforms from the runtime manifest.
    shield_text = (root / 'godot/shaders/fractal_shield.gdshaderinc').read_text()
    shield_file = f'model/shield-{hashlib.sha256(shield_text.encode()).hexdigest()[:12]}.glsl'
    (viewer / shield_file).write_text(shield_text)
    shield = manifest['look']['exterior']['grammar'].get('fractal_shield')
    hero = dict(manifest['look']['hero'], sky_glsl=(root / 'godot/shaders/hero_sky.gdshaderinc').read_text())
    hero.pop('finishes')
    skin = publish_skin(root, viewer, manifest['look']['skin'])
    # Vertex drive states (owner brief 2026-11-14): the one shared effect definition's opacities per named state and engine, keyed by
    # the GLB nodes that carry each effect object (vertex_cluster.effect_states); none when the Fiji representation is active.
    drive_file = engine_file = geometry_file = None
    if vertex_cluster.cluster_active(spec):
        effects = vertex_cluster.effect_states(spec)
        effects['nodes'] = {}
        for r in manifest['nodes']:
            if r['source_name'] in effects['layers'] or r['source_name'][3:] in effects['layers']:
                effects['nodes'].setdefault(r['source_name'], []).append(r['node'])
        missing = sorted({o for e in effects['engines'].values() for o in e} - set(effects['nodes']))
        if missing:
            return {'result': 'FAIL', 'step': 'drive-states', 'reason': f'effect objects missing from the GLB: {missing[:6]}', 'run_dir': str(run_dir)}
        drive_text = json.dumps(effects, separators=(',', ':'))
        drive_file = f'model/drive-{hashlib.sha256(drive_text.encode()).hexdigest()[:12]}.json'
        (viewer / drive_file).write_text(drive_text)
        # Vertex Engine 1.1 part inspection: the logical parts' records and their own meshes, loaded only when someone inspects an
        # engine (vertex_inspect). Every record's render object must be in the GLB, or a part would point at nothing.
        inspect, geometry = vertex_inspect.manifest(spec)
        sources = {r['source_name'] for r in manifest['nodes']}
        lost = sorted({r['render_object'] for r in inspect['parts']} - sources)
        if lost:
            return {'result': 'FAIL', 'step': 'engine-inspection', 'reason': f'render objects missing from the GLB: {lost[:6]}', 'run_dir': str(run_dir)}
        geometry_file = f'model/engine-parts-{hashlib.sha256(geometry).hexdigest()[:12]}.bin'
        (viewer / geometry_file).write_bytes(geometry)
        inspect['geometry']['file'] = geometry_file
        # Vertex Engine 1.3: the vacuum field lines for the optional field overlay, fetched only when someone switches it on
        # (the Distributed Fiji Crown has no Vertex closure-coil field: its manifest carries magnet None and no overlay is written)
        if inspect.get('magnet') is not None:
            field_text = json.dumps(vertex_magnet.overlay(spec), separators=(',', ':'))
            field_file = f'model/field-{hashlib.sha256(field_text.encode()).hexdigest()[:12]}.json'
            (viewer / field_file).write_text(field_text)
            inspect['magnet']['field_file'] = field_file
        engine_text = json.dumps(inspect, separators=(',', ':'))
        engine_file = f'model/engine-{hashlib.sha256(engine_text.encode()).hexdigest()[:12]}.json'
        (viewer / engine_file).write_text(engine_text)
    # Fuel & Propellant System (owner brief 2026-11-18): the feed train's pipes, operating states and numbers (fuel_system.web), keyed
    # to the GLB nodes of every FPS object; loaded only when someone opens the Fuel drawer.
    fuel_file = None
    if fuel_system.active(spec):
        fuel = fuel_system.web(spec)
        fuel['nodes'] = {}
        for tank, sp in zip(fuel_system.fst.run_tanks(spec), spec['drive_hot_section']['tank_families']):
            fuel['objects'].setdefault(tank['name'], dict(species=sp, kind='feed_run_tank'))
        if fuel.get('assembly'):
            # FPS V1.1 propulsion-assembly view: the cluster frame and service lines and the four engines join by their merged family nodes
            # (their own materials and drive animations are kept; the effects nodes stay with the drive)
            for r in manifest['nodes']:
                n = r['source_name']
                if n.startswith('CL_') and not n.startswith('CL_Power'):
                    fuel['objects'].setdefault(n, dict(species='structure', kind=r['kind'], group='cluster', owner='CLUSTER'))
                elif n.startswith(('VTX_', 'DFC_')) and r['kind'] != 'vtx_visual_effects':
                    fuel['objects'].setdefault(n, dict(species='engine', kind=r['kind'], group='engine', owner='ENGINE'))
        for r in manifest['nodes']:
            if r['source_name'] in fuel['objects']:
                fuel['nodes'].setdefault(r['source_name'], []).append(r['node'])
        lost = sorted(set(fuel['objects']) - set(fuel['nodes']))
        if lost:
            return {'result': 'FAIL', 'step': 'fuel-system', 'reason': f'FPS objects missing from the GLB: {lost[:6]}', 'run_dir': str(run_dir)}
        fuel_text = json.dumps(fuel, separators=(',', ':'))
        fuel_file = f'model/fuel-{hashlib.sha256(fuel_text.encode()).hexdigest()[:12]}.json'
        (viewer / fuel_file).write_text(fuel_text)
    blade = blade_inspection.web(spec)
    lost = sorted(blade_inspection.named_parts(blade) - {r['component_id'] for r in manifest['nodes']})
    if lost:
        return {'result': 'FAIL', 'step': 'blade-inspection', 'reason': f'blade hardware missing from the GLB: {lost[:6]}', 'run_dir': str(run_dir)}
    blade_text = json.dumps(blade, separators=(',', ':'))
    blade_file = f'model/blade-{hashlib.sha256(blade_text.encode()).hexdigest()[:12]}.json'
    (viewer / blade_file).write_text(blade_text)
    build = {'contract': 'WF_WEB_EXPLORER', 'version': 2, 'vessel': 'G.U. WAYFARER 001', 'project': 'IGNITION',
             'git_revision': revision, 'git_dirty': dirty, 'built_utc': pipeline.utc_now(),
             'representation': manifest['representation'], 'preset': manifest['preset'], 'blender': manifest['blender'],
             'three': THREE['version'], 'draco': draco, 'ship3d': ship3d, 'spec_hash': manifest['spec_hash'], 'source_map_hash': manifest['source_map_hash'],
             'coordinates': manifest['coordinates'], 'bounds_runtime_m': manifest['bounds_runtime_m'], 'triangles': manifest['triangles'],
             'glb': {**{k: glb[k] for k in ('bytes', 'nodes', 'mesh_nodes', 'meshes', 'materials', 'extensions_required')}, 'json_chunk_bytes': {'export': slim[0], 'browser': slim[1]}},
             'glb_sha256': glb_sha, 'glb_file': glb_file, 'insides': rooms, 'nodes_file': nodes_file, 'holo_file': holo_file, 'shield_file': shield_file, 'hero': hero, 'drive_file': drive_file,
             'engine_file': engine_file, 'engine_parts_file': geometry_file, 'fuel_file': fuel_file, 'blade_file': blade_file,
             'shield': shield, 'skin': skin, 'pipeline': built, 'model_identity': site_identity(root, built, release_build)}
    (viewer / 'build.json').write_text(json.dumps(build, indent=2) + '\n')
    play = None
    if with_play:
        play_job.join()
        if 'error' in play_box:
            return {'result': 'FAIL', 'step': 'play', 'reason': str(play_box['error'])[-2000:], 'run_dir': str(run_dir)}
        play = play_box['play']
        (site / 'play').mkdir(parents=True, exist_ok=True)
        for src in sorted(staged.iterdir()):
            shutil.copy2(src, site / 'play' / src.name)
        room_files.write_rooms(run_dir / 'play/godot/generated', site / 'sets')
        (site / 'play/play.json').write_text(json.dumps({
            'entry': play['entry'], 'bytes': play['bytes'], 'loads': play['loads'], 'godot': play['godot'],
            'godot_short': web_play.GODOT['version'], 'scene': play['scene'], 'git_revision': revision}, indent=1) + '\n')
    else:
        shutil.rmtree(site / 'play')
    try:
        first_look = explore_preview.build(site, CACHE, three_package())
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError) as error:
        detail = getattr(error, 'stderr', None) or str(error)
        return {'result': 'FAIL', 'step': 'explore', 'reason': detail[-2000:], 'run_dir': str(run_dir)}
    if first_look['problems']:
        return {'result': 'FAIL', 'step': 'explore', 'problems': first_look['problems'], 'run_dir': str(run_dir)}
    release = release_record(root, site, build, play, revision, dirty, built, engineering, shell, first_look)
    problems = verify_site(site, release, release_build)
    if problems:
        return {'result': 'FAIL', 'step': 'verify-site', 'problems': problems[:20], 'run_dir': str(run_dir)}
    files = release['files']
    result = {'result': 'PASS', 'run_dir': str(run_dir), 'site': str(site), 'release': release['release'],
              'git_revision': revision, 'git_dirty': dirty, 'export_seconds': export_s, 'seconds': round(time.monotonic() - started, 1),
              'glb_mb': round(glb['bytes'] / 1e6, 2), 'site_mb': round(release['site_bytes'] / 1e6, 2),
              'start_page_bytes': release['experiences']['start']['download_bytes'],
              'viewer_mb': round(release['experiences']['viewer']['download_bytes'] / 1e6, 2),
              'explore_wire_mb': round(first_look['wire_gzip_bytes'] / 1e6, 2),
              'insides': rooms and {'viewer_mb': round(rooms['bytes'] / 1e6, 2), 'explore_wire_mb': round(first_look['record']['wire']['insides_gzip_bytes'] / 1e6, 2)},
              'play': play and {'mb': round(release['experiences']['play']['download_bytes'] / 1e6, 2), 'entry': play['entry'],
                                'native_reference': play['native_reference'], 'native_zip': play['native_zip'],
                                'input_key': play['input_key'],
                                'seconds': play['seconds'], 'step_seconds': play['step_seconds']},
              'mesh_nodes': glb['mesh_nodes'], 'assemblies': len(glb['assemblies']), 'triangles': manifest['triangles'],
              'model': {'id': build['model_identity']['id'], 'verified': build['model_identity']['verified'],
                        'pictures_fresh': release['model']['pictures']['fresh']},
              'pipeline': built and {'run': built['run'], 'geometry_diff': built['geometry_diff']}}
    (run_dir / 'web.json').write_text(json.dumps({**result, 'files': {k: v['bytes'] for k, v in files.items()}}, indent=2) + '\n')
    return result


def tool_versions():
    out = {'python': platform.python_version()}
    try:
        out['blender'] = subprocess.run([pipeline.BLENDER, '--version'], capture_output=True, text=True, timeout=60).stdout.strip().splitlines()[0]
    except (OSError, IndexError, subprocess.TimeoutExpired):
        out['blender'] = None
    return out


def publish_skin(root, viewer, skin):
    """The ship skin's record with its pattern text and its one tile, both copied into the viewer (web/viewer/skin.js reads them)."""
    files = {}
    for key, source, suffix in (('glsl_file', ship_skin.PATTERN, 'glsl'), ('grain_file', ship_skin.GRAIN, 'png')):
        data = (root / source).read_bytes()
        files[key] = f'model/{Path(source).stem.replace("_", "-")}-{hashlib.sha256(data).hexdigest()[:12]}.{suffix}'
        (viewer / files[key]).write_bytes(data)
    return {**skin, **files}


def with_note_names_only(native):
    """The native checks' record as every visitor downloads it in release.json: the browser check compares the names of their notes, the values stay in web.json."""
    return native and {name: {**check, 'notes': sorted(check['notes'])} if isinstance(check, dict) and 'notes' in check else check for name, check in native.items()}


def release_record(root, site, build, play, revision, dirty, built, engineering=None, shell=None, first_look=None):
    """release.json: what this site is, what it was built from and what each experience downloads (the checks add `tests`)."""
    files = {p.relative_to(site).as_posix(): {'bytes': p.stat().st_size, 'sha256': pipeline.sha256(p)}
             for p in sorted(site.rglob('*')) if p.is_file()}
    size = lambda names: sum(files[n]['bytes'] for n in names)
    viewer_files = ['site.css', 'wos.js', 'viewer/index.html', 'viewer/viewer.css', 'viewer/viewer.js', 'viewer/view-controls.js', 'viewer/menus.js', 'viewer/parts-panel.js', 'viewer/engine-words.js', 'viewer/part-names.js', 'viewer/rooms.js', 'viewer/bay-insides.js', 'viewer/appearance.js', 'viewer/shield.js', 'viewer/hero-look.js', 'viewer/skin.js', 'viewer/build.json',
                    f"viewer/{build['nodes_file']}", f"viewer/{build['shield_file']}", *(f'viewer/{f}' for f in (build['skin']['glsl_file'], build['skin']['grain_file'])),
                    f"viewer/{build['glb_file']}", *[n for n in files if n.startswith('viewer/vendor/') and n.endswith(('.js', '.wasm'))]]
    inspect_files = [f"viewer/{build['engine_file']}", f"viewer/{build['engine_parts_file']}", 'viewer/inspect.js'] if build.get('engine_file') else []
    release = {
        'contract': 'WF_WEB_RELEASE', 'version': 1, 'vessel': 'G.U. WAYFARER 001', 'project': 'IGNITION',
        'release': f"{build['built_utc'][:10].replace('-', '')}-{revision[:7]}{'-dirty' if dirty else ''}",
        'git_revision': revision, 'git_dirty': dirty, 'built_utc': build['built_utc'],
        'hosting': 'static files with relative paths (GitHub Pages project site; any static host)',
        'toolchain': {**tool_versions(), 'blender_export': build['blender'], 'three': THREE['version'],
                      **({'godot': play['godot']} if play else {})},
        'inputs': pipeline.input_hashes(root),
        'model': {**{k: build[k] for k in ('representation', 'preset', 'spec_hash', 'source_map_hash', 'bounds_runtime_m', 'triangles')},
                  'geometry_diff': (built or {}).get('geometry_diff'), 'identity': build['model_identity'],
                  'pictures': model_identity.freshness(json.loads((site / 'thumbs/thumbs.json').read_text()), build['model_identity'])},
        'pipeline': built and {k: built[k] for k in ('run', 'result', 'verification', 'steps')},
        'experiences': {
            # The start page fetches release.json too; counted at a 4 kB allowance (it lists every file, but only once per visit).
            'start': {'entry': 'index.html', 'download_bytes': size(['index.html', 'site.css', 'wos.js']),
                      'loads': ['index.html', 'site.css', 'wos.js', 'release.json'],
                      'images': start_images(site), 'image_bytes': size(start_images(site))},
            **({'wos': {k: shell[k] for k in ('entry', 'bytes', 'pages')}} if shell else {}),
            **({'explore': {'entry': 'explore/', 'download_bytes': size(first_look['loads']), 'wire_gzip_bytes': first_look['wire_gzip_bytes'],
                            'wire_budget_bytes': explore_preview.WIRE_BUDGET_BYTES, 'loads': first_look['loads'],
                            'glb_file': f"explore/{first_look['record']['glb_file']}", 'glb_sha256': first_look['record']['glb_sha256'],
                            'insides': first_look['record']['insides'], 'parity': first_look['record']['parity']}} if first_look else {}),
            'viewer': {'entry': 'viewer/', 'download_bytes': size(viewer_files), 'three': THREE['version'],
                       'glb_file': f"viewer/{build['glb_file']}", 'glb_sha256': build['glb_sha256'],
                       **({'insides': {'loads': [f"viewer/{build['insides']['file']}"], 'download_bytes': size([f"viewer/{build['insides']['file']}"])}} if build['insides'] else {}),
                       'mesh_nodes': build['glb']['mesh_nodes'], 'assemblies': 14, 'triangles': build['triangles'],
                       # The engine part inspection loads only when someone opens it, so it is counted apart from the first view.
                       **({'inspection': {'loads': inspect_files, 'download_bytes': size(inspect_files)}} if build.get('engine_file') else {})},
            # Explore Interior and Explore Exterior share the play package: one engine and core pack, the hash picks the scene and the
            # resource packs it starts with (`loads`); the other experience's packs download on its first switch.
            **({'interior': {'entry': 'interior/', 'page': f"play/{play['entry']}#interior", 'scene': web_play.SCENE,
                             'loads': [f'play/{f}' for f in play['loads']['interior']],
                             'download_bytes': size([f'play/{f}' for f in play['loads']['interior']])},
                'exterior': {'entry': 'exterior/', 'page': f"play/{play['entry']}#exterior", 'scene': web_play.EVA_CHECK[0],
                             'loads': [f'play/{f}' for f in play['loads']['exterior']],
                             'download_bytes': size([f'play/{f}' for f in play['loads']['exterior']])}} if play else {}),
            **({'play': {'entry': 'play/', 'page': f"play/{play['entry']}", 'godot': play['godot'], 'godot_short': web_play.GODOT['version'],
                         'download_bytes': size([f'play/{f}' for f in play['files'].values()]), 'files': play['files'],
                         'variant': play['variant'], 'scene': play['scene'], 'package': play['package'],
                         'reduced_fidelity': play['reduced_fidelity'], 'native_reference': with_note_names_only(play['native_reference']),
                         'native_zip_sha256': play['native_zip_sha256'], 'input_key': play['input_key']}} if play else {}),
            'status': {'entry': 'status/'},
            **({'engineering': engineering} if engineering else {}),
        },
        'status_labels': ['CANON', 'DERIVED', 'WORKING', 'PROTOTYPE', 'DIAGNOSTIC', 'HOLD'],
        'limitations': LIMITATIONS,
        'tests': {},
        'files': files,
        'site_bytes': sum(f['bytes'] for f in files.values()),
    }
    (site / 'release.json').write_text(json.dumps(release, separators=(',', ':')) + '\n')
    return release


PICTURE = re.compile(r'<picture>.*?</picture>', re.S)
THUMB_REF = re.compile(r'thumbs/([a-z0-9-]+?)-(\d+)\.webp')

def start_images(site):
    """The most one device can load on the Overview: the largest width each srcset offers, and one source of each <picture>."""
    def widest(html):
        width_of = {}
        for name, width in THUMB_REF.findall(html):
            width_of[name] = max(width_of.get(name, 0), int(width))
        return [f'thumbs/{n}-{w}.webp' for n, w in sorted(width_of.items())]
    html = re.search(r'<body.*', (site / 'index.html').read_text(), re.S)[0]
    alternatives = [max(widest(picture), key=lambda file: (site / file).stat().st_size) for picture in PICTURE.findall(html)]
    return sorted({*alternatives, *widest(PICTURE.sub('', html))})


# Local references in the site's pages, scripts and styles: attributes, module imports, import-map targets, fetches and url().
REFERENCE = re.compile(r"""\b(?:src|href)="([^"]+)"|\bfrom\s+'([^']+)'|"(\./vendor/[^"]+)"|\bfetch\('([^']+)'|url\(([^)]+)\)""")
DATA_URI = re.compile(r"""url\((["']?)data:.*?\1\)""", re.S)       # an inline image, which may hold url(#id) of its own

def site_identity(root, built, release_build=False):
    """The model this site shows: the current baseline, verified when the pipeline run's empty geometry diff was taken against it.
    Only a release build (main) shows it as released; any other build is a candidate of its revision."""
    identity = model_identity.current(root)
    verified = bool(built) and built['geometry_diff']['baseline'] == identity['baseline'] and built['geometry_diff']['result'] == 'PASS'
    return {**identity, 'verified': verified, 'built_digest': (built or {}).get('built_digest'), 'release_build': release_build}


def verify_site(site, release, release_build=False):
    """Every local reference resolves inside the site; file, site and start-page sizes stay within the budgets; a release build also
    needs the model verified by its pipeline run and every model picture current for it (or labelled with the configuration it shows)."""
    problems = [f'{rel}: the generated identity block is stale (run python3 tools/web_identity.py)' for rel in web_identity.stale()]
    if release_build:
        if not release['model']['identity']['verified']:
            problems.append('model identity unverified: a release build needs --pipeline-run with an empty geometry diff against the current baseline')
        problems += model_identity.problems(release['model']['pictures'])
        if COUCH_FIGURE not in release['files']:
            problems.append(f'{COUCH_FIGURE} is missing: the couch pages would show an empty couch (a release build needs --characters)')
        if YARD_WORKER not in release['files']:
            problems.append(f'{YARD_WORKER} is missing: the Luna Yard visit would show its simple workers (a release build needs --characters)')
    play_pages = set(release['experiences'].get('play', {}).get('files', {}).values())
    for page in sorted(p for p in site.rglob('*') if p.suffix in ('.html', '.js', '.css') and 'vendor' not in p.parts):
        if page.parent.name == 'play' and page.name in play_pages - {release['experiences']['play']['files']['html']}:
            continue                     # the Godot engine's own scripts
        for match in REFERENCE.finditer(DATA_URI.sub('url(data:)', page.read_text(errors='replace'))):
            ref = next(g for g in match.groups() if g).strip().strip('"\'')
            if re.match(r'^(?:[a-z]+:|#|//)', ref) or '${' in ref or ref.startswith('three'):
                continue
            target = (page.parent / ref.split('#')[0].split('?')[0]).resolve()
            if target.is_dir() and not match.group(3):       # an import-map prefix names a directory; a link opens its index.html
                target = target / 'index.html'
            if not target.is_relative_to(site.resolve()) or not target.exists():
                problems.append(f'{page.relative_to(site)}: {ref} does not resolve inside the site')
    ex = release['experiences']
    named = [ex['viewer']['glb_file'], *([ex['explore']['glb_file']] if 'explore' in ex else []), *(f'play/{f}' for f in ex.get('play', {}).get('files', {}).values())]
    problems += [f'missing {n}' for n in named if n not in release['files']]
    problems += [f'{n}: {f["bytes"]} bytes over the {GLB_LIMIT} file limit' for n, f in release['files'].items() if f['bytes'] > GLB_LIMIT]
    if release['site_bytes'] > SITE_LIMIT:
        problems.append(f'site {release["site_bytes"]} bytes over {SITE_LIMIT}')
    for name, budget in (('start', START_BUDGET), ('viewer', VIEWER_BUDGET), ('play', PLAY_BUDGET)):
        if name in ex and ex[name]['download_bytes'] > budget:
            problems.append(f'{name} downloads {ex[name]["download_bytes"]} bytes, over its {budget} budget')
    if ex.get('start', {}).get('image_bytes', 0) > START_IMAGE_BUDGET:
        problems.append(f'start page pictures {ex["start"]["image_bytes"]} bytes, over their {START_IMAGE_BUDGET} budget')
    for page in sorted(site.rglob('*.html')):            # srcset candidates are not attributes REFERENCE reads
        for name, width in THUMB_REF.findall(page.read_text(errors='replace')):
            if not (site / f'thumbs/{name}-{width}.webp').exists():
                problems.append(f'{page.relative_to(site)}: thumbs/{name}-{width}.webp is missing')
    inspection = ex.get('viewer', {}).get('inspection')
    worker = release['files'].get(YARD_WORKER)
    if worker and worker['bytes'] > YARD_WORKER_BUDGET:
        problems.append(f'{YARD_WORKER}: {worker["bytes"]} bytes, over its {YARD_WORKER_BUDGET} budget')
    insides = ex.get('viewer', {}).get('insides')
    if insides and insides['download_bytes'] > INSIDES_BUDGET:
        problems.append(f'the insides of the ring bays download {insides["download_bytes"]} bytes, over their {INSIDES_BUDGET} budget')
    if inspection and inspection['download_bytes'] > INSPECT_BUDGET:
        problems.append(f'engine inspection downloads {inspection["download_bytes"]} bytes, over its {INSPECT_BUDGET} budget')
    start = (site / 'index.html').read_text().replace('three.js', '').replace('<script src="wos.js" defer>', '')
    for heavy in ('.glb', '.wasm', '.pck', 'vendor/', 'engine-', '<script src', 'type="module"'):
        if heavy in start:
            problems.append(f'start page names {heavy!r}: it must load no engine, model or library')
    for page in sorted(site.rglob('*.html')):
        rel = page.relative_to(site).as_posix()
        if rel.startswith('play/') or 'vendor' in page.parts:
            continue
        text = page.read_text(errors='replace')
        if '<!--wos:' in text:
            problems.append(f'{rel}: an unreplaced WOS marker')
        if text.count('class="wos-bar"') != 1:
            problems.append(f'{rel}: {text.count(chr(34) + "wos-bar" + chr(34))} WOS ship lines (one expected)')
    return problems
