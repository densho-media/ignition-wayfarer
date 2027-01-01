"""The front protection for the "Dust warning" simulation (engineering/protection/): the same part shapes that Blender draws, straight from the
pure geometry modules, with the motions the picture may show.

`write(spec, folder)` returns the file names. front.json names the shared meshes, where each part sits and how far it moves; front.bin holds
positions (float32) and triangles (uint32). Ship frame, metres, +X bow, +Z dorsal. No number of the ship is typed here.
"""
import hashlib
import json
import math
import struct
import sys
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
import drone_bodies  # noqa: E402
import dust_guns  # noqa: E402
import eye_telescope  # noqa: E402
import forward_shield as fsh  # noqa: E402
import front_arms  # noqa: E402
import front_facing  # noqa: E402
import front_lances  # noqa: E402
import part_drawings  # noqa: E402
import plate_magazine  # noqa: E402
import reconciled  # noqa: E402
import scouts  # noqa: E402

HIT_NEAR_M = (-13.0, 20.0)
REPAIR_DRONE = 'DR-EVA-01'


class Store:
    def __init__(self):
        self.points, self.triangles, self.meshes = array('f'), array('I'), {}

    def mesh(self, name, geometry):
        vertices, faces = geometry[:2]
        first, start = len(self.points) // 3, len(self.triangles)
        for v in vertices:
            self.points.extend(v)
        for face in faces:
            for i in range(1, len(face) - 1):
                self.triangles.extend((face[0], face[i], face[i + 1]))
        self.meshes[name] = [first, len(vertices), start, len(self.triangles) - start]
        return name

    def bytes(self):
        return struct.pack(f'<{len(self.points)}f', *self.points) + struct.pack(f'<{len(self.triangles)}I', *self.triangles)


def box(centre, size):
    vertices = [tuple(centre[i] + corner[i] * size[i] / 2 for i in range(3)) for corner in ((x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1))]
    return vertices, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def drone(spec):
    """The repair drone in its stowed pose as one mesh, from the drone fleet's own body."""
    _, data = drone_bodies.load(ROOT)
    body = drone_bodies.bodies(spec, data)[REPAIR_DRONE]
    pose, parts = drone_bodies.pose(body), []
    for shape in body.shapes:
        if shape['kind'] == 'box':
            vertices, faces = box(shape['c'], shape['s'])
        elif shape['kind'] == 'cyl':
            vertices, faces = front_lances.strut_mesh(shape['a'], shape['b'], max(shape['r'], shape['r2']), 10)
        else:
            continue
        turn, shift = pose[shape['node']]
        parts.append(([tuple(sum(turn[i][k] * v[k] for k in range(3)) + shift[i] for i in range(3)) for v in vertices], faces))
    return fsh.merged(parts)


def hit_plate(plates):
    return min((p for p in plates if p['kind'] == 'WHOLE'), key=lambda p: math.dist((p['y'], p['z']), HIT_NEAR_M))


def lance_radii(spec):
    """The middle lance and the others stand on differently sloped places of the dome."""
    return 0.0, spec['forward_shield']['lance_set']['outer_radius_m']


