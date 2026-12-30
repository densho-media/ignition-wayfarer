"""Can the 41 empty bays of the habitat rings be opened (issue #377)? Hand checks on the ship's own modules; writes results/bays.json.

    python3 lab/studies/habitat-bays/study.py
"""
import cmath
import copy
import json
import math
import random
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]/'src'/'wayfarer'))

import corridor_fittings
import habitat_ring
import mass_model
import ring_circulation as circulation
import spec

G0 = 9.80665
RINGS = 'AB'
STEPS = (1, 2, 3, 4)
OCTAVES_HZ = (63, 125, 250, 500, 1000, 2000, 4000, 8000)
NC40_DB = (64, 56, 50, 44, 41, 39, 38, 37)
VITAL = ('Air bay', 'Water bay', 'Heat bay', 'Power bay')
VELOCITY_REFERENCE_M_S = 5e-8
CO2_KG_MOL = 0.04401
GAMMA_AIR = 1.4


def rounded(value, digits=3):
    if isinstance(value, dict):
        return {str(k): rounded(v, digits) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v, digits) for v in value]
    return float(f'{value:.{digits+1}g}') if isinstance(value, float) else value


def bay_geometry(s, plan):
    ring, section, assumed = s['habitat_ring'], circulation.section(s), plan['assumed']
    build = ring['construction']
    floor_r, wall = section['floor_r'], section['clear_u'][1]
    liner = s['ring_circulation']['liner_m']
    deepest_u = ring['frame_axial_m']/2-build['inset_m']-assumed['fill_forward_of_bay_m']-liner
    ceiling_r = floor_r-assumed['clear_height_m']
    pitch = math.radians(build['segment_deg'])
    trim = build['web_m']+2*liner
    full_length = pitch*floor_r-trim
    half_length = (pitch/2-math.radians(build['node_half_deg']))*floor_r-build['web_m']/2-2*liner
    height = habitat_ring.annulus_area_factor(ceiling_r, floor_r)/floor_r
    shell_r0, shell_r1 = ceiling_r-s['ring_circulation']['overhead_m'], section['cavity'][3]
    gross_height = habitat_ring.annulus_area_factor(shell_r0, shell_r1)/floor_r

    def room(length, forward_u):
        depth = forward_u-wall
        return dict(length_m=length, depth_m=depth, floor_m2=length*depth, clear_m3=length*depth*height, gross_m3=length*depth*gross_height)

    return dict(floor_r_m=floor_r, corridor_wall_u_m=wall, deepest_u_m=deepest_u, planned_u_m=assumed['forward_u_planned_m'],
                fill_left_if_planned_m=ring['frame_axial_m']/2-build['inset_m']-assumed['forward_u_planned_m']-liner,
                planned_full=room(full_length, assumed['forward_u_planned_m']), full=room(full_length, deepest_u), half=room(half_length, deepest_u),
                shell_height_m=shell_r1-shell_r0)


def shell_mass(s, plan, geometry, length_m):
    """Ribbed flat panels that hold the cabin pressure over their short span, working stress as the corridor portals."""
    a = plan['assumed']
    pressure = s['habitat']['atmosphere']['cabin_pressure_kpa']*1e3
    stress = s['ring_circulation']['portal']['allowable_mpa']*1e6
    depth, height = geometry['full']['depth_m'], geometry['shell_height_m']
    room_span = geometry['deepest_u_m']-circulation.section(s)['clear_u'][0]
    corridor_width = s['ring_circulation']['corridor_clear_width_m']

    def areal(span_m, rib_m):
        cap = pressure*span_m**2/8/stress/rib_m
        return a['alloy_density_kg_m3']*(max(cap, a['skin_m'])+max(cap, a['skin_m']))*a['rib_and_joint_factor']+a['insulation_kg_m2']

    wall, plate, end = areal(height, a['rib_depth_wall_m']), areal(room_span, a['rib_depth_floor_m']), areal(depth, a['rib_depth_wall_m'])
    old = s['ring_circulation']['budget']['liner_areal_kg_m2']
    parts = dict(forward_wall=wall*length_m*height, floor_and_ceiling=2*plate*length_m*room_span, ends=2*end*depth*height,
                 deck=s['ring_circulation']['budget']['deck_areal_kg_m2']*length_m*depth, front=a['front_kg_m2']*length_m*a['clear_height_m'],
                 corridor_liner_removed=-old*length_m*(circulation.section(s)['cavity'][3]-circulation.section(s)['cavity'][2]+2*corridor_width))
    return dict(areal_kg_m2=dict(forward_wall=wall, floor_and_ceiling=plate, ends=end, corridor_today=old), parts_kg=parts, total_kg=sum(parts.values()),
                pressure_on_forward_wall_kN=pressure*length_m*height/1e3)


