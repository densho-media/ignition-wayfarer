#!/usr/bin/env python3
"""WOS thumbnails (docs/WOS.md section 7): the pictures the Overview and the module cards show, made from the project's own
model, renders and simulations, never stock imagery. The finished WebP files are committed in web/thumbs/, so the site build
needs neither Blender nor a browser; run this again when the ship or a simulation changes visibly.

  python3 tools/thumbs.py render                     # Blender stills from the saved assets (existing preview scripts) -> runs/wos-thumbs
  python3 tools/thumbs.py sets <package>             # the film sets as the walk shows them (DOCKED export with characters/), also web/sets/
  python3 tools/thumbs.py capture runs/<site>        # headless Chrome frames of a built site (viewer, simulations, elevation)
  python3 tools/thumbs.py pack [--only <names>]      # crop, resize and encode into web/thumbs/, with web/thumbs/thumbs.json

Each picture keeps its representation class (wos.THUMBS: model, simulation, schematic, illustrative), shown on its chip. A model picture
records the model identity it was made from (tools/model_identity.py): capture reads it from the site's viewer/build.json, render from
the current baseline the saved assets were built against; a release build fails while one is not the current model. A model picture
kept on purpose from an earlier configuration gets `model.historical` (the configuration's name) in thumbs.json; its chip names it."""

import argparse
import base64
import functools
import http.server
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import model_identity  # noqa: E402
SRC = ROOT / 'runs/wos-thumbs'
SOURCE_IDENTITY = SRC / 'identity.json'
OUT = ROOT / 'web/thumbs'
BLENDER = os.environ.get('BLENDER', '/snap/bin/blender')

