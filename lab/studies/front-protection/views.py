"""Which directions the four swung-out telescopes see past the Bow Shield and the front layers, stowed and extended."""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]/'src/wayfarer'))
import forward_shield as fsh
import front_lances
import reconciled
import spec

DIRECTIONS = 20000
DISC_SECTIONS = 16


def telescope_centres(s):
    t = reconciled.config(s)['turrets']
    out = []
    for q in reconciled.turrets(s):
        azimuth = math.radians(q['azimuth_deg'])
        out.append((q['hinge'][0], (t['hinge_r_m']+t['arm_len_m'])*math.cos(azimuth), (t['hinge_r_m']+t['arm_len_m'])*math.sin(azimuth)))
    return out


def blocking_discs(s, extended):
    """Sections (x, radius) of the solid front: the shield cone and each front layer at its place."""
    rim_r = fsh.shield_radius(s); nose_r = fsh.cone_start_radius(s); radii = [rim_r+(nose_r-rim_r)*k/DISC_SECTIONS for k in range(DISC_SECTIONS+1)]
    cone = [(fsh.face_x_at(s, r), r) for r in radii]; nose_x = fsh.stations(s)['face']
    q = front_lances.layers_table(s)
    return cone+[(nose_x+standoff, rim_r) for standoff in q['extended_standoff_m' if extended else 'stowed_standoff_m']]


def sky(count):
    """Even directions over the whole sphere, +x along the flight."""
    turn = math.pi*(3-math.sqrt(5))
    for k in range(count):
        x = 1-2*(k+0.5)/count; r = math.sqrt(1-x*x)
        yield x, r*math.cos(turn*k), r*math.sin(turn*k)


def sees(origin, direction, discs):
    for x, radius in discs:
        reach = (x-origin[0])/direction[0] if direction[0] else -1.0
        if reach > 0 and math.hypot(origin[1]+reach*direction[1], origin[2]+reach*direction[2]) < radius:
            return False
    return True


def forward_view(s, extended):
    discs, heads = blocking_discs(s, extended), telescope_centres(s)
    seen_by = [sum(sees(h, d, discs) for h in heads) for d in sky(DIRECTIONS) if d[0] > 0]
    return dict(seen_by_one_share=sum(n > 0 for n in seen_by)/len(seen_by), seen_by_two_share=sum(n > 1 for n in seen_by)/len(seen_by),
                straight_ahead=sum(sees(h, (1.0, 0.0, 0.0), discs) for h in heads))


def result(s):
    return dict(study='lab/studies/front-protection', status='ray count past the shield and the layers; hull and radiators lie behind and are not counted',
                stowed=forward_view(s, False), extended=forward_view(s, True))


if __name__ == '__main__':
    out = result(spec.load()[0])
    (HERE/'results/views.json').write_text(json.dumps(out, indent=1)+'\n')
    print(json.dumps(out, indent=1))
