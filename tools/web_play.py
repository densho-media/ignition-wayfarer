"""Enter Wayfarer (WEB-002): the walk (EXC-001, godot/scenes/excursion.tscn) as a single-threaded Godot Web export, built in a
disposable workspace.

`build()` (called by web_export.run, `workflow.py web`) copies godot/ into the run directory, fills its generated/ with the
package the walk reads, all from the saved assets and tracked inputs:
  wayfarer_docked.glb, manifest_docked.json, wf_sim_rig.json   export/godot.py --preset DOCKED (the same exporter as runtime-export)
  wf_route_v1.json                                             data/simulations/ (NAV-001 import, unchanged)
  wf_eva_ops.json                                              data/simulations/ (EVA-OPS-001, src/wayfarer/eva_ops.py)
  wf_flight_v1.json                                            data/simulations/ (WF-9 #93: the #88 flight, imported for the helm)
  wf_voyage_v1.json                                            data/simulations/ (#202: src/wayfarer/voyage_scenario.py)
  wf_ring_b_making.json                                        data/simulations/ (#402: src/wayfarer/ring_b_making.py)
  wf_cooling_exercise_v1.json                                  data/simulations/ (#249: src/wayfarer/cooling_exercise.py)
  wf_flight_exercises_v1.json                                  data/simulations/ (#253: src/wayfarer/flight_exercises.py)
  characters/                                                  `workflow.py play-characters` (LOCO-001/002): the player and the Y155
                                                               suit and drone, copied from the directory `--characters` names
Without that directory the experiences show their CHARACTER MISSING labels and the browser check fails (no silent proxy). In the workspace copy
export_presets.cfg is written; the project's godot/ and godot/generated/ are never touched. It then runs the native checks
side by side in the same workspace (the walk's is the native reference for this package; a non-release build may reuse an earlier
all-PASS verdict for the same input key), exports Web (no threads: no COOP/COEP headers needed) and, optionally, a native Linux
build of the same package. With SPLIT_PACKS (#122) the Web package is a core pack and resource packs (`export_packs`): the page
downloads the start experience's packs with the engine and another experience's on its first switch (godot/scripts/packs.gd).

The play record carries an input key (`input_key`: the staged files with the manifests' commit fields left out, the shell, this
module and the pinned Godot), shown on the status page.

Godot is the official 4.7.2 standard (not Mono) build and templates, SHA-512 checked against the release's SHA512-SUMS and kept
in a cache; only the templates used are extracted from the 1.3 GB archive.
"""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import time
from typing import Callable, NamedTuple
import urllib.request
import zipfile

import godot_pck
import pipeline
import play_characters
import response_table
import shared_json
import suit_surface
import visibility

GODOT = {'version': '4.7.2', 'tag': '4.7.2-stable', 'version_line': '4.7.2.stable.official.ed1daf0bf',
         'release': 'https://github.com/godotengine/godot/releases/download/4.7.2-stable/',
         'editor': ('Godot_v4.7.2-stable_linux.x86_64.zip', '9aa00f7a605200940bce3027a567b782f49bd8e940dd06ae9e987bd65aee1b1467edd56ed84fcdcbdd44354bf613bdbb4e5d2913e925850368e150c59ed54c65'),
         'templates': ('Godot_v4.7.2-stable_export_templates.tpz', 'ca4d71c4d7b81dfc15d1a98baa07534aa95b03fdda78a0075b06672e1648d2e5f40980c9adc28d23e1b92e732ee7bf3461997aa804af74ec2fcd7a93ccb84079')}
# The templates taken out of the archive; their SHA-256 at extraction (from the SHA-512-checked archive) is kept in templates.json.
TEMPLATES = ('web_nothreads_release.zip', 'linux_release.x86_64')
# Godot's own licence texts, shipped with the export (59 POL-010/011: attribution before publication).
LICENSES = {'LICENSE.txt': ('https://raw.githubusercontent.com/godotengine/godot/4.7.2-stable/LICENSE.txt',
                           'b0435e3b3e4e55238f05f4b306f30524a1b2e20147810d436eaa554fa6855c80'),
            'COPYRIGHT.txt': ('https://raw.githubusercontent.com/godotengine/godot/4.7.2-stable/COPYRIGHT.txt',
                              'cb1980c88089573bcacd7221d777c689bb8bbd778799f24c27fca0fe5f774d6d')}
CACHE = Path(os.environ.get('WAYFARER_GODOT_CACHE') or Path.home() / '.cache/wayfarer/godot-4.7.2')
PCK_LIMIT = 95_000_000            # GitHub Pages refuses files over 100 MB
SCENE = 'res://scenes/excursion.tscn'
WALK_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '300000', '--', '--check-excursion', '--tour']
EVA_CHECK = ['res://scenes/eva_ops.tscn', '--', '--check-eva-ops']
LOCO_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-locomotion']
WORKER_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-worker']   # WF-6 (#90): habitat to microgravity
INSPECTION_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '90000', '--', '--check-inspection']   # WF-7 (#91): suit and drone
JOURNEY_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-journey', '--tour']   # #203: one place, tour and flight through walk, helm and spacewalk
ASSIGNMENTS_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '400000', '--', '--check-assignments', '--tour']
FLIGHT_EXERCISES_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '400000', '--', '--check-flight-exercises', '--tour']
FIRST_SHIFT_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '200000', '--', '--check-first-shift', '--shift']
RING_EXIT_CHECK = ['--fixed-fps', '60', 'res://scenes/eva_ops.tscn', '--quit-after', '60000', '--', '--check-ring-exit']
AIRLOCK_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-airlock', '--without-suit-room', '--tour']
SUIT_ROOM_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-suit-room', '--tour']
LOOP_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '120000', '--', '--check-loop', '--tour']
MAKING_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-making', '--tour']
SOUND_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-sound', '--tour']
FLIGHT_CHECK = ['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '90000', '--', '--training', '--check-flight']   # WF-9 (#93): fly while exploring
VOYAGE_HELM_CHECK = ['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '20000', '--', '--check-voyage-helm']   # #202: the voyage by the helm's buttons
COOLING_PRACTICE_CHECK = ['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '40000', '--', '--check-cooling-practice']
DEPARTURE_CHECK = ['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '40000', '--', '--check-departure']
VOYAGE_CHECK = ['--script', 'res://scripts/flight/check_voyage.gd', '--']   # #202: encounter geometry and continuity of the flight itself
FORWARD_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '120000', '--', '--check-forward', '--tour']
HELM_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-helm']
REFUGE_STORE_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '90000', '--', '--check-refuge-store', '--with-refuge-store']
MENTOR_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '90000', '--', '--check-mentor']
MACHINES_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '200000', '--', '--check-machines', '--tour']
SENSE_ROOMS_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-sense-rooms', '--tour']
ATLAS_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-atlas', '--tour']
LIVING_ROOMS_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-living-rooms']
CREW_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '90000', '--', '--check-crew-routines']
LAP_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-lap']
BAYS_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-bays']
VISIT_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-visit', '--tour']   # #442: a kept visit, whole, old and damaged
RETURN_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-return']
RESPONSE_CHECK = ['--fixed-fps', '120', 'res://scripts/response/check_response.tscn', '--quit-after', '200000', '--']
SPLIT_PACKS = True                # #122: the Web package as a core pack and resource packs named by their inputs; False builds one pack
# The resource packs and the experiences that need them (godot/scripts/packs.gd mounts them; the shell downloads them).
PACK_NEEDS = {'interior': ['ship', 'interior'], 'exterior': ['ship', 'eva'], 'helm': ['ship']}
PACK_INDEX = 'generated/packs.json'
SHELL_PACKS = 'const WAYFARER_PACKS = {"files": {}, "needs": {}};'
SOUND_MAKER = Path(__file__).resolve().parents[1] / 'web/play/sound.js'
SHELL_SOUND = 'const WAYFARER_SOUND = "sound.js";'
ENGINE_NEW_NAME = 'getNewId:table=>{var ret=GL.counter++;'
ENGINE_REUSED_NAME = ('freeName:(table,id)=>{if(!table[id])return;table[id]=null;(table.freed||=[]).push(id)},'
                      'getNewId:table=>{if(table.freed?.length)return table.freed.pop();var ret=GL.counter++;')
