"""WSI working configuration (WSI-0.1, work/wayfarer-systems-integration/results/wsi_config.json + the ledger rows of wsi_cp1.json on
the WSI branch, read only) as PSA rigid bodies, in the same body format as c11.config, so model3 / run3 / stab3 run on it unchanged.

  vessels   wsi tanks.vessels (x range, R, az, a, loaded_t, fill); tankage category shared by a(L+a); mission = loaded x mission/loaded
  rows      wsi ledger rows NEW / REPLACEMENT / HISTORICAL (moved) / PAYLOAD, placed with c11.ROWS; SSI items from wsi equipment + mounts
  historical production dry parts (mass_model, the 150 t line and production tankage removed), forward parts moved by the WSI stretch
  excluded  STRUCTURE (provisional) rows: PSA builds the structure in the FE model
Gaps found in WSI-0.1 (reported to WSI): equipment cg of the farm vessels, cryocoolers and the Brow translation are still at the C1.1
positions (x 136.3 / 164.3 / 168.7) although the farm is stretched to x 186.66; PSA places the cryo stations at the farm forward
end + 1.0 m (the C1.1 rule) and takes vessels and Brow from the tanks / dimensions blocks.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent / 'phase2'))
import c11  # noqa: E402

WSI_DIR = 'work/wayfarer-systems-integration/results'
# Snapshot interface (owner 2026-12-02): PSA consumes immutable, versioned WSI snapshots. A snapshot is a commit (never a moving
# branch head); its full sha and the config id are stamped into every result. The pin below is only the default; any WSI
# configuration that passes validate() runs through the same interface (env PSA_WSI_REF or the ref argument).
WSI_PIN = '2bc640a12e68c57c0bb3964099e191f78e1560ef'
REQUIRED = ('id', 'dimensions', 'propellant', 'tanks', 'equipment', 'mounts', 'mission', 'mass')
VESSEL_KEYS = ('id', 'x', 'R', 'az', 'a', 'loaded_t', 'fill', 'species')
MASS_TOL_T = 0.5
PLACED_CATS = ('NEW', 'REPLACEMENT', 'HISTORICAL (moved)', 'PAYLOAD')       # rows PSA places with c11.ROWS (WSI-0.1 schema)
OTHER_CATS = ('HISTORICAL', 'STRUCTURE (provisional)', 'TANKAGE', 'PROPELLANT', 'CARRIED')   # production parts, structure, tanks
WSI_BRANCH = 'origin/claude/cloud/wayfarer-systems-integration'   # kept only to recognise legacy in-memory injection (see wsi())
BODY_SCHEMA = 'psa-input/1'
_W = {}


class InterfaceError(ValueError):
    """Incompatible or stale WSI interface data: rejected, never silently combined."""


def resolve(ref=None):
    import os
    ref = ref or os.environ.get('PSA_WSI_REF') or WSI_PIN
    try:
        sha = subprocess.check_output(['git', 'rev-parse', '--verify', f'{ref}^{{commit}}'], cwd=c11.ROOT, text=True,
                                      stderr=subprocess.DEVNULL).strip()
    except subprocess.CalledProcessError:
        raise InterfaceError(f'WSI snapshot {ref!r} not found (fetch the WSI branch first)')
    return sha


def validate(W, CP, sha):
    miss = [k for k in REQUIRED if k not in W]
    if miss:
        raise InterfaceError(f'WSI {sha[:7]}: config lacks {miss}')
    for v in W['tanks'].get('vessels', []):
        if any(k not in v for k in VESSEL_KEYS):
            raise InterfaceError(f'WSI {sha[:7]}: vessel {v.get("id")} lacks {[k for k in VESSEL_KEYS if k not in v]}')
    rows = [r for r in CP['ledger']['rows'] if r['t'] > 0]
    cats = sorted({r['cat'] for r in rows} - set(PLACED_CATS) - set(OTHER_CATS))
    if cats:
        raise InterfaceError(f'WSI {sha[:7]}: ledger categories {cats} have no PSA placement path (WSI places them: publish a psa-input body snapshot)')
    unknown = sorted({r['item'] for r in rows if r['cat'] in PLACED_CATS and r['cat'] != 'PAYLOAD' and r['item'] not in c11.ROWS})
    if unknown:
        raise InterfaceError(f'WSI {sha[:7]}: ledger rows with no PSA placement rule {unknown} (WSI placement owns them; publish a psa-input body snapshot)')
    eq = {i['id'] for i in W['equipment']}
    for r in rows:
        rule = c11.ROWS.get(r['item'], {})
        missing = [x for x in rule.get('sid', ()) if x not in eq]
        if missing:
            raise InterfaceError(f'WSI {sha[:7]}: row {r["item"][:40]!r} refers to equipment {missing} absent from this snapshot '
                                 '(renamed or re-placed by WSI: publish a psa-input body snapshot)')
    if 'STRUCTURE (provisional)' not in W['mass']['by_category_t']:
        raise InterfaceError(f'WSI {sha[:7]}: mass ledger has no provisional structure line to replace')


def wsi(ref=None):
    if ref is None and WSI_BRANCH in _W:
        # legacy WSI loop injection (final.py inject(): an uncommitted iterate held in memory). Accepted, but labelled as such in every
        # stamp; register_snapshot() is the supported way to run an iterate.
        W, CP, tag = _W[WSI_BRANCH]; return W, CP, f'INJECTED:{tag}'
    if ref in _W:
        return _W[ref]
    sha = resolve(ref)
    if sha not in _W:
        get = lambda n: json.loads(subprocess.check_output(['git', 'show', f'{sha}:{WSI_DIR}/{n}'], cwd=c11.ROOT))
        W, CP = get('wsi_config.json'), get('wsi_cp1.json'); validate(W, CP, sha)
        _W[sha] = (W, CP, sha); check_mass(sha)
    return _W[sha]


def register_snapshot(tag, W, CP):
    """An uncommitted WSI iterate (the coupled loop) under an explicit tag: validated like a commit, stamped 'ITERATE:<tag>'."""
    key = f'ITERATE:{tag}'; validate(W, CP, key); _W[key] = (W, CP, key); check_mass(key)
    return key


def check_mass(ref):
    """The PSA body set must reproduce the snapshot's departure mass less its provisional structure line, or the snapshot is rejected."""
    W, CP, sha = _W[ref]; want = W['mass']['departure_t']-W['mass']['by_category_t']['STRUCTURE (provisional)']
    got = sum(b['m'] for b in config(1.0, True, ref)['bodies'])/1e3
    if abs(got-want) > MASS_TOL_T:
        _W.pop(ref, None)
        raise InterfaceError(f'WSI {str(sha)[:16]}: PSA bodies {got:,.1f} t do not reproduce the snapshot {want:,.1f} t '
                             f'(difference {got-want:+,.1f} t): rejected, not combined')


