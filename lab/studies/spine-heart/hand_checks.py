"""Hand checks of the spine plan: doors, pieces cut from the spine, moving under thrust, stores for twelve people and 72 hours, masses.

  python3 lab/studies/spine-heart/hand_checks.py
"""
import json
import math
import sys
import tomllib
from pathlib import Path

from plan import AIRLOCK_OPENING, FURNITURE_BOX, GALLERY, LOCK, REFUGE, SHELTER_FRAME, TRUNK, TRUNK_DOOR

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0_M_S2 = 9.80665
CABIN_PA = 80e3
AIR_KG_M3 = CABIN_PA*0.02896/(8.314*293.0)
ALUMINIUM = dict(density_kg_m3=2700.0, modulus_pa=70e9, poisson=0.33, allowed_pa=160e6)
PRESSURE_MARGIN = 2.0
LEAF_STIFFNESS_RATIO = 400.0
SHELL_KG_M2 = 20.0
SHIELD_KG_M2 = 200.0
THRUST_N, DEPARTURE_KG, EMPTY_KG = 46.1e6, 19121e3, 8786e3
DESIGN_G = 1.5
RECORD_THRUST_N = 21.77e6
SUITED_PERSON_KG = 230.0
FITTINGS_KG_PER_M = 15.0
WATER_J_KG_K = 4186.0
HOURS, PEOPLE = 72.0, 12


def door(seal_m):
    """A flat round leaf held at its rim: the plain plate that is strong enough, the one that is stiff enough, and a ribbed leaf of that stiffness."""
    radius, nu = seal_m/2, ALUMINIUM['poisson']
    force_n = CABIN_PA*math.pi*radius**2
    strong_m = radius*math.sqrt(3*(3 + nu)/8*PRESSURE_MARGIN*CABIN_PA/ALUMINIUM['allowed_pa'])
    bending_needed = (5 + nu)/(64*(1 + nu))*CABIN_PA*radius**4/(seal_m/LEAF_STIFFNESS_RATIO)
    stiff_m = (bending_needed*12*(1 - nu**2)/ALUMINIUM['modulus_pa'])**(1/3)
    return dict(seal_m=seal_m, force_kN=round(force_n/1e3), rim_kN_per_m=round(CABIN_PA*radius/2/1e3, 1), plate_strong_mm=round(1e3*strong_m, 1), plate_stiff_mm=round(1e3*stiff_m, 1),
                plain_plate_kg=round(math.pi*radius**2*max(strong_m, stiff_m)*ALUMINIUM['density_kg_m3']), ribbed_leaf_kg=round(0.5*math.pi*radius**2*max(strong_m, stiff_m)*ALUMINIUM['density_kg_m3']))


def doors():
    seat = 0.10
    return {
        'lock, inner (refuge side)': door(LOCK['leaf_m']) | dict(seats_when='the lock or the gallery loses its air', other_way='latches'),
        'lock, outer (gallery side)': door(LOCK['leaf_m']) | dict(seats_when='the refuge or the lock loses its air', other_way='latches'),
        'refuge, at the trunk': door(TRUNK_DOOR['leaf_m']) | dict(seats_when='the trunk loses its air', other_way='latches'),
        'airlock, at the trunk': door(AIRLOCK_OPENING['clear_m'] + seat) | dict(seats_when='the airlock is empty (leaf in the trunk)', other_way='latches'),
        'trunk hatches': door(TRUNK['hatch_clear_m'] + seat) | dict(seats_when='the trunk aft of it loses its air', other_way='latches'),
    }


def spine_wall():
    members = json.loads((ROOT/'data/architecture/wsi_1_0_structure.json').read_text())['members']
    wall = [m for m in members if m['fam'] == 'spine']
    return dict(radius_m=wall[0]['r'], thickness_m=wall[0]['t'], loads_MN=[m['N_MN'] for m in wall][-5:])


