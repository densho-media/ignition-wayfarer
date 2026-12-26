"""stage.py <staged project of a web build> <project>: a copy of the built Godot project with this checkout's scripts, scenes and shaders, imported.
Run again after a script change: only what differs is copied."""
import json, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(os.environ.get('TREE', Path(__file__).resolve().parents[3]))
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src')]
import web_play

built, project = Path(sys.argv[1]), Path(sys.argv[2])
if not project.exists():
    shutil.copytree(built, project)
KEPT = ('.godot', 'generated', 'export_presets.cfg')
for source in (ROOT / 'godot').rglob('*'):
    inside = source.relative_to(ROOT / 'godot')
    if source.is_file() and inside.parts[0] not in KEPT and source.suffix not in ('.import', '.uid'):
        target = project / inside
        if not target.exists() or target.read_bytes() != source.read_bytes():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
characters = project / 'generated/characters'
lighter = (ROOT / 'tools/suit_surface.py').exists() and not (project / 'generated/.lighter_suit').exists()
if lighter:
    import suit_surface
    for old in characters.glob('eva_instructor*'):
        old.unlink()
    suit_surface.convert(built / 'generated/characters/eva_instructor.glb', characters / 'eva_instructor.glb')
    suit_surface.stage_import_settings(characters)
    (project / 'generated/.lighter_suit').touch()
fittings = ROOT / 'src/wayfarer/corridor_fittings.py'
if fittings.exists():
    subprocess.run([sys.executable, str(fittings), str(project / 'generated')], check=True, stdout=subprocess.DEVNULL)
lists = Path(os.environ.get('LISTS', ''))
if lists.is_file():
    seen = json.loads(lists.read_text())
    seen['ship'] = json.loads((project / 'generated/manifest_docked.json').read_text())['files']['wayfarer_docked.glb']
    seen.pop('eva', None)
    (project / 'generated/seen_lists.json').write_text(json.dumps(seen, separators=(',', ':')))
tools = web_play.toolchain(True)
log = subprocess.run([str(tools['editor']), '--headless', '--path', str(project), '--editor', '--import'], capture_output=True, text=True, timeout=300)
wrong = [line for line in (log.stdout + log.stderr).splitlines() if 'ERROR' in line]
print('\n'.join(wrong[:20]) or 'imported')
split = web_play.pack_resources(project)
(project / 'export_presets.cfg').write_text(web_play.export_presets(tools, ROOT / 'web/play/shell.html', split))
