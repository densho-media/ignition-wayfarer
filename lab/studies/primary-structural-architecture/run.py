"""Run one archived PSA tool from the frozen workspace, unchanged, with the pinned git files (issue #34).

    python3 lab/studies/primary-structural-architecture/run.py phase4/transient4.py results/p3_closure/<closure>.json [args]

The tool runs in the PSA folder (PSA_ROOT, default frozen/work/primary-structural-architecture), as it did on its branch."""
import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import psa_env  # noqa: E402

if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    root = psa_env.install(); os.chdir(root)
    script = root / sys.argv[1]
    sys.argv = [str(script)] + sys.argv[2:]
    sys.path.insert(0, str(script.parent))
    runpy.run_path(str(script), run_name='__main__')