# Blender stills: (output, script, arguments); captions are drawn into the frame and cropped away in pack.
RENDERS = [
    ('discover', 'src/wayfarer/presentation/discover_preview.py', ['--size', '720', '--samples', '64']),
    ('home', 'src/wayfarer/presentation/home_picture.py', []),
]
# Crops in source pixels (left, top, right, bottom) and the sizes written; ratio 16:9 for cards, 3:1 for the Overview band, 8:9 for a
# picture pair that fills one 16:9 frame. The captures behind a scene have SCENE_PIXEL_RATIO source pixels to a page pixel.
CARD, BAND, PAIR = ((480, 270), (960, 540)), ((960, 320), (1920, 640)), ((360, 405), (600, 675))
SCENE, UPRIGHT = CARD + ((1920, 1080),), ((480, 853), (960, 1707))          # a picture that fills a screen, and one for an upright phone
SCENE_PIXEL_RATIO = 1.5
PACK = {
    'home': ('home/home.png', None, SCENE[1:], 'Blender: home_picture.py home (the whole ship, COAST, exterior grammar look, one sun)'),
    'home-tall': ('home/home-tall.png', None, UPRIGHT, 'Blender: home_picture.py home-tall (the same ship for an upright screen)'),
    'ship-side': ('capture/ship-side.png', (250, 49, 1892, 596), BAND, 'Chrome: viewer/, side view, Standard style, interface hidden'),
    'ship-3d': ('capture/ship-3d.png', (380, 205, 1480, 824), CARD, 'Chrome: viewer/, three-quarter view, Standard style, interface hidden'),
    'first-look': ('capture/first-look.png', (150, 84, 2400, 1350), SCENE, 'Chrome: viewer/, from low beside the bow, Standard style, interface hidden'),
    'interior': ('sets/wayfarer-garden-wide-day.png', None, SCENE, 'Godot: the walk\'s Set view, Garden and mess, whole room, daylight'),
    'aboard-inside': ('discover/crew_inside.png', None, PAIR, 'Blender: discover_preview.py crew_inside (ring A habitation aisle, the MPFB '
                      'newcomer and instructor in their outfits, S004 look)'),
    'aboard-outside': ('discover/eva_outside.png', None, PAIR, 'Blender: discover_preview.py eva_outside (the Y155 EVA suit on the tank-farm '
                       'hull with the companion drone, hero look)'),
    'engines': ('capture/engines.png', (0, 84, 2250, 1350), SCENE, 'Chrome: viewer/, the four engines from behind and beside, Standard style, interface hidden'),
    'radiators': ('capture/radiators.png', (0, 84, 2250, 1350), SCENE, 'Chrome: viewer/, the radiators along the spine, Standard style, interface hidden'),
    'fly-ship': ('sets/wayfarer-helm-seat-day.png', None, SCENE, 'Godot: the walk\'s Set view, helm room, from the seat, daylight'),
    'film-sets': ('sets/wayfarer-workshop-wide-day.png', None, SCENE, 'Godot: the walk\'s Set view, workshop and care bay, whole room, daylight'),
    'luna-yard': ('capture/luna-yard.png', None, SCENE, 'Chrome: engineering/build/, Visit Luna Yard, the first stop on the Moon, the stage'),
    'exterior': ('capture/exterior.png', (0, 84, 2250, 1350), SCENE, 'Chrome: viewer/, the habitat rings from outside, Standard style, interface hidden'),
    'sim-fusion-ignition': ('capture/sim-fusion-ignition.png', None, CARD, 'Chrome: engineering/fusion-ignition/?autostart, Thrust stage, stage'),
    'sim-dust': ('capture/sim-dust.png', None, CARD, 'Chrome: engineering/dust/#autostart, stage'),
    'sim-human-g': ('capture/sim-human-g.png', None, CARD, 'Chrome: engineering/human-g/#stack, the envelope chart'),
    'sim-burn': ('capture/sim-burn.png', None, CARD, 'Chrome: engineering/burn/, the chest at 6 G, side view'),
    'sim-flight': ('capture/sim-flight.png', None, CARD, 'Chrome: engineering/flight/, the ship turning in front of the debris cloud, the outside view'),
    'sim-first-ignition': ('capture/sim-first-ignition.png', None, CARD, 'Chrome: engineering/first-ignition/, day 3 of the candidate runaway after the failed shutdown, the couch view'),
    'sim-fortress': ('capture/sim-fortress.png', None, CARD, 'Chrome: engineering/fortress/, Fortress-F at 1.5 G, the 3D view'),
    'sim-fusion': ('capture/sim-fusion.png', (170, 40, 1000, 507), CARD, 'Chrome: engineering/fusion/#engine, stage'),
    'sim-fiji': ('capture/sim-fiji.png', None, CARD, 'Chrome: engineering/fiji-drive/, the engine cutaway with the energy flow, stage'),
    'sim-dust-watch': ('capture/sim-dust-watch.png', None, CARD, 'Chrome: engineering/dust-watch/, one telescope looking ahead, the 3D view without the words'),
    'sim-protection': ('capture/sim-protection.png', None, CARD, 'Chrome: engineering/protection/, a grain of 1 mg bursting on the front layer, the 3D view without the words'),
    'sim-leading-side': ('capture/sim-leading-side.png', None, CARD, 'Chrome: engineering/leading-side/, the ship speeding up bow first, the side view without the readouts'),
    'sim-mission': ('capture/sim-mission.png', None, CARD, 'Chrome: engineering/mission/, the reference leg braking engine first, stage without the HUD'),
    'sim-ignition': ('capture/sim-ignition.png', None, CARD, 'Chrome: engineering/ignition/#autostart, overload, stage'),
    'sim-build': ('capture/sim-build.png', (0, 40, 443, 290), CARD, 'Chrome: engineering/build/#radiator_blades (step 11, hot radiator blades), the stage; left half'),
    'sim-compare': ('capture/sim-compare.png', None, CARD, 'Chrome: engineering/compare/#P08, the stage'),
    'sim-lab': ('capture/sim-lab.png', (0, 56, 1500, 900), CARD, 'Chrome: viewer/, the four engines from astern, Standard style, interface hidden'),
    'engineering': ('capture/eng-subsystems.png', (570, 308, 2220, 1236), SCENE, 'Chrome: viewer/, three-quarter view, Subsystems style (each '
                    'functional subsystem in its overlay colour), interface hidden'),
}
SET_STILL = (1920, 1080)
FIGURE_PNG_LIMIT = 150_000
# The engineering pages' own stills, written from the same captures as their cards: picture -> (file, crop of the capture, width).
PAGE_STILLS = {'sim-build': (ROOT / 'web/engineering/build_preview.jpg', (8, 88, 1004, 522), 886),
               'sim-compare': (ROOT / 'web/engineering/compare_preview.jpg', None, 672)}
# The preview picture of a shared link (wos.SHARE_PICTURE): the whole ship from the side with its name, from the capture of that card.
SHARE = {'ship-side': (ROOT / 'web/share.jpg', (270, 95, 1872, 545), (1200, 630))}
LIMIT = {360: 16_000, 480: 32_000, 600: 10_000, 960: 70_000, 1920: 120_000}       # bytes per width (band 960 shares the 960 limit)
START_PAGE_LIMIT = {'home-1920': 90_000, 'home-960': 40_000, 'home-tall-960': 70_000}      # web_export.START_IMAGE_BUDGET holds the start page

