"""Where do the 2.9 % and 5.5 % neutron shares of the Fusion drive's target burn come from, and what heat does each put into the engine? (#241)

Runs the burn and the pulse ledger of lab/studies/fusion-ignition unchanged, swapping only the reaction rates. Standard library only; it
writes nothing outside this folder.

    python3 lab/studies/neutron-energy/model.py      # writes results/neutron_energy.json and results/TABLES.md (about 20 s)
"""
import functools
import inspect
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / 'lab/studies/fusion-ignition')]
import ledger  # noqa: E402
import spec  # noqa: E402
import vertex_radiation as vr  # noqa: E402
import vertex_source as vs  # noqa: E402

PUBLISHED = ROOT / 'lab/studies/fusion-ignition/results/fusion_ignition.json'
STEADY = ROOT / 'lab/studies/selective-fusion/results/fusion.json'
OWNER_STEP = 'dt = 0.01 /'

# Bosch & Hale, Nucl. Fusion 32 (1992) 611, Table IV: gamow_keV_half, S-factor numerator, denominator, upper energy in the centre of mass.
# The low-energy D-3He row was compared with the open-source WarpX implementation; the two high-energy rows are checked only by how well they
# join the low-energy ones (cross_section_joins).
DHE3_LOW = (68.7508, (5.7501e6, 2.5226e3, 4.5566e1), (-3.1995e-3, -8.5530e-6, 5.9014e-8), 900.0)
DHE3_HIGH = (68.7508, (-8.3993e5,), (-2.6830e-3, 1.1633e-6, -2.1332e-10, 1.4250e-14), 4800.0)
DT_HIGH = (34.3827, (-1.4714e6,), (-8.4127e-3, 4.7983e-6, -1.0748e-9, 8.5184e-14), 4700.0)
DT_LOW_LIMIT_KEV = 550.0

# Total neutron cross sections in barn, ENDF/B-VIII.0 at 294 K (elastic + n,2n for D; elastic + n,p + n,d for 3He; elastic for 4He and p), at
# the two birth energies. Tritium, below 1 % of the nuclei, is left out.
NEUTRON_TOTAL_BARN = {'DDn': {'D': 2.3639, 'He3': 2.3646 + 0.7369, 'alpha': 3.2577, 'p': 2.5866},
                      'DT': {'D': 0.6403 + 0.1667, 'He3': 0.9684 + 0.1213 + 0.0761, 'alpha': 1.0608, 'p': 0.6844}}
BARN_M2 = 1e-28


@functools.cache
def ship():
    return spec.load(ROOT)[0]


@functools.cache
def published():
    return json.loads(PUBLISHED.read_text())['ledger']


# ---------- reaction rates --------------------------------------------------------------------------------------------------------------

def cross_section_m2(row, energy_keV):
    gamow, numerator, denominator, _ = row
    s_factor = sum(a * energy_keV ** i for i, a in enumerate(numerator)) / (1.0 + sum(b * energy_keV ** (i + 1) for i, b in enumerate(denominator)))
    return s_factor / (energy_keV * math.exp(gamow / math.sqrt(energy_keV))) * 1e-31


def dhe3_m2(energy_keV):
    return cross_section_m2(DHE3_LOW if energy_keV <= DHE3_LOW[3] else DHE3_HIGH, min(energy_keV, DHE3_HIGH[3]))


def dt_m2(energy_keV):
    return vs.sigma_xs('DT', energy_keV) if energy_keV <= DT_LOW_LIMIT_KEV else cross_section_m2(DT_HIGH, min(energy_keV, DT_HIGH[3]))


CROSS_SECTIONS = {'DHe3': dhe3_m2, 'DT': dt_m2, 'DDn': lambda e: vs.sigma_xs('DDn', e), 'DDp': lambda e: vs.sigma_xs('DDp', e)}


@functools.cache
def maxwellian_m3_s(reaction, temperature_keV, points=4000):
    a, b = vs.PAIR[reaction]
    reduced_kg = vr.M_ION[a] * vr.M_ION[b] / (vr.M_ION[a] + vr.M_ION[b]) * vr.AMU
    step_keV = max(30.0 * temperature_keV, 2000.0) / points
    energies = [(i + 0.5) * step_keV for i in range(points)]
    integral = sum(CROSS_SECTIONS[reaction](e) * e * math.exp(-e / temperature_keV) for e in energies) * step_keV * vr.KEV ** 2
    return math.sqrt(8.0 / (math.pi * reduced_kg)) * (temperature_keV * vr.KEV) ** -1.5 * integral


