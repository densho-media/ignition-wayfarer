"""Renderer-memory probe for the start page and the three experiences (WSI-1.1 release gate, owner 2026-12-04 section 3).

Measures what web_check's switching check sums (the RSS of every page-renderer process) but per process and per stage, over repeated
complete enter-exit cycles in one browser, so a retained allocation (a step that stays) can be told from accumulating growth (a slope
over cycles) and from process churn (a renderer that is still alive, or a spare one, at the moment of the reading).

Each stage is read the same way: renderer processes and their RSS sampled every 2 s for SETTLE seconds after the page is complete, plus
the page's own JS heap (Performance.getMetrics). Same browser flags as web_check's main part (headless, SwiftShader, bfcache off).

    python3 work/wayfarer-systems-integration/wsi/memory_probe.py runs/site --runs 3 --cycles 3 --out runs/memory-probe
"""
import argparse
import functools
import http.server
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'tools'))
import web_check as wc  # noqa: E402

SETTLE = 30


def renderers(pid):
    """{pid: (rss MB, renderer-client-id)} of the page renderers under the browser process."""
    children = {}
    for stat in Path('/proc').glob('[0-9]*/stat'):
        try:
            fields = stat.read_text().rsplit(')', 1)[1].split()
            children.setdefault(int(fields[1]), []).append(int(stat.parent.name))
        except (OSError, IndexError, ValueError):
            pass
    out, todo = {}, [pid]
    while todo:
        p = todo.pop(); todo += children.get(p, [])
        try:
            raw = Path(f'/proc/{p}/cmdline').read_bytes()      # zygote children rewrite their cmdline into one string
            if b'--type=renderer' not in raw:
                continue
            cmd = raw.replace(b'\0', b' ').split()
            rss = next(int(l.split()[1]) for l in Path(f'/proc/{p}/status').read_text().splitlines() if l.startswith('VmRSS:'))
            cid = next((c.split(b'=')[1].decode() for c in cmd if c.startswith(b'--renderer-client-id=')), '?')
            out[p] = (round(rss / 1024), cid)
        except (OSError, StopIteration):
            pass
    return out


def js_heap(page):
    try:
        m = {x['name']: x['value'] for x in page.send('Performance.getMetrics')['metrics']}
        return round(m.get('JSHeapUsedSize', 0) / 1e6, 1)
    except Exception:
        return None


def read(chrome, page, label, settle=SETTLE):
    series = []
    end = time.monotonic() + settle
    while True:
        time.sleep(2)
        r = renderers(chrome.process.pid)
        series.append(dict(t=round(settle - (end - time.monotonic()), 1), total=sum(v[0] for v in r.values()),
                           procs={str(p): v[0] for p, v in r.items()}))
        if time.monotonic() >= end:
            break
    last = series[-1]
    return dict(stage=label, total_mb=last['total'], min_mb=min(s['total'] for s in series), max_mb=max(s['total'] for s in series),
                processes=len(last['procs']), procs=last['procs'], js_heap_mb=js_heap(page), series=[(s['t'], s['total'], len(s['procs'])) for s in series])


def one_run(url, binary, sandbox, cycles, out, n):
    profile = tempfile.mkdtemp(prefix='wf-mem-probe-')
    log = open(out / f'chrome-{n}.log', 'w')
    chrome = wc.Chrome(binary, profile, log, sandbox, extra=['--disable-features=BackForwardCache'])
    stages = []
    try:
        page = wc.Page(chrome)
        page.send('Network.setCacheDisabled', {'cacheDisabled': True})
        page.send('Performance.enable')
        traffic = wc.Traffic(chrome)

        def home():
            page.click(*page.centre_of('.wos-bar .mark'))
            page.wait("document.readyState === 'complete' && !!document.getElementById('go-viewer')", 30)

        page.send('Page.navigate', {'url': url})
        page.wait("document.readyState === 'complete' && !!document.getElementById('go-viewer')", 30)
        stages.append(read(chrome, page, 'start'))
        for c in range(1, cycles + 1):
            # Explore Ship
            page.click(*page.centre_of('#go-viewer'))
            page.wait('!!(window.wayfarer && window.wayfarer.model)', 240)
            stages.append(read(chrome, page, f'c{c} in viewer', 10))
            home(); stages.append(read(chrome, page, f'c{c} start after viewer'))
            for name, ready in (('interior', 'WF_EXCURSION ready'), ('exterior', 'WF_EVA_OPS ready')):
                page.click(*page.centre_of(f'#go-{name}'))
                page.wait("document.readyState === 'complete' && !document.getElementById('start').disabled", 30)
                stages.append(read(chrome, page, f'c{c} {name} launcher', 10))
                mark = traffic.mark()
                page.click(*page.centre_of('#start'))
                running = page.wait("window.wayfarerPlay && ['running', 'failed'].includes(window.wayfarerPlay.state)", 300)
                traffic.wait_console(ready, mark, 300)
                stages.append(dict(read(chrome, page, f'c{c} in {name}', 10), running=bool(running)))
                page.click(*page.centre_of('#exit'))
                page.wait("document.readyState === 'complete' && !!document.getElementById('start')", 30)
                stages.append(read(chrome, page, f'c{c} {name} launcher after exit'))
                home(); stages.append(read(chrome, page, f'c{c} start after {name}'))
            # diagnostic only (never part of a check): does the renderer hand the memory back when asked? A garbage collection and a
            # critical memory-pressure signal tell reclaimable caches (allocator, decoded resources) from memory the page still holds.
            try:
                page.send('HeapProfiler.collectGarbage')
                chrome.send('Memory.simulatePressureNotification', {'level': 'critical'})
                page.send('Memory.simulatePressureNotification', {'level': 'critical'})
            except Exception as e:
                print('pressure signal failed', e, flush=True)
            stages.append(read(chrome, page, f'c{c} start after GC + pressure (diagnostic)'))
    finally:
        chrome.close(); shutil.rmtree(profile, ignore_errors=True); log.close()
    return stages


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('site', type=Path)
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--cycles', type=int, default=3)
    ap.add_argument('--out', type=Path, default=Path('runs/memory-probe'))
    ap.add_argument('--chrome', default=None)
    ap.add_argument('--no-sandbox', action='store_true')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    binary = a.chrome or os.environ.get('CHROME', 'google-chrome')
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(wc.Site, directory=str(a.site.resolve())))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}' + wc.BASE
    runs = []
    for n in range(1, a.runs + 1):
        st = one_run(url, binary, not a.no_sandbox, a.cycles, a.out, n)
        runs.append(st)
        (a.out / 'probe.json').write_text(json.dumps(dict(settle_s=SETTLE, runs=runs), indent=1))
        print(f'run {n}: ' + '; '.join(f"{s['stage']} {s['total_mb']} ({s['processes']}p, js {s['js_heap_mb']})" for s in st), flush=True)
    server.shutdown()


if __name__ == '__main__':
    main()