HIDE_INTERFACE = ("{ const s = document.createElement('style'); s.textContent = '.wos-bar, .wos-subw, .wos-skip, .wos-guide, "
                  ".q-view, .q-over, .q-names, .viewer-work > :not(canvas) { display: none !important }'; document.head.append(s); window.__question?.setLab(true); }")


def render():
    for out, script, args in RENDERS:
        cmd = [BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(ROOT / script), '--',
               *args, '--out-dir', str(SRC / out)]
        print(' '.join(cmd), flush=True)
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
        record_identity({f'{out}/{p.name}': model_identity.current(ROOT) for p in (SRC / out).glob('*.png')})


def film_sets(package):
    import godot_frames
    import set_cards
    stills = SRC / 'sets'
    with tempfile.TemporaryDirectory() as work:
        godot_frames.draw(godot_frames.project(work, package), SET_STILL, [], [f'--set-stills={stills.resolve()}', f'--stills={SET_STILL[0]}x{SET_STILL[1]}',
                                                                               '--stills-moods=1', '--stills-kinds=plain'])
    record_identity({f'sets/{p.name}': model_identity.current(ROOT) for p in stills.glob('*.png')})
    set_cards.pack(stills)


def record_identity(sources):
    """Which model each source image shows, for pack."""
    SRC.mkdir(parents=True, exist_ok=True)
    known = json.loads(SOURCE_IDENTITY.read_text()) if SOURCE_IDENTITY.exists() else {}
    SOURCE_IDENTITY.write_text(json.dumps({**known, **sources}, indent=1) + '\n')