# Programs and shaders are left out: OpenGL keeps their names while they are bound or attached, and the game makes few of them.
ENGINE_REUSED_TABLES = ('buffers', 'vaos', 'textures', 'framebuffers', 'renderbuffers', 'queries', 'syncs')
INTERIOR_CHARACTERS = ('newcomer',)
EVA_CHARACTERS = ('eva_',)
WEB_PRESET = '''[preset.{index}]

name="{name}"
platform="Web"
runnable={runnable}
dedicated_server=false
custom_features=""
export_filter="{export_filter}"
export_files=PackedStringArray({export_files})
include_filter="{include_filter}"
exclude_filter="{exclude_filter}"
export_path=""
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false

[preset.{index}.options]

custom_template/debug=""
custom_template/release="{{web}}"
variant/extensions_support=false
variant/thread_support=false
vram_texture_compression/for_desktop=true
vram_texture_compression/for_mobile=false
html/export_icon=false
html/custom_html_shell="{{shell}}"
html/head_include=""
html/canvas_resize_policy=2
html/focus_canvas_on_start=true
html/experimental_virtual_keyboard=false
progressive_web_app/enabled=false

'''
DATA_FILES = 'generated/*.json, generated/characters/*.json, solar/*.json'
COMPACT_DATA_FILES = f'generated/*{shared_json.SUFFIX}'
COMPACT_READER = 'scripts/shared_json.gd'
SERVICE_LOG_CASES = 'wf_service_log_cases.json'      # read by the native check only
RING_PROVISIONS_CASES = 'wf_ring_provisions_cases.json'      # read by the native check only
RINGS_UNDER_WAY_CASES = 'wf_rings_under_way_cases.json'      # read by the native check only
CORRIDOR_READER = 'scripts/excursion/corridor_fittings.gd'
SHARED_SHIP_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-shared-ship', '--tour']   # #352: six round trips on one ship
KEPT_VIEWS_CHECK = ['--fixed-fps', '60', SCENE, '--quit-after', '60000', '--', '--check-kept-views', '--tour']   # #317: lists that do not fit, room for views
SHARED_JSON_CHECK = ['--script', 'res://scripts/check_shared_json.gd']   # #352: the compact packages equal their JSON
SERVICE_LOG_CHECK = ['--script', 'res://scripts/systems/verify_service_log.gd']   # #318: the training copy of the ring services
RING_PROVISIONS_CHECK = ['--script', 'res://scripts/systems/verify_ring_provisions.gd']   # #395: water, waste and food against the module
RINGS_UNDER_WAY_CHECK = ['--script', 'res://scripts/systems/verify_rings_under_way.gd']   # #443: the rings' months against the module, at any pace
RING_VOYAGE_CHECK = ['--script', 'res://scripts/flight/check_ring_voyage.gd', '--', '--with-living-rings']   # #443: the same on the session's own voyage
REFUGE_LIFE_CHECK = ['--script', 'res://scripts/systems/verify_refuge_life.gd']   # #450: the sealed refuge against the module
REFUGE_MACHINES_CHECK = ['--fixed-fps', '60', 'res://scenes/refuge_machines_check.tscn', '--quit-after', '60000']   # #456: the refuge's four panels, without the walk
LINUX_PRESET = '''[preset.{index}]

name="Linux"
platform="Linux"
runnable=false
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter="{include_filter}"
exclude_filter=""
export_path=""
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false

[preset.{index}.options]

custom_template/debug=""
custom_template/release="{{linux}}"
debug/export_console_wrapper=0
binary_format/embed_pck=false
binary_format/architecture="x86_64"
texture_format/s3tc_bptc=true
texture_format/etc2_astc=false
'''


def left_out_of_the_browser(project):
    """The browser gets one form of each large data package (#352): the compact one when the staged game can read it, else the JSON; and
    nothing that only a native check reads."""
    unread = shared_json.PACKAGES if (project / COMPACT_READER).exists() else [Path(name).stem + shared_json.SUFFIX for name in shared_json.PACKAGES]
    return ', '.join(f'generated/{name}' for name in [*unread, SERVICE_LOG_CASES, RING_PROVISIONS_CASES, RINGS_UNDER_WAY_CASES])


