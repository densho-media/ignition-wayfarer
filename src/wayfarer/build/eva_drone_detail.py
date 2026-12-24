"""Construction detail, camera sockets and the distance version of the EVA companion drone (docs/WAYFARER_EVA_SYSTEM.md "Visual refinement").

build/eva_drone.py calls refine() on the finished drone and far_version() last. Nothing here moves a nozzle, a sensor, a joint, a socket or
the dock hardware, and the mass model never reads these parts. All of it is PROTOTYPE appearance.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import eva_system as ev
from common import OWNER, ROUND_BELOW_DEG
from eva_geometry import bx, cyl, lathe, lin, link, mesh, torus

FAR_COLLECTION = 'WAYFARER_EVA_DRONE_FAR'
PANEL_RISE_M = .0018
PANEL_GAP_M = .0036
SEAM_LAP_M = .0015
LETTER_RISE_M = .0005
PORT_MARGIN_DEG = 3.0
PORT_BACK_M = .004
PORT_THROAT_M = .0062
PORT_LENGTH_M = .070
CORE_PROUD_M = .004
CAMERA_SOCKETS = {'SOCKET_CAM_INSPECTION': 70.0, 'SOCKET_CAM_DOCK': 90.0, 'SOCKET_CAM_WRIST': 60.0}


def joined(name, objects):
    """One mesh object from several, keeping each face's material and smoothing; the sources are removed."""
    graph = bpy.context.evaluated_depsgraph_get(); verts = []; faces = []; slots = []; index = []; smooth = []
    for o in objects:
        e = o.evaluated_get(graph); me = e.to_mesh(); base = len(verts); verts += [e.matrix_world @ v.co for v in me.vertices]
        mats = [s.material for s in o.material_slots]
        for m in mats:
            if m not in slots:
                slots.append(m)
        for p in me.polygons:
            faces.append([base+i for i in p.vertices]); index.append(slots.index(mats[p.material_index])); smooth.append(p.use_smooth)
        e.to_mesh_clear()
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for m in slots:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', index); me.polygons.foreach_set('use_smooth', smooth)
    for o in objects:
        data = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(data)
    return link(bpy.data.objects.new(name, me))


