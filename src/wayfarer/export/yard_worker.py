"""The suited worker of the Luna Yard visit (web/engineering/yard-scene.js): today's EVA suit as two still figures for the web page.

  blender --background --factory-startup --python-exit-code 1 --python src/wayfarer/export/yard_worker.py -- --out <dir>/yard_worker.glb

Worker_Fitter holds a power driver at the installation bay and is seen from a few metres; Worker_Crew stands with free hands and is repeated
at every other workplace. Both stand at the origin, +Y up, facing -Z. The shapes come from assets/characters/WF_EVA_INSTRUCTOR.blend with the
faces nobody can see from outside removed; the suit's colours travel as vertex colours, so the file holds no picture. The visor is drawn as
sunlight glass, therefore no face is exported. Built by `workflow.py play-characters`, so the page follows the suit without a copy in the
repository.
"""
import argparse
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/components')]
import characters as ch
import eva_suit as es
import eva_geometry as shapes
import human
import human_system as hs

WEARER = 'INSTRUCTOR'
FIGURES = {'Worker_Fitter': dict(triangles=24_000, lettering=True), 'Worker_Crew': dict(triangles=8_000, lettering=False)}
UP, FORWARD = (0.0, 0.0, 1.0), (0.0, -1.0, 0.0)
HAND_AT_WORK = (-.18, -.52, 1.09)
PALM_FROM_WRIST_M = .085
PALM_FACES = Vector((1.0, 0.0, 0.0))
FIST_RADIUS_M = .035
DRIVER_HAND_GRIP = .85
INSIDE_THE_HELMET = ('_Head', '_Eyes')
LETTERING = ('_Role', '_ShipName', '_Label')
GLASS = {'WF_EVA_Visor_Polycarbonate': (.16, .10, .035), 'WF_EVA_Sensor_Lens': (.01, .012, .015), 'WF_EVA_Display_Glass': (.01, .016, .02)}
SEEN_FROM = 24
NEAR_CORNER = .9
SHARP_EDGE_DEG = 42
COLOUR_STEP = .02


def working_frame(H, data, proportions):
    """Both boots in the foot restraint, the right hand round the driver's grip, the left arm free as the pressurised sleeve holds it."""
    saved = dict(ch.P); es.ELBOW_LIMIT[0] = data['mobility']['elbow_max_deg']
    try:
        ch.P.update(proportions)
        right = ch.frame(UP, FORWARD)[0]; hip = es._mag_hip(H, .012); pose = dict(ch.STAND, trunk=6.0, head=-10.0, knee=(6.0, 6.0), arms=es.SUIT_ARMS)
        wrist = (HAND_AT_WORK[0], HAND_AT_WORK[1]+PALM_FROM_WRIST_M, HAND_AT_WORK[2])
        reach = es.suit_reach(H, pose, hip, UP, FORWARD, {'right': (wrist, (-.6, .3, -.75))})
        joints = ch.skeleton(hs.figure(H), pose, hip, UP, FORWARD, hands=reach)
        joints = hs.legs_to(joints, H, es._mag_ankles(H, right, dict.fromkeys(hs.SIDES, (0.0, 0.0))), FORWARD, UP)
        return hs.frame_of(joints, (0.0, 0.0, 0.0), ('foot_right', 'foot_left'), {'right': DRIVER_HAND_GRIP, 'left': hs.RELAXED}, {'right': tuple(PALM_FACES)}), hs.rest(H)
    finally:
        ch.P.clear(); ch.P.update(saved)


def hold(rig, frame, rest):
    """Pose the rig; human.Solver turns the calf of the side whose palm is turned, so the legs come from the same frame without palms."""
    solver = human.Solver(rig, rest, hinge_elbows=True); basis, _, _ = solver.solve(frame); level, _, _ = solver.solve(dict(frame, palms={}))
    basis.update({name: matrix for name, matrix in level.items() if name.split('_')[0] in ('calf', 'foot', 'ball')})
    rig.animation_data.action = None
    for name, matrix in basis.items():
        bone = rig.pose.bones[name]; bone.rotation_mode = 'QUATERNION'; bone.rotation_quaternion = matrix.to_quaternion()
        if name in ('Root', 'pelvis'):
            bone.location = matrix.translation
    bpy.context.view_layer.update()


