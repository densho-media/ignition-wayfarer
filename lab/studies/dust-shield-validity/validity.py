"""Where does the ship's dust shield rule leave the tests it comes from, and what does that do to the dust counts? (#242)

Scores the unchanged rule of lab/studies/dust-impacts against NASA's published double-wall tests, compares the test range with cruise, and
carries the open choices through the dust counts of today's leg. Standard library only; it writes nothing outside this folder.

    python3 lab/studies/dust-shield-validity/validity.py      # writes results/validity.json and results/TABLES.md (about 10 s)
"""
import csv
import functools
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / 'lab/studies/mission-replay'), str(ROOT / 'lab/studies/wayfarer-science-coherence')]
import cases as coherence  # noqa: E402
import today  # noqa: E402

replay = today.R
dust = coherence.dust()
exposure = replay.P

CRUISE_KM_S = dust.V_CRUISE / 1e3
SHIELD = coherence.ship_stack()
CASES = ('LOW', 'NOMINAL', 'HIGH')
SHATTER_FROM_KM_S = 3.0
ANCHOR_KM_S = 7.0
STURDY_WALL_CM, STURDY_FROM_KM_S = 0.2, 5.0
WALL_YIELD_KSI = coherence.REFERENCES['nasa_whipple_shield']['wall_yield_ksi']
GRAIN_G_CM3 = dust.RHO_GRAIN / 1e3

FASTEST = {  # km/s: what has been reached, with what; sources in REPORT.md
    'double wall, aluminium spheres, tests scored here': 8.06,
    'double wall, aluminium spheres, three-stage gun (NASA/UDRI abstract)': 9.28,
    'double wall, aluminium spheres, three-stage gun (journal version, read as an abstract only)': 9.89,
    'shields, thin discs and hollow cylinders instead of grains': 15.0,
    'micron grains on single surfaces, dust accelerator': 115.0,
}
VALIDATION_ENDS_KM_S = 10.0


# ---------- the tests ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Test:
    name: str
    grain_cm: float
    grain_g_cm3: float
    speed_km_s: float
    bumper_cm: float
    bumper_g_cm3: float
    spacing_cm: float
    wall_cm: float
    wall_g_cm3: float
    wall_yield_ksi: float
    failed: bool

    @property
    def mass_kg(self):
        return math.pi / 6 * self.grain_cm ** 3 * self.grain_g_cm3 / 1e3

    @property
    def energy_J(self):
        return 0.5 * self.mass_kg * (self.speed_km_s * 1e3) ** 2

    @property
    def stack(self):
        return {'bumper_m': self.bumper_cm / 100, 'standoff_m': self.spacing_cm / 100, 'wall_m': self.wall_cm / 100}


@functools.cache
def tests():
    with (HERE / 'data/nasa_whipple_tests.tsv').open() as rows:
        return [Test(row['test'], *(float(row[key]) for key in list(row)[1:10]), row['failed'] == 'yes') for row in csv.DictReader(rows, delimiter='\t')]


def scored_tests():
    return [t for t in tests() if t.speed_km_s >= SHATTER_FROM_KM_S]


# ---------- NASA's equations, NASA/TP-2003-210788 4-10 and 4-12 to 4-15, normal impact ------------------------------------------------------

def nasa_limit_cm(speed_km_s, bumper_cm, bumper_g_cm3, spacing_cm, wall_cm, wall_g_cm3, wall_yield_ksi, grain_g_cm3):
    fit = coherence.REFERENCES['nasa_whipple_shield']
    ratio = bumper_cm / (wall_cm ** (2 / 3) * spacing_cm ** (1 / 3))
    k_high = fit['coefficient'] if ratio >= fit['thin_bumper_ratio'] else fit['thin_bumper_slope'] * ratio + fit['thin_bumper_offset']

    def melted(speed):
        return (k_high * grain_g_cm3 ** (-1 / 3) * speed ** (-2 / 3) * bumper_g_cm3 ** (-1 / 9) * spacing_cm ** 0.5
                * (wall_cm * wall_g_cm3) ** (2 / 3) * (wall_yield_ksi / 70) ** (1 / 3))

    def whole(speed):
        return 1.9 * (wall_cm * (wall_yield_ksi / 40) ** 0.5 + 0.37 * bumper_cm * bumper_g_cm3) * grain_g_cm3 ** -0.5 * speed ** (-2 / 3)

    if speed_km_s >= ANCHOR_KM_S:
        return melted(speed_km_s)
    if speed_km_s <= SHATTER_FROM_KM_S:
        return whole(speed_km_s)
    share = (speed_km_s - SHATTER_FROM_KM_S) / (ANCHOR_KM_S - SHATTER_FROM_KM_S)
    return whole(SHATTER_FROM_KM_S) + share * (melted(ANCHOR_KM_S) - whole(SHATTER_FROM_KM_S))