def corrected_plan(plan):
    out = copy.deepcopy(plan['planned'])
    for ring, changes in plan['corrected'].items():
        out[ring].update(changes)
    return out


def section_of(s, ring, angle_rad):
    for c in circulation.compartments(s, RINGS.index(ring)+1):
        if c['kind'] == 'corridor' and c['t0'] <= angle_rad < c['t1']:
            return c['id']
    raise ValueError(f'{ring} {math.degrees(angle_rad)}')


def bays(s, plan, table, geometry, shells):
    """One row per piece of floor: name, kind, step, section, angle, length and masses."""
    a, floor_r = plan['assumed'], geometry['floor_r_m']
    node = math.radians(s['habitat_ring']['construction']['node_half_deg'])
    half_offset = node+(geometry['half']['length_m']/2+s['ring_circulation']['liner_m'])/floor_r
    out = []

    def row(ring, label, angle, length, entry, kind_share=1.0):
        name, kind, step = entry
        out.append(dict(place=f'{ring} {label}', ring=ring, name=name, kind=kind, step=step, angle_rad=angle, length_m=length,
                        section=section_of(s, ring, angle), shell_kg=shells(length), equipment_kg=[1e3*kind_share*v for v in plan['equipment_t'][kind]],
                        clear_m3=geometry['full']['clear_m3']*length/geometry['full']['length_m'],
                        gross_m3=geometry['full']['gross_m3']*length/geometry['full']['length_m']))

    for ring, entries in table.items():
        for degrees, entry in entries.items():
            middle, full, half = math.radians(int(degrees)), geometry['full']['length_m'], geometry['half']['length_m']
            if isinstance(entry, dict) and 'near' in entry:
                chamber = a['chamber_length_m']
                start = middle-full/2/floor_r
                row(ring, f'{degrees} near the spoke', start+chamber/2/floor_r, chamber, entry['near'])
                row(ring, f'{degrees} rest', start+(chamber+full)/2/floor_r, full-chamber, entry['rest'], (full-chamber)/full)
            elif int(degrees) % 120 == 60:
                pair = entry if isinstance(entry, dict) else dict(a=entry, b=entry)
                for side, sign in (('a', -1), ('b', 1)):
                    row(ring, f'{degrees}{side}', middle+sign*half_offset, half, pair[side], 1.0 if isinstance(entry, dict) or entry[1] != 'exit' else 0.5)
            else:
                row(ring, degrees, middle, full, entry)
    return out


