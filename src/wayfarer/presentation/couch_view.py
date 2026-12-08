"""FX-E11 the burn couch seen from inside: an equirectangular panorama from the eye of a crew member lying on a ring-sector burn couch
(Burn_Couch_1 of the habitation interior, the first placed sector), rendered from the saved vehicle with the S004 look. The Burn page uses it
as the room around its procedural couch, body and instruments. Saves nothing into an asset.

  /snap/bin/blender -b --factory-startup --python src/wayfarer/presentation/couch_view.py -- --out runs/couch-view [--size 2048] [--samples 64]

Sector frame (component files): +x toward the bow, deck at y = 0 and the overhead at y = -2.9 (spin 'up' is -y), z across the sector.
The eye is the production FX-C1 couch's BURN-pose eye (acceleration_couch.eye) placed in the Burn_Couch_1 block the way the generator
places the couch. That couch itself is hidden: the pages draw it, deployed, in front of the room. The panorama is rendered in the Burn
station's frame: the camera looks toward the bow with the head end up, so the page needs no rotation table. The room is the COAST model, so
the other couches stand stowed."""
from pathlib import Path
import argparse
import json
import sys
import bpy
from mathutils import Matrix, Vector
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'src/wayfarer'), str(ROOT / 'src/wayfarer/build')]
from common import apply_look, pose_configuration  # noqa: E402
from spec import load  # noqa: E402
import acceleration_couch  # noqa: E402
import habitat_interior  # noqa: E402


def eye_local(s):
    """The BURN-pose eye of the couch in the first Burn_Couch_1 block, in the sector frame (acceleration_couch.place's transform)."""
    b = next(q for f in s['sector_whitebox']['functions'] for q in habitat_interior.zones(s, f) if q['name'] == 'Burn_Couch_1')
    c = s['acceleration_couch']; ex, ey, ez = acceleration_couch.eye(s); (x0, _, z0), (_, y1, z1) = b['min'], b['max']
    return Vector((x0 + c['back_y_m'] + ey, y1 - c['foot_z_m'] + ez, (z0 + z1) / 2 + b.get('side', 1) * ex))


def couch_frame(index=0):
    """World matrix of the sector frame of the first placed Burn_Couch_1 (instance matrix x the component object's own matrix inverse)."""
    dg = bpy.context.evaluated_depsgraph_get()
    hits = []
    for inst in dg.object_instances:
        ob = inst.object
        if ob.name.split('.')[0] == 'Burn_Couch_1':
            src = bpy.data.objects.get(ob.name)
            own = src.matrix_world if src else Matrix()
            hits.append((inst.matrix_world.copy() @ own.inverted(), ob.name))
    if not hits:
        raise SystemExit('no Burn_Couch_1 in the vehicle')
    hits.sort(key=lambda h: (round(h[0].translation.x, 2), round(h[0].translation.y, 2), round(h[0].translation.z, 2)))
    return hits[index], len(hits)


def main():
    a = argparse.ArgumentParser(); a.add_argument('--out', type=Path, default=ROOT / 'runs/couch-view')
    a.add_argument('--size', type=int, default=2048); a.add_argument('--samples', type=int, default=64)
    a.add_argument('--placement', type=int, default=0, help='which placed couch, sorted by position (0 = most aft, lowest)')
    a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    s, *_ = load(ROOT)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer' / (s['vehicle']['asset'] + '.blend')))
    scene = bpy.context.scene; pose_configuration(s, 'COAST'); scene.frame_set(scene.frame_current)
    apply_look(s)
    (M, name), n = couch_frame(a.placement)
    EYE_LOCAL = eye_local(s)
    R = M.to_3x3().normalized()
    bow, head = (R @ Vector((1, 0, 0))).normalized(), (R @ Vector((0, -1, 0))).normalized()
    eye = M @ EYE_LOCAL
    cam = bpy.data.cameras.new('CAM_FX_COUCH_PANO'); cam.type = 'PANO'
    try:
        cam.panorama_type = 'EQUIRECTANGULAR'
    except AttributeError:
        cam.cycles.panorama_type = 'EQUIRECTANGULAR'
    cam.clip_start = 0.05; cam.clip_end = 400
    ob = bpy.data.objects.new('CAM_FX_COUCH_PANO', cam); scene.collection.objects.link(ob)
    # camera -Z looks at the bow, +Y toward the head: the station's 'up the body' view
    z = -bow; y = (head - head.dot(bow) * bow).normalized(); x = y.cross(z)
    ob.matrix_world = Matrix((x, y, z)).transposed().to_4x4(); ob.location = eye
    for o in bpy.data.objects:                       # review figures and helpers out of the room
        if o.name.startswith(('HUMAN_', 'Human_', 'Mannequin', 'REVIEW_', 'IND_')) or o.name.split('.')[0] == name.split('.')[0]:
            o.hide_render = True     # the figures, and the couch the eye lies on (every instance shares its mesh; the room has its mirror couch)
    scene.camera = ob
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = a.samples; scene.cycles.use_denoising = True; scene.cycles.seed = 0
    scene.view_settings.view_transform = 'AgX'; scene.render.resolution_x = a.size; scene.render.resolution_y = a.size // 2
    scene.render.image_settings.file_format = 'PNG'
    a.out.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(a.out / f'couch_pano_{a.placement}.png')
    bpy.ops.render.render(write_still=True)
    (a.out / f'couch_pano_{a.placement}.json').write_text(json.dumps({'couch': name, 'placements': n, 'eye_world': list(eye), 'bow': list(bow), 'head': list(head),
                                                       'eye_local': list(EYE_LOCAL), 'samples': a.samples, 'size': [a.size, a.size // 2]}, indent=1) + '\n')
    print('WF_COUCH_VIEW', a.out / 'couch_pano.png', name, n, flush=True)


main()
