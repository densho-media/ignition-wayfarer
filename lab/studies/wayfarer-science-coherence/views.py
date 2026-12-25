"""Do the built pages show one value, one unit and one status for one quantity? Reads a built site and compares it with the owners.

    python3 tools/wos.py --out runs/wos-preview
    python3 lab/studies/wayfarer-science-coherence/views.py runs/wos-preview          # prints, exits 1 on a disagreement
    python3 lab/studies/wayfarer-science-coherence/views.py runs/wos-preview --write  # also results/views.json and the table of REPORT.md
"""
import argparse
import html
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cases
import check

RESULT = check.HERE / 'results' / 'views.json'
NUMBER = r'([\d,]+(?:\.\d+)?)'
UNSEEN = re.compile(r'<(script|style|template)\b.*?</\1>|<!--.*?-->', re.S)
ROW = re.compile(r'<tr><th scope="row">(.*?)</th><td class="num">(.*?)</td><td>(.*?)</td><td>(.*?)</td></tr>', re.S)
STATUS = re.compile(r'<span class="ev ev-(\w+)"[^>]*>.*?</span>', re.S)


@dataclass(frozen=True)
class Quantity:
    """`shown`: page, the sentence around the number, and what turns the shown unit into `unit`."""
    name: str
    unit: str
    owner: Callable[[], float]
    shown: tuple


def ship(key, scale=1.0):
    return lambda: cases.flown()[key] * scale


def ignition(block, key):
    return lambda: cases.record('lab/studies/ignition-failures/results/ignition.json')[block][key]


def leg_grains():
    leg = cases.record('lab/studies/mission-replay/results/leg_today.json')
    return next(s for s in leg['scenarios'] if s['id'] == 'ref')['summary']['exposure']['brow']