def structure(s, plan, geometry, ring_mass_kg):
    ring, portal = s['habitat_ring'], s['ring_circulation']['portal']
    base, tunnel = circulation.portal_check(s), circulation.section(s)['tunnel']
    accel = s['mission']['first_ignition']['max_accel']*G0
    spoke = ring_mass_kg*accel/ring['spokes_per_ring']
    flow = base['shear_flow_N_m']*spoke/base['spoke_load_N']
    web, limit = ring['construction']['web_m'], portal['allowable_mpa']*1e6

    def opening(width, height, collar, frame=web):
        moment = flow*width*height/4
        return dict(opening_m=[width, height], collar_m=collar, stress_mpa=moment/(frame*collar**2/6)/1e6,
                    collar_needed_m=math.sqrt(6*moment/(frame*limit)))

    corridor_width, corridor_height = tunnel[1]-tunnel[0], tunnel[3]-tunnel[2]
    wide = geometry['deepest_u_m']+s['ring_circulation']['liner_m']+s['ring_circulation']['tunnel_margin_m']-tunnel[0]
    hatch = plan['assumed']['hatch_clear_m']+0.20
    hoop_depth = ring['sector_inner_radius_m']-ring['frame_inner_radius_m']
    rail_length = ring['frame_inner_radius_m']-s['rotor_interface']['drum_outer_radius_m']
    rail_force = spoke*rail_length/2/(2*ring['spoke_rail_u_m'])
    com, count = habitat_ring.com(s), ring['spokes_per_ring']
    load, alpha = ring_mass_kg*accel/(2*math.pi*com), math.pi/count
    bending = load*com**2*(alpha/math.tan(alpha)-1)
    face_height = ring['sector_outer_radius_m']-ring['sector_inner_radius_m']
    face_flow = spoke/2/(2*face_height)
    skin = plan['assumed']['skin_m']
    section_modulus = 2*face_height*skin*(ring['frame_axial_m']/2)
    return dict(ring_mass_t=ring_mass_kg/1e3, spoke_load_kN=spoke/1e3, spoke_load_today_kN=mass_model.spokes(s)['axial_per_spoke_with_circ_N']/1e3,
                shear_flow_kN_m=flow/1e3, allowable_mpa=portal['allowable_mpa'],
                corridor_portal=opening(corridor_width, corridor_height, portal['collar_depth_m']),
                node_portal=opening(corridor_width, corridor_height, portal['node_collar_depth_m']),
                web_opened_to_the_bay_depth=opening(wide, corridor_height, portal['node_collar_depth_m']),
                roof_hatch_in_inner_hoop=opening(hatch, hatch, 0.10, hoop_depth),
                ring_mass_at_corridor_portal_limit_t=ring_mass_kg/1e3*limit/1e6/opening(corridor_width, corridor_height, portal['collar_depth_m'])['stress_mpa'],
                ring_beam=dict(bending_at_spoke_MN_m=abs(bending)/1e6, bending_stress_in_faces_mpa=abs(bending)/section_modulus/1e6,
                               shear_stress_in_faces_mpa=(face_flow+flow)/skin/1e6),
                forward_spoke_rail=dict(lands_at_u_m=ring['spoke_rail_u_m'], force_up_to_MN=rail_force/1e6,
                                        inside_bay_depth=geometry['corridor_wall_u_m'] < ring['spoke_rail_u_m'] < geometry['deepest_u_m']))


def vector(rows, weight):
    return sum(weight(r)*cmath.exp(1j*r['angle_rad']) for r in rows)


def mass_of(row, level=1):
    return row['shell_kg']+row['equipment_kg'][level]


def trim_kg(imbalance_kg_m, direction_rad, radius_m, tank_angles):
    shifts = [-2*imbalance_kg_m/(len(tank_angles)*radius_m)*math.cos(t-direction_rad) for t in tank_angles]
    return sum(v for v in shifts if v > 0), shifts


