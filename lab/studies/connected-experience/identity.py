"""WF-10 (#94): component identity across the connected visitor path, and what the #79 reconciled candidate would change in it.

Read-only. Runs the shared pure formulas twice in one process, as lab/variants/brow-eye-closure/gen_closure.py does for the
geometry: once as released (the production ship every experience shows) and once with the Bow Shield closure the #79 candidate
applies (A1: forward_shield.wells returns no well, forward_shield.alternate no outer-Eye truss). Nothing is written outside this
entry's results/. With --site <dir> it also reads a built site (viewer nodes.json, play package manifest) to check that every path
names the same exported component.

    python3 lab/studies/connected-experience/identity.py [--site _site --play-manifest runs/<web run>/play/godot/generated/manifest_docked.json]
"""
import argparse
import hashlib
import json
import math
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in ('src/wayfarer', 'src/wayfarer/components', 'src'):
    sys.path.insert(0, str(ROOT / p))

import spec as spec_mod  # noqa: E402
import forward_shield as fsh  # noqa: E402
import eva_ops  # noqa: E402

STANDOFF_M, PATH_CLEAR_M = 1.6, 0.6           # godot/scripts/inspection.gd (pick_target)
PREFIX = 'Brow_Panel_Fixtures'                 # inspection.gd COMPONENT_PREFIX
ORIG = dict(wells=fsh.wells, alternate=fsh.alternate)


def closed(on):
    fsh.wells = (lambda s: []) if on else ORIG['wells']
    fsh.alternate = (lambda s: None) if on else ORIG['alternate']


