"""Hand checks of the refuge's doors, second exit and wide airlock opening: walls, doors, cut openings, moving under thrust, masses. No proof of strength.

    python3 src/wayfarer/spine_way_checks.py
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import architecture
import hull_geometry
import layout
import ship_record
import spec
import spine_ways as ways

ROOT = Path(__file__).resolve().parents[2]
SPINE_LOADS = ROOT/'data/architecture/wsi_1_0_structure.json'
G0_M_S2 = 9.80665
AIR_J_KG_K, AIR_K, AIR_GAMMA = 287.05, 293.0, 1.4
VALVE_DISCHARGE = 0.6
PAIRED_DOORS = ('Lock_Aft', 'Lock_Fwd')


def limits(s):
    q = ways.table()['check']
    return dict(cabin_pa=s['habitat']['atmosphere']['cabin_pressure_kpa']*1e3, allowed_pa=q['allowed_mpa']*1e6, modulus_pa=q['aluminium_gpa']*1e9, density=q['aluminium_kg_m3'], poisson=q['poisson'], margin=q['margin'])


def flat_plate_m(s, radius_m):
    """Thickness of a plain round plate held at its rim, strong enough at the margin and stiff enough for its seal."""
    q, nu = limits(s), ways.table()['check']['poisson']
    strong = radius_m*math.sqrt(3*(3+nu)/8*q['margin']*q['cabin_pa']/q['allowed_pa'])
    bending = (5+nu)/(64*(1+nu))*q['cabin_pa']*radius_m**4/(2*radius_m/ways.table()['check']['leaf_flatness'])
    stiff = (bending*12*(1-nu**2)/q['modulus_pa'])**(1/3)
    return strong, stiff


def doors(s):
    q, hand, count = limits(s), ways.table()['hand'], ways.table()['latches']['count']
    drawn = {'Lock_Aft': ways.table()['lock_door']['leaf_thickness_m'], 'Lock_Fwd': ways.table()['lock_door']['leaf_thickness_m'],
             'Refuge_Door': ways.table()['refuge_door']['leaf_thickness_m'], 'Airlock_Door': ways.table()['airlock_opening']['leaf_thickness_m']}
    out = {}
    for name, facts in ways.doors(s).items():
        radius = facts['leaf_m']/2
        area = math.pi*radius**2
        force = q['cabin_pa']*area
        strong, stiff = flat_plate_m(s, radius)
        ribbed_kg = 0.5*area*max(strong, stiff)*q['density']
        out[name] = dict(between=list(facts['between']), its_own_air_side=facts['seated_by'], force_kN=round(force/1e3), latch_kN_when_pushed_open=round(force/count/1e3, 1),
                         plain_plate_mm=round(1e3*max(strong, stiff), 1), drawn_mm=round(1e3*drawn[name]), ribbed_leaf_kg=round(ribbed_kg),
                         opens_by_hand_below_pa=round(2*hand['strong_push_n']/area))
    return out


def walls(s):
    """Skin of a plain round shell at the margin, and the drawn wall around it, which also holds stiffening and lining."""
    q, e = limits(s), ways.second_exit(s)
    skin = lambda radius: q['margin']*q['cabin_pa']*radius/q['allowed_pa']
    plate = lambda radius: radius*math.sqrt(3*(3+q['poisson'])/8*q['margin']*q['cabin_pa']/q['allowed_pa'])
    least_handled = 2.0e-3
    return dict(lock_skin_mm=round(1e3*max(skin(e['lock_r']), least_handled), 1), gallery_skin_mm=round(1e3*max(skin(e['gallery_r']), least_handled), 1),
                lock_end_wall_plain_mm=round(1e3*plate(e['lock_r']), 1), drawn_wall_mm=round(1e3*ways.wall_m(s)), skin_booked_kg_m2=ways.table()['check']['shell_kg_m2'],
                skin_booked_mm=round(1e3*ways.table()['check']['shell_kg_m2']/q['density'], 1), lock_pushes_on_its_ends_kN=round(q['cabin_pa']*math.pi*e['lock_r']**2/1e3))


def spine_at(s, x_m):
    """The structure study's spine member at a station; its spine ends before the airlock, where the load is not known."""
    study = json.loads(SPINE_LOADS.read_text())
    for m in study['members']:
        if m['fam'] == 'spine' and architecture.x(s, study['nodes'][m['a']][0]) <= x_m < architecture.x(s, study['nodes'][m['b']][0]):
            return m
    return None


def openings(s):
    """What each opening takes out of the spine's wall, and the collar that puts it back. The loads are the structure study's, scaled to the flown push."""
    e, gallery, q = ways.second_exit(s), ways.table()['gallery'], limits(s)
    push = ways.table()['check']['full_push_mn']*1e6/ship_record.value(s, 'thrust_N')
    wall = spine_at(s, e['mouth'])
    area = 2*math.pi*(wall['r']-wall['t']/2)*wall['t']
    def cut(x_m, clear_m, length_m=None):
        across, member = clear_m+2*ways.wall_m(s), spine_at(s, x_m)
        share = math.asin(across/2/wall['r'])/math.pi
        load = abs(member['N_MN'])*push if member else None
        return dict(wall_cut_percent=round(100*share), spine_load_MN=round(load, 3) if member else 'OPEN', stress_beside_MPa=round(load*1e6/area/(1-share)/1e6, 1) if member else 'OPEN',
                    wall_left_carries_MN=round(q['allowed_pa']/q['margin']*area*(1-share)/1e6, 1), cut_out_kg=round(share*area*(length_m or across)*math.pi/4*q['density']))
    slant = (2*e['gallery_r']+2*ways.wall_m(s))/math.sin(math.radians(gallery['slant_deg']))
    return dict(gallery_mouth=cut(e['mouth'], 2*e['gallery_r'], slant) | dict(length_m=round(slant, 2)), airlock_opening=cut(ways.airlock_x(s), ways.table()['airlock_opening']['clear_m']))