def label(name, body, centre, right, normal, size, material, drape=None):
    """Flat lettering with few curve steps: at arm's length it reads the same as extruded type at a tenth of the triangles. `drape`(x, y) lays
    it on a curved dorsal surface."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size; cu.align_x = cu.align_y = 'CENTER'; cu.resolution_u = 2
    tmp = link(bpy.data.objects.new(name+'_curve', cu)); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    r = Vector(right).normalized(); n = Vector(normal).normalized(); u = n.cross(r); c = Vector(centre)
    me.transform(Matrix(((r.x, u.x, n.x, c.x), (r.y, u.y, n.y, c.y), (r.z, u.z, n.z, c.z), (0, 0, 0, 1))))
    if drape:
        for v in me.vertices:
            v.co.z = drape(v.co.x, v.co.y)
    me.materials.clear(); me.materials.append(material); me.name = name
    return link(bpy.data.objects.new(name, me))


def panel(name, x_range, y_range, surface, side, rise, corner, material, nx=6):
    """A rounded plate lying on z = surface(x, y), proud of it by `rise` towards `side` (+1 dorsal, -1 ventral), with a closed edge."""
    (x0, x1), (y0, y1) = x_range, y_range; bends = [corner*(1-math.cos(a)) for a in lin(0, math.pi/2, 4)]
    rows = [y0+b for b in bends]+lin(y0+corner, y1-corner, 6)[1:-1]+[y1-b for b in reversed(bends)]
    verts = []; faces = []
    for y in rows:
        d = max(0.0, corner-min(y-y0, y1-y)); inset = corner-math.sqrt(max(0.0, corner**2-d**2))
        verts += [Vector((x, y, surface(x, y)+side*rise)) for x in lin(x0+inset, x1-inset, nx)]
    at = lambda j, i: j*nx+i
    quads = [(at(j, i), at(j, i+1), at(j+1, i+1), at(j+1, i)) for j in range(len(rows)-1) for i in range(nx-1)]
    faces += quads if side > 0 else [q[::-1] for q in quads]
    n = len(rows); rim = [at(0, i) for i in range(nx)]+[at(j, nx-1) for j in range(1, n)]+[at(n-1, i) for i in range(nx-2, -1, -1)]+[at(j, 0) for j in range(n-2, 0, -1)]
    base = len(verts); verts += [verts[k]-Vector((0, 0, side*(rise+.0006))) for k in rim]
    for k, a in enumerate(rim):
        q = (a, base+k, base+(k+1) % len(rim), rim[(k+1) % len(rim)]); faces.append(q if side > 0 else q[::-1])
    return mesh(name, verts, faces, material)


def outline(x_range, y_range, corner):
    (x0, x1), (y0, y1) = x_range, y_range
    return [((x0+x1)/2+x, (y0+y1)/2+y) for x, y in round_rect((x1-x0)/2, (y1-y0)/2, corner, 5)]


def seam(name, x_range, y_range, surface, side, rise, corner, material):
    """The dark gap round a cover: a ring that reaches just under the plate, so a coarse level of detail has nothing to show through it."""
    grow = lambda r, d: (r[0]-d, r[1]+d)
    rings = [outline(grow(x_range, d), grow(y_range, d), corner+d) for d in (PANEL_GAP_M, -SEAM_LAP_M)]; n = len(rings[0])
    verts = [Vector((x, y, surface(x, y)+side*rise)) for ring in rings for x, y in ring]
    quads = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    return mesh(name, verts, quads if side > 0 else [q[::-1] for q in quads], material)


def panel_face(f):
    return lambda x, y: f['ztop'](x, y)+PANEL_RISE_M+LETTER_RISE_M


def access_panel(name, x_range, y_range, surface, side, M, corner=.010):
    """A removable cover: the plate, the dark gap round it and a quarter-turn fastener in every corner."""
    parts = [seam(name+'_gap', x_range, y_range, surface, side, PANEL_RISE_M*.55, corner, M['text']),
             panel(name+'_plate', x_range, y_range, surface, side, PANEL_RISE_M, corner, M['drone'])]
    inset = corner*.8
    for x in (x_range[0]+inset, x_range[1]-inset):
        for y in (y_range[0]+inset, y_range[1]-inset):
            p = Vector((x, y, surface(x, y)+side*PANEL_RISE_M)); parts.append(cyl(f'{name}_fastener', p, p+Vector((0, 0, side*.0008)), .0026, M['steel'], 8))
    return parts


def round_rect(hx, hz, r, per_corner=4):
    out = []
    for cx, cz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for a in lin(a0, a0+90, per_corner):
            out.append((cx*(hx-r)+r*math.cos(math.radians(a)), cz*(hz-r)+r*math.sin(math.radians(a))))
    return out


def loft_y(name, sections, z0, material):
    """Rounded-rectangle sections [(y, half x, half z, corner)] about (0, z0) skinned along y, open at both ends."""
    rings = [[Vector((x, y, z0+z)) for x, z in round_rect(hx, hz, r)] for y, hx, hz, r in sections]; n = len(rings[0])
    faces = [(j*n+i, (j+1)*n+i, (j+1)*n+(i+1) % n, j*n+(i+1) % n) for j in range(len(rings)-1) for i in range(n)]
    return mesh(name, [v for ring in rings for v in ring], faces, material)


def box_centre(name):
    o = bpy.data.objects[name]; return o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector())/8)


def body_bvh():
    verts = []; polys = []
    for name in ('DRN_Shell_L', 'DRN_Shell_R', 'DRN_Core'):
        o = bpy.data.objects[name]; base = len(verts); verts += [o.matrix_world @ v.co for v in o.data.vertices]
        polys += [[base+i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(verts, polys)


def thruster_plate(tag, centre, axis, body, M, r_in=.012, r_out=.031, n=20):
    """The erosion plate a thruster cluster stands in: an annulus laid on the pod corner, edge ring and bolts."""
    axis = Vector(axis).normalized(); u = Vector((0, 0, 1)); v = axis.cross(u).normalized(); rows = []
    def on_body(r, a, lift):
        o = Vector(centre)+(v*math.cos(a)+u*math.sin(a))*r; hit = body.ray_cast(o+axis*.12, -axis, .20)
        return None if hit[0] is None else (hit[0]+hit[1]*lift, hit[1])
    for r, lift in ((r_in, .0012), (.022, .0012), (r_out, .0012), (r_out+.0012, -.0008), (.022, -.0015), (r_in, -.0015)):
        rows.append([on_body(r, 2*math.pi*k/n, lift) for k in range(n)])
    if any(p is None for row in rows for p in row):
        raise ValueError(f'thruster plate {tag} runs off the body')
    verts = [p for row in rows for p, _ in row]
    m = len(rows); faces = [(j*n+k, (j+1) % m*n+k, (j+1) % m*n+(k+1) % n, j*n+(k+1) % n) for j in range(m) for k in range(n)]
    parts = [mesh(f'plate_{tag}', verts, faces, M['graphite'])]
    for k in range(6):
        p, normal = on_body(r_out-.004, 2*math.pi*(k+.5)/6, .0012); parts.append(cyl(f'plate_bolt_{tag}', p, p+normal*.0010, .0019, M['steel'], 6))
    return parts


def cut_exhaust_ports(M, clusters, nozzles):
    """Open the shells and erosion plates along every exhaust line, a little wider than the plume core: several nozzles sit below the skin."""
    spread = math.tan(math.radians(ev.P['plume_half_angle_deg']+PORT_MARGIN_DEG)); exits = [bpy.data.objects[n] for n in nozzles]
    for side, sx in (('L', 1), ('R', -1)):
        shell = bpy.data.objects[f'DRN_Shell_{side}']
        for em in [e for e in exits if clusters[e['pod'][1:]][1] == sx]:
            axis = Vector(em['local_dir']); start = em.matrix_world.translation-axis*PORT_BACK_M
            cutter = cyl('port_cutter', start, start+axis*PORT_LENGTH_M, PORT_THROAT_M, M['drone_dark'], 14, r_b=PORT_THROAT_M+PORT_LENGTH_M*spread)
            for target in (shell, bpy.data.objects[f'THR_Drone_Mount_{em["pod"][1:]}']):
                cut = target.modifiers.new('Port', 'BOOLEAN'); cut.operation = 'DIFFERENCE'; cut.solver = 'EXACT'; cut.material_mode = 'TRANSFER'; cut.object = cutter
                bake_modifiers(target)
            data = cutter.data; bpy.data.objects.remove(cutter); bpy.data.meshes.remove(data)


def nozzle_seat(name, position, exhaust, M):
    """The conical boss that carries one valve on its cluster block."""
    e = Vector(exhaust); return lathe(name, Vector(position)-e*.0250, e, [(0, .0098), (.0100, .0082), (.0125, .0066), (.0130, .0045)], M['joint_hw'], 10, False, False)


def hood(name, centre, r, depth, material, n=20):
    """A lens hood: a short thin-walled tube standing on the window."""
    return lathe(name, centre, Vector((0, 1, 0)), [(0, r+.0012), (depth, r+.0012), (depth, r), (0, r)], material, n, False, False)


def camera_socket(name, position, rotation, put, rig, bone, job):
    """A camera frame: local +Y looks out and +Z is up, which glTF and Godot read as -Z and +Y, a Camera3D's own axes."""
    e = link(bpy.data.objects.new(name, None)); e.empty_display_type = 'CONE'; e.empty_display_size = .03
    e.matrix_world = Matrix.Translation(position) @ rotation.to_4x4(); put(e, 'rig', job, bone, rig); e['camera_fov_deg'] = CAMERA_SOCKETS[name]
    return e