def layers(spec, store):
    """Both layers share one plate, one sixth of the face and the frame. The far layer's struck sixth comes in two parts: the struck plate and the rest."""
    everyone = front_facing.plates(spec); struck = hit_plate(everyone); sixth = struck['sector']
    rest = [p for p in everyone if p['sector'] == sixth and p is not struck]
    lips = [m for m in (front_facing.lip_mesh(spec, p, everyone) for p in rest) if m[1]]
    shared = dict(beam=store.mesh('beam', front_lances.frame_beam_mesh(spec)), rings=store.mesh('rings', front_lances.frame_rings_mesh(spec)),
                  middle=store.mesh('plate_middle', front_facing.sector_mesh(spec, 0)), sixth=store.mesh('plate_sixth', front_facing.sector_mesh(spec, 1)),
                  rim=store.mesh('rim_guard', front_facing.rim_guard_mesh(spec)))
    rows = [dict(index=q['index'], aft_x=q['aft_hub'], front_x=q['front_hub'], travel_m=front_lances.layer_travel_m(spec, q), standoff_m=q['standoff'],
                 collars=store.mesh(f"collars_{q['index']}", front_lances.layer_collar_mesh(spec, q)), 
                 lance_collars=[store.mesh(f"lance_collar_{q['index']}_{k}", front_facing.collar_mesh(spec, q, r)) for k, r in enumerate(lance_radii(spec))], **shared)
            for q in fsh.disruptor_layers(spec)]
    rows[-1].update(struck_sixth=sixth, skin_middle=store.mesh('skin_middle', front_facing.sensor_skin_mesh(spec, 0)), skin_sixth=store.mesh('skin_sixth', front_facing.sensor_skin_mesh(spec, 1)),
                    struck_rest=store.mesh('struck_rest', fsh.merged([front_facing.plate_mesh(spec, p) for p in rest] + lips)))
    radius = math.hypot(struck['y'], struck['z'])
    return rows, dict(y=struck['y'], z=struck['z'], stowed_x=fsh.layer_x(spec, fsh.disruptor_layers(spec)[-1], radius)[1], shield_x=fsh.face_x_at(spec, radius)), dict(
        mesh=store.mesh('panel', front_facing.plate_mesh(spec, struck)), side_m=front_facing.lattice(spec)['side'], mass_kg=front_facing.whole_plate_mass_kg(spec), per_layer=len(everyone))


def magazine(spec, store):
    racks = plate_magazine.racks(spec); table = plate_magazine.table(spec); count = table['plates_per_rack']
    spare = plate_magazine._prism(plate_magazine._hexagon(front_facing.lattice(spec)['side'] - 0.03), 0.0, -fsh.bumper(spec)['plate_thickness_m'])
    return dict(racks=[dict(azimuth=r['azimuth'], x=r['x'], y=r['y'], z=r['z']) for r in racks], plate=store.mesh('spare_plate', spare), frame=store.mesh('rack_frame', plate_magazine.frame_mesh(spec)),
                lid=store.mesh('rack_lid', plate_magazine.lid_mesh(spec)), foot_m=table['foot_m'], slot_m=table['slot_m'], per_rack=count, spares=plate_magazine.spare_count(spec), depth_m=racks[0]['depth_m'],
                lid_reach_m=racks[0]['reach_m'])


def lances(spec, store):
    return dict(axes=[dict(y=a['y'], z=a['z'], turn=a['azimuth'], x=-a['set_back_m'], collar_x=-a['sag_m']) for a in front_lances.axes(spec)],
                canisters=[store.mesh(f'canister_{k}', front_lances.canister_mesh(spec, r)) for k, r in enumerate(lance_radii(spec))],
                stages=[dict(mesh=store.mesh(f"stage_{q['index']}", front_lances.stage_mesh(spec, q)), travel_m=q['travel_m']) for q in front_lances.stages(spec)],
                tip=dict(mesh=store.mesh('lance_tip', front_lances.tip_mesh(spec)), travel_m=front_lances.tip(spec)['travel_m']), tip_x=front_lances.tip(spec)['x1'])


