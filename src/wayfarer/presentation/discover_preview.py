"""Discover's life-aboard pictures (docs/WOS.md section 6): the characters of the walk and the spacewalk in the saved ship.

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/presentation/discover_preview.py -- \
      [--views crew_inside eva_outside] [--out-dir runs/wos-thumbs/discover] [--size 720] [--samples 64]

crew_inside: the newcomer (the visitor's body in the walk) and the instructor in their outfits ([outfit.*] of data/characters.toml) in
the ring-A habitation aisle, posed standing by the shared solver, the S004 look applied; the induction stops' own camera rule (eye height
in the aisle). eva_outside: the instructor in the WAYFARER_EVA_Y155 suit in its mag-boot stance on a tank-farm fuel tank on the sunlit
side, the companion drone beside the shoulder, under the COAST exterior look (hero_preview.dress, one sun). Opens the saved
assets in memory and saves nothing. Display only: no clearance, fit or pressure check (validation/human_fit.py, workflow.py eva)."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/presentation')]
import characters as ch
import crew_transfer
import human_entry as he
import human_system as hs
from common import apply_look, pose_configuration, pose_transfer
from human import Solver, local_frame
from spec import load

VIEWS = ('crew_inside', 'eva_outside')
ASPECT = 8/9                                    # two pictures side by side fill Discover's 16:9 chapter frame

# Sector frame of ring A's habitation sector (crew_transfer.sector_point): x along the aisle, y down from the deck, z across it.
CREW_CAMERA = dict(eye=(1.45, -1.5, .12), target=(-1.2, -.95, -.02), lens=21.0)
CREW_STAGING = {
    'newcomer': dict(sole=(-.25, 0.0, .2), facing=(.9, 0.0, -.5), lift_hand=None),
    'instructor': dict(sole=(-1.35, 0.0, -.3), facing=(.7, 0.0, .7), lift_hand='left'),
}
# Vehicle frame: where the suit stands (station x, roll from dorsal toward -Y, facing); the camera and the drone (right, up, forward of
# the soles) are picture choices, not an EVA procedure.
EVA_HULL = dict(x=92.0, roll_deg=40.0, facing=(1.0, 0.0, 0.0))
EVA_CAMERA = dict(front=2.8, side=1.5, height=1.1, lens=24.0, aim_behind=1.0)
DRONE_OFFSET = (1.0, 1.35, .45)
DRONE_YAW_DEG = 120.0
SUIT_POSE = ('eva_mag_stand', 1)


def look_at(obj, eye, target, up):
    z = (Vector(eye)-Vector(target)).normalized(); x = Vector(up).cross(z).normalized(); y = z.cross(x)
    obj.matrix_world = Matrix.Translation(eye) @ Matrix((x, y, z)).transposed().to_4x4()


def camera(scene, eye, target, up, lens):
    data = bpy.data.cameras.new('Discover_Camera'); data.lens = lens; data.clip_start = .03; data.clip_end = 900
    obj = bpy.data.objects.new(data.name, data); scene.collection.objects.link(obj); look_at(obj, eye, target, up); scene.camera = obj
    return obj


def hide_scale_guides():
    for o in bpy.data.objects:
        if o.name.startswith('Human_') or o.get('kind') == 'scale_reference':
            o.hide_render = True


def human(who):
    """Append the built MPFB character (workflow.py characters) without its actions; returns its rig."""
    src = ROOT/'assets/characters'/f'WF_CHAR_HUMAN_{who.upper()}.blend'
    with bpy.data.libraries.load(str(src), link=False) as (have, want):
        want.objects = [n for n in have.objects if n.startswith(f'CHAR_{who.upper()}')]
    coll = bpy.data.collections.new(f'DISCOVER_{who}'); bpy.context.scene.collection.children.link(coll)
    for o in want.objects:
        coll.objects.link(o)
    rig = bpy.data.objects[f'CHAR_{who.upper()}']; rig.animation_data_create(); rig.animation_data.action = None
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    return rig


def stand(rig, sole, up, forward, hand=None):
    """Pose the rig standing with its soles at `sole`, body axis `up`, facing `forward` (vehicle frame), the shared solver doing the joints;
    `hand` ('left' or 'right') held forward at waist height."""
    meshes = [o for o in rig.children if o.type == 'MESH']; b = rig.data.bones
    H = max(v.co.z for o in meshes for v in o.data.vertices)
    saved = dict(ch.P); ch.P.update(hs.proportions({x.name: (tuple(x.head_local), tuple(x.tail_local)) for x in b}, H))
    try:
        up = Vector(up).normalized(); fwd = (Vector(forward)-up*Vector(forward).dot(up)).normalized(); right = fwd.cross(up)
        hip = Vector(sole)+up*b['thigh_l'].head_local.z
        hands = None
        if hand:
            side = right if hand == 'right' else -right
            palm = hip+up*(.28*H/1.75)+fwd*.36+side*.16
            hands = {hand: (tuple(palm), tuple(fwd))}
        j = ch.skeleton(hs.figure(H), ch.STAND, tuple(hip), tuple(up), tuple(fwd), hands=hands)
        frame = hs.frame_of(j, tuple(sole), ())
        solver = Solver(rig, hs.rest(H))
        R, loc = local_frame(frame, tuple(up), tuple(fwd)); rig.matrix_world = R
        basis, _, _ = solver.solve(loc)
    finally:
        ch.P.clear(); ch.P.update(saved)
    for name, m in basis.items():
        pb = rig.pose.bones[name]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = m.to_quaternion()
        if name in ('Root', 'pelvis'):
            pb.location = m.translation
    bpy.context.view_layer.update()


def render_settings(scene, size, samples):
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = samples; scene.cycles.use_denoising = True
    scene.cycles.seed = 0; scene.render.resolution_x = size; scene.render.resolution_y = round(size/ASPECT)
    scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = 'PNG'; scene.render.film_transparent = False


def sun(scene, direction, energy, angle_deg=2.0, name='Discover_Sun'):
    data = bpy.data.lights.new(name, 'SUN'); data.energy = energy; data.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, data); scene.collection.objects.link(obj)
    obj.rotation_euler = (-Vector(direction)).to_track_quat('-Z', 'Y').to_euler()
    return obj


def crew_inside(s, size, samples, out):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/wayfarer'/(s['vehicle']['asset']+'.blend')))
    scene = bpy.context.scene; pose_configuration(s, 'DOCKED'); pose_transfer(s, 1.0); scene.frame_set(scene.frame_current)
    hide_scale_guides(); apply_look(s); scene.view_settings.view_transform = 'AgX'
    render_settings(scene, size, samples)
    scene.world.use_nodes = True; bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (.02, .025, .035, 1); bg.inputs['Strength'].default_value = .4
    rot, _, angles = he.vestibule_station(s, s['induction']['ring'])
    k = s['habitat_ring']['sector_functions'].index('HABITATION')+1
    point = lambda v: Vector(he.at_index(rot, crew_transfer.sector_point(s, angles[k], v)))
    up = (point((0, -1, 0))-point((0, 0, 0))).normalized()
    direction = lambda v: point(v)-point((0, 0, 0))
    for who, q in CREW_STAGING.items():
        stand(human(who), point(q['sole']), up, direction(q['facing']), q['lift_hand'])
    c = CREW_CAMERA; camera(scene, point(c['eye']), point(c['target']), up, c['lens'])
    scene.render.filepath = str(out/'crew_inside.png'); bpy.ops.render.render(write_still=True)


def eva_pair():
    """Append the suited instructor (WF_EVA_INSTRUCTOR, held at SUIT_POSE) and the drone (WF_EVA_DRONE, arms stowed) as built by
    workflow.py eva or play-characters; returns their rigs. The drone's loose tools ride with its rig."""
    rigs = {}
    for key, name, path in (('suit', 'WAYFARER_EVA_Y155', 'WF_EVA_INSTRUCTOR'), ('drone', 'WAYFARER_EVA_DRONE', 'WF_EVA_DRONE')):
        with bpy.data.libraries.load(str(ROOT/'assets/characters'/f'{path}.blend'), link=False) as (have, want):
            want.collections = [c for c in have.collections if c == name]
        coll = want.collections[0]; bpy.context.scene.collection.children.link(coll)
        for child in coll.children_recursive:
            if child.name.endswith('_CUTAWAY'):
                child.hide_render = True
        objs = list(coll.all_objects); rig = next(o for o in objs if o.type == 'ARMATURE' and o.parent is None)
        for o in objs:
            if o.parent is None and o is not rig:
                o.parent = rig
        rigs[key] = rig
    pose(rigs['suit'], *SUIT_POSE)
    return rigs


