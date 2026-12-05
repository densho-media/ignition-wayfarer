"""Historical-vs-new geometry comparison (owner brief 2026-12-02 section 12): the pre-WSI production baseline fingerprint against a
WSI-1.0 candidate fingerprint, every difference classified.

    python3 work/wayfarer-systems-integration/wsi/compare_baseline.py <new_fingerprint.json> [out.json]

Classes: SHIFT_X (the same local geometry moved only along X; the frame and station changes), MOVED (same local geometry, other
placement change), RESHAPED (local geometry changed), ADDED, REMOVED. Each class is broken down by file and name prefix.
"""
import collections
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOCAL = ('min', 'max', 'centroid', 'faces', 'vertices', 'type', 'kind')


def close(a, b, tol=1e-4):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, abs_tol=tol)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    return a == b


def prefix(o):
    p = o.split('_')
    return '_'.join(p[:2]) if p[0] in ('Arch', 'IF', 'Ext', 'Crew', 'Fuel', 'Radiator') and len(p) > 1 else p[0]


def baked_dx(b, a):
    """X shift of a mesh built in ship coordinates: same topology and the same box and centroid but for one common X offset."""
    if b.get('faces') != a.get('faces') or b.get('vertices') != a.get('vertices') or not all(b.get(k) for k in ('min', 'max', 'centroid')):
        return None
    dx = a['min'][0]-b['min'][0]
    ok = all(close(a[k][0]-b[k][0], dx, 1e-3) and close(a[k][1:], b[k][1:], 1e-3) for k in ('min', 'max', 'centroid'))
    return dx if ok and close(b.get('matrix_world'), a.get('matrix_world')) else None


def classify(b, a):
    if not all(close(b.get(k), a.get(k)) for k in LOCAL):
        dx = baked_dx(b, a)
        return ('SHIFT_X', round(dx, 3)) if dx is not None else ('RESHAPED', None)
    mb, ma = b.get('matrix_world'), a.get('matrix_world')
    if mb and ma and all(close(mb[i][j], ma[i][j]) for i in range(4) for j in range(4) if (i, j) != (0, 3)):
        dx = ma[0][3]-mb[0][3]
        return ('SHIFT_X', round(dx, 3)) if abs(dx) > 1e-4 else ('SAME_PLACEMENT', 0.0)
    return 'MOVED', None


def main(new, out=None, base='references/baseline_fuel_propellant_v1_1_rr'):
    baseline = ROOT/base/'geometry_fingerprint.json'      # the pre-WSI production baseline
    before, after = json.loads(baseline.read_text()), json.loads(Path(new).read_text())
    rows = collections.defaultdict(collections.Counter); shifts = collections.Counter(); props = collections.Counter()
    for f in sorted(set(before) | set(after)):
        b, a = before.get(f, {}).get('objects', {}), after.get(f, {}).get('objects', {})
        for o in sorted(set(b) | set(a)):
            if o not in a:
                rows['REMOVED'][(f, prefix(o))] += 1; continue
            if o not in b:
                rows['ADDED'][(f, prefix(o))] += 1; continue
            if close(b[o], a[o], 1e-6) if isinstance(b[o], list) else all(close(b[o].get(k), a[o].get(k), 1e-6) for k in set(b[o]) | set(a[o])):
                continue
            c, dx = classify(b[o], a[o])
            if c == 'SAME_PLACEMENT':
                c = 'PROPERTIES'
                for k in set(b[o]) | set(a[o]):
                    if not close(b[o].get(k), a[o].get(k), 1e-6):
                        props[k] += 1
            rows[c][(f, prefix(o))] += 1
            if dx is not None:
                shifts[dx] += 1
    R = {'baseline': str(baseline.relative_to(ROOT)), 'candidate': str(new),
         'totals': {c: sum(v.values()) for c, v in rows.items()},
         'shift_x_m': {str(k): v for k, v in shifts.most_common(12)}, 'property_only_keys': dict(props),
         'classes': {c: [dict(file=f, prefix=p, count=n) for (f, p), n in sorted(v.items(), key=lambda x: -x[1])] for c, v in rows.items()}}
    text = json.dumps(R, indent=1)
    if out:
        Path(out).write_text(text+'\n')
    print(json.dumps({k: R[k] for k in ('totals', 'shift_x_m', 'property_only_keys')}, indent=1))
    return R


if __name__ == '__main__':
    main(*sys.argv[1:4])
