"""#126: stage one bench project per LOD variant of the DOCKED ship, import it with the pinned Godot, survey its meshes and export it
for the web. Lab code: nothing in src, tests, tools, web or CI reads it.

  python3 lab/studies/geometry-lod/stage.py --docked <dir with wayfarer_docked.glb, manifest_docked.json> --out <dir>
      --three <unpacked three-0.170.0 npm package> [--variants current selective nolod meshopt] [--no-web]

Variants (only the ship's import options differ; the GLB, the project settings and the bench are the same):
  current    the production import: tools/web_play.py's importer defaults (LOD chains on, no shadow meshes)
  selective  LOD chains only on EXTERIOR meshes of at least SELECTIVE_MIN_TRIS triangles (the zone is the manifest's); others none
  nolod      meshes/generate_lods=false (#116 D3, #120 D3)
  meshopt    the compressed alternative's geometry: the GLB after gltf-transform meshopt and dequantize, imported like nolod
             (three.js draws it without LODs), so its stills and identity show what the quantization changes

The compressed alternative itself: <out>/meshopt-glb/docked-meshopt.glb (gltf-transform 4.2.1 meshopt, as #115) and <out>/three/, the
three.js bench page (three/ of this study, three.js 0.170.0) serving it and the plain GLB. Serve <out> and drive pages with bench.mjs.

Writes <out>/<variant>/project (the Godot project), <out>/<variant>/web (index.html, the engine and the pack),
<out>/<variant>/survey.json and <out>/bytes.json.
"""
import argparse
import gzip
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import web_play  # noqa: E402

SHIP = 'generated/wayfarer_docked.glb'
GLTF_TRANSFORM = '@gltf-transform/cli@4.2.1'
THREE_FILES = ('build/three.module.min.js', 'examples/jsm/loaders/GLTFLoader.js', 'examples/jsm/utils/BufferGeometryUtils.js',
               'examples/jsm/libs/meshopt_decoder.module.js')
SELECTIVE_MIN_TRIS = 256
PROJECT = '''config_version=5

[application]
config/name="WF126 LOD bench {variant}"
run/main_scene="res://bench.tscn"
config/features=PackedStringArray("4.7", "GL Compatibility")

[display]
window/size/viewport_width=1280
window/size/viewport_height=800

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
environment/defaults/default_clear_color=Color(0.025, 0.035, 0.05, 1)
anti_aliasing/quality/msaa_3d=2

[importer_defaults]
scene={{
"meshes/create_shadow_meshes": false
}}
'''
PRESET = '''[preset.0]

name="Web"
platform="Web"
runnable=true
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter="bench.json"
exclude_filter="survey.gd, compare.gd"
export_path=""
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false

[preset.0.options]

custom_template/debug=""
custom_template/release="{web}"
variant/extensions_support=false
variant/thread_support=false
vram_texture_compression/for_desktop=true
vram_texture_compression/for_mobile=false
html/export_icon=false
html/canvas_resize_policy=1
html/focus_canvas_on_start=true
progressive_web_app/enabled=false
'''


def run(argv, log):
    with open(log, 'w') as f:
        r = subprocess.run([str(a) for a in argv], stdout=f, stderr=subprocess.STDOUT, timeout=3600)
    text = Path(log).read_text(errors='replace')
    errors = [l for l in text.splitlines() if l.startswith('ERROR:') and 'audio' not in l and 'ALSA' not in l]
    if r.returncode or errors:
        raise RuntimeError(f'{argv[0]} failed ({log}): {errors[:3] or r.returncode}')


def selective_subresources(survey, manifest):
    zone = {n['node']: n.get('zone', '') for n in manifest['nodes']}
    keep, meshes = set(), set()
    for m in survey['meshes']:
        meshes.add(m['mesh'])
        if m['tris'] >= SELECTIVE_MIN_TRIS and zone.get(m['node'].split('.')[0]) == 'EXTERIOR':
            keep.add(m['mesh'])
    return {'meshes': {name: {'generate/lods': 1 if name in keep else 2} for name in sorted(meshes)}}, len(keep), len(meshes)


def import_options(variant, survey, manifest):
    if variant == 'current':
        return {}, {}
    if variant in ('nolod', 'meshopt'):
        return {'meshes/generate_lods': False}, {}
    subres, kept, total = selective_subresources(survey, manifest)
    return {'_subresources': subres}, {'lod_meshes': kept, 'meshes': total, 'min_tris': SELECTIVE_MIN_TRIS}


def write_import(project, template, options):
    text = template
    for key, value in options.items():
        literal = json.dumps(value) if key == '_subresources' else ('true' if value is True else 'false' if value is False else value)
        lines = [l for l in text.splitlines() if not l.startswith(f'{key}=')]
        lines.append(f'{key}={literal}')
        text = '\n'.join(lines) + '\n'
    (project / (SHIP + '.import')).write_text(text)