def balance(s, plan, rows, geometry):
    a, r = plan['assumed'], plan['assumed']['mass_radius_m']
    omega, tanks = habitat_ring.omega(s), habitat_ring.sector_angles(s)
    middle_u = (geometry['corridor_wall_u_m']+geometry['deepest_u_m'])/2
    inertia = mass_model.ring_balance(s)['ring_inertia_kg_m2']
    out = {}
    for step in STEPS:
        entry = {}
        for ring in RINGS:
            mine = [q for q in rows if q['ring'] == ring and q['step'] <= step]
            total = vector(mine, lambda q: mass_of(q)*r) if mine else 0j
            water, _ = trim_kg(abs(total), cmath.phase(total) if total else 0.0, r, tanks)
            rng, draws = random.Random(377), []
            for _ in range(4000):
                draws.append(abs(vector(mine, lambda q: (q['shell_kg']+rng.triangular(q['equipment_kg'][0], q['equipment_kg'][2], q['equipment_kg'][1]))*r)) if mine else 0.0)
            draws.sort()
            entry[ring] = dict(added_t=sum(map(mass_of, mine))/1e3, imbalance_kg_m=abs(total), direction_deg=math.degrees(cmath.phase(total)) % 360 if total else 0.0,
                               imbalance_95_percent_kg_m=draws[int(.95*len(draws))], trim_water_moved_kg=water,
                               trim_water_95_percent_kg=2/3*draws[int(.95*len(draws))]/r,
                               whirl_force_kN=abs(total)*omega**2/1e3, tilting_couple_left_kg_m2=abs(total)*middle_u,
                               under_limit_without_trim=abs(total) <= a['imbalance_limit_kg_m'])
        gap = (entry['A']['added_t']-entry['B']['added_t'])*1e3*r**2
        fraction = gap/(inertia+max(entry['A']['added_t'], entry['B']['added_t'])*1e3*r**2)
        entry['between_rings'] = dict(momentum_gap_percent=100*fraction, tolerance_percent=100*s['physics']['rotor_operations']['momentum_balance_tolerance'],
                                      rpm_split=abs(fraction)*s['habitat']['rpm'])
        out[f'after step {step}'] = entry
    person, floor_r = s['physics']['mass_placement']['person_kg'], habitat_ring.floor(s)
    gathering = {f'{n} people at the long table': dict(imbalance_kg_m=n*person*floor_r, trim_water_moved_kg=trim_kg(n*person*floor_r, math.radians(330), r, tanks)[0])
                 for n in (1, 6, 12)}
    out['people'] = gathering
    out['pantry'] = dict(kg_m_per_day=6*a['food_use_kg_person_day']*r, days_until_the_limit=a['imbalance_limit_kg_m']/(6*a['food_use_kg_person_day']*r))
    final = [q for q in rows if q['ring'] == 'A'], [q for q in rows if q['ring'] == 'B']
    out['water_shift_when_complete_kg'] = {}
    for ring, mine in zip(RINGS, final):
        total = vector(mine, lambda q: mass_of(q)*r)
        out['water_shift_when_complete_kg'][ring] = dict(zip(('berths', 'workshop', 'garden'), trim_kg(abs(total), cmath.phase(total), r, tanks)[1]))
    out['water_per_ring_t'] = habitat_ring.water_item(s)['rotating_allowance_kg']/2e3
    return out


def budget(s, plan, rows, geometry):
    today = circulation.budget(s)
    level = lambda k: sum(q['equipment_kg'][k] for q in rows)/1e3
    shell = sum(q['shell_kg'] for q in rows)/1e3
    allowance = s['physics']['rotor_sizing']['mass_kg']/1e3
    corridors = today['mass_kg']['total']/1e3
    paid = {line: sum(q['equipment_kg'][1] for q in rows if q['name'] in names)/1e3 for line, names in plan['paid_by'].items()}
    unpaid = sorted({q['name'] for q in rows}-{n for names in plan['paid_by'].values() for n in names})
    already = next(v for line, v in paid.items() if 'already rotating' in line)
    gas = circulation.gas_density(s)
    added = dict(clear_m3=sum(q['clear_m3'] for q in rows), gross_m3=sum(q['gross_m3'] for q in rows))
    turning = {name: allowance+corridors+shell+level(k)-already for k, name in enumerate(('low', 'middle', 'high'))}
    accel, spokes = s['mission']['first_ignition']['max_accel']*G0, s['habitat_ring']['spokes_per_ring']
    omega, com = habitat_ring.omega(s), habitat_ring.com(s)
    skin_areal = shell_mass(s, plan, geometry, geometry['full']['length_m'])['areal_kg_m2']['forward_wall']
    sector_skins = len(habitat_ring.sectors(s))*circulation.sector_skin_area_m2(s)*skin_areal/1e3
    line = next(i for i in s['physics']['mass_budget']['items'] if i['id'] == 'habitat_pressure_structure')['mass_kg']/1e3
    margin = next(i for i in s['physics']['mass_budget']['items'] if i['id'] == 'design_margin')['mass_kg']/1e3
    pressure_line = dict(line_t=line, six_sector_skins_t=sector_skins, corridors_t=corridors, bay_shells_t=shell, short_by_t=sector_skins+corridors+shell-line, design_margin_t=margin,
                         note='sector skins sized like the bay panels, without water or radiation layers')
    liner_t = today['mass_kg']['liner']/1e3
    pressure_line['corridor_liner_sized_the_same_way_adds_t'] = liner_t*(skin_areal/s['ring_circulation']['budget']['liner_areal_kg_m2']-1)
    taken = sum(q['length_m'] for q in rows)*(geometry['deepest_u_m']+s['ring_circulation']['liner_m']-circulation.section(s)['tunnel'][1])*(geometry['shell_height_m']+0.1)/2
    fill = dict(left_per_ring_m3=today['fill_remaining_m3_per_ring']-taken, water_per_ring_m3=today['rotating_water_m3_per_ring'])
    return dict(pressure_structure_line=pressure_line, fill=fill, cabin=dict(today_gross_m3=today['total_gross_m3'], added_clear_m3=added['clear_m3'], added_gross_m3=added['gross_m3'],
                           total_with_clear_bays_m3=today['total_gross_m3']+added['clear_m3'], total_gross_m3=today['total_gross_m3']+added['gross_m3'],
                           owner_gross_m3=today['baseline_gross_m3'], added_gas_kg=added['gross_m3']*gas, gas_kg_m3=gas),
                mass_t=dict(allowance=allowance, corridors=corridors, bay_shells_fronts_decks=shell, equipment=dict(low=level(0), middle=level(1), high=level(2)),
                            equipment_paid_by=paid, unassigned=unpaid, equipment_already_in_the_allowance=already, turning_total=turning,
                            per_ring_middle=turning['middle']/2),
                loads=dict(spoke_kN={k: v*1e3/2*accel/spokes/1e3 for k, v in turning.items()}, spoke_today_kN=mass_model.spokes(s)['axial_per_spoke_with_circ_N']/1e3,
                           axial_per_ring_MN=turning['middle']*1e3/2*accel/1e6, momentum_per_ring_MN_m_s=turning['middle']*1e3/2*com**2*omega/1e6,
                           spin_energy_both_MJ=turning['middle']*1e3*com**2*omega**2/2/1e6),
                ring_mass_kg=turning['middle']*1e3/2, ring_mass_high_kg=turning['high']*1e3/2)


