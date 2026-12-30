"""The still picture that fills the website's start page: the whole ship at COAST in the exterior grammar look, lit by one sun, posed and
dressed in memory and never saved. Presentation only; the sun direction and the exposure are presentation choices.

    /snap/bin/blender -b --python src/wayfarer/presentation/home_picture.py -- --out-dir runs/wos-thumbs/home [--views home home-tall] [--samples 64]
"""
from pathlib import Path
import argparse
import itertools
import math
import random
import sys
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/presentation')]

VIEWS = {
    'home': dict(size=(1920, 1080), direction=(.62, -1.0, .30), lens=50.0, roll_deg=-9.0, distance_factor=1.06, ship_shift=(0.0, -.05)),
    'home-tall': dict(size=(1080, 1920), direction=(.62, -.80, .34), lens=50.0, roll_deg=-52.0, distance_factor=1.05, ship_shift=(0.0, -.16)),
}
SUN_FROM_AFT_DEG, SUN_AZIMUTH_DEG, EXPOSURE_EV = 118.0, 224.0, 3.2
STAR_COUNT, STAR_SEED, STAR_DISTANCE_M = 900, 7, 2500.0


def corners_of_the_ship(s):
    from mathutils import Vector
    import drive_manifold
    import forward_shield
    import thermal_geometry
    aft = drive_manifold.stations(s)['exit']-6; bow = forward_shield.stations(s)['lance_tip_extended']; blade = thermal_geometry.blade_of(s)
    around = [(blade['aft_x_m'], blade['outer_radius_m']), (blade['aft_x_m']+blade['blade_length_m'], blade['outer_radius_m']),
              (aft, 14.0), (bow, forward_shield.stations(s)['shield_r'])]
    phases = [math.radians(s['prototype']['radiator_phase_deg']+360.0*k/s['radiators']['count']) for k in range(s['radiators']['count'])]
    points = [Vector((x, r*math.cos(a), r*math.sin(a))) for x, r in around[:2] for a in phases]
    points += [Vector((x, y, z)) for x, r in around[2:] for y, z in itertools.product((-r, r), (-r, r))]
    return Vector(((aft+bow)/2, 0, 0)), points


def add_stars(scene, camera):
    import bpy
    from mathutils import Vector
    rng = random.Random(STAR_SEED); quat = camera.rotation_euler.to_quaternion()
    half_x = math.tan(camera.data.angle_x/2)*STAR_DISTANCE_M*1.1; half_y = math.tan(camera.data.angle_y/2)*STAR_DISTANCE_M*1.1
    vertices, faces = [], []
    for _ in range(STAR_COUNT):
        centre = Vector((rng.uniform(-half_x, half_x), rng.uniform(-half_y, half_y), -STAR_DISTANCE_M)); r = .3+1.0*rng.random()**5
        first = len(vertices)
        vertices += [camera.location+quat@(centre+Vector((r*math.cos(k*math.pi/3), r*math.sin(k*math.pi/3), 0))) for k in range(6)]
        faces.append(tuple(range(first, first+6)))
    mesh = bpy.data.meshes.new('Home_Stars'); mesh.from_pydata(vertices, [], faces)
    material = bpy.data.materials.new('Home_Stars'); material.use_nodes = True
    node = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value = (0, 0, 0, 1); node.inputs['Emission Color'].default_value = (.8, .87, 1, 1)
    node.inputs['Emission Strength'].default_value = .9
    mesh.materials.append(material); stars = bpy.data.objects.new(mesh.name, mesh); scene.collection.objects.link(stars)
    stars.visible_shadow = stars.visible_diffuse = stars.visible_glossy = False


def stage(s, name, samples, scale):
    """The dressed ship, the sun, the stars and the camera of one view, in memory and ready to render."""
    import bpy
    from mathutils import Quaternion, Vector
    from common import pose_configuration
    from m8_exterior import sun_vector
    import hero_preview
    view = VIEWS[name]; width, height = view['size']
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/wayfarer'/(s['vehicle']['asset']+'.blend'))); scene = bpy.context.scene
    pose_configuration(s, 'COAST'); scene.frame_set(scene.frame_current)
    hero_preview.dress(s, functional=True, emit=False, grammar=True, wear=False)
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = samples; scene.cycles.use_denoising = True
    scene.cycles.seed = 0; scene.render.resolution_x, scene.render.resolution_y = round(width*scale), round(height*scale)
    scene.render.image_settings.file_format = 'PNG'; scene.world.use_nodes = True
    background = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    background.inputs['Color'].default_value = (0, 0, 0, 1); background.inputs['Strength'].default_value = 0.0
    look = s['look']['exterior']; light = bpy.data.lights.new('Home_Sun', 'SUN'); light.energy = look['sun_strength']
    light.angle = math.radians(look['sun_angular_deg']); sun = bpy.data.objects.new(light.name, light); scene.collection.objects.link(sun)
    sun.rotation_euler = (-sun_vector(SUN_FROM_AFT_DEG, SUN_AZIMUTH_DEG)).to_track_quat('-Z', 'Y').to_euler()
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.exposure = look['exposure_ev']+EXPOSURE_EV
    data = bpy.data.cameras.new('Home_Camera'); camera = bpy.data.objects.new(data.name, data); scene.collection.objects.link(camera)
    scene.camera = camera; data.lens = view['lens']; data.sensor_fit = 'HORIZONTAL'; data.clip_start, data.clip_end = .5, 6000
    focus, points = corners_of_the_ship(s); direction = Vector(view['direction']).normalized()
    quat = (-direction).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(view['roll_deg']))
    tan_x = data.sensor_width/2/data.lens; tan_y = tan_x*height/width
    local = [quat.inverted() @ (p-focus) for p in points]
    distance = view['distance_factor']*max(max(abs(p.x)/tan_x, abs(p.y)/tan_y)+p.z for p in local)
    camera.location = focus+direction*distance; camera.rotation_euler = quat.to_euler()
    data.shift_x, data.shift_y = view['ship_shift']
    bpy.context.view_layer.update(); add_stars(scene, camera)
    return scene


def render(out, views, samples, scale):
    import bpy
    from spec import load
    s = load(ROOT)[0]; out.mkdir(parents=True, exist_ok=True)
    for name in views:
        scene = stage(s, name, samples, scale)
        scene.render.filepath = str(out/f'{name}.png'); bpy.ops.render.render(write_still=True)
        print('WF_HOME_PICTURE', name, flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--out-dir', type=Path, required=True)
    ap.add_argument('--views', nargs='+', default=list(VIEWS), choices=VIEWS); ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--scale', type=float, default=1.0)
    a = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    render(a.out_dir if a.out_dir.is_absolute() else ROOT/a.out_dir, a.views, a.samples, a.scale)
