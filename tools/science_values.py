"""One value for one quantity: what the dust, shielding, fusion, ignition and drive pages quote in common, read from its owner.

The ship comes from src/wayfarer/ship_record.py through operating_point.py, the dust counts of a leg from lab/studies/mission-replay, the comparison with public
sources from lab/studies/wayfarer-science-coherence. Nothing here is a second literal; a page formats what it takes.
"""
import functools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
import operating_point  # noqa: E402
import ship_record  # noqa: E402
import spec  # noqa: E402
from habitat_ring import G0  # noqa: E402

LIGHT_M_S = 299792458.0
TNT_J_PER_KG = 4.184e6
ENGINES = 4


def record(path):
    return json.loads((ROOT / path).read_text())


@functools.cache
def ship():
    """Today's ship at its operating point: specification and assumed drive values, not a demonstrated capability."""
    flown = ship_record.flown(spec.load(ROOT)[0]); burn = operating_point.burn(flown); home_kg = operating_point.mission(flown)['end_mass_kg']
    return {'departure_t': burn['departure_mass_kg'] / 1e3, 'thrust_MN': burn['peak_thrust_N'] / 1e6, 'exhaust_Mm_s': burn['exhaust_velocity_m_s'] / 1e6,
            'start_g': burn['accel_g'][0], 'end_g': burn['accel_g'][1], 'home_g': burn['peak_thrust_N'] / home_kg / G0, 'jet_TW': burn['peak_jet_power_W'] / 1e12,
            'fusion_TW': burn['peak_fusion_power_W'] / 1e12, 'engine_TW': burn['peak_fusion_power_W'] / ENGINES / 1e12,
            'target_c': burn['delta_v_m_s'] / LIGHT_M_S, 'target_m_s': burn['delta_v_m_s']}


def engines_full_push_MN():
    """What the four Fiji engines of the selected design could give, whatever push the flown ship uses."""
    parameters = spec.load(ROOT)[0]
    return ship_record.record(parameters, parameters['fiji_crown']['selected_configuration'])['thrust_N'].value / 1e6


def power_factor(sustained_g):
    """Drive power for a sustained load on the full ship over today's power, at today's exhaust speed."""
    return sustained_g * G0 * ship()['departure_t'] / (ship()['thrust_MN'] * 1e3)


def drive_study_target_c():
    """The speed the four-engine drive study closes on a full return; the ship's target is ship()['target_c']."""
    return record('lab/studies/mission-replay/results/dpa4.json')['drive']['four_burn_v_c']


@functools.cache
def leg_grains():
    """Grains past the Bow Shield on one leg of today's ship: thin, expected and thickest dust."""
    leg = record('lab/studies/mission-replay/results/leg_today.json')
    met = next(s for s in leg['scenarios'] if s['id'] == 'ref')['summary']
    return {'departure_t': leg['drive']['departure_t'], 'low': met['exposure_low']['brow'], 'expected': met['exposure']['brow'], 'high': met['exposure_high']['brow']}


@functools.cache
def two_flight_plans():
    """Why the same front has two counts: the study of the front flew the earlier plan, the mission replay flies today's ship."""
    earlier, today = record('lab/studies/mission-replay/results/dpa4.json')['drive']['departure_t'], leg_grains()
    return (f"The same front has two counts, because the flights differ. On an earlier flight plan with a {earlier:,.0f} t ship, "
            f"about {count(record('lab/studies/front-protection/results/response.json')['counts']['all_on'])} harmful grains get through per leg. "
            f"On the leg of today's {today['departure_t']:,.0f} t ship it is about {count(today['expected'])}.")


@functools.cache
def front():
    """Today's front (lab/studies/front-protection): the layer's distance, what it stops, and how far the count could be off in expected dust."""
    record_of_doubt = record('lab/studies/front-protection/results/certainty.json')
    counts = [row['grains_per_leg'] for row in record_of_doubt['rows'].values()]
    return {**record_of_doubt['dust_page'], 'standoff_m': record_of_doubt['layer_standoff_m'], 'doubt': (min(counts), max(counts))}


def shield_doubt():
    low, high = front()['doubt']
    return (f'At test speeds our rule is usually too strict. At cruise nobody knows: the same shield could let through from {low:.1g} '
            f'to about {float(f"{high:.2g}"):,.0f} grains per leg in expected dust.')


@functools.cache
def cases():
    return {case['id']: case for case in record('lab/studies/wayfarer-science-coherence/results/coherence.json')['cases']}


def shield_test():
    """NASA's fit to its own 7 km/s tests against the rule behind every dust count, on the same double wall."""
    case = cases()['SHD-1']
    return {'nasa_g': case['reference'], 'rule_g': case['ship'], 'stricter': case['reference'] / case['ship']}


def energy_J(mass_kg, speed_m_s):
    beta = speed_m_s / LIGHT_M_S
    return (1 / math.sqrt(1 - beta * beta) - 1) * mass_kg * LIGHT_M_S ** 2


def significant(value, figures=3):
    rounded = float(f'{value:.{figures}g}')
    return f'{rounded:,.0f}' if rounded >= 10 ** (figures - 1) else f'{rounded:g}'


def scaled(value, steps):
    """`value` in the largest unit of `steps` ((unit size, name), largest first) that leaves it at 1 or more."""
    size, name = next((step for step in steps if value >= step[0]), steps[-1])
    return f'{significant(value / size)} {name}'


def tnt(energy_joule):
    return scaled(energy_joule / TNT_J_PER_KG, ((1e3, 't'), (1.0, 'kg'), (1e-3, 'g'), (1e-6, 'mg'), (1e-9, 'µg')))


def mass(kilograms):
    return scaled(kilograms, ((1e3, 't'), (1.0, 'kg'), (1e-3, 'g'), (1e-6, 'mg'), (1e-9, 'µg'), (1e-12, 'ng')))


def energy(joule):
    return scaled(joule, ((1e12, 'TJ'), (1e9, 'GJ'), (1e6, 'MJ'), (1e3, 'kJ'), (1.0, 'J'), (1e-3, 'mJ')))


def count(value):
    return f'{value:,.0f}' if value >= 10 else f'{value:.2g}'


def fiji_radiation_gap():
    crown = json.loads((ROOT / 'data/architecture/fiji_crown.json').read_text())
    return crown['radiation']['gap']['photons_and_neutrons']


def heat_on_todays_ship():
    """The one heat figure the pages lead with; a simulation of an earlier engine keeps its own figure in its details."""
    return f'<b>{fiji_radiation_gap():,.0f}×</b>more heat than today\'s ship can take, with today\'s physics'
