"""The numbers behind ring B's four practice panels (#402): data/simulations/wf_ring_b_making.json, for godot/scripts/making/.

    python3 src/wayfarer/ring_b_making.py      # writes the file

The lattice law comes from [vertex_fiji], the drone from drone_bodies.py (its real shapes, seen from one side), the weight on the floor from
the ring's spin and the thrust from the load case the ship is held to; the pieces to practise on from data/ring_b_making.toml.
"""
import json
import math
import tomllib
from pathlib import Path

import drone_bodies
import production_detail
import ring_circulation

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'data/ring_b_making.toml'
OUTPUT = ROOT/'data/simulations/wf_ring_b_making.json'
G0 = 9.80665
LID_PARTS = {'BODY_SHELL', 'CARGO_CRADLE', 'CARGO_CARTRIDGE', 'SENSOR_MAST', 'CAMERA', 'STATUS_LAMP', 'HARDWARE_STOP'}
ARM_PARTS = {'ARM', 'GRIPPER'}
WHAT_IS_INSIDE = ('battery', 'drives', 'avionics')
LIGHT = (0.35, -0.55, 0.76)


def bore_g(bore_mm, sleeve, density_kg_m3):
    return math.pi/4*(sleeve['outer_mm']**2-bore_mm**2)*sleeve['high_mm']*1e-9*density_kg_m3*1e3


def fabrication(ship, sleeve):
    density = ship['physics']['fuel_loads']['strut_density_kg_m3']
    bores = [sleeve['printed_bore_mm']]
    while bores[-1]-sleeve['shaft_mm'] <= sleeve['snug_gap_mm'][1]:
        bores.append(round(bores[-1]+sleeve['pass_mm'], 3))
    return dict(sleeve, bores_mm=bores, part_g=[round(bore_g(b, sleeve, density), 2) for b in bores])


def lattice(ship, sample):
    law = ship['vertex_fiji']
    return dict(sample, grows_from_K=law['T_activation_K'], full_at_K=law['T_saturation_K'], lets_go_at_K=law['T_release_K'],
                locks_up_at_K=law['T_quench_K'], works_at_K=law['T_operating_K'], times_at_most=law['A_max'])


def burn(ship, practice):
    spin_rad_s = ship['habitat']['rpm']*math.tau/60
    return dict(practice, floor_g=round(spin_rad_s**2*ring_circulation.floor_r(ship)/G0, 4), thrust_g=ship['physics']['fuel_loads']['design_accel_g'],
                ring_stop_s=ship['physics']['rotor_operations']['spin_up_time_s'])


def _unit(v):
    long = math.sqrt(sum(x*x for x in v))
    return tuple(x/long for x in v)


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def on_screen(linear):
    return 12.92*linear if linear <= 0.0031308 else 1.055*linear**(1/2.4)-0.055


class View:
    """A parallel view of the drone: x to the right of the picture, y down, metres."""

    def __init__(self, seen_from_deg):
        turn, up = map(math.radians, seen_from_deg)
        self.toward_the_eye = (math.sin(turn)*math.cos(up), -math.cos(turn)*math.cos(up), math.sin(up))
        self.right = (math.cos(turn), math.sin(turn), 0.0)
        self.up = production_detail.cross(self.toward_the_eye, self.right)

    def flat(self, p):
        return [round(_dot(p, self.right), 4), round(-_dot(p, self.up), 4)]

    def faces(self, solid):
        """Depth, brightness and outline of the solid's faces that look at the eye."""
        points, faces = solid[0], production_detail.outward(*solid)
        for face in faces:
            a, b, c = (points[i] for i in face[:3])
            normal = production_detail.cross([b[k]-a[k] for k in range(3)], [c[k]-b[k] for k in range(3)])
            if _dot(normal, self.toward_the_eye) > 1e-12:
                depth = sum(_dot(points[i], self.toward_the_eye) for i in face)/len(face)
                yield depth, round(0.55+0.45*max(0.0, _dot(_unit(normal), _unit(LIGHT))), 3), [self.flat(points[i]) for i in face]


def _solid(shape, frame, round_faces):
    turn, at = frame
    put = lambda p: tuple(x+y for x, y in zip(drone_bodies._app(turn, p), at))
    if shape['kind'] == 'box':
        points, faces = production_detail.box(shape['c'], drone_bodies.I3, shape['s'])
    elif shape['kind'] == 'cyl':
        points, faces = production_detail.rod(shape['a'], shape['b'], shape['r'], round_faces)
    else:
        return None
    return [put(p) for p in points], faces


def drone(ship, bodies, picture):
    body = drone_bodies.bodies(ship, bodies)[picture['class']]
    view = View(picture['seen_from_deg'])
    colour = {name: [on_screen(x) for x in values[:3]] for name, values in bodies['palette'].items() if isinstance(values, list)}
    reaching = next(joints for _, joints in body.actions['arm_pick']['keys'] if any(joints.values()))
    chassis = next(q for q in body.shapes if q['part'] == 'CHASSIS')

    def group(chosen, joints=None):
        frames, faces = drone_bodies.pose(body, joints), []
        for shape in filter(chosen, body.shapes):
            solid = _solid(shape, frames[shape['node']], picture['round_faces'])
            if solid:
                faces += [(depth, dict(ink=[round(c*light, 3) for c in colour[shape['mat']]], at=outline)) for depth, light, outline in view.faces(solid)]
        return [face for _, face in sorted(faces, key=lambda f: f[0])]

    top = chassis['c'][2]+chassis['s'][2]/2
    long, wide = chassis['s'][0]*0.9, chassis['s'][1]*0.8
    inside = []
    for k, name in enumerate(WHAT_IS_INSIDE):
        x0, x1 = (chassis['c'][0]-long/2+long*(k+edge)/len(WHAT_IS_INSIDE) for edge in (0.05, 0.95))
        inside.append(dict(name=name, at=[view.flat((x, y, top)) for x, y in ((x0, -wide/2), (x1, -wide/2), (x1, wide/2), (x0, wide/2))]))
    low, high = drone_bodies.envelope(body)
    return dict(picture, long_m=round(high[0]-low[0], 3), wide_m=round(high[1]-low[1], 3), high_m=round(high[2]-low[2], 3), title=body.title.split(' deck')[0], inside=inside,
                body=group(lambda q: q['part'] not in LID_PARTS | ARM_PARTS), lid=group(lambda q: q['part'] in LID_PARTS),
                arm=group(lambda q: q['part'] in ARM_PARTS), arm_reaching=group(lambda q: q['part'] in ARM_PARTS, reaching))


def numbers():
    ship, bodies = drone_bodies.load(ROOT)
    q = tomllib.loads(SOURCE.read_text())
    return dict(status=q['status'], rooms=q['rooms'], fabrication=fabrication(ship, q['sleeve']), lattice=lattice(ship, q['sample']),
                drone=drone(ship, bodies, q['drone']), burn=burn(ship, q['burn']))


if __name__ == '__main__':
    OUTPUT.write_text(json.dumps(numbers(), separators=(',', ':'))+'\n')
    print(f'{OUTPUT.relative_to(ROOT)}: {OUTPUT.stat().st_size} bytes')
