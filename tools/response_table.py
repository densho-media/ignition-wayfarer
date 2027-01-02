"""Holds what the response check measured (godot/scripts/response) against the table of docs/RESPONSE.md, whose last columns own the
numbers. Only a clearly slower answer fails.

python3 tools/response_table.py <log> [<log> ...]   prints the table's lines as these logs measured them
"""
import json
from pathlib import Path
import re
import sys

PAGE = Path(__file__).resolve().parents[1] / 'docs/RESPONSE.md'
MARKER = 'WF_GODOT_RESPONSE'
PARTS = ('walk', 'weightless', 'spacewalk', 'drone', 'helm')
MOMENTS = ('first', 'full', 'stop')
NEVER_MS = -1
FIRST_LATER_MS = 50
REST_LATER_MS = 100
REST_LATER_SHARE = 0.25


def cell(moment):
    return 'none' if moment['ms'] == NEVER_MS else f"{moment['ms']} ms ({moment['pictures']} / {moment['steps']})"


def allowed_ms(moment, table_ms):
    return table_ms + (FIRST_LATER_MS if moment == 'first' else max(REST_LATER_MS, REST_LATER_SHARE * table_ms))


def read_table(page):
    """{'Walk | keys': {'first': 58, 'full': 350, 'stop': 333}} from the columns headed 'now'."""
    table = {}
    for line in page.splitlines():
        cells = [part.strip() for part in line.strip().strip('|').split('|')]
        if len(cells) != 8 or not re.match(r'(\d+ ms|none)', cells[3]):
            continue
        now_ms = {moment: NEVER_MS if value == 'none' else int(value.split(' ms')[0]) for moment, value in zip(MOMENTS, cells[3::2])}
        table.update({f'{cells[0]} | {device}': now_ms for device in cells[1].split(', ')})
    return table


def compare(rows, table):
    """(what answers clearly slower than the table says, every other difference from it)."""
    slower, different = [], []
    for row, measured in rows.items():
        if row not in table:
            different.append(f'{row}: not in the table')
            continue
        for moment in MOMENTS:
            now_ms, table_ms = measured[moment]['ms'], table[row][moment]
            if now_ms == table_ms:
                continue
            said = f"{row}, {moment}: {cell(measured[moment])}, the table says {'none' if table_ms == NEVER_MS else f'{table_ms} ms'}"
            gone = now_ms == NEVER_MS
            clearly_slower = table_ms != NEVER_MS and (gone or now_ms > allowed_ms(moment, table_ms))
            (slower if clearly_slower else different).append(said)
    return slower, different


def held_against_the_table(result, page=PAGE):
    rows = result.get('notes', {}).get('rows', {})
    slower, different = compare(rows, read_table(page.read_text()))
    return {**result, 'result': 'FAIL' if slower else result['result'], 'fails': [*result.get('fails', []), *slower], 'differs_from_the_table': different}


def lines(rows):
    """Table lines with the same numbers in 'before' and 'now', devices that answer alike on one line."""
    alike = {}
    for row, measured in rows.items():
        motion, device = row.split(' | ')
        alike.setdefault((motion, tuple(cell(measured[moment]) for moment in MOMENTS)), []).append(device)
    return [f"| {motion} | {', '.join(devices)} | " + ' | '.join(f'{value} | {value}' for value in cells) + ' |' for (motion, cells), devices in alike.items()]


if __name__ == '__main__':
    measured_rows = {}
    for log in sys.argv[1:]:
        found = next(line for line in Path(log).read_text(errors='replace').splitlines() if line.startswith(MARKER + ' '))
        measured_rows.update(json.loads(found.split(' ', 1)[1])['notes']['rows'])
    print('\n'.join(lines(measured_rows)))