def export_presets(tools, shell, packs=None, left_out=''):
    """export_presets.cfg: "Web" (the whole package, or with `packs` {name: [res:// files]} the core without them), "Linux" (always
    the whole package) and one "pack-<name>" per resource pack."""
    heavy = [f for files in (packs or {}).values() for f in files]
    listed = lambda files: ', '.join(f'"{f}"' for f in files)
    text = WEB_PRESET.format(index=0, name='Web', runnable='true', export_filter='exclude' if packs else 'all_resources',
                             export_files=listed(heavy), include_filter=f'{DATA_FILES}, {COMPACT_DATA_FILES}', exclude_filter=left_out)
    text += LINUX_PRESET.format(index=1, include_filter=DATA_FILES)
    for i, (name, files) in enumerate((packs or {}).items(), start=2):
        text += '\n' + WEB_PRESET.format(index=i, name=f'pack-{name}', runnable='false', export_filter='resources',
                                         export_files=listed(files), include_filter='', exclude_filter='')
    return text.format(web=tools['web'], linux=tools['linux'], shell=shell)


def pack_resources(project):
    """{pack: [res:// files]}: the imported ship, the walk's character, the spacewalk's suit and drone, and the engineer and
    the rest of the crew the walk fetches after it has opened (glTF and textures)."""
    characters = project / 'generated/characters'
    found = sorted(p for p in characters.iterdir() if p.suffix in ('.glb', '.png', '.jpg')) if characters.exists() else []
    res = lambda p: 'res://' + p.relative_to(project).as_posix()
    return {'ship': ['res://generated/wayfarer_docked.glb'],
            'interior': [res(p) for p in found if p.name.startswith(INTERIOR_CHARACTERS)],
            'eva': [res(p) for p in found if p.name.startswith(EVA_CHARACTERS)],
            'engineer': [res(p) for p in found if p.name.startswith(Path(play_characters.ENGINEER_FILE).stem)],
            'crew': [res(p) for p in found if p.name.startswith(Path(play_characters.CREW_FILE).stem)]}


def resource_uids(project, resources):
    """{uid://...: res:// path} of resources from their .import files: the core's UID cache lacks a pack's resources, so WfPacks
    registers them when it mounts the pack."""
    out = {}
    for r in resources:
        found = re.search(r'^uid="(uid://[^"]+)"', (project / (r[len('res://'):] + '.import')).read_text(), re.M)
        if found:
            out[found.group(1)] = r
    return out


def pack_input_key(project, resources, tools):
    """SHA-256 over what decides a resource pack: each resource's source bytes and import settings, the pinned Godot and the way
    `godot_pck` packs (a browser that kept the same name packed another way would hold a file of the wrong size). A pack is
    named by this key, not by its bytes, because Godot's import writes random node IDs into imported scenes: the same inputs give
    interchangeable packs whose bytes differ, and a returning visitor keeps the cached one."""
    h = hashlib.sha256(tools['version'].encode())
    h.update(godot_pck.PACKING.encode())
    for r in sorted(resources):
        rel = r[len('res://'):]
        h.update(f'{rel}\0{sha(project / rel)}\0{hashlib.sha256((project / (rel + ".import")).read_bytes()).hexdigest()}\n'.encode())
    return h.hexdigest()


def export_packs(godot, project, export, step, tools):
    """Export each resource pack, keep only its own imported files and name it by its input key; writes the index the core pack
    carries (res://generated/packs.json). Returns {name: site file name}."""
    packs = {name: resources for name, resources in pack_resources(project).items() if resources}
    index = {'packs': {}, 'needs': {x: [n for n in needs if n in packs] for x, needs in PACK_NEEDS.items()}}
    for name, resources in packs.items():
        raw = export / f'pack-{name}.pck'
        step(f'export-pack-{name}', [godot, '--headless', '--path', str(project), '--export-pack', f'pack-{name}', str(raw)])
        godot_pck.repack(raw)
        file = f'{name}-{pack_input_key(project, resources, tools)[:12]}.pck'
        raw.rename(export / file)
        index['packs'][name] = {'file': file, 'bytes': (export / file).stat().st_size, 'uids': resource_uids(project, resources)}
    (project / PACK_INDEX).write_text(json.dumps(index, indent=1, sort_keys=True) + '\n')
    return {name: p['file'] for name, p in index['packs'].items()}


def sha(path, algorithm='sha256'):
    h = hashlib.new(algorithm)
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def fetch(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + '.part')
    with urllib.request.urlopen(url, timeout=600) as response, open(part, 'wb') as f:
        shutil.copyfileobj(response, f, 1 << 20)
    part.rename(path)


def toolchain(native=False):
    """The pinned editor and the needed templates in the cache, downloaded and verified once; returns their paths."""
    editor = CACHE / 'Godot_v4.7.2-stable_linux.x86_64'
    if not editor.exists():
        name, digest = GODOT['editor']
        archive = CACHE / name
        fetch(GODOT['release'] + name, archive)
        if sha(archive, 'sha512') != digest:
            archive.unlink()
            raise ValueError(f'{name}: SHA-512 mismatch (deleted)')
        with zipfile.ZipFile(archive) as z:
            z.extract(editor.name, CACHE)
        editor.chmod(0o755)
        archive.unlink()
    wanted = ['web_nothreads_release.zip', *(['linux_release.x86_64'] if native else [])]
    stamp = CACHE / 'templates.json'
    try:
        known = json.loads(stamp.read_text())
    except (OSError, ValueError):
        known = {}
    known = known if isinstance(known, dict) else {}
    if any(not (CACHE / t).exists() or known.get(t) != sha(CACHE / t) for t in wanted):
        name, digest = GODOT['templates']
        archive = CACHE / name
        fetch(GODOT['release'] + name, archive)
        if sha(archive, 'sha512') != digest:
            archive.unlink()
            raise ValueError(f'{name}: SHA-512 mismatch (deleted)')
        with zipfile.ZipFile(archive) as z:
            for t in TEMPLATES:
                (CACHE / t).write_bytes(z.read(f'templates/{t}'))
                known[t] = sha(CACHE / t)
        archive.unlink()                 # 1.3 GB; the extracted templates are what the cache keeps
        stamp.write_text(json.dumps(known, indent=1) + '\n')
    for name, (url, digest) in LICENSES.items():
        if not (CACHE / name).exists():
            fetch(url, CACHE / name)
        if sha(CACHE / name) != digest:
            (CACHE / name).unlink()
            raise ValueError(f'Godot {name}: SHA-256 mismatch (deleted)')
    version = subprocess.run([str(editor), '--headless', '--version'], capture_output=True, text=True, timeout=60).stdout.strip().splitlines()[-1]
    if version != GODOT['version_line']:
        raise ValueError(f'Godot reports {version!r}, expected {GODOT["version_line"]}')
    return {'editor': editor, 'web': CACHE / 'web_nothreads_release.zip', 'linux': CACHE / 'linux_release.x86_64',
            'version': version, 'templates': {t: known[t] for t in wanted}}


