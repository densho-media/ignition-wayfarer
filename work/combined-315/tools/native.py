"""native.py <project> <logs> [--parts=... | --with-... ] [--only=a,b]: the native checks of tools/runtime_export.py, three at a time, with the
combined build's switches."""
import os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(os.environ.get('TREE', Path(__file__).resolve().parents[3]))
source = (ROOT / 'tools/runtime_export.py').read_text()
start = source.index('CHECKS = [')
CHECKS = eval(source[start + 9:source.index('\n]', start) + 2])
project, logs = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
logs.mkdir(parents=True, exist_ok=True)
switches = [a for a in sys.argv[3:] if not a.startswith('--only=')]
only = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None)
SLOWEST_FIRST = ['eva-ops', 'excursion', 'forward', 'borrowed_air', 'dark_bus', 'shared_air']


def run(check):
    args = list(check['args'])
    if any(a.endswith('.tscn') for a in args):
        args += ([] if '--' in args else ['--']) + switches
    home, began, log = tempfile.mkdtemp(prefix='nat_'), time.time(), logs / f"{check['name']}.log"
    with open(log, 'w') as out:
        try:
            code = subprocess.run(['/snap/bin/godot-4', '--headless', '--path', str(project), *args], stdout=out, stderr=subprocess.STDOUT,
                                  timeout=1500, env={**os.environ, 'XDG_DATA_HOME': home, 'XDG_CONFIG_HOME': home}).returncode
        except subprocess.TimeoutExpired:
            code = 'timeout'
    shutil.rmtree(home, ignore_errors=True)
    text = log.read_text(errors='replace')
    errors = [line for line in text.splitlines() if 'ERROR' in line and not any(e in line for e in check.get('expected', ()))]
    marker = check.get('marker')
    passed = code == 0 and not errors and (marker is None or marker in text or marker.replace(':', ': ') in text)
    fails = re.search(r'"fails?":\s*(\[.*?\])', text)
    print(check['name'], 'PASS' if passed else 'FAIL', code, f'{time.time() - began:.0f}s',
          '' if passed else (fails[1][:600] if fails else '') + ' ' + ' | '.join(errors[:4])[:600], flush=True)


CHECKS.sort(key=lambda c: SLOWEST_FIRST.index(c['name']) if c['name'] in SLOWEST_FIRST else 9)
with ThreadPoolExecutor(3) as pool:
    list(pool.map(run, [c for c in CHECKS if not only or c['name'] in only]))