def sensor_head(M, f, put, rig):
    L2 = f['L2']; zf = .060; front = L2+.0027; baseline = ev.SENSORS['stereo_baseline_m']/2; own = lambda o, job, bone='chassis': put(o, 'sensor', job, bone, rig)
    own(loft_y('SENS_Drone_Head_Housing', [(L2-.070, .092, .024, .012), (L2-.034, .124, .0365, .010), (L2-.006, .1285, .0400, .010), (L2+.0045, .1285, .0400, .010),
                                           (L2+.0055, .1272, .0387, .009), (L2+.0045, .1245, .0362, .007), (L2-.003, .1245, .0362, .007)], zf, M['drone_dark']),
        'sensor head housing: carries the window bezel on the core beam and closes the gap behind it')
    own(bx('SENS_Drone_Head_Brow', Vector((0, L2+.0035, zf+.0408)), (.112, .0065, .0010), M['graphite'], bevel=.0008),
        'sun brow: keeps direct sun off the forward optics when the drone works below the light')
    lenses = [hood(f'hood_{x}', Vector((x, front-.0002, z)), r, .0075, M['graphite']) for x, z, r in ((baseline, zf+.012, .0150), (-baseline, zf+.012, .0150), (.045, zf, .0136))]
    lenses += [torus(f'iris_{x}', Vector((x, front+y, z)), Vector((0, 1, 0)), r, .0006, M['metal'], 16, 4) for x, z, r, y in ((baseline, zf+.012, .0082, .0055), (-baseline, zf+.012, .0082, .0055))]
    for sx in (1, -1):
        lenses += [bx(f'led_divider_{sx}_{k}', Vector((sx*.066+dx, front+.0008, zf-.018)), (.0007, .0012, .0060), M['graphite']) for k, dx in enumerate((-.0132, -.0044, .0044, .0132))]
    lenses += [bx(f'lidar_rail_{s}', Vector((0, front+.0010, zf+.018+s*.0105)), (.029, .0012, .0008), M['cyan' if s < 0 else 'graphite']) for s in (1, -1)]
    lenses += [bx(f'window_screw_{x}_{z}', Vector((x, L2+.0020, zf+z)), (.0018, .0006, .0018), M['steel']) for x in (-.1195, .1195) for z in (-.0310, .0310)]
    own(joined('SENS_Drone_Head_Fittings', lenses), 'lens hoods, irises, task-light cells, lidar emitter edge and window screws')
    gimbal = Vector((-.045, front, zf)); own(joined('SENS_Drone_Gimbal_Ring', [torus('gimbal_outer', gimbal, Vector((0, 1, 0)), .0150, .0011, M['metal'], 24, 6)]
             + [bx(f'gimbal_lug_{s}', gimbal+Vector((s*.0128, .0010, 0)), (.0024, .0016, .0026), M['metal']) for s in (1, -1)]), 'pan / tilt gimbal ring and trunnions of the inspection camera')


