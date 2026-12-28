"""The "How sure is this?" section the science simulations share: one idea to hold on to, one thing to try, then the values with their band.

Every number comes from tools/science_values.py or from the page's own study result, so a quantity reads the same on each page.
"""
import science_values as values
from marks import mark

TITLE = 'How sure is this?'


def section(idea, experiment, rows, sources=''):
    """`rows`: (quantity, value, how far it could be off, evidence mark, what it rests on)."""
    body = ''.join(f'<tr><th scope="row">{quantity} {mark(evidence)}</th><td class="num">{value}</td><td>{band}</td><td>{basis}</td></tr>'
                   for quantity, value, band, evidence, basis in rows)
    return (f'<section id="certainty"><h2>{TITLE}</h2><p>{idea}</p><p><b>Try it.</b> {experiment}</p>'
            f'<details><summary>The numbers and how far they could be off</summary><div class="scroll" tabindex="0"><table><thead><tr><th scope="col">Quantity</th>'
            f'<th scope="col">Value</th><th scope="col">Could be</th><th scope="col">Rests on</th></tr></thead><tbody>{body}</tbody></table></div>{sources}</details></section>')


def dust_rows():
    ship, leg, test, wall = values.ship(), values.leg_grains(), values.shield_test(), values.cases()['DMG-4']
    front = values.front()
    stopped_range_kg, stopped_kg = front['largest_stopped_cruise_range_kg'], min(front['largest_stopped_kg'].values())
    grain_kg = 1e-9
    return [
        ('Speed', f'{ship["target_c"]:g} c, {ship["target_m_s"] / 1e3:,.0f} km/s', f'{values.drive_study_target_c():.4f} c in our four-engine drive study', 'target',
         'The speed the ship is designed for. No drive has shown it.'),
        ('Energy of a 1 µg grain', f'{values.energy(values.energy_J(grain_kg, ship["target_m_s"]))}, or {values.tnt(values.energy_J(grain_kg, ship["target_m_s"]))} of TNT',
         '1 % more head on, 1 % less from behind', 'phys', 'Mass and speed alone'),
        ('Smallest grain through a bare 5 mm wall', f'{wall["ship"]:.0f} µm wide', '37 to 80 µm', 'model', 'A crater rule carried 40 times beyond the fastest laboratory dust'),
        ('Heaviest grain the front stops', values.mass(stopped_kg), ' to '.join(values.mass(kg) for kg in stopped_range_kg), 'model',
         f'The front layer {front["standoff_m"]:.0f} m ahead; the same stopped energy at every speed; shields are tested to about 10 km/s'),
        ('Our shield rule against a tested shield', f'{test["rule_g"]:.2g} g', f'NASA\'s fit to its tests: {test["nasa_g"]:.2g} g', 'model',
         f'At 7 km/s our rule stops {test["stricter"]:.0f} times less mass than the tested double wall. It called 15 of 22 walls that held failed, and one of 11 that failed safe'),
        ('Grains past the Bow Shield, one leg of today\'s ship', values.count(leg['expected']), f'{values.count(leg["low"])} to {values.count(leg["high"])}', 'model',
         'Few large grains have ever been counted far from the Sun'),
    ]


def ignition_rows(result):
    at_study, today, lever = result['reference'], result['today'], {c['label']: c for c in result['checks']}
    times = lambda v: f'{v:,.0f}×'
    burn_melt_s = lever['no driver']['melt_s']
    return [
        ('Fusion power per engine', f'{at_study["P_W"] / 1e12:.1f} TW', f'{today["P_W"] / 1e12:.1f} TW for today\'s ship', 'target', 'The engine study ran an earlier ship'),
        ('Heat over radiators, from the burn', times(at_study['burn_ratio']),
         f'{times(today["burn_ratio"])} at today\'s power, {times(lever["perfect capture"]["burn_ratio"])} if the nozzle caught all the plasma', 'model',
         'X-rays, neutrons and plasma traced onto the drawn engine'),
        ('The same with the heat of the driver', times(at_study['ratio']), f'{times(today["ratio"])} at today\'s power', 'model', 'Targets that give back 100 times the driver\'s energy'),
        ('Time until the engine is 1000 K hotter', f'{burn_melt_s * 1e3:.0f} ms', f'{at_study["melt_s"] * 1e3:.0f} ms with the heat of the driver', 'model', 'All heat spread evenly over 1,244 t'),
        ('Life of the nearest magnet', f'{at_study["coil_life_s"]:.1f} s', f'{today["coil_life_s"]:.1f} s at today\'s power', 'model', 'Neutrons on an unshielded coil'),
        ('A burn quiet enough to hold', 'not known', '', 'open', 'Nobody has shown one'),
    ]


def fusion_rows(result):
    ledger, band = result['reference_ledger'], result['tritium_band']
    none, every = band['none_burns'], band['all_burns']
    percent = lambda v: f'{100 * v:.1f} %'
    d_he3, d_d = (abs(values.cases()[case]['difference']) for case in ('FUS-3', 'FUS-4'))
    return [
        ('Energy of one D–³He reaction', f'{result["constants"]["energies_MeV"]["dhe3"]:g} MeV', 'better than 0.1 %', 'phys', 'The weighed masses of the nuclei'),
        ('How often nuclei fuse at 100 keV', 'published curves', f'{100 * d_he3:.0f} % apart for D–³He, {100 * d_d:.0f} % for D–D', 'phys', 'Two published fits to laboratory data'),
        ('D–³He above 190 keV', 'held at its 190 keV value', 'not known here', 'open', 'The published fit ends there, so the 200 keV setting leans on it'),
        ('Neutron share at 100 keV, 1:1 fuel', percent(ledger['neutron']), f'{percent(none["neutron"])} if no tritium burns, {percent(every["neutron"])} if all of it does', 'model',
         f'We assume {round(100 * result["constants"]["t_burn"])} % of the tritium burns'),
        ('Heat over radiators', f'{ledger["radiator_multiple"]:,.0f}×', f'{none["radiator_multiple"]:,.0f}× to {every["radiator_multiple"]:,.0f}× over the same range', 'model',
         'A plain, even plasma; a real one loses more'),
        ('Jet power the ship asks for', f'{result["canon"]["jet_W"] / 1e12:.0f} TW', 'a design value', 'target', 'Thrust times half the exhaust speed'),
        ('Keeping such a burn alight', 'not shown', '', 'open', 'No machine has burned D–³He for net energy'),
    ]


