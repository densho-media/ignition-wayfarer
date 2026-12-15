"""B4a (#125): run one browser part of tools/web_check.py with a time profile and an optional schedule variant, in this process only.

    python3 lab/studies/browser-ci-profile/experiment.py <site> --part walk --variant baseline --out <dir> [--chrome <binary>]

tools/web_check.py is imported unchanged; the variant patches the imported module in memory, so the production check, its gates and the
workflow stay as they are. Every Page.wait, Page.frames, Page.screenshot, fixed time.sleep and DevTools input event is timed and written
with the check lines to <out>/profile.json, so each check's wall time splits into what it waited on.

Variants
  baseline       the CI schedule as it is
  pixels-1x      the emulated phones render at device pixel ratio 1 instead of 3 (or 2); the CSS viewport, touch points, layout and
                 real-time pacing stay the same, only the rendered pixel count falls
  pixels-half    as pixels-1x, and the desktop window renders at device pixel ratio 0.5 (1280 x 800 CSS px drawn at 640 x 400)
"""
import argparse
import builtins
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
import web_check  # noqa: E402

VARIANTS = ('baseline', 'pixels-1x', 'pixels-half')
INPUT_METHODS = ('Input.dispatchMouseEvent', 'Input.dispatchTouchEvent', 'Input.dispatchKeyEvent')
FIXED_SLEEP_MIN_S = 1.0


class Recorder:
    """Outermost timed calls per thread: a Page.wait that sleeps inside counts as one wait, not as waits plus sleeps."""

    def __init__(self):
        self.t0 = time.monotonic()
        self.events, self.lines = [], []
        self.local = threading.local()
        self.lock = threading.Lock()

    def timed(self, kind, call, *args, **kwargs):
        if getattr(self.local, 'depth', 0):
            return call(*args, **kwargs)
        self.local.depth = 1
        start = time.monotonic()
        result = None
        try:
            result = call(*args, **kwargs)
            return result
        finally:
            self.local.depth = 0
            end = time.monotonic()
            outcome = {'met': bool(result)} if kind == 'wait' else {}
            with self.lock:
                self.events.append({'kind': kind, 'start_s': round(start - self.t0, 3), 'seconds': round(end - start, 3), **outcome})

    def line(self, text):
        with self.lock:
            self.lines.append({'t_s': round(time.monotonic() - self.t0, 3), 'text': text})


def install(recorder, variant):
    page = web_check.Page
    real_sleep, real_print = time.sleep, builtins.print
    real_wait, real_frames, real_shot, real_send = page.wait, page.frames, page.screenshot, page.send

    def wait(self, expression, timeout):
        return recorder.timed('wait', real_wait, self, expression, timeout)

    def frames(self, n=2):
        return recorder.timed('frames', real_frames, self, n)

    def screenshot(self, path, timeout=240):
        return recorder.timed('screenshot', real_shot, self, path, timeout)

    def send(self, method, params=None, timeout=60):
        if variant in ('pixels-1x', 'pixels-half') and method == 'Emulation.setDeviceMetricsOverride' and params.get('mobile'):
            params = {**params, 'deviceScaleFactor': 1}
        if method in INPUT_METHODS:
            return recorder.timed('input', real_send, self, method, params, timeout)
        return real_send(self, method, params, timeout)

    def sleep(seconds):
        if getattr(recorder.local, 'depth', 0) or seconds < FIXED_SLEEP_MIN_S:
            return real_sleep(seconds)
        return recorder.timed('sleep', real_sleep, seconds)

    def printed(*args, **kwargs):
        text = ' '.join(str(a) for a in args)
        if text.startswith(('PASS ', 'FAIL ')):
            recorder.line(text[:400])
        return real_print(*args, **kwargs)

    page.wait, page.frames, page.screenshot, page.send = wait, frames, screenshot, send
    web_check.time = type('time', (), {'sleep': staticmethod(sleep), 'monotonic': staticmethod(time.monotonic), 'time': staticmethod(time.time)})
    web_check.print = printed
    if variant == 'pixels-half':
        real_init = page.__init__

        def init(self, chrome, begin_frames=False):
            real_init(self, chrome, begin_frames)
            real_send(self, 'Emulation.setDeviceMetricsOverride', {'width': 1280, 'height': 800, 'deviceScaleFactor': 0.5, 'mobile': False})
        page.__init__ = init


def attribute(recorder):
    """Each timed call belongs to the next check line printed after it started (one thread per part)."""
    checks, previous = [], 0.0
    for line in recorder.lines:
        inside = [e for e in recorder.events if previous <= e['start_s'] < line['t_s']]
        split = {}
        for e in inside:
            split[e['kind']] = round(split.get(e['kind'], 0) + e['seconds'], 2)
        timeouts = [e for e in inside if e['kind'] == 'wait' and not e['met']]
        checks.append({'check': web_check_name(line['text']), 'verdict': line['text'][:4], 'seconds': round(line['t_s'] - previous, 2),
                       'split_s': split, 'waits_timed_out': len(timeouts), 'waits_timed_out_s': round(sum(e['seconds'] for e in timeouts), 1)})
        previous = line['t_s']
    return checks


def web_check_name(text):
    body = text[5:]
    return body.split(' {', 1)[0].strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('site', type=Path)
    parser.add_argument('--part', required=True, choices=('main-viewer', 'main-play', 'walk', 'equivalence'))
    parser.add_argument('--variant', default='baseline', choices=VARIANTS)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--chrome', default='google-chrome')
    parser.add_argument('--frame-shell', type=Path)
    args = parser.parse_args()
    recorder = Recorder()
    install(recorder, args.variant)
    started = time.time()
    report = web_check.check(args.site.resolve(), args.out.resolve(), args.chrome, sandbox=False, parts=(args.part,),
                             frame_shell=args.frame_shell and str(args.frame_shell.resolve()))
    checks = attribute(recorder)
    totals = {}
    for c in checks:
        for kind, seconds in c['split_s'].items():
            totals[kind] = round(totals.get(kind, 0) + seconds, 1)
    profile = {'part': args.part, 'variant': args.variant, 'result': report['result'], 'seconds': report['seconds'],
               'passed': sum(r['ok'] for r in report['checks']), 'checks_total': len(report['checks']),
               'failed': [r['check'] for r in report['checks'] if not r['ok']], 'browser': report['browser'],
               'started_unix': round(started), 'time_by_kind_s': totals, 'checks': checks, 'metrics': report['metrics']}
    (args.out / 'profile.json').write_text(json.dumps(profile, indent=1) + '\n')
    print(json.dumps({k: profile[k] for k in ('part', 'variant', 'result', 'seconds', 'passed', 'checks_total', 'failed', 'time_by_kind_s')}))


if __name__ == '__main__':
    main()
