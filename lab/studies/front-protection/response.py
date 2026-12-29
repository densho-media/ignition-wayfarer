"""What the ship can still do when a piece is seen ahead: time, energy and answer for each size, speed and warning distance (issues 90 and 92).

    python3 lab/studies/front-protection/response.py        writes results/response.json

The front layer and the shield are counted with the dust rules of study.py. Warning distances, the dust guns and the sidestep are assumptions of
the story; no number of grains depends on them.
"""
import json
import math
import sys
import tomllib

import study
from study import A, HERE, P, ROOT

SHIP = tomllib.loads((ROOT / 'data' / 'wayfarer_3d.toml').read_text())
CONE = SHIP['forward_shield']['steep_cone']
LAYERS_M = SHIP['forward_shield']['front_layers']['extended_standoff_m']
THIN_WALL_M = 0.005
STORE_J = 20e6
HEAD_RADIUS_M = SHIP['forward_shield']['gun_arms']['head_radius_m']
GUNS = len(SHIP['reconciled']['front_arms']['gun_azimuths_deg'])
GUNS_FACING = GUNS // 2
GUN_RING_RADIUS_M = SHIP['reconciled']['turrets']['hinge_r_m'] + SHIP['reconciled']['turrets']['arm_len_m']

SIZES = {'grain': 1e-9, 'milligram': 1e-6, 'gram': 1e-3, 'kilogram': 1.0}
SPEEDS_KM_S = {'slow': 1000.0, 'half': 2400.0, 'cruise': 4797.0}
WARNINGS_KM = {'none': 0.0, '1000': 1e3, '10000': 1e4, '30000': 3e4, '100000': 1e5, '150000': 1.5e5, '300000': 3e5}
MAP_WARNING_S = 86400.0
SMALLEST_SEEN_KG = 1e-7

ASSUMED = dict(sidestep_m_s2=0.1, sidestep_m=study.SHIELD_RADIUS_M, guns_out_s=2.0, lids_shut_s=1.0, turrets_out_s=20.0, light_share=0.5, hammer_light_J=2e7, hammer_charge_s=600.0, absorbed_share=0.5, wavelength_m=3e-7,
               vaporise_J_kg=1e7, vapour_spread_m_s=1000.0, push_N_s_per_J=5e-5, push_sideways_share=0.1, head_kg=800.0, head_J_kg_K=800.0,
               head_radiating_K=300.0, head_emissivity=0.9, grain_reflects=0.1, photons_for_a_find=10.0, arrival_half_angle_deg=0.18)
PLANCK_C = 6.62607015e-34 * 299792458.0
STEFAN = 5.670374419e-8


def grain_radius_m(mass_kg):
    return (3 * mass_kg / (4 * math.pi * P.RHO_GRAIN)) ** (1 / 3)


def outline_m2(mass_kg):
    return math.pi * grain_radius_m(mass_kg) ** 2


def mirrors_m2(guns=GUNS):
    return guns * math.pi * HEAD_RADIUS_M ** 2


def light_J():
    return STORE_J * ASSUMED['light_share']


def light_to_vaporise_J(mass_kg):
    return mass_kg * ASSUMED['vaporise_J_kg'] / ASSUMED['absorbed_share']


def share_on_target(mass_kg, distance_m, guns=GUNS):
    return min(1.0, mirrors_m2(guns) * outline_m2(mass_kg) / (ASSUMED['wavelength_m'] * distance_m) ** 2) if distance_m > 0 else 1.0


def furthest_vaporising_m(mass_kg, guns=GUNS):
    need = light_to_vaporise_J(mass_kg)
    return 0.0 if need > light_J() else math.sqrt(light_J() / need * mirrors_m2(guns) * outline_m2(mass_kg)) / ASSUMED['wavelength_m']


def vapour_load_J_m2(energy_J, distance_m, speed_m_s):
    spread_m = ASSUMED['vapour_spread_m_s'] * distance_m / speed_m_s
    return P.BUMPER['NOMINAL']['g'] * energy_J / (math.pi * spread_m ** 2)


def layer_verdict(energy_J):
    limit = {case: P.bumper_defeat_energy(max(LAYERS_M), case) for case in ('HIGH', 'NOMINAL', 'LOW')}
    return next((word for word, case in (('stopped', 'HIGH'), ('stopped by the rule', 'NOMINAL'), ('open', 'LOW')) if energy_J <= limit[case]), 'through')


def bare_verdict(energy_J):
    limit = {case: P.perforation_energy(THIN_WALL_M, P.K_CRATER[case]) for case in ('HIGH', 'NOMINAL', 'LOW')}
    return 'stopped' if energy_J <= limit['HIGH'] else 'open' if energy_J <= limit['LOW'] else 'through'