def load_body_snapshot(path, ref=None):
    """Preferred interface (proposed to WSI 2026-12-02): WSI publishes the placed rigid bodies per depletion state, schema psa-input/1:
    {schema, config_id, source_sha (the WSI commit that generated it), thrust_N, farm_x, brow_x, ship_length_m,
     states: [{left, bodies: [{name, m, c[3], I[3x3], kind, owner, cls, ...placement keys}]}]}.
    Read from a commit (ref) when given, so the snapshot is immutable; PSA then needs no placement rules of its own."""
    raw = (subprocess.check_output(['git', 'show', f'{resolve(ref)}:{path}'], cwd=c11.ROOT) if ref else (Path(path) if Path(path).exists() else Path(c11.ROOT)/path).read_bytes())
    S = json.loads(raw)
    if S.get('schema') != BODY_SCHEMA:
        raise InterfaceError(f'{path}: schema {S.get("schema")!r}, expected {BODY_SCHEMA}')
    if S.get('frame') != 'wsi-research' or not S.get('production_spec_sha'):
        raise InterfaceError(f"{path}: frame {S.get('frame')!r} / production_spec_sha {S.get('production_spec_sha')!r}: "
                             "psa-input/1 requires frame 'wsi-research' and the production spec blob sha (agreed with WSI 2026-12-02)")
    for k in ('config_id', 'source_sha', 'thrust_N', 'farm_x', 'brow_x', 'states'):
        if k not in S:
            raise InterfaceError(f'{path}: missing {k}')
    hs = []
    for st in S['states']:
        bodies = []
        for q in st['bodies']:
            q = dict(q); q['c'] = np.array(q['c'], float); q['I'] = np.array(q['I'], float)
            for k in ('x', 'az'):
                if isinstance(q.get(k), list):
                    q[k] = tuple(q[k])
            bodies.append(q)
        cfg = dict(name=S['config_id'], id=f"{S['config_id']} (WSI {S['source_sha'][:7]})", bodies=bodies, parts=bodies, thrust=S['thrust_N'],
                   farm=tuple(S['farm_x']), brow=tuple(S['brow_x']), left=st['left'], ship_length_m=S.get('ship_length_m'),
                   snapshot=dict(wsi_sha=S['source_sha'], wsi_config_id=S['config_id'], body_snapshot=str(path), read_from=ref, deck_shift_m=S.get('deck_shift_m'), frame=S['frame'],
                                     production_spec_sha=S['production_spec_sha'], production_pin=S.get('production_pin')))
        M = sum(b['m'] for b in bodies); hs.append(dict(left=st['left'], M_kg=M, a=S['thrust_N']/M, cfg=cfg))
    # frame check: rotor bodies hang on a ring key, so their centre must sit on that ring station of the structure PSA analyses
    # (a body in another frame, e.g. the centred production frame, would be silently moved by the FE attach)
    import model3
    ring_x = dict(zip('AB', model3.RING_X))
    for h in hs:
        for q in h['cfg']['bodies']:
            if q.get('kind') == 'rotor' and q.get('ring') in ring_x and abs(float(q['c'][0]) - ring_x[q['ring']]) > 0.5:
                raise InterfaceError(f"{path}: rotor body {q['name']!r} centre X {float(q['c'][0]):.2f} is not on ring {q['ring']} "
                                     f"(X {ring_x[q['ring']]:.2f}): mixed reference frames in one snapshot")
    full = [h for h in hs if h['left'] == 1.0]
    if not full:
        raise InterfaceError(f'{path}: no departure state (left = 1.0)')
    if 'departure_t' in S and 'structure_line_t' in S:
        # bodies PSA does not own must reproduce the WSI ledger: departure minus its provisional structure line (PSA's non-FE
        # structure such as casing and ring structure travels as PSA-owned bodies and belongs to that line)
        m = sum(q['m'] for q in full[0]['cfg']['bodies'] if q.get('owner') != 'PSA')/1e3
        want = S['departure_t'] - S['structure_line_t']
        if S.get('structure_line_t_convention', '') == 'members+joints' or abs(m - want) > MASS_TOL_T:
            # WSI 2026-12-03 21:45Z: structure_line_t = FE members + joints only; the PSA-owned bodies (casing, ring structures, R3,
            # R9-A) are booked beside it, so every body reproduces departure - line
            m_all = sum(q['m'] for q in full[0]['cfg']['bodies'])/1e3
            if abs(m_all - want) <= 2.0:
                # WSI's ledger departure differs from its state-1.0 bodies by ~1.5 t (WSI 21:45Z: the left = 1 state); reported, not hidden
                print(f'NOTE {path}: all bodies {m_all:.1f} t vs departure - line {want:.1f} t ({m_all-want:+.1f} t, members+joints line)', flush=True)
                m = want
        if abs(m - want) > MASS_TOL_T and os.environ.get('PSA_MASS_WAIVE'):
            print(f'WARNING {path}: non-PSA bodies {m:.1f} t vs WSI departure - structure line {want:.1f} t, waived ({os.environ["PSA_MASS_WAIVE"]})', flush=True)
        elif abs(m - want) > MASS_TOL_T:
            raise InterfaceError(f'{path}: non-PSA bodies {m:.1f} t vs WSI departure - structure line {want:.1f} t (tol {MASS_TOL_T} t)')
    else:
        raise InterfaceError(f'{path}: departure_t / structure_line_t missing; mass cannot be reconciled')
    return hs


