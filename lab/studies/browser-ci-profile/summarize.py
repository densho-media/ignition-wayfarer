"""B4a (#125): collect the local experiment profiles and project the fewer-pixels schedule onto the CI medians.

    python3 lab/studies/browser-ci-profile/summarize.py <experiment dir> [--out lab/studies/browser-ci-profile/results/local.json]

<experiment dir> holds one folder per run of experiment.py (<tag><part>-<variant>/profile.json). The projection keeps a part's fixed
time (sleeps, the fixed 30 s negative key hold, the 8 s frame-rate sample, the 6 s render-budget window) as it is and scales the rest of
the CI median by the local ratio variant / baseline of that rest. It is a PROJECTION from a faster machine, not a CI measurement.
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).parent
FIXED_WINDOWS_S = {'main-play': 30.0 + 8.0, 'main-viewer': 6.0 + 7.4, 'walk': 0.0, 'equivalence': 0.0}
VARIANT_OF = {'walk': 'pixels-1x', 'main-play': 'pixels-half', 'main-viewer': 'pixels-half'}


def fixed_s(profile):
    return profile['time_by_kind_s'].get('sleep', 0.0) + FIXED_WINDOWS_S[profile['part']]


def load(folder):
    return {p.parent.name: json.loads(p.read_text()) for p in sorted(folder.glob('*/profile.json'))}


def project(profiles, ci):
    rows = {}
    for part, variant in VARIANT_OF.items():
        baselines = [p for name, p in profiles.items() if name in (f'{part}-baseline', f'r2-{part}-baseline') and p['result'] == 'PASS']
        candidate = profiles.get(f'{part}-{variant}')
        if not baselines or not candidate:
            continue
        local_base = sum(p['seconds'] for p in baselines) / len(baselines)
        fixed = fixed_s(baselines[0])
        ratio = (candidate['seconds'] - fixed) / (local_base - fixed)
        ci_checks = ci['parts'][f'site/{part}']['checks_s']['median_s']
        rows[part] = {'variant': variant, 'local_baseline_s': round(local_base, 1), 'local_runs': len(baselines),
                      'local_variant_s': candidate['seconds'], 'fixed_s': round(fixed, 1), 'frame_bound_ratio': round(ratio, 3),
                      'ci_checks_median_s': ci_checks, 'ci_projected_s': round(fixed + (ci_checks - fixed) * ratio),
                      'class': 'PROJECTION (local EMU+SW ratio applied to CI medians)'}
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('runs', type=Path)
    parser.add_argument('--ci', type=Path, default=HERE / 'results' / 'ci_profile.json')
    parser.add_argument('--out', type=Path, default=HERE / 'results' / 'local.json')
    args = parser.parse_args()
    profiles = load(args.runs)
    ci = json.loads(args.ci.read_text())
    runs = {name: {k: p[k] for k in ('part', 'variant', 'result', 'seconds', 'passed', 'checks_total', 'failed', 'time_by_kind_s')}
            | {'raf': (p['metrics'].get('play') or {}).get('raf')} for name, p in profiles.items()}
    result = {'class': 'LOCAL EMU+SW: Claude cloud container, 4 vCPU Intel Xeon 2.3 GHz, Google Chrome for Testing 158.0.8127.88 '
                       '(the CI runners run Google Chrome 158.0.8127.88), SwiftShader',
              'runs': runs, 'projection': project(profiles, ci),
              'checks': {name: p['checks'] for name, p in profiles.items()}}
    args.out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps({'runs': {n: (r['result'], r['seconds']) for n, r in runs.items()}, 'projection': result['projection']}, indent=1))


if __name__ == '__main__':
    main()