def shot(mass_kg, speed_m_s, distance_m, guns):
    """The earliest shot that turns the whole piece to vapour, or None when it is too heavy or already too close."""
    fire_m = min(distance_m - speed_m_s * ASSUMED['guns_out_s'], furthest_vaporising_m(mass_kg, guns))
    if fire_m <= 0:
        return None
    load = vapour_load_J_m2(mass_kg * speed_m_s ** 2 / 2, fire_m, speed_m_s)
    return dict(guns=guns, fire_km=fire_m / 1e3, light_J=light_to_vaporise_J(mass_kg) / share_on_target(mass_kg, fire_m, guns), vapour_load_J_m2=load,
                spread_m=ASSUMED['vapour_spread_m_s'] * fire_m / speed_m_s, harmless=load <= P.BUMPER['NOMINAL']['F_allow'])


def hammer(mass_kg, speed_m_s, distance_m):
    """The same mirrors with short waves and a store charged beforehand: all of the light lands on a piece that light alone cannot turn to vapour."""
    fire_m = distance_m - speed_m_s * ASSUMED['guns_out_s']
    if fire_m <= 0 or not light_J() < light_to_vaporise_J(mass_kg) <= ASSUMED['hammer_light_J']:
        return None
    load = vapour_load_J_m2(mass_kg * speed_m_s ** 2 / 2, fire_m, speed_m_s)
    return dict(fire_km=fire_m / 1e3, light_J=light_to_vaporise_J(mass_kg), vapour_load_J_m2=load, spread_m=ASSUMED['vapour_spread_m_s'] * fire_m / speed_m_s, harmless=load <= P.BUMPER['NOMINAL']['F_allow'],
                longest_wave_nm=2 * grain_radius_m(mass_kg) * 2 * HEAD_RADIUS_M / 2.44 / fire_m * 1e9)


def sideways_push_m(mass_kg, speed_m_s, distance_m):
    fire_m = distance_m - speed_m_s * ASSUMED['guns_out_s']
    if fire_m <= 0:
        return 0.0
    return light_J() * share_on_target(mass_kg, fire_m) * ASSUMED['push_N_s_per_J'] * ASSUMED['push_sideways_share'] / mass_kg * fire_m / speed_m_s


def respond(mass_kg, speed_m_s, distance_m):
    energy_J = mass_kg * speed_m_s ** 2 / 2; seen = distance_m > 0 and mass_kg >= SMALLEST_SEEN_KG
    time_s = distance_m / speed_m_s if seen else 0.0
    shots = [q for q in (shot(mass_kg, speed_m_s, distance_m, n) for n in (GUNS_FACING, GUNS)) if q] if seen else []
    best = next((q for q in shots if q['harmless']), shots[-1] if shots else None)
    sidestep_s = math.sqrt(2 * ASSUMED['sidestep_m'] / ASSUMED['sidestep_m_s2'])
    push_m = sideways_push_m(mass_kg, speed_m_s, distance_m) if seen and not shots else 0.0; strike = hammer(mass_kg, speed_m_s, distance_m) if seen else None
    options = dict(vaporise=bool(best and best['harmless']), hammer=bool(strike and strike['harmless']), sidestep=time_s >= sidestep_s, push=push_m >= ASSUMED['sidestep_m'], close=time_s >= ASSUMED['lids_shut_s'])
    return dict(energy_J=energy_J, seen=seen, time_s=time_s, sidestep_s=sidestep_s, shot=best, hammer=strike, push_m=push_m, options=options, layer=layer_verdict(energy_J), bare=bare_verdict(energy_J))


def met_per_leg(face, segments, mass_kg):
    cases = P.E.CASE['NOMINAL']
    return face['area_m2'] * sum(P.N_pop(mass_kg, s['r'], cases)[p] * s['ds'] for s in segments if s['orient'] != 'BROADSIDE' for p in P.POPS if P.exposed(face, s, p))


def switched_off(exposure):
    shape = study.cone_of_depth(CONE['slope_deg'], study.deepest_cone_m()); near, far = sorted(LAYERS_M); front = shape['nose_m2'] + shape['projected_cone_m2']
    whole = study.grains(exposure, shape, far, 'NOMINAL')
    bare = front * P.events(dict(exposure.face, area_m2=1.0), exposure.segments, P.perforation_energy(THIN_WALL_M, P.K_CRATER['NOMINAL']), 'NOMINAL')
    return dict(all_on=whole, without_guns=whole, without_lance_field=whole, without_telescopes=whole, without_far_layer=study.grains(exposure, shape, near, 'NOMINAL'), without_both_layers=bare,
                one_panel_lost=study.loss_case(exposure, shape, LAYERS_M, 10.0 / (math.pi * study.SHIELD_RADIUS_M ** 2)))


