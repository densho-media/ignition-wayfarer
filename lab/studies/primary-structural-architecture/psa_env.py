"""Run the archived PSA Phase II-IV tools from this repository alone, without the retired development branches (issue #34).

`frozen/` is the PSA workspace as it stood on branch claude/cloud/primary-structural-architecture at d6c7861, laid out as that commit's
repository root, so the archived code runs byte for byte unchanged: `frozen/work/primary-structural-architecture/` holds the tools,
data, pinned WSI snapshots and the closures and member exports the structural studies read, and `frozen/src/wayfarer/` plus
`frozen/data/` hold the production modules and data at d6c7861 that the tools import (the PSA base, not today's main).

The tools read a few more files with `git show <commit>:<path>` from WSI branch commits (the hardening at 53c7a74, the default WSI
configuration at 2bc640a). Those files are copied into `pins/<full sha>/<path>`; install() answers `git show` and
`git rev-parse --verify` for pinned commits from there and passes every other git call through unchanged. ARCHIVE_MANIFEST.json in each
folder records the source commit, path and sha256 of every file.

    import psa_env; psa_env.install()      # before importing the archived tools; sets PSA_ROOT unless it is already set
"""
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
FROZEN = HERE / 'frozen'
PSA_ROOT = FROZEN / 'work' / 'primary-structural-architecture'
PINS = HERE / 'pins'
_run, _check_output = subprocess.run, subprocess.check_output


def _full(ref):
    ref = ref.split('^')[0]
    hits = [p.name for p in PINS.iterdir() if p.is_dir() and len(ref) >= 7 and p.name.startswith(ref)] if PINS.is_dir() else []
    return hits[0] if len(hits) == 1 else None


def pinned(args):
    """The bytes a pinned git call returns, or None to run git."""
    if not isinstance(args, (list, tuple)) or not args or os.path.basename(str(args[0])) != 'git':
        return None
    a = [str(x) for x in args[1:]]
    while len(a) >= 2 and a[0] == '-C':
        a = a[2:]
    if len(a) == 2 and a[0] == 'show' and ':' in a[1]:
        ref, path = a[1].split(':', 1); sha = _full(ref)
        f = PINS / sha / path if sha else None
        return f.read_bytes() if f and f.is_file() else None
    if a[:1] == ['rev-parse'] and '--verify' in a:
        sha = _full(a[-1])
        return (sha + '\n').encode() if sha else None
    return None


def _out(data, kw):
    return data.decode() if (kw.get('text') or kw.get('universal_newlines') or kw.get('encoding')) else data


def run(args, *a, **kw):
    data = pinned(args)
    if data is None:
        return _run(args, *a, **kw)
    out = _out(data, kw) if kw.get('capture_output') or kw.get('stdout') == subprocess.PIPE else None
    return subprocess.CompletedProcess(args, 0, out, _out(b'', kw) if out is not None else None)


def check_output(args, *a, **kw):
    data = pinned(args)
    return _check_output(args, *a, **kw) if data is None else _out(data, kw)


def install():
    os.environ.setdefault('PSA_ROOT', str(PSA_ROOT))
    subprocess.run, subprocess.check_output = run, check_output
    return Path(os.environ['PSA_ROOT']).resolve()
