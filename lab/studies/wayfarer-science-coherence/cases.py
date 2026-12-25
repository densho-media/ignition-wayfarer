"""Reference cases: a closed form or published value beside the number the ship's own formula gives."""
import functools
import json
import math
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STUDIES = ROOT / 'lab/studies'
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
import crew_dynamics  # noqa: E402
import first_ignition  # noqa: E402
import habitat_ring  # noqa: E402
import operating_point  # noqa: E402
import spec as ship_spec  # noqa: E402
import vertex_radiation  # noqa: E402
import vertex_source  # noqa: E402

REFERENCES = tomllib.loads((HERE / 'references.toml').read_text())
K = REFERENCES['constants']
C_M_S, G0_M_S2, TNT_J_KG = K['light_speed_m_s'], K['standard_gravity_m_s2'], K['tnt_J_per_kg']
TARGET_C = 0.016
CRUISE_M_S = TARGET_C * C_M_S
MICROGRAM_KG = 1e-9
SHIELD_TEST_M_S = 7000.0
CAR_KG = 1000.0
SPIN_RPM = 4.0
VERIFIED_THRUST_N = 21.77e6
NASA_TEST_STACK = {'bumper_m': 0.00127, 'standoff_m': 0.107, 'wall_m': 0.0032}


@dataclass(frozen=True)
class Case:
    id: str
    topic: str
    statement: str
    unit: str
    reference: Callable[[], float]
    ship: Callable[[], float]
    tolerance: float
    uncertainty: str
    evidence: str
    source: str
    owner: str


@functools.cache
def spec():
    return ship_spec.load(ROOT)[0]


@functools.cache
def flown():
    return operating_point.burn(spec())


@functools.cache
def record(path):
    return json.loads((ROOT / path).read_text())


@functools.cache
def lab_module(folder):
    path = STUDIES / folder
    shadowed = sys.modules.pop('model', None)
    sys.path.insert(0, str(path))
    try:
        import model
        return model
    finally:
        sys.path.remove(str(path))
        sys.modules.pop('model', None)
        if shadowed is not None:
            sys.modules['model'] = shadowed


def dust():
    return lab_module('dust-impacts')


def fiji_ship():
    crown = record('data/architecture/fiji_crown.json')
    return crown['configurations'][crown['selected']]


def flight_ship():
    return record('data/simulations/wf_flight_v1.json')['ship']


def study_ledger():
    ledger = record('data/architecture/fiji_crown.json')
    return ledger['configurations'][ledger['selected']]


def helm_ship():
    return record('data/simulations/wf_voyage_v1.json')['ship']


def study_departure_g():
    ledger = study_ledger()
    return VERIFIED_THRUST_N / (ledger['ship']['departure_t'] * 1e3) / G0_M_S2


def kinetic_J(mass_kg, speed_m_s):
    return 0.5 * mass_kg * speed_m_s ** 2


def grain_diameter_m(mass_kg):
    return (6 * mass_kg / (math.pi * dust().RHO_GRAIN)) ** (1 / 3)


def nasa_whipple_limit_cm(speed_m_s, bumper_cm, spacing_cm, wall_cm, grain_g_cm3):
    """NASA/TP-2003-210788 equation 4-10: widest grain an aluminium double wall stops, normal incidence, from 7 km/s up."""
    n = REFERENCES['nasa_whipple_shield']
    metal_g_cm3, ratio = n['aluminium_density_g_cm3'], bumper_cm / (wall_cm ** (2 / 3) * spacing_cm ** (1 / 3))
    k = n['coefficient'] if ratio >= n['thin_bumper_ratio'] else n['thin_bumper_slope'] * ratio + n['thin_bumper_offset']
    return (k * grain_g_cm3 ** (-1 / 3) * (speed_m_s / 1e3) ** (-2 / 3) * metal_g_cm3 ** (-1 / 9) * spacing_cm ** 0.5
            * (wall_cm * metal_g_cm3) ** (2 / 3) * (n['wall_yield_ksi'] / n['normalising_yield_ksi']) ** (1 / 3))