def export_body_snapshot(hs, path, config_id, source_sha):
    """Writer for WSI (its loop already holds the placed bodies): psa-input/1 file from a depletion history (list of dict(left, cfg))."""
    def ser(q):
        out = {}
        for k, v in q.items():
            out[k] = v.tolist() if isinstance(v, np.ndarray) else (list(v) if isinstance(v, tuple) else v)
        return out
    c0 = hs[0]['cfg']
    S = dict(schema=BODY_SCHEMA, config_id=config_id, source_sha=source_sha, thrust_N=c0['thrust'], farm_x=list(c0['farm']), brow_x=list(c0['brow']),
             ship_length_m=c0.get('ship_length_m'), states=[dict(left=s['left'], bodies=[ser(q) for q in s['cfg']['bodies']]) for s in hs])
    Path(path).write_text(json.dumps(S, default=float))
    return path


def stamp(ref=None):
    """Exact provenance of a result: WSI snapshot (full sha, config id, sources) and the PSA code revision."""
    W, CP, sha = wsi(ref)
    sha = str(sha)
    psa = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=c11.ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain', '--', 'work/primary-structural-architecture/phase3',
                                          'work/primary-structural-architecture/phase2'], cwd=c11.ROOT, text=True).strip())
    return dict(wsi_sha=sha, wsi_config_id=W['id'], wsi_sources=W.get('sources'), psa_code_sha=psa, psa_code_dirty=dirty)