def fixtures_by_bay(S):
    """Fixture index (the order eva_ops packs them, which inspection.gd numbers BROW_FIX_NNN) -> its exported mesh (spoke bay)."""
    out = []
    for f in fsh.brow_panel_fixtures(S):
        out += [f['name']] * (len(f['vertices']) // 48)
    return out


def mesh_hashes(S):
    return {f['name']: hashlib.sha256(json.dumps([[round(c, 5) for c in v] for v in f['vertices']]).encode()).hexdigest()[:16]
            for f in fsh.brow_panel_fixtures(S)}


def pick_target(sh, route):
    """Python port of inspection.gd pick_target (same rule, same constants, Godot axes)."""
    hatch = route['holds']['airlock']['p']; r_m = sh.get('truss_member_radius_m', 0.2)
    best, bd = None, math.inf
    for i, p in enumerate(sh['fixtures']):
        stand = [p[0] - STANDOFF_M, p[1], p[2]]
        d = math.dist(hatch, stand)
        if d >= bd:
            continue
        if all(fsh.segment_distance(hatch, stand, a, b) >= r_m + PATH_CLEAR_M for a, b in sh['truss_segments']):
            bd, best = d, dict(id=f'BROW_FIX_{i:03d}', index=i, p=[round(x, 4) for x in p], range_from_hatch_m=round(d, 2))
    return best


def state(S, on):
    closed(on)
    try:
        sh = eva_ops.ship(S)
        bays = fixtures_by_bay(S)
        t = pick_target(sh['shield'], sh['route'])
        if t:
            t['mesh'] = bays[t['index']]
        return dict(fixtures=len(sh['shield']['fixtures']), truss_segments=len(sh['shield']['truss_segments']), target=t,
                    fixture_meshes=mesh_hashes(S), bays=bays, positions=[[round(x, 4) for x in p] for p in sh['shield']['fixtures']])
    finally:
        closed(False)


def same_fixture(a, b, tol=0.01):
    return math.dist(a, b) <= tol


def site_check(site, play_manifest, comp, clo):
    """One export, every path: the viewer/build page table (viewer/model/nodes-*.json) and the play package's manifest (the walk, EVA,
    session and inspection read it) name the traced component by the same export nodes; and how much of what each path shows the #79
    closure would remove or reshape."""
    nj = sorted((site / 'viewer/model').glob('nodes-*.json'))[0]
    v = json.loads(nj.read_text())['nodes']
    viewer = {n: r[0] for n, r in v.items()}
    play = {r['node']: r['component_id'] for r in json.loads(Path(play_manifest).read_text())['nodes']}
    vn, pn = sorted(n for n, c in viewer.items() if c == comp), sorted(n for n, c in play.items() if c == comp)
    removed, modified = set(clo['removed_names']), set(clo['modified_names'])
    exp = lambda table, names: sum(1 for c in table.values() if c in names)
    pm = json.loads(Path(play_manifest).read_text())
    vc, pc = set(viewer.values()), set(play.values())
    fam = lambda names: {k: sum(1 for n in names if n.startswith(k)) for k in sorted({n.split('_')[0].split('.')[0] + ('.' + n.split('.')[1] if n.startswith('WF.') else '') for n in names})}
    return dict(viewer_nodes_file=str(nj.relative_to(site)), viewer_nodes=len(viewer), play_nodes=len(play), play_preset=pm.get('preset'),
                viewer_preset='COAST (web_export: the engineering viewer)',
                nodes_only_in_viewer=len(set(viewer) - set(play)), nodes_only_in_play=len(set(play) - set(viewer)),
                components_only_in_viewer=fam(vc - pc), components_only_in_play=fam(pc - vc),
                note='node IDs of posed mechanisms (EYE lances) differ between the COAST and DOCKED presets; the damage cells and field zone '
                     'are COAST displays and the instructor figure a DOCKED fit-out; every other component carries the same node in both',
                traced=dict(component=comp, viewer_nodes=vn, play_nodes=pn, same_nodes=vn == pn and bool(vn)),
                same_component_for_shared_nodes=all(viewer[n] == play[n] for n in set(viewer) & set(play)),
                closure_exposure=dict(removed_nodes_viewer=exp(viewer, removed), removed_nodes_play=exp(play, removed),
                                      modified_nodes_viewer=exp(viewer, modified), modified_nodes_play=exp(play, modified),
                                      removed_names_exported=len(removed & set(viewer.values())), removed_names=len(removed)))


def main():
    a = argparse.ArgumentParser(); a.add_argument('--site', type=Path); a.add_argument('--play-manifest', type=Path); a.add_argument('--out', type=Path, default=HERE / 'results' / 'identity.json')
    a = a.parse_args()
    S = spec_mod.load(ROOT)[0]
    seq = tomllib.loads((ROOT / 'lab/studies/assembly-sequence/sequence.toml').read_text())
    traced = seq['trace']['component']
    prod, cand = state(S, False), state(S, True)
    tp, tc = prod['target'], cand['target']
    # The production target's fixture in the candidate: same place, which index and which mesh?
    same_place = next((i for i, p in enumerate(cand['positions']) if same_fixture(p, tp['p'])), None)
    rwc = json.loads((ROOT / 'lab/variants/reconciled-wayfarer/results/reconciled.json').read_text())
    clo = json.loads((ROOT / 'lab/variants/brow-eye-closure/results/closure_geometry.json').read_text())
    changed_meshes = sorted(k for k in set(prod['fixture_meshes']) | set(cand['fixture_meshes'])
                            if prod['fixture_meshes'].get(k) != cand['fixture_meshes'].get(k))
    res = dict(
        question='Do the overview, construction, interior, drone, EVA and flight paths name one exported component, and does it survive the #79 candidate?',
        method='shared pure formulas run twice in one process (released; #79 A1 closure patch as gen_closure.py); inspection.gd pick_target ported',
        traced_component=traced,
        production=dict(fixtures=prod['fixtures'], truss_segments=prod['truss_segments'], target=tp,
                        target_in_traced_component=tp['mesh'] == traced),
        candidate=dict(fixtures=cand['fixtures'], truss_segments=cand['truss_segments'], target=tc,
                       target_in_traced_component=bool(tc) and tc['mesh'] == traced),
        discrepancies=dict(
            target_id_changes=bool(tc) and tc['id'] != tp['id'],
            target_place_changes=bool(tc) and not same_fixture(tc['p'], tp['p']),
            production_fixture_index_in_candidate=same_place,
            production_fixture_id_in_candidate=None if same_place is None else f'BROW_FIX_{same_place:03d}',
            fixture_meshes_changed=changed_meshes,
            traced_component_changed=traced in changed_meshes,
            note='BROW_FIX_NNN is a list position, not a stored identity: any change in the fixture count before the target renumbers it. '
                 'The exported component (Brow_Panel_Fixtures_NN) is the stable identity the session, build page and viewer share.'),
        candidate_scope=dict(closure_counts=clo['counts'], applied=[x['id'] for x in rwc['applied']],
                             pending=[x['id'] for x in rwc['pending']], mass_nominal_t=rwc['mass']['applied_nominal_t'], mass_band_t=[rwc['mass']['applied_low_t'], rwc['mass']['applied_high_t']]),
    )
    if a.site:
        res['site'] = site_check(a.site, a.play_manifest, traced, clo)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1, default=str) + '\n')
    print(json.dumps({k: res[k] for k in ('production', 'candidate', 'discrepancies')}, indent=1, default=str))


if __name__ == '__main__':
    main()