def lowest(rig, origin, up):
    """How far above `origin` along `up` the rig's lowest evaluated vertex lies (the boot soles in a standing pose)."""
    bpy.context.view_layer.update(); graph = bpy.context.evaluated_depsgraph_get(); low = math.inf
    for o in rig.children_recursive:
        if o.type == 'MESH' and not o.hide_render:
            e = o.evaluated_get(graph); m = e.to_mesh(); mw = e.matrix_world
            low = min([low, *((mw @ v.co - origin).dot(up) for v in m.vertices)]); e.to_mesh_clear()
    return low


def pose(rig, action, frame):
    """Hold one frame of a clip the rig carries (its NLA tracks muted)."""
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    act = bpy.data.actions[action]; rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()


def hull_point(x, roll_deg):
    """Where a ray from far outboard at station x and roll angle (0 = dorsal +Z) first meets the ship: the point and the surface normal."""
    a = math.radians(roll_deg); radial = Vector((0, -math.sin(a), math.cos(a))); start = Vector((x, 0, 0))+radial*120
    graph = bpy.context.evaluated_depsgraph_get()
    while True:
        hit, at, normal, _, obj, _ = bpy.context.scene.ray_cast(graph, start, -radial)
        if not hit or (at-Vector((x, 0, 0))).dot(radial) <= 0:
            raise RuntimeError(f'no hull at x {x} roll {roll_deg}')
        if not obj.hide_render and obj.visible_camera and not obj.get('kind') == 'scale_reference':
            print(f'WF_DISCOVER hull {obj.name} at {tuple(round(c, 2) for c in at)}', flush=True)
            return at, normal if normal.dot(radial) > 0 else -normal
        start = at-radial*.001


