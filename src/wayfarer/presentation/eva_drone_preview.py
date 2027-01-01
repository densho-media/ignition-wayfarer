"""Review renders of the EVA companion drone alone (docs/WAYFARER_EVA_SYSTEM.md; build/eva_drone.py first).

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/presentation/eva_drone_preview.py -- \
      --out <dir> [--blend assets/characters/WF_EVA_DRONE.blend] [--views chase nose ...] [--size 960 600] [--samples 48]

Opens the built file in memory and saves nothing. Every view keeps its camera, light and lens, so two builds compare at equal scale.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
PLAYER_FOV_DEG = 70.0
CLOSE_FOV_DEG = 40.0
SUN_DIRECTION = (.55, -.60, -.80)
FILL_DIRECTION = (-.8, .1, .5)
CUTAWAY_SUFFIX = '_CUTAWAY'
FAR_COLLECTION = 'WAYFARER_EVA_DRONE_FAR'

# Drone local frame: +Y nose, +Z dorsal. view -> (camera point, look-at point, vertical field of view, arm pose)
VIEWS = {
    'parked_chase': ((.55, -1.55, 1.15), (0, 0, .05), PLAYER_FOV_DEG, 'stowed'),
    'parked': ((.62, .72, .62), (0, .0, .05), CLOSE_FOV_DEG, 'stowed'),
    'operating': ((.90, 1.05, .80), (0, .14, .06), CLOSE_FOV_DEG, 'ready'),
    'nose': ((.20, .78, .20), (0, .24, .06), CLOSE_FOV_DEG, 'stowed'),
    'tail': ((-.42, -.72, .46), (0, -.16, .06), CLOSE_FOV_DEG, 'stowed'),
    'dock_face': ((-.50, .52, -.72), (0, 0, .02), CLOSE_FOV_DEG, 'stowed'),
    'top': ((0, 0, 1.0), (0, 0, 0), CLOSE_FOV_DEG, 'stowed'),
    'card': ((1.05, 1.35, .62), (0, .10, .09), 19, 'ready'),
    'far_8m': ((3.4, 5.6, 4.4), (0, 0, .05), PLAYER_FOV_DEG, 'stowed'),
}


def pose(rig, name):
    angles = json.loads(rig['arm_pose_angles']).get(name, {})
    for arm in ('A', 'B'):
        a = angles.get(arm, {})
        for bone, axis, key in (('yaw', 1, 'yaw'), ('upper', 0, 'pitch'), ('fore', 0, 'elbow'), ('wrist', 0, 'wrist'), ('wyaw', 2, 'wrist_yaw'), ('roll', 1, 'roll')):
            pb = rig.pose.bones.get(f'arm_{arm}_{bone}')
            if pb:
                e = [0.0, 0.0, 0.0]; e[axis] = a.get(key, 0.0); pb.rotation_euler = e
        rig[f'bay_{arm}'] = 1.0 if a else 0.0; rig[f'bay_{arm}_aft'] = 0.0
    rig.update_tag(); bpy.context.scene.frame_set(bpy.context.scene.frame_current); bpy.context.view_layer.update()


def sun(name, direction, strength, angle_deg):
    data = bpy.data.lights.new(name, 'SUN'); data.energy = strength; data.angle = math.radians(angle_deg)
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()


def studio(size, samples):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.seed = 0
    s.render.resolution_x, s.render.resolution_y = size; s.render.resolution_percentage = 100; s.view_settings.view_transform = 'AgX'
    s.world = s.world or bpy.data.worlds.new('World'); s.world.use_nodes = True
    bg = next(n for n in s.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.10, .12, .15, 1); bg.inputs['Strength'].default_value = .5
    sun('KEY', SUN_DIRECTION, 4.0, .5); sun('FILL', FILL_DIRECTION, .7, 40.0)
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); cam.data.clip_start = .01; cam.data.sensor_fit = 'VERTICAL'
    s.collection.objects.link(cam); s.camera = cam
    return cam


def look(cam, eye, target, fov_deg):
    z = (Vector(eye)-Vector(target)).normalized(); up = Vector((0, 0, 1)) if abs(z.z) < .98 else Vector((0, 1, 0))
    x = up.cross(z).normalized(); cam.matrix_world = Matrix.Translation(eye) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    cam.data.angle_y = math.radians(fov_deg)


def show_only(far):
    for c in bpy.data.collections:
        c.hide_render = c.name.endswith(CUTAWAY_SUFFIX) or (c.name == FAR_COLLECTION) != far and c.name in (FAR_COLLECTION, 'WAYFARER_EVA_DRONE')


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--blend', type=Path, default=ROOT/'assets/characters/WF_EVA_DRONE.blend'); ap.add_argument('--views', nargs='*', default=list(VIEWS))
    ap.add_argument('--size', type=int, nargs=2, default=(960, 600)); ap.add_argument('--samples', type=int, default=48)
    ap.add_argument('--far-version', action='store_true')
    ap.add_argument('--near-black', action='store_true', help='the ground of the website pictures'); a = ap.parse_args(argv)
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve())); a.out.mkdir(parents=True, exist_ok=True)
    cam = studio(a.size, a.samples); show_only(a.far_version); rig = bpy.data.objects['RIG_EVA_DRONE']
    if a.near_black:
        bpy.context.scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .03
        bpy.data.lights['KEY'].energy = 7.0; sun('RIM', (.4, 1.0, -.5), 4.0, 3.0)
    for view in a.views:
        eye, target, fov, arm_pose = VIEWS[view]; pose(rig, arm_pose); look(cam, eye, target, fov)
        bpy.context.scene.render.filepath = str((a.out/f'{view}{"_far" if a.far_version else ""}.png').resolve()); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
