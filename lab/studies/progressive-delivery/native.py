"""#116: run the production walk's native Godot checks (the six web_play.build runs before every web export) on the split build: the
core pack as the main pack, the other packs mounted from a directory by WfPacks. Lab code.

    python3 lab/studies/progressive-delivery/native.py <split.py out dir> [--packs-dir <dir>]

A run with an empty --packs-dir is the control: it shows the checks fail when the packs are not mounted."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
import web_play  # noqa: E402

CHECKS = {
    'walk': (web_play.WALK_CHECK, web_play.walk_result),
    'locomotion': (web_play.LOCO_CHECK, web_play.loco_result),
    'worker': (web_play.WORKER_CHECK, web_play.worker_result),
    'inspection': (web_play.INSPECTION_CHECK, web_play.inspection_result),
    'flight': (web_play.FLIGHT_CHECK, web_play.flight_result),
    'eva_ops': (['--fixed-fps', '60', *web_play.EVA_CHECK], web_play.eva_result),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--packs-dir', type=Path)
    ap.add_argument('--only', nargs='*')
    a = ap.parse_args()
    split = json.loads((a.out / 'split.json').read_text())
    core = a.out / 'site/play' / split['core']['file']
    packs = (a.packs_dir or a.out / 'site/play/packs').resolve()
    logs = a.out / 'native' / packs.name
    logs.mkdir(parents=True, exist_ok=True)
    editor = web_play.toolchain(False)['editor']
    results = {}
    for name, (args, parse) in CHECKS.items():
        if a.only and name not in a.only:
            continue
        log = logs / f'{name}.log'
        t0 = time.monotonic()
        with open(log, 'w') as f:
            subprocess.run([str(editor), '--headless', '--main-pack', str(core), *args, f'--packs-dir={packs}'], stdout=f,
                           stderr=subprocess.STDOUT, timeout=1800)
        text = log.read_text(errors='replace')
        results[name] = {'result': parse(log).get('result'), 'seconds': round(time.monotonic() - t0, 1),
                         'warnings_or_errors': sum(1 for l in text.splitlines() if l.startswith(('WARNING', 'ERROR', 'SCRIPT ERROR'))),
                         'packs_mounted': sum(1 for l in text.splitlines() if l.startswith('WF_PACKS') and '"ok":true' in l)}
        print(name, results[name], flush=True)
    (logs / 'native.json').write_text(json.dumps({'core': split['core']['file'], 'packs_dir': str(packs), 'checks': results}, indent=1))


if __name__ == '__main__':
    main()