def nasa_predicts_failure(t):
    return t.grain_cm > nasa_limit_cm(t.speed_km_s, t.bumper_cm, t.bumper_g_cm3, t.spacing_cm, t.wall_cm, t.wall_g_cm3, t.wall_yield_ksi, t.grain_g_cm3)


def rule_predicts_failure(t, case):
    return dust.impact(t.mass_kg, t.speed_km_s * 1e3, case, **t.stack)['breach']


def bumper_breaks_grain(t):
    """The rule's own condition for its cloud branch, the only branch the ship's shield uses."""
    return dust.impact(t.mass_kg, t.speed_km_s * 1e3, 'NOMINAL', **t.stack)['disrupted']


def score(predicts_failure, tests_used):
    outcomes = [(t.failed, predicts_failure(t)) for t in tests_used]
    held, failed = [p for f, p in outcomes if not f], [p for f, p in outcomes if f]
    return {'walls_that_held': len(held), 'called_failed_but_held': sum(held), 'walls_that_failed': len(failed), 'called_safe_but_failed': len(failed) - sum(failed)}


def scores():
    groups = {'grain broken up': [t for t in scored_tests() if bumper_breaks_grain(t)], 'bumper too thin for that': [t for t in scored_tests() if not bumper_breaks_grain(t)]}
    predictions = {'NASA equations': nasa_predicts_failure} | {f'ship rule, {case}': functools.partial(rule_predicts_failure, case=case) for case in CASES}
    return {group: {name: score(predicts, chosen) for name, predicts in predictions.items()} for group, chosen in groups.items()}


def wall_load_J_m2(t):
    """The load the rule compares with its allowance: half the energy over a 30 degree cloud."""
    return dust.impact(t.mass_kg, t.speed_km_s * 1e3, 'NOMINAL', **t.stack)['cloud_J_m2']


def wall_loads():
    clouds = [(t, wall_load_J_m2(t)) for t in scored_tests() if bumper_breaks_grain(t)]
    sturdy = [(t, load) for t, load in clouds if t.wall_cm >= STURDY_WALL_CM and t.speed_km_s >= STURDY_FROM_KM_S]
    return {'allowance': exposure.BUMPER['NOMINAL']['F_allow'], 'tests': len(clouds),
            'walls_2_mm_or_thicker_from_5_km_s': {'tests': len(sturdy), 'highest_held': max(load for t, load in sturdy if not t.failed),
                                                  'lowest_failed': min(load for t, load in sturdy if t.failed)},
            'any_wall': {'lowest_failed': min(load for t, load in clouds if t.failed)}}


# ---------- test range against the ship ------------------------------------------------------------------------------------------------------

def span(values):
    values = list(values)
    return [min(values), max(values)]


def conditions(mass_kg, speed_m_s):
    grain_m = coherence.grain_diameter_m(mass_kg)
    return {'speed_km_s': speed_m_s / 1e3, 'energy_per_kg_J': 0.5 * speed_m_s ** 2, 'grain_mm': grain_m * 1e3, 'grain_mass_g': mass_kg * 1e3,
            'energy_J': 0.5 * mass_kg * speed_m_s ** 2, 'spacing_m': SHIELD['standoff_m'], 'spacing_over_grain': SHIELD['standoff_m'] / grain_m,
            'bumper_over_grain': SHIELD['bumper_m'] / grain_m}