def spine(M, f, put, rig):
    ztop = f['ztop']; top = lambda x, y: ztop(x, y)+CORE_PROUD_M
    fins = [bx(f'fin_{k}', Vector((0, y, top(0, y)+.0004)), (.030, .0011, .0011), M['metal']) for k, y in enumerate(lin(.012, .052, 6))]
    put(joined('DRN_Avionics_Heat_Spreader', [panel('spreader', (-.033, .033), (.006, .058), top, 1, .0004, .004, M['joint_hw'])]+fins), 'drone_frame',
        'finned plate over the battery and avionics: spreads their waste heat to space', 'chassis', rig)
    put(joined('SENS_Drone_Status_Strips', [bx(f'strip_{s}', Vector((s*.0375, .135, top(.0375, .135)+.0002)), (.0011, .030, .0006), M['cyan']) for s in (1, -1)]), 'sensor',
        'dorsal status lights: mode and link, readable from behind and above', 'chassis', rig)


def shell(M, f, put, rig):
    ztop = f['ztop']; crown = (.066, .140)
    for sx, side in ((1, 'L'), (-1, 'R')):
        span = crown if sx > 0 else (-crown[1], -crown[0]); parts = []
        for tag, rows in (('aft', (-.138, -.010)), ('fore', (.012, .176))):
            parts += access_panel(f'cover_{tag}', span, rows, ztop, 1, M)
        put(joined(f'DRN_Service_Panels_{side}', parts), 'drone', f'{side} service panels: vessel valve and strap (aft), wiring and arm controller (fore)', 'chassis', rig)
        band = (.056, .148) if sx > 0 else (-.148, -.056)
        put(panel(f'MARK_Drone_Band_{side}', band, (-.174, -.156), ztop, 1, .0012, .0010, M['band']), 'mark', 'tail band: shows which end is which from a distance', 'chassis', rig)
        put(label(f'MARK_Drone_Number_{side}', '07', (sx*.103, .128, 0), (1, 0, 0), (0, 0, 1), .056, M['text'], panel_face(f)), 'mark', 'drone number, readable from a chase position', 'chassis', rig)


