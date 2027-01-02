"""Fingerprint of the ship's operating-point inputs, for cached study results.

Every authoritative input of the operating point (mass, propellant, thrust): the parameters, the WSI architecture ledger and its bodies,
structure, hardening and deviation records, and the code that combines them. A cached study result that uses the operating point records
fingerprint() and is stale when it differs (owner 2026-12-04: a changed WSI ledger must invalidate dependent calculations). Kept apart from
operating_point.py so that adding the guard does not itself invalidate evidence that hashes that module's source.
"""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT_FILES = ('data/wayfarer_3d.toml', 'src/wayfarer/operating_point.py', 'src/wayfarer/architecture.py', 'src/wayfarer/first_ignition.py',
               'src/wayfarer/thermal_budget.py', 'src/wayfarer/ship_record.py')
INPUT_DIRS = ('data/architecture',)


def input_paths(root=ROOT):
    root = Path(root)
    return [root/f for f in INPUT_FILES]+sorted(f for d in INPUT_DIRS for f in (root/d).rglob('*') if f.is_file())


def fingerprint(root=ROOT):
    h = hashlib.sha256()
    for f in input_paths(root):
        h.update(str(f.relative_to(root)).encode()+b'\0'+f.read_bytes())
    return h.hexdigest()[:16]