def cross_sections_for_all(top_keV=1000.0, ratio=1.02):
    """Reactivity of all four reactions from the cross sections above each fit's limit, as a log-spaced table."""
    tables = {}
    for reaction, limit in vr.BH_VALID_KEV.items():
        count = math.ceil(math.log(top_keV / limit) / math.log(ratio)) + 1
        tables[reaction] = [maxwellian_m3_s(reaction, limit * ratio ** i) for i in range(count + 1)]

    def rate(reaction, temperature_keV):
        limit = vr.BH_VALID_KEV[reaction]
        if temperature_keV <= limit:
            return vr.sigma_v(reaction, temperature_keV)
        table = tables[reaction]
        x = min(math.log(temperature_keV / limit) / math.log(ratio), len(table) - 1.001)
        i = int(x)
        return table[i] + (x - i) * (table[i + 1] - table[i])
    return rate


def cross_section_joins():
    return {'DHe3 at 900 keV': cross_section_m2(DHE3_HIGH, 900.0) / cross_section_m2(DHE3_LOW, 900.0) - 1.0,
            'DT at 550 keV': cross_section_m2(DT_HIGH, 550.0) / vs.sigma_xs('DT', 550.0) - 1.0}


def reactivity_check():
    """Integral of the cross sections against the published reactivity fit, inside the fit's range."""
    return {r: {f'{T:g} keV': maxwellian_m3_s(r, T) / vr.sigma_v(r, T) - 1.0 for T in temps}
            for r, temps in (('DHe3', (50.0, 100.0, 190.0)), ('DDn', (50.0, 100.0)), ('DDp', (50.0, 100.0)), ('DT', (50.0, 100.0)))}


# ---------- the burn, with the owner's code ----------------------------------------------------------------------------------------------

def run(rate, areal_density_g_cm2=None, burn=ledger.burn, mass_kg=None):
    case = dict(ledger.base_case(ship()), rhoR_g_cm2=areal_density_g_cm2 or published()['design']['case']['rhoR_g_cm2'])
    return burn(ship(), case, mass_kg=mass_kg, rows=400, reactivity=rate)


def finer_burn(fraction):
    """The owner's burn() with a smaller time step: its source with that one literal changed."""
    source = inspect.getsource(ledger.burn)
    assert source.count(OWNER_STEP) == 1
    scope = dict(vars(ledger))
    exec(source.replace(OWNER_STEP, f'dt = {fraction} /'), scope)
    return scope['burn']


def mass_for_yield(rate, yield_J):
    """Target mass that gives the yield at the published areal density (bisection)."""
    published_kg = published()['design']['mass_kg']
    low, high = published_kg, 1.5 * published_kg
    for _ in range(20):
        middle = 0.5 * (low + high)
        low, high = (low, middle) if run(rate, mass_kg=middle)['energy']['fusion_J'] > yield_J else (middle, high)
    return 0.5 * (low + high)


def temperatures(result):
    """Peak ion temperature, its average weighted by fusion energy, and the share of the fusion energy released above the two fit limits."""
    rows = result['history']
    steps = [(b[12] - a[12], 0.5 * (a[1] + b[1])) for a, b in zip(rows, rows[1:])]
    total = sum(energy for energy, _ in steps)
    above = lambda limit: sum(energy for energy, t in steps if t > limit) / total
    return dict(peak_keV=max(r[1] for r in rows), fusion_weighted_keV=sum(energy * t for energy, t in steps) / total,
                fusion_above_100_keV=above(100.0), fusion_above_190_keV=above(190.0))


def lines(result):
    """Neutron energy by origin, as shares of the fusion energy."""
    energy = result['energy']
    share = lambda r: energy['by_reaction_J'][r] / vr.Q[r] * vr.PRODUCTS[r]['n'] / energy['fusion_J']
    return dict(dd_2_45_MeV=share('DDn'), dt_14_1_MeV=share('DT'))


def summary(result):
    energy, particles = result['energy'], result['particles']
    return dict(fusion_MJ=energy['fusion_J'] / 1e6, neutron_MJ=energy['neutron_J'] / 1e6, xray_MJ=energy['xray_J'] / 1e6, plasma_MJ=energy['plasma_J'] / 1e6,
                neutron_share=energy['neutron_J'] / energy['fusion_J'], xray_share=energy['xray_J'] / energy['fusion_J'],
                plasma_share=energy['plasma_J'] / energy['fusion_J'], neutron_share_with_driver_heat=energy['neutron_J'] / (energy['fusion_J'] + energy['heat_in_J']),
                neutrons=particles['neutrons'], tritium_burned=particles['reactions']['DT'] / particles['reactions']['DDp'], lines=lines(result),
                temperature=temperatures(result), residual_share=energy['residual_share'], areal_density_g_cm2=result['case']['rhoR_g_cm2'], target_mg=result['mass_kg'] * 1e6)


