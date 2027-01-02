"""The numbers of the helm's five exercises on distance and speed (#253): data/simulations/wf_flight_exercises_v1.json.

    python3 src/wayfarer/flight_exercises.py      # writes the file

The first burn is flown by the helm's own flight model and the light times follow from where the planets stand there, so this file holds only
what they are compared with. The return flight is the rocket equation with the ship's own masses and thrust, engine at full power, straight
way, no gravity. The dust numbers are kinetic energy and the double-wall rule of the published count, and they keep the bounds of
lab/studies/dust-shield-validity: no claim about the wall beyond the fastest double-wall tests.
"""
import json
import math
from pathlib import Path

import cooling_exercise
import power_loads
import ring_services
import spec
import voyage_scenario

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT/'data/simulations/wf_flight_exercises_v1.json'

DAY_S = 86400.0
YEAR_S = 365.25*DAY_S
STANDARD_GRAVITY_M_S2 = 9.80665

BURN_HOURS = (1, 6, 24)
TALK_PLACES = ('LUNA_YARD', 'MARS', 'JUPITER', 'PLUTO', 'OORT')
SUNLIGHT_PLACES = ('LUNA_YARD', 'MARS', 'JUPITER', 'PLUTO', 'OORT')

SUNLIGHT_LUX_AT_1_AU = 133000.0
CELL_EFFICIENCY = 0.30
COAST_STATE = 'COAST_LOW_V'

RETURN_DESTINATION = 'OORT'
OUTBOUND_SHARES_OF_C = (0.008, 0.016, 0.024, 0.032)
SPENT_BELOW_SHARE = 1e-3

GRAIN_KG = 1e-9
GRAIN_DENSITY_KG_M3 = 2500.0
RULE_STOPS_KG_AT_7_KM_S = 3.4194e-3
TESTS_END_M_S = 10e3
THROUGH_PER_LEG_BETWEEN = (0.003, 73420.0)

RING_PEOPLE = {'A': 6, 'B': 0}
RING_SETTLES_S = 4*3600.0
RING_STEP_S = 10.0
CLASSES = {
    'burn': 'MODEL: the helm\'s flight on the ship\'s released masses and thrust; TARGET: no engine has shown this exhaust speed',
    'faults': 'MODEL: the ring as one well mixed room with six people, and the cooling exercise\'s one temperature for all the lithium',
    'sunlight_w_m2_at_1_au': 'MEASURED: total solar irradiance',
    'sunlight_lux_at_1_au': 'MEASURED: sunlight above the air',
    'coast_load_w': 'PROTOTYPE: the power ledger\'s state with the drive off and the rings turning',
    'cell_efficiency': 'ESTIMATE: good space cells near the Earth; real cells do worse in faint light and cold',
    'return': 'PHYSICS: the rocket equation; TARGET: exhaust speed and tanks; no reserve, no food, wear or dust reckoned',
    'dust.energy_j': 'PHYSICS: kinetic energy',
    'dust.rule_stops_kg': 'MODEL: the published double-wall rule; the ship\'s own carbon shield has never been tested at any speed',
    'dust.through_per_leg_between': 'OPEN: spread of the rules the dust-shield study tried in the dust it expects',
}


def lithium_too_hot_after_s(s):
    """Full engine, one blade of three without flow (godot/scripts/flight/cooling_voyage.gd, the same one temperature)."""
    heat = cooling_exercise.exercise(s, json.loads(cooling_exercise.EVA_OPERATIONS.read_text()))['heat']
    fed_share = 2/3
    capacity_j_k = heat['lithium_kg']*heat['lithium_J_kgK']*fed_share
    temperature_k = heat['sheet_K']*(heat['drive_W']/heat['limit_W'])**0.25
    seconds, step_s = 0.0, 0.1
    while temperature_k < heat['highest_K']:
        given_off_w = heat['limit_W']*fed_share*(temperature_k/heat['sheet_K'])**4
        temperature_k += step_s*(heat['drive_W']-given_off_w)/capacity_j_k
        seconds += step_s
    return seconds


def ring_limit_after_s(equipment, over_limit):
    p = ring_services.params()
    state = ring_services.start(p, RING_PEOPLE)
    while state['t_s'] < RING_SETTLES_S:
        ring_services.step(state, p, RING_STEP_S)
    ring_services.set_on(state, 'A', equipment, False)
    began_s = state['t_s']
    while not over_limit(p, state['ring']['A']):
        ring_services.step(state, p, RING_STEP_S)
    return state['t_s']-began_s


def faults(s):
    return [
        dict(id='blade', name='A blade stops cooling', limit_s=lithium_too_hot_after_s(s)),
        dict(id='heat', name='Ring cooling stops', limit_s=ring_limit_after_s('CHX', lambda p, ring: ring['T'] > p['T_max'])),
        dict(id='air', name='Air unit stops', limit_s=ring_limit_after_s('CO2', lambda p, ring: ring_services.x_co2(p, ring['T'], ring['m_c']) > p['co2_max'])),
    ]