def nasa_limit_g(speed_m_s, stack):
    grain_g_cm3 = dust().RHO_GRAIN / 1e3
    diameter_cm = nasa_whipple_limit_cm(speed_m_s, *(100 * stack[key] for key in ('bumper_m', 'standoff_m', 'wall_m')), grain_g_cm3)
    return math.pi / 6 * diameter_cm ** 3 * grain_g_cm3


def ship_limit_g(speed_m_s, stack, case='NOMINAL'):
    return 1e3 * dust().largest_stopped(speed_m_s, case, **stack)


def ship_stack():
    return {key: dust().STACK[key] for key in ('bumper_m', 'standoff_m', 'wall_m')}


def bare_wall_limit_um(crater_m3_per_J):
    wall_m, depth_ratio = dust().STACK['wall_m'], dust().P.PERF_RATIO
    energy_J = 2 * math.pi * (wall_m / depth_ratio) ** 3 / (3 * crater_m3_per_J)
    return 1e6 * grain_diameter_m(2 * energy_J / CRUISE_M_S ** 2)


def grains_missed_by_path_counting(grain_speed_m_s, final_speed_m_s):
    """Extra grains met by a steadily accelerating ship in an isotropic cloud, over the count per metre flown."""
    s = grain_speed_m_s / final_speed_m_s
    return 2 * s * s * (11 / 18 + math.log(1 / s) / 3)


def grains_missed_stepping_the_burn(grain_speed_m_s, final_speed_m_s, steps=200000):
    met = flown_m = 0.0
    for i in range(steps):
        v, g = final_speed_m_s * (i + 0.5) / steps, grain_speed_m_s
        met += v + g * g / (3 * v) if v > g else g + v * v / (3 * g)
        flown_m += v
    return met / flown_m - 1


def d_he3_energy_MeV():
    m = REFERENCES['atomic_masses_u']
    return (m['D'] + m['He3'] - m['He4'] - m['H1']) * K['atomic_mass_kg'] * C_M_S ** 2 / K['electron_volt_J'] / 1e6


def d_he3_specific_energy_J_kg():
    m = REFERENCES['atomic_masses_u']
    return d_he3_energy_MeV() * 1e6 * K['electron_volt_J'] / ((m['D'] + m['He3']) * K['atomic_mass_kg'])


def published_reactivity(reaction, temperature_keV):
    table = REFERENCES['maxwellian_reactivity_cm3_s']
    return table[reaction][table['temperature_keV'].index(temperature_keV)]


def ship_reactivity(reaction, temperature_keV):
    return 1e6 * vertex_radiation.sigma_v(reaction, temperature_keV)


def reactivity_from_cross_section(reaction, temperature_keV):
    return vertex_source.sv(spec(), reaction, temperature_keV, 'corrected')


def neutron_share(deuterium_share, temperature_keV):
    return lab_module('selective-fusion').point(deuterium_share, temperature_keV, 'thermal', 'none', rate=reactivity_from_cross_section)['neutron']


def neutron_share_on_page(deuterium_share, temperature_keV):
    page = record('lab/studies/selective-fusion/results/fusion.json')
    return dict(zip(page['fields'], page['grid'][f'none|thermal|{temperature_keV:g}|{deuterium_share:.2f}']))['neutron']


def apparent_g(radius_m, along_spin_m_s=0.0):
    w = habitat_ring.omega(spec())
    return crew_dynamics.norm(crew_dynamics.field((w, 0.0, 0.0), (0.0, 0.0, radius_m), (0.0, -along_spin_m_s, 0.0))) / G0_M_S2


def spin_gravity_g(radius_m, along_spin_m_s=0.0):
    return (SPIN_RPM * 2 * math.pi / 60 * radius_m + along_spin_m_s) ** 2 / radius_m / G0_M_S2


def mass_ratio():
    return math.exp(CRUISE_M_S / flown()['exhaust_velocity_m_s'])


def burn_seconds():
    b = flown()
    return b['departure_mass_kg'] * (1 - 1 / mass_ratio()) * b['exhaust_velocity_m_s'] / b['peak_thrust_N']


