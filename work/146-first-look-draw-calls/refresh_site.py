"""Copy a built site and rebuild only its first look from the working tree's web/explore and tools/explore_preview.py.
    python3 refresh_site.py <built site> <new site>
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import explore_preview
import web_export

source, target = Path(sys.argv[1]), Path(sys.argv[2])
shutil.rmtree(target, ignore_errors=True)
shutil.copytree(source, target, symlinks=True)
for name in ('explore.js', 'batch.js', 'explore.css'):
    shutil.copy2(ROOT / 'web/explore' / name, target / 'explore' / name)
for stale in (target / 'explore/model').glob('*.glb'):
    stale.unlink()
result = explore_preview.build(target, web_export.CACHE, web_export.three_package())
print(json.dumps({'problems': result['problems'], 'wire_gzip_bytes': result['wire_gzip_bytes'], 'loads': len(result['loads'])}))