# ---------- the heat, on common bases -----------------------------------------------------------------------------------------------------

def cell(result):
    energy, particles = result['energy'], result['particles']
    return dict(fusion_J=energy['fusion_J'], heat_J=energy['heat_in_J'], xray_J=energy['xray_J'], neutron_J=energy['neutron_J'], plasma_J=energy['plasma_J'],
                residual_J=energy['residual_J'], number_change_J=energy['number_change_J'], reacted_kg=particles['reacted_kg'],
                burn_fraction=particles['burn_fraction_mass'])


def heat(result, rate_Hz):
    """One engine's heat at a pulse rate, through the published C1 nozzle and its 63 % pickup; GW."""
    nozzle = published()['nozzle']['C1|1']
    pulse = ledger.pulse(cell(result), result['mass_kg'], rate_Hz, nozzle, nozzle['budget_W'])
    GW = lambda joule: joule * rate_Hz / 1e9
    return dict(rate_Hz=rate_Hz, fusion_GW=pulse['fusion_W'] / 1e9, thrust_kN=pulse['thrust_N'] / 1e3, neutron_made_GW=GW(pulse['neutron_J']),
                neutron_heat_GW=GW(pulse['n_abs_J']), neutron_heat_at_87_percent_GW=vs.NEUTRON_ABSORBED * GW(pulse['neutron_J']), xray_heat_GW=GW(pulse['x_abs_J']),
                plasma_heat_GW=GW(pulse['hit_J']), total_heat_GW=pulse['engine_heat_W'] / 1e9, neutron_heat_over_budget=GW(pulse['n_abs_J']) * 1e9 / pulse['budget_W'],
                total_over_budget=pulse['heat_over'], budget_GW=pulse['budget_W'] / 1e9)


def common_bases(results):
    rate_Hz = published()['pulse']['Hz']
    reference = heat(results['held'], rate_Hz)
    bases = {}
    for name, result in results.items():
        same_rate = heat(result, rate_Hz)
        bases[name] = {'same target and pulse rate': same_rate,
                       'same fusion power': heat(result, rate_Hz * reference['fusion_GW'] / same_rate['fusion_GW']),
                       'same thrust': heat(result, rate_Hz * reference['thrust_kN'] / same_rate['thrust_kN'])}
    return bases


# ---------- do the neutrons leave the fuel? -----------------------------------------------------------------------------------------------

def uncollided_escape(depth):
    """Chance that a neutron born anywhere in a uniform sphere of radius `depth` mean free paths leaves without a collision (Case et al. 1953)."""
    if depth < 1e-3:
        return 1.0 - 0.75 * depth
    return 3.0 / (8.0 * depth ** 3) * (2.0 * depth ** 2 - 1.0 + (1.0 + 2.0 * depth) * math.exp(-2.0 * depth))


def neutron_escape(result):
    """Energy leaving in neutrons that never hit a nucleus of the target: a floor for the escaping share. Birth lines follow the overall split."""
    history, split = result['history'], lines(result)
    total = sum(split.values())
    weights = {'DDn': split['dd_2_45_MeV'] / total, 'DT': split['dt_14_1_MeV'] / total}
    out = dict.fromkeys(weights, 0.0)
    made = history[-1][14]
    depth_at_start = {}
    for a, b in zip(history, history[1:]):
        radius_m = result['R0_m'] * 0.5 * (a[3] + b[3])
        volume_m3 = 4.0 / 3.0 * math.pi * radius_m ** 3
        for line, sigma in NEUTRON_TOTAL_BARN.items():
            depth = sum(0.5 * (a[column] + b[column]) * sigma[nucleus] for nucleus, column in (('D', 6), ('He3', 7), ('alpha', 8), ('p', 9))) * BARN_M2 / volume_m3 * radius_m
            depth_at_start.setdefault(line, depth)
            out[line] += (b[14] - a[14]) / made * uncollided_escape(depth)
    return dict(mean_free_paths_at_start=depth_at_start, uncollided=out, uncollided_energy=sum(weights[k] * out[k] for k in out))


# ---------- the numbers that look alike ----------------------------------------------------------------------------------------------------

def lookalikes():
    steady = json.loads(STEADY.read_text())
    return dict(steady_100_keV_half_the_tritium_burns=steady['reference_point']['neutron'],
                steady_100_keV_all_tritium_burns=steady['tritium_band']['all_burns']['neutron'],
                steady_100_keV_no_tritium_burns=steady['tritium_band']['none_burns']['neutron'],
                engine_design_assumption=published()['design_cell']['neutron_J'] / published()['design_cell']['fusion_J'])


