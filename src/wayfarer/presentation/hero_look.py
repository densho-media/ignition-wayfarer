"""The hero look ([look.hero]) in Blender: the same finishes, light, sky and tone mapping the Godot scenes (godot/scripts/hero_look.gd) and
the web pages (web/viewer/hero-look.js) use, for stills of the saved ship. Opens the saved assets in memory and saves nothing.

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/presentation/hero_look.py -- \
      --views '{"bow": [230, 110, 300, 0, 0, 0]}' --fov 35 --out-dir runs/hero-sheet/blender [--size 960] [--samples 24]

A view is the camera's place and its target in runtime axes (metres, +X bow, +Y dorsal), as the viewer's #cam bookmark writes them."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/presentation')]
import look
from common import apply_hero_finish, apply_look, pose_configuration
from hero_preview import hide_display_layers
import skin_cycles
from spec import load

STAR_MAP_WIDTH_PX = 8192
SURROUND_MAP_WIDTH_PX = 512


def from_runtime(v):
    return Vector((v[0], -v[2], v[1]))


def smoothstep(e0, e1, x):
    t = np.clip((x-e0)/(e1-e0), 0, 1)
    return t*t*(3-2*t)


def star_hash(p):
    """hero_hash of godot/shaders/hero_sky.gdshaderinc."""
    q = np.modf(p*np.array([.1031, .1130, .1379]))[0]
    q = q-np.floor(q)
    q = q+np.sum(q*(q[..., [1, 2, 0]]+33.33), axis=-1, keepdims=True)
    r = (q[..., 0]+q[..., 1])*q[..., 2]
    return r-np.floor(r)


def star_rows(d, hero):
    """hero_stars of godot/shaders/hero_sky.gdshaderinc for directions d (runtime axes)."""
    cell = np.floor(d*hero['star_cells'])
    present = star_hash(cell+7.0) >= .55
    out = np.zeros(d.shape, dtype=np.float32)
    c, d = cell[present], d[present]
    offset = np.stack([star_hash(c+19.0), star_hash(c+43.0), star_hash(c+71.0)], axis=-1)
    star = c+.25+.5*offset
    star /= np.linalg.norm(star, axis=-1, keepdims=True)
    magnitude = star_hash(c+101.0)**5
    size = hero['star_radius_rad']*(.7+.9*magnitude)
    glow = 1-smoothstep(.25*size, size, np.linalg.norm(d-star, axis=-1))
    warmth = star_hash(c+131.0)[:, None]
    tint = np.array([1, .82, .66])*(1-warmth)+np.array([.72, .84, 1])*warmth
    out[present] = tint*(glow*hero['star_energy']*(.1+.9*magnitude))[:, None]
    return out+np.array(hero['background'], dtype=np.float32)


def surround_rows(d, hero):
    """hero_surround of godot/shaders/hero_sky.gdshaderinc for directions d (runtime axes)."""
    toward = lambda v, power: np.clip(d@np.array(v), 0, None)[..., None]**power
    lift = smoothstep(.1, .9, .5+.5*d[..., 1])[..., None]
    dome = np.array([.05, .055, .065])*(1-lift)+np.array([.13, .14, .165])*lift
    return hero['sky_energy']*(dome+.4*toward([1, 0, 0], 2)+np.array([4.2, 3.9, 3.5])*toward(hero['sun_runtime'], 10)
                               + .6*np.array(hero['fill_color'])*toward(hero['fill_runtime'], 3))


def sky_image(name, width, rows, hero):
    height = width//2
    pixels = np.ones((height, width, 4), dtype=np.float32)
    angle = ((np.arange(width)+.5)/width-.5)*2*math.pi
    for first in range(0, height, 256):
        rise = ((np.arange(first, min(first+256, height))+.5)/height-.5)[:, None]*math.pi
        x, y, z = -np.cos(rise)*np.cos(angle), np.cos(rise)*np.sin(angle), np.broadcast_to(np.sin(rise), (rise.shape[0], width))
        pixels[first:first+256, :, :3] = rows(np.stack([x, z, -y], axis=-1), hero)
    image = bpy.data.images.new(name, width, height, float_buffer=True, is_data=True)
    image.pixels.foreach_set(pixels.ravel())
    return image


def light_scene(s, scene):
    """The hero sun, fill, starry sky and tone mapping; the camera sees the stars, every surface sees the soft surround."""
    hero = look.runtime_hero(s)
    for name, toward, color, energy in (('Hero_Sun', hero['sun_runtime'], hero['sun_color'], hero['sun_energy']),
                                        ('Hero_Fill', hero['fill_runtime'], hero['fill_color'], hero['fill_energy'])):
        sun = bpy.data.lights.new(name, 'SUN'); sun.energy = energy*math.pi; sun.color = color; sun.angle = math.radians(.53)
        lamp = bpy.data.objects.new(name, sun); scene.collection.objects.link(lamp)
        lamp.rotation_euler = (-from_runtime(toward)).to_track_quat('-Z', 'Y').to_euler()
    scene.world.use_nodes = True
    tree = scene.world.node_tree; tree.nodes.clear()
    skies = []
    for name, width, rows in (('Hero_Surround', SURROUND_MAP_WIDTH_PX, surround_rows), ('Hero_Stars', STAR_MAP_WIDTH_PX, star_rows)):
        texture = tree.nodes.new('ShaderNodeTexEnvironment'); texture.image = sky_image(name, width, rows, hero)
        sky = tree.nodes.new('ShaderNodeBackground'); tree.links.new(texture.outputs['Color'], sky.inputs['Color']); skies.append(sky)
    seen = tree.nodes.new('ShaderNodeLightPath'); mix = tree.nodes.new('ShaderNodeMixShader'); out = tree.nodes.new('ShaderNodeOutputWorld')
    tree.links.new(seen.outputs['Is Camera Ray'], mix.inputs[0])
    for i, sky in enumerate(skies):
        tree.links.new(sky.outputs['Background'], mix.inputs[1+i])
    tree.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'None'
    scene.view_settings.exposure = math.log2(hero['exposure'])


def dress(s):
    """The finishes the export bakes, and the display-only layers hidden."""
    apply_look(s); apply_hero_finish(s); hide_display_layers(s)


def render(views, fov_deg, out_dir, size, samples):
    s, *_ = load(ROOT)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/wayfarer'/(s['vehicle']['asset']+'.blend')))
    scene = bpy.context.scene
    pose_configuration(s, 'COAST'); dress(s); skin_cycles.apply(s, scene, ROOT); light_scene(s, scene)
    r = scene.render
    r.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = samples; scene.cycles.use_denoising = True; scene.cycles.seed = 0
    r.resolution_x, r.resolution_y, r.resolution_percentage = size, round(size*9/16), 100
    r.image_settings.file_format = 'PNG'; r.film_transparent = False
    data = bpy.data.cameras.new('Hero_Look'); camera = bpy.data.objects.new(data.name, data); scene.collection.objects.link(camera)
    data.sensor_fit = 'VERTICAL'; data.angle = math.radians(fov_deg); data.clip_start = .5; data.clip_end = 5000; scene.camera = camera
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, v in views.items():
        eye, target = from_runtime(v[:3]), from_runtime(v[3:])
        back = (eye-target).normalized(); right = Vector((0, 0, 1)).cross(back).normalized()
        camera.matrix_world = Matrix.Translation(eye) @ Matrix((right, back.cross(right), back)).transposed().to_4x4()
        r.filepath = str(out_dir/f'{name}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--views', type=json.loads, required=True); p.add_argument('--fov', type=float, default=35.0)
    p.add_argument('--out-dir', type=Path, required=True); p.add_argument('--size', type=int, default=960)
    p.add_argument('--samples', type=int, default=24)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    render(a.views, a.fov, a.out_dir.resolve(), a.size, a.samples)
