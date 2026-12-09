"""One way to rebuild an analysed PSA case: a closure (sections) + a WSI configuration (pinned PSA placement or a psa-input/1 body
snapshot read from a commit) + the structural build options (deck_shift, mru_lanes). Every Phase III/IV consumer uses it, so a
result is reproducible from the closure file and the stamped revisions alone.
"""
import json
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import closure3 as c3  # noqa: E402
import matlib3  # noqa: E402,F401
import model3 as m3  # noqa: E402
import wsi_bodies as wb  # noqa: E402


def load_case(path, ref=None, bodies=None, bodies_ref=None, build=None, n=3):
    """Returns (closure dict, Build3, depletion history, build options). Build options: the closure's own `build` record, then the
    caller's overrides. A snapshot's deck_shift_m must equal the structure's deck_shift (else InterfaceError)."""
    d = json.loads(Path(path).read_text())
    sn = d.get('snapshot') or {}
    if bodies is None and sn.get('body_snapshot'):
        bodies, bodies_ref = sn['body_snapshot'], sn.get('read_from')     # a closure made on a snapshot rebuilds on the same one
    hs = wb.load_body_snapshot(bodies, bodies_ref) if bodies else wb.history(n, ref=ref)
    bkw = dict(d.get('build') or {}); bkw.update({k: v for k, v in (build or {}).items() if v is not None})
    ds = hs[0]['cfg'].get('snapshot', {}).get('deck_shift_m')
    if ds is not None and abs(ds - bkw.get('deck_shift', 0.0)) > 1e-6:
        raise wb.InterfaceError(f"snapshot deck_shift_m {ds} != structure deck_shift {bkw.get('deck_shift', 0.0)}: incompatible geometry")
    for s in hs:
        s['cfg'].setdefault('parts', s['cfg']['bodies'])
    c3.THRUST_AT = d.get('thrust_at', 'noz')
    b = m3.Build3(d['concept'], hs[0]['cfg'], deck=d['deck'], rotor=d['rotor'], guide_ring=d['guide_ring'], mats=d['mats'], **bkw)
    for g, s in d['sections'].items():
        if g in b.sec:
            b.sec[g].update(s)
    b.update_sections()
    if d.get('hardening'):
        # WSI production hardening at a fixed WSI commit (phase4/harden4.py); sized hardening groups come back from the closure
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'phase4')); import harden4
        harden4.apply(b, d['hardening']['ref'], opts=d['hardening'].get('options'))
        for g, s in d['sections'].items():
            if (g.startswith('hard:') or g.endswith('-hp')) and g in b.sec:
                b.sec[g].update(s)
        b.update_sections()
    return d, b, hs, bkw


def provenance(d, hs, ref=None, bodies_ref=None, bkw=None):
    """Exact revisions: WSI sha + config id + frame (+ snapshot commit), PSA code sha and whether the tree was clean."""
    sn = hs[0]['cfg'].get('snapshot') or {}
    if sn.get('body_snapshot'):
        st = dict(wb.stamp(None), wsi_sha=sn['wsi_sha'], wsi_config_id=sn['wsi_config_id'], wsi_sources=None, body_snapshot=sn['body_snapshot'],
                  body_snapshot_commit=(wb.resolve(bodies_ref) if bodies_ref else None), interface=wb.BODY_SCHEMA, frame=sn.get('frame'),
                  production_spec_sha=sn.get('production_spec_sha'), production_pin=sn.get('production_pin'))
    else:
        st = dict(wb.stamp(ref), frame='psa-placement (WSI frame)')
    st['build'] = bkw or {}
    return st