QUANTITIES = (
    Quantity('Target speed', 'km/s', lambda: cases.CRUISE_M_S / 1e3, (
        ('dust', f'At {NUMBER} km/s a grain', 1), ('protection', f'At {NUMBER} km/s\\. Wayfarer', 1), ('protection', f'target speed is {NUMBER} c', cases.C_M_S / 1e3),
        ('fusion-ignition', f'16,356 t, {NUMBER} c', cases.C_M_S / 1e3))),
    Quantity('Energy of 1 kg of dust at the target speed', 'TJ', lambda: cases.kinetic_J(1.0, cases.CRUISE_M_S) / 1e12, (
        ('protection', f'Every kilogram carries {NUMBER} TJ', 1), ('protection', f'as much as {NUMBER} t of TNT', cases.TNT_J_KG / 1e9),
        ('protection', f'Energy of a 1 µg grain .{{1,12}}? {NUMBER} kJ', 1), ('dust', f'Energy of a 1 µg grain .{{1,12}}? {NUMBER} kJ', 1),
        ('dust', f'carries the energy of {NUMBER} g of TNT', cases.TNT_J_KG / 1e6))),
    Quantity('Spin gravity at the ring floor', 'g', lambda: cases.spin_gravity_g(28.0), (
        ('start', f'from the axis pulls at {NUMBER} g', 1), ('ship-state', f'Gravity at the ring floor {NUMBER} g', 1),
        ('walk-inside', f'\\( ?{NUMBER} g at the feet', 1), ('engineering', f'live for years in {NUMBER} g of spin gravity', 1))),
    Quantity('From the axis to the ring floor', 'm', lambda: cases.habitat_ring.floor(cases.spec()), (
        ('start', f'the floor {NUMBER} m from the axis', 1), ('start', f'rpm, floor {NUMBER} m from the axis', 1), ('ship-state', f'Ring floor radius {NUMBER} m', 1), ('walk-inside', f'at the feet, {NUMBER} m from the axis', 1))),
    Quantity('Departure mass of today\'s ship', 't', ship('departure_mass_kg', 1e-3), (
        ('fiji-drive', f'today\'s {NUMBER} t ship', 1), ('mission', f'flies today\'s ship: {NUMBER} t', 1), ('fusion-ignition', f'approved {NUMBER} t ship', 1))),
    Quantity('Exhaust speed of today\'s ship', 'km/s', ship('exhaust_velocity_m_s', 1e-3), (
        ('fiji-drive', f't ship counts on {NUMBER} Mm/s', 1e3), ('fiji-drive', f'Mm/s \\({NUMBER} km/s\\)\\. Both', 1), ('fusion-ignition', f'Exhaust speed, thrust \\(four engines\\) {NUMBER} km/s', 1))),
    Quantity('Thrust of today\'s ship', 'MN', ship('peak_thrust_N', 1e-6), (
        ('fiji-drive', f'today\'s ship uses {NUMBER} MN', 1), ('fusion-ignition', f'gives {NUMBER} MN of thrust', 1), ('first-ignition', f'Thrust {NUMBER} MN', 1), ('human-g', f'drive pushes {NUMBER} MN', 1))),
    Quantity('Acceleration of today\'s ship at departure', 'g', lambda: cases.flown()['accel_g'][0], (
        ('fusion-ignition', f'MN \\({NUMBER} g at departure\\)', 1), ('fortress', f'the drive gives {NUMBER} g', 1), ('human-g', f'accelerates at {NUMBER} g', 1),
        ('mission', f'Acceleration rises from {NUMBER} g', 1), ('ignition', f'instead of {NUMBER} g at the start', 1), ('first-ignition', f'Acceleration {NUMBER} to', 1))),
    Quantity('Drive power for 3 g, over today\'s', 'times', lambda: 3 / cases.flown()['accel_g'][0], (
        ('fortress', f'need {NUMBER} times the power of today', 1), ('human-g', f'would take {NUMBER} times the drive power', 1))),
    Quantity('Jet power of today\'s ship', 'TW', ship('peak_jet_power_W', 1e-12), (
        ('fusion', f'operating point \\({NUMBER} TW of jet\\)', 1), ('fusion', f'Jet power the ship asks for .{{1,12}}? {NUMBER} TW', 1), ('fusion-ignition', f'At {NUMBER} TW of jet power', 1))),
    Quantity('Fusion power per engine of today\'s ship', 'TW', ship('peak_fusion_power_W', 1e-12 / 4), (
        ('ignition', f'times at the {NUMBER} TW today\'s ship asks for', 1), ('ignition', f'TW {NUMBER} TW for today\'s ship', 1), ('fusion-ignition', f'{NUMBER} TW each', 1))),
    Quantity('Heat over radiators at start-up, from the burn', 'times', ignition('reference', 'burn_ratio'), (
        ('ignition', f'takes {NUMBER} times more heat', 1), ('ignition', f'from the burn .{{1,12}}? {NUMBER}×', 1))),
    Quantity('The same at today\'s power', 'times', ignition('today', 'burn_ratio'), (
        ('ignition', f'carry, and {NUMBER} times at the', 1), ('ignition', f'{NUMBER}× at today\'s power, ', 1))),
    Quantity('Start-up with the driver\'s heat: time to 1000 K hotter', 'ms', lambda: 1e3 * ignition('reference', 'melt_s')(), (
        ('ignition', f'{NUMBER} ms with the heat of the driver', 1), ('fusion-ignition', f'hotter after {NUMBER} ms with the drivers', 1))),
    Quantity('Neutron share, steady burn at 100 keV and 1:1 fuel', '%', lambda: 100 * cases.neutron_share(0.5, 100.0), (
        ('fusion', f'neutron share climbs from {NUMBER} %', 1), ('fusion', f'1:1 fuel .{{1,12}}? {NUMBER} %', 1), ('fusion-ignition', f'steady plasma that puts {NUMBER} %', 1))),
    Quantity('Neutron share, steady burn at 200 keV and 1:1 fuel', '%', lambda: 100 * cases.neutron_share(0.5, 200.0), (
        ('fusion', f'neutron share climbs from [\\d.]+ % to {NUMBER} %', 1),)),
    Quantity('Grains past the Bow Shield, one leg of today\'s ship', 'grains', leg_grains, (
        ('dust', f'about {NUMBER} grains through the front layer', 1), ('protection', f'about {NUMBER} grains get past the Bow Shield', 1), ('mission', f'Bow Shield count \\({NUMBER}\\)', 1))),
    Quantity('Shield rule: mass stopped, NASA\'s test over ours', 'times', lambda: cases.evaluate(next(c for c in cases.CASES if c.id == 'SHD-1'))['reference'] / cases.evaluate(next(c for c in cases.CASES if c.id == 'SHD-1'))['ship'], (
        ('dust', f'rule stops {NUMBER} times less', 1), ('protection', f'rule stops {NUMBER} times less', 1), ('mission', f'rule stops {NUMBER} times less', 1))),
)


