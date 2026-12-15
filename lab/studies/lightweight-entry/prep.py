"""Lightweight first view (#128): stage the preview page inside a built site, from the viewer's own assets.
Lab code: nothing in the build, CI or the site reads it.

    python3 lab/studies/lightweight-entry/prep.py --site <built site> [--three <three-0.170.0.tgz>] [--out <record json>]

Writes <site>/lab-entry/: the page, the five three.js modules it imports (copied from the viewer's vendor folder, plus the meshopt
decoder from the same npm package), the viewer's Draco GLB re-encoded with meshopt by gltf-transform as ship-<sha12>.glb, and
ship.json (the GLB name, its raw and gzip bytes, the model identity of the viewer build, the drive effect nodes the viewer keeps
invisible with the drive off, and the gzip bytes of the Godot files a visitor fetches after choosing the walk). The site's own pages are not touched.
"""
import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLTF_TRANSFORM = '@gltf-transform/cli@4.2.1'
THREE_TGZ = Path.home() / '.cache/wayfarer/web/three-0.170.0.tgz'
VIEWER_MODULES = ('three.module.min.js', 'addons/loaders/GLTFLoader.js', 'addons/controls/OrbitControls.js',
                  'addons/environments/RoomEnvironment.js', 'addons/utils/BufferGeometryUtils.js')
MESHOPT_DECODER = 'package/examples/jsm/libs/meshopt_decoder.module.js'
PAGE_FILES = ('index.html', 'entry.js')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def gzip_bytes(path):
    return len(gzip.compress(Path(path).read_bytes(), compresslevel=6, mtime=0))


def play_files(site):
    """The files the interior launch page's Start fetches: play.json names the walk entry page; its engine and pack share its stem."""
    play = site / 'play'
    entry = json.loads((play / 'play.json').read_text())['entry']
    stem = entry.rsplit('.', 1)[0]
    engine = [p for p in play.glob('engine-*') if p.suffix in ('.js', '.wasm')]
    return sorted([play / 'play.json', play / entry, play / f'{stem}.pck', *engine])


def drive_effect_nodes(site, build):
    """The drive's effect meshes (plume, burn core, hot layers): the viewer draws them only above the OFF state, so the first view hides them."""
    drive = json.loads((site / 'viewer' / build['drive_file']).read_text())
    return sorted({node for nodes in drive['nodes'].values() for node in nodes})


def model_identity(site):
    release = json.loads((site / 'release.json').read_text())
    return release['model']['geometry_diff']['baseline'].removeprefix('baseline_'), release


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True, type=Path)
    ap.add_argument('--three', type=Path, default=THREE_TGZ)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()
    site = a.site.resolve()
    build = json.loads((site / 'viewer/build.json').read_text())
    entry = site / 'lab-entry'
    if entry.exists():
        shutil.rmtree(entry)
    (entry / 'vendor').mkdir(parents=True)
    for name in PAGE_FILES:
        shutil.copy2(HERE / 'entry' / name, entry / name)
    for module in VIEWER_MODULES:
        target = entry / 'vendor' / module
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(site / 'viewer/vendor/three' / module, target)
    with tarfile.open(a.three) as tgz:
        decoder = entry / 'vendor/addons/libs/meshopt_decoder.module.js'
        decoder.parent.mkdir(parents=True, exist_ok=True)
        decoder.write_bytes(tgz.extractfile(MESHOPT_DECODER).read())

    viewer_glb = site / 'viewer' / build['glb_file']
    staged = entry / 'ship.glb'
    with open(entry.parent / 'lab-entry-gltf-transform.log', 'w') as log:
        subprocess.run(['npx', '-y', GLTF_TRANSFORM, 'meshopt', str(viewer_glb), str(staged)], check=True, stdout=log, stderr=subprocess.STDOUT)
    glb_name = f'ship-{sha256(staged)[:12]}.glb'
    staged.rename(entry / glb_name)
    glb = entry / glb_name

    handoff = play_files(site)
    identity, release = model_identity(site)
    page_files = [entry / n for n in PAGE_FILES] + [entry / 'vendor' / m for m in (*VIEWER_MODULES, 'addons/libs/meshopt_decoder.module.js')]
    ship = {'glb_file': glb_name, 'glb_bytes': glb.stat().st_size, 'glb_gzip_bytes': gzip_bytes(glb),
            'page_gzip_bytes': sum(gzip_bytes(p) for p in page_files),
            'model_identity': identity,
            'hidden_nodes': drive_effect_nodes(site, build),
            'handoff': {'interior_gzip_bytes': sum(gzip_bytes(p) for p in handoff)}}
    (entry / 'ship.json').write_text(json.dumps(ship, separators=(',', ':')))
    record = {'release': release['release'], 'git_revision': release['git_revision'], 'geometry_diff': release['model']['geometry_diff'],
              'viewer_build': {k: build.get(k) for k in ('glb_file', 'glb_sha256', 'triangles', 'three', 'draco')},
              'viewer_glb': {'bytes': viewer_glb.stat().st_size, 'gzip_bytes': gzip_bytes(viewer_glb), 'sha256': sha256(viewer_glb)},
              'entry_glb': {'file': glb_name, 'bytes': ship['glb_bytes'], 'gzip_bytes': ship['glb_gzip_bytes'], 'sha256': sha256(glb)},
              'page_files': {p.relative_to(entry).as_posix(): {'bytes': p.stat().st_size, 'gzip_bytes': gzip_bytes(p)} for p in page_files},
              'handoff_files': {p.relative_to(site).as_posix(): {'bytes': p.stat().st_size, 'gzip_bytes': gzip_bytes(p)} for p in handoff},
              'tool': GLTF_TRANSFORM, 'ship_json': ship}
    text = json.dumps(record, indent=1) + '\n'
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    print(text)


if __name__ == '__main__':
    main()