def walk_result(log):
    """The walk's check (excursion check.gd) from its log: its result, failures and the route milestones it noted."""
    line = next((l for l in Path(log).read_text(errors='replace').splitlines() if l.startswith('WF_GODOT_EXCURSION ')), None)
    if line is None:
        return {'result': 'FAIL', 'reason': 'no WF_GODOT_EXCURSION line'}
    data = json.loads(line.split(' ', 1)[1])
    return {'result': data.get('result'), 'fails': data.get('fails', []), 'notes': sorted(data.get('notes', {})),
            'physics_frames': data.get('physics_frames'), 'errors': Path(log).read_text(errors='replace').count('ERROR:')}


def shared_ship_result(log):
    return marked_result(log, 'WF_GODOT_SHARED_SHIP')


def kept_views_result(log):
    return marked_result(log, 'WF_GODOT_KEPT_VIEWS')


def shared_json_result(log):
    return marked_result(log, 'WF_GODOT_SHARED_JSON')


def service_log_result(log):
    return marked_result(log, 'WF_GODOT_SERVICE_LOG')


def ring_provisions_result(log):
    return marked_result(log, 'WF_GODOT_RING_PROVISIONS')


def rings_under_way_result(log):
    return marked_result(log, 'WF_GODOT_RINGS_UNDER_WAY')


def ring_voyage_result(log):
    return marked_result(log, 'WF_GODOT_RING_VOYAGE')


def refuge_life_result(log):
    return marked_result(log, 'WF_GODOT_REFUGE_LIFE')


def refuge_machines_result(log):
    return marked_result(log, 'WF_GODOT_REFUGE_MACHINES')


def loco_result(log):
    """The Explore Interior locomotion check (check_locomotion.gd) from its log: result, failures and its measured notes."""
    line = next((l for l in Path(log).read_text(errors='replace').splitlines() if l.startswith('WF_GODOT_LOCOMOTION ')), None)
    if line is None:
        return {'result': 'FAIL', 'reason': 'no WF_GODOT_LOCOMOTION line'}
    data = json.loads(line.split(' ', 1)[1])
    return {'result': data.get('result'), 'fails': data.get('fails', []), 'notes': data.get('notes', {})}


def worker_result(log):
    """The worker route check (check_worker.gd, WF-6) from its log: result, failures and its measured notes."""
    text = Path(log).read_text(errors='replace')
    line = next((l for l in text.splitlines() if l.startswith('WF_GODOT_WORKER ')), None)
    if line is None:
        return {'result': 'FAIL', 'reason': 'no WF_GODOT_WORKER line'}
    data = json.loads(line.split(' ', 1)[1])
    return {'result': data.get('result') if 'ERROR:' not in text else 'FAIL', 'fails': data.get('fails', []), 'notes': data.get('notes', {})}


def forward_result(log):
    return marked_result(log, 'WF_GODOT_FORWARD')


def helm_result(log):
    return marked_result(log, 'WF_GODOT_HELM')


def refuge_store_result(log):
    return marked_result(log, 'WF_GODOT_REFUGE_STORE')


def lap_result(log):
    return marked_result(log, 'WF_GODOT_LAP')


def bays_result(log):
    return marked_result(log, 'WF_GODOT_BAYS')


def return_result(log):
    return marked_result(log, 'WF_GODOT_RETURN')


def mentor_result(log):
    return marked_result(log, 'WF_GODOT_MENTOR')


def machines_result(log):
    return marked_result(log, 'WF_GODOT_MACHINES')


def sense_rooms_result(log):
    return marked_result(log, 'WF_GODOT_SENSE')


def atlas_result(log):
    return marked_result(log, 'WF_GODOT_ATLAS')


def living_rooms_result(log):
    return marked_result(log, 'WF_GODOT_LIVING_ROOMS')


def crew_result(log):
    return marked_result(log, 'WF_GODOT_CREW_ROUNDS')


def marked_result(log, marker):
    text = Path(log).read_text(errors='replace')
    line = next((l for l in text.splitlines() if l.startswith(marker + ' ')), None)
    if line is None:
        return {'result': 'FAIL', 'reason': f'no {marker} line'}
    data = json.loads(line.split(' ', 1)[1])
    return {'result': data.get('result') if 'ERROR:' not in text else 'FAIL', 'fails': data.get('fails', []), 'notes': data.get('notes', {})}


def voyage_result(log):
    return marked_result(log, 'WF_GODOT_VOYAGE')


def voyage_helm_result(log):
    return marked_result(log, 'WF_GODOT_VOYAGE_HELM')


def cooling_practice_result(log):
    return marked_result(log, 'WF_GODOT_COOLING_PRACTICE')


def departure_result(log):
    return marked_result(log, 'WF_GODOT_DEPARTURE')


def journey_result(log):
    return marked_result(log, 'WF_GODOT_JOURNEY')


def assignments_result(log):
    return marked_result(log, 'WF_GODOT_ASSIGNMENTS')


def flight_exercises_result(log):
    return marked_result(log, 'WF_GODOT_FLIGHT_EXERCISES')


def first_shift_result(log):
    return marked_result(log, 'WF_GODOT_FIRST_SHIFT')


def ring_exit_result(log):
    return marked_result(log, 'WF_GODOT_RING_EXIT')


def airlock_result(log):
    return marked_result(log, 'WF_GODOT_AIRLOCK')


def suit_room_result(log):
    return marked_result(log, 'WF_GODOT_SUIT_ROOM')


def visit_result(log):
    return marked_result(log, 'WF_GODOT_VISIT')


def loop_result(log):
    return marked_result(log, 'WF_GODOT_LOOP')


def sound_result(log):
    return marked_result(log, 'WF_GODOT_SOUND')


def making_result(log):
    return marked_result(log, 'WF_GODOT_MAKING')


def response_result(log):
    return response_table.held_against_the_table(marked_result(log, response_table.MARKER))


