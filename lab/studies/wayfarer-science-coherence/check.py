"""Run every reference case, look up every register entry, write results/coherence.json and the tables of REPORT.md.

    python3 lab/studies/wayfarer-science-coherence/check.py            # about 5 s
    python3 lab/studies/wayfarer-science-coherence/check.py --list     # print only, write nothing
"""
import argparse
import json
import tomllib
from collections import Counter
from pathlib import Path

import cases

HERE = Path(__file__).resolve().parent
RESULT = HERE / 'results' / 'coherence.json'
REPORT = HERE / 'REPORT.md'
OPEN, CHANGED = 'OPEN', 'TEXT CHANGED'


def register():
    entries = tomllib.loads((HERE / 'register.toml').read_text())['entry']
    return [entry | {'state': OPEN if entry['text'] in (cases.ROOT / entry['file']).read_text() else CHANGED} for entry in entries]


def result():
    rows, entries = cases.evaluate_all(), register()
    return {'study': HERE.name, 'cases': rows, 'register': entries,
            'summary': {'cases': len(rows), 'agree': sum(row['agrees'] for row in rows), 'entries': dict(Counter(entry['kind'] for entry in entries)),
                        'open': sum(entry['state'] == OPEN for entry in entries)}}


def shown(value):
    if value != 0 and not 1e-3 <= abs(value) < 1e7:
        return f'{value:.3g}'
    return f'{value:,.0f}' if abs(value) >= 1e4 else f'{value:.4g}'


def percent(row):
    return 'none' if abs(row['difference']) < 5e-5 else f"{100 * row['difference']:+.2g} %"


def table(header, rows):
    return '\n'.join('| ' + ' | '.join(cells) + ' |' for cells in (header, ['---'] * len(header), *rows))


def register_table(out):
    return table(('Id', 'Kind', 'Shown now', 'Finding', 'Fix', 'Where', 'Next'),
                 [(e['id'], e['kind'], e['shown'], e['finding'], e['fix'], f"`{e['file']}`", e['next']) for e in out['register']])


def case_table(out):
    return table(('Id', 'Case', 'Reference', 'Ship or page', 'Unit', 'Difference', 'Uncertainty and limits', 'Evidence', 'Source'),
                 [(r['id'], r['statement'], shown(r['reference']), shown(r['ship']), r['unit'], percent(r) + ('' if r['agrees'] else ' (does not agree)'),
                   r['uncertainty'], r['evidence'], r['source']) for r in out['cases']])


def source_table():
    return table(('Key', 'Source', 'Evidence', 'How it was checked'),
                 [(key, f"[{s['title']}]({s['url']})" if s['url'] else s['title'], s['class'], s['checked'])
                  for key, s in cases.REFERENCES['sources'].items()])


def fill(report, name, body):
    start, end = f'<!-- {name} -->', f'<!-- end {name} -->'
    head, rest = report.split(start)
    return f'{head}{start}\n{body}\n{end}{rest.split(end)[1]}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list', action='store_true')
    listing = parser.parse_args().list
    out = result()
    for row in out['cases']:
        print(f"{'agrees  ' if row['agrees'] else 'DIFFERS '}{row['id']:6s} {shown(row['reference']):>10s} {shown(row['ship']):>10s} {row['unit']:9s} {row['statement']}")
    for entry in out['register']:
        print(f"{entry['state']:13s}{entry['id']} {entry['kind']:13s}{entry['shown']}")
    print(out['summary'])
    if listing:
        return
    RESULT.parent.mkdir(exist_ok=True)
    RESULT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    report = REPORT.read_text()
    for name, body in (('register', register_table(out)), ('cases', case_table(out)), ('sources', source_table())):
        report = fill(report, name, body)
    REPORT.write_text(report)


if __name__ == '__main__':
    main()
