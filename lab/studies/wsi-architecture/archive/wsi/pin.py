"""Research pin: the ISSA / PSA / WSI workspaces are Track R history built on the production baseline before the WSI-1.0 promotion.
They keep running against that baseline (data/ and src/ at PIN, extracted once into .prod_pin/), never against the promoted model,
so they are not a second authority for the current ship and their results stay reproducible.

Import this before anything that imports the production pure modules (wsi/common.py does)."""
import importlib.machinery
import subprocess
import sys
from pathlib import Path

PIN = '6b863dd'                     # branch state after the radiator correction + reconciliation, before production promotion
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = HERE.parent/'.prod_pin'/PIN
LIVE = [ROOT/'src/wayfarer', ROOT/'src/wayfarer/components', ROOT/'src/wayfarer/build']
PINNED = [CACHE/p.relative_to(ROOT) for p in LIVE]
# workspace modules win over production modules of the same name (WSI common.py vs production build/common.py)
OWN = {q.stem for d in (HERE, ROOT/'work/ship-systems-architecture/integration3d', ROOT/'work/primary-structural-architecture/phase2',
                        ROOT/'work/primary-structural-architecture/phase3') if d.exists() for q in d.glob('*.py')}


def _extract():
    if (CACHE/'data/wayfarer_3d.toml').exists():
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    arc = subprocess.run(['git', 'archive', PIN, 'data', 'src'], cwd=ROOT, check=True, capture_output=True).stdout
    subprocess.run(['tar', '-x', '-C', str(CACHE)], input=arc, check=True)


class _Finder:
    """Any module that lives in the production source tree is loaded from the pinned copy instead."""
    @classmethod
    def find_spec(cls, name, path=None, target=None):
        if '.' in name or name in OWN or name in sys.stdlib_module_names:
            return None
        if not any((d/f'{name}.py').exists() or (d/name/'__init__.py').exists() for d in LIVE+PINNED):
            return None
        return importlib.machinery.PathFinder.find_spec(name, [str(p) for p in PINNED])


_extract()
if not any(isinstance(f, type) and f is _Finder for f in sys.meta_path):
    sys.meta_path.insert(0, _Finder)
for p in PINNED:
    if str(p) not in sys.path:
        sys.path.append(str(p))


# Workspace code that passes the live repository root (PSA configs.S: spec.load(ROOT)) must also read the pinned data, not the promoted
# data/wayfarer_3d.toml (PSA rejected snapshot 9c94eaf: nine production bodies came out in the promoted frame).
import spec as _spec                # the pinned spec (the finder above loads it from CACHE)
_load = _spec.load


def _pinned_load(root=None):
    if root is None or Path(root).resolve() == ROOT:
        root = CACHE
    return _load(root)


_spec.load = _pinned_load
SPEC_SHA = subprocess.run(['git', 'rev-parse', f'{PIN}:data/wayfarer_3d.toml'], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
