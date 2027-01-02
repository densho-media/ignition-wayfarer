"""Frames of the running ship for the website's pictures: a disposable Godot project over a DOCKED export, drawn on a virtual screen."""
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GODOT = os.environ.get('GODOT', '/snap/bin/godot-4')
SCENARIO_DATA = ('wf_cooling_exercise_v1.json', 'wf_eva_ops.json', 'wf_flight_exercises_v1.json', 'wf_flight_v1.json', 'wf_refuge_store.json', 'wf_ring_b_making.json', 'wf_route_v1.json', 'wf_storm_practice.json', 'wf_suit_room.json', 'wf_voyage_v1.json')


def project(work, package):
    """The repository's Godot project with `package` (export/godot.py --preset DOCKED, plus characters/ from play-characters) imported."""
    made = Path(work) / 'godot'
    shutil.copytree(ROOT / 'godot', made, ignore=shutil.ignore_patterns('generated', '.godot'))
    shutil.copytree(package, made / 'generated')
    for name in SCENARIO_DATA:
        shutil.copy2(ROOT / 'data/simulations' / name, made / 'generated' / name)
    subprocess.run([GODOT, '--headless', '--path', made, '--editor', '--import'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return made


def draw(made, size, scene, arguments, threads=None):
    """Run one scene or script with its own arguments until it quits; it writes its pictures itself."""
    environment = {**os.environ, **({'LP_NUM_THREADS': str(threads)} if threads else {})}
    subprocess.run(['xvfb-run', '-a', '-s', f'-screen 0 {size[0]}x{size[1]}x24', GODOT, '--path', made, '--rendering-driver', 'opengl3',
                    '--resolution', f'{size[0]}x{size[1]}', *scene, '--', *arguments], check=True, env=environment,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
