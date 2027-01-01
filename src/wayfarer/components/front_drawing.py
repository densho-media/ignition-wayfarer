"""Draws the front protection of the domed Bow Shield (issues 90, 91, 95 and 96): neck, lances, carried layers with their closed plates, the arms with the
dust guns and the plate magazine. Equal parts share one mesh."""
import math
import bpy
from mathutils import Matrix, Vector
from common import cylinder_mesh, cut, empty, line, loft, material, mesh, ring, tag
import dust_guns
import forward_shield as fsh
import front_arms
import front_facing
import front_lances
import plate_magazine

LANCE_NOTE = '[ENGINEERING_FLEXIBLE] Telescoping Dust Lance: carries the front layers and turns only charged matter; neutral dust is not diverted. Sizes PROTOTYPE (lab/studies/front-protection).'


def shared_mesh(name, vertices, faces, mat, smooth_deg=35.0):
    data = bpy.data.meshes.new(name); data.from_pydata(vertices, [], faces); data.update(); data.materials.append(mat)
    data.shade_smooth(); data.set_sharp_from_angle(angle=math.radians(smooth_deg))
    return data


def place(c, name, data, kind, parent=None, location=(0.0, 0.0, 0.0), turn=0.0):
    obj = bpy.data.objects.new(name, data); c.objects.link(obj); obj.location = location; obj.rotation_euler.x = turn
    if parent is not None:
        obj.parent = parent
    return tag(obj, name, kind)


def neck(c, s, mark, skin, structure):
    st = fsh.stations(s); q = fsh.shield_neck(s); t = s['hull']['shell_thickness_m']; r = q['radius']
    obj = loft(c, 'Shield_Neck', [(q['x0'], r), (q['x1'], r), (q['x1'], r-t), (q['x0'], r-t), (q['x0'], r)], skin, caps=False, segments=96, kind='shield_neck')
    mounts = fsh.mount_struts(s)
    cut(obj, [((m['x'], (r-1)*math.cos(m['theta']), (r-1)*math.sin(m['theta'])), (m['x'], (r+1)*math.cos(m['theta']), (r+1)*math.sin(m['theta'])), m['radius']+fsh.clearance(s)) for m in mounts])
    mark(obj, 'OPEN', 'bow_form', 'shield_neck', '[ENGINEERING_FLEXIBLE] Unpressurised tube between the hull and the raised nose of the shield; skin and joints PROTOTYPE.')
    cage = fsh.neck_cage(s); note = '[ENGINEERING_FLEXIBLE] Frame round the shield neck: carries the sector ties to the raised truss; sizing OPEN.'
    mark(ring(c, cage['ring']['name'], cage['ring']['x'], cage['ring']['r'], cage['ring']['radius'], structure, kind='shield_truss'), 'OPEN', 'bow_form', 'shield_truss', note)
    for q in cage['struts']:
        mark(line(c, q['name'], [q['a'], q['b']], q['radius'], structure, kind='shield_truss'), 'OPEN', 'bow_form', 'shield_truss', note)


def open_lance_holes(s, obj):
    st = fsh.stations(s)
    cut(obj, [((st['truss_aft_hub'], q['y'], q['z']), (st['face']+1.0, q['y'], q['z']), q['radius']) for q in fsh.canister_keepouts(s)])


def lance_places(s):
    """The two places a lance can stand, by the slope of the face under it: (name, radius)."""
    return ('Middle', 0.0), ('Outer', s['forward_shield']['lance_set']['outer_radius_m'])


def lances(c, s, mark, lance_mat, tube_mat, structure):
    """Returns the driven carriers by stage index."""
    carriers = {}
    for q in front_lances.stages(s):
        frame = empty(c, front_lances.carrier_name(q['index']), ident=f"WF.FORWARD.LANCE.CARRIER.{q['index']}", kind='front_carrier')
        frame.empty_display_type = 'PLAIN_AXES'; frame.empty_display_size = 1.0
        carriers[q['index']] = mark(frame, 'OPEN', 'dust_lance', 'front_carrier', '[ENGINEERING_FLEXIBLE] Moves one stage of all seven lances with what it carries (lance_extend).')
    canisters = {r: shared_mesh(f'Lance_Canister_{place_}_Mesh', *front_lances.canister_mesh(s, r), tube_mat) for place_, r in lance_places(s)}
    stages = [(q, shared_mesh(f"Lance_Stage_{q['index']}_Mesh", *front_lances.stage_mesh(s, q), lance_mat if q['index'] % 2 else tube_mat)) for q in front_lances.stages(s)]
    tip = shared_mesh('Lance_Tip_Mesh', *front_lances.tip_mesh(s), material('BrowPanelFixture', (.78, .60, .24)))
    for a in front_lances.axes(s):
        at = (-a['set_back_m'], a['y'], a['z']); name = f"Dust_Lance_{a['index']:02}"
        mark(place(c, f'{name}_Canister', canisters[a['r']], 'lance_canister', None, at, a['azimuth']), 'OPEN', 'dust_lance', 'lance_canister', '[ENGINEERING_FLEXIBLE] Fixed canister and flared base of one Dust Lance; the four stages stow in it.')
        for q, data in stages:
            mark(place(c, f"{name}_Stage_{q['index']}", data, 'dust_lance', carriers[q['index']], at), 'BASELINE', 'dust_lance', 'dust_lance', LANCE_NOTE)
        mark(place(c, f'{name}_Tip', tip, 'dust_lance_tip', carriers[stages[-1][0]['index']], at), 'WORKING', 'mec_lance_tip', 'dust_lance_tip', 'Replaceable instrumented sacrificial tip (MEC-016); lifetime OPEN.')
    for q in front_lances.braces(s):
        mark(line(c, q['name'], [q['a'], q['b']], q['radius'], structure, kind='lance_brace'), 'OPEN', 'dust_lance', 'lance_brace', '[ENGINEERING_FLEXIBLE] Brace from a lance canister to the truss rings on either side; sizing PROTOTYPE.')
    return carriers


