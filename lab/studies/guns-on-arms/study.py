"""Guns on arms, tools by size, the curtain, the glow of the jet, scouts while braking, and the closed front plates (issues 95 and 96).

    python3 lab/studies/guns-on-arms/study.py        writes results/guns.json

Dust, damage rules and reference leg are those of lab/studies/front-protection. `counts_without_fiction` holds only what stands without a gun, a
curtain or a scout; everything that needs one of them is under `with_future_technology` and is never added to the first.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
import dust_guns  # noqa: E402
import forward_shield  # noqa: E402
import front_arms  # noqa: E402
import front_facing  # noqa: E402
import plate_magazine  # noqa: E402
import spec  # noqa: E402
SHIP = spec.load(ROOT)[0]
sys.modules.pop('architecture', None)
sys.path[:0] = [str(HERE.parent / name) for name in ('front-protection', 'dust-shield-validity')]
import response as R  # noqa: E402
import study as F  # noqa: E402
import validity  # noqa: E402

P = F.P
CRUISE_M_S = 4.797e6
TURN_S = 300.0
SHIP_LENGTH_M, SHIP_WIDTH_M = 390.0, 90.0
THRUST_N = 21.8e6
BRAKING_MASS_KG = 16.356e6
EXHAUST_M_S = 19201172.08
PROTON_KG = 1.67262192e-27
BOLTZMANN_J_K = 1.380649e-23
ELECTRON_CHARGE_C = 1.602176634e-19

ASSUMED = dict(
    hammer_spot_edge=2.44,
    curtain_standoffs_m=[2.0, 12.0, 43.0], curtain_corner_tension_N=200.0, curtain_opening_s=60.0,
    jet_half_angle_deg=12.0, jet_root_radius_m=35.0, jet_electron_temperature_eV=[10.0, 100.0, 1000.0], jet_viewing_path_radii=2.0,
    burn_visible_share=1.0e-6, telescope_scatter_per_sr=1.0e-3,
    lock_count=6, carry_speed_m_s=0.25, carry_ramp_s=20.0, handling_s=dict(unlock=300.0, pull_back=120.0, tilt=60.0, place=600.0, close=300.0, stow=300.0),
    twelve_doors_gun_t=1.55, twelve_doors_door_t=0.62, arm_gun_head_t=2.6, arm_gun_arm_t=1.1, arm_gun_lid_and_guard_t=0.35, frame_shear_allowable_Pa=5.0e7)


def turns(face, segments):
    broadside = [q for q in segments if q['orient'] == 'BROADSIDE']; cases = {}
    for label, case in F.CASES.items():
        k = P.K_CRATER[case]; total = 0.0; sides = {}
        for part, area, wall in (('radiators', 2 * 30.5 * 182.149 * 2 / math.pi, 0.001), ('hull and rings', (13.0 * 289.5 + 2 * 60 * 10) * 2 / math.pi, 0.005), ('shield edge', 90 * 6 * 2 / math.pi, 0.005)):
            energy = P.perforation_energy(wall, k)
            sides[part] = sum(area * P.N_pop(2 * energy / (q['v'] ** 2 + P.VG[p] ** 2), q['r'], P.E.CASE[case])[p] * q['ds'] for q in broadside for p in P.POPS)
            total += sides[part]
        residual = {}
        for standoff in ASSUMED['curtain_standoffs_m']:
            leading = dict(name='curtain', area_m2=SHIP_LENGTH_M * SHIP_WIDTH_M)
            energy = P.bumper_defeat_energy(standoff, case)
            residual[f'{standoff:g} m'] = sum(leading['area_m2'] * P.N_pop(2 * energy / (q['v'] ** 2 + P.VG[p] ** 2), q['r'], P.E.CASE[case])[p] * q['ds'] for q in broadside for p in P.POPS)
        cases[label] = dict(bare_side=total, by_part=sides, behind_the_curtain=residual)
    return dict(turn_s=TURN_S, path_km=CRUISE_M_S * TURN_S / 1e3, mean_deg_s=180 / TURN_S, peak_deg_s=360 / TURN_S, cases=cases)


def curtain():
    area = SHIP_LENGTH_M * SHIP_WIDTH_M; rows = {}
    room_kg = dust_guns.curtain_store_kg(SHIP) * len(front_arms.guns(SHIP))
    for standoff in ASSUMED['curtain_standoffs_m']:
        areal = P.bumper_kg_m2(standoff, 'NOMINAL')[0]
        rows[f'{standoff:g} m'] = dict(kg_m2=areal, mass_t=area * areal / 1e3, tubes_filled_per_gun=area * areal / room_kg)
    corner_kg = 30.0; pull = ASSUMED['curtain_corner_tension_N']; diagonal = math.hypot(SHIP_LENGTH_M, SHIP_WIDTH_M) / 2
    share_kg = rows['2 m']['mass_t'] * 1e3 / 4 / 3 + corner_kg
    return dict(area_m2=area, film=rows, one_filling_of_all_tubes_t=room_kg / 1e3, film_per_tube_t=room_kg / 1e3 / len(front_arms.guns(SHIP)),
                corner_speed_m_s=diagonal / ASSUMED['curtain_opening_s'], corner_push_N=2 * share_kg * diagonal / ASSUMED['curtain_opening_s'] ** 2,
                note='A turn needs one new curtain. It flies along because the engines are off, and stays ahead when braking starts.')


def light(guns, mass_kg):
    d = R.furthest_vaporising_m(mass_kg, guns)
    return dict(guns=guns, reach_km=d / 1e3, seconds_before_arrival=d / CRUISE_M_S, vapour_load_J_m2=R.vapour_load_J_m2(mass_kg * CRUISE_M_S ** 2 / 2, d, CRUISE_M_S) if d else None)


def hammer(distance_km, mass_kg=1.0):
    d = distance_km * 1e3; across = 2 * R.grain_radius_m(mass_kg); mirror = 2 * front_arms.head_radius_m(SHIP, front_arms.GUN)
    load = R.vapour_load_J_m2(mass_kg * CRUISE_M_S ** 2 / 2, d, CRUISE_M_S)
    return dict(distance_km=distance_km, seconds_before_arrival=d / CRUISE_M_S, vapour_load_J_m2=load, harmless=load <= P.BUMPER['NOMINAL']['F_allow'],
                longest_wave_nm=across * mirror / ASSUMED['hammer_spot_edge'] / d * 1e9)


def tools():
    f = front_arms.GUN; guns = len(front_arms.guns(SHIP)); sizes = {}
    layer_J = P.bumper_defeat_energy(43.0, 'NOMINAL'); largest_kg = 2 * layer_J / CRUISE_M_S ** 2
    sidestep_s = math.sqrt(2 * F.SHIELD_RADIUS_M / R.ASSUMED['sidestep_m_s2'])
    for mass in (1e-9, 1e-6, 1e-3, 1.0, 1e3):
        across = 2 * R.grain_radius_m(mass)
        tool = 'curtain' if mass < R.SMALLEST_SEEN_KG else 'light' if R.light_to_vaporise_J(mass) <= R.light_J() else 'hammer' if mass * R.ASSUMED['vaporise_J_kg'] / R.ASSUMED['absorbed_share'] <= R.ASSUMED['hammer_light_J'] * 1.0001 else 'step aside'
        sizes[f'{mass:g} kg'] = dict(across_m=across, tool=tool, stopped_by_front_layer_alone=mass * CRUISE_M_S ** 2 / 2 <= layer_J)
    sweep_J_m2 = R.light_to_vaporise_J(1e-9) / R.outline_m2(1e-9); renew_m = F.SHIELD_RADIUS_M / 3e4 * CRUISE_M_S
    return dict(head_radius_m=front_arms.head_radius_m(SHIP, f), by_size=sizes, largest_piece_the_front_layer_stops_kg=largest_kg, sidestep=dict(seconds=sidestep_s, warning_km=sidestep_s * CRUISE_M_S / 1e3),
                light=dict(gram_two_guns=light(2, 1e-3), gram_four_guns=light(guns, 1e-3), store_J=R.STORE_J, limit_J_m2=P.BUMPER['NOMINAL']['F_allow']),
                hammer=dict(store_J=2 * R.ASSUMED['hammer_light_J'], light_J=R.ASSUMED['hammer_light_J'], shots=[hammer(d) for d in (30000, 65000, 100000, 300000)]),
                sweeping_every_grain_with_light_W=sweep_J_m2 * math.pi * F.SHIELD_RADIUS_M ** 2 / (renew_m / CRUISE_M_S))


def mass():
    a = ASSUMED; doors = 12 * (a['twelve_doors_gun_t'] + a['twelve_doors_door_t']); arms = len(front_arms.guns(SHIP)) * (a['arm_gun_head_t'] + a['arm_gun_arm_t'] + a['arm_gun_lid_and_guard_t'])
    return dict(twelve_guns_with_doors_t=doors, four_guns_on_arms_t=arms, status='ESTIMATE from sizes, no design')


def arms_view():
    rows = front_arms.views(SHIP); groups = {}
    for away, _, guns, eyes in rows:
        low = groups.setdefault(away, [9, 0, 9]); low[0], low[1], low[2] = min(low[0], guns), max(low[1], guns), min(low[2], eyes)
    return dict(by_angle_from_bow={str(k): dict(guns_least=v[0], guns_most=v[1], telescopes_least=v[2]) for k, v in groups.items()},
                swing_s=SHIP['reconciled']['front_arms']['swing_s'], warning_s_at_30000_km=3e7 / CRUISE_M_S)


def jet():
    """Bremsstrahlung of a thin hydrogen jet seen from the side, against starlight-dark sky, and the light of the burn beside the line of sight."""
    a = ASSUMED; flow = THRUST_N / EXHAUST_M_S; rows = []
    zodiacal_W_m2_sr_um = 1.2e-6
    for behind in (100.0, 1e3, 1e4):
        radius = a['jet_root_radius_m'] + behind * math.tan(math.radians(a['jet_half_angle_deg']))
        density = flow / (EXHAUST_M_S * math.pi * radius ** 2) / PROTON_KG; glow = {}
        for eV in a['jet_electron_temperature_eV']:
            kelvin = eV * ELECTRON_CHARGE_C / BOLTZMANN_J_K; hz = 299792458.0 / 5e-7
            per_hz = 6.8e-51 * density ** 2 / math.sqrt(kelvin) * math.exp(-6.62607015e-34 * hz / (BOLTZMANN_J_K * kelvin)) * 1.2
            glow[f'{eV:g} eV'] = per_hz * hz / 0.5 * a['jet_viewing_path_radii'] * radius / (4 * math.pi) / zodiacal_W_m2_sr_um
        critical = 1.115e15 / (3e-7) ** 2
        rows.append(dict(behind_m=behind, electrons_per_m3=density, light_is_stopped_at_per_m3=critical, times_too_thin=critical / density, glow_over_zodiacal_light=glow))
    burn_W = THRUST_N * EXHAUST_M_S / 2; distance = 340.0
    glare = burn_W * a['burn_visible_share'] / (4 * math.pi * distance ** 2) * a['telescope_scatter_per_sr'] / 0.3 / zodiacal_W_m2_sr_um
    head = front_arms.guns(SHIP)[0]; off = [math.degrees(math.atan((head['hinge_r'] + head['reach_m'] - r) / distance)) for r in (35.0, 10.0)]
    return dict(rows=rows, burn_power_W=burn_W, burn_beside_the_line_of_sight_deg=off, stray_light_over_zodiacal_light=glare,
                answer='Light passes the jet. Its own glow does not blind a telescope that looks past the first hundred metres. The bright burn a few degrees beside the line of sight does: '
                       'the ship counts as blind to small pieces astern while the engines burn, and scouts look for it.')


def scouts():
    accel = THRUST_N / BRAKING_MASS_KG; week = 86400.0 * 7
    return dict(brake_m_s2=accel, lead_km={f'{h} h': accel * (h * 3600.0) ** 2 / 2 / 1e3 for h in (1, 3, 6)}, hours_to_30000_km=math.sqrt(2 * 3e7 / accel) / 3600, hours_to_300000_km=math.sqrt(2 * 3e8 / accel) / 3600,
                released_per_week_at_6_h=week / (6 * 3600),
                answer='Six scouts cannot be let go one after the other for weeks of braking; they need a small drive of their own to hold a distance. This stays fiction.')


def plates(exposure):
    area = front_facing.whole_plate_area_m2(SHIP); weight = front_facing.whole_plate_mass_kg(SHIP); everyone = front_facing.plates(SHIP)
    shape = F.cone_of_depth(R.CONE['slope_deg'], F.deepest_cone_m()); front = shape['nose_m2'] + shape['projected_cone_m2']
    parked, near, far = max(SHIP['forward_shield']['front_layers']['stowed_standoff_m']), min(R.LAYERS_M), max(R.LAYERS_M)
    counts = {name: {label: F.grains(exposure, shape, standoff, case) for label, case in F.CASES.items()} for name, standoff in (('layers out', far), ('layers pulled in', parked))}
    share = area / front; whole = counts['layers out']['expected']; behind = F.grains(exposure, shape, near, 'NOMINAL')
    met = {f'{m:g} kg': R.met_per_leg(exposure.face, exposure.segments, m) for m in (1e-9, 1e-6, 1e-3, 1.0)}
    breaks = next(m for m in (10 ** (k / 20) for k in range(-180, 41)) if validity.dust.impact(m, CRUISE_M_S, standoff_m=far)['bumper_hole_m'] >= front_facing.lattice(SHIP)['side'])
    holes = {f'{m:g} kg': validity.dust.impact(m, CRUISE_M_S, standoff_m=far)['bumper_hole_m'] for m in (1e-9, 1e-6, 1e-3, 1e-2, 1e-1, 1.0)}
    shed = 2 * math.sqrt(3) * front_facing.lattice(SHIP)['side']
    wear = {label: exposure.erosion_kg_m2(case) for label, case in F.CASES.items()}; layer = SHIP['forward_shield']['front_plates']['areal_mass_kg_m2']
    leg_days = sum(q['dt'] for q in exposure.segments) / 86400
    store = plate_magazine.spare_count(SHIP); racks = plate_magazine.mass_kg(SHIP)
    return dict(count_per_layer=len(everyone), plate_area_m2=area, plate_mass_kg=weight, core_kg_m3=front_facing.core_density_kg_m3(SHIP), counts_without_fiction=counts,
                missing_plates={str(n): whole + n * share * behind for n in (0, 1, 2, 3, 5, 10)}, plate_days_until_the_rule_is_used_up=(F.RULE - whole) / (share * behind) * leg_days,
                met_per_leg=met, hole_m=holes, whole_plate_breaks_from_kg=breaks, whole_plates_broken_per_leg=R.met_per_leg(exposure.face, exposure.segments, breaks),
                expected_holes_per_plate=met['1e-09 kg'] / len(everyone), plate_across_m=shed / 2,
                wear=dict(removed_kg_m2=wear, layer_kg_m2=layer, share_of_layer={k: v / layer for k, v in wear.items()}), leg_days=leg_days,
                magazine=dict(spares=store, spare_plates_kg=racks['plates'], with_racks_kg=racks['with_racks'], layers_worth=store / len(everyone), layers_needed_in_the_worst_dust=wear['worst'] / layer))


def locks(plate_kg):
    """Six locks hold one plate against the ship's surge and against the push of one large grain's vapour."""
    surge = plate_kg * F.SURGE_AXIAL_G * F.THRUST_RAMP * F.ULTIMATE * F.G0; hit_kg = 1e-3
    hit_momentum = 2 * hit_kg * CRUISE_M_S; stop_s = 2e-3
    per_lock = surge / ASSUMED['lock_count']; pin_mm = 2e3 * math.sqrt(per_lock / math.pi / ASSUMED['frame_shear_allowable_Pa'])
    return dict(surge_force_N=surge, per_lock_N=per_lock, smallest_pin_mm=pin_mm, drawn_pin_mm=12.0, one_gram_push_N_s=hit_momentum, one_gram_force_N=hit_momentum / stop_s,
                answer='The pull of the engines is easy. A piece of a gram pushes far harder: the plate breaks out at its locks, which is wanted, because the frame behind it stays whole.')


def exchange():
    """From the rack round the rim, forward past the near layer, inward behind the far layer and back."""
    a = ASSUMED; layer_m = max(R.LAYERS_M); radius = F.SHIELD_RADIUS_M; rack = plate_magazine.table(SHIP)['r_m']; ring = math.radians(60) * rack
    stations = forward_shield.stations(SHIP); ahead = layer_m + stations['face'] - stations['truss_aft']
    path = ring + 2 * (radius - rack) + ahead + radius / 2
    travel = path / a['carry_speed_m_s'] + a['carry_ramp_s']; handling = sum(a['handling_s'].values())
    return dict(path_m=path, travel_s=travel, handling_s=handling, one_plate_h=(2 * travel + handling) / 3600, open_place_s=a['handling_s']['pull_back'] + a['handling_s']['tilt'] + a['handling_s']['place'],
                carry_speed_m_s=a['carry_speed_m_s'], status='ESTIMATE; the engines may burn, then every move is held by the frame')


def build():
    face, segments = F.reference_leg(); exposure = F.Exposure(face, segments); front = plates(exposure)
    return dict(study='lab/studies/guns-on-arms', status='ESTIMATE on extrapolated dust rules', assumed=ASSUMED,
                counts_without_fiction=dict(per_leg=front['counts_without_fiction']['layers out'], turn=None),
                arms=arms_view(), turn=turns(face, segments), jet=jet(), mass=mass(), plates=front, locks=locks(front['plate_mass_kg']), exchange=exchange(),
                with_future_technology=dict(curtain=curtain(), tools=tools(), scouts=scouts()))


if __name__ == '__main__':
    result = F.A._r(build()); result['counts_without_fiction']['turn'] = {k: v['bare_side'] for k, v in result['turn']['cases'].items()}
    (HERE / 'results' / 'guns.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))