def vessels(W, left, carried=True):
    T = W['tanks']; P = W['propellant']; tk = W['mass']['by_category_t']['TANKAGE']*1e3
    frac_m = P['mission_t']/P['loaded_t']
    sh = {v['id']: v['a']*(v['x'][1]-v['x'][0]+v['a']) for v in T['vessels']}; tot = sum(sh.values()); out = []
    for v in T['vessels']:
        x0, x1 = v['x']; L = x1-x0; a = v['a']; mt = tk*sh[v['id']]/tot
        mp = v['loaded_t']*1e3*(frac_m*left + ((1-frac_m) if carried else 0.0))
        Lq = L*v['fill']*mp/(v['loaded_t']*1e3) if mp > 0 else 0.0
        kw = dict(vid=v['id'], a=a, R=v['R'], az=v['az'], x0=x0, x1=x1, species=v['species'])
        out.append(c11.body(f'vessel {v["id"]} shell', mt, c11.p3(0.5*(x0+x1), v['R'], v['az']), c11.cyl_I(mt, a, L, shell=True), 'vessel', 'tankage', 'WSI', **kw))
        if mp > 0:
            out.append(c11.body(f'vessel {v["id"]} {v["species"]}', mp, c11.p3(x0+Lq/2, v['R'], v['az']), c11.cyl_I(mp, a, Lq), 'vessel', 'propellant',
                                'PROPELLANT', level_m=Lq, **kw))
    return out