def opening(clear_m, load_mn, along_m=None):
    """What a round or slanted opening takes from the spine's wall. Loads scale from the record's push to today's."""
    spine, across = spine_wall(), clear_m + 0.10
    share = math.asin(across/2/spine['radius_m'])/math.pi
    area_m2 = 2*math.pi*(spine['radius_m'] - spine['thickness_m']/2)*spine['thickness_m']
    load_n = abs(load_mn)*1e6*THRUST_N/RECORD_THRUST_N
    length = along_m or across
    return dict(share_of_wall_percent=round(100*share), load_today_MN=round(load_n/1e6, 2), stress_whole_MPa=round(load_n/area_m2/1e6), stress_beside_MPa=round(load_n/area_m2/(1 - share)/1e6),
                wall_cut_out_kg=round(share*area_m2*length*(1 if along_m is None else math.pi/4)*ALUMINIUM['density_kg_m3']))


def openings():
    gallery_length = (GALLERY['clear_m'] + 0.10)/math.sin(math.radians(GALLERY['angle_deg']))
    aft, forward = spine_wall()['loads_MN'][-2:]
    return {
        'refuge port, as built': opening(REFUGE['port_clear_m'], aft),
        'gallery mouth': opening(GALLERY['clear_m'], forward, gallery_length) | dict(length_m=round(gallery_length, 2)),
        'airlock opening, 1.10 m': opening(AIRLOCK_OPENING['clear_m'], forward),
    }


def shelter_links():
    """Twenty-four links carry the refuge's shell on the spine; three stand where the lock starts."""
    count, cut, shear_n = len(SHELTER_FRAME['links_deg']), 3, 8e6*THRUST_N/RECORD_THRUST_N
    outer, inner = SHELTER_FRAME['tube_radius_m'], SHELTER_FRAME['tube_radius_m'] - 0.03
    modulus_m3 = math.pi/4*(outer**4 - inner**4)/outer
    span_m = 3.66 - 0.96
    stress = lambda links: shear_n/links*span_m/2/modulus_m3/1e6
    return dict(links=count, cut=cut, shear_MN=round(shear_n/1e6, 1), stress_all_MPa=round(stress(count)), stress_evenly_over_the_rest_MPa=round(stress(count - cut)),
                stress_if_the_two_neighbours_take_all_MPa=round(stress(count)*(1 + cut/2)))


def under_thrust():
    leaf_kg = doors()['lock, inner (refuge side)']['ribbed_leaf_kg'] + SHIELD_KG_M2*math.pi/4*LOCK['leaf_m']**2
    climb_m = GALLERY['bend_x_m'] - REFUGE['aft_x_m'] + (GALLERY['door_radius_m'] - TRUNK['clear_radius_m'])/math.tan(math.radians(GALLERY['angle_deg']))
    return dict(g_at_departure=round(THRUST_N/DEPARTURE_KG/G0_M_S2, 2), g_with_empty_tanks=round(THRUST_N/EMPTY_KG/G0_M_S2, 2), design_g=DESIGN_G,
                climb_from_refuge_floor_to_trunk_m=round(climb_m, 1), ladder_slant_from_vertical_deg=GALLERY['angle_deg'],
                inner_leaf_kg=round(leaf_kg), inner_leaf_hangs_with_kN_at_design_g=round(leaf_kg*DESIGN_G*G0_M_S2/1e3, 1),
                suited_person_weighs_kN_at_design_g=round(SUITED_PERSON_KG*DESIGN_G*G0_M_S2/1e3, 1),
                fall_through_refuge_m_s=round(math.sqrt(2*DESIGN_G*G0_M_S2*(REFUGE['forward_x_m'] - REFUGE['aft_x_m'])), 1))


def owner_results():
    table = tomllib.loads((ROOT/'data/life_support.toml').read_text())
    rows = [row for value in table.values() if isinstance(value, list) for row in value if isinstance(row, dict) and str(row.get('id', '')).endswith('72H_12')]
    return {row['id']: next(v for k, v in row.items() if k != 'id' and isinstance(v, (int, float))) for row in rows}