def arm_parts(spec, store, kind):
    """What the arms of one kind share: pylon, tube, joints, sleeve and the place of the head on the tilt joint."""
    first = next(a for a in front_arms.arms(spec) if a['kind'] == kind); turrets = spec['reconciled']['turrets']; joint = spec['reconciled']['telescope']
    half = joint['hinge_half_width_m']; start, end, radius = front_arms.arm_tube(spec, first); sleeve_a, sleeve_b, sleeve_r = front_arms.guard_sleeve(spec, first)
    rod = front_lances.strut_mesh
    meshes = dict(pylon=rod((first['hinge_x'], 0.0, 0.0), (fsh.stations(spec)['truss_aft'], 0.0, 0.0), turrets['pylon_radius_m'], 20), hinge=rod((0.0, 0.0, -half), (0.0, 0.0, half), joint['hinge_radius_m'], 24),
                  tube=rod(start, end, radius, 20), sleeve=rod(sleeve_a, sleeve_b, sleeve_r, 16), roll=front_arms.roll_mesh(spec), knuckle=front_arms.knuckle_mesh(spec, kind))
    mine = [a for a in front_arms.arms(spec) if a['kind'] == kind]
    return dict(azimuths=[a['azimuth'] for a in mine], reserve=[a['reserve'] for a in mine], hinge_x=first['hinge_x'], hinge_r=first['hinge_r'], reach_m=first['reach_m'], joint_m=first['joint_m'],
                seat=list(front_arms.head_seat(spec, kind)), arm={k: store.mesh(f'{kind.lower()}_arm_{k}', v) for k, v in meshes.items()}, leaves=front_arms.lid_leaves(spec, kind),
                open_deg=front_arms.lid_open_deg(spec, kind), half_m=front_arms.head_half_m(spec, kind), head_radius_m=front_arms.head_radius_m(spec, kind))


def guns(spec, store):
    hinge_x, hinge_r = dust_guns.lid_leaf_hinge(spec)
    head = dict(shell=dust_guns.shell_mesh, mirror=dust_guns.mirror_mesh, launcher=dust_guns.launcher_mesh, bearing=dust_guns.bearing_mesh)
    return dict(arm_parts(spec, store, front_arms.GUN), parts={k: store.mesh(f'gun_{k}', build(spec)) for k, build in head.items()}, leaf=store.mesh('gun_leaf', dust_guns.lid_leaf_mesh(spec)), leaf_x=hinge_x, leaf_r=hinge_r,
                inward_limit=front_arms.INWARD_LIMIT, swing_s=front_arms.table(spec)['swing_s'])


def telescopes(spec, store):
    head = dict(barrel=eye_telescope.barrel_mesh, tube=eye_telescope.inner_tube_mesh, mirror=eye_telescope.mirror_mesh, second=eye_telescope.secondary_mesh,
                cooling=eye_telescope.cooling_mesh, bearing=eye_telescope.bearing_mesh)
    hinge_x, hinge_r = eye_telescope.leaf_hinge(spec)
    return dict(arm_parts(spec, store, front_arms.EYE), parts={k: store.mesh(f'eye_{k}', build(spec)) for k, build in head.items()}, leaf=store.mesh('eye_leaf', eye_telescope.leaf_mesh(spec)), leaf_x=hinge_x, leaf_r=hinge_r,
                aperture_m=2 * eye_telescope.sizes(spec)['aperture'])


def scout_fleet(spec, store):
    film, frame = scouts.film_petal_mesh(spec)
    hinge_x, hinge_r = scouts.petal_hinge(spec)
    return dict(bus=store.mesh('scout_bus', scouts.bus_mesh(spec)), dish=store.mesh('scout_dish', scouts.dish_mesh(spec)), petal=store.mesh('scout_petal', scouts.whole_petal(film, frame)),
                petals=scouts.FILM_PETALS, hinge_x=hinge_x, hinge_r=hinge_r, parked=[list(p['p']) for p in scouts.parked(spec)], film_radius_m=scouts.table(spec)['film_radius_m'])