def capture(site, chrome_bin, only=()):
    import set_cards
    import web_check as wc
    site = Path(site).resolve()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(wc.Site, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}' + wc.BASE
    out = SRC / 'capture'
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as profile, open(out / 'chrome.log', 'w') as log:
        chrome = wc.Chrome(chrome_bin, profile, log, sandbox=False)
        page = wc.Page(chrome)
        identity = (json.loads((site / 'viewer/build.json').read_text()).get('model_identity')
                    if (site / 'viewer/build.json').exists() else None)
        captured = {}

        def shot(name, path, w, h, ready, setup='', clip=None, settle=4, top=None, then=None, finish='', pixel_ratio=1):
            if only and name not in only:
                return
            page.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': pixel_ratio, 'mobile': False})
            page.send('Page.navigate', {'url': url + path})
            if not page.wait(ready, 240):
                raise SystemExit(f'{name}: {path} did not become ready')
            page.js('window.__question?.setLab(true)')      # the captures set up the full lab of a simulation page, not its steps
            page.js(HIDE_INTERFACE + (setup or ''))
            if then:
                if not page.wait(then, 240):
                    raise SystemExit(f'{name}: {path} did not finish its setup')
                page.js(finish)
            if top:
                page.js(f'document.querySelector({json.dumps(top)}).scrollIntoView({{block: "start"}})')
            page.frames(settle)
            time.sleep(1)
            params = {'format': 'png'}
            if clip:
                r = page.js(f'(() => {{ const e = document.querySelector({json.dumps(clip)}); e.scrollIntoView({{block: "center"}}); '
                            'const r = e.getBoundingClientRect(); return {x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height}; })()')
                params.update(clip={**r, 'scale': 1}, captureBeyondViewport=True)
            (out / f'{name}.png').write_bytes(base64.b64decode(page.send('Page.captureScreenshot', params, 240)['data']))
            captured[f'capture/{name}.png'] = identity
            print(name, flush=True)

        hide = lambda selectors: f"document.querySelectorAll('{selectors}').forEach(e => e.style.display = 'none');"
        viewer = '!!(window.wayfarer && window.wayfarer.model)'
        shot('ship-side', 'viewer/', 1920, 640, viewer, "dispatchEvent(new Event('resize')); window.wayfarer.frame('side');")
        shot('ship-3d', 'viewer/', 1600, 900, viewer, "dispatchEvent(new Event('resize')); window.wayfarer.frame('threequarter');")
        for name, position, target in (('first-look', (378, 66, 186), (44, 0, 0)), ('exterior', (84, 40, 128), (52, 0, 0)),
                                       ('engines', (-262, 34, 78), (-172, 0, 0)), ('radiators', (-30, 58, 104), (-66, 0, 0)), ('sim-lab', (-290, 14, -34), (-150, 0, 0))):
            shot(name, 'viewer/', 1600, 900, viewer, f"dispatchEvent(new Event('resize')); (() => {{ const w = window.wayfarer; "
                 f"w.camera.position.set(...{list(position)}); w.controls.target.set(...{list(target)}); w.controls.update(); w.wake(); }})()",
                 pixel_ratio=1 if name == 'sim-lab' else SCENE_PIXEL_RATIO)
        shot('eng-subsystems', 'viewer/', 1600, 900, viewer, "dispatchEvent(new Event('resize')); window.wayfarer.setStyle('subsystem'); "
             "window.wayfarer.frame('threequarter');", settle=12, pixel_ratio=SCENE_PIXEL_RATIO)
        shot('sim-fusion-ignition', 'engineering/fusion-ignition/?autostart', 1600, 900, '!!(window.__fi && window.__fi.ready)',
             "document.getElementById('t-nozzle').click(); document.querySelectorAll('.fi-scale, .fi .hud').forEach(e => e.style.display = 'none')", '#fi .stage', 12)
        shot('sim-dust', 'engineering/dust/#autostart', 1600, 900, '!!(window.__dust && window.__dust.ready)', hide('#stage .side, #stage .cstatus'), '#stage', 8)
        shot('sim-human-g', 'engineering/human-g/#stack', 1600, 900, '!!(window.__humang && window.__humang.ready)', '', '#stage', 2)
        shot('sim-burn', 'engineering/burn/', 1600, 900, '!!(window.__burn && window.__burn.ready)',
             "window.__burn.toAnatomy(); window.__burn.ui.anat.load = 6; window.__burn.ui.anat.goal = undefined; document.querySelectorAll('.b-tag').forEach(e => e.style.display = 'none')", '#b-stage', 40)
        shot('sim-flight', 'engineering/flight/', 1600, 900, '!!(window.__flight && window.__flight.ready)',
             "window.__flight.ui.vision = false; document.querySelector('#f-body').value = 'stack'; document.querySelector('#f-go').click(); window.__flight.decide('emergency'); "
             "while (window.__flight.ui.run.sh.t < 32) window.__flight.advance(0.1); " + hide('.b-tag, .f-views, .f-scale'), '#b-stage', 6)
        shot('sim-first-ignition', 'engineering/first-ignition/', 1600, 900, '!!(window.__ignite && window.__ignite.ready)',
             "const I = window.__ignite, Z = I.ui.sim; I.press('light'); while (Z.t < 3 * 86400) I.step(Z, 20); I.press('shutdown'); I.setWarp(1); "
             "document.querySelectorAll('.b-tag').forEach(e => e.style.display = 'none')", '#ig-stage', 8)
        shot('sim-fortress', 'engineering/fortress/', 1600, 900, '!!(window.__fortress && window.__fortress.ready)',
             "window.__fortress.set('fortress_f', 1.5); document.querySelectorAll('.fx-tag').forEach(e => e.style.display = 'none')", '#fx-stage', 4)
        shot('sim-fusion', 'engineering/fusion/#engine', 1600, 900, '!!(window.__fusion && window.__fusion.ready)', '', '#stage', 4)
        shot('sim-ignition', 'engineering/ignition/#autostart', 1600, 900, '!!(window.__ign && window.__ign.ready)',
             hide('#stage .side, #stage .cstatus') + 'window.__ign.mode("overload"); window.__ign.seek(window.__ign.run.V + 3)', '#stage', 8)
        shot('sim-fiji', 'engineering/fiji-drive/', 1600, 900, '!!(window.__fiji && window.__fiji.ready)',
             "window.__fiji.flow('energy'); document.querySelectorAll('.fj-tag').forEach(e => e.style.display = 'none')", '#p-engine .fj-stage', 4)
        shot('sim-mission', 'engineering/mission/', 1600, 900, '!!(window.__mission && window.__mission.ready)',
             "const M = window.__mission; M.seekSpan(M.data.scenarios[0].spans.findIndex(s => s.phase === 'BRAKING')); M.seek(M.state().disp + 6); "
             "document.querySelectorAll('.mr .hud, .mr-tag, .mr-key, .mr-cap').forEach(e => e.style.display = 'none')", '#stage', 2)
        shot('sim-dust-watch', 'engineering/dust-watch/', 1600, 900, '!!window.__watch', 'window.__watch.begin()', '#fw-stage', 4,
             then='window.__watch.ready', finish="window.__watch.goTo(1, 0.9); window.__watch.settle();" + hide('.fw-hud, .fw-cap, .fw-aid'))
        shot('sim-protection', 'engineering/protection/', 1600, 900, '!!window.__watch', 'window.__watch.begin()', '#fw-stage', 4,
             then='window.__watch.ready', finish="const w = window.__watch; w.choose('size', 'milligram'); w.choose('warning', '1000'); w.goTo(4, 0.5); w.settle();" + hide('.fw-hud, .fw-cap, .fw-aid'))
        shot('sim-leading-side', 'engineering/leading-side/', 1600, 900, '!!(window.__protection && window.__protection.ready)',
             "const P = window.__protection; P.plainly(true); P.names(false); P.select('ACCELERATION'); document.getElementById('dp-side').style.cssText = 'width:100%;height:100%'; "
             + hide('.dp-side, .dp-key, .dp-banner, .dp-cap, .dp-tag') + "dispatchEvent(new Event('resize'))", '#stage', 2)
        shot('sim-build', 'engineering/build/#radiator_blades', 1600, 900, '!!window.buildSeq', 'window.buildSeq.start()', '#build-view', 8,
             then='!!window.buildSeq.ready', finish="window.buildSeq.select('radiator_blades')")
        shot('luna-yard', 'engineering/build/#visit-ship', 1600, 900, '!!window.buildSeq', hide('.step-label, .cstatus') + "document.getElementById('vload').click()", '#build-view', 8,
             then='!!(window.buildSeq.visit() && window.buildSeq.visit().live)', finish=hide('.step-label, .cstatus'), pixel_ratio=SCENE_PIXEL_RATIO)
        shot('sim-compare', 'engineering/compare/#P08', 1600, 900, '!!window.compare', 'window.compare.start()', '#stage', 8,
             then='!!window.compare.ready', finish="window.compare.select('P08')")
        for part, state, _ in set_cards.device_states():
            shot(f'device-{part}-{state}', f'engineering/protection/?{part}-{state}#part-{part}-{state}', 1600, 900, '!!(window.__watch && window.__watch.ready)',
                 hide('.fw-aid') + "document.getElementById('fw-stage').style.cssText = 'width:1280px;height:720px;max-height:none'; window.__watch.settle();", '#fw-stage', 4)
        chrome.close()
    set_cards.pack_devices(out)
    record_identity(captured)
    server.shutdown()


