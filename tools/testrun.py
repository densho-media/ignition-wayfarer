"""Run unit-test modules on every core (BDE, #38): the same tests and the same pass/fail as `python3 -m unittest`, in less wall time.

Most of the suite's time is a few long modules, and every process that touches the spec first validates it (spec.load, about 9 s). So the
parent validates the spec once, then forks workers that inherit that cache and take whole modules from a shared queue, longest first.
`runs/.test-seconds.json` keeps each module's last duration for that ordering; it is only a scheduling hint (missing or stale means file size
order, never a skipped test). Without fork (or with --jobs 1) the modules run in this process, one after another.

    python3 tools/testrun.py                 # every tests/test*.py module, as unittest discover
    python3 tools/testrun.py test_spec ...   # named modules, as `python3 -m unittest test_spec ...` from tests/
"""
import argparse
import io
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
TIMES = 'runs/.test-seconds.json'


def modules(root):
    return sorted(p.stem for p in (root / 'tests').glob('test*.py'))


def order(root, names):
    """Longest first: last recorded seconds, else file size (a proxy), so long modules never start last."""
    try:
        seen = json.loads((root / TIMES).read_text())
    except (OSError, ValueError):
        seen = {}
    size = {n: (root / 'tests' / f'{n}.py').stat().st_size if (root / 'tests' / f'{n}.py').exists() else 0 for n in names}
    return sorted(names, key=lambda n: (n not in seen, -seen.get(n, 0), -size[n], n))


def run_module(name):
    """Run one module (in a worker or here); a module that fails to import counts as an error, as under unittest."""
    t0 = time.monotonic()
    stream = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TextTestRunner(stream=stream, verbosity=0).run(suite)
    return {'module': name, 'ran': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
            'skipped': len(result.skipped), 'expected_failures': len(result.expectedFailures),
            'unexpected_successes': len(result.unexpectedSuccesses), 'ok': result.wasSuccessful(),
            'seconds': round(time.monotonic() - t0, 2), 'report': '' if result.wasSuccessful() else stream.getvalue()}


def prepare(root):
    """Import paths as `unittest discover -s tests` sets them, and the validated spec cached before any fork."""
    for p in (str(root / 'tests'), str(root / 'src/wayfarer')):
        if p not in sys.path:
            sys.path.insert(0, p)
    os.chdir(root / 'tests')
    try:
        import spec
        spec.load(root)
    except Exception:                        # a broken spec fails in the tests that load it, as it does under unittest
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('names', nargs='*', help='test modules (default: every tests/test*.py, as unittest discover)')
    ap.add_argument('--jobs', type=int, default=0, help='worker processes (default: the usable cores)')
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--json', type=Path, help='also write the per-module results here')
    a = ap.parse_args(argv)
    root = a.root.resolve()
    names = order(root, a.names or modules(root))
    cores = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count() or 1
    jobs = max(1, min(a.jobs or cores, len(names) or 1))
    t0 = time.monotonic()
    prepare(root)
    if jobs > 1 and 'fork' in multiprocessing.get_all_start_methods():
        with multiprocessing.get_context('fork').Pool(jobs) as pool:
            results = list(pool.imap_unordered(run_module, names, chunksize=1))
    else:
        jobs = 1
        results = [run_module(n) for n in names]
    wall = time.monotonic() - t0
    for r in sorted(results, key=lambda r: r['module']):
        if r['report']:
            sys.stderr.write(f'\n===== {r["module"]} =====\n{r["report"]}')
    total = {k: sum(r[k] for r in results) for k in ('ran', 'failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes')}
    ok = all(r['ok'] for r in results)
    sys.stderr.write(f'\nRan {total["ran"]} tests in {wall:.1f}s ({len(names)} modules, {jobs} workers, '
                     f'{sum(r["seconds"] for r in results):.1f} module-seconds)\n\n'
                     + ('OK' if ok else 'FAILED') + f' (failures={total["failures"]}, errors={total["errors"]}, skipped={total["skipped"]})\n')
    try:                                     # scheduling hint only; runs/ is disposable
        path = root / TIMES
        seen = json.loads(path.read_text()) if path.exists() else {}
        seen.update({r['module']: r['seconds'] for r in results})
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(seen, indent=0, sort_keys=True) + '\n')
    except (OSError, ValueError):
        pass
    if a.json:
        a.json.write_text(json.dumps({'ok': ok, 'wall_seconds': round(wall, 1), 'jobs': jobs, **total, 'modules': results}, indent=1) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
