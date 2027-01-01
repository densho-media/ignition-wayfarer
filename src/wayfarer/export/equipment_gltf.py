"""Export the ship's robots for the Equipment page of the website (web/equipment/, tools/equipment_cards.py).

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/export/equipment_gltf.py -- [--out web/equipment/models]

Reads assets/drones/WF_DRONE_<ID>.blend (build/drone_bodies.py) and assets/characters/WF_EVA_DRONE.blend (build/eva_drone.py) and writes one
Draco-compressed <id>.glb per robot, with its named actions and the piece of rail it rides on. Edits no asset.
"""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
COMPANION = 'eva-companion'
COMPANION_ARM_POSE = 'ready'
NOSE_TO_BOW = Matrix.Rotation(-math.pi/2, 4, 'Z')
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/presentation')]


def export(objects, path, **options):
    bpy.ops.object.select_all(action='DESELECT')
    for o in [o for o in objects if o]:
        o.hide_viewport = False; o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_yup=True, export_extras=False,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=10, export_draco_position_quantization=13,
                              export_draco_normal_quantization=8, export_texcoords=False, **options)
    print(f'WF_EQUIPMENT_GLB {path.name} {path.stat().st_size} bytes', flush=True)


def export_fleet_robot(blend, out):
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    ident = blend.stem
    rails = [o for o in bpy.data.collections[f'REVIEW_FIXTURE_{ident}'].all_objects if 'FIXTURE_RAIL' in o.name]
    export([*bpy.data.collections[f'GEN_{ident}'].all_objects, *rails], out/f'{ident.removeprefix("WF_DRONE_").lower().replace("_", "-")}.glb',
           export_animations=True, export_animation_mode='NLA_TRACKS', export_optimize_animation_size=True)


def export_companion(blend, out):
    import eva_drone_preview
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    eva_drone_preview.show_only(far=False); eva_drone_preview.pose(bpy.data.objects['RIG_EVA_DRONE'], COMPANION_ARM_POSE)
    graph = bpy.context.evaluated_depsgraph_get()
    shown = [o for o in bpy.data.collections['WAYFARER_EVA_DRONE'].all_objects if o.type == 'MESH' and not o.hide_render]
    posed = [(o.name, bpy.data.meshes.new_from_object(o.evaluated_get(graph)), o.matrix_world.copy()) for o in shown]
    bare = bpy.data.collections.new('POSED'); bpy.context.scene.collection.children.link(bare)
    for name, mesh, place in posed:
        o = bpy.data.objects.new(f'{name}_POSED', mesh); o.matrix_world = NOSE_TO_BOW @ place; bare.objects.link(o)
    export(bare.objects, out/f'{COMPANION}.glb', export_animations=False)


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, default=ROOT/'web/equipment/models'); a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    for blend in sorted((ROOT/'assets/drones').glob('WF_DRONE_*.blend')):
        export_fleet_robot(blend, a.out)
    companion = ROOT/'assets/characters/WF_EVA_DRONE.blend'
    if companion.exists():
        export_companion(companion, a.out)


if __name__ == '__main__':
    main()
