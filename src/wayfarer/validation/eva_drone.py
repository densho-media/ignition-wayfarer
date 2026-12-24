"""Checks of the EVA companion drone alone (docs/WAYFARER_EVA_SYSTEM.md "Visual refinement"): the parts build/eva_drone_detail.py adds keep
the clearances, the interfaces and the views, and the distance version is cheap and the same size. The drone docked to the suit is
validation/eva_system.py.

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/validation/eva_drone.py -- [--blend <file>]

Prints one JSON object and exits non-zero on a failed check.
"""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/presentation')]
import eva_system as ev
from eva_drone_detail import CAMERA_SOCKETS, FAR_COLLECTION
from eva_drone_preview import pose
from eva_geometry import OWNERS, overlap_names, plume_hits, world_mesh_bvh

ARM_POSES = ('stowed', 'ready', 'maintenance', 'assist')
THRUSTERS_SAFED = ('assist',)
WIDE_ASPECT = 16/9
FAR_TRIANGLES = 900
FAR_SURFACES = 3
FAR_SIZE_TOLERANCE_M = .012
PIXEL_RAD = math.radians(70.0)/1080
DOCK_GAP_M = ev.SUIT['dock_gap_m']


def drone_parts():
    return [o for o in bpy.data.collections['WAYFARER_EVA_DRONE'].all_objects if o.type == 'MESH' and o.get('eva_show') != 'cutaway']


def rooted(o, prefix):
    while o is not None:
        if o.name.startswith(prefix):
            return True
        o = o.parent
    return False


def triangles(o):
    o.data.calc_loop_triangles(); return len(o.data.loop_triangles)


def box(objects):
    pts = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]
    return [[f(p[i] for p in pts) for i in range(3)] for f in (min, max)]


