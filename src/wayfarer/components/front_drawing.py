"""Draws the front protection of the steep Bow Shield (issues 90 and 91): neck, lances, carried layers and dust guns, from front_lances.py and
dust_guns.py. Equal parts share one mesh."""
import math
import bpy
from common import cylinder_mesh, cut, empty, line, loft, material, mesh, ring, tag
import dust_guns
import forward_shield as fsh
import front_lances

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


def lances(c, s, mark, lance_mat, tube_mat, structure):
    """Returns the driven carriers by stage index."""
    carriers = {}
    for q in front_lances.stages(s):
        frame = empty(c, front_lances.carrier_name(q['index']), ident=f"WF.FORWARD.LANCE.CARRIER.{q['index']}", kind='front_carrier')
        frame.empty_display_type = 'PLAIN_AXES'; frame.empty_display_size = 1.0
        carriers[q['index']] = mark(frame, 'OPEN', 'dust_lance', 'front_carrier', '[ENGINEERING_FLEXIBLE] Moves one stage of all seven lances with what it carries (lance_extend).')
    canister = shared_mesh('Lance_Canister_Mesh', *front_lances.canister_mesh(s), tube_mat)
    stages = [(q, shared_mesh(f"Lance_Stage_{q['index']}_Mesh", *front_lances.stage_mesh(s, q), lance_mat if q['index'] % 2 else tube_mat)) for q in front_lances.stages(s)]
    tip = shared_mesh('Lance_Tip_Mesh', *front_lances.tip_mesh(s), material('BrowPanelFixture', (.78, .60, .24)))
    for a in front_lances.axes(s):
        at = (0.0, a['y'], a['z']); name = f"Dust_Lance_{a['index']:02}"
        mark(place(c, f'{name}_Canister', canister, 'lance_canister', None, at), 'OPEN', 'dust_lance', 'lance_canister', '[ENGINEERING_FLEXIBLE] Fixed canister and flared base of one Dust Lance; the four stages stow in it.')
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


def gun_meshes(s, skin, layer_mat, housing, carriage_mat, emitter_mat, structure):
    mirror = material('CrownMirror', (.74, .78, .82)); lines = material('CrownCoolingLine', (.72, .45, .20))
    doors = {(d['layer'], side): shared_mesh(f"Gun_Door_{d['layer']}_{'A' if side < 0 else 'B'}_Mesh", *dust_guns.leaf_mesh(s, d, side), layer_mat if d['layer'] else skin, 20.0)
             for d in dust_guns.doors(s) for side in (-1, 1)}
    return dict(doors=doors, shell=shared_mesh('Gun_Head_Mesh', *dust_guns.head_shell_mesh(s), housing), mirror=shared_mesh('Gun_Mirror_Mesh', *dust_guns.mirror_mesh(s), mirror, 1.0),
                feed=shared_mesh('Gun_Feed_Mesh', *dust_guns.feed_mesh(s), emitter_mat), carriage=shared_mesh('Gun_Carriage_Mesh', *dust_guns.carriage_mesh(s), carriage_mat),
                arms=[(q, shared_mesh(f"Gun_Arm_{q['index']}_Mesh", *dust_guns.arm_stage_mesh(s, q), structure)) for q in dust_guns.arm_stages(s)],
                lines=shared_mesh('Gun_Lines_Mesh', *dust_guns.service_line_meshes(s), lines))


