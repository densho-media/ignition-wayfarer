"""Shared loader: the scripts here run the archived PSA Phase IV tooling unchanged.

The PSA study is archived on branch claude/cloud/primary-structural-architecture (d6c7861); this study does not copy it. Check that
commit out (a git worktree is enough), set PSA_ROOT to its work/primary-structural-architecture folder and run each script from there:

    git worktree add ../psa d6c7861 && cd ../psa/work/primary-structural-architecture
    PSA_ROOT=$PWD python3 <this repo>/lab/studies/mat2-evidence/scripts/<script>.py <closure json>

Needs numpy and scipy. The hardened closures rebuild the WSI hardening from WSI commit 53c7a74 (branch
claude/cloud/wayfarer-systems-integration), which must be fetched into the same repository.
"""
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get('PSA_ROOT', '.')).resolve()
for sub in ('phase2', 'phase3', 'phase4'):
    sys.path.insert(0, str(ROOT/sub))
os.chdir(ROOT)
OUT = Path(__file__).resolve().parents[1]/'results'

import case3 as cs3  # noqa: E402,F401
import failsafe3 as fs  # noqa: E402,F401
import analysis as an  # noqa: E402,F401
import matlib3  # noqa: E402,F401


def load(closure):
    d, b, hs, bkw = cs3.load_case(closure, None, None, None, {}, n=3)
    st = cs3.provenance(d, hs, None, None, bkw)
    st['closure'] = Path(closure).name
    return d, b, hs, st
