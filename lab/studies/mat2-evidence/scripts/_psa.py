"""Shared loader: the scripts here run the archived PSA Phase IV tooling unchanged.

The PSA study (branch claude/cloud/primary-structural-architecture @ d6c7861) is archived in lab/studies/primary-structural-architecture
(issue #34): its frozen/ tree is that commit's workspace, and its pins/ answer the tools' `git show` of the WSI hardening (53c7a74) and
the WSI default configuration (2bc640a). No branch, worktree or fetch is needed; PSA_ROOT overrides the archive:

    python3 lab/studies/mat2-evidence/scripts/<script>.py results/p3_closure/<closure json>   # from the repository root

Needs numpy and scipy. The scripts run in the PSA folder, so closure paths are relative to it.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'primary-structural-architecture'))
import psa_env  # noqa: E402
ROOT = psa_env.install()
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