OTHER_AREAS = {'start': 'index.html', 'ship-state': 'status/index.html', 'walk-inside': 'interior/index.html', 'engineering': 'engineering/index.html'}


def page(site, name):
    return (site / OTHER_AREAS.get(name, f'engineering/{name}/index.html')).read_text()


def plain(markup):
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', UNSEEN.sub(' ', markup)))).replace(' .', '.')


def rounding(shown):
    """Half a step of the last digit shown; a whole number ending in zeros may be rounded to its leading digits."""
    decimals = len(shown.partition('.')[2])
    return 0.5 * 10 ** -decimals if decimals else 0.5


def compare(site):
    rows = []
    for quantity in QUANTITIES:
        owner = quantity.owner()
        for name, sentence, to_unit in quantity.shown:
            found = re.search(sentence, plain(page(site, name)))
            row = {'quantity': quantity.name, 'unit': quantity.unit, 'owner': owner, 'page': name, 'shown': found and found.group(1), 'agrees': False}
            if found:
                value = float(found.group(1).replace(',', ''))
                row['value'] = value * to_unit
                row['agrees'] = abs(value * to_unit - owner) <= max(rounding(found.group(1)) * to_unit, 1e-3 * owner) * 1.001
            rows.append(row)
    return rows


def certainty(site):
    """Rows of the "How sure is this?" tables that several pages share, by quantity: the same words, value, band and status on each."""
    shared = defaultdict(dict)
    for name in ('dust', 'protection', 'fusion', 'ignition'):
        for quantity, *cells in ROW.findall(page(site, name).partition('id="certainty"')[2].partition('</section>')[0]):
            status = STATUS.search(quantity)
            shared[plain(STATUS.sub('', quantity)).strip()][name] = [status.group(1) if status else 'none', *(plain(cell).strip() for cell in cells)]
    return [{'quantity': quantity, 'status': sorted({cells[0] for cells in views.values()}), 'pages': sorted(views),
             'agrees': len({tuple(cells) for cells in views.values()}) == 1 and all(cells[0] != 'none' for cells in views.values())} for quantity, views in shared.items()]


def view_table(rows):
    by_quantity = defaultdict(list)
    for row in rows:
        by_quantity[row['quantity'], row['unit'], row['owner']].append(row)
    return check.table(('Quantity', 'Owner', 'Unit', 'Shown on'), [
        (name, check.shown(owner), unit, ', '.join(f"{row['page']} {row['shown']}{'' if row['agrees'] else ' (does not agree)'}" for row in group))
        for (name, unit, owner), group in by_quantity.items()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--write', action='store_true')
    arguments = parser.parse_args()
    rows, status = compare(arguments.site), certainty(arguments.site)
    for row in rows:
        print(f"{'agrees  ' if row['agrees'] else 'DIFFERS '}{row['quantity']}: owner {check.shown(row['owner'])} {row['unit']}, {row['page']} shows {row['shown']}")
    for row in status:
        print(f"{'agrees  ' if row['agrees'] else 'DIFFERS '}{row['quantity']}: {'/'.join(row['status'])} on {', '.join(row['pages'])}")
    if arguments.write:
        RESULT.write_text(json.dumps({'study': check.HERE.name, 'views': rows, 'certainty': status}, indent=1, ensure_ascii=False) + '\n')
        check.REPORT.write_text(check.fill(check.REPORT.read_text(), 'views', view_table(rows)))
    differing = [row for row in rows + status if not row['agrees']]
    print(f'{len(rows)} shown values of {len(QUANTITIES)} quantities, {len(status)} certainty rows, {len(differing)} disagree')
    sys.exit(bool(differing))


if __name__ == '__main__':
    main()