def burn_leg(ship, mass_kg, speed_m_s):
    """From rest to a speed, or from it to rest: seconds, metres covered while speeding up, and the mass afterwards."""
    after_kg = mass_kg*math.exp(-speed_m_s/ship['ve_m_s'])
    seconds = (mass_kg-after_kg)/ship['mdot_kg_s']
    metres = ship['ve_m_s']*(seconds-after_kg/ship['mdot_kg_s']*math.log(mass_kg/after_kg))
    return seconds, metres, after_kg


def one_way(ship, mass_kg, speed_m_s, distance_m):
    faster_s, faster_m, cruising_kg = burn_leg(ship, mass_kg, speed_m_s)
    slower_s, mirrored_m, stopped_kg = burn_leg(ship, cruising_kg, speed_m_s)
    slower_m = speed_m_s*slower_s-mirrored_m
    coast_m = distance_m-faster_m-slower_m
    assert coast_m > 0
    return dict(speed_share_of_c=speed_m_s/voyage_scenario.C_M_S, faster_s=faster_s, coast_s=coast_m/speed_m_s, slower_s=slower_s,
                faster_share=faster_m/distance_m, slower_share=slower_m/distance_m, start_kg=mass_kg, cruising_kg=cruising_kg, stopped_kg=stopped_kg)


def round_trip(ship, share_of_c, distance_m):
    tank_kg = ship['m0_kg']-ship['dry_kg']
    speed_m_s = share_of_c*voyage_scenario.C_M_S
    out = one_way(ship, ship['m0_kg'], speed_m_s, distance_m)
    left_m_s = ship['ve_m_s']*math.log(out['stopped_kg']/ship['dry_kg'])
    if out['stopped_kg']-ship['dry_kg'] < SPENT_BELOW_SHARE*tank_kg:
        return dict(out=out, home=None, years=None, left_share=0.0)
    home = one_way(ship, out['stopped_kg'], min(speed_m_s, left_m_s/2), distance_m)
    seconds = sum(way[part] for way in (out, home) for part in ('faster_s', 'coast_s', 'slower_s'))
    left_share = (home['stopped_kg']-ship['dry_kg'])/tank_kg
    return dict(out=out, home=home, years=seconds/YEAR_S, left_share=left_share if left_share > SPENT_BELOW_SHARE else 0.0)


def impact(speed_m_s):
    energy_j = 0.5*GRAIN_KG*speed_m_s**2
    return dict(speed_m_s=speed_m_s, energy_j=energy_j, one_kg_dropped_m=energy_j/STANDARD_GRAVITY_M_S2, within_tests=speed_m_s <= TESTS_END_M_S,
                rule_stops_kg=RULE_STOPS_KG_AT_7_KM_S*(7e3/speed_m_s)**2 if speed_m_s <= TESTS_END_M_S else None)


def exercises(s):
    voyage = json.loads(voyage_scenario.OUTPUT.read_text())
    ship = voyage_scenario.ship(s)
    cruise_m_s = voyage['guidance']['cruise_share_of_c']*voyage_scenario.C_M_S
    far_au = next(d['distance_au'] for d in voyage['destinations'] if d['id'] == RETURN_DESTINATION)
    return dict(
        schema='WF_FLIGHT_EXERCISES', version=1, status='PROTOTYPE: training on released ship numbers; no real flight, date or crew is named', classes=CLASSES,
        burn=dict(hours=BURN_HOURS, standard_gravity_m_s2=STANDARD_GRAVITY_M_S2, full_burn_s=burn_leg(ship, ship['m0_kg'], cruise_m_s)[0], cruise_m_s=cruise_m_s),
        delay=dict(places=TALK_PLACES, faults=faults(s)),
        sunlight=dict(places=SUNLIGHT_PLACES, w_m2_at_1_au=voyage_scenario.SUNLIGHT_AT_1_AU_W_M2, lux_at_1_au=SUNLIGHT_LUX_AT_1_AU, cell_efficiency=CELL_EFFICIENCY,
                      coast_load_w=power_loads.ledger(s, COAST_STATE)['generation_W'][1]),
        **{'return': dict(destination=RETURN_DESTINATION, distance_au=far_au, trips=[round_trip(ship, share, far_au*voyage_scenario.AU_M) for share in OUTBOUND_SHARES_OF_C])},
        dust=dict(grain_kg=GRAIN_KG, grain_m=(6*GRAIN_KG/(math.pi*GRAIN_DENSITY_KG_M3))**(1/3), tests_end_m_s=TESTS_END_M_S, through_per_leg_between=THROUGH_PER_LEG_BETWEEN,
                  impacts=[impact(speed) for speed in (7e3, TESTS_END_M_S, cruise_m_s/10, cruise_m_s)]))


def main():
    made = exercises(spec.load()[0])
    OUTPUT.write_text(json.dumps(made, indent=1)+'\n')
    print(f'wrote {OUTPUT.relative_to(ROOT)}')
    for fault in made['delay']['faults']:
        print(f"  {fault['name']}: {fault['limit_s']:.0f} s")
    for trip in made['return']['trips']:
        home = trip['home']
        print(f"  {trip['out']['speed_share_of_c']:.1%} of c out: "+(f"{home['speed_share_of_c']:.2%} home, {trip['years']:.1f} years, {trip['left_share']:.0%} left" if home else 'no way home'))


if __name__ == '__main__':
    main()
