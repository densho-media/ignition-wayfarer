"""The occupant of the web pages' acceleration couch: the newcomer in the crew suit, lying in the couch's BURN pose.

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/export/couch_crew.py -- --out <dir>/crew_couch.glb

The posed figure is written in the couch frame of web/engineering/couch-scene.js (x across, y out of the back, z from head to feet) with the
nodes Crew_Body (morph `breathe`, 0..1), Crew_Hand_L, Crew_Hand_R (each about its wrist) and Crew_Head (hidden for the person who looks out of
it). Joints, eye and side sticks come from src/wayfarer/acceleration_couch.py. Built by `workflow.py play-characters`, so the pages follow the
figure without a copy in the repository.
"""
import argparse
import math
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/components')]
import acceleration_couch as couch
import habitat_interior
import human
import human_system as hs
import spec

KEEP_FACES = .42
TEXTURE_PX = 1024
PALM_AHEAD_M = .085
PALM_ABOVE_M = .035
GRIP = .8
SPREAD_KNEE_M, SPREAD_ANKLE_M = .135, .13
BREATH_M = .016
COUCH_TO_BODY = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1)))        # couch x, y, z -> armature space (up +Z, front -Y)


def side_stick(s):
    bay = next(q for f in s['sector_whitebox']['functions'] for q in habitat_interior.zones(s, f) if q['zone'] == 'burn_couch')
    corners = next(c for name, _, c in couch.couch(s, 'burn', bay['max'][0]-bay['min'][0], bay['max'][2]-bay['min'][2]) if name == 'Stick_Grip_1')
    centre = [sum(c[k] for c in corners)/8 for k in range(3)]
    return abs(centre[0]), centre[1], centre[2]


def burn_frame(s, H):
    """The occupant's joints of acceleration_couch.body() as a source frame, hands on the side sticks, elbows on the rests."""
    b = couch.body(s, H); at = lambda x, yz: tuple(COUCH_TO_BODY @ Vector((x, *yz))); gx, gy, gz = side_stick(s)
    j = hs.ch.skeleton(hs.figure(H), hs.ch.STAND, at(0.0, b['hip']), hs.UP, hs.FORWARD,
                       hands={side: (at(sg*gx, (gy+PALM_ABOVE_M, gz-PALM_AHEAD_M)), tuple(COUCH_TO_BODY @ Vector((sg*.5, -.3, 0.0))))
                              for side, sg in (('right', -1), ('left', 1))})
    ankles, toes = {}, {}
    for side, sg in (('right', -1), ('left', 1)):
        ankles[side] = at(sg*SPREAD_ANKLE_M, b['ankle']); toes[side] = at(sg*SPREAD_ANKLE_M, b['toe'])
    hs.legs_to(j, H, ankles, tuple(COUCH_TO_BODY @ Vector((0.0, 1.0, 0.0))), hs.UP, toes)
    palm = tuple(COUCH_TO_BODY @ Vector((0.0, -1.0, 0.0)))
    return hs.frame_of(j, (0.0, 0.0, 0.0), (), GRIP, dict.fromkeys(hs.SIDES, palm))


def posed(rig, body, frame):
    solver = human.Solver(rig, hs.rest(max(v.co.z for v in body.data.vertices))); basis, _, _ = solver.solve(frame)
    rig.animation_data_clear()
    for name, m in basis.items():
        bone = rig.pose.bones[name]; bone.rotation_mode = 'QUATERNION'; bone.rotation_quaternion = m.to_quaternion()
        if name in ('Root', 'pelvis'):
            bone.location = m.translation
    bpy.context.view_layer.update()


def still(obj, name):
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.name = name
    me.transform(COUCH_TO_BODY.inverted().to_4x4() @ obj.matrix_world); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def bone_share(obj, bones):
    names = {g.index: g.name for g in obj.vertex_groups}
    return np.array([sum(e.weight for e in v.groups if names[e.group] in bones) for v in obj.data.vertices])


def part(source, name, keep, pivot=Vector((0, 0, 0))):
    o = source.copy(); o.data = source.data.copy(); o.name = o.data.name = name; bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.index]], context='FACES'); bm.to_mesh(o.data); bm.free()
    o.data.transform(Matrix.Translation(-pivot)); o.location = pivot
    return o


def thin(o):
    m = o.modifiers.new('thin', 'DECIMATE'); m.ratio = KEEP_FACES; m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)


def breathe(o, s, H):
    """A morph that lifts the front of the chest away from the couch."""
    b = couch.body(s, H); o.shape_key_add(name='Basis'); key = o.shape_key_add(name='breathe')
    chest_z = b['hip'][1]-.36; reach = lambda x, half: max(0.0, 1-(x/half)**2)
    for v, k in zip(o.data.vertices, key.data):
        w = reach(v.co.x, .20)*reach(v.co.z-chest_z, .24)*max(0.0, v.normal.y)
        k.co = v.co+Vector((0.0, BREATH_M*w, 0.0))


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); args = ap.parse_args(argv)
    s = spec.load()[0]; who = hs.load(ROOT)['locomotion']['player'].upper()
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/characters'/f'WF_CHAR_HUMAN_{who}.blend'))
    rig = bpy.data.objects[f'CHAR_{who}']; worn = {n: bpy.data.objects[f'CHAR_{who}_{n}'] for n in ('Body', 'Eyes')}
    H = max(v.co.z for v in worn['Body'].data.vertices); P = hs.proportions({b.name: (tuple(b.head_local), tuple(b.tail_local)) for b in rig.data.bones}, H)
    saved = dict(hs.ch.P); hs.ch.P.update(P)
    try:
        posed(rig, worn['Body'], burn_frame(s, H))
    finally:
        hs.ch.P.clear(); hs.ch.P.update(saved)
    wrist = {x: COUCH_TO_BODY.inverted() @ rig.pose.bones[f'hand_{x}'].head for x in 'lr'}
    body = still(worn['Body'], 'posed'); eyes = still(worn['Eyes'], 'posed_eyes')
    fingers = {x: {b for b in hs.BONES if b.endswith(f'_{x}') and b.split('_')[0] in ('hand', *human.FINGER_CURL_DEG)} for x in 'lr'}
    face_of = lambda share: [np.mean([share[i] for i in p.vertices]) > .5 for p in body.data.polygons]
    hand = {x: np.array(face_of(bone_share(worn['Body'], fingers[x]))) for x in 'lr'}
    head = np.array(face_of(bone_share(worn['Body'], {'head', 'neck_01'}))); torso = ~(head | hand['l'] | hand['r'])
    parts = [part(body, 'Crew_Body', torso), part(body, 'Crew_Hand_L', hand['l'], wrist['l']), part(body, 'Crew_Hand_R', hand['r'], wrist['r']),
             part(body, 'Crew_Head', head)]
    for o in parts:
        thin(o)
    with bpy.context.temp_override(active_object=parts[3], selected_editable_objects=[parts[3], eyes]):
        bpy.ops.object.join()
    breathe(parts[0], s, H)
    for image in {n.image for m in parts[0].data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'}:
        image.scale(TEXTURE_PX, TEXTURE_PX)
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(args.out), export_format='GLB', use_selection=True, export_yup=False, export_animations=False, export_skins=False,
                              export_morph=True, export_morph_normal=False, export_image_format='JPEG', export_image_quality=82, export_extras=False)
    print('WF_COUCH_CREW', {o.name: len(o.data.polygons) for o in parts}, args.out.stat().st_size, flush=True)


if __name__ == '__main__':
    main()
