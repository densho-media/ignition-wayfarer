"""`python3 tools/workflow.py play-characters --out DIR`: the characters the browser experiences need (LOCO-001/002, docs/LOCOMOTION.md),
built from tracked inputs on a clean checkout, for `workflow.py web --characters DIR`.

character loop without the in-vehicle fit (build/human.py -> rig review -> human_gltf.py -> Godot character check) -> EVA suit build
(build/eva_suit.py) -> drone (build/eva_drone.py) -> EVA system (build/eva_scene.py) -> EVA export (export/eva_gltf.py). DIR then holds
what the play package copies into generated/characters: the player (data/characters.toml [locomotion] player, its textures and
characters.json), the systems engineer who works on ring A (crew_engineer_mobile.glb), the second crew figure (crew_trainee_mobile.glb), the Y155 instructor suit and the drone
(eva_instructor.glb, eva_drone.glb, its distance version eva_drone_far.glb, eva_characters.json) and the same person lying
on the acceleration couch for the web pages (export/couch_crew.py, crew_couch.glb) and the suited workers of the Luna Yard visit
(export/yard_worker.py, yard_worker.glb). Nothing here
checks pressure coverage or the in-vehicle fit: that is `workflow.py eva` and `characters` with the fit, which this does not replace.
"""
import json
from pathlib import Path
import shutil
import subprocess
import time
import tomllib

import character_loop
import external
import pipeline
import suit_surface

SUIT_FILE = 'eva_instructor.glb'
EVA_FILES = (SUIT_FILE, 'eva_drone.glb', 'eva_drone_far.glb', 'eva_characters.json')
COUCH_FILE = 'crew_couch.glb'
YARD_WORKER_FILE = 'yard_worker.glb'
WEB_PAGE_FILES = (COUCH_FILE, YARD_WORKER_FILE)
ENGINEER_FILE = 'crew_engineer_mobile.glb'
CREW_FILE = 'crew_trainee_mobile.glb'


def run(root, out):
    t0 = time.monotonic()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    crew = [k for k, q in character_loop.recipes(root).items() if q['kind'] == 'induction']
    chars = character_loop.run(root, crew, fit=False)
    if chars.get('result') != 'PASS':
        return dict(result='FAIL', step='characters', characters=chars)
    rd = root / chars['run_dir']
    player = tomllib.loads((root / 'data/characters.toml').read_text()).get('locomotion', {}).get('player', 'newcomer')
    for p in sorted((rd / 'glb').iterdir()):
        if p.name in ('characters.json', ENGINEER_FILE, CREW_FILE) or p.name.startswith(player + '.') or p.name.startswith(player + '_'):
            shutil.copy2(p, out / p.name)
    eva = rd / 'eva'
    eva.mkdir()
    seconds = {}
    env = external.blender_env()
    for name, argv in [('eva-build', pipeline.blender(root / 'src/wayfarer/build/eva_suit.py', '--report', eva / 'p1_eva_suit.json')),
                       ('eva-drone', pipeline.blender(root / 'src/wayfarer/build/eva_drone.py')),
                       ('eva-system', pipeline.blender(root / 'src/wayfarer/build/eva_scene.py')),
                       ('couch-crew', pipeline.blender(root / 'src/wayfarer/export/couch_crew.py', '--out', eva / COUCH_FILE)),
                       ('yard-worker', pipeline.blender(root / 'src/wayfarer/export/yard_worker.py', '--out', eva / YARD_WORKER_FILE)),
                       ('eva-export', pipeline.blender(root / 'src/wayfarer/export/eva_gltf.py', '--out', eva)),
                       ('eva-drone-far', pipeline.blender(root / 'src/wayfarer/export/eva_drone_far.py', '--out', eva))]:
        log = rd / f'{name}.log'
        s = time.monotonic()
        with open(log, 'w') as f:
            code = subprocess.run([str(a) for a in argv], cwd=root, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=pipeline.STEP_TIMEOUT).returncode
        seconds[name] = round(time.monotonic() - s, 1)
        if code:
            return dict(result='FAIL', step=name, log=str(log.relative_to(root)), tail=pipeline.failure_tail(log))
    for name in (*EVA_FILES, *WEB_PAGE_FILES):
        shutil.copy2(eva / name, out / name)
    suit_surface.convert(eva / SUIT_FILE, out / SUIT_FILE)
    files = {p.name: p.stat().st_size for p in sorted(out.iterdir())}
    return dict(result='PASS', run_dir=chars['run_dir'], player=player, out=str(out), files=files, mb=round(sum(files.values()) / 1e6, 1),
                seconds=dict(chars['seconds'], **seconds, total=round(time.monotonic() - t0, 1)))
