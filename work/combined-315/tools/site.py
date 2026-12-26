"""site.py <project> <site> [packs from another site's play folder]: the project's web export as <site>/play, with a release.json for the bench."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(os.environ.get('TREE', Path(__file__).resolve().parents[3]))
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src')]
import web_play

project, site = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
work = Path(tempfile.mkdtemp(prefix='site_', dir=site.parent))
godot = str(web_play.toolchain(True)['editor'])


def step(name, command, timeout=600):
    log = work / f'{name}.log'
    with open(log, 'w') as out:
        if subprocess.run(command, stdout=out, stderr=subprocess.STDOUT, timeout=timeout).returncode:
            sys.exit(f'{name} failed\n{log.read_text()[-1500:]}')


tools = web_play.toolchain(True)
if len(sys.argv) > 3:
    packs = {name: Path(sys.argv[3]) / p['file'] for name, p in json.loads((project / 'generated/packs.json').read_text())['packs'].items()}
else:
    (work / 'packs').mkdir()
    packs = {name: work / 'packs' / file for name, file in web_play.export_packs(godot, project, work / 'packs', step, tools).items()}
(work / 'web').mkdir()
step('web', [godot, '--headless', '--path', str(project), '--export-release', 'Web', str(work / 'web/wayfarer.html')])
web_play.reuse_deleted_graphics_names(work / 'web/wayfarer.js')
shutil.rmtree(site, ignore_errors=True)
(site / 'play').mkdir(parents=True)
files = web_play.content_named(work / 'web', site / 'play', packs)
shutil.copy2(ROOT / 'web/play/sound.js', site / 'play/sound.js')
if (ROOT / 'godot/scripts/trial_page.gd').exists():
    here = Path(__file__).resolve().parent
    (site / 'play/phone-test.js').write_text((here / 'probe.js').read_text() + (here / 'phone_session.js').read_text())
sizes = {p.name: p.stat().st_size for p in sorted((site / 'play').iterdir())}
(site / 'release.json').write_text(json.dumps({'commit': 'scratch', 'experiences': {'play': {'page': 'play/' + files['html']}}}))
print(json.dumps({'page': files['html'], 'bytes': sum(sizes.values()), 'files': sizes}, indent=1))
shutil.rmtree(work)