def build():
    rates = {'held': vr.sigma_v, 'cross_sections': ledger.cross_section_reactivity(ship()), 'all_cross_sections': cross_sections_for_all()}
    results = {name: run(rate) for name, rate in rates.items()}
    only = lambda *names: lambda r, t: rates['cross_sections' if r in names else 'held'](r, t)
    masses_kg = {name: mass_for_yield(rates[name], results['held']['energy']['fusion_J']) for name in ('cross_sections', 'all_cross_sections')}
    results_at_yield = {name: run(rates[name], mass_kg=mass) for name, mass in masses_kg.items()}
    owner = published()['design']
    finer = {name: {f'{step:g}': summary(run(rate, burn=finer_burn(step)))['neutron_share'] for step in (0.005, 0.0025)} for name, rate in rates.items()}
    return dict(
        contract='WF_NEUTRON_ENERGY', cls='RESEARCH',
        published=dict(held=owner['shares']['neutron'], cross_sections=owner['dd_from_cross_sections']['neutron_share']),
        runs={name: summary(r) for name, r in results.items()},
        one_reaction_changed={'+'.join(n): summary(run(only(*n)))['neutron_share'] for n in (('DDn',), ('DDp',), ('DT',), ('DDn', 'DDp'))},
        yield_MJ_by_areal_density={f'{density:g} g/cm2': {name: run(rate, density)['energy']['fusion_J'] / 1e6 for name, rate in rates.items()}
                                   for density in (96.7, 200.0, 800.0)},
        same_yield={name: summary(r) for name, r in results_at_yield.items()},
        heat_per_engine=common_bases(results), heat_at_same_yield={name: heat(r, published()['pulse']['Hz']) for name, r in results_at_yield.items()},
        neutron_escape={name: neutron_escape(r) for name, r in results.items()},
        lookalikes=lookalikes(),
        checks=dict(finer_time_step=finer, reactivity_integral_vs_fit=reactivity_check(), cross_section_joins=cross_section_joins(),
                    rates_m3_s={f'{T:g} keV': {name: {r: rate(r, T) for r in vr.Q} for name, rate in rates.items()} for T in (100.0, 200.0, 500.0, 600.0)}))


RUN_NAMES = {'held': 'A. D-D and D-T held above 100 keV (the ledger)', 'cross_sections': 'B. D-D and D-T from cross sections',
             'all_cross_sections': 'C. D-³He from cross sections too'}


def tables(data):
    percent = lambda x: f'{100 * x:.2f} %'
    row = lambda *cells: '| ' + ' | '.join(str(c) for c in cells) + ' |'
    out = ['## One burn, three sets of rates', '', row('Rates', 'Neutrons', 'X-rays', 'Left in plasma', 'Fusion energy', 'Neutron energy', 'Tritium burned', 'Peak ion temperature'),
           row(*['---'] * 8)]
    for name, r in data['runs'].items():
        out.append(row(RUN_NAMES[name], percent(r['neutron_share']), percent(r['xray_share']), percent(r['plasma_share']), f'{r["fusion_MJ"]:,.0f} MJ',
                       f'{r["neutron_MJ"]:.1f} MJ', f'{100 * r["tritium_burned"]:.0f} %', f'{r["temperature"]["peak_keV"]:.0f} keV'))
    out += ['', '## Heat into one engine, against a 2.70 GW radiator share', '', row('Basis', 'Rates', 'Neutron heat', 'X-ray heat', 'Plasma heat', 'Total', 'Neutrons over budget', 'Total over budget'),
            row(*['---'] * 8)]
    line = lambda basis, name, h: row(basis, RUN_NAMES[name][:1], f'{h["neutron_heat_GW"]:,.0f} GW', f'{h["xray_heat_GW"]:,.0f} GW', f'{h["plasma_heat_GW"]:,.0f} GW',
                                      f'{h["total_heat_GW"]:,.0f} GW', f'{h["neutron_heat_over_budget"]:,.0f}×', f'{h["total_over_budget"]:,.0f}×')
    for basis in data['heat_per_engine']['held']:
        out += [line(basis, name, data['heat_per_engine'][name][basis]) for name in RUN_NAMES]
    out += [line('same yield, heavier target', name, h) for name, h in data['heat_at_same_yield'].items()]
    return '\n'.join(out) + '\n'


def main():
    data = build()
    (HERE / 'results').mkdir(exist_ok=True)
    rounded = json.loads(json.dumps(data), parse_float=lambda x: float(f'{float(x):.6g}'))
    (HERE / 'results/neutron_energy.json').write_text(json.dumps(rounded, indent=1) + '\n')
    (HERE / 'results/TABLES.md').write_text(tables(data))
    return rounded


if __name__ == '__main__':
    print(json.dumps(main(), indent=1))