def leak(s, plan, volume_m3):
    a, atmosphere = plan['assumed'], s['habitat']['atmosphere']
    temperature = s['ring_circulation']['budget']['cabin_temperature_k']
    pressure, density = atmosphere['cabin_pressure_kpa']*1e3, circulation.gas_density(s)
    gas_constant = pressure/density/temperature
    choked = math.sqrt(GAMMA_AIR/gas_constant/temperature)*(2/(GAMMA_AIR+1))**((GAMMA_AIR+1)/2/(GAMMA_AIR-1))
    oxygen = pressure/1e3*atmosphere['o2_fraction']
    out = {}
    for hole in a['leak_holes_m']:
        rate = a['leak_discharge']*math.pi*hole**2/4*pressure*choked
        tau = volume_m3*density/rate
        out[f'{hole*1e3:.0f} mm'] = dict(minutes_to_low_oxygen=tau*math.log(oxygen/a['oxygen_low_kpa'])/60, time_constant_min=tau/60)
    return out


def sections(s, plan, rows, geometry):
    existing = {c['id']: c['gross_m3'] for ring in (1, 2) for c in circulation.compartments(s, ring) if c['kind'] == 'corridor'}
    density = circulation.gas_density(s)
    atmosphere = s['habitat']['atmosphere']
    co2_density = atmosphere['cabin_pressure_kpa']*1e3*CO2_KG_MOL/(8.314462618*s['ring_circulation']['budget']['cabin_temperature_k'])
    flood = co2_density*math.log(atmosphere['o2_fraction']/0.105)
    out = {}
    for name, before in existing.items():
        mine = [q for q in rows if q['section'] == name]
        after = before+sum(q['gross_m3'] for q in mine)
        out[name] = dict(bays=[f"{q['place'][2:]} {q['name']}" for q in mine], today_m3=before, opened_m3=after, gas_kg=after*density,
                         vital=[q['name'] for q in mine if q['name'] in VITAL], leak_today=leak(s, plan, before), leak_opened=leak(s, plan, after),
                         co2_to_flood_the_section_kg=flood*after)
    longest = max(c['t1']-c['t0'] for c in circulation.compartments(s, 1) if c['kind'] == 'corridor')*geometry['floor_r_m']
    return dict(sections=out, co2_to_flood_one_bay_kg=flood*geometry['full']['gross_m3'],
                farthest_point_to_a_door_m=longest/2+geometry['full']['depth_m'], refill_gas_largest_kg=max(v['gas_kg'] for v in out.values()),
                most_vital_machines_in_one_section=max(len(v['vital']) for v in out.values()))