def thrusters(M, clusters, nozzles, put, rig):
    body = body_bvh()
    for tag, (centre, sx, sy) in clusters.items():
        seats = [nozzle_seat(f'seat_{n}', o['local_pos'], o['local_dir'], M) for n in nozzles for o in [bpy.data.objects[n]] if o.get('pod') == f'D{tag}']
        put(joined(f'THR_Drone_Seats_{tag}', seats), 'drone_thr', f'thruster cluster {tag}: one valve seat per nozzle', 'chassis', rig, tag=f'D{tag}')
        put(joined(f'THR_Drone_Mount_{tag}', thruster_plate(tag, centre, (sx, .75*sy, 0), body, M)), 'drone_thr',
            f'thruster cluster {tag} mounting: erosion plate and bolts', 'chassis', rig, tag=f'D{tag}')
    cut_exhaust_ports(M, clusters, nozzles)


def dock_face(M, f, put, rig):
    under = lambda x, y: f['zv'](x); parts = []
    for sx in (1, -1):
        parts += access_panel(f'belly_{sx}', (.066, .164) if sx > 0 else (-.164, -.066), (-.120, .125), under, -1, M, .012)
        for y in (.165, -.160):
            parts.append(torus(f'pad_ring_{sx}_{y}', Vector((sx*.115, y, under(.115, y))), Vector((0, 0, 1)), .0185, .0013, M['dockmetal'], 20, 5))
        parts.append(torus(f'camera_ring_{sx}', Vector((sx*.045, .215, under(.045, 0)-.0020)), Vector((0, 0, 1)), .0092, .0013, M['metal'], 16, 5))
        x = sx*.0365
        parts += [panel(f'guide_{sx}_{k}', (x-.0025, x+.0025), rows, under, -1, .0004, .0006, M['yellow'], 2) for k, rows in enumerate(((.110, .232), (-.232, -.110)))]
    put(joined('DOCK_Drone_Face_Fittings', parts), 'dock', 'dock face: belly service panels, load-pad and camera rings, yellow guide lines beside the keel for a hand-guided dock',
        'chassis', rig)


def tail(M, f, put, rig):
    y = -f['L2']; back = Vector((0, -1, 0))
    parts = [bx('tail_plate', Vector((0, y-.0004, .026)), (.0370, .0012, .0190), M['graphite'], bevel=.0010)]
    for x, m in ((.019, 'display'), (-.019, 'joint_hw')):
        c = Vector((x, y-.0014, .034)); parts += [lathe(f'port_{x}', c, back, [(0, .0078), (.0030, .0078), (.0030, .0062), (.0012, .0062), (.0012, 0)], M['metal'], 16, False, False),
                                                 cyl(f'port_face_{x}', c+back*.0010, c+back*.0014, .0060, M[m], 16)]
    put(joined('DRN_Tail_Service_Plate', parts), 'drone_frame', 'tail service plate: N2 pressure gauge and the ship charge / data connector, beside the fill port and the isolation valve',
        'chassis', rig)
    for name, body, x in (('N2', 'N2 FILL', .019), ('Isolation', 'N2 ISOL', -.019)):
        put(label(f'MARK_Drone_{name}', body, Vector((x, y-.0019, .0205)), (-1, 0, 0), back, .0065, M['text_light']), 'mark', f'{body} label', 'chassis', rig)