def stores():
    need = owner_results()
    oxygen, carbon_dioxide, water, food = need['O2_72H_12'], need['CO2_72H_12'], need['POTABLE_72H_12'], need['RATIONS_72H_12']
    box_l = 1e3*FURNITURE_BOX['width_m']*FURNITURE_BOX['depth_m']*(FURNITURE_BOX['outer_radius_m'] - FURNITURE_BOX['inner_radius_m'])
    spare = 1.25
    lithium_hydroxide = carbon_dioxide*1.089/0.80
    oxygen_bottles = spare*oxygen*2.0
    free_m3 = 50.0
    return dict(box_litres=round(box_l), people=PEOPLE, hours=HOURS, spare_factor_oxygen=spare,
                oxygen=dict(used_kg=oxygen, carried_kg=round(spare*oxygen, 1), litres_at_300_bar=round(spare*oxygen/0.40), with_bottles_kg=round(spare*oxygen + oxygen_bottles)),
                carbon_dioxide=dict(taken_out_kg=carbon_dioxide, lithium_hydroxide_kg=round(lithium_hydroxide, 1), litres=round(lithium_hydroxide/0.45),
                                    hours_to_2_percent_without_it=round(0.02*free_m3*CABIN_PA*0.04401/(8.314*293)/(carbon_dioxide/HOURS), 1)),
                water=dict(drunk_kg=water, litres=round(water)), food=dict(kg=food, litres_at_300_kg_m3=round(food/0.30)),
                toilet=dict(waste_kg=round(1.7*PEOPLE*HOURS/24)),
                heat=dict(kW=1.45, warms_the_shell_by_K=round(1450*HOURS*3600/(19500*WATER_J_KG_K), 1)),
                power=dict(store_kWh=72.0, mean_kW_for_72_h=1.0, load_kW=0.85))


def masses():
    tube = lambda clear, length: math.pi*clear*length*SHELL_KG_M2
    lock_length = LOCK['vestibule_end_x_m'] - REFUGE['shell_end_x_m']
    slant = (GALLERY['door_radius_m'] - TRUNK['skin_radius_m'])/math.sin(math.radians(GALLERY['angle_deg']))
    gallery_length = GALLERY['bend_x_m'] - LOCK['vestibule_end_x_m'] + slant
    bulkheads = 2*math.pi/4*(LOCK['clear_m']**2 - LOCK['door_clear_m']**2)*2.5*SHELL_KG_M2
    leaf, trunk_leaf = doors()['lock, inner (refuge side)']['ribbed_leaf_kg'], doors()['refuge, at the trunk']['ribbed_leaf_kg']
    shield = SHIELD_KG_M2*math.pi/4*LOCK['leaf_m']**2
    shell_removed = 1000*REFUGE['shell_m']*math.pi/4*(LOCK['door_clear_m'] + 0.1)**2
    cut = openings()
    store = stores()
    rows = {
        'lock and vestibule shell': tube(LOCK['clear_m'], lock_length) + bulkheads,
        'gallery shell': tube(GALLERY['clear_m'], gallery_length),
        'two lock leaves with frames': 2*1.6*leaf,
        'shield on the inner leaf': shield,
        'water removed for the lock door': -shell_removed,
        'refuge door at the trunk with frame': 1.6*trunk_leaf,
        'rails, lights, valves, ladder': FITTINGS_KG_PER_M*(lock_length + gallery_length),
        'metal put back round the gallery mouth, 1.5 times what is cut': 0.5*cut['gallery mouth']['wall_cut_out_kg'],
        'metal put back round the airlock opening, 1.5 times': 0.5*cut['airlock opening, 1.10 m']['wall_cut_out_kg'],
        'collars that close the gap round the spine': 2*1000*REFUGE['shell_m']*math.pi*(REFUGE['inner_radius_m']**2 - TRUNK['skin_radius_m']**2),
        'oxygen and its bottles': store['oxygen']['with_bottles_kg'],
        'air unit with lithium hydroxide': store['carbon_dioxide']['lithium_hydroxide_kg'] + 30,
        'drinking water and tank': 1.15*store['water']['drunk_kg'],
        'food and its boxes': 1.15*store['food']['kg'],
        'toilet, screen, first aid, radio, dose meter': 60,
    }
    rows = {name: round(value) for name, value in rows.items()}
    lock_air = math.pi/4*LOCK['clear_m']**2*LOCK['length_m']
    return dict(rows_kg=rows, total_kg=sum(rows.values()), share_of_departure_percent=round(100*sum(rows.values())/DEPARTURE_KG, 3),
                lock_volume_m3=round(lock_air, 1), air_per_cycle_kg=round(lock_air*AIR_KG_M3, 1))


def main():
    result = dict(doors=doors(), spine_openings=openings(), shelter_links=shelter_links(), under_thrust=under_thrust(), stores=stores(), masses=masses())
    (HERE/'results'/'hand_checks.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    sys.exit(main())