def blocked_view(socket, bvh, fov_deg):
    """Share of a wide frame's sight lines that end on the drone itself, and on what."""
    m = socket.matrix_world; t = math.tan(math.radians(fov_deg)/2); names = {}; n = 0
    for i in range(33):
        for j in range(19):
            d = (m.to_3x3() @ Vector((t*WIDE_ASPECT*(i/16-1), 1, t*(j/9-1)))).normalized(); hit = bvh.ray_cast(m.translation, d, 3.0); n += 1
            if hit[0] is not None:
                k = OWNERS[id(bvh)][hit[2]]; names[k] = names.get(k, 0)+1
    return dict(share=round(sum(names.values())/n, 3), by=names)


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--blend', type=Path, default=ROOT/'assets/characters/WF_EVA_DRONE.blend'); a = ap.parse_args(argv)
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve())); rig = bpy.data.objects['RIG_EVA_DRONE']; info = json.loads(rig['eva_drone'])
    parts = drone_parts(); results = {}; report = {}
    def check(name, ok, value):
        results[name] = 'PASS' if ok else 'FAIL'; report[name] = value
    nozzles = [bpy.data.objects[n] for n in info['nozzles']]; arm_names = {n for v in info['arm_parts'].values() for n in v}
    is_arm = lambda o: o.name in arm_names or o.name.startswith(('ARM_', 'MARK_Arm')) or rooted(o, 'TOOL_')
    contacts = {}; plumes = {}; views = {}
    for name in ARM_POSES:
        pose(rig, name); graph = bpy.context.evaluated_depsgraph_get()
        still = [o for o in parts if not is_arm(o) and not o.name.startswith(('DRN_Tool_Slots', 'DOCK_'))]
        moving = {K: world_mesh_bvh([o for o in parts if o.name.startswith((f'ARM_{K}_', f'MARK_Arm_{K}'))], graph) for K in ev.ARMS}
        body = world_mesh_bvh(still, graph)
        hits = {K: overlap_names(b, body) for K, b in moving.items()}; hits['A_B'] = overlap_names(moving['A'], moving['B'])
        if any(hits.values()):
            contacts[name] = hits
        others = {p: world_mesh_bvh([o for o in parts if o.get('pod') == p], graph) for p in sorted({n['pod'] for n in nozzles})}
        others['REST'] = world_mesh_bvh([o for o in parts if not o.get('pod')], graph)
        hit = plume_hits(nozzles, others, graph, ev.P['plume_half_angle_deg'], ev.P['plume_check_m'])
        if hit and name not in THRUSTERS_SAFED:
            plumes[name] = hit
        everything = world_mesh_bvh(parts, graph)
        views[name] = {s: blocked_view(bpy.data.objects[s], everything, fov) for s, fov in CAMERA_SOCKETS.items()}
    check('arms_clear_of_the_body', not contacts, contacts or 'no contact')
    check('no_plume_core_on_the_drone', not plumes, plumes or 'no hit')
    check('camera_views_open', all(views['stowed'][s]['share'] == 0 for s in ('SOCKET_CAM_INSPECTION', 'SOCKET_CAM_DOCK')) and
          all(v['SOCKET_CAM_WRIST']['share'] < .25 for k, v in views.items() if k != 'stowed'), views)
    pose(rig, 'stowed')
    fittings = bpy.data.objects['DOCK_Drone_Face_Fittings']
    proud = max(-ev.SUIT['plss_rear_bulge_m']*min(1.0, (p.x/(ev.SUIT['plss_size_m'][0]/2*.97))**2)-p.z for p in (fittings.matrix_world @ v.co for v in fittings.data.vertices))
    check('dock_face_fittings_inside_the_gap', proud < DOCK_GAP_M/2, dict(proud_mm=round(proud*1000, 2), gap_mm=DOCK_GAP_M*1000))
    layout = json.loads((ROOT/'references/p1_eva_system.json').read_text())
    size = box(parts); wanted = layout['dimensions']['drone_local']; growth = [round(max(wanted['min'][i]-size[0][i], size[1][i]-wanted['max'][i])*1000, 1) for i in range(3)]
    check('envelope_kept', max(growth) <= 1.0, dict(growth_mm=growth, size_m=[round(size[1][i]-size[0][i], 3) for i in range(3)]))
    check('interfaces_kept', len(nozzles) == ev.PROP['nozzles'] and info['mass_model_kg'] == round(ev.budget()['drone_wet_kg'], 2) and
          not [o.name for o in parts if o.modifiers], dict(nozzles=len(nozzles), com_local=info['com_local'], mass_kg=info['mass_model_kg']))
    far = bpy.data.collections[FAR_COLLECTION].objects; near_size = box([o for o in parts if not o.name.startswith(('THR_Drone_Nozzles', 'TETHER_'))]); far_size = box(far)
    edges = [[round((far_size[k][i]-near_size[k][i])*1000, 1) for i in range(3)] for k in (0, 1)]; off = max(abs(near_size[k][i]-far_size[k][i]) for k in (0, 1) for i in range(3)); cost = dict(near=dict(objects=len(parts), surfaces=sum(len({p.material_index for p in o.data.polygons}) for o in parts),
             triangles=sum(map(triangles, parts))), far=dict(objects=len(far), surfaces=sum(len({p.material_index for p in o.data.polygons}) for o in far), triangles=sum(map(triangles, far))))
    check('far_version_cheap_and_true_to_size', cost['far']['objects'] == 1 and cost['far']['surfaces'] <= FAR_SURFACES and cost['far']['triangles'] <= FAR_TRIANGLES and off <= FAR_SIZE_TOLERANCE_M,
          dict(cost, size_error_mm=edges, one_pixel_at_m=round(off/PIXEL_RAD, 1)))
    print(json.dumps(dict(result='PASS' if set(results.values()) == {'PASS'} else 'FAIL', checks=results, report=report), indent=1), flush=True)
    if 'FAIL' in results.values():
        raise SystemExit(1)


if __name__ == '__main__':
    main()