def stage_meshopt(docked, out, three):
    home = out / 'meshopt-glb'
    home.mkdir(exist_ok=True)
    packed, decoded = home / 'docked-meshopt.glb', home / 'docked-meshopt-decoded.glb'
    run(['npx', '-y', GLTF_TRANSFORM, 'meshopt', docked / 'wayfarer_docked.glb', packed], home / 'meshopt.log')
    run(['npx', '-y', GLTF_TRANSFORM, 'dequantize', packed, decoded], home / 'dequantize.log')
    page = out / 'three'
    if page.exists():
        shutil.rmtree(page)
    shutil.copytree(HERE / 'three', page)
    shutil.copy2(HERE / 'views.json', page / 'views.json')
    for rel in THREE_FILES:
        dest = page / 'vendor/three' / (Path(rel).name if rel.startswith('build/') else rel.replace('examples/jsm/', 'addons/'))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(three) / rel, dest)
    shutil.copy2(packed, page / 'docked-meshopt.glb')
    shutil.copy2(docked / 'wayfarer_docked.glb', page / 'docked-plain.glb')
    return {name: {'bytes': f.stat().st_size, 'gzip_bytes': len(gzip.compress(f.read_bytes(), 6))}
            for name, f in (('plain_glb', docked / 'wayfarer_docked.glb'), ('meshopt_glb', packed))}, decoded


def stage(variant, docked, out, tools, views, survey_current, web=True, meshopt_decoded=None):
    home = out / variant
    project = home / 'project'
    if home.exists():
        shutil.rmtree(home)
    (project / 'generated').mkdir(parents=True)
    shutil.copy2(meshopt_decoded if variant == 'meshopt' else docked / 'wayfarer_docked.glb', project / SHIP)
    for name in ('bench.gd', 'bench.tscn', 'survey.gd', 'compare.gd'):
        shutil.copy2(HERE / 'godot' / name, project / name)
    (project / 'project.godot').write_text(PROJECT.format(variant=variant))
    (project / 'bench.json').write_text(json.dumps({**views, 'variant': variant, 'ship': 'res://' + SHIP}))
    godot = str(tools['editor'])
    run([godot, '--headless', '--path', project, '--editor', '--import'], home / 'import.log')
    record = {'variant': variant}
    if variant != 'current':
        manifest = json.loads((docked / 'manifest_docked.json').read_text())
        options, record['rule'] = import_options(variant, survey_current, manifest)
        write_import(project, (project / (SHIP + '.import')).read_text(), options)
        run([godot, '--headless', '--path', project, '--editor', '--import'], home / 'reimport.log')
    imported = next((project / '.godot/imported').glob('wayfarer_docked.glb-*.scn'))
    data = imported.read_bytes()
    record.update(scene_bytes=len(data), scene_gzip_bytes=len(gzip.compress(data, 6)))
    run([godot, '--headless', '--path', project, '--script', 'res://survey.gd', '--', 'res://' + SHIP, home / 'survey.json'],
        home / 'survey.log')
    if web:
        (project / 'export_presets.cfg').write_text(PRESET.format(web=tools['web']))
        (home / 'web').mkdir()
        run([godot, '--headless', '--path', project, '--export-release', 'Web', home / 'web/index.html'], home / 'export.log')
        pck = home / 'web/index.pck'
        record.update(pck_bytes=pck.stat().st_size, pck_gzip_bytes=len(gzip.compress(pck.read_bytes(), 6)))
    return record


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--docked', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--variants', nargs='+', default=['current', 'selective', 'nolod', 'meshopt'])
    ap.add_argument('--no-web', action='store_true')
    ap.add_argument('--three', type=Path, help='unpacked three-0.170.0 npm package (the compressed alternative and its page)')
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if 'meshopt' in a.variants and not a.three:
        ap.error('variant meshopt needs --three')
    tools = web_play.toolchain()
    views = json.loads((HERE / 'views.json').read_text())
    bytes_path = out / 'bytes.json'
    records = json.loads(bytes_path.read_text()) if bytes_path.exists() else {}
    survey_current = None
    decoded = None
    if a.three:
        records['glb'], decoded = stage_meshopt(a.docked.resolve(), out, a.three)
    for variant in ['current'] + [v for v in a.variants if v != 'current']:
        if variant == 'current' and 'current' not in a.variants and (out / 'current/survey.json').exists():
            survey_current = json.loads((out / 'current/survey.json').read_text())
            continue
        records[variant] = stage(variant, a.docked.resolve(), out, tools, views, survey_current, web=not a.no_web,
                                  meshopt_decoded=decoded)
        if variant == 'current':
            survey_current = json.loads((out / 'current/survey.json').read_text())
        print(json.dumps(records[variant]))
    bytes_path.write_text(json.dumps(records, indent=1) + '\n')


if __name__ == '__main__':
    main()