def layer_frames(c, s, mark, carriers, structure):
    beam = shared_mesh('Layer_Beam_Mesh', *front_lances.frame_beam_mesh(s), structure); rings = shared_mesh('Layer_Rings_Mesh', *front_lances.frame_rings_mesh(s), structure)
    note = '[ENGINEERING_FLEXIBLE] Light frame behind a front layer, carried by the seven lances; sizing PROTOTYPE.'
    for layer in fsh.disruptor_layers(s):
        carrier = carriers[front_lances.layer_stage(s, layer)['index']]; at = (layer['aft_hub'], 0.0, 0.0); name = f"Front_Layer_{layer['index']}"
        collar = shared_mesh(f"Layer_Collar_{layer['index']}_Mesh", *front_lances.layer_collar_mesh(s, layer), structure)
        mark(place(c, f'{name}_Rings', rings, 'front_layer_frame', carrier, at), 'OPEN', 'eye_disruptor_layer', 'front_layer_frame', note)
        mark(place(c, f'{name}_Collars', collar, 'front_layer_frame', carrier, at), 'OPEN', 'eye_disruptor_layer', 'front_layer_frame', note)
        for sp in fsh.truss(s)['spokes']:
            mark(place(c, f"{name}_Beam_{sp['index']:02}", beam, 'front_layer_frame', carrier, at, sp['azimuth']), 'OPEN', 'eye_disruptor_layer', 'front_layer_frame', note)


def joint_meshes(s, kind, structure):
    """Moving parts the arms of one kind share: roll joint, tilt joint and the dust sleeve round the arm."""
    label = 'Gun' if kind == front_arms.GUN else 'Eye'; arm = next(a for a in front_arms.arms(s) if a['kind'] == kind); armour = material('EngineArmour', (.22, .21, .20)); p0, p1, r = front_arms.guard_sleeve(s, arm)
    a, b, tube_r = front_arms.arm_tube(s, arm); q = s['reconciled']['telescope']; w = q['hinge_half_width_m']
    return dict(tube=shared_mesh(f'{label}_Arm_Mesh', *cylinder_mesh(a, b, tube_r, 24), structure), hinge=shared_mesh(f'{label}_Hinge_Mesh', *cylinder_mesh((0.0, 0.0, -w), (0.0, 0.0, w), q['hinge_radius_m'], 28), structure),
                roll=shared_mesh(f'{label}_Roll_Mesh', *front_arms.roll_mesh(s), structure), knuckle=shared_mesh(f'{label}_Knuckle_Mesh', *front_arms.knuckle_mesh(s, kind), structure),
                sleeve=shared_mesh(f'{label}_Sleeve_Mesh', *cylinder_mesh(p0, p1, r, 16), armour))