def noise(s, plan):
    a = plan['assumed']
    band = a['laundry_sound_power_db']-10*math.log10(len(OCTAVES_HZ))
    door = s['ring_circulation']
    leaf = (door['passage_x_m'][1]-door['passage_x_m'][0])*door['door_clear_height_m']
    out = {}
    for hz, limit in zip(OCTAVES_HZ, NC40_DB):
        loss = max(0.0, 20*math.log10(a['liner_surface_kg_m2']*hz)-47)
        in_bay = band+10*math.log10(4/a['absorption_bay_m2'])
        at_berth = in_bay-loss+10*math.log10(leaf/a['absorption_berths_m2'])
        allowed = limit-a['single_source_margin_db']
        wall_velocity = VELOCITY_REFERENCE_M_S*10**((allowed-10*math.log10(4*a['berth_radiating_m2']/a['absorption_berths_m2']))/20)
        out[f'{hz} Hz'] = dict(nc40_db=limit, laundry_through_the_shut_door_db=at_berth, margin_db=limit-at_berth, berth_wall_velocity_limit_um_s=wall_velocity*1e6)
    worst = min(v['margin_db'] for v in out.values())
    open_door = band+10*math.log10(4/a['absorption_bay_m2'])
    through_open_door = open_door+10*math.log10(leaf/a['absorption_berths_m2'])
    return dict(octaves=out, worst_margin_shut_door_db=worst, berths_over_nc40_with_the_door_open_db=max(through_open_door-limit for limit in NC40_DB),
                quiet_cabin_front_must_stop_db_against_a_laundry_in_its_corridor=max(open_door-limit+a['single_source_margin_db'] for limit in NC40_DB[1:5]))


def opened_arcs(plan_table, s, geometry, step):
    floor_r = geometry['floor_r_m']
    build = s['habitat_ring']['construction']
    arcs = []
    for degrees, entry in plan_table['A'].items():
        steps = [e[2] for e in entry.values()] if isinstance(entry, dict) else [entry[2]]
        if min(steps) > step or not int(degrees) < 120:
            continue
        middle, half = math.radians(int(degrees)), geometry['full']['length_m']/2/floor_r
        if int(degrees) % 120 == 60:
            node = math.radians(build['node_half_deg'])
            arcs += [(middle-half, middle-node), (middle+node, middle+half)]
        else:
            arcs.append((middle-half, middle+half))
    return arcs


def fittings(s, table, geometry):
    original, half = corridor_fittings.wall_places, corridor_fittings.PLATE_W_M/2/geometry['floor_r_m']
    kinds = list(corridor_fittings.PLATES)

    def count(arcs):
        corridor_fittings.wall_places = lambda spec_: [p for p in original(spec_) if p[0] == corridor_fittings.AFT
                                                       or not any(p[1]-half < b and a < p[1]+half for a, b in arcs)]
        try:
            plates, _, _ = corridor_fittings.placed(s)
        finally:
            corridor_fittings.wall_places = original
        by = {k: dict(forward=0, aft=0) for k in kinds}
        for p in plates:
            by[kinds[p[5]]]['forward' if p[0] == corridor_fittings.FORWARD else 'aft'] += 1
        needed = sum(1 for n in corridor_fittings.needs(plates) if n < corridor_fittings.SECOND_STRING)
        return dict(plates=len(plates), first_string=needed, second_string=len(plates)-needed, fittings=corridor_fittings.fittings_in(plates),
                    doors=by['DOOR'], fire=by['FIRE'], by_kind={k: v['forward']+v['aft'] for k, v in by.items()},
                    access_faults=corridor_fittings.access(s, plates)['faults'])

    corridor_length = sum((g['t1']-g['t0'])*geometry['floor_r_m'] for g in corridor_fittings.corridor(s)[2])

    def shut_wall(arcs):
        lookout_arc = circulation.bay(s, corridor_fittings.RING, corridor_fittings.FILL)
        return corridor_length-sum((b-a)*geometry['floor_r_m'] for a, b in [*arcs, lookout_arc])

    return {name: dict(count(arcs), forward_wall_and_rail_left_m=shut_wall(arcs), corridor_m=corridor_length) for name, arcs in (('today', []), ('after step 1', opened_arcs(table, s, geometry, 1)), ('after step 2', opened_arcs(table, s, geometry, 2)),
                                                 ('after step 3', opened_arcs(table, s, geometry, 3)))}