def arms(M, put, rig):
    """End caps and seal rings of the shoulder, elbow and wrist-pitch actuators, so each reads as a bolted drive."""
    for K, A in ev.ARMS.items():
        big = K == 'B'
        for joint, bone, r, half in (('Shoulder_Pitch', f'arm_{K}_yaw', .021 if big else .018, .022), ('Elbow', f'arm_{K}_upper', .022 if big else .019, .021),
                                     ('Wrist_Pitch', f'arm_{K}_fore', .019 if big else .016, .019)):
            c = box_centre(f'ARM_{K}_{joint}'); X = Vector((1, 0, 0)); parts = []
            for s in (1, -1):
                parts += [cyl(f'cap_{s}', c+X*s*half, c+X*s*(half+.0007), r*.72, M['metal'], 16), torus(f'seal_{s}', c+X*s*half*.62, X, r-.0002, .0007, M['graphite'], 18, 4)]
            put(joined(f'ARM_{K}_{joint}_Caps', parts), 'arm', f'arm {K} {joint.lower().replace("_", " ")} actuator end caps and seals', bone, rig)


def wrist_camera_bracket(M, put, rig):
    c = box_centre('ARM_A_Wrist_Cam'); put(bx('ARM_A_Wrist_Cam_Bracket', c+Vector((0, -.002, -.010)), (.0045, .0040, .0075), M['joint_hw'], bevel=.001), 'arm', 'wrist camera bracket',
                                           'arm_A_roll', rig)


def cameras(f, put, rig):
    L2 = f['L2']; camera_socket('SOCKET_CAM_INSPECTION', Vector((-.045, L2+.0112, .060)), Matrix.Identity(3), put, rig, 'cam_tilt', 'pilot view: the inspection camera, ahead of its lens; follows pan and tilt')
    down = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    camera_socket('SOCKET_CAM_DOCK', Vector((.045, .215, f['zv'](.045)-.006)), down, put, rig, 'chassis', 'docking view: straight out of the dock face, nose up')
    camera_socket('SOCKET_CAM_WRIST', box_centre('ARM_A_Wrist_Cam_Lens')+Vector((0, .003, 0)), Matrix.Identity(3), put, rig, 'arm_A_roll', 'close-up view: arm A wrist camera, along the tool')


def gather_small_parts(clusters, put, rig):
    """One mesh per group of small fixed parts, so the added detail costs the browser no more draw calls than the plain drone did."""
    named = lambda *prefixes: [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(prefixes)]
    for tag in clusters:
        put(joined(f'THR_Drone_Nozzles_{tag}', named(f'NZ_DRN_{tag}_', f'THR_Drone_Seats_{tag}')), 'drone_thr', f'thruster cluster {tag}: valves, bells and valve seats', 'chassis', rig, tag=f'D{tag}')
    for name, prefixes, system, job in (
            ('DRN_Cover_Fasteners', ('DRN_Fastener_', 'DRN_Vessel_Cover_Seam_'), 'drone_frame', 'vessel cover seams and their quarter-turn fasteners (driver tool or glove)'),
            ('DRN_Handholds', ('DRN_Handhold_',), 'drone_frame', 'glove-size handholds on the tail, clear of the dorsal plumes'),
            ('DRN_Tool_Slots', ('DRN_Tool_Slot_',), 'drone_frame', 'tool cartridge: two cradles, spring clips and coupling receptacles'),
            ('SENS_Drone_Lens_Rings', ('SENS_Drone_Stereo_L_Ring', 'SENS_Drone_Stereo_R_Ring', 'SENS_Drone_Thermal_IR_Ring', 'SENS_Drone_Gimbal_Ring', 'SENS_Drone_Head_Fittings', 'SENS_Drone_Head_Brow'),
             'sensor', 'lens rings, hoods, irises, sun brow, task-light cells, lidar emitter edge and the inspection camera\'s gimbal ring'),
            ('SENS_Drone_Prox', ('SENS_Drone_Prox_',), 'sensor', 'four proximity sensors (ToF)')):
        put(joined(name, named(*prefixes)), system, job, 'chassis', rig)