def arm(c, s, note_part, row, joints, kinds):
    """The frames of one arm with its pylon, tube and joints. Returns (frames, put): put places a part of the head by its head coordinates."""
    index = row['index']; name = row['name']; t = s['reconciled']['turrets']; names = front_arms.frame_names(row); frames = []; foot = fsh.stations(s)['truss_aft']+0.05
    places = ((0.0, 0.0, 0.0), (row['hinge_x'], row['hinge_r'], 0.0), (0.0, -row['joint_m'], 0.0), (0.0, 0.0, 0.0))
    for label, at in zip(names, places):
        frame = empty(c, label, at, kind=kinds['frame']); frame.empty_display_type = 'PLAIN_AXES'; frame.empty_display_size = 0.5
        if frames:
            frame.parent = frames[-1]
        frames.append(note_part(frame, kinds['frame'], 'Frame of an arm joint; the arm control turns it.'))
    bay, swing, roll, head = frames; bay.rotation_euler.x = row['azimuth']; bay['azimuth_deg'] = row['azimuth_deg']; bay['reserve'] = row['reserve']
    pylon = shared_mesh(f'{name}_Pylon_{index:02}_Mesh', *cylinder_mesh((row['hinge_x'], row['hinge_r'], 0.0), (foot, row['hinge_r'], 0.0), t['pylon_radius_m'], 20), joints['tube'].materials[0])
    note_part(place(c, f'{name}_Pylon_{index:02}', pylon, kinds['arm'], bay), kinds['arm'], 'Pylon from the back of the Bow Shield frame to the hinge.')
    for part, parent, text in (('hinge', swing, 'Hinge drum with its two motors and the spring that folds the arm without power.'), ('tube', swing, 'Arm: swings the head out past the rim.'), ('sleeve', swing, 'Dust sleeve round the arm; it turns with the arm.'),
                               ('roll', roll, 'Joint that turns the head about the arm.'), ('knuckle', head, 'Joint that tilts the head.')):
        label = {'tube': 'Arm'}.get(part, part.title()); note_part(place(c, f'{name}_{label}_{index:02}', joints[part], kinds['arm'], parent), kinds['arm'], text)
    seat = Matrix.Translation(front_arms.head_seat(s, row['kind']))

    def put(label, data, kind, text):
        obj = place(c, label, data, kind, head, seat.translation); obj.rotation_euler.y = math.pi
        return note_part(obj, kind, text)

    def lid(data, hinge, kind, text):
        shares = front_arms.lid_leaves(s, row['kind'])
        for k in range(shares):
            a = 2*math.pi*k/shares; at = seat @ Matrix.Rotation(math.pi, 4, 'Y') @ Matrix.Rotation(a, 4, 'X') @ Vector((*hinge, 0.0))
            leaf = place(c, front_arms.leaf_name(row, k+1), data, kind, head, at); leaf.rotation_mode = 'ZYX'; leaf.rotation_euler = (-a, math.pi, 0.0)
            note_part(leaf, kind, text)
    return frames, put, lid


def guns(c, s, mark, housing, emitter_mat, structure):
    """The four dust guns on their arms (issue 95)."""
    lid_mat = material('EyeLid', (.30, .32, .33)); arms = front_arms.guns(s); joints = joint_meshes(s, front_arms.GUN, structure)
    shell = shared_mesh('Gun_Head_Mesh', *dust_guns.shell_mesh(s), housing); mirror = shared_mesh('Gun_Mirror_Mesh', *dust_guns.mirror_mesh(s), material('CrownMirror', (.74, .78, .82)), 1.0)
    launcher = shared_mesh('Gun_Launcher_Mesh', *dust_guns.launcher_mesh(s), emitter_mat); bearing = shared_mesh('Gun_Bearing_Mesh', *dust_guns.bearing_mesh(s), structure)
    lines = shared_mesh('Gun_Lines_Mesh', *dust_guns.supply_lines_mesh(s, arms[0]['joint_m']-0.5), material('CrownCoolingLine', (.72, .45, .20))); leaf = shared_mesh('Gun_Lid_Leaf_Mesh', *dust_guns.lid_leaf_mesh(s), lid_mat, 25.0)
    note_part = lambda obj, kind, text: mark(obj, 'WORKING', 'crown_architecture', kind, f'[ENGINEERING_FLEXIBLE] {text} One of four dust guns; its effect is fiction beyond today, no protection credit (OD-021).')
    for row in arms:
        (_, swing, _, _), put, lid = arm(c, s, note_part, row, joints, dict(frame='crown_carriage_frame', arm='crown_arm')); j = row['index']
        put(f'Gun_Head_{j:02}', shell, 'crown_emitter', 'Housing of the 4.2 m gun head.')
        put(f'Gun_Mirror_{j:02}', mirror, 'crown_emitter', 'Mirror for the light and, with shorter waves, the hammer.')
        put(f'Gun_Launcher_{j:02}', launcher, 'crown_launcher', 'Launcher tube of the curtain: throws four small weights that pull a thin film out ahead of the ship.')
        put(f'Gun_Bearing_{j:02}', bearing, 'crown_carriage', 'Bearing between the tilt joint and the head.')
        note_part(place(c, f'Gun_Lines_{j:02}', lines, 'crown_arm', swing), 'crown_arm', 'Power and cooling lines from the energy store in the closed bay.')
        lid(leaf, dust_guns.lid_leaf_hinge(s), 'crown_shutter', 'Lid leaf: closed unless the gun is out and works.')