def config(left=1.0, carried=True, ref=None):
    W, CP, sha = wsi(ref); shift = W['tanks']['added_length_m']; farm = tuple(W['dimensions']['farm_x']); brow = tuple(W['dimensions']['brow_x'])
    items = {i['id']: dict(i, mounts=[m for m in W['mounts'] if m['item'] == i['id']]) for i in W['equipment']}
    out = []
    for p in c11.mm.dry_parts(c11.cf2.S()):
        if p['name'] in c11.STRUCT_KEY or p['name'].startswith('tankage_'):
            continue
        x0, x1 = p['x']; c = np.array(p['c'], float)
        if x0 >= c11.FARM_P1-8.0:
            x0, x1 = x0+shift, x1+shift; c[0] += shift
        n = p['name']; I = p['I']
        if '@ring_' in n:
            out.append(c11.body(n, p['m'], c, I, 'rotor', n.split('@')[0], 'PRODUCTION', ring=n[-1]))
        elif n in ('forward_impact_shielding', 'eye_sensors'):
            out.append(c11.body(n, p['m'], c, I, 'brow', n, 'PRODUCTION', x=(x0, x1)))
        elif n == 'drive_package':
            out.append(c11.body(n, p['m'], c, I, 'drive', n, 'PRODUCTION', x=(x0, x1)))
        elif n in c11.PROD_BLADE:
            out.append(c11.body(n, p['m'], c, I, 'blade', n, 'PRODUCTION', x=(x0, x1), r=c11.PROD_BLADE[n]['r'], az=c11.PROD_BLADE[n]['az']))
        else:
            out.append(c11.body(n, p['m'], c, I, 'line', n, 'PRODUCTION', x=(x0, x1), r=3.0))
    for row in CP['ledger']['rows']:
        if row['cat'] not in ('NEW', 'REPLACEMENT', 'HISTORICAL (moved)', 'PAYLOAD') or row['t'] <= 0:
            continue
        m = row['t']*1e3
        if row['cat'] == 'PAYLOAD':
            out.append(c11.body(row['item'], m, (100.3, 0.0, 3.2), (0, 0, 0), 'lump', 'ISSA', 'WSI', x=(100.3, 100.3)))
            continue
        rule = c11.ROWS[row['item']]; k = rule['kind']
        if k == 'cryo':
            cr = [i for i in items.values() if i['id'].startswith('CRYO-')]
            for i in cr:
                cg = np.array(i['cg'], float); cg[0] = farm[1]+1.0
                out.append(c11.body(f'{row["item"]} {i["id"]}', m/len(cr), cg, (0, 0, 0), 'lump', 'ISSA', 'WSI', sid=i['id']))
            continue
        if 'sid' in rule:
            its = [items[s] for s in rule['sid']]; tot = sum(max(i.get('mass_t') or 0, 1e-3) for i in its)
            for i in its:
                mi = m*max(i.get('mass_t') or 0, 1e-3)/tot
                env = i.get('envelope', {}); x = env.get('x', [i['cg'][0]-1, i['cg'][0]+1]); L = x[1]-x[0]
                kind = 'unit' if k == 'unit' else ('lump' if k == 'lump' else 'blade1')
                out.append(c11.body(f'{row["item"]} {i["id"]}', mi, i['cg'], (0.0, mi*L*L/12, mi*L*L/12), kind, 'ISSA', 'WSI', sid=i['id'],
                                    mounts=i['mounts'], x=tuple(x)))
            continue
        x0, x1 = rule['x']; c = ((x0+x1)/2, 0.0, 0.0); L = x1-x0
        if k == 'blade':
            out.append(c11.body(row['item'], m, c, (m*rule['r']**2, m*(rule['r']**2/2+L*L/12), m*(rule['r']**2/2+L*L/12)), 'blade', 'ISSA', 'WSI',
                                x=(x0, x1), r=rule['r'], az=rule['az']))
        else:
            out.append(c11.body(row['item'], m, c, c11.cyl_I(m, rule['r'], L), k, 'ISSA', 'WSI', x=(x0, x1), r=rule['r']))
    out += vessels(W, left, carried)
    return dict(name=W['id'], id=f'{W["id"]} (WSI {str(sha)[:16]})', snapshot=dict(wsi_sha=str(sha), wsi_config_id=W['id']), bodies=out, thrust=W['mission']['thrust_N'], farm=farm, brow=brow, left=left,
                ship_length_m=W['dimensions']['ship_length_m'])


def history(n=3, carried=True, ref=None):
    out = []
    for k in range(n):
        left = 1.0-k/(n-1); c = config(left, carried, ref); M = sum(b['m'] for b in c['bodies']); c['parts'] = c['bodies']
        out.append(dict(left=left, M_kg=M, a=c['thrust']/M, cfg=c))
    return out


if __name__ == '__main__':
    W, CP, sha = wsi(); cats = W['mass']['by_category_t']
    want = W['mass']['departure_t']-cats['STRUCTURE (provisional)']
    for left in (1.0, 0.0):
        c = config(left); M, cg, J = c11.totals(c['bodies'])
        print(f'WSI {sha} left {left}: {M/1e3:,.1f} t without structure (WSI departure less structure {want:,.1f}), CG x {cg[0]:.2f} '
              f'y {cg[1]:.3f} z {cg[2]:.3f}, Ixx {J[0,0]:.3e} Iyy {J[1,1]:.3e}')
