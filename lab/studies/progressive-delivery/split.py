"""#116 lab prototype: split the production Godot Web package into a core pack and content-hashed resource packs, optionally with the
ship re-imported with other importer options, and stage it beside a built site. Lab code: nothing in the build, CI or the site reads it.

    python3 lab/studies/progressive-delivery/split.py --project runs/<web run>/play/godot --site <built site> --out <dir>
        [--ship-import OPTION=VALUE ...] [--tag <name>] [--edit-script]

--project is the imported workspace `workflow.py web` leaves (the exact package of the site's play/ build). The staged copy gets the
lab autoload WfPacks and boot scene (lab/studies/progressive-delivery/godot/), one patched line in session.gd (a perspective switch
waits for its packs), and export presets for the core pack (everything except the packs' resources) and one pack each for the ship,
the walk's character and the spacewalk's suit and drone. Each pack is then rewritten to hold only its own imported resources (Godot's
pack export adds the autoload scripts and caches, which the core already has), so its name, a hash of its bytes, changes only with its
content. --edit-script changes one printed string in the boot script, to measure what
a code fix costs a returning visitor. The result is <out>/site (the site with play/ replaced by the split build) and <out>/split.json.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import web_play  # noqa: E402
import pck  # noqa: E402

SWITCH_LINE = 'get_tree().change_scene_to_file.call_deferred(SCENES[to])'
SWITCH_PATCH = 'WfPacks.switch_to(SCENES[to], to)'
INTERIOR_CHARACTERS = ('newcomer',)
SHIP = 'res://generated/wayfarer_docked.glb'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def groups(project):
    chars = sorted(p for p in (project / 'generated/characters').iterdir()
                   if p.suffix in ('.glb', '.png', '.jpg') and not p.name.endswith('.import'))
    res = lambda p: 'res://' + p.relative_to(project).as_posix()
    interior = [res(p) for p in chars if p.stem.startswith(INTERIOR_CHARACTERS)]
    eva = [res(p) for p in chars if p.stem.startswith('eva_')]
    other = [res(p) for p in chars if res(p) not in interior + eva]
    return {'ship': ['res://generated/wayfarer_docked.glb'], 'interior': interior, 'eva': eva}, other


def uids(project, resources):
    """uid://... -> res:// path of a pack's resources (from their .import files): the core's UID cache lacks them, so WfPacks registers
    them when it mounts the pack."""
    out = {}
    for r in resources:
        m = re.search(r'^uid="(uid://[^"]+)"', (project / (r[len('res://'):] + '.import')).read_text(), re.M)
        if m:
            out[m.group(1)] = r
    return out


def preset(index, name, filter_, files, template, shell, include):
    listed = ', '.join(f'"{f}"' for f in files)
    return f'''[preset.{index}]

name="{name}"
platform="Web"
runnable={'true' if index == 0 else 'false'}
dedicated_server=false
custom_features=""
export_filter="{filter_}"
export_files=PackedStringArray({listed})
include_filter="{include}"
exclude_filter=""
export_path=""
encryption_include_filters=""
encryption_exclude_filters=""
encrypt_pck=false
encrypt_directory=false

[preset.{index}.options]

custom_template/debug=""
custom_template/release="{template}"
variant/extensions_support=false
variant/thread_support=false
vram_texture_compression/for_desktop=true
vram_texture_compression/for_mobile=false
html/export_icon=false
html/custom_html_shell="{shell}"
html/head_include=""
html/canvas_resize_policy=2
html/focus_canvas_on_start=true
html/experimental_virtual_keyboard=false
progressive_web_app/enabled=false

'''


def godot(tools, project, *args, log):
    with open(log, 'w') as f:
        r = subprocess.run([str(tools['editor']), '--headless', '--path', str(project), *args], stdout=f, stderr=subprocess.STDOUT,
                           timeout=3600)
    text = Path(log).read_text(errors='replace')
    if r.returncode or 'ERROR:' in text:
        raise RuntimeError(f'godot {args[:2]} failed, see {log}:\n' + '\n'.join(text.splitlines()[-15:]))
    return text


def imported_path(project, resource):
    text = (project / (resource[len('res://'):] + '.import')).read_text()
    return re.search(r'^path="(res://\.godot/imported/[^"]+)"', text, re.M).group(1)


def reimport_ship(tools, project, logs, options):
    """Re-import the ship with changed importer options and compare the new scene with the production one node by node."""
    target = imported_path(project, SHIP)
    file = project / target[len('res://'):]
    before = file.stat().st_size
    original = logs.parent / 'work' / ('original_' + file.name)
    shutil.copy2(file, original)
    shutil.copy2(HERE / 'godot/compare.gd', project / 'lab_packs/compare.gd')
    settings = project / (SHIP[len('res://'):] + '.import')
    text = settings.read_text()
    for key, value in options.items():
        line = re.compile(rf'^{re.escape(key)}=.*$', re.M)
        if not line.search(text):
            raise ValueError(f'{settings.name}: no importer option {key}')
        text = line.sub(f'{key}={value}', text)
    settings.write_text(text)
    for stale in file.parent.glob(file.stem + '.*'):
        stale.unlink()
    godot(tools, project, '--editor', '--import', log=logs / 'reimport.log')
    text = godot(tools, project, '--script', 'res://lab_packs/compare.gd', '--', str(original), target, log=logs / 'compare.log')
    compared = json.loads(next(l for l in text.splitlines() if l.startswith('WF_COMPARE '))[len('WF_COMPARE '):])
    original.unlink()
    (project / 'lab_packs/compare.gd').unlink()
    return {'file': target, 'options': options, 'bytes_before': before, 'bytes_after': file.stat().st_size, 'compare': compared}


def stage(project, work, edit_script):
    stage_dir = work / 'godot'
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    shutil.copytree(project, stage_dir, symlinks=True)
    shutil.copytree(HERE / 'godot', stage_dir / 'lab_packs', ignore=shutil.ignore_patterns('compare.gd'))
    if edit_script:
        boot = stage_dir / 'lab_packs/boot.gd'
        boot.write_text(boot.read_text().replace('"Loading the ship…"', '"Loading the ship (edited)…"'))
    session = stage_dir / 'scripts/session.gd'
    text = session.read_text()
    if text.count(SWITCH_LINE) != 1:
        raise ValueError('session.gd: the switch line to patch is not there exactly once')
    session.write_text(text.replace(SWITCH_LINE, SWITCH_PATCH))
    settings = stage_dir / 'project.godot'
    text = settings.read_text()
    main = 'run/main_scene="res://scenes/excursion.tscn"'
    if main not in text or '[autoload]\n' not in text:
        raise ValueError('project.godot: main scene or autoload section not as expected')
    text = text.replace(main, 'run/main_scene="res://lab_packs/boot.tscn"')
    text = text.replace('[autoload]\n', '[autoload]\n\nWfPacks="*res://lab_packs/packs.gd"\n', 1)
    settings.write_text(text)
    return stage_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project', required=True, type=Path)
    ap.add_argument('--site', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--ship-import', action='append', default=[], metavar='OPTION=VALUE',
                    help='re-import the ship with this importer option (e.g. meshes/ensure_tangents=false)')
    ap.add_argument('--edit-script', action='store_true')
    ap.add_argument('--tag', default='split')
    a = ap.parse_args()
    tools = web_play.toolchain(False)
    work = a.out / 'work'
    logs = a.out / 'logs'
    for d in (work, logs):
        d.mkdir(parents=True, exist_ok=True)
    project = stage(a.project.resolve(), work, a.edit_script)
    pack_files, unassigned = groups(project)
    record = {'tag': a.tag, 'project': str(a.project), 'groups': pack_files, 'unassigned_characters': unassigned,
              'ship_import': a.ship_import, 'edit_script': a.edit_script}
    godot(tools, project, '--editor', '--import', log=logs / 'import.log')
    if a.ship_import:
        record['reimported'] = reimport_ship(tools, project, logs, dict(o.split('=', 1) for o in a.ship_import))
    include = 'generated/*.json, generated/characters/*.json, lab_packs/*.json'
    heavy = [f for files in pack_files.values() for f in files]
    shell = ROOT / 'web/play/shell.html'
    presets = preset(0, 'Web', 'exclude', heavy, tools['web'], shell, include)
    for i, (name, files) in enumerate(pack_files.items(), start=1):
        presets += preset(i, f'pack-{name}', 'resources', files, tools['web'], shell, '')
    (project / 'export_presets.cfg').write_text(presets)
    export = work / 'export'
    if export.exists():
        shutil.rmtree(export)
    (export / 'packs').mkdir(parents=True)
    index = {'packs': {}}
    for name in pack_files:
        raw = export / 'packs' / f'{name}.pck'
        godot(tools, project, '--export-pack', f'pack-{name}', str(raw), log=logs / f'export-{name}.log')
        owned = pck.payload(raw, lambda p: p.startswith('res://.godot/imported/') or p.endswith('.import'))
        pck.write(raw.with_suffix('.payload'), owned, raw)
        named = f'{name}-{sha(raw.with_suffix(".payload"))[:12]}.pck'
        raw.with_suffix('.payload').rename(export / 'packs' / named)
        raw.unlink()
        index['packs'][name] = {'file': named, 'bytes': (export / 'packs' / named).stat().st_size, 'uids': uids(project, pack_files[name])}
    (project / 'lab_packs/packs.json').write_text(json.dumps(index, indent=1))
    godot(tools, project, '--export-release', 'Web', str(export / 'wayfarer.html'), log=logs / 'export-core.log')
    site = a.out / 'site'
    if site.exists():
        shutil.rmtree(site)
    shutil.copytree(a.site, site, symlinks=True, ignore=shutil.ignore_patterns('play'))
    play = site / 'play'
    shutil.copytree(a.site / 'play', play, ignore=shutil.ignore_patterns('walk-*', 'engine-*'))
    packs_dir = export / 'packs'
    shutil.move(str(packs_dir), str(work / 'packs'))
    files = web_play.content_named(export, play)
    shutil.copytree(work / 'packs', play / 'packs')
    shutil.move(str(work / 'packs'), str(export / 'packs'))
    shell = play / files['html']
    anchor = '  const engine = new Engine(GODOT_CONFIG);\n'
    html = shell.read_text()
    if html.count(anchor) != 1:
        raise ValueError('shell: engine construction line not found')
    script = (HERE / 'web/packs.js').read_text().replace('LAB_PACK_FILES', json.dumps({k: v['file'] for k, v in index['packs'].items()}))
    shell.write_text(html.replace(anchor, anchor + script))
    play_json = json.loads((play / 'play.json').read_text())
    play_json['entry'] = files['html']
    (play / 'play.json').write_text(json.dumps(play_json, indent=1))
    record['core'] = {'file': files['pck'], 'bytes': (play / files['pck']).stat().st_size}
    record['engine'] = {k: files[k] for k in ('js', 'wasm')}
    record['packs'] = index['packs']
    record['entry'] = files['html']
    contents = {'core': pck.entries(play / files['pck'])['files']}
    for name, p in index['packs'].items():
        contents[name] = pck.entries(play / 'packs' / p['file'])['files']
    record['contents'] = {k: {'files': len(v), 'bytes': sum(f['size'] for f in v.values())} for k, v in contents.items()}
    (a.out / 'contents.json').write_text(json.dumps(contents, indent=1))
    (a.out / 'split.json').write_text(json.dumps(record, indent=1))
    print(json.dumps({k: record[k] for k in ('core', 'packs', 'contents', 'entry')}, indent=1))


if __name__ == '__main__':
    main()