def side_outline(spec):
    """The front seen from the side, for the 2-D pages: shield profile, extended layers and lances (x along the ship, r or z across it)."""
    st = fsh.stations(spec)
    layers = []
    for q in fsh.disruptor_layers(spec):
        travel = front_lances.layer_travel_m(spec, q)
        layers.append(dict(x_nose=fsh.layer_x(spec, q, 0.0)[1] + travel, x_rim=fsh.layer_x(spec, q, st['shield_r'])[1] + travel, standoff_m=q['standoff'] + travel))
    return (dict(face_x=st['face'], profile=part_drawings.measures(spec)['front_dome'], rim_x=st['rim_face'], rim_aft_x=st['truss_aft'], layers=layers),
            dict(root_x=st['face'], tip_x=st['lance_tip_extended'], z=sorted({round(a['z'], 3) for a in front_lances.axes(spec)})))


def shield(spec, store):
    st, neck = fsh.stations(spec), fsh.shield_neck(spec)
    rim = front_lances.turned_profile([(st['truss_aft'], fsh.shield_radius(spec) - 0.5), (st['truss_aft'], fsh.shield_radius(spec)), (st['skin_aft_rim'], fsh.shield_radius(spec))], 96)
    frame = fsh.truss(spec)
    ribs = [front_lances.strut_mesh(a, b, frame['member_radius'], 6) for spoke in frame['spokes'] for _, line in spoke['members'] for a, b in zip(line, line[1:])]
    cover = reconciled.config(spec)['rim_cover']
    return dict(skin=store.mesh('shield_skin', fsh.shield_skin_mesh(spec)), rim=store.mesh('shield_rim', rim), neck=[neck['x0'], neck['x1'], neck['radius']],
                hub=store.mesh('shield_hub', fsh.hub_skin_mesh(spec)), nose_x=st['face'], dome_radius_m=fsh.dome_radius_m(spec), rim_x=st['rim_face'], radius_m=fsh.shield_radius(spec), hull_x=fsh.stations(spec)['spine_end'],
                truss=store.mesh('truss', fsh.merged(ribs)),
                cover=dict(x=reconciled.rim_cover_x(spec), r=[cover['bands_m'][0], cover['bands_m'][-1]], openings=[list(o) for o in reconciled.beam_openings(spec)]))


def whole_ship(spec):
    """The ship behind the shield in plain solids, for the pictures of the turn and of braking."""
    m = part_drawings.measures(spec)
    return dict(spine_r=m['spine_r'], blades_deg=m['blade_deg'], blade_x=[m['blade_aft_x'], m['blade_front_x'], m['cool_front_x']], blade_r=m['blade_r'], ring_x=[m['ring_x'], m['ring_x'] + m['ring_step_m']], ring_r=m['ring_r'],
                stern_dome=[p for p in m['stern_dome'] if p[1] >= 0], engine_x=m['engine_x'], engine_r=m['engine_r'], engine_z=m['engine_z'], tanks=[dict(y=t['y'], z=t['z'], r=t['a'], x=[t['x0'], t['x1']]) for t in m['tanks']])


def model(spec):
    store = Store()
    rows, struck, panel = layers(spec, store)
    out = dict(contract='WF_FRONT_MODEL', version=2, frame='ship, metres, +X bow, +Z dorsal', shield=shield(spec, store), layers=rows, hit=struck, panel=panel, plate_count=panel['per_layer'],
               magazine=magazine(spec, store), lances=lances(spec, store), guns=guns(spec, store), telescopes=telescopes(spec, store), scouts=scout_fleet(spec, store), drone=store.mesh('drone', drone(spec)), whole=whole_ship(spec))
    out['meshes'] = store.meshes
    out['points'] = len(store.points) // 3
    return out, store.bytes()


def write(spec, folder):
    out, blob = model(spec)
    name = f'front-{hashlib.sha256(blob).hexdigest()[:12]}.bin'
    (folder / name).write_bytes(blob)
    (folder / 'front.json').write_text(json.dumps({**out, 'file': name}, separators=(',', ':'), default=lambda v: round(v, 5)))
    return ['front.json', name]


if __name__ == '__main__':
    import spec
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        for name in write(spec.load(ROOT)[0], Path(folder)):
            print(name, (Path(folder) / name).stat().st_size)