def refine(M, f, rig, clusters, nozzles, put):
    sensor_head(M, f, put, rig); spine(M, f, put, rig); shell(M, f, put, rig); thrusters(M, clusters, nozzles, put, rig)
    dock_face(M, f, put, rig); tail(M, f, put, rig); arms(M, put, rig); wrist_camera_bracket(M, put, rig); cameras(f, put, rig); gather_small_parts(clusters, put, rig)


def bake_modifiers(o):
    old = o.data; name = old.name; me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bm.to_mesh(me); bm.free()
    o.modifiers.clear(); o.data = me; me['wf_owner'] = OWNER; bpy.data.meshes.remove(old); me.name = name


def finish_meshes(objects):
    """Bake bevels and skins into the meshes (the glTF export does not apply modifiers) and keep edges above ROUND_BELOW_DEG crisp."""
    for o in objects:
        if o.type != 'MESH':
            continue
        if o.modifiers:
            bake_modifiers(o)
        if not o.name.startswith('MARK_'):
            o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(ROUND_BELOW_DEG))


def far_version(M, f, clusters, slab):
    """The drone past the distance where its fittings fall under a pixel: one mesh in the drone's local frame, arms stowed."""
    L2 = f['L2']; hw = f['hw']; xc = f['xc']; ztop = f['ztop']; zv = f['zv']; trough = ev.DRONE['tool_trough']
    rows = [-L2, -L2+.014, -L2+.045, -.150, .0, L2-.045, L2-.014, L2]; parts = []
    for sx in (1, -1):
        def columns(y, sx=sx):
            xs = [xc, xc+(hw(y)-xc)*.55]+[xc+(hw(y)-xc)*(.55+.45*math.sin(a)) for a in (.45, .95, math.pi/2)]
            return xs if sx > 0 else [-x for x in reversed(xs)]
        parts.append(slab(f'far_shell_{sx}', rows, columns, zv, ztop, lambda c, n: 0, [M['drone']]))
    spine_top = lambda x, y: trough['floor_z_m'] if trough['y_from_m'] < y < trough['y_to_m'] else ztop(x, y)+CORE_PROUD_M*(abs(y) < L2-.03)
    parts.append(slab('far_core', [-L2, -.228, -.224, -.006, -.002, L2-.045, L2-.014, L2], lambda y: [-xc, 0, xc], zv, spine_top, lambda c, n: 0, [M['drone_dark']]))
    parts.append(bx('far_head', Vector((0, L2-.018, .060)), (.1285, .0235, .0400), M['drone_dark']))
    parts.append(bx('far_window', Vector((0, L2+.0062, .060)), (.1160, .0008, .0290), M['display']))
    parts.append(bx('far_keel', Vector((0, 0, zv(0)-.012)), (.029, .200, .012), M['drone_dark']))
    parts.append(cyl('far_tool', Vector((0, -.215, .124)), Vector((0, -.125, .124)), .018, M['drone_dark'], 6))
    for tag, (c, sx, sy) in clusters.items():
        axis = Vector((sx, .75*sy, 0)).normalized(); parts.append(cyl(f'far_pod_{tag}', Vector(c), Vector(c)+axis*.026, .024, M['drone_dark'], 6, r_b=.017))
    o = joined('DRN_FAR', parts); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(ROUND_BELOW_DEG))
    o['wf_owner'] = OWNER; o.data['wf_owner'] = OWNER; o['geometry_status'] = 'PROTOTYPE'; o['part_id'] = 'WAYFARER_EVA_DRONE/FAR/DRN_FAR'
    o['job'] = 'distance version of the whole drone, arms stowed'
    c = bpy.data.collections.new(FAR_COLLECTION); bpy.context.scene.collection.children.link(c); c['wf_owner'] = OWNER; c.hide_viewport = c.hide_render = True
    for user in list(o.users_collection):
        user.objects.unlink(o)
    c.objects.link(o)
    return o