def burn_distance_au():
    ratio = mass_ratio()
    return flown()['exhaust_velocity_m_s'] * burn_seconds() * (1 - math.log(ratio) / (ratio - 1)) / K['astronomical_unit_m']


def saturation():
    return (150 / 132) ** 4


def last_day_to_stop():
    today = record('lab/studies/first-ignition-d/results/ship.json')['plant']
    flow_kg_s = saturation() * 2 * today['jet_W'] / today['ve_m_s'] ** 2
    return (today['departure_t'] - math.sqrt(today['departure_t'] * today['dry_t'])) * 1e3 / flow_kg_s / K['day_s']


CASES = (
    Case('SPD-1', 'speed', '0.016 c, the target speed', 'km/s', lambda: CRUISE_M_S / 1e3,
         lambda: spec()['mission']['target_speed']['value'] * dust().C / 1e3, 1e-9, 'exact by definition of the target', 'CANON', 'si',
         'data/wayfarer_3d.toml mission.target_speed'),
    Case('SPD-2', 'speed', 'Relativistic over classical kinetic energy at 0.016 c', 'ratio',
         lambda: (1 / math.sqrt(1 - TARGET_C ** 2) - 1) * 2 / TARGET_C ** 2,
         lambda: record('lab/studies/dust-protection-system/evidence/physics/examples.json')['speed_and_scale']['relativistic_over_classical_KE'],
         1e-5, 'exact; classical energy is 0.019 % low', 'THEORY', 'mechanics', 'lab/studies/dust-protection-system/evidence/physics'),
    Case('SPD-3', 'relative velocity', 'Energy of an interstellar grain met head-on (26 km/s against the ship) over one at rest', 'ratio',
         lambda: (1 + REFERENCES['grains']['interstellar_speed_m_s'] / CRUISE_M_S) ** 2,
         lambda: dust().impact(MICROGRAM_KG, CRUISE_M_S + dust().P.E.POP_SPEED['ISD'])['E_J'] / dust().impact(MICROGRAM_KG, CRUISE_M_S)['E_J'],
         1e-9, 'from behind 0.989, so heading moves the energy by 1.1 % either way', 'THEORY', 'ulysses', 'lab/studies/dust-impacts/model.py impact()'),
    Case('SPD-4', 'relative velocity', 'Grains missed by counting along the path only, burn to 0.016 c, 26 km/s cloud', 'fraction',
         lambda: grains_missed_by_path_counting(26000.0, CRUISE_M_S), lambda: grains_missed_stepping_the_burn(26000.0, CRUISE_M_S), 0.01,
         'isotropic grains and steady acceleration; negligible at cruise speed', 'THEORY', 'mechanics', 'bounds the at-rest assumption of t02_environment.py'),
    Case('SPD-5', 'relative velocity', 'The same share for a flight that peaks at 81 km/s (Earth to Mars)', 'fraction',
         lambda: grains_missed_by_path_counting(26000.0, 81000.0), lambda: grains_missed_stepping_the_burn(26000.0, 81000.0), 0.01,
         'isotropic grains and steady acceleration; too large to ignore in a slow flight', 'THEORY', 'mechanics',
         'bounds reuse of the dust model in wf_flight_v1.json'),
    Case('TGT-1', 'target 0.016 c', 'Speed today\'s ship reaches four times on its own propellant (rocket equation)', 'c',
         lambda: TARGET_C, lambda: flown()['exhaust_velocity_m_s'] * math.log(
             operating_point.mission(spec())['departure_mass_kg'] / operating_point.mission(spec())['end_mass_kg']) / 4 / C_M_S,
         1e-6, 'closes by sizing at an assumed 19.20 Mm/s exhaust; no drive demonstrates it', 'CANON', 'mechanics', 'src/wayfarer/operating_point.py mission()'),
    Case('TGT-2', 'target 0.016 c', 'Speed the four-engine Fiji study closes on a full return', 'c',
         lambda: fiji_ship()['ve_m_s'] * math.log(fiji_ship()['ship']['departure_t'] / fiji_ship()['ship']['end_t']) / 4 / C_M_S,
         lambda: record('lab/studies/mission-replay/results/dpa4.json')['drive']['four_burn_v_c'], 1e-3,
         '1.9 % under the target, 3.7 % less impact energy', 'SPECULATIVE', 'mechanics', 'data/architecture/fiji_crown.json'),
    Case('DMG-1', 'energy and damage', 'TNT equivalent of one kilogram of dust at 0.016 c', 't', lambda: kinetic_J(1.0, CRUISE_M_S) / TNT_J_KG / 1e3,
         lambda: record('lab/studies/dust-protection-system/evidence/physics/examples.json')['speed_and_scale']['tnt_equivalent_per_kg_of_grain'] / 1e3,
         1e-3, 'exact arithmetic; 11.5 TJ/kg', 'THEORY', 'si', 'lab/studies/dust-protection-system/evidence/physics'),
    Case('DMG-2', 'energy and damage', 'Energy of a 1 microgram grain at 0.016 c', 'J', lambda: kinetic_J(MICROGRAM_KG, CRUISE_M_S),
         lambda: dust().impact(MICROGRAM_KG, CRUISE_M_S)['E_J'], 1e-6, 'exact arithmetic; 2.75 g of TNT', 'THEORY', 'mechanics',
         'lab/studies/dust-impacts/model.py impact()'),
    Case('DMG-3', 'energy and damage', 'Momentum of a 1 t car over that of a 1 microgram grain with the same energy', 'ratio',
         lambda: math.sqrt(CAR_KG / MICROGRAM_KG),
         lambda: CAR_KG * math.sqrt(2 * dust().impact(MICROGRAM_KG, CRUISE_M_S)['E_J'] / CAR_KG) / (MICROGRAM_KG * CRUISE_M_S), 1e-6,
         'exact; equal energy is not equal push', 'THEORY', 'mechanics', 'lab/studies/dust-impacts/model.py impact()'),
    Case('DMG-4', 'energy and damage', 'Smallest grain through a bare 5 mm wall at 0.016 c', 'µm', lambda: bare_wall_limit_um(3e-11),
         lambda: 1e6 * grain_diameter_m(2 * dust().P.perforation_energy(dust().STACK['wall_m'], dust().P.K_CRATER['NOMINAL']) / CRUISE_M_S ** 2),
         1e-6, '37 to 80 µm over the crater coefficients 1e-10 to 1e-11 m3/J; no test above 115 km/s', 'EXTRAPOLATION', 'dust_accelerator',
         'lab/studies/dust-impacts/imports/vertex_2_6_874dca7/protect.py'),
    Case('SHD-1', 'shielding', 'Largest grain a tested NASA double wall stops at 7 km/s: NASA\'s fit against the ship\'s rule', 'g',
         lambda: nasa_limit_g(SHIELD_TEST_M_S, NASA_TEST_STACK), lambda: ship_limit_g(SHIELD_TEST_M_S, NASA_TEST_STACK), 1.0,
         'the fit gives 0.38 g; the ship\'s band is 0.0006 to 0.088 g, so its rule is stricter than the test everywhere', 'FITTED', 'nasa_whipple', 'lab/studies/dust-impacts/model.py largest_stopped()'),
    Case('SHD-2', 'shielding', 'Stopped mass at 7 km/s over stopped mass at 0.016 c, the ship\'s shield', 'ratio',
         lambda: nasa_limit_g(SHIELD_TEST_M_S, ship_stack()) / nasa_limit_g(CRUISE_M_S, ship_stack()),
         lambda: ship_limit_g(SHIELD_TEST_M_S, ship_stack()) / ship_limit_g(CRUISE_M_S, ship_stack()), 1e-3,
         'both hold the stopped energy constant, which is untested above about 10 km/s for shields', 'EXTRAPOLATION', 'nasa_whipple',
         'lab/studies/dust-impacts/model.py largest_stopped()'),
    Case('SHD-3', 'shielding', 'Load on the wall behind the layer from a 1 microgram grain at 0.016 c', 'J/m²',
         lambda: 0.5 * kinetic_J(MICROGRAM_KG, CRUISE_M_S) / (math.pi * (2.0 * math.tan(math.radians(30))) ** 2),
         lambda: dust().impact(MICROGRAM_KG, CRUISE_M_S)['cloud_J_m2'], 1e-6,
         'half the energy, 30 degree cloud; 15 to 45 degrees moves it from 6,400 to 460 J/m²', 'EXTRAPOLATION', 'mechanics',
         'lab/studies/dust-impacts/model.py impact()'),
    Case('SHD-4', 'shielding', 'Mass of a mean interstellar grain, from its 0.3 µm radius', 'kg',
         lambda: 4 / 3 * math.pi * REFERENCES['grains']['interstellar_mean_radius_m'] ** 3 * dust().RHO_GRAIN,
         lambda: dust().P.E.ISD_MEAN, 0.1, 'density 2,500 kg/m³ assumed', 'MEASURED', 'ulysses', 'lab/studies/dust-impacts/imports/vertex_2_6_874dca7/t02_environment.py'),
    Case('FUS-1', 'fusion', 'Energy of one D-³He reaction, from the atomic masses', 'MeV', d_he3_energy_MeV, lambda: vertex_radiation.Q['DHe3'], 5e-4,
         'better than 0.01 %', 'MEASURED', 'masses', 'src/wayfarer/vertex_radiation.py Q'),
    Case('FUS-2', 'fusion', 'Energy per kilogram of D-³He burned', 'J/kg', d_he3_specific_energy_J_kg,
         lambda: spec()['physics']['operating_point']['dhe3_specific_energy_J_kg'], 0.004, 'the ship\'s value is 0.3 % high, inside every use of it', 'MEASURED', 'masses',
         'data/wayfarer_3d.toml physics.operating_point'),
    Case('FUS-3', 'fusion', 'D-³He reactivity at 100 keV', 'cm³/s', lambda: published_reactivity('DHe3', 100.0), lambda: ship_reactivity('DHe3', 100.0), 0.1,
         'the two published fits differ by 7 %', 'FITTED', 'nrl', 'src/wayfarer/vertex_radiation.py sigma_v()'),
    Case('FUS-4', 'fusion', 'D-D reactivity at 100 keV, both branches', 'cm³/s', lambda: published_reactivity('DD_both_branches', 100.0),
         lambda: ship_reactivity('DDn', 100.0) + ship_reactivity('DDp', 100.0), 0.12, 'the two published fits differ by 9 %', 'FITTED', 'nrl',
         'src/wayfarer/vertex_radiation.py sigma_v()'),
    Case('FUS-5', 'fusion', 'D-T reactivity at 100 keV', 'cm³/s', lambda: published_reactivity('DT', 100.0), lambda: ship_reactivity('DT', 100.0), 0.05,
         'the two published fits differ by 1 %', 'FITTED', 'nrl', 'src/wayfarer/vertex_radiation.py sigma_v()'),
    Case('FUS-6', 'fusion', 'Neutron share of the Energy budget page at 1:1 fuel and 200 keV, against rates from the cross sections', 'fraction',
         lambda: neutron_share(0.5, 200.0), lambda: neutron_share_on_page(0.5, 200.0), 0.05,
         'cross sections about 5 %; D-³He is held at 190 keV in both', 'FITTED', 'bosch_hale', 'lab/studies/selective-fusion/model.py point()'),
    Case('FUS-7', 'fusion', 'The same share at the page\'s reference point, 100 keV', 'fraction',
         lambda: neutron_share(0.5, 100.0), lambda: neutron_share_on_page(0.5, 100.0), 0.05, 'inside the range of the fit',
         'FITTED', 'bosch_hale', 'lab/studies/selective-fusion/model.py point()'),
    Case('IGN-1', 'ignition', 'Length of the 0 to 1.5 g First Ignition ramp to 0.016 c', 'd', lambda: 2 * CRUISE_M_S / (1.5 * G0_M_S2) / K['day_s'],
         lambda: first_ignition.result(spec())['time_s'] / K['day_s'], 1e-6, 'exact for a linear ramp', 'THEORY', 'mechanics', 'src/wayfarer/first_ignition.py'),
    Case('IGN-2', 'ignition', 'Last day the runaway ship can still stop', 'd', last_day_to_stop,
         lambda: record('lab/studies/first-ignition-d/results/ship.json')['latest_stop']['day'], 1e-3,
         'exact for the assumed 1.67 times power, which is fiction', 'SPECULATIVE', 'mechanics', 'lab/studies/first-ignition-d/ship.py'),
    Case('IGN-3', 'ignition', 'Fusion power per engine at the ship\'s operating point, against the start-up page\'s "Today\'s power"', 'TW',
         lambda: flown()['peak_fusion_power_W'] / 4 / 1e12, lambda: record('lab/studies/ignition-failures/results/ignition.json')['today']['P_W'] / 1e12,
         1e-3, 'a design value; the page also names the 71.6 TW the engine was studied at', 'CANON', 'mechanics', 'lab/studies/ignition-failures/model.py'),
    Case('FUS-8', 'fusion', 'Neutron share of the Fusion drive\'s target burn, D-D rates from the cross sections against rates held at 100 keV', 'fraction',
         lambda: target_burn()['dd_from_cross_sections']['neutron_share'], lambda: target_burn()['energy']['neutron_J'] / target_burn()['energy']['fusion_J'], 0.05,
         'the target peaks near 150 keV; the page gives both values', 'FITTED', 'bosch_hale', 'lab/studies/fusion-ignition/ledger.py burn()'),
    Case('GRV-1', 'gravity', 'Spin gravity at the floor, 28 m from the axis at 4 turns a minute', 'g', lambda: spin_gravity_g(28.0),
         lambda: apparent_g(habitat_ring.floor(spec())), 1e-6, 'exact for a rigid ring', 'THEORY', 'mechanics', 'src/wayfarer/crew_dynamics.py field()'),
    Case('GRV-2', 'gravity', 'Spin gravity at a standing person\'s head, 26.2 m from the axis', 'g', lambda: spin_gravity_g(26.2), lambda: apparent_g(26.2), 1e-6,
         'proportional to radius: 6.4 % less than at the feet', 'THEORY', 'mechanics', 'src/wayfarer/crew_dynamics.py field()'),
    Case('GRV-3', 'gravity', 'Spin gravity half way up a spoke, 14 m from the axis', 'g', lambda: spin_gravity_g(14.0), lambda: apparent_g(14.0), 1e-6,
         'half the floor value; zero at the axis', 'THEORY', 'mechanics', 'src/wayfarer/crew_dynamics.py field()'),
    Case('GRV-4', 'gravity', 'Load at the floor when walking 1 m/s with the spin', 'g', lambda: spin_gravity_g(28.0, 1.0),
         lambda: apparent_g(28.0, 1.0) + 1.0 / 28.0 / G0_M_S2, 1e-6, 'against the spin 0.42 g; Coriolis changes the load by 17 % either way', 'THEORY', 'mechanics',
         'src/wayfarer/crew_dynamics.py field()'),
    Case('PRP-1', 'propulsion', 'Mass ratio of one burn to 0.016 c', 'ratio', mass_ratio, lambda: operating_point.mission(spec())['mass_ratio_per_burn'], 1e-6,
         'exact for the assumed exhaust speed', 'THEORY', 'mechanics', 'src/wayfarer/operating_point.py mission()'),
    Case('PRP-2', 'propulsion', 'Length of the first burn at constant thrust', 'd', lambda: burn_seconds() / K['day_s'], lambda: flown()['duration_d'], 1e-6,
         'exact for the assumed thrust and exhaust speed', 'THEORY', 'mechanics', 'src/wayfarer/operating_point.py burn()'),
    Case('PRP-3', 'propulsion', 'Distance flown in the first burn', 'AU', burn_distance_au, lambda: flown()['distance_AU'], 1e-4, 'solar gravity ignored, under 1 %',
         'THEORY', 'mechanics', 'src/wayfarer/operating_point.py burn()'),
    Case('PRP-4', 'propulsion', 'Jet power at today\'s thrust', 'TW', lambda: flown()['peak_thrust_N'] * flown()['exhaust_velocity_m_s'] / 2 / 1e12,
         lambda: lab_module('selective-fusion').canon()['jet_W'] / 1e12, 1e-3, 'exact; P = F v / 2', 'THEORY', 'mechanics', 'lab/studies/selective-fusion/model.py canon()'),
    Case('PRP-5', 'propulsion', 'Acceleration of today\'s ship at departure', 'g',
         lambda: flown()['peak_thrust_N'] / flown()['departure_mass_kg'] / G0_M_S2, lambda: record('lab/studies/first-ignition-d/results/ship.json')['plant']['planned_g'][0], 1e-6, 'exact; 0.17 g at the end of the burn',
         'THEORY', 'mechanics', 'lab/studies/first-ignition-d/ship.py'),
    Case('PRP-6', 'propulsion', 'Pressure of a 132 T field', 'GPa', lambda: 132.0 ** 2 / (2 * K['vacuum_permeability_H_m']) / 1e9,
         lambda: record('data/architecture/fiji_crown.json')['radiation']['magnetic_pressure_GPa'], 0.01, 'exact; the drive study rounds the field to 131.7 T', 'THEORY', 'si', 'data/architecture/fiji_crown.json'),
    Case('FLT-1', 'flight', 'Exhaust speed of the earlier Mars flight study, against the ledger of its own ship', 'Mm/s', lambda: study_ledger()['ve_m_s'] / 1e6,
         lambda: flight_ship()['ve_m_s'] / 1e6, 1e-9, 'an assumed design value of an earlier ship, not of today\'s', 'CANON', 'mechanics',
         'data/simulations/wf_flight_v1.json'),
    Case('FLT-2', 'flight', 'Acceleration of that flight at ignition, against the ledger of its own 18,811 t ship', 'g', study_departure_g,
         lambda: flight_ship()['thrust_n'] / flight_ship()['m0_kg'] / G0_M_S2, 1e-9, 'exact for that ship; today\'s starts at 0.136 g', 'CANON',
         'mechanics', 'data/simulations/wf_flight_v1.json'),
    Case('FLT-3', 'flight', 'Speed change bought by the Earth to Mars flight\'s propellant', 'km/s',
         lambda: flight_ship()['ve_m_s'] * math.log(flight_ship()['m0_kg'] / (flight_ship()['m0_kg'] - 1e3 * flight_summary()['propellant_t'])) / 1e3,
         lambda: flight_summary()['dv_thrust_km_s'], 1e-6, 'integration error of the flight below 1e-6', 'THEORY', 'mechanics', 'lab/studies/flight-state'),
    Case('FLT-4', 'flight', 'Departure mass of the ship at the helm, against today\'s ship', 't', lambda: flown()['departure_mass_kg'] / 1e3,
         lambda: helm_ship()['m0_kg'] / 1e3, 1e-9, 'one ledger (WSI-1.1)', 'CANON', 'mechanics', 'data/simulations/wf_voyage_v1.json'),
    Case('FLT-5', 'flight', 'Acceleration at the helm at departure, against today\'s ship', 'g', lambda: flown()['accel_g'][0],
         lambda: helm_ship()['thrust_n'] / helm_ship()['m0_kg'] / G0_M_S2, 1e-9, 'exact for the assumed thrust', 'CANON', 'mechanics',
         'data/simulations/wf_voyage_v1.json'),
)


def target_burn():
    return record('lab/studies/fusion-ignition/results/fusion_ignition.json')['ledger']['design']


def flight_summary():
    return record('lab/studies/flight-state/results/flight.json')['summary']


def evaluate(case):
    reference, ship = case.reference(), case.ship()
    difference = ship / reference - 1
    factor = max(ship / reference, reference / ship)
    return {'id': case.id, 'topic': case.topic, 'statement': case.statement, 'unit': case.unit, 'reference': reference, 'ship': ship,
            'difference': difference, 'tolerance': case.tolerance, 'agrees': factor <= 1 + case.tolerance, 'uncertainty': case.uncertainty,
            'evidence': case.evidence, 'source': case.source, 'owner': case.owner}


def evaluate_all():
    return [evaluate(case) for case in CASES]
