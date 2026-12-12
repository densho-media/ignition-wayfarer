"""WF-2 (#86): CI timings from the GitHub Actions API for the Web explorer workflow. Read-only (`gh api` GETs); starts no run.

    python3 lab/studies/iteration-cost/ci.py [--runs 40] [--out lab/studies/iteration-cost/results/ci.json]

Takes the newest completed runs that ended in success or failure, reads every job and step, and separates queue (job created to
started), build, export, browser and deployment time. Also counts cancelled runs in the newest 200 and the runner minutes they used.
The vehicle/characters/export split inside the Build and export job comes from the JSON the job prints (pipeline.json, characters.json,
web.json), read from one job log per --logs run.
"""
import argparse
import json
import re
import statistics as st
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path

REPO = 'densho-media/ignition-wayfarer'
WORKFLOW = 'web-explorer.yml'


def gh(path, raw=False):
    out = subprocess.run(['gh', 'api', path], capture_output=True, text=True, check=True).stdout
    return out if raw else json.loads(out)


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00')) if s else None


def secs(a, b):
    return (ts(b) - ts(a)).total_seconds() if a and b else None


def summary(values):
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    return {'n': len(v), 'median_s': round(st.median(v)), 'p90_s': round(v[int(0.9 * (len(v) - 1))]), 'min_s': round(v[0]), 'max_s': round(v[-1])}


def build_log_split(job_id):
    """Sub-step seconds from the JSON the Build and export job prints."""
    log = gh(f'repos/{REPO}/actions/jobs/{job_id}/logs', raw=True)
    grab = lambda pat: [float(x) for x in re.findall(pat, log)]
    out = {}
    m = re.search(r'"steps": "spec:PASS\(([\d.]+)s\) build:PASS\(([\d.]+)s\) fingerprint:PASS\(([\d.]+)s\)"', log)
    if m:
        out['vehicle_spec_s'], out['vehicle_build_s'], out['vehicle_fingerprint_s'] = map(float, m.groups())
    m = re.search(r'"seconds": (\{"build": [^}]+\})', log)
    if m:
        out['characters_s'] = json.loads(m.group(1))
    for key in ('PIPELINE_SECONDS', 'CHARACTER_SECONDS', 'WEB_SECONDS'):
        v = grab(rf'{key}: (\d+)')
        if v:
            out[key.lower()] = v[0]
    v = grab(r'"export_seconds": ([\d.]+)')
    if v:
        out['web_viewer_export_s'] = v[0]
    m = re.search(r'"step_seconds": (\{[^}]+\})', log)
    if m:
        out['play_steps_s'] = json.loads(m.group(1))
    m = re.search(r'"native_reference": \{.*?"seconds": ([\d.]+)', log, re.S)
    if m:
        out['native_walk_check_s'] = float(m.group(1))
    m = re.search(r'"eva_ops": \{[^}]*"seconds": ([\d.]+)', log)
    if m:
        out['native_eva_ops_check_s'] = float(m.group(1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', type=int, default=40)
    ap.add_argument('--logs', type=int, default=3, help='build-job logs to read for the sub-step split')
    ap.add_argument('--out', default='lab/studies/iteration-cost/results/ci.json')
    a = ap.parse_args()
    runs = []
    for page in (1, 2):
        runs += gh(f'repos/{REPO}/actions/workflows/{WORKFLOW}/runs?per_page=100&page={page}')['workflow_runs']
    done = [r for r in runs if r['status'] == 'completed' and r['conclusion'] in ('success', 'failure')][:a.runs]
    jobs, per_run, splits = defaultdict(list), [], []
    for r in done:
        js = gh(f"repos/{REPO}/actions/runs/{r['id']}/jobs?per_page=100")['jobs']
        main = r['head_branch'] == 'main'
        for j in js:
            if j['conclusion'] != 'success' or not j['started_at']:
                continue
            steps = {s['name']: secs(s['started_at'], s['completed_at']) for s in j['steps'] if s.get('started_at')}
            jobs[('main' if main else 'branch', j['name'])].append({'queue': secs(j['created_at'], j['started_at']),
                                                                    'dur': secs(j['started_at'], j['completed_at']), 'steps': steps})
        if r['conclusion'] == 'success' and all(j['conclusion'] in ('success', 'skipped') for j in js):
            t0 = min(j['created_at'] for j in js)
            end = lambda pre: next((j['completed_at'] for j in js if j['name'].startswith(pre) and j['conclusion'] == 'success'), None)
            per_run.append({'run': r['id'], 'main': main, 'wall_s': secs(t0, max(j['completed_at'] for j in js)),
                            'runner_min': round(sum(secs(j['started_at'], j['completed_at']) or 0 for j in js) / 60, 1),
                            'to_build_s': secs(t0, end('Build and export')), 'to_site_s': secs(t0, end('Record the browser check')),
                            'to_live_s': secs(t0, end('Verify the live site'))})
            if len(splits) < a.logs:
                bj = next(j for j in js if j['name'] == 'Build and export')
                splits.append({'run': r['id'], **build_log_split(bj['id'])})
    cancelled = [r for r in runs if r['conclusion'] == 'cancelled']
    waste = {'main': 0.0, 'branch': 0.0}
    for r in cancelled:
        js = gh(f"repos/{REPO}/actions/runs/{r['id']}/jobs?per_page=100")['jobs']
        waste['main' if r['head_branch'] == 'main' else 'branch'] += sum(secs(j['started_at'], j['completed_at']) or 0 for j in js) / 60
    out = {
        'workflow': WORKFLOW, 'runs_read': len(done), 'first_run': done[-1]['run_started_at'], 'last_run': done[0]['run_started_at'],
        'runner': 'GitHub-hosted ubuntu-24.04 (4 vCPU, public repository); software WebGL in the browser checks',
        'jobs': {f'{k[0]} | {k[1]}': {'duration': summary([x['dur'] for x in v]), 'queue': summary([x['queue'] for x in v]),
                                      'steps': {n: summary([x['steps'].get(n) for x in v]) for n in v[0]['steps']
                                                if (summary([x['steps'].get(n) for x in v]) or {}).get('median_s', 0) >= 3}}
                 for k, v in sorted(jobs.items())},
        'per_run': {kind: {f: summary([p[f] for p in per_run if p['main'] == (kind == 'main')])
                           for f in ('wall_s', 'to_build_s', 'to_site_s', 'to_live_s')} |
                    {'runner_min_median': st.median([p['runner_min'] for p in per_run if p['main'] == (kind == 'main')] or [0])}
                    for kind in ('branch', 'main')},
        'build_split': splits,
        'cancelled': {'of_newest_runs': len(runs), 'count': len(cancelled), 'main': sum(r['head_branch'] == 'main' for r in cancelled),
                      'runner_min': {k: round(v) for k, v in waste.items()}, 'since': runs[-1]['run_started_at']},
    }
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in ('runs_read', 'per_run', 'build_split', 'cancelled')}, indent=1))


if __name__ == '__main__':
    main()