def driver_in_hand(rig):
    """The power driver, its pistol grip in the right glove and its bit toward the work."""
    amber, dark, steel = (shapes.mat(f'Driver_{n}', rgb) for n, rgb in (('Amber', (.81, .48, .10)), ('Dark', (.10, .11, .12)), ('Steel', (.52, .53, .54))))
    palm = rig.pose.bones['hand_r'].matrix @ Vector((0.0, PALM_FROM_WRIST_M, 0.0))+PALM_FACES*FIST_RADIUS_M; at = lambda ahead, above: palm+Vector((0.0, -ahead, above))
    return [shapes.cyl('Driver_Grip', at(-.005, -.075), at(.015, .075), .019, dark, 14), shapes.bx('Driver_Battery', at(-.005, -.10), (.036, .055, .026), dark),
            shapes.cyl('Driver_Body', at(-.10, .115), at(.13, .115), .047, amber, 20), shapes.cyl('Driver_Cap', at(-.125, .115), at(-.10, .115), .032, dark, 20, .047),
            shapes.cyl('Driver_Gearbox', at(.13, .115), at(.21, .115), .040, dark, 20, .026), shapes.cyl('Driver_Bit', at(.21, .115), at(.34, .115), .010, steel, 10)]


def stand(rig):
    action = bpy.data.actions['eva_mag_stand']; rig.animation_data.action = action
    if action.slots:
        rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(0); bpy.context.view_layer.update()


def surface_colour(material):
    if material.name in GLASS:
        return GLASS[material.name], True
    shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    return tuple(shader.inputs['Base Color'].default_value)[:3], False


def zone_colours(mesh):
    zone = mesh.color_attributes.get('wf_zone')
    if zone is None:
        return None
    values = np.empty(len(zone.data)*4, np.float32); zone.data.foreach_get('color', values); values = values.reshape(-1, 4)[:, :3]
    if zone.domain == 'CORNER':
        return values
    corner = np.empty(len(mesh.loops), np.int32); mesh.loops.foreach_get('vertex_index', corner)
    return values[corner]


def gathered(parts):
    """The evaluated parts as one triangle soup in the figure's own frame: corner positions, corner colours and which triangles are glass."""
    graph = bpy.context.evaluated_depsgraph_get(); points, colours, glass = [], [], []
    for part in parts:
        evaluated = part.evaluated_get(graph); mesh = evaluated.to_mesh(); mesh.calc_loop_triangles(); count = len(mesh.loop_triangles)
        loops = np.empty(count*3, np.int32); mesh.loop_triangles.foreach_get('loops', loops)
        vertices = np.empty(count*3, np.int32); mesh.loop_triangles.foreach_get('vertices', vertices)
        slots = np.empty(count, np.int32); mesh.loop_triangles.foreach_get('material_index', slots)
        where = np.empty(len(mesh.vertices)*3, np.float32); mesh.vertices.foreach_get('co', where)
        to_world = np.array(evaluated.matrix_world); where = where.reshape(-1, 3) @ to_world[:3, :3].T+to_world[:3, 3]
        surfaces = [surface_colour(m) for m in evaluated.data.materials]
        colour = np.array([s[0] for s in surfaces], np.float32)[slots].repeat(3, axis=0); zones = zone_colours(mesh)
        if zones is not None:
            linked = np.array([m.node_tree.nodes and next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].is_linked
                               for m in evaluated.data.materials])[slots].repeat(3)
            colour[linked] = zones[loops][linked]
        points.append(where[vertices]); colours.append(colour); glass.append(np.array([s[1] for s in surfaces])[slots])
        evaluated.to_mesh_clear()
    return np.concatenate(points), np.concatenate(colours), np.concatenate(glass)


def directions(count):
    golden = math.pi*(3-math.sqrt(5)); heights = [1-2*(k+.5)/count for k in range(count)]
    return [Vector((math.sqrt(1-z*z)*math.cos(golden*k), math.sqrt(1-z*z)*math.sin(golden*k), z)) for k, z in enumerate(heights)]


def seen_from_outside(points):
    """Which triangles have a free line of sight to the outside from their middle or from near a corner, on the side they face."""
    corners = points.reshape(-1, 3, 3); middle = corners.mean(axis=1)
    normal = np.cross(corners[:, 1]-corners[:, 0], corners[:, 2]-corners[:, 0]); normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    tree = BVHTree.FromPolygons([tuple(p) for p in points], [(3*k, 3*k+1, 3*k+2) for k in range(len(corners))], all_triangles=True)
    views = directions(SEEN_FROM); toward = np.array(views); seen = np.zeros(len(corners), bool)
    for k, facing in enumerate(normal):
        cosines = toward @ facing; outward = [views[i] for i in np.argsort(-cosines) if cosines[i] > .05]
        spots = (middle[k], *(corners[k]*NEAR_CORNER+middle[k]*(1-NEAR_CORNER)))
        seen[k] = any(tree.ray_cast(Vector(spot+facing*2e-4), view)[0] is None for spot in spots for view in outward)
    return seen


