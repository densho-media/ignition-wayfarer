"""EC-1 (#105) review file: the released ship (frame 1) and the reconciled production ship (frame 2) in one packed .blend, with the owner's
three viewer poses and four representative cameras. Run in Blender with the saved assets:

  /snap/bin/blender -b --factory-startup --python lab/studies/production-integration/make_review.py -- \
      --before runs/ec1/assets_before/wayfarer/WF_WAYFARER_001.blend --after assets/wayfarer/WF_WAYFARER_001.blend --out work/ec1/REVIEW_EC1.blend
"""
import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owner_views

a = argparse.ArgumentParser()
a.add_argument('--before', type=Path, required=True)
a.add_argument('--after', type=Path, required=True)
a.add_argument('--out', type=Path, required=True)
a = a.parse_args(sys.argv[sys.argv.index('--')+1:])

ROOT_COLLECTION = 'WF_WAYFARER_001'
BEFORE_FRAME, AFTER_FRAME = 1, 2


def link_ship(path, label):
    with bpy.data.libraries.load(str(path.resolve()), link=True) as (src, dst):
        dst.collections = [ROOT_COLLECTION]
    ship = dst.collections[0]
    holder = bpy.data.collections.new(f'WORK_EC1_{label}')
    bpy.context.scene.collection.children.link(holder)
    holder.color_tag = 'COLOR_06'
    instance = bpy.data.objects.new(f'EC1_{label}', None)
    instance.instance_type = 'COLLECTION'; instance.instance_collection = ship
    holder.objects.link(instance)
    return instance


def show_only_on(obj, frame):
    for f in (BEFORE_FRAME, AFTER_FRAME):
        obj.hide_viewport = obj.hide_render = f != frame
        obj.keyframe_insert('hide_viewport', frame=f); obj.keyframe_insert('hide_render', frame=f)
    for curve in obj.animation_data.action.fcurves if hasattr(obj.animation_data.action, 'fcurves') else ():
        for key in curve.keyframe_points:
            key.interpolation = 'CONSTANT'


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = BEFORE_FRAME, AFTER_FRAME
before = link_ship(a.before, 'BEFORE_main_f89ff92')
after = link_ship(a.after, 'AFTER_EC1_reconciled')
show_only_on(before, BEFORE_FRAME); show_only_on(after, AFTER_FRAME)
cams = [owner_views.camera(f'CAM_EC1_{name}', loc, target, lens) for name, (loc, target, lens) in owner_views.views().items()]
scene.camera = cams[0]
scene.frame_set(AFTER_FRAME)
world = bpy.data.worlds.new('EC1_Review'); world.color = (0.02, 0.025, 0.035); scene.world = world
scene.render.engine = 'BLENDER_WORKBENCH'
scene['ec1_review'] = 'Frame 1: released ship (main f89ff92). Frame 2: EC-1 reconciled production ship (CANDIDATE, #105). Cameras: owner poses and representative views.'
a.out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(a.out.resolve()))
bpy.ops.file.pack_libraries()
bpy.ops.wm.save_as_mainfile(filepath=str(a.out.resolve()), compress=True)
print('WF_REVIEW', a.out, [l.filepath for l in bpy.data.libraries][:3], len(bpy.data.libraries))