def configuration():
    """The configuration the model pictures show: the production switch table."""
    import tomllib
    rec = tomllib.loads((ROOT / 'data/wayfarer_3d.toml').read_text())['reconciled']
    return {'configuration': rec['id'], 'status': rec['status'], 'track': rec['track'],
            'switches': {k: rec[k] for k in ('eye_mount', 'crown_frame', 'collar_legs', 'dust_protection', 'low_tabs')}}


def picture_identity(name, src, sources):
    """The identity a model picture records: the model its source image was made from."""
    identity = sources.get(src)
    if not identity:
        raise SystemExit(f'{name}: no model identity recorded for {src}; capture it from a site with viewer/build.json or render it again')
    return {'baseline': identity['baseline'], 'digest': identity['digest']}


def write_share_picture(capture, path, frame, size):
    from PIL import Image, ImageDraw, ImageFont
    ship = capture.crop(frame)
    ship = ship.resize((size[0], round(ship.height * size[0] / ship.width)), Image.LANCZOS)
    card = Image.new('RGB', size, capture.getpixel((2, 2)))
    card.paste(ship, (0, 24))
    draw = ImageDraw.Draw(card)
    draw.text((56, 408), 'G.U. WAYFARER 001', font=ImageFont.load_default(72), fill='#F4F8FC')
    draw.text((58, 506), 'A crewed fusion ship, designed as if it had to fly.', font=ImageFont.load_default(34), fill='#9BA9B9')
    card.save(path, 'JPEG', quality=86, optimize=True)