def holes():
    """Hole in the far layer, from the grain model of lab/studies/dust-impacts."""
    sys.path.insert(0, str(HERE.parent / 'dust-shield-validity'))
    import validity
    return {f'{size}|{speed}': validity.dust.impact(mass, v * 1e3, standoff_m=max(LAYERS_M))['bumper_hole_m'] for size, mass in SIZES.items() for speed, v in SPEEDS_KM_S.items()}


def gun_checks():
    far_m = 1e7; heat_J = STORE_J * (1 - ASSUMED['light_share']) / GUNS; back_m2 = math.pi * HEAD_RADIUS_M ** 2
    radiated_W = ASSUMED['head_emissivity'] * STEFAN * ASSUMED['head_radiating_K'] ** 4 * back_m2
    span_m = 2 * GUN_RING_RADIUS_M
    return dict(heat_per_gun_J=heat_J, warms_K=heat_J / (ASSUMED['head_kg'] * ASSUMED['head_J_kg_K']), radiated_W=radiated_W, cooling_s=heat_J / radiated_W,
                one_head_spot_m=2 * 1.22 * ASSUMED['wavelength_m'] / (2 * HEAD_RADIUS_M) * far_m, joint_spot_m=ASSUMED['wavelength_m'] / span_m * far_m,
                aiming_rad=ASSUMED['wavelength_m'] / span_m / 4, step_error_m=ASSUMED['wavelength_m'] / 10, at_km=far_m / 1e3,
                light_on_a_scout_J_m2=light_J() * mirrors_m2() / (ASSUMED['wavelength_m'] * far_m) ** 2,
                furthest_vaporising_km={name: furthest_vaporising_m(mass) / 1e3 for name, mass in SIZES.items()})


def finding_check():
    """Light one search look needs to find a 1 mg grain 10,000 km ahead, anywhere in the disc that dust can come from."""
    far_m = 1e7; mass = SIZES['milligram']; opening = SHIP['reconciled']['turrets']['aperture_m']; eyes_m2 = 4 * math.pi * opening ** 2 / 4
    disc_m2 = math.pi * (study.SHIELD_RADIUS_M + far_m * math.tan(math.radians(ASSUMED['arrival_half_angle_deg']))) ** 2
    back = outline_m2(mass) * ASSUMED['grain_reflects'] / disc_m2 * eyes_m2 / (math.pi * far_m ** 2)
    return dict(search_disc_km=2 * math.sqrt(disc_m2 / math.pi) / 1e3, light_per_look_J=ASSUMED['photons_for_a_find'] * PLANCK_C / ASSUMED['wavelength_m'] / back)


def build():
    face, segments = study.reference_leg(); exposure = study.Exposure(face, segments)
    cases = {f'{size}|{speed}|{warning}': respond(mass, v * 1e3, d * 1e3) for size, mass in SIZES.items() for speed, v in SPEEDS_KM_S.items() for warning, d in WARNINGS_KM.items()}
    day = MAP_WARNING_S
    return dict(study='lab/studies/front-protection', status='ESTIMATE on extrapolated dust rules; warning distances, guns and sidestep are assumptions', fiction_counted=False,
                sizes={k: dict(mass_kg=m, across_m=2 * grain_radius_m(m), met_per_leg=met_per_leg(face, segments, m)) for k, m in SIZES.items()}, speeds_km_s=SPEEDS_KM_S, warnings_km=WARNINGS_KM,
                layers_m=LAYERS_M, assumed=ASSUMED, cases=cases, counts=switched_off(exposure), hole=holes(), guns=gun_checks(), finding=finding_check(),
                map_day=dict(warning_s=day, sidestep_km=ASSUMED['sidestep_m_s2'] * day ** 2 / 2 / 1e3, ahead_km={k: v * day for k, v in SPEEDS_KM_S.items()}))


if __name__ == '__main__':
    result = A._r(build())
    (HERE / 'results' / 'response.json').write_text(json.dumps(result, indent=1) + '\n')
    for name, row in result['cases'].items():
        ready = [k for k, possible in row['options'].items() if possible]
        print(f"{name:28} {row['energy_J']:9.3g} J {row['time_s']:8.3g} s {ready} layer: {row['layer']}, bare: {row['bare']} {row['shot'] or ''}")
    print(json.dumps({k: result[k] for k in ('sizes', 'counts', 'guns', 'finding', 'map_day')}, indent=1))