def eva_outside(s, size, samples, out):
    import hero_preview
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/wayfarer'/(s['vehicle']['asset']+'.blend')))
    scene = bpy.context.scene; pose_configuration(s, 'COAST'); hide_scale_guides()
    e = hero_preview.dress(s, emit=False, grammar=True); x = s['look']['exterior']
    render_settings(scene, size, samples); scene.view_settings.view_transform = 'AgX'; scene.view_settings.exposure = x['exposure_ev']
    scene.world.use_nodes = True; bg = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0, 0, 0, 1); bg.inputs['Strength'].default_value = 0.0
    sun(scene, e['sun'], e['sun_strength'], x['sun_angular_deg'])
    bpy.context.view_layer.update()
    h = EVA_HULL; sole, normal = hull_point(h['x'], h['roll_deg'])
    up = normal.normalized(); fwd = Vector(h['facing']); fwd = (fwd-up*fwd.dot(up)).normalized(); right = fwd.cross(up)
    pair = eva_pair()
    # The suit rig stands Z-up facing -Y in its file (MPFB); the drone's body frame follows the same convention at the follow offset.
    R = Matrix((-right, -fwd, up)).transposed().to_4x4()
    pair['suit'].matrix_world = Matrix.Translation(sole) @ R
    pair['suit'].matrix_world = Matrix.Translation(-up*lowest(pair['suit'], sole, up)) @ pair['suit'].matrix_world
    dx, dy, dz = DRONE_OFFSET
    pair['drone'].matrix_world = Matrix.Translation(sole+right*dx+up*dy+fwd*dz) @ Matrix.Rotation(math.radians(DRONE_YAW_DEG), 4, up) @ R
    c = EVA_CAMERA
    eye = sole+fwd*c['front']+right*c['side']+up*c['height']
    camera(scene, eye, sole+up*1.0-fwd*c['aim_behind'], up, c['lens'])
    scene.render.filepath = str(out/'eva_outside.png'); bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--views', nargs='+', default=list(VIEWS), choices=VIEWS)
    ap.add_argument('--out-dir', type=Path, default=ROOT/'runs/wos-thumbs/discover'); ap.add_argument('--size', type=int, default=720)
    ap.add_argument('--samples', type=int, default=64)
    a = ap.parse_args(argv); a.out_dir.mkdir(parents=True, exist_ok=True); s = load(ROOT)[0]
    for view in a.views:
        {'crew_inside': crew_inside, 'eva_outside': eva_outside}[view](s, a.size, a.samples, a.out_dir)
        print(f'WF_DISCOVER {view}', flush=True)


if __name__ == '__main__':
    main()