def pack(only=()):
    from PIL import Image
    import wos
    OUT.mkdir(parents=True, exist_ok=True)
    record = json.loads((OUT / 'thumbs.json').read_text())['thumbs'] if only else {}     # --only: the other pictures stay as packed
    rev = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    model = configuration()
    sources = json.loads(SOURCE_IDENTITY.read_text()) if SOURCE_IDENTITY.exists() else {}
    for name, (src, crop, sizes, method) in PACK.items():
        if only and name not in only:
            continue
        im = Image.open(SRC / src).convert('RGB')
        if name in PAGE_STILLS:
            still, still_crop, width = PAGE_STILLS[name]
            im = im.crop(still_crop) if still_crop else im
            im.resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(still, 'JPEG', quality=82, optimize=True)
            im = Image.open(still).convert('RGB')
        if name in SHARE:
            write_share_picture(im, *SHARE[name])
        if crop:
            im = im.crop(crop)
        ratio = sizes[0][0] / sizes[0][1]
        w, h = im.size                              # centre crop to the ratio
        if w / h > ratio:
            nw = round(h * ratio); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
        else:
            nh = round(w / ratio); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        files = {}
        for tw, th in sizes:
            q = 78
            while True:
                path = OUT / f'{name}-{tw}.webp'
                im.resize((tw, th), Image.LANCZOS).save(path, 'WEBP', quality=q, method=6)
                if path.stat().st_size <= START_PAGE_LIMIT.get(path.stem, LIMIT[tw]) or q <= 40:
                    break
                q -= 6
            files[path.name] = {'bytes': path.stat().st_size, 'quality': q, 'size': [tw, th]}
        record[name] = {'class': wos.THUMBS[name][0], 'alt': wos.THUMBS[name][1], 'method': method,
                        'source_size': list(Image.open(SRC / src).size), 'files': files, 'revision': rev,
                        **({'model': {**model, 'identity': picture_identity(name, src, sources)}} if wos.THUMBS[name][0] == 'MODEL' else {}),
                        **({'figure': (sources.get(src) or {}).get('figure')} if name in model_identity.SHOWS_A_PERSON else {})}
    (OUT / 'thumbs.json').write_text(json.dumps({'contract': 'WF_WOS_THUMBS', 'git_revision': rev, 'thumbs': record}, indent=1) + '\n')
    write_stand_ins()
    total = sum(f['bytes'] for r in record.values() for f in r['files'].values())
    print(json.dumps({n: {k: v['bytes'] for k, v in r['files'].items()} for n, r in record.items()}, indent=1), f'\ntotal {total} bytes')


def write_figures():
    """A WebP beside every large PNG figure of the lab entries (1600 px at most), which the engineering pages show instead (story.figures)."""
    from PIL import Image
    for png in sorted((ROOT / 'lab').rglob('*.png')):
        if png.stat().st_size < FIGURE_PNG_LIMIT or png.with_suffix('.svg').exists():
            continue
        im = Image.open(png).convert('RGB')
        im.thumbnail((1600, 1600), Image.LANCZOS)
        im.save(png.with_suffix('.webp'), 'WEBP', quality=82, method=6)


def write_stand_ins():
    """Each thumbnail as a few blurred pixels in a data URI, which a page shows until the picture is there (wos.thumb)."""
    from PIL import Image
    small = {}
    for path in sorted(OUT.glob('*.webp')):
        name, width = path.stem.rsplit('-', 1)
        if int(width) < small.get(name, (10_000,))[0]:
            small[name] = (int(width), path)
    out = {}
    for name, (_, path) in small.items():
        im = Image.open(path).convert('RGB')
        data = io.BytesIO()
        im.resize((24, max(1, round(24 * im.height / im.width))), Image.LANCZOS).save(data, 'WEBP', quality=45, method=6)
        out[name] = 'data:image/webp;base64,' + base64.b64encode(data.getvalue()).decode()
    (OUT / 'stand-ins.json').write_text(json.dumps(out, indent=1) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('render')
    sub.add_parser('figures')
    f = sub.add_parser('sets'); f.add_argument('package', type=Path)
    c = sub.add_parser('capture'); c.add_argument('site', type=Path); c.add_argument('--chrome', default=os.environ.get('CHROME', 'google-chrome')); c.add_argument('--only', nargs='*', default=())
    k = sub.add_parser('pack'); k.add_argument('--only', nargs='*', default=())
    a = ap.parse_args()
    {'render': render, 'figures': write_figures, 'sets': lambda: film_sets(a.package), 'pack': lambda: pack(a.only)}.get(a.cmd, lambda: capture(a.site, a.chrome, a.only))()


if __name__ == '__main__':
    main()