def front_plates(c, s, mark, carriers, plate_mat):
    """Closed hexagon plates on both front layers (issue 96): one middle plate and one sixth of the face, placed six times."""
    layers = fsh.disruptor_layers(s); middle = shared_mesh('Front_Plate_Middle_Mesh', *front_facing.sector_mesh(s, 0), plate_mat, 5.0); sixth = shared_mesh('Front_Plates_Sixth_Mesh', *front_facing.sector_mesh(s, 1), plate_mat, 5.0)
    guard = shared_mesh('Rim_Guard_Sixth_Mesh', *front_facing.rim_guard_mesh(s), material('BumperRimGuard', (.34, .33, .30)))
    skins = [shared_mesh(f'Sensor_Skin_{k}_Mesh', *front_facing.sensor_skin_mesh(s, k), material('SensorSkin', (.16, .42, .46))) for k in (0, 1)]
    count = {k: sum(p['sector'] == k for p in front_facing.plates(s)) for k in (0, 1)}; far = layers[-1]
    plate_note = '[ENGINEERING_FLEXIBLE] Replaceable hexagon plates that close the whole face; each is held by locks at its back and comes out alone. Stack OPEN (Eye 40!E33, OD-014).'
    for layer in layers:
        i = layer['index']; carrier = carriers[front_lances.layer_stage(s, layer)['index']]; at = (layer['front_hub'], 0.0, 0.0); collars = {r: shared_mesh(f'Lance_Collar_{i}_{place_}_Mesh', *front_facing.collar_mesh(s, layer, r), material('BrowPanelFixture', (.78, .60, .24))) for place_, r in lance_places(s)}
        for k in range(7):
            turn = (k-1)*math.pi/3 if k else 0.0; obj = place(c, f'Front_Plates_{i}_{k}', sixth if k else middle, 'bumper_plate', carrier, at, turn); mark(obj, 'WORKING', 'eye_disruptor_layer', 'bumper_plate', plate_note)
            obj['plate_count'] = count[1 if k else 0]; obj['component_id'] = f'WF.FORWARD.PLATES.{i}.{k}'
            if layer is far:
                mark(place(c, f'Sensor_Skin_{k}', skins[1 if k else 0], 'sensor_skin', carrier, at, turn), 'OPEN', 'eye_disruptor_layer', 'sensor_skin',
                     '[ENGINEERING_FLEXIBLE] Sensor film on the far front layer: a grain cuts its fine conductors, which tells the place and size of the hit. Records only; no protection credit.')
            if k:
                obj = place(c, f'Rim_Guard_{i}_{k}', guard, 'rim_guard', carrier, at, turn); obj['component_id'] = f'WF.FORWARD.RIM_GUARD.{i}.{k}'
                mark(obj, 'OPEN', 'eye_disruptor_layer', 'rim_guard', '[ENGINEERING_FLEXIBLE] Edge guard over the trimmed rim plates; ends inside r 45. Material and fixing OPEN.')
        for q in front_lances.axes(s):
            mark(place(c, f"Lance_Collar_{i}_{q['index']}", collars[q['r']], 'front_layer_frame', carrier, (layer['front_hub']-q['sag_m'], q['y'], q['z']), q['azimuth']), 'OPEN', 'eye_disruptor_layer', 'front_layer_frame', '[ENGINEERING_FLEXIBLE] Collar round a lance where it passes through a plate.')


def plate_magazine_racks(c, s, mark, plate_mat, structure):
    """Three racks of spare front plates on the back of the Rim Back Cover (issue 96)."""
    stack = shared_mesh('Plate_Stack_Mesh', *plate_magazine.stack_mesh(s), plate_mat, 5.0); frame = shared_mesh('Plate_Rack_Mesh', *plate_magazine.frame_mesh(s), structure); lid = shared_mesh('Plate_Rack_Lid_Mesh', *plate_magazine.lid_mesh(s), material('ProtectionPanel', (.36, .34, .31)))
    for r in plate_magazine.racks(s):
        for part, data, text in (('Plates', stack, 'Spare front plates, all of the one whole shape; they are trimmed on board for the other two sizes and the rim.'), ('Frame', frame, 'Open frame of the plate magazine; a drone takes the plates out from behind.'),
                                 ('Lid', lid, 'Guard behind the spare plates against dust while braking.')):
            obj = mark(place(c, f"Plate_Rack_{r['index']}_{part}", data, 'plate_magazine', None, (r['x'], r['y'], r['z']), r['azimuth']), 'WORKING', 'regenerative_shield', 'plate_magazine', f'[ENGINEERING_FLEXIBLE] {text}')
            obj['component_id'] = f"WF.FORWARD.PLATE_MAGAZINE.{r['index']}.{part.upper()}"; obj['plate_count'] = s['forward_shield']['plate_magazine']['plates_per_rack'] if part == 'Plates' else 0
