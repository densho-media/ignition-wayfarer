"""Export the ship's robots for the Equipment page of the website (web/equipment/, tools/equipment_cards.py).

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/export/equipment_gltf.py -- [--out web/equipment/models] [--transport transport-drone.glb]

Reads assets/drones/WF_DRONE_<ID>.blend (build/drone_bodies.py) and assets/characters/WF_EVA_DRONE.blend (build/eva_drone.py) and writes one
Draco-compressed <id>.glb per robot, with its named actions and the piece of rail it rides on. Edits no asset.
The transport drone is drawn by the game: --transport takes the file that godot/scripts/review/equipment_models.gd writes and exports only that one.
"""
import argparse
import math
from pathlib import Path
import sys
import tomllib

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
COMPANION = 'eva-companion'
COMPANION_ARM_POSE = 'ready'
TRANSPORT_NAME = 'TRANSPORT 1'
TRANSPORT_DECK_HALF_WIDTH_M = tomllib.loads((ROOT/'data/eva_ops.toml').read_text())['transport']['deck_m'][0]/2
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


def import_transport(source):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(source))
    ink = bpy.data.materials.new('Letters'); ink.use_nodes = True
    ink.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.02, .03, .05, 1)
    for side in (1, -1):
        words = bpy.data.curves.new('NAME', 'FONT'); words.body = TRANSPORT_NAME; words.size = .1; words.align_x = 'CENTER'; words.align_y = 'CENTER'; words.resolution_u = 2
        words.materials.append(ink)
        o = bpy.data.objects.new(f'NAME_{side}', words); bpy.context.scene.collection.objects.link(o)
        o.location = (side*(TRANSPORT_DECK_HALF_WIDTH_M+.002), .55, -.06); o.rotation_euler = (math.pi/2, 0, side*math.pi/2)
        bpy.context.view_layer.update()
        bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.convert(target='MESH')
    return [o for o in bpy.data.objects if o not in before]


def export_transport(source, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    export(import_transport(source), out/'transport-drone.glb', export_animations=False)


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, default=ROOT/'web/equipment/models')
    ap.add_argument('--transport', type=Path); a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.transport:
        return export_transport(a.transport, a.out)
    for blend in sorted((ROOT/'assets/drones').glob('WF_DRONE_*.blend')):
        export_fleet_robot(blend, a.out)
    companion = ROOT/'assets/characters/WF_EVA_DRONE.blend'
    if companion.exists():
        export_companion(companion, a.out)


if __name__ == '__main__':
    main()
