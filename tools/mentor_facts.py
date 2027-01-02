#!/usr/bin/env python3
"""The numbers the systems engineer's lessons calculate with (web/play/mentor-facts.json), read from their owners.

    python3 tools/mentor_facts.py            # writes the file; tests/test_mentor_lessons.py fails while it is out of date

A lesson carries no ship value of its own: each fact here names its value, unit, evidence (tools/marks.py) and where it comes from.
"""
import json
import math
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src/wayfarer'), str(ROOT / 'tools')]
import explore_parts  # noqa: E402
import habitat_ring  # noqa: E402
import marks  # noqa: E402
import operating_point  # noqa: E402
import ship_record  # noqa: E402
import spec as ship_spec  # noqa: E402

OUTPUT = ROOT / 'web/play/mentor-facts.json'
SIGNIFICANT_DIGITS = 9
DAY_S = 86400
NASA_MOON = 'https://nssdc.gsfc.nasa.gov/planetary/factsheet/moonfact.html'
NASA_EARTH = 'https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html'
NIST_CONSTANTS = 'https://www.nist.gov/pml/fundamental-physical-constants'
ALUMINIUM_SHEET = 'https://www.gabrian.com/wp-content/uploads/2018/09/6061-Aluminum-Alloy-Properties.pdf'


def _fact(label, value, unit, mark, source):
    return {'label': label, 'value': float(f'{value:.{SIGNIFICANT_DIGITS}g}'), 'unit': unit, 'mark': mark, 'source': source}


def _record(name):
    return json.loads((ROOT / 'data/simulations' / name).read_text())


def _inspection_standoff_m():
    return tomllib.loads((ROOT / 'data/eva_ops.toml').read_text())['brow_inspection']['standoff_m']


def _helm_days_to_mars():
    flown = json.loads((ROOT / 'references/evidence/helm_voyage_202.json').read_text())
    return flown['flights_from_the_first_day']['results']['MARS']['days']


def _flight(plan, ship):
    burn_s = plan['tau2']
    mass_at_braking_kg = ship['m0_kg'] - ship['mdot_kg_s'] * plan['tau1']
    mass_at_arrival_kg = mass_at_braking_kg - ship['mdot_kg_s'] * burn_s
    speed_to_lose_m_s = ship['ve_m_s'] * math.log(mass_at_braking_kg / mass_at_arrival_kg)
    return speed_to_lose_m_s, speed_to_lose_m_s / burn_s


def facts():
    spec = ship_record.flown(ship_spec.load(ROOT)[0])
    habitat, radiators, burn = spec['habitat'], spec['radiators'], operating_point.burn(spec)
    eva, flight = _record('wf_eva_ops.json'), _record('wf_flight_v1.json')
    plan = flight['plan']
    speed_to_lose_m_s, braking_m_s2 = _flight(plan, flight['ship'])
    study = flight['ship']
    ship, drone, mars = 'data/wayfarer_3d.toml', 'data/simulations/wf_eva_ops.json', 'data/simulations/wf_flight_v1.json'
    helm = 'references/evidence/helm_voyage_202.json'
    point = 'src/wayfarer/operating_point.py'
    return {
        'standardGravity_m_s2': _fact('Earth gravity, 1 g', habitat_ring.G0, 'm/s²', 'phys', NIST_CONSTANTS),
        'stefanBoltzmann_W_m2K4': _fact('Radiation constant', 5.670374419e-8, 'W/(m²·K⁴)', 'phys', NIST_CONSTANTS),
        'moonGm_m3_s2': _fact('Pull of the Moon (GM)', 4.9028e12, 'm³/s²', 'phys', NASA_MOON),
        'moonRadius_m': _fact('Radius of the Moon', 1.7374e6, 'm', 'phys', NASA_MOON),
        'earthGm_m3_s2': _fact('Pull of the Earth (GM)', 3.986e14, 'm³/s²', 'phys', NASA_EARTH),
        'earthRadius_m': _fact('Radius of the Earth', 6.378e6, 'm', 'phys', NASA_EARTH),
        'aluminiumExpansion_1_K': _fact('Thermal expansion of aluminium 6061', 23.6e-6, '1/K', 'phys', ALUMINIUM_SHEET),
        'ringRate_rpm': _fact('Ring rate', habitat['rpm'], 'rpm', 'target', ship),
        'floorRadius_m': _fact('From the axis to the ring floor', habitat['floor_radius']['value'], 'm', 'target', ship),
        'droneMass_kg': _fact('Drone with gas', eva['budget']['drone_wet_kg'], 'kg', 'target', drone),
        'droneBrakingForce_N': _fact('Drone, full backward push', eva['allocation']['drone_free']['axes']['-Fx']['max'], 'N', 'model', drone),
        'droneGasSpeed_m_s': _fact('Drone gas jet speed', eva['gas']['ve_m_s'], 'm/s', 'model', drone),
        'inspectionStandoff_m': _fact('Drone stand-off at the fixture', _inspection_standoff_m(), 'm', 'target', 'data/eva_ops.toml'),
        'radiatorArea_m2': _fact('Effective hot radiator area', radiators['effective_area']['value'], 'm²', 'model', ship),
        'radiatorEmissivity': _fact('Radiator emissivity', radiators['emissivity']['value'], '', 'target', ship),
        'radiatorTemperature_K': _fact('Hot radiator temperature', radiators['temperature']['value'], 'K', 'target', ship),
        'driveHeat_W': _fact('Drive heat the radiators are planned for', burn['peak_absorbed_heat_W'], 'W', 'target', point),
        'jetPower_W': _fact('Power in the exhaust', burn['peak_jet_power_W'], 'W', 'target', point),
        'exhaustSpeed_m_s': _fact('Exhaust speed', burn['exhaust_velocity_m_s'], 'm/s', 'fic', point),
        'departureMass_kg': _fact('Today’s ship at departure', burn['departure_mass_kg'], 'kg', 'target', f'{point} · {operating_point.mission(spec)["source"]}'),
        'cruiseSpeed_m_s': _fact('Target speed, 0.016 c', burn['delta_v_m_s'], 'm/s', 'target', ship),
        'brakingSpeed_m_s': _fact('Speed to lose before Mars', speed_to_lose_m_s, 'm/s', 'model', mars),
        'brakingRate_m_s2': _fact('Average braking on that flight', braking_m_s2, 'm/s²', 'model', mars),
        'flightTime_s': _fact('First ignition to arrival at Mars', plan['t_arr'] - plan['t_ign'], 's', 'model', mars),
        'studyDepartureMass_kg': _fact('Earlier ship of the flight study at departure', study['m0_kg'], 'kg', 'model',
                                       f'{mars} · {study["config"]} {flight["source"]["fiji_inputs_hash"][:8]}'),
        'helmFlightTime_s': _fact('The same trip at the helm, today’s ship', _helm_days_to_mars() * DAY_S, 's', 'model', helm),
        'marsSpeed_m_s': _fact('Speed of Mars round the Sun', math.hypot(*plan['target']['v']), 'm/s', 'model', mars),
    }


def document():
    return {'contract': 'WF_MENTOR_FACTS', 'version': 1, 'generated_by': 'tools/mentor_facts.py', 'facts': facts(),
            'marks': {key: {'glyph': glyph, 'name': name, 'meaning': meaning} for key, (glyph, name, meaning, *_) in marks.MARKS.items()},
            'parts': {part['id']: part['name'] for part in explore_parts.PARTS}}


if __name__ == '__main__':
    OUTPUT.write_text(json.dumps(document(), indent=1, ensure_ascii=False) + '\n')
    print(OUTPUT.relative_to(ROOT))