def gun(c, s, mark, bay, index, parts, carriers):
    """One dust gun with its doors in its bay frame; frames and head keep the Crown names the rig drives."""
    cr = fsh.crown(s); door_note = '[ENGINEERING_FLEXIBLE] Flush gun door leaf: drops aft, then parts sideways; closed it carries the same armour as its surroundings.'
    for d in dust_guns.doors(s):
        layer = next((q for q in fsh.disruptor_layers(s) if q['index'] == d['layer']), None); parent = bay
        if layer:
            carrier = carriers[front_lances.layer_stage(s, layer)['index']]
            parent = empty(c, f"Front_Layer_{d['layer']}_Bay_{index:02}", kind='front_carrier'); parent.parent = carrier; parent.rotation_euler.x = cr['bays'][index-1]['azimuth']
            parent.empty_display_size = .3; mark(parent, 'OPEN', 'eye_disruptor_layer', 'front_carrier', '[ENGINEERING_FLEXIBLE] Bay frame of a beam port in a front layer.')
        kind = 'crown_port_cover' if layer else 'crown_shutter'
        for side in (-1, 1):
            mark(place(c, dust_guns.leaf_name(index, d, side), parts['doors'][d['layer'], side], kind, parent, (dust_guns.leaf_datum_x(s, d), 0.0, 0.0)), 'WORKING', 'eye_crown' if layer else 'crown_architecture', kind, door_note)
    r = cr['stowed_r']
    for q, data in parts['arms']:
        mark(place(c, f"Crown_Arm_{index:02}_{q['index']}", data, 'crown_arm', bay, (q['x0'], r, 0.0)), 'OPEN', 'crown_architecture', 'crown_arm', '[ENGINEERING_FLEXIBLE] Telescoping arm that brings the light head out ahead of the shield; drive OPEN.')
    mark(place(c, f'Crown_Lines_{index:02}', parts['lines'], 'crown_arm', bay, (0.0, r, 0.0)), 'OPEN', 'crown_architecture', 'crown_arm', '[ENGINEERING_FLEXIBLE] Cooling and power lines of one dust gun, drawn stowed.')
    frame = empty(c, f'Crown_Carriage_{index:02}', ident=f'WF.FORWARD.CROWN.CARRIAGE.{index:02}', kind='crown_carriage_frame')
    frame.parent = bay; frame.location = (cr['carriage_x'], r, 0.0); frame.empty_display_type = 'PLAIN_AXES'; frame.empty_display_size = .5
    mark(frame, 'WORKING', 'crown_architecture', 'crown_carriage_frame', '[ENGINEERING_FLEXIBLE] Stowed behind the skin doors; the engaged pose translates it forward along +X (driver), never radially.')
    mark(place(c, f'Crown_Carriage_Body_{index:02}', parts['carriage'], 'crown_carriage', frame), 'WORKING', 'crown_architecture', 'crown_carriage', '[ENGINEERING_FLEXIBLE] Bearing drum and pointing actuators behind the light head.')
    head = empty(c, f'Crown_Head_{index:02}', ident=f'WF.FORWARD.CROWN.HEAD.{index:02}', kind='crown_head_frame')
    head.parent = frame; head.location = (cr['carriage']['axial']/2, 0.0, 0.0); head.empty_display_type = 'ARROWS'; head.empty_display_size = .6
    mark(head, 'WORKING', 'crown_architecture', 'crown_head_frame', f"[ENGINEERING_FLEXIBLE] Precision pointing pivot (FD-E04); {fsh.prototype(s)['crown_head_max_deg']:g} deg covers every arrival direction at cruise, accuracy OPEN (OD-021).")
    note = '[ENGINEERING_FLEXIBLE] 3 m ultraviolet light head of one dust gun; pulse source and damage limits are fiction beyond today (OD-021).'
    mark(place(c, f'Crown_Emitter_{index:02}', parts['shell'], 'crown_emitter', head), 'WORKING', 'crown_architecture', 'crown_emitter', note)
    mark(place(c, f'Crown_Mirror_{index:02}', parts['mirror'], 'crown_emitter', head), 'WORKING', 'crown_architecture', 'crown_emitter', note)
    mark(place(c, f'Crown_Launcher_{index:02}', parts['feed'], 'crown_launcher', head), 'WORKING', 'crown_architecture', 'crown_launcher', '[ENGINEERING_FLEXIBLE] Interceptor tube through the middle of the light head; mass and dispersion OPEN.')
    iface = empty(c, f'IF_CROWN_SECTOR_{index:02}', (cr['carriage_x'], r, 0.0), kind='interface'); iface.parent = bay
    iface['engineering_status'] = 'OPEN: gun mechanics, doors and effector interfaces not designed (OD-021); position PROTOTYPE'