def domain():
    scored = scored_tests()
    tested = {'speed_km_s': span(t.speed_km_s for t in scored), 'energy_per_kg_J': span(0.5 * (t.speed_km_s * 1e3) ** 2 for t in scored),
              'grain_mm': span(10 * t.grain_cm for t in scored), 'grain_mass_g': span(1e3 * t.mass_kg for t in scored), 'energy_J': span(t.energy_J for t in scored),
              'spacing_m': span(t.spacing_cm / 100 for t in scored), 'spacing_over_grain': span(t.spacing_cm / t.grain_cm for t in scored),
              'bumper_over_grain': span(t.bumper_cm / t.grain_cm for t in scored)}
    at = {name: conditions(dust.largest_stopped(speed), speed) for name, speed in (('ship_at_7_km_s', 7e3), ('ship_at_cruise', dust.V_CRUISE))}
    return {'tests': len(scored), 'tested': tested, **at}


def bumper_takes_up_grain():
    """Momentum bookkeeping for the heaviest grain the rule stops at cruise, if it shares its momentum with the bumper column it covers."""
    grain_m = coherence.grain_diameter_m(dust.largest_stopped(dust.V_CRUISE))
    column = dust.RHO_BUMPER * SHIELD['bumper_m'] / (2 / 3 * dust.RHO_GRAIN * grain_m)
    return {'bumper_mass_over_grain_mass': column, 'shared_speed_km_s': CRUISE_KM_S / (1 + column), 'energy_left_in_forward_motion': 1 / (1 + column)}


# ---------- the limit carried to cruise ------------------------------------------------------------------------------------------------------

def rule_limit(case):
    energy_J = exposure.bumper_defeat_energy(SHIELD['standoff_m'], case)
    return lambda speed_m_s: 2 * energy_J / speed_m_s ** 2


@functools.cache
def nasa_shield_limit_kg():
    metal = coherence.REFERENCES['nasa_whipple_shield']['aluminium_density_g_cm3']
    grain_cm = nasa_limit_cm(ANCHOR_KM_S, 100 * SHIELD['bumper_m'], metal, 100 * SHIELD['standoff_m'], 100 * SHIELD['wall_m'], metal, WALL_YIELD_KSI, GRAIN_G_CM3)
    return math.pi / 6 * grain_cm ** 3 * GRAIN_G_CM3 / 1e3


def nasa_limit(speed_exponent):
    return lambda speed_m_s: nasa_shield_limit_kg() * (speed_m_s / (ANCHOR_KM_S * 1e3)) ** -speed_exponent


def rule_from_7_by_momentum(speed_m_s):
    return dust.largest_stopped(ANCHOR_KM_S * 1e3) * ANCHOR_KM_S * 1e3 / speed_m_s


LIMITS = {
    'rule, HIGH damage': rule_limit('HIGH'),
    'rule, as published': rule_limit('NOMINAL'),
    'rule, LOW damage': rule_limit('LOW'),
    'NASA fit stretched to this shield, same energy': nasa_limit(2),
    'rule at 7 km/s, then same momentum': rule_from_7_by_momentum,
    'NASA fit stretched to this shield, same momentum': nasa_limit(1),
}


# ---------- today's leg ----------------------------------------------------------------------------------------------------------------------

@functools.cache
def bow_first_steps():
    """(time s, speed m/s, distance from the Sun AU, path m, duration s) of today's reference leg on the replay's own time grid, bow first."""
    ship = today.ship()
    scenario = next(s for s in today.scenarios(ship['departure_t']) if s['id'] == 'ref')
    timeline = replay.build_timeline(ship, scenario)
    times = replay.sample_times(timeline)
    grid = [a + (b - a) * k / 6 for a, b in zip(times, times[1:]) for k in range(6)] + times[-1:]
    states = [replay.state(timeline, t) for t in grid]
    steps = []
    for a, b in zip(states, states[1:]):
        if a['t'] < 0 or b['t'] <= a['t'] or a['body_deg'] > 90 or a['mode'] == 'FLIP' or 'BROADSIDE' in (a['attitude'], b['attitude']):
            continue
        speed, duration = max(0.5 * (a['v'] + b['v']), 1.0), b['t'] - a['t']
        steps.append((a['t'], speed, max(0.5 * (a['r'] + b['r']), 0.05), speed * duration, duration))
    return steps


def bow_area_m2():
    return replay.dust_items(json.loads(replay.DPA1.read_text()))[0]['brow']['area_m2']


