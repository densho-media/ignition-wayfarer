"""B4a (#125): per-check profile of the browser parts of the Web explorer workflow. Read-only (`gh api` GETs); starts no run.

    python3 lab/studies/browser-ci-profile/ci_profile.py [--since 2026-12-12T16:00:00Z] [--cache <dir>] \
        [--out lab/studies/browser-ci-profile/results/ci_profile.json]

Every check line that tools/web_check.py prints (`PASS name ...`) carries the runner's timestamp, so the time a check costs is the gap
since the previous check line of the same job (the first check counts from the start of the check step). Runs whose head commit changed
the check list are kept apart by part and check name, never merged into one number.
"""
import argparse
import json
import re
import statistics
import subprocess
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

REPO = 'densho-media/ignition-wayfarer'
WORKFLOW = 'web-explorer.yml'
BROWSER_JOB = re.compile(r'^(Live browser check|Browser check) \((?P<part>[\w-]+)\)$')
CHECK_STEP = re.compile(r'##\[group\]Run python3 tools/web_check\.py')
CHECK_LINE = re.compile(r'^(?P<ts>\S+Z) (?P<verdict>PASS|FAIL) (?P<text>.*)$')
TOTAL_LINE = re.compile(r'^\d+/\d+ checks')
DETAIL_START = re.compile(r' \{.*$')
STATS_ROUNDING = 1


def gh(path, raw=False):
    out = subprocess.run(['gh', 'api', path], capture_output=True, text=True, check=True).stdout
    return out if raw else json.loads(out)


def stamp(text):
    return datetime.fromisoformat(text[:26].rstrip('Z') + '+00:00') if text else None


def seconds_between(start, end):
    return (stamp(end) - stamp(start)).total_seconds()


def summary(values):
    ordered = sorted(values)
    if not ordered:
        return None
    return {'n': len(ordered), 'median_s': round(statistics.median(ordered), STATS_ROUNDING),
            'p90_s': round(ordered[int(0.9 * (len(ordered) - 1))], STATS_ROUNDING),
            'min_s': round(ordered[0], STATS_ROUNDING), 'max_s': round(ordered[-1], STATS_ROUNDING)}


def check_name(text):
    return DETAIL_START.sub('', text).strip()


def check_durations(log):
    """[(check name, verdict, seconds)] for one browser job log, plus the check step's own start and end stamps."""
    checks, previous, step_start, step_end = [], None, None, None
    for raw in log.splitlines():
        stamp_text, _, rest = raw.partition(' ')
        if CHECK_STEP.search(rest):
            step_start = previous = stamp_text
            continue
        line = CHECK_LINE.match(raw)
        if not line or previous is None:
            continue
        if TOTAL_LINE.match(line['text']):
            step_end = line['ts']
            break
        checks.append((check_name(line['text']), line['verdict'], seconds_between(previous, line['ts'])))
        previous = line['ts']
    return checks, step_start, step_end


def cached_log(job_id, cache):
    path = cache / f'{job_id}.log'
    if not path.exists():
        path.write_text(gh(f'repos/{REPO}/actions/jobs/{job_id}/logs', raw=True))
    return path.read_text()


def runs_since(since):
    runs, page = [], 1
    while True:
        batch = gh(f'repos/{REPO}/actions/workflows/{WORKFLOW}/runs?per_page=100&page={page}')['workflow_runs']
        fresh = [r for r in batch if r['created_at'] >= since]
        runs += fresh
        if len(fresh) < len(batch) or not batch:
            return runs
        page += 1


