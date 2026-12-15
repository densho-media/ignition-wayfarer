"""#116: compare the production pack's files with the union of the split packs (path and MD5). Lab code.

    python3 identity.py <production .pck> <split.py out dir>
Prints which files are identical, which differ, which are missing or extra, and which pack holds each heavy resource."""
import json
import sys
from pathlib import Path

import pck


def compare(production, out):
    prod = pck.entries(production)['files']
    contents = json.loads((Path(out) / 'contents.json').read_text())
    where = {}
    for pack, files in contents.items():
        for name, f in files.items():
            where.setdefault(name, []).append((pack, f['md5'], f['size']))
    same, differs, missing = [], [], []
    for name, f in prod.items():
        held = where.get(name)
        if not held:
            missing.append(name)
        elif all(md5 == f['md5'] for _, md5, _ in held):
            same.append(name)
        else:
            differs.append({'file': name, 'packs': [p for p, md5, _ in held if md5 != f['md5']]})
    extra = sorted(n for n in where if n not in prod)
    duplicated = sorted(n for n, held in where.items() if len(held) > 1 and n in prod and max(s for *_, s in held) > 100_000)
    heavy = {n: [p for p, *_ in where[n]] for n, f in prod.items() if f['size'] > 500_000}
    return {'production_files': len(prod), 'identical': len(same), 'identical_bytes': sum(prod[n]['size'] for n in same),
            'production_bytes': sum(f['size'] for f in prod.values()), 'differs': differs, 'missing': missing, 'extra': extra,
            'duplicated_large': duplicated, 'heavy_in': heavy}


if __name__ == '__main__':
    print(json.dumps(compare(sys.argv[1], sys.argv[2]), indent=1))