def grains_past_shield(limit_kg, environment, slower_than_m_s=math.inf):
    dust_case = exposure.E.CASE[environment]
    total = 0.0
    for _, speed, sun_au, path_m, _ in bow_first_steps():
        for population in exposure.POPS:
            relative = math.hypot(speed, exposure.VG[population])
            if relative < slower_than_m_s:
                total += bow_area_m2() * path_m * exposure.N_pop(limit_kg(relative), sun_au, dust_case)[population]
    return total


def time_to_speed_h(speed_m_s):
    drive = today.ship()
    exhaust, departure_kg = drive['ve'], drive['departure_t'] * 1e3
    burned_kg = departure_kg * (1 - math.exp(-speed_m_s / exhaust))
    return burned_kg / (replay.sv('thrust_cap_MN') * 1e6 / exhaust) / 3600


def leg():
    published = json.loads(today.RESULT.read_text())['scenarios'][0]['summary']['exposure']['brow']
    end = VALIDATION_ENDS_KM_S * 1e3
    counted = grains_past_shield(LIMITS['rule, as published'], 'NOMINAL')
    return {'published_count': published, 'recomputed_count': counted, 'hours_to_validation_end': time_to_speed_h(end),
            'count_below_validation_end': grains_past_shield(LIMITS['rule, as published'], 'NOMINAL', end),
            'dust_own_speed_km_s': {p: v / 1e3 for p, v in exposure.VG.items()}}


def carried():
    return {name: {'stopped_mg_at_7_km_s': 1e6 * limit(7e3), 'stopped_ug_at_cruise': 1e9 * limit(dust.V_CRUISE),
                   'grains_per_leg': {env: grains_past_shield(limit, env) for env in CASES}} for name, limit in LIMITS.items()}


# ---------- output ---------------------------------------------------------------------------------------------------------------------------

def build():
    return {'cruise_km_s': CRUISE_KM_S, 'fastest_km_s': FASTEST, 'validation_ends_km_s': VALIDATION_ENDS_KM_S, 'scores': scores(), 'wall_loads_J_m2': wall_loads(),
            'domain': domain(), 'bumper': bumper_takes_up_grain(), 'limits': carried(), 'leg': leg()}


def rounded(value):
    if isinstance(value, dict):
        return {key: rounded(v) for key, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return float(f'{value:.5g}') if isinstance(value, float) else value


def table(head, rows):
    return '\n'.join(['| ' + ' | '.join(row) + ' |' for row in (head, ['---'] * len(head), *rows)])


def tables(result):
    d, short = result['domain'], lambda v: f'{v:,.0f}' if v >= 1000 and v < 1e6 else f'{v:.3g}'
    scored = '\n\n'.join(f'### {group.capitalize()}\n\n' + table(
        ['Prediction', 'Walls that held', 'wrongly called failed', 'Walls that failed', 'wrongly called safe'],
        [[name, *(str(s[k]) for k in ('walls_that_held', 'called_failed_but_held', 'walls_that_failed', 'called_safe_but_failed'))] for name, s in by_name.items()])
        for group, by_name in result['scores'].items())
    ranges = table(['Quantity', 'Tests, lowest', 'Tests, highest', 'Ship at 7 km/s', 'Ship at cruise'],
                   [[key, short(low), short(high), short(d['ship_at_7_km_s'][key]), short(d['ship_at_cruise'][key])] for key, (low, high) in d['tested'].items()])
    limits = table(['Limit', 'stops at 7 km/s (mg)', 'stops at cruise (µg)', 'grains per leg, LOW dust', 'NOMINAL dust', 'HIGH dust'],
                   [[name, short(v['stopped_mg_at_7_km_s']), short(v['stopped_ug_at_cruise']), *(short(n) for n in v['grains_per_leg'].values())] for name, v in result['limits'].items()])
    return f'# Tables\n\nWritten by `validity.py`.\n\n## Against the tests\n\n{scored}\n\n## Test range and ship\n\n{ranges}\n\n## Carried to cruise\n\n{limits}\n'


def main():
    result = rounded(build())
    (HERE / 'results/validity.json').write_text(json.dumps(result, indent=1) + '\n')
    (HERE / 'results/TABLES.md').write_text(tables(result))
    print(tables(result))
    print(json.dumps({k: result[k] for k in ('wall_loads_J_m2', 'bumper', 'leg')}, indent=1))


if __name__ == '__main__':
    main()
