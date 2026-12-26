import collections
import json
import statistics
import sys
from pathlib import Path


def spread(values):
    return [round(statistics.median(values), 1), round(min(values), 1), round(max(values), 1)]


def visits(folder):
    table = collections.defaultdict(lambda: collections.defaultdict(list))
    for file in sorted(Path(folder).glob('*.json')):
        build = file.stem.rsplit('_', 1)[0]
        visit = json.loads(file.read_text())

        def add(name, value):
            if value is not None:
                table[name][build].append(value)

        def rest(name, seen):
            if not seen:
                return
            add(name + ' rest gap ms', seen['still']['gap']['p50'])
            add(name + ' draws', seen['still']['draws'])
            for kind, size in seen.get('memory', {}).items():
                add(f'{name} {kind} MB', size)

        add('0 first touch ms', visit.get('cold', {}).get('control'))
        add('0 programs', visit.get('cold', {}).get('programs'))
        rest('0 interior', visit.get('rest'))
        for number, leg in enumerate(visit['legs'], 1):
            name = f"{number} {leg['to']}"
            for key in ('handled', 'longest_gap', 'programs'):
                add(f'{name} {key}', leg[key])
            rest(name, leg)
    return {name: {build: spread(values) for build, values in row.items()} for name, row in sorted(table.items())}


if __name__ == '__main__':
    print(json.dumps(visits(sys.argv[1]), indent=1))
