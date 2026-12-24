"""Export the distance version of the EVA companion drone (build/eva_drone_detail.py far_version) for the runtime.

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/export/eva_drone_far.py -- [--out <dir>]

Writes <out>/eva_drone_far.glb in the drone's own local frame: nose -Z, dorsal +Y, origin at the dock frame. eva_drone.glb instead keeps the
docked placement of the system scene, which the runtime undoes. Edits no asset.
"""
import argparse
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[3]
FAR_COLLECTION = 'WAYFARER_EVA_DRONE_FAR'


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, default=ROOT/'godot/generated/characters'); a = ap.parse_args(argv)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/characters/WF_EVA_DRONE.blend')); a.out.mkdir(parents=True, exist_ok=True)
    far = bpy.data.collections[FAR_COLLECTION]; far.hide_viewport = False; bpy.ops.object.select_all(action='DESELECT')
    for o in far.objects:
        o.select_set(True)
    path = a.out/'eva_drone_far.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_extras=True, export_materials='EXPORT')
    print(f'WF_EVA_DRONE_FAR {path.stat().st_size} bytes', flush=True)


if __name__ == '__main__':
    main()