def flight_result(log):
    """The flight check (flight/check_flight.gd, WF-9) from its log: result, failures and its measured notes."""
    text = Path(log).read_text(errors='replace')
    line = next((l for l in text.splitlines() if l.startswith('WF_GODOT_FLIGHT ')), None)
    if line is None:
        return {'result': 'FAIL', 'reason': 'no WF_GODOT_FLIGHT line'}
    data = json.loads(line.split(' ', 1)[1])
    return {'result': data.get('result') if 'ERROR:' not in text else 'FAIL', 'fails': data.get('fails', []), 'notes': data.get('notes', {})}


def inspection_result(log):
    """The inspection check (check_inspection.gd, WF-7) from its log: result, failures and its measured notes."""
    text = Path(log).read_text(errors='replace')
    line = next((l for l in text.splitlines() if l.startswith('WF_GODOT_INSPECTION ')), None)
    if line is None:
        return {'result': 'FAIL', 'reason': 'no WF_GODOT_INSPECTION line'}
    data = json.loads(line.split(' ', 1)[1])
    return {'result': data.get('result') if 'ERROR:' not in text else 'FAIL', 'fails': data.get('fails', []), 'notes': data.get('notes', {})}


def eva_result(log):
    """The EVA Operations check (eva_check.gd) from its log: result, failures and the number of checks."""
    text = Path(log).read_text(errors='replace')
    line = next((l for l in text.splitlines() if l.startswith('WF_GODOT_EVA_OPS ')), None)
    if line is None:
        return {'result': 'FAIL', 'reason': 'no WF_GODOT_EVA_OPS line'}
    data = json.loads(line.split(' ', 1)[1])
    return {'result': data.get('result') if 'ERROR:' not in text else 'FAIL', 'fails': data.get('fail', []), 'checks': len(data.get('tests', {})),
            'sim_s': data.get('sim_s')}


def input_key(project, tools, shell):
    """SHA-256 over what decides the play package: the staged project (no .godot, imports or export_presets.cfg, whose template
    paths are machine-specific), with `identity.git_revision`/`git_dirty` left out of the manifests (the only commit-dependent
    bytes), plus the Web shell, this module (presets, check arguments, naming) and the pinned Godot build and templates."""
    h = hashlib.sha256()
    for path in sorted(p for p in project.rglob('*') if p.is_file()):
        rel = path.relative_to(project).as_posix()
        if rel.startswith('.godot/') or rel.endswith('.import') or rel == 'export_presets.cfg':
            continue
        data = path.read_bytes()
        if path.suffix == '.json':
            try:
                record = json.loads(data)
            except ValueError:
                record = None
            if isinstance(record, dict) and isinstance(record.get('identity'), dict):
                record['identity'] = {k: v for k, v in record['identity'].items() if k not in ('git_revision', 'git_dirty')}
                data = json.dumps(record, sort_keys=True).encode()
        h.update(f'{rel}\0{hashlib.sha256(data).hexdigest()}\n'.encode())
    for extra in (Path(shell), Path(__file__), Path(shared_json.__file__), Path(response_table.__file__), response_table.PAGE, *(p for p in (visibility.KEPT,) if p.exists())):
        h.update(f'{extra.name}\0{sha(extra)}\n'.encode())
    h.update(json.dumps({'godot': tools['version'], 'templates': tools['templates']}, sort_keys=True).encode())
    return h.hexdigest()


def run_logged(command, log, root, timeout=pipeline.STEP_TIMEOUT, env=None):
    return pipeline.subprocess_runner(command, log, root, timeout, env=env)


class NativeCheck(NamedTuple):
    name: str
    args_before_path: list
    args_after_path: list
    read_log: Callable
    fails_build_only_with_characters: bool