def colour_borders(form):
    """The edges between two colours: cut open, they keep their line when the mesh is thinned."""
    colour = form.loops.layers.float_color['Color']; tone = lambda face: Vector(face.loops[0][colour][:3])
    return [e for e in form.edges if len(e.link_faces) == 2 and (tone(e.link_faces[0])-tone(e.link_faces[1])).length > COLOUR_STEP]


def figure_mesh(name, points, colours, glass, materials, triangles):
    mesh = bpy.data.meshes.new(name); mesh.from_pydata([tuple(p) for p in points], [], [(3*k, 3*k+1, 3*k+2) for k in range(len(points)//3)])
    for material in materials:
        mesh.materials.append(material)
    mesh.polygons.foreach_set('material_index', glass.astype(np.int32))
    layer = mesh.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER'); layer.data.foreach_set('color', np.c_[colours, np.ones(len(colours))].astype(np.float32).ravel())
    mesh.color_attributes.active_color = layer
    form = bmesh.new(); form.from_mesh(mesh); bmesh.ops.remove_doubles(form, verts=form.verts, dist=2e-5)
    bmesh.ops.split_edges(form, edges=colour_borders(form)); form.to_mesh(mesh); form.free()
    figure = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(figure); bpy.context.view_layer.objects.active = figure
    thinner = figure.modifiers.new('thin', 'DECIMATE'); thinner.ratio = min(1.0, triangles/len(mesh.polygons)); thinner.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=thinner.name)
    figure.data.shade_smooth(); figure.data.set_sharp_from_angle(angle=math.radians(SHARP_EDGE_DEG))
    figure.data.transform(Matrix.Rotation(math.pi, 4, 'Z')); return figure


def worker_materials():
    made = []
    for name, roughness, metallic in (('Worker_Suit', .68, 0.0), ('Worker_Glass', .16, .55)):
        material = bpy.data.materials.new(name); material.use_nodes = True; nodes = material.node_tree
        shader = next(n for n in nodes.nodes if n.type == 'BSDF_PRINCIPLED'); shader.inputs['Roughness'].default_value = roughness; shader.inputs['Metallic'].default_value = metallic
        colour = nodes.nodes.new('ShaderNodeVertexColor'); colour.layer_name = 'Color'; nodes.links.new(colour.outputs['Color'], shader.inputs['Base Color'])
        material.use_backface_culling = True; made.append(material)
    return made


def main():
    argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); args = ap.parse_args(argv)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/characters'/f'WF_EVA_{WEARER}.blend'))
    suit = list(bpy.data.collections['WAYFARER_EVA_Y155'].all_objects); rig = next(o for o in suit if o.type == 'ARMATURE')
    body = next(o for o in suit if o.get('eva_role') == 'validation_body')
    worn = [o for o in suit if o.type == 'MESH' and o is not body and o.get('eva_show') == 'always' and not o.name.endswith(INSIDE_THE_HELMET)]
    for part in (rig, *worn):
        part.hide_viewport = False; part.hide_set(False)
    for track in rig.animation_data.nla_tracks:
        track.mute = True
    stature = max(v.co.z for v in body.data.vertices)
    proportions = hs.proportions({b.name: (tuple(b.head_local), tuple(b.tail_local)) for b in rig.data.bones}, stature)
    frame, rest = working_frame(stature, es.load(ROOT), proportions)
    materials = worker_materials(); figures = []
    for name, wanted in FIGURES.items():
        hold(rig, frame, rest) if name == 'Worker_Fitter' else stand(rig)
        held = driver_in_hand(rig) if name == 'Worker_Fitter' else []; bpy.context.view_layer.update()
        points, colours, glass = gathered([o for o in worn if wanted['lettering'] or not o.name.endswith(LETTERING)]+held)
        points[:, 2] -= points[:, 2].min(); seen = seen_from_outside(points); corner = seen.repeat(3)
        figures.append(figure_mesh(name, points[corner], colours[corner], glass[seen], materials, wanted['triangles']))
        print('WF_YARD_WORKER', name, f'{len(points)//3} triangles, {int(seen.sum())} in sight, {len(figures[-1].data.polygons)} kept', flush=True)
    bpy.ops.object.select_all(action='DESELECT')
    for figure in figures:
        figure.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(args.out), export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_skins=False,
                              export_morph=False, export_extras=False, export_texcoords=False, export_vertex_color='ACTIVE', export_draco_mesh_compression_enable=True,
                              export_draco_mesh_compression_level=7, export_draco_position_quantization=12, export_draco_normal_quantization=9,
                              export_draco_color_quantization=8)
    print('WF_YARD_WORKER', args.out.stat().st_size, 'bytes', flush=True)


if __name__ == '__main__':
    main()