def browser(plan, rows):
    """Bytes per triangle and times are earlier measurements in software rendering with an emulated phone; no phone was measured."""
    measured = dict(loaded_mb=65.8, triangles=2_258_455, package_mb_before_brotli=24.4, ring_view_median_mb=7.0, ring_view_largest_mb=9.8,
                    load_set_s=0.39, load_item_s=0.10, walk_game_mb=234, walk_graphics_mb=155, package_mb=67.2, package_budget_mb=90.0,
                    viewer_mb=10.67, viewer_model_mb=8.79, viewer_budget_mb=12.0, lookout_triangles=5548, workshop_pack_triangles=35864, garden_pack_triangles=12320, berth_pack_triangles=4968)
    loaded, packed = measured['loaded_mb']*1e6/measured['triangles'], measured['package_mb_before_brotli']*1e6/measured['triangles']
    per_section = max(sum(1 for q in rows if q['section'] == name) for name in {q['section'] for q in rows})
    count = len(rows)
    cases = {}
    for name, triangles in zip(('low', 'middle', 'high'), plan['assumed']['triangles_per_bay']):
        bay_mb = triangles*loaded/1e6
        cases[name] = dict(triangles_per_bay=triangles, loaded_mb_per_bay=bay_mb, all_bays_loaded_mb=bay_mb*count, one_section_mb=bay_mb*per_section,
                           two_sections_mb=bay_mb*2*per_section, package_added_mb=triangles*packed*count/1e6)
    headroom = measured['package_budget_mb']-measured['package_mb']
    viewer_left = measured['viewer_budget_mb']-measured['viewer_mb']
    viewer_bytes = measured['viewer_model_mb']*1e6/measured['triangles']
    return dict(evidence='EMU+SW, issues 289, 293, 320, 346; no phone', measured=measured, loaded_bytes_per_triangle=loaded, package_bytes_per_triangle_upper=packed,
                package_headroom_mb=headroom, viewer_headroom_mb=viewer_left, viewer_triangles_per_bay_at_the_budget=viewer_left*1e6/viewer_bytes/count,
                bays_in_the_fullest_section=per_section, cases=cases,
                load_time_one_section_s=measured['load_set_s']+measured['load_item_s']*per_section)


def report_rows(rows):
    return [dict(place=q['place'], name=q['name'], kind=q['kind'], step=q['step'], section=q['section'], length_m=q['length_m'], clear_m3=q['clear_m3'],
                 shell_kg=q['shell_kg'], equipment_kg=q['equipment_kg']) for q in rows]


def main():
    s = spec.load()[0]
    plan = tomllib.loads((HERE/'bays.toml').read_text())
    geometry = bay_geometry(s, plan)
    shells = lambda length: shell_mass(s, plan, geometry, length)['total_kg']
    tables = dict(planned=plan['planned'], corrected=corrected_plan(plan))
    rows = {name: bays(s, plan, table, geometry, shells) for name, table in tables.items()}
    money = {name: budget(s, plan, r, geometry) for name, r in rows.items()}
    result = dict(
        label='RESEARCH hand checks on the PROTOTYPE rings of main b31506f; no value here is canon',
        geometry=geometry, shell_of_one_full_bay=shell_mass(s, plan, geometry, geometry['full']['length_m']),
        budget=money['corrected'],
        structure=dict(middle=structure(s, plan, geometry, money['corrected']['ring_mass_kg']), high=structure(s, plan, geometry, money['corrected']['ring_mass_high_kg'])),
        balance={name: balance(s, plan, r, geometry) for name, r in rows.items()},
        sections={name: sections(s, plan, r, geometry) for name, r in rows.items()},
        noise=noise(s, plan), fittings_of_the_first_corridor=fittings(s, tables['corrected'], geometry),
        browser=browser(plan, rows['corrected']), corrected_bays=report_rows(rows['corrected']))
    out = HERE/'results'/'bays.json'
    out.write_text(json.dumps(rounded(result), indent=1)+'\n')
    return result


if __name__ == '__main__':
    result = rounded(main())
    print(json.dumps({k: v for k, v in result.items() if k not in ('corrected_bays', 'sections')}, indent=1))