NATIVE_CHECKS_LONGEST_FIRST = (
    NativeCheck('walk', WALK_CHECK[:2], WALK_CHECK[2:], walk_result, False),
    NativeCheck('forward_tour', [], [*FORWARD_CHECK, '--tour-only'], forward_result, False),
    NativeCheck('forward_from_a', [], [*FORWARD_CHECK, '--views-only', '--from=A'], forward_result, False),
    NativeCheck('forward_from_b', [], [*FORWARD_CHECK, '--views-only', '--from=B'], forward_result, False),
    NativeCheck('helm_lookout', [], HELM_CHECK, helm_result, True),
    *(NativeCheck(f'refuge_store_{by}_{state}', [], [*REFUGE_STORE_CHECK, f'--only={state}', switch_to_start, *switch], refuge_store_result, False)
      for by, switch in (('keys', []), ('touch', ['--touch'])) for state, switch_to_start in (('weightless', '--with-start-at-refuge'), ('thrust', '--with-start-under-thrust'))),
    *(NativeCheck(f'response_{part}', [], [*RESPONSE_CHECK, f'--only={part}'], response_result, True) for part in response_table.PARTS),
    NativeCheck('lap_a', [], [*LAP_CHECK, '--ring=A'], lap_result, True),
    NativeCheck('lap_b', [], [*LAP_CHECK, '--ring=B'], lap_result, True),
    NativeCheck('ring_bays', [], BAYS_CHECK, bays_result, False),
    NativeCheck('return', [], RETURN_CHECK, return_result, False),
    NativeCheck('making', [], MAKING_CHECK, making_result, False),
    NativeCheck('mentor_weight', [], [*MENTOR_CHECK, '--only=weight'], mentor_result, True),
    NativeCheck('mentor_life', [], [*MENTOR_CHECK, '--only=life'], mentor_result, True),
    NativeCheck('machines', [], [*MACHINES_CHECK, '--machines=RING_A'], machines_result, False),
    NativeCheck('machines_b', [], [*MACHINES_CHECK, '--machines=RING_B'], machines_result, False),
    NativeCheck('sense_rooms', [], SENSE_ROOMS_CHECK, sense_rooms_result, False),
    NativeCheck('atlas', [], ATLAS_CHECK, atlas_result, False),
    NativeCheck('living_rooms', [], LIVING_ROOMS_CHECK, living_rooms_result, False),
    NativeCheck('crew_a', [], [*CREW_CHECK, '--ring=A'], crew_result, True),
    NativeCheck('crew_b', [], [*CREW_CHECK, '--ring=B'], crew_result, True),
    NativeCheck('shared_ship', [], SHARED_SHIP_CHECK, shared_ship_result, False),
    NativeCheck('kept_views', [], KEPT_VIEWS_CHECK, kept_views_result, False),
    NativeCheck('kept_views_one_died', [], [*KEPT_VIEWS_CHECK, '--visits-died=1'], kept_views_result, False),
    NativeCheck('kept_views_two_died', [], [*KEPT_VIEWS_CHECK, '--visits-died=2'], kept_views_result, False),
    NativeCheck('shared_json', [], SHARED_JSON_CHECK, shared_json_result, False),
    NativeCheck('service_log', [], SERVICE_LOG_CHECK, service_log_result, False),
    NativeCheck('ring_provisions', [], RING_PROVISIONS_CHECK, ring_provisions_result, False),
    NativeCheck('rings_under_way', [], RINGS_UNDER_WAY_CHECK, rings_under_way_result, False),
    NativeCheck('ring_voyage', [], RING_VOYAGE_CHECK, ring_voyage_result, False),
    NativeCheck('refuge_life', [], REFUGE_LIFE_CHECK, refuge_life_result, False),
    NativeCheck('refuge_machines', [], REFUGE_MACHINES_CHECK, refuge_machines_result, False),
    NativeCheck('refuge_machines_touch', [], [*REFUGE_MACHINES_CHECK, '--', '--touch', '--upright'], refuge_machines_result, False),
    NativeCheck('eva_ops', ['--fixed-fps', '60'], EVA_CHECK, eva_result, False),
    NativeCheck('inspection', [], INSPECTION_CHECK, inspection_result, False),
    NativeCheck('assignments', [], ASSIGNMENTS_CHECK, assignments_result, True),
    NativeCheck('flight_exercises', [], FLIGHT_EXERCISES_CHECK, flight_exercises_result, False),
    NativeCheck('first_shift', [], [*FIRST_SHIFT_CHECK, '--yard-scan=25:repair'], first_shift_result, True),
    NativeCheck('first_shift_skipped', [], [*FIRST_SHIFT_CHECK, '--straight-through'], first_shift_result, False),
    NativeCheck('ring_exit', [], RING_EXIT_CHECK, ring_exit_result, False),
    NativeCheck('airlock', [], AIRLOCK_CHECK, airlock_result, False),
    *(NativeCheck(f'loop_{part}', [], [*LOOP_CHECK, f'--only={part}'], loop_result, False) for part in ('touch', 'rooms', 'keys')),
    NativeCheck('suit_room', [], SUIT_ROOM_CHECK, suit_room_result, False),
    NativeCheck('sound', [], SOUND_CHECK, sound_result, False),
    NativeCheck('journey', [], JOURNEY_CHECK, journey_result, False),
    NativeCheck('visit', [], VISIT_CHECK, visit_result, False),
    NativeCheck('worker', [], WORKER_CHECK, worker_result, False),
    NativeCheck('flight', [], FLIGHT_CHECK, flight_result, False),
    *(NativeCheck(f'voyage_ends_{part}', [], [*VOYAGE_CHECK, '--only=ends', f'--share={part}/4'], voyage_result, False) for part in range(4)),
    NativeCheck('voyage', [], [*VOYAGE_CHECK, '--only=tracks,departure,tour,warp,hands,mishap,store'], voyage_result, False),
    NativeCheck('voyage_helm', [], VOYAGE_HELM_CHECK, voyage_helm_result, False),
    NativeCheck('cooling_practice', [], COOLING_PRACTICE_CHECK, cooling_practice_result, False),
    NativeCheck('departure', [], DEPARTURE_CHECK, departure_result, False),
    NativeCheck('locomotion', [], LOCO_CHECK, loco_result, True),
)
NATIVE_LOGS = {'walk': 'walk', 'eva_ops': 'eva-ops'}
CHECKS_CACHE = CACHE.parent / 'play-checks'


def isolated_user_dirs(base):
    """Environment giving one Godot process its own user:// (controls profile, logs) and config and cache dirs under `base`."""
    dirs = {var: base / sub for var, sub in (('XDG_DATA_HOME', 'data'), ('XDG_CONFIG_HOME', 'config'), ('XDG_CACHE_HOME', 'cache'))}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return {**os.environ, **{k: str(v) for k, v in dirs.items()}}


def play_jobs():
    return max(1, int(os.environ.get('WAYFARER_PLAY_JOBS') or min(len(NATIVE_CHECKS_LONGEST_FIRST), os.cpu_count() or 1)))


def native_checks(godot, project, run_dir, root, tools, characters):
    """Every native check on the imported package, side by side on `play_jobs()` workers, each Godot with its own user dirs so no
    check sees another's profile or log; the record is the walk's with the others under their names. Raises on the first failure
    in NATIVE_CHECKS_LONGEST_FIRST order."""
    def one(check):
        s = time.monotonic()
        log = run_dir / f'play-native-{NATIVE_LOGS.get(check.name, check.name)}-check.log'
        run_logged([godot, '--headless', *check.args_before_path, '--path', str(project), *check.args_after_path], log, root,
                   env=isolated_user_dirs(run_dir / 'play-native-user' / check.name))
        return check.name, {**check.read_log(log), 'seconds': round(time.monotonic() - s, 1)}
    s = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(play_jobs()) as pool:
        results = dict(pool.map(one, NATIVE_CHECKS_LONGEST_FIRST))
    for check in NATIVE_CHECKS_LONGEST_FIRST:
        if results[check.name]['result'] != 'PASS' and (characters or not check.fails_build_only_with_characters):
            raise RuntimeError(f'native {check.name} check failed on the web package: {results[check.name]}')
    walk = results.pop('walk')
    return {**walk, 'godot': tools['version'], 'jobs': play_jobs(), 'checks_seconds': round(time.monotonic() - s, 1),
            'note': 'Godot 4.7.2 headless on Linux, --fixed-fps 60, same workspace and package as the Web export', **results}


def checks_record_path(key):
    return CHECKS_CACHE / f'{key}-{platform.system()}-{platform.machine()}.json'


def verified_checks(key):
    """The native checks' record of an earlier run whose package had this input key on this platform, if every check passed there;
    None (run them) when there is none or it is unreadable, incomplete or not all PASS."""
    try:
        record = json.loads(checks_record_path(key).read_text())
        native = record['native_reference']
        complete = record['input_key'] == key and all(
            (native if name == 'walk' else native[name])['result'] == 'PASS' for name, *_ in NATIVE_CHECKS_LONGEST_FIRST)
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return {**native, 'reused': {'input_key': key, 'checked_utc': record.get('checked_utc')}} if complete else None


