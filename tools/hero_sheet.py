#!/usr/bin/env python3
"""The comparison sheet of the hero look ([look.hero], docs/WEB_GRAPHICS.md): the ship from the same cameras in every program that draws it.

  python3 tools/hero_sheet.py <site> --generated <package> [--out runs/hero-sheet] [--only blender godot web]

Blender renders the saved ship, Godot the walk's package, Chrome the site's Ship 3D page. Each program writes <out>/<program>/<view>.png;
the sheet <out>/sheet.png puts them side by side, and web/status/look/ gets the pictures the Ship state page shows."""
import argparse
import functools
import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import godot_frames  # noqa: E402
import thumbs  # noqa: E402

VIEWS = {'bow': [230, 110, 300, 0, 0, 0], 'stern': [-330, 90, 190, -40, 0, 0], 'rings': [120, 25, 90, 60, 0, 0]}
FOV_DEG = 35
SIZE = (960, 540)
PROGRAMS = ('web', 'godot', 'blender')
PUBLISHED = ROOT / 'web/status/look'


def blender(out, _site, _generated):
    subprocess.run([thumbs.BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python',
                    ROOT / 'src/wayfarer/presentation/hero_look.py', '--', '--views', json.dumps(VIEWS), '--fov', str(FOV_DEG),
                    '--out-dir', out, '--size', str(SIZE[0])], check=True, stdout=subprocess.DEVNULL)


def godot(out, _site, generated):
    with tempfile.TemporaryDirectory() as work:
        godot_frames.draw(godot_frames.project(work, generated), SIZE, ['--script', 'res://scripts/review/hero_sheet.gd'],
                          [f'--views={json.dumps(VIEWS)}', f'--fov={FOV_DEG}', f'--out={out}'])


def web(out, site, _generated):
    import web_check as wc
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(wc.Site, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as profile, open(out / 'chrome.log', 'w') as log:
        chrome = wc.Chrome(os.environ.get('CHROME', '/opt/pw-browsers/chromium'), profile, log, sandbox=False)
        page = wc.Page(chrome)
        page.send('Emulation.setDeviceMetricsOverride', {'width': SIZE[0], 'height': SIZE[1], 'deviceScaleFactor': 1, 'mobile': False})
        page.send('Page.navigate', {'url': f'http://127.0.0.1:{server.server_port}{wc.BASE}viewer/'})
        if not page.wait('!!(window.wayfarer && window.wayfarer.model)', 240):
            raise SystemExit('Ship 3D did not become ready')
        page.js(thumbs.HIDE_INTERFACE)
        for view, camera in VIEWS.items():
            page.js(f'(() => {{ const w = window.wayfarer, c = {camera}; w.camera.position.set(...c.slice(0, 3)); w.controls.target.set(...c.slice(3)); '
                    'w.controls.update(); })()')
            page.frames(6)
            page.screenshot(out / f'{view}.png')
        chrome.close()
    server.shutdown()


def sheet(out):
    from PIL import Image
    w, h = SIZE[0] // 2, SIZE[1] // 2
    page = Image.new('RGB', (w * len(PROGRAMS), h * len(VIEWS)))
    for column, program in enumerate(PROGRAMS):
        for row, view in enumerate(VIEWS):
            page.paste(Image.open(out / program / f'{view}.png').convert('RGB').resize((w, h)), (column * w, row * h))
    page.save(out / 'sheet.png')
    return out / 'sheet.png'


def publish(out):
    from PIL import Image
    PUBLISHED.mkdir(parents=True, exist_ok=True)
    for program in PROGRAMS:
        for view in VIEWS:
            Image.open(out / program / f'{view}.png').convert('RGB').resize((640, 360), Image.LANCZOS).save(
                PUBLISHED / f'{program}-{view}.webp', quality=78, method=6)


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('site', type=Path); p.add_argument('--generated', type=Path, required=True)
    p.add_argument('--out', type=Path, default=ROOT / 'runs/hero-sheet'); p.add_argument('--only', nargs='*', choices=PROGRAMS, default=PROGRAMS)
    a = p.parse_args()
    out = a.out.resolve()
    for program in a.only:
        globals()[program](out / program, a.site.resolve(), a.generated.resolve())
    print(sheet(out))
    publish(out)


if __name__ == '__main__':
    main()
