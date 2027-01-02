"""Explicit runtime publishing and local Godot checks; production Blender assets are never opened for writing.

`run()` (workflow.py runtime-export) builds in a disposable workspace, exports the COAST and DOCKED packages, runs every Godot check
there and publishes `godot/generated/` with a `build_identity.json` naming the package inputs. `check()` (workflow.py runtime-check)
runs selected Godot checks in the real project against that published package after confirming every package input (code, data,
route, character assets, project settings and tool versions) still matches; a stale package is refused, never reported as current.
Pruning is a proposal only (`prune_candidates`); nothing is deleted here.
"""
import json
import re
import os
from pathlib import Path
import shutil
import subprocess
from datetime import datetime, timezone

import pipeline
from workflow import write_lock

GODOT = os.environ.get('WAYFARER_GODOT', '/snap/bin/godot-4')
IDENTITY = 'build_identity.json'
# Godot checks: name, arguments after `--path <project>`, the scene or script it runs (for change selection), what it needs from the
# package and the PASS marker its log must contain. Godot may return zero for a scene whose attached script failed, so every check
# also fails on 'ERROR:'.
CHECKS = [
    dict(name='check', args=['--script', 'res://scripts/check_export.gd'], script='scripts/check_export.gd'),
    dict(name='check-docked', args=['--script', 'res://scripts/check_export.gd', '--', '--docked'], script='scripts/check_export.gd'),
    # PHYS-001 phase 9: the packaged route sampled at every released row reproduces it (C-001/C-010); WF_GODOT_ROUTE.
    dict(name='route', args=['--script', 'res://scripts/check_route.gd'], script='scripts/check_route.gd', marker='"result":"PASS"'),
    # EXC-001: station -> ring A circuit -> station, then ring B, by the player's own actions (excursion check.gd); WF_GODOT_EXCURSION.
    dict(name='excursion', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '300000', '--', '--check-excursion', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # EVA-OPS-001: astronaut and drone operations (movement, gas, docking, drone, rescue and a scripted First Flight); WF_GODOT_EVA_OPS.
    dict(name='eva-ops', args=['--fixed-fps', '60', 'res://scenes/eva_ops.tscn', '--', '--check-eva-ops'],
         scene='scenes/eva_ops.tscn', marker='"result":"PASS"'),
    # LOCO-001: Explore Interior on ring A's deck with the newcomer model (walk, run, jump, landing, camera); WF_GODOT_LOCOMOTION.
    dict(name='locomotion', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-locomotion'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # Issue 40: the tour with the Forward key alone, then both drums and tube bends from several starting views; WF_GODOT_FORWARD.
    dict(name='forward', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '200000', '--', '--check-forward', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # HELM-001 and LOOK-001: trunk to the helm seat and back, ring A's corridor into the lookout bay and past it; WF_GODOT_HELM.
    dict(name='helm-lookout', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-helm'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    *(dict(name=f'refuge-store-{by}', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '90000', '--', '--check-refuge-store', '--with-refuge-store', *switch],
           scene='scenes/excursion.tscn', marker='"result":"PASS"') for by, switch in (('keys', []), ('touch', ['--touch']))),
    dict(name='storm-practice', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '150000', '--', '--check-storm-practice', '--with-storm-practice'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # Issue 38: a lap through every room of a ring, no limb of the visible figure inside a drawn object; WF_GODOT_LAP.
    dict(name='lap-a', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-lap', '--ring=A'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='lap-b', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-lap', '--ring=B'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='ring-bays', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-bays'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='return', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-return'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # WF-6 (#90): the worker's route from ring A's deck up the crew tube, through the drum into the trunk, free float, a handhold catch,
    # recovery and the work station, by touch actions and desktop keys; WF_GODOT_WORKER.
    dict(name='worker', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-worker'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # WF-7 (#91): an inspection across the walk and the spacewalk: select, suit up, go outside, drone handoff, observe the selected
    # component, take control back, recover the drone, re-enter; touch buttons and a desktop key; WF_GODOT_INSPECTION.
    dict(name='inspection', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '90000', '--', '--check-inspection'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # #203: the visitor's place, the habitat tour, the engineer's lessons and the flight through walk, helm and spacewalk; WF_GODOT_JOURNEY.
    dict(name='journey', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-journey', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='visit', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-visit', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='assignments', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '400000', '--', '--check-assignments', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='flight-exercises', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '400000', '--', '--check-flight-exercises', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='first_shift', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '200000', '--', '--check-first-shift', '--shift', '--yard-scan=25:repair'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='first_shift_skipped', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-first-shift', '--shift', '--straight-through'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='ring-exit', args=['--fixed-fps', '60', 'res://scenes/eva_ops.tscn', '--quit-after', '60000', '--', '--check-ring-exit'],
         scene='scenes/eva_ops.tscn', marker='"result":"PASS"'),
    dict(name='airlock', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-airlock', '--without-suit-room', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='suit-room', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '60000', '--', '--check-suit-room', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='loop', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '120000', '--', '--check-loop', '--tour'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # WF-9 (#93): fly while exploring: the runtime flight replays #88, warp leaves it unchanged, the helm's touch buttons fly it, the
    # visitor walks away and goes outside and comes back to the same time and trajectory, reload, the distance test; WF_GODOT_FLIGHT.
    dict(name='flight', args=['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '90000', '--', '--training', '--check-flight'],
         scene='scenes/helm.tscn', marker='"result":"PASS"'),
    # #202: the voyage from the Luna Yard: every arrival and return, departure, warp, steering, mishap and store; then the same by the
    # helm's buttons with the look ahead, the walk and a new voyage; WF_GODOT_VOYAGE, WF_GODOT_VOYAGE_HELM.
    dict(name='voyage', args=['--script', 'res://scripts/flight/check_voyage.gd'], script='scripts/flight/check_voyage.gd', marker='"result":"PASS"'),
    dict(name='voyage-helm', args=['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '20000', '--', '--check-voyage-helm'],
         scene='scenes/helm.tscn', marker='"result":"PASS"'),
    dict(name='cooling-practice', args=['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '40000', '--', '--check-cooling-practice'],
         scene='scenes/helm.tscn', marker='"result":"PASS"'),
    dict(name='departure', args=['--fixed-fps', '60', 'res://scenes/helm.tscn', '--quit-after', '40000', '--', '--check-departure'],
         scene='scenes/helm.tscn', marker='"result":"PASS"'),
    # SYS-001 Phase 0: the ring A CO2 model reproduces its reference; Ops at the ECLSS bay isolates and restores it; WF_GODOT_SYSTEMS.
    dict(name='systems', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '120000', '--', '--systems', '--check-systems'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # Deadship DS-1 (Phase 1): the Scrubber tutorial played through the trainee's Use and Ops, watch and debrief; WF_GODOT_DEADSHIP.
    dict(name='deadship', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '120000', '--', '--deadship', '--check-deadship'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # SYS-002 (Deadship Phase 2A): ring A's air by compartment; the walk's doors and the bay's ventilation switch connect it; WF_GODOT_AIRFLOW.
    dict(name='airflow', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '120000', '--', '--airflow', '--check-airflow'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # Deadship DS-2B "Shared Air" (Phase 2B): every packaged reference case replays here; containment, doors, bay controls, crew orders,
    # the watch, the debrief and replay played through the trainee's Use and Ops; WF_GODOT_SHARED_AIR.
    dict(name='shared_air', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '300000', '--', '--shared-air', '--check-shared-air'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # Deadship DS-2C "Borrowed Air" and DS-3 "Dark Bus" (Phases 2C and 3) on the ring services model (SYS-003): every packaged
    # reference case replays here; each default strategy is played through the trainee's Use and Ops, then the watch, debrief and replay;
    # WF_GODOT_SHIP_OPS.
    dict(name='borrowed_air', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '400000', '--', '--borrowed-air', '--check-ship-ops'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    dict(name='dark_bus', args=['--fixed-fps', '60', 'res://scenes/excursion.tscn', '--quit-after', '400000', '--', '--dark-bus', '--check-ship-ops'],
         scene='scenes/excursion.tscn', marker='"result":"PASS"'),
    # CTRL-001: the player-action registry, the first-visit controls setup, the Controls menu, conflicts, persistence, migration and
    # storage failures, on isolated profiles (needs no package); WF_GODOT_CONTROLS.
    dict(name='controls', args=['--script', 'res://scripts/check_controls.gd'], script='scripts/check_controls.gd', marker='"result":"PASS"',
         expected=('ConfigFile parse error at user://ctrl_check/bad.cfg',)),
    # The MPFB humans (docs/CHARACTERS.md), once `workflow.py characters` has built them.
    dict(name='characters', args=['--script', 'res://scripts/check_characters.gd'], script='scripts/check_characters.gd', needs='humans'),
]


def godot_command(project, check):
    args = list(check['args']); pre = []
    if args[:2] == ['--fixed-fps', '60']:
        pre, args = args[:2], args[2:]
    return [GODOT, '--headless', *pre, '--path', str(project), *args]


def failed(check, log):
    text = Path(log).read_text(errors='replace')
    # expected: engine errors the check provokes on purpose (the controls check feeds Godot a corrupted profile)
    errors = [l for l in text.splitlines() if 'ERROR:' in l and not any(x in l for x in check.get('expected', ()))]
    return bool(errors) or bool(check.get('marker') and check['marker'] not in text)


def versions():
    """Tool versions that shape the package: the Blender that exported it and the Godot that imports and runs it."""
    out = {}
    for key, argv in (('blender', [pipeline.BLENDER, '--version']), ('godot', [GODOT, '--version'])):
        try:
            out[key] = subprocess.run(argv, capture_output=True, text=True, timeout=60).stdout.strip().splitlines()[0]
        except (OSError, IndexError, subprocess.TimeoutExpired):
            out[key] = None
    return out


def package_inputs(root):
    """{path: sha256} of everything the published package is built from: the Python (build, export and the shared formulas),
    this exporter, every data TOML, the imported route, the character assets and the Godot project settings. Godot
    scripts and scenes are not package inputs: runtime-check runs the current ones against the package."""
    src = root/'src/wayfarer'
    paths = [*sorted(p for p in src.rglob('*.py') if '__pycache__' not in p.parts),
             root/'tools/runtime_export.py', *sorted((root/'data').glob('*.toml')), *sorted((root/'data/materials').glob('*.toml')), *sorted(p for p in (root/'data/detail').rglob('*') if p.is_file()),
             root/'godot/project.godot',
             *(p for p in (root/'data/simulations/wf_route_v1.json', root/'data/simulations/wf_eva_ops.json', root/'data/simulations/wf_suit_room.json', root/'data/simulations/wf_refuge_store.json', root/'data/simulations/wf_storm_practice.json', root/'data/simulations/wf_flight_v1.json', root/'data/simulations/wf_cooling_exercise_v1.json', root/'data/simulations/wf_flight_exercises_v1.json', root/'data/simulations/wf_voyage_v1.json', root/'data/simulations/wf_ring_b_making.json') if p.exists()),
             *sorted((root/'assets/characters').glob('WF_CHAR_HUMAN_*.blend')), *sorted((root/'assets/characters').glob('WF_EVA_*.blend'))]
    return {str(p.relative_to(root)): pipeline.sha256(p) for p in paths}


def study_layout(work, eye_layout):
    """H03 labelled study: select an Eye layout in the workspace copy of the data only (the project's TOML, r4 canon, is never touched)."""
    path = work / 'data/wayfarer_3d.toml'
    text = path.read_text()
    head = text.index('[forward_defense.eye_layout]')
    m = re.compile(r'^selected = "[^"]*"$', re.M).search(text, head)
    if m is None or text.find('\n[', head + 1) < m.start():
        raise ValueError('forward_defense.eye_layout.selected not found')
    path.write_text(text[:m.start()] + f'selected = "{eye_layout}"' + text[m.end():])


def run(root, eye_layout=None):
    """eye_layout (H03): publish a labelled STUDY package with that Eye layout, built only in the workspace; runtime-check refuses it
    until a plain runtime-export restores the canonical package."""
    with write_lock(root) as lock:
        if lock is None:
            return {'result': 'BUSY'}
        run_dir = root / 'runs' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '-runtime')
        work = run_dir / 'work'
        work.mkdir(parents=True)
        shutil.copytree(root / 'data', work / 'data')
        if eye_layout:
            study_layout(work, eye_layout)
        shutil.copytree(root / 'godot', work / 'godot',
                        ignore=shutil.ignore_patterns('.godot', 'generated'))
        # PHYS-001 phase 9: the imported route (NAV-001) travels with the COAST package for the rebased flight playback.
        if (root / 'data/simulations/wf_route_v1.json').exists():
            (work / 'data/simulations').mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / 'data/simulations/wf_route_v1.json', work / 'data/simulations/wf_route_v1.json')
        sources = [*sorted(p for p in (root / 'src/wayfarer').rglob('*.py') if '__pycache__' not in p.parts),
                   root / 'tools/runtime_export.py', root / 'tools/workflow.py',
                   *sorted((root / 'godot').rglob('*.gd')),
                   root / 'godot/project.godot', *sorted((root / 'godot/scenes').glob('*.tscn'))]
        identity = {str(p.relative_to(root)): pipeline.sha256(p) for p in sources}
        identity.update({str(p.relative_to(root)): pipeline.sha256(p) for p in [*(root / 'data').glob('*.toml'), *(root / 'data/materials').glob('*.toml'), *(p for p in (root / 'data/detail').rglob('*') if p.is_file())]})
        def git(*args):
            return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()
        package = {'package_inputs': package_inputs(root), 'versions': versions(), 'git_revision': git('rev-parse', 'HEAD'),
                   'git_dirty': bool(git('status', '--porcelain')), 'built_utc': pipeline.utc_now(), 'run_dir': run_dir.name}
        if eye_layout:
            package['study'] = {'eye_layout': eye_layout, 'label': f'STUDY package: Eye layout {eye_layout}. Not canon: the owner keeps r4 '
                                f'and B_array 8 m WORKING (Eye 45 FD-B07); no mass, FEA, stiffness or optics value comes with it.'}
        (work / 'build_identity.json').write_text(json.dumps({
            'source_hashes': identity, 'git_revision': package['git_revision'],
            'git_dirty': package['git_dirty'], 'build': 'fresh disposable full build',
        }, indent=2) + '\n')
        project = work / 'godot'
        commands = [
            ('build', pipeline.blender(root / 'src/wayfarer/build/build.py', '--root', work)),
            *([('inspect', pipeline.blender(root / 'src/wayfarer/validation/inspect.py', '--root', work, '--output', run_dir / 'validation.json'))] if eye_layout else []),
            ('export', pipeline.blender(root / 'src/wayfarer/export/godot.py', '--root', work)),
            ('export-docked', pipeline.blender(root / 'src/wayfarer/export/godot.py', '--root', work, '--preset', 'DOCKED')),
            ('import', [GODOT, '--headless', '--path', str(project), '--editor', '--import']),
        ]
        humans = sorted((root / 'assets/characters').glob('WF_CHAR_HUMAN_*.blend'))
        if humans:
            identity.update({str(h.relative_to(root)): pipeline.sha256(h) for h in humans})
            commands[3:3] = [('export-characters', pipeline.blender(root / 'src/wayfarer/export/human_gltf.py', '--out', work / 'godot/generated/characters'))]
        # LOCO-002: the Y155 suits and the drone (workflow.py eva) for Explore Exterior: required like the humans
        suits = sorted((root / 'assets/characters').glob('WF_EVA_*.blend'))
        if humans and suits:
            identity.update({str(h.relative_to(root)): pipeline.sha256(h) for h in suits})
            commands[4:4] = [('export-eva', pipeline.blender(root / 'src/wayfarer/export/eva_gltf.py', '--out', work / 'godot/generated/characters')),
                             ('export-eva-drone-far', pipeline.blender(root / 'src/wayfarer/export/eva_drone_far.py', '--out', work / 'godot/generated/characters'))]
        # The MPFB humans are required package content: a missing asset fails the export instead of skipping its checks.
        if not humans or not any(p.name == 'WF_EVA_SYSTEM.blend' for p in suits):
            return {'result': 'FAIL', 'step': 'assets', 'reason': 'required runtime assets missing: characters and EVA suits (python3 tools/workflow.py characters, then eva)',
                    'run_dir': str(run_dir)}
        checks = list(CHECKS)
        for name, command in commands:
            if name == 'import':
                # EVA-OPS-001: the operations package (src/wayfarer/eva_ops.py output) travels with the walk's package
                shutil.copy2(root / 'data/simulations/wf_eva_ops.json', work / 'godot/generated/wf_eva_ops.json')
                shutil.copy2(root / 'data/simulations/wf_suit_room.json', work / 'godot/generated/wf_suit_room.json')
                shutil.copy2(root / 'data/simulations/wf_refuge_store.json', work / 'godot/generated/wf_refuge_store.json')
                shutil.copy2(root / 'data/simulations/wf_storm_practice.json', work / 'godot/generated/wf_storm_practice.json')
                # WF-9 (#93): the flight scenario (imported from the #88 study) the helm and the session fly
                shutil.copy2(root / 'data/simulations/wf_flight_v1.json', work / 'godot/generated/wf_flight_v1.json')
                shutil.copy2(root / 'data/simulations/wf_voyage_v1.json', work / 'godot/generated/wf_voyage_v1.json')
                shutil.copy2(root / 'data/simulations/wf_ring_b_making.json', work / 'godot/generated/wf_ring_b_making.json')
                shutil.copy2(root / 'data/simulations/wf_cooling_exercise_v1.json', work / 'godot/generated/wf_cooling_exercise_v1.json')
                shutil.copy2(root / 'data/simulations/wf_flight_exercises_v1.json', work / 'godot/generated/wf_flight_exercises_v1.json')
            log = run_dir / f'{name}.log'
            code = pipeline.subprocess_runner(command, log, root, pipeline.STEP_TIMEOUT)
            if code or (name == 'import' and 'ERROR:' in log.read_text()):
                return {'result': 'FAIL', 'step': name, 'log': str(log), 'tail': pipeline.failure_tail(log)}
        for check in checks:
            log = run_dir / f'{check["name"]}.log'
            code = pipeline.subprocess_runner(godot_command(project, check), log, root, pipeline.STEP_TIMEOUT)
            if code or failed(check, log):
                return {'result': 'FAIL', 'step': check['name'], 'log': str(log), 'tail': pipeline.failure_tail(log)}
        # Source changes during a build must not publish a mixed snapshot.
        if any(pipeline.sha256(root / p) != digest for p, digest in identity.items()) or package_inputs(root) != package['package_inputs']:
            return {'result': 'FAIL', 'reason': 'Sources changed during export; rerun.', 'run_dir': str(run_dir)}
        package['checks'] = [c['name'] for c in checks]
        (work / 'godot/generated' / IDENTITY).write_text(json.dumps(package, indent=1) + '\n')
        target = root / 'godot/generated'
        backup = run_dir / 'previous-generated'
        if target.exists():
            target.rename(backup)
        try:
            (work / 'godot/generated').rename(target)
        except OSError:
            if backup.exists():
                backup.rename(target)
            raise
        # Running a Godot project does not perform the editor's initial GLB import.
        # Initialize the real project's cache so the documented launch works now.
        import_log = run_dir / 'import-published.log'
        command = [GODOT, '--headless', '--path', str(root / 'godot'), '--editor', '--import']
        code = pipeline.subprocess_runner(command, import_log, root, pipeline.STEP_TIMEOUT)
        if code or 'ERROR:' in import_log.read_text():
            target.rename(run_dir / 'failed-generated')
            if backup.exists():
                backup.rename(target)
                pipeline.subprocess_runner(command, run_dir / 'restore-import.log', root, pipeline.STEP_TIMEOUT)
            return {'result': 'FAIL', 'step': 'import-published', 'log': str(import_log),
                    'tail': pipeline.failure_tail(import_log)}
        manifest = json.loads((target / 'manifest.json').read_text())
        result = {'result': 'PASS', 'run_dir': str(run_dir), 'generated': str(target),
                  'objects': len(manifest['nodes']), 'triangles': manifest['triangles'],
                  'bounds_runtime_m': manifest['bounds_runtime_m'], 'checks': len(checks),
                  'note': 'COAST and DOCKED frame 1, static REP_PROXY, with the First Ignition timeline; production Blender assets unchanged'}
        (run_dir / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
        candidates = prune_candidates(root)
        result['prune_proposal'] = (f"{len(candidates)} run directories, {sum(c['bytes'] for c in candidates)/1e6:.0f} MB could go; "
                                    "list them with `workflow.py prune` and delete only after the user approves") if candidates else 'none'
        return result


def package_state(root):
    """Compare the published package's recorded inputs with the current ones: CURRENT, STALE (with the differing paths) or UNIDENTIFIED."""
    path = root / 'godot/generated' / IDENTITY
    if not path.exists():
        return {'state': 'UNIDENTIFIED', 'reason': 'the published package carries no build_identity.json; run runtime-export once'}
    try:
        recorded = json.loads(path.read_text())
        old, recorded_versions = dict(recorded['package_inputs']), dict(recorded['versions'])
        built = {key: recorded[key] for key in ('git_revision', 'built_utc', 'run_dir')} | {'checks': list(recorded['checks'])}
    except (OSError, ValueError, KeyError, TypeError) as error:
        return {'state': 'UNIDENTIFIED', 'reason': f'the published build_identity.json is unreadable or incomplete ({type(error).__name__}: {error}); '
                                                   'run runtime-export once'}
    now = package_inputs(root)
    changed = sorted(p for p in set(old) | set(now) if old.get(p) != now.get(p))
    current_versions = versions()
    tools = sorted(k for k, v in recorded_versions.items() if v != current_versions.get(k))
    state = 'CURRENT' if not changed and not tools else 'STALE'
    if recorded.get('study'):
        state = 'STUDY'
    return {'state': state, 'study': recorded.get('study'), **built,
            'changed_inputs': changed[:20], 'changed_input_count': len(changed), 'changed_tools': tools}


def check(root, names=None):
    """Run Godot checks (default all the package supports) in the real project against the published package; refuse a stale package."""
    with write_lock(root) as lock:
        if lock is None:
            return {'result': 'BUSY'}
        state = package_state(root)
        if state['state'] == 'STUDY':
            return {'result': 'STUDY', 'package': state,
                    'reason': 'the published package is a labelled study; a plain `workflow.py runtime-export` restores the canonical one'}
        if state['state'] != 'CURRENT':
            return {'result': 'STALE' if state['state'] == 'STALE' else 'FAIL', 'package': state,
                    'reason': 'the published package does not match the current inputs; run `workflow.py runtime-export` (it rebuilds, '
                              'checks everything and republishes)'}
        known = {c['name']: c for c in CHECKS if c['name'] in state['checks']}
        names = list(known) if not names else names
        unknown = [n for n in names if n not in known]
        if unknown:
            return {'result': 'FAIL', 'reason': f'unknown or unpackaged checks {unknown}; choose from {list(known)}'}
        run_dir = root / 'runs' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-runtime-check')
        run_dir.mkdir(parents=True)
        out = {'run_dir': str(run_dir.relative_to(root)), 'package': state, 'checks': {}}
        for name in names:
            log = run_dir / f'{name}.log'
            code = pipeline.subprocess_runner(godot_command(root / 'godot', known[name]), log, root, pipeline.STEP_TIMEOUT)
            out['checks'][name] = 'FAIL' if code or failed(known[name], log) else 'PASS'
            if out['checks'][name] == 'FAIL':
                out.update(result='FAIL', step=name, tail=pipeline.failure_tail(log))
                break
        else:
            out['result'] = 'PASS'
        # The inputs must not change while the checks run.
        if out['result'] == 'PASS' and package_state(root)['state'] != 'CURRENT':
            out.update(result='FAIL', reason='package inputs changed during the checks; rerun')
        out['verification'] = (f"LOCAL: {len(out['checks'])} of {len(known)} Godot checks against the published package of "
                               f"{state['git_revision'][:7]} (inputs current); not a republish")
        (run_dir / 'summary.json').write_text(json.dumps(out, indent=2) + '\n')
        return out


def prune_candidates(root):
    """Run directories AGENTS.md step 6 would allow deleting, as a proposal: never the newest passing pipeline and runtime-export
    runs, any run named in TODO, the docs, references/ or the memory index, the Drive inbox or a deliberate backup (*-pre-*)."""
    runs = root / 'runs'
    def passed(d):
        try:
            return json.loads((d / 'summary.json').read_text()).get('result') == 'PASS'
        except (OSError, ValueError):
            return False
    keep = {}
    for suffix in ('-pipeline', '-runtime'):
        newest = next((d for d in sorted(runs.glob('*' + suffix), reverse=True) if passed(d)), None)
        if newest:
            keep[newest.name] = f'newest passing {suffix[1:]} run'
    texts = [root / 'TODO.md', root / 'AGENTS.md', root / 'CLAUDE.md', root / 'README.md', *(root / 'docs').rglob('*.md'),
             *(p for p in (root / 'references').rglob('*') if p.suffix in {'.md', '.json', '.txt', '.toml', '.csv'}),
             *(Path.home() / '.claude/projects' / ('-' + str(root).strip('/').replace('/', '-')) / 'memory').glob('*.md')]
    named = '\n'.join(p.read_text(errors='ignore') for p in texts if p.is_file())
    out = []
    for d in sorted(runs.iterdir()):
        if d.name in keep or d.name in ('drive_inbox', 'renders') or '-pre-' in d.name or d.name in named:
            continue
        size = sum(f.stat().st_size for f in d.rglob('*') if f.is_file()) if d.is_dir() else d.stat().st_size
        out.append({'path': str(d.relative_to(root)), 'bytes': size, 'kind': 'directory' if d.is_dir() else 'file'})
    return out