def remember_checks(key, native):
    """Keep an all-PASS record for `verified_checks`; written whole or not at all."""
    if not all((native if name == 'walk' else native[name])['result'] == 'PASS' for name, *_ in NATIVE_CHECKS_LONGEST_FIRST):
        return
    path = checks_record_path(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + '.part')
    part.write_text(json.dumps({'input_key': key, 'checked_utc': pipeline.utc_now(), 'native_reference': native}, indent=1) + '\n')
    part.replace(path)


def build(root, run_dir, out, identity, native=False, native_check=True, characters=None, reuse=False):
    """Workspace -> package -> import -> native checks -> Web export into `out` (the site's play/ directory).
    reuse: take the native checks' verdict from an earlier all-PASS run of the same input key on this platform (`verified_checks`)
    instead of running them again. Returns the play record for release.json; raises on any failure."""
    t0 = time.monotonic()
    tools = toolchain(native)
    work = run_dir / 'play'
    project = work / 'godot'
    shutil.copytree(root / 'godot', project, ignore=shutil.ignore_patterns('.godot', 'generated', 'export_presets.cfg'))
    generated = project / 'generated'
    generated.mkdir()
    seconds = {}

    def step(name, command, timeout=pipeline.STEP_TIMEOUT):
        s = time.monotonic()
        log = run_dir / f'play-{name}.log'
        if run_logged(command, log, root, timeout):
            raise RuntimeError(f'play step {name} failed: {pipeline.failure_tail(log)}')
        seconds[name] = round(time.monotonic() - s, 1)
        return log

    step('export-docked', pipeline.blender(root / 'src/wayfarer/export/godot.py', '--root', root, '--preset', 'DOCKED',
                                           '--out', generated, '--identity', identity))
    shutil.copy2(root / 'data/simulations/wf_route_v1.json', generated / 'wf_route_v1.json')
    shutil.copy2(root / 'data/simulations/wf_eva_ops.json', generated / 'wf_eva_ops.json')
    shutil.copy2(root / 'data/simulations/wf_suit_room.json', generated / 'wf_suit_room.json')
    shutil.copy2(root / 'data/simulations/wf_refuge_store.json', generated / 'wf_refuge_store.json')
    shutil.copy2(root / 'data/simulations/wf_flight_v1.json', generated / 'wf_flight_v1.json')
    shutil.copy2(root / 'data/simulations/wf_voyage_v1.json', generated / 'wf_voyage_v1.json')
    shutil.copy2(root / 'data/simulations/wf_ring_b_making.json', generated / 'wf_ring_b_making.json')
    shutil.copy2(root / 'data/simulations/wf_cooling_exercise_v1.json', generated / 'wf_cooling_exercise_v1.json')
    shutil.copy2(root / 'data/simulations/wf_flight_exercises_v1.json', generated / 'wf_flight_exercises_v1.json')
    if (project / CORRIDOR_READER).exists():
        step('corridor-fittings', ['python3', root / 'src/wayfarer/corridor_fittings.py', generated])
    reduced = list(REDUCED_FIDELITY)
    if characters:
        src = Path(characters)
        need = ['characters.json', 'eva_characters.json', 'eva_instructor.glb']
        missing = [n for n in need if not (src / n).exists()]
        if missing:
            raise ValueError(f'--characters {src}: missing {missing} (python3 tools/workflow.py play-characters --out {src})')
        (generated / 'characters').mkdir()
        for p in sorted(src.iterdir()):
            if p.is_file() and p.suffix in ('.glb', '.json', '.png', '.jpg') and p.name not in play_characters.WEB_PAGE_FILES:
                shutil.copy2(p, generated / 'characters' / p.name)
        suit_surface.stage_import_settings(generated / 'characters')
    else:
        reduced.append('characters not packaged: the experiences show CHARACTER MISSING (python3 tools/workflow.py play-characters)')
    if f'run/main_scene="{SCENE}"' not in (project / 'project.godot').read_text():
        raise ValueError(f'project.godot: run/main_scene is not {SCENE}')
    key = input_key(project, tools, root / 'web/play/shell.html')
    shared_json.stage(generated)         # after the key: the compact files repeat the manifest's commit fields
    godot = str(tools['editor'])
    log = step('import', [godot, '--headless', '--path', str(project), '--editor', '--import'])
    if 'ERROR:' in log.read_text(errors='replace'):
        raise RuntimeError(f'play import reported errors: {pipeline.failure_tail(log)}')
    if visibility.KEPT.exists():
        why = visibility.install(project, visibility.KEPT, run_dir, godot)
        if why:
            raise ValueError(f'{visibility.KEPT}: {why}. Draw them again (docs/WEB_GRAPHICS.md 6.5) or delete the file: the game then draws every part')
    split = pack_resources(project) if SPLIT_PACKS else None      # after the import, which extracts the characters' textures
    (project / 'export_presets.cfg').write_text(export_presets(tools, root / 'web/play/shell.html', split, left_out_of_the_browser(project)))
    native_ref = None
    if native_check:
        native_ref = verified_checks(key) if reuse else None
        if native_ref is None:
            native_ref = native_checks(godot, project, run_dir, root, tools, characters)
            if reuse:
                remember_checks(key, native_ref)
    packs = {}
    if split:
        (work / 'packs').mkdir()
        packs = export_packs(godot, project, work / 'packs', step, tools)
    export = work / 'web'
    export.mkdir()
    step('export-web', [godot, '--headless', '--path', str(project), '--export-release', 'Web', str(export / 'wayfarer.html')])
    reuse_deleted_graphics_names(export / 'wayfarer.js')
    files = content_named(export, out, {name: work / 'packs' / file for name, file in packs.items()})
    for name in LICENSES:
        shutil.copy2(CACHE / name, out / f'GODOT_{name}')
    native_zip = None
    if native:
        linux = work / 'linux'
        linux.mkdir()
        step('export-linux', [godot, '--headless', '--path', str(project), '--export-release', 'Linux', str(linux / 'wayfarer_walk.x86_64')])
        for name in LICENSES:
            shutil.copy2(CACHE / name, linux / f'GODOT_{name}')
        (linux / 'README.txt').write_text(NATIVE_README)
        native_zip = run_dir / 'wayfarer-walk-linux-x86_64.zip'
        with zipfile.ZipFile(native_zip, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(linux.iterdir()):
                z.write(p, f'wayfarer-walk/{p.name}')
    sizes = {k: (out / v).stat().st_size for k, v in files.items()}
    if any(b > PCK_LIMIT for b in sizes.values()):
        raise ValueError(f'play files over the Pages limit: {sizes}')
    start = [files[k] for k in ('html', 'js', 'wasm', 'pck')]
    loads = {x: start + [packs[n] for n in needs if n in packs] for x, needs in PACK_NEEDS.items()}
    return {'entry': files['html'], 'files': files, 'bytes': sizes, 'loads': loads, 'godot': tools['version'], 'templates': tools['templates'],
            'variant': VARIANT, 'scene': SCENE,
            'package': sorted(p.name for p in generated.iterdir() if not p.name.endswith('.import')),
            'reduced_fidelity': reduced, 'characters': sorted(p.name for p in (generated / 'characters').iterdir()
                                                             if not p.name.endswith('.import')) if (generated / 'characters').exists() else [], 'native_reference': native_ref, 'native_zip': str(native_zip) if native_zip else None,
            'native_zip_sha256': sha(native_zip) if native_zip else None, 'input_key': key,
            'step_seconds': seconds, 'seconds': round(time.monotonic() - t0, 1)}


VARIANT = 'web_nothreads_release (single-threaded, no GDExtension, WebGL 2 / Compatibility)'
REDUCED_FIDELITY = []


def reuse_deleted_graphics_names(engine_js):
    """Let the exported engine JavaScript give a deleted graphics object's number to the next one. Emscripten counts up for ever, so
    its tables, and the page's memory, grow with every frame that makes and deletes objects (#291). Raises when the text it replaces
    is not exactly the pinned Godot's."""
    text = engine_js.read_text()
    replacements = {ENGINE_NEW_NAME: ENGINE_REUSED_NAME,
                    **{f'GL.{table}[id]=null': f'GL.freeName(GL.{table},id)' for table in ENGINE_REUSED_TABLES}}
    for old, new in replacements.items():
        if text.count(old) != 1:
            raise ValueError(f'{engine_js.name}: {old!r} found {text.count(old)} times, expected once. Godot changed its generated JavaScript: '
                             'review reuse_deleted_graphics_names, or remove its call to ship without the memory repair')
        text = text.replace(old, new)
    engine_js.write_text(text)


def content_named(export, out, packs=None):
    """Give the export content-unique names (Pages caches every file for 10 minutes, and the shell, engine and pack must come from
    one export): engine-<hash>.{js,wasm,audio*.js} and walk-<hash>.{pck,html}; the resource packs `packs` ({name: path}, already
    named by their inputs) are copied beside them and listed in the shell's WAYFARER_PACKS, as is the sound
    maker's content in WAYFARER_SOUND. Returns {kind: site file name}."""
    out.mkdir(parents=True, exist_ok=True)
    html = (export / 'wayfarer.html').read_text()
    engine = 'engine-' + hashlib.sha256((export / 'wayfarer.wasm').read_bytes() + (export / 'wayfarer.js').read_bytes()).hexdigest()[:12]
    pack = 'walk-' + sha(export / 'wayfarer.pck')[:12]
    config = re.search(r'const GODOT_CONFIG = (\{.*?\});\n', html)
    if not config:
        raise ValueError('shell: GODOT_CONFIG not found')
    data = json.loads(config.group(1))
    if data.get('executable') != 'wayfarer' or data.get('mainPack') not in (None, 'wayfarer.pck'):
        raise ValueError(f'unexpected export config {data.get("executable")}, {data.get("mainPack")}')
    data['executable'], data['mainPack'] = engine, f'{pack}.pck'
    data['fileSizes'] = {f'{pack}.pck': (export / 'wayfarer.pck').stat().st_size, f'{engine}.wasm': (export / 'wayfarer.wasm').stat().st_size}
    packs = packs or {}
    data['fileSizes'].update({p.name: p.stat().st_size for p in packs.values()})
    html = html.replace(config.group(1), json.dumps(data, separators=(',', ':')))
    if html.count(SHELL_PACKS) != 1:
        raise ValueError('shell: the WAYFARER_PACKS line not found')
    needs = {x: [n for n in names if n in packs] for x, names in PACK_NEEDS.items()} if packs else {}
    html = html.replace(SHELL_PACKS, 'const WAYFARER_PACKS = ' + json.dumps(
        {'files': {n: p.name for n, p in packs.items()}, 'needs': needs}, separators=(',', ':')) + ';')
    if html.count(SHELL_SOUND) != 1:
        raise ValueError('shell: the WAYFARER_SOUND line not found')
    html = html.replace(SHELL_SOUND, f'const WAYFARER_SOUND = "sound.js?v={sha(SOUND_MAKER)[:12]}";')
    if html.count('<script src="wayfarer.js">') != 1:
        raise ValueError('shell: engine script tag not found')
    html = html.replace('<script src="wayfarer.js">', f'<script src="{engine}.js">')
    files = {'html': f'{pack}.html', 'js': f'{engine}.js', 'wasm': f'{engine}.wasm', 'pck': f'{pack}.pck'}
    (out / files['html']).write_text(html)
    for kind in ('js', 'wasm', 'pck'):
        shutil.copy2(export / f'wayfarer.{kind}', out / files[kind])
    for worklet in sorted(export.glob('wayfarer.audio*.js')):          # loaded by the engine as <executable>.audio*.js
        target = engine + worklet.name[len('wayfarer'):]
        shutil.copy2(worklet, out / target)
        files[worklet.name[len('wayfarer.'):-3]] = target
    for name, path in packs.items():
        shutil.copy2(path, out / path.name)
        files[f'pack_{name}'] = path.name
    unknown = sorted(p.name for p in export.iterdir() if p.suffix not in ('.html', '.js', '.wasm', '.pck', '.png'))   # the unused splash
    if unknown:
        raise ValueError(f'unexpected export files {unknown}')
    return files


NATIVE_README = """G.U. WAYFARER 001 - the walk (EXC-001), native Linux x86_64 build (Godot 4.7.2, Compatibility renderer).

The same package as the browser build at https://densho-media.github.io/ignition-wayfarer/play/ (DOCKED REP_PROXY export, the
newcomer and the Y155 suit). Run ./wayfarer_walk.x86_64 from this directory. SIMULATION_ONLY: no transfer timing, procedure or interlock is released;
see the in-game labels. The development runtime is built from the repository with
python3 tools/workflow.py runtime-export. Godot Engine: MIT licence, see GODOT_LICENSE.txt and GODOT_COPYRIGHT.txt.
"""
