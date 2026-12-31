"""Front protection of G.U. WAYFARER 001: lances, front layers and shield shape compared with one dust model.

    python3 lab/studies/front-protection/study.py        writes results/front_protection.json and TABLE.md

Dust, damage and timeline are the ones of lab/studies/dust-protection-system (reference leg of lab/studies/mission-replay); the study stops
when it does not reproduce their 6,714 grains. Every field, gun and veil counts as zero. Nothing here changes a parameter of the ship.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'lab' / 'studies' / 'dust-protection-system'))
import architecture as A  # noqa: E402

P = A.P
RULE = P.TARGET
G0 = 9.80665
CASES = {'thin': 'LOW', 'expected': 'NOMINAL', 'worst': 'HIGH', 'expected, out of the dust plane': 'NOMINAL_HILAT'}

SHIELD_RADIUS_M = 45.0
RIM_FACE_X_M = 174.9938
ENGINE_END_X_M = -200.0
LENGTH_LIMIT_M = 390.0
TODAY_CONE_DEPTH_M = 3.0
DOME_BANDS = 12
TODAY_HUB_RADIUS_M = 7.4
TODAY_LAYER_STANDOFF_M = 2.0
TODAY_LANCE_M = 12.0
STOWED_LAYER_STACK_M = 3.0
SHIELD_BASE_MASS_T = 100.0

SHIP_DRY_T = 8269.483768383507
SHIP_DEPARTURE_T = 18810.819149581504
SHIP_END_T = 8476.464183719563

AXIAL_G = 0.56
THRUST_RAMP = 1.12
ULTIMATE = 1.4
LATERAL_G = 0.05
SURGE_AXIAL_G = 1.5
SHIP_MODES_HZ = (0.09, 0.16)
LANCE_MODE_TARGET_HZ = 0.5

CFRP_E_PA = 150e9
CFRP_RHO = 1600.0
CFRP_ALLOWABLE_PA = 300e6
JOINT_STIFFNESS_SHARE = 0.5
STAGE_OVERLAP_MASS_FACTOR = 1.35
LANCE_ROOT_FITTING_KG = 250.0
FRAME_BEAM_KG_M = 4.6
SMALL_LANCE_RADII_M = (0.88, 0.76, 0.64, 0.52)
LARGE_LANCE_RADII_M = (1.5, 1.32, 1.14, 0.96)
FRAME_LINE_M = 12 * SHIELD_RADIUS_M + 2 * math.pi * (SHIELD_RADIUS_M + 20.0)
GRAIN_LAYER_VAPOUR_J_KG = 60e6


def reference_leg():
    dpa1 = json.loads(A.DPA1.read_text())
    faces, _ = A.R.dust_items(dpa1)
    legs = {x['id']: x for x in A.R.SCENARIOS}
    segments = A.segments(A.R.ship(), legs['ref'])
    known = P.events(faces['brow'], segments, P.bumper_defeat_energy(TODAY_LAYER_STANDOFF_M, 'NOMINAL'), 'NOMINAL')
    if abs(known - 6714) > 1:
        raise SystemExit(f'reference leg gives {known:.1f} grains, the dust record says 6,714')
    return faces['brow'], segments


class Exposure:
    """Grains through the front per square metre, against the local stand-off and slope."""

    def __init__(self, face, segments):
        self.face, self.segments, self.cache = face, segments, {}

    def per_m2(self, standoff_m, slope_deg, case):
        energy = P.bumper_defeat_energy(standoff_m, case) / math.cos(math.radians(slope_deg))
        key = (round(math.log(energy), 3), case)
        if key not in self.cache:
            self.cache[key] = P.events(dict(self.face, area_m2=1.0), self.segments, math.exp(key[0]), case)
        return self.cache[key]

    def erosion_kg_m2(self, case):
        return P.energy_fluence(self.face, self.segments, case) / GRAIN_LAYER_VAPOUR_J_KG


def cone(slope_deg, nose_radius_m):
    """A cone with a flat nose, rim fixed at r 45 m."""
    slope = math.radians(slope_deg)
    projected_cone = math.pi * (SHIELD_RADIUS_M ** 2 - nose_radius_m ** 2)
    nose = math.pi * nose_radius_m ** 2
    depth = (SHIELD_RADIUS_M - nose_radius_m) * math.tan(slope)
    return dict(slope_deg=slope_deg, nose_radius_m=nose_radius_m, depth_m=depth, nose_x_m=RIM_FACE_X_M + depth, nose_m2=nose,
                projected_cone_m2=projected_cone, surface_m2=nose + projected_cone / math.cos(slope),
                faces=[dict(area_m2=nose, slope_deg=0.0), dict(area_m2=projected_cone, slope_deg=slope_deg)])


def dome(depth_m):
    """A shallow part of a sphere without a flat nose, rim fixed at r 45 m, counted in DOME_BANDS bands of equal projected area."""
    radius_m = (SHIELD_RADIUS_M ** 2 + depth_m ** 2) / (2 * depth_m)
    front_m2 = math.pi * SHIELD_RADIUS_M ** 2
    slopes_deg = [math.degrees(math.asin(SHIELD_RADIUS_M * math.sqrt((k + 0.5) / DOME_BANDS) / radius_m)) for k in range(DOME_BANDS)]
    return dict(radius_m=radius_m, rim_slope_deg=math.degrees(math.asin(SHIELD_RADIUS_M / radius_m)), depth_m=depth_m, nose_x_m=RIM_FACE_X_M + depth_m,
                surface_m2=2 * math.pi * radius_m * depth_m, faces=[dict(area_m2=front_m2 / DOME_BANDS, slope_deg=slope) for slope in slopes_deg])


def cone_of_depth(slope_deg, depth_m):
    return cone(slope_deg, SHIELD_RADIUS_M - depth_m / math.tan(math.radians(slope_deg)))


def deepest_cone_m():
    return ENGINE_END_X_M + LENGTH_LIMIT_M - STOWED_LAYER_STACK_M - RIM_FACE_X_M


TODAY = cone(math.degrees(math.atan(TODAY_CONE_DEPTH_M / (SHIELD_RADIUS_M - TODAY_HUB_RADIUS_M))), TODAY_HUB_RADIUS_M)


def grains(exposure, shape, standoff_m, case):
    return sum(face['area_m2'] * exposure.per_m2(standoff_m, face['slope_deg'], case) for face in shape['faces'])


def front_m2(shape):
    return sum(face['area_m2'] for face in shape['faces'])


def layer_kg_m2(standoff_m):
    return P.bumper_kg_m2(standoff_m, 'NOMINAL')[0]


def layer_mass_t(shape, standoff_m):
    return shape['surface_m2'] * layer_kg_m2(standoff_m) / 1e3


def frame_mass_t():
    return FRAME_LINE_M * FRAME_BEAM_KG_M / 1e3


def tube(radius_m, wall_m):
    area = 2 * math.pi * radius_m * wall_m
    return area, area * radius_m ** 2 / 2


def stages(length_m, radii_m):
    step = length_m / len(radii_m)
    return [(k * step, (k + 1) * step, r) for k, r in enumerate(radii_m)]


def bending_compliance_m_n(length_m, radii_m, wall_m):
    """Tip deflection per newton at the tip of a stepped cantilever held at the shield."""
    return sum(((length_m - a) ** 3 - (length_m - b) ** 3) / (3 * CFRP_E_PA * tube(r, wall_m)[1] * JOINT_STIFFNESS_SHARE)
               for a, b, r in stages(length_m, radii_m))


def lance_check(length_m, tip_kg, radii_m, wall_m, axial_g=AXIAL_G * THRUST_RAMP):
    own_kg = sum((b - a) * tube(r, wall_m)[0] * CFRP_RHO * STAGE_OVERLAP_MASS_FACTOR for a, b, r in stages(length_m, radii_m))
    stiffness_n_m = 1 / bending_compliance_m_n(length_m, radii_m, wall_m)
    axial_n = (tip_kg + 0.3 * own_kg) * axial_g * G0
    buckling_n = stiffness_n_m * length_m * math.pi ** 2 / 12
    softened = max(1e-6, 1 - axial_n / buckling_n)
    mode_hz = math.sqrt(stiffness_n_m * softened / (tip_kg + 0.24 * own_kg)) / (2 * math.pi)
    lateral = LATERAL_G * G0
    amplification = 1 / max(1e-6, 1 - axial_n * ULTIMATE / buckling_n)
    stress = max(((tip_kg * (length_m - a) + own_kg * (length_m - a) ** 2 / (2 * length_m)) * lateral * ULTIMATE * amplification * r / tube(r, wall_m)[1]
                  + (tip_kg + own_kg) * axial_g * ULTIMATE * G0 / tube(r, wall_m)[0]) for a, b, r in stages(length_m, radii_m))
    return dict(length_m=length_m, radii_m=list(radii_m), wall_mm=1e3 * wall_m, tip_kg=tip_kg, own_kg=own_kg + LANCE_ROOT_FITTING_KG, first_mode_hz=mode_hz,
                buckling_margin=buckling_n / (axial_n * ULTIMATE), stress_margin=CFRP_ALLOWABLE_PA / stress,
                tip_sway_m=(tip_kg + 0.375 * own_kg) * lateral / stiffness_n_m / softened)


def lightest_lance(length_m, tip_kg, radii_m):
    wall_m = 0.003
    while True:
        check = lance_check(length_m, tip_kg, radii_m, wall_m)
        if check['first_mode_hz'] >= LANCE_MODE_TARGET_HZ and min(check['buckling_margin'], check['stress_margin']) >= 1.0:
            return check
        wall_m += 0.0005


def lances(count, length_m, carried, radii_m):
    """`carried`: {stand-off: tonnes}. A layer below the tip loads the bending mode by (stand-off / length) cubed."""
    felt_t = sum(t * (x / length_m) ** 3 for x, t in carried.items())
    one = lightest_lance(length_m, 1e3 * felt_t / count, radii_m)
    wall_m = one['wall_mm'] / 1e3
    lost = lance_check(length_m, 1e3 * felt_t / max(1, count - 1), radii_m, wall_m)
    surge = lance_check(length_m, 1e3 * sum(carried.values()) / count, radii_m, wall_m, SURGE_AXIAL_G * THRUST_RAMP)
    return dict(count=count, each=one, mass_t=count * one['own_kg'] / 1e3,
                one_lost=dict(holds=count > 1 and min(lost['buckling_margin'], lost['stress_margin']) >= 1.0, first_mode_hz=lost['first_mode_hz']),
                surge_1_5_g_extended=min(surge['buckling_margin'], surge['stress_margin']) >= 1.0)


def propellant_t(added_dry_t):
    return added_dry_t * (SHIP_DEPARTURE_T / SHIP_END_T - 1)


def loss_case(exposure, shape, standoffs_m, lost_share, case='NOMINAL'):
    """The outermost layer is missing over a share of the front for a whole leg; the next layer behind it still stands."""
    whole = grains(exposure, shape, max(standoffs_m), case)
    behind = sorted(standoffs_m)[-2] if len(standoffs_m) > 1 else None
    if behind is None:
        fallback = front_m2(shape) * P.events(dict(exposure.face, area_m2=1.0), exposure.segments, P.perforation_energy(0.005, P.K_CRATER[case]), case)
    else:
        fallback = grains(exposure, shape, behind, case)
    return whole * (1 - lost_share) + fallback * lost_share


def variant(exposure, key, label, shape, standoffs_m, count, radii_m):
    today = key == 'A'
    furthest = max(standoffs_m)
    row = dict(id=key, label=label, shape=shape, standoffs_m=standoffs_m)
    row['grains_per_leg'] = {name: grains(exposure, shape, furthest, case) for name, case in CASES.items()}
    row['panel_lost'] = loss_case(exposure, shape, standoffs_m, 10.0 / (math.pi * SHIELD_RADIUS_M ** 2))
    row['sector_lost'] = loss_case(exposure, shape, standoffs_m, 1 / 6)
    layers_t = sum(layer_mass_t(shape, x) for x in standoffs_m)
    moving = [x for x in standoffs_m if x > TODAY_LAYER_STANDOFF_M]
    frames_t = len(moving) * frame_mass_t()
    shield_growth_t = SHIELD_BASE_MASS_T * (shape['surface_m2'] / TODAY['surface_m2'] - 1)
    if today:
        row['lances'] = None
        lance_t = 0.0
    else:
        row['lances'] = lances(count, furthest, {x: layer_mass_t(shape, x) + frame_mass_t() for x in moving}, radii_m)
        lance_t = row['lances']['mass_t']
    row['mass_t'] = dict(layers=layers_t, frames=frames_t, lances=lance_t, shield_growth=shield_growth_t)
    today_layer_t = layer_mass_t(TODAY, TODAY_LAYER_STANDOFF_M)
    row['added_dry_t'] = layers_t - today_layer_t + frames_t + lance_t + shield_growth_t
    row['added_propellant_t'] = propellant_t(row['added_dry_t'])
    stowed_front = shape['nose_x_m'] + (TODAY_LANCE_M if today else STOWED_LAYER_STACK_M)
    row['stowed_length_m'] = stowed_front - ENGINE_END_X_M
    row['fits_length_limit'] = row['stowed_length_m'] <= LENGTH_LIMIT_M + 0.02
    row['extended_length_m'] = shape['nose_x_m'] + (TODAY_LANCE_M if today else furthest + 0.5) - ENGINE_END_X_M
    row['braking_back_gap_m'] = shape['depth_m'] + 3.5
    return row


def build():
    face, segments = reference_leg()
    exposure = Exposure(face, segments)
    fitted = cone_of_depth(30.0, deepest_cone_m())
    rows = [variant(exposure, 'A', 'Today: 1 lance of 12 m, layer at 2 m', TODAY, [2.0], 1, None)]
    for key, count, radii, name in (('B', 1, LARGE_LANCE_RADII_M, '1 large lance'), ('C', 7, SMALL_LANCE_RADII_M, '1 large and 6 smaller lances')):
        for far in (10.0, 43.0):
            rows.append(variant(exposure, f'{key}{far:.0f}', f'{name}, layer at {far:.0f} m, flat shield', TODAY, [far], count, radii))
    for slope in (20.0, 30.0, 45.0):
        rows.append(variant(exposure, f'D{slope:.0f}', f'C with a full cone of {slope:.0f} degrees', cone(slope, 0.0), [43.0], 7, SMALL_LANCE_RADII_M))
    rows.append(variant(exposure, 'D30n', 'C with 30 degrees and a flat nose', fitted, [43.0], 7, SMALL_LANCE_RADII_M))
    rows.append(variant(exposure, 'E2', 'D30n with two layers, 10 and 43 m', fitted, [10.0, 43.0], 7, SMALL_LANCE_RADII_M))
    rows.append(variant(exposure, 'E3', 'D30n with three layers, 2, 10 and 43 m', fitted, [2.0, 10.0, 43.0], 7, SMALL_LANCE_RADII_M))
    rows.append(variant(exposure, 'F', 'E2 with the near layer on the first lance stage, 12 and 43 m', fitted, [12.0, 43.0], 7, SMALL_LANCE_RADII_M))
    rows.append(variant(exposure, 'G', 'Chosen: F as one shallow dome of the same depth', dome(deepest_cone_m()), [12.0, 43.0], 7, SMALL_LANCE_RADII_M))
    return dict(study='lab/studies/front-protection', leg='mission-replay reference leg', status='ESTIMATE on extrapolated dust rules; a ranking, not a prediction',
                rule_expected_grains=RULE, loads=dict(axial_g=AXIAL_G, thrust_ramp=THRUST_RAMP, ultimate=ULTIMATE, lateral_g=LATERAL_G, ship_first_modes_hz=SHIP_MODES_HZ,
                                                      lance_mode_target_hz=LANCE_MODE_TARGET_HZ),
                fiction_counted=False, deepest_cone_within_length_limit_m=deepest_cone_m(),
                layer_loss_kg_m2_per_leg={name: exposure.erosion_kg_m2(case) for name, case in CASES.items()},
                layer_kg_m2={str(x): layer_kg_m2(x) for x in (2.0, 10.0, 12.0, 43.0)}, variants=rows, recommended='F')


def number(x):
    return f'{x:,.0f}' if x >= 100 else f'{x:.2g}'


def table(result):
    head = ('| Variant | Grains, thin | expected | worst | expected, off the dust plane | One panel lost | One sixth of the front layer lost | Layers, frames, lances, shield (t) '
            '| Added dry (t) | Added propellant (t) | Lance mode (Hz) | One lance lost | Stowed / extended (m) |')
    lines = [head, '|' + ' --- |' * 13]
    for r in result['variants']:
        g, m, lance = r['grains_per_leg'], r['mass_t'], r['lances']
        lines.append('| ' + ' | '.join([
            f"{r['id']}. {r['label']}", *(number(v) for v in g.values()), number(r['panel_lost']), number(r['sector_lost']),
            f"{m['layers']:.1f} + {m['frames']:.1f} + {m['lances']:.1f} + {m['shield_growth']:.1f}", f"{r['added_dry_t']:.1f}", f"{r['added_propellant_t']:.1f}",
            f"{lance['each']['first_mode_hz']:.2f}" if lance else 'n/a',
            'n/a' if not lance else ('holds' if lance['one_lost']['holds'] else 'layer lost'),
            f"{r['stowed_length_m']:.0f}{'' if r['fits_length_limit'] else ' (too long)'} / {r['extended_length_m']:.0f}"]) + ' |')
    return '\n'.join(lines) + '\n'


def main():
    result = A._r(build())
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'front_protection.json').write_text(json.dumps(result, indent=1) + '\n')
    (HERE / 'TABLE.md').write_text(table(result))
    print(table(result))


if __name__ == '__main__':
    main()
