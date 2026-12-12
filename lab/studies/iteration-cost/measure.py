"""WF-2 (#86): local feedback timings for four representative edits. Standard library only. A study, not part of the build.

    python3 lab/studies/iteration-cost/measure.py [--repeat 3] [--out runs/iteration-cost/local.json]

Changes no tracked file: each scenario passes its edited path to `workflow.py checks` instead of editing it, runs the selected
unit tests, and times its own feedback command (a lab study runs in a scratch copy, the WOS preview writes under runs/). The first
sample of each scenario is cold (every __pycache__ under src/, tools/, tests/ and the study removed first), the rest are warm.
Blender, Godot and the browser check are not run here: their timings come from CI job logs (ci.py), because rebuilding production
assets only to time them is out of scope.
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STUDY = 'lab/studies/dust-impacts'

SCENARIOS = {
    'formula': {'edit': 'src/wayfarer/heat_rejection.py', 'note': 'a pure formula module with importers'},
    'shared_formula': {'edit': 'src/wayfarer/spec.py', 'note': 'the spec loader every module reads'},
    'study': {'edit': f'{STUDY}/model.py', 'note': 'an isolated lab study (dust impacts): its own tests and model run'},
    'component': {'edit': 'src/wayfarer/components/drive.py', 'note': 'a Blender generator; the build itself needs Blender (CI)'},
    'web': {'edit': 'web/wos.js', 'note': 'the shell script of every page; WOS preview build without Blender'},
}


def clear_pycache(paths):
    for base in paths:
        for d in (ROOT / base).rglob('__pycache__'):
            shutil.rmtree(d, ignore_errors=True)


def timed(cmd, cwd=ROOT):
    t = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return round(time.perf_counter() - t, 2), p


def selection(path):
    s, p = timed([sys.executable, 'tools/workflow.py', 'checks', path])
    sel = json.loads(p.stdout)
    return s, sel


def run_tests(names):
    if not names:
        return 0.0, 'none selected'
    s, p = timed([sys.executable, 'tools/testrun.py', *names])   # what `checks --run` and the quick pipeline use
    tail = (p.stderr.strip().splitlines() or ['?'])[-3:]
    return s, ' '.join(tail)


def feedback(name, scratch):
    """The scenario's own feedback command beyond the unit tests, or None."""
    if name == 'study':
        dst = Path(scratch) / 'dust-impacts'
        if not dst.exists():
            shutil.copytree(ROOT / STUDY, dst)
        t1, p1 = timed([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'], cwd=dst)
        t2, p2 = timed([sys.executable, 'model.py'], cwd=dst)
        return {'study_tests_s': t1, 'study_model_s': t2, 'ok': p1.returncode == 0 and p2.returncode == 0}
    if name == 'web':
        t, p = timed([sys.executable, 'tools/wos.py', '--out', 'runs/iteration-cost/wos-preview'])
        return {'wos_preview_s': t, 'ok': p.returncode == 0}
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repeat', type=int, default=3)
    ap.add_argument('--out', default='runs/iteration-cost/local.json')
    ap.add_argument('--only', nargs='*')
    a = ap.parse_args()
    rev = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    out = {'revision': rev, 'machine': {'python': platform.python_version(), 'cpus': os.cpu_count(), 'platform': platform.platform()},
           'evidence_class': 'measured in the Claude cloud container (4 vCPU); relative to CI runners, not a workstation number',
           'scenarios': {}}
    if not a.only or 'full_suite' in a.only:
        clear_pycache(['src', 'tools', 'tests'])
        t1, p1 = timed([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'])   # what the CI Unit tests job runs
        t2, p2 = timed([sys.executable, 'tools/testrun.py'])                             # every core, spec validated once
        out['full_suite'] = {'serial_unittest_s': t1, 'serial_ok': p1.returncode == 0, 'testrun_parallel_s': t2, 'parallel_ok': p2.returncode == 0}
        print('full suite', t1, t2, file=sys.stderr)
    with tempfile.TemporaryDirectory() as scratch:
        for name, sc in SCENARIOS.items():
            if a.only and name not in a.only:
                continue
            samples = []
            for i in range(a.repeat):
                if i == 0:
                    clear_pycache(['src', 'tools', 'tests', STUDY])
                    shutil.rmtree(Path(scratch) / 'dust-impacts', ignore_errors=True)
                sel_s, sel = selection(sc['edit'])
                test_s, test_tail = run_tests(sel['tests'])
                fb = feedback(name, scratch)
                total = sel_s + test_s + sum(v for k, v in (fb or {}).items() if k.endswith('_s'))
                samples.append({'kind': 'cold' if i == 0 else 'warm', 'select_s': sel_s, 'tests_s': test_s, 'tests_result': test_tail,
                                'feedback': fb, 'total_s': round(total, 2)})
                print(name, samples[-1]['kind'], round(total, 1), 's', file=sys.stderr)
            out['scenarios'][name] = {**sc, 'tests_selected': len(sel['tests']), 'tests_total': sel['tests_total'],
                                      'widened_by': sel['widened_by'], 'build_target': sel['build_target'],
                                      'inspect_groups': sel['inspect_groups'], 'samples': samples}
    p = ROOT / a.out
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