def critical_path(jobs):
    by_name = {j['name']: j for j in jobs}
    build = by_name.get('Build and export')
    parts = [j for j in jobs if j['name'].startswith('Browser check (') and BROWSER_JOB.match(j['name']) and j['completed_at']]
    record = by_name.get('Record the browser check, package the site')
    if not (build and build['completed_at'] and parts):
        return None
    slowest = max(parts, key=lambda j: j['completed_at'])
    return {'build_s': seconds_between(build['started_at'], build['completed_at']),
            'gap_build_to_parts_s': seconds_between(build['completed_at'], min(p['started_at'] for p in parts)),
            'slowest_part': BROWSER_JOB.match(slowest['name'])['part'],
            'parts_wall_s': seconds_between(min(p['started_at'] for p in parts), slowest['completed_at']),
            'record_s': seconds_between(record['started_at'], record['completed_at']) if record and record['completed_at'] else None}


def critical_summary(samples):
    first = [c for c in samples if c['attempt'] == 1]
    return {'first_attempts': len(first), 'build_s': summary([c['build_s'] for c in first]),
            'parts_wall_s': summary([c['parts_wall_s'] for c in first]), 'record_s': summary([c['record_s'] for c in first if c['record_s']]),
            'slowest_part_counts': dict(Counter(c['slowest_part'] for c in first)), 'samples': samples}


def profile(since, cache):
    cache.mkdir(parents=True, exist_ok=True)
    runs = [r for r in runs_since(since) if r['conclusion'] in ('success', 'failure')]
    per_check = defaultdict(list)
    per_part = defaultdict(lambda: defaultdict(list))
    critical, samples = [], []
    for run in runs:
        jobs = gh(f'repos/{REPO}/actions/runs/{run["id"]}/attempts/{run["run_attempt"]}/jobs?per_page=100')['jobs']
        path = critical_path(jobs)
        if path:
            critical.append({'run': run['id'], 'attempt': run['run_attempt'], 'branch_kind': 'main' if run['head_branch'] == 'main' else 'branch', **path})
        for job in jobs:
            match = BROWSER_JOB.match(job['name'])
            if not match or job['conclusion'] not in ('success', 'failure'):
                continue
            stage = 'live' if job['name'].startswith('Live') else 'site'
            part = match['part']
            checks, step_start, step_end = check_durations(cached_log(job['id'], cache))
            job_s = seconds_between(job['started_at'], job['completed_at'])
            setup_s = seconds_between(job['started_at'], step_start) if step_start else None
            check_s = seconds_between(step_start, step_end) if step_start and step_end else None
            per_part[(stage, part)]['job_s'].append(job_s)
            if setup_s is not None:
                per_part[(stage, part)]['setup_s'].append(setup_s)
            if check_s is not None:
                per_part[(stage, part)]['checks_s'].append(check_s)
            for name, verdict, seconds in checks:
                per_check[(stage, part, name)].append(seconds)
            samples.append({'run': run['id'], 'sha': run['head_sha'][:7], 'branch': run['head_branch'], 'stage': stage, 'part': part,
                            'conclusion': job['conclusion'], 'job_s': job_s, 'setup_s': setup_s, 'checks_s': check_s, 'checks': len(checks)})
    parts = {f'{stage}/{part}': {k: summary(v) for k, v in values.items()} for (stage, part), values in sorted(per_part.items())}
    checks = sorted(({'stage': stage, 'part': part, 'check': name, **summary(values)}
                     for (stage, part, name), values in per_check.items()), key=lambda c: -c['median_s'])
    return {'since': since, 'runs': len(runs), 'repo': REPO, 'workflow': WORKFLOW, 'parts': parts,
            'critical_path': critical_summary(critical),
            'checks': checks, 'jobs': samples}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--since', default='2026-12-12T16:00:00Z')
    parser.add_argument('--cache', type=Path, default=Path('/tmp/browser-ci-profile-logs'))
    parser.add_argument('--out', type=Path, default=Path(__file__).parent / 'results' / 'ci_profile.json')
    args = parser.parse_args()
    result = profile(args.since, args.cache)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps({'runs': result['runs'], 'jobs': len(result['jobs']), 'parts': result['parts'],
                      **{k: v for k, v in result['critical_path'].items() if k != 'samples'}}, indent=1))


if __name__ == '__main__':
    main()