def collar_kg(s):
    """The drawn collar round the gallery's mouth against the metal it has to replace, one and a half times."""
    gallery, e = ways.table()['gallery'], ways.second_exit(s)
    inner = e['gallery_r']+ways.wall_m(s)
    return math.pi*((inner+gallery['collar_m'])**2-inner**2)*gallery['collar_height_m']/math.sin(math.radians(gallery['slant_deg']))*limits(s)['density']


def under_thrust(s):
    q, e = ways.table()['check'], ways.second_exit(s)
    shield_kg = q['shield_kg_m3']*ways.table()['lock_door']['shield_m']*math.pi*e['leaf_r']**2
    leaf = doors(s)['Lock_Aft']['ribbed_leaf_kg']+shield_kg
    weight = leaf*q['design_g']*G0_M_S2
    reach = math.dist(ways.at(e['azimuth'], 0.0, e['out']), ways.at(math.radians(ways.table()['lock_door']['refuge_side_hinge_deg']), 0.0, e['out']))/2
    return dict(design_g=q['design_g'], shielded_leaf_kg=round(leaf), hangs_with_kN=round(weight/1e3, 1), hinge_moment_kNm=round(weight*reach/1e3, 1),
                hand_work_to_lift_it_shut_kJ=round(weight*2*reach/1e3, 1), suited_person_weighs_kN=round(q['suited_kg']*q['design_g']*G0_M_S2/1e3, 1),
                climb_from_refuge_floor_to_trunk_m=round(e['mouth']-hull_geometry.refuge(s)['cavity_x0'], 1))


def levelling(s):
    """Time until the air of the lock has run out through one levelling valve far enough to open the door by hand."""
    e, hand = ways.second_exit(s), ways.table()['hand']
    volume = math.pi*e['lock_r']**2*(e['forward']-e['aft'])
    bore = math.pi*hand['valve_bore_m']**2/4
    choked = math.sqrt(AIR_GAMMA*AIR_J_KG_K*AIR_K)*(2/(AIR_GAMMA+1))**((AIR_GAMMA+1)/(2*(AIR_GAMMA-1)))
    time_constant = volume/(VALVE_DISCHARGE*bore*choked)
    cabin = limits(s)['cabin_pa']
    return dict(lock_m3=round(volume, 1), air_lost_per_passage_kg=round(volume*cabin/(AIR_J_KG_K*AIR_K), 1),
                seconds_to_vacuum_side=round(time_constant*math.log(cabin/doors(s)['Lock_Fwd']['opens_by_hand_below_pa'])))


def masses(s):
    """New mass of the three parts; the ship's booked mass does not hold it yet (issue #433)."""
    q, e, lock = ways.table()['check'], ways.second_exit(s), ways.table()['lock']
    leaf = doors(s)
    with_frame = 1.6
    lock_length = e['end']-e['aft']+2*lock['bulkhead_m']
    gallery_length = e['bend']-e['end']+(e['out']-layout.spine_core(s)[2])/math.sin(math.radians(ways.table()['gallery']['slant_deg']))
    end_walls = math.pi*(3*e['lock_r']**2-2*e['door_r']**2-e['gallery_r']**2)*2.5*q['shell_kg_m2']
    cut = openings(s)
    shield = q['shield_kg_m3']*hull_geometry.refuge(s)['shield_m']
    rows = {'lock and vestibule': 2*math.pi*e['lock_r']*lock_length*q['shell_kg_m2']+end_walls,
            'gallery': 2*math.pi*e['gallery_r']*gallery_length*q['shell_kg_m2'],
            'two lock doors with frames': with_frame*sum(leaf[name]['ribbed_leaf_kg'] for name in PAIRED_DOORS),
            'storm shield on the lock door': q['shield_kg_m3']*ways.table()['lock_door']['shield_m']*math.pi*e['leaf_r']**2,
            'shield taken out for the lock door': -shield*math.pi*(e['door_r']+ways.wall_m(s))**2,
            'refuge door with frame': with_frame*leaf['Refuge_Door']['ribbed_leaf_kg'],
            'airlock door with frame and track': 2*leaf['Airlock_Door']['ribbed_leaf_kg'],
            'rungs, rails, lights, valves': q['fittings_kg_m']*(lock_length+gallery_length),
            'collar round the gallery mouth, less the metal cut out': collar_kg(s)-cut['gallery_mouth']['cut_out_kg'],
            'collar round the airlock opening, less the metal cut out': 0.5*cut['airlock_opening']['cut_out_kg']}
    rows = {name: round(value) for name, value in rows.items()}
    return dict(rows_kg=rows, total_kg=sum(rows.values()))


def results(s):
    return dict(status='PROTOTYPE; hand checks before joints, fatigue and seals, no proof of strength', doors=doors(s), walls=walls(s), spine_openings=openings(s),
                collar=dict(drawn_kg=round(collar_kg(s)), needed_kg=round(1.5*openings(s)['gallery_mouth']['cut_out_kg'])), under_thrust=under_thrust(s), levelling=levelling(s), masses=masses(s))


if __name__ == '__main__':
    print(json.dumps(results(spec.load()[0]), indent=1))
