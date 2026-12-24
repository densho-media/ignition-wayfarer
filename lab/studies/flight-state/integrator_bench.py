"""Issue #185: run integrator_bench.gd on the working tree's flight model against the one before #185. Needs Godot (tools/cloud_toolchain.sh).

    python3 lab/studies/flight-state/integrator_bench.py      # about 30 s, writes results/integrator_bench.json

Times are SW evidence (one headless container CPU): compare them with each other only.
"""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GODOT = '/snap/bin/godot-4'
MODEL = 'godot/scripts/flight/flight_model.gd'
BEFORE_COMMIT = '7e61177'
MARK = 'WF_INTEGRATOR_BENCH '


def main():
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        (project / 'generated').mkdir()
        (project / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="integrator_bench"\n')
        shutil.copy(ROOT / 'data/simulations/wf_flight_v1.json', project / 'generated')
        shutil.copy(ROOT / MODEL, project / 'now.gd')
        shutil.copy(HERE / 'integrator_bench.gd', project / 'bench.gd')
        before = subprocess.run(['git', 'show', f'{BEFORE_COMMIT}:{MODEL}'], cwd=ROOT, check=True, capture_output=True, text=True).stdout
        (project / 'before.gd').write_text(before.replace('WfFlightModel', 'BeforeFlightModel'))
        godot = [GODOT, '--headless', '--path', str(project)]
        subprocess.run([*godot, '--import'], check=True, capture_output=True, timeout=120)
        for script in ('now.gd', 'before.gd', 'bench.gd'):
            parsed = subprocess.run([*godot, '--check-only', '-s', script], capture_output=True, text=True, timeout=60)
            if 'ERROR' in parsed.stdout + parsed.stderr:
                raise SystemExit(parsed.stdout + parsed.stderr)
        run = subprocess.run([*godot, '-s', 'bench.gd'], capture_output=True, text=True, timeout=150)
    line = next((x for x in run.stdout.splitlines() if x.startswith(MARK)), None)
    if line is None or 'ERROR' in run.stdout + run.stderr:
        raise SystemExit(run.stdout + run.stderr)
    result = dict(issue='#185', evidence='SW: headless container CPU, relative only', before_commit=BEFORE_COMMIT, **json.loads(line[len(MARK):]))
    (HERE / 'results' / 'integrator_bench.json').write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
