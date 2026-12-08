"""Issue #22 step 1: exact difference between the production primary structure (main) and the PSA hardened record P4_WSI11i2h_byp.

STUDY. Reads main's data and the archived PSA member export (PSA_ROOT); writes results/diff.json. Production members come from
architecture.hardened_members (the drawn geometry before the crew-route clip), the PSA record from its member export (research frame).
Members are matched by rounded end points after the research -> production frame shift."""
import json, math, os, sys
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'src'/'wayfarer')); sys.path.insert(0, str(ROOT/'src'/'wayfarer'/'components'))
import spec, architecture
PSA = Path(os.environ.get('PSA_ROOT', ROOT/'lab'/'studies'/'primary-structural-architecture'/'frozen'/'work'/'primary-structural-architecture'))
RHO = {'TI64': 4430, 'ALLI2195': 2700, 'AL6061': 2700, 'AL5083': 2660, 'CFRPHM': 1600, 'IFACE': 0}

def mass_t(p0, p1, r, t, mat):
    return math.dist(p0, p1)*2*math.pi*r*t*RHO.get(mat, 2700)/1e3

def key(a, b, nd=2):
    A = tuple(round(v, nd) for v in a); B = tuple(round(v, nd) for v in b)
    return (A, B) if A <= B else (B, A)

s = spec.load()[0]; d = architecture.dx(s)
base = architecture.structure(s)
prod, hrep = architecture.hardened_members(s)
rec = json.loads((PSA/'results/p4_members/P4_WSI11i2h_byp@56bcb3c_members.json').read_text())
it2 = json.loads((PSA/'results/p4_members/P4_WSI11i2_robust_byp@56bcb3c_members.json').read_text())

# A. is production's base list the it2 package?
same_nodes = base['nodes'] == it2['nodes']
sec = lambda m: (m['a'], m['b'], m['group'], m['mat'], round(m['r'], 9), round(m['t'], 9))
same_members = [sec(m) for m in base['members']] == [sec(m) for m in it2['members']]

# B. production hardened (drawn) vs the PSA hardened record, by end points in the production frame
N = [(n[0]+d, n[1], n[2]) for n in rec['nodes']]
R = {}
for m in rec['members']:
    R.setdefault(key(N[m['a']], N[m['b']]), []).append(m)
P = {}
for m in prod:
    P.setdefault(key(m['p0'], m['p1']), []).append(m)
both = set(R) & set(P); only_r = set(R)-set(P); only_p = set(P)-set(R)
diffs = []; by_group = defaultdict(lambda: dict(n=0, prod_t=0.0, rec_t=0.0))
for k in both:
    a, b = P[k][0], R[k][0]
    if (a['mat'], round(a['r'], 6), round(a['t'], 6)) != (b['mat'], round(b['r'], 6), round(b['t'], 6)):
        mp = mass_t(*k, a['r'], a['t'], a['mat']); mr = mass_t(*k, b['r'], b['t'], b['mat'])
        g = by_group[b['group']]; g['n'] += 1; g['prod_t'] += mp; g['rec_t'] += mr
        diffs.append(dict(group=b['group'], fam=b['fam'], prod=dict(r=a['r'], t=a['t'], mat=a['mat']), rec=dict(r=b['r'], t=b['t'], mat=b['mat'])))
fam = lambda ks, src: dict(sorted(defaultdict(int, {}).items())) or {f: sum(1 for k in ks for m in src[k] if m['fam'] == f) for f in sorted({m['fam'] for k in ks for m in src[k]})}
collar = sorted({g for g in by_group if g.startswith('collar:1') or g.startswith('collar:2')})
out = dict(
    production=dict(commit=os.popen(f'git -C {ROOT} rev-parse --short HEAD').read().strip(), base_closure=base['provenance'].get('closure_tag'),
                    base_structure_t=base['structure_t'], base_equals_psa_it2_package=dict(nodes=same_nodes, members=same_members),
                    hardened_members=len(prod)),
    record=dict(name='P4_WSI11i2h_byp@56bcb3c', psa_commit='23b015f', members=len(rec['members']), members_t=rec['members_t'], structure_t=rec['structure_t']),
    matched=len(both), only_in_record=len(only_r), only_in_production=len(only_p),
    only_in_record_fam=fam(only_r, R), only_in_production_fam=fam(only_p, P),
    section_changes=len(diffs),
    by_group={g: dict(n=v['n'], prod_t=round(v['prod_t'], 2), rec_t=round(v['rec_t'], 2), delta_t=round(v['rec_t']-v['prod_t'], 2)) for g, v in sorted(by_group.items(), key=lambda kv: -abs(kv[1]['rec_t']-kv[1]['prod_t']))},
    delta_members_t=round(sum(v['rec_t']-v['prod_t'] for v in by_group.values()), 2),
)
(HERE/'results').mkdir(exist_ok=True); (HERE/'results'/f"diff_{os.environ.get('DIFF_LABEL', 'branch')}.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: v for k, v in out.items() if k != 'by_group'}, indent=1))
for g, v in list(out['by_group'].items())[:25]: print(g, v)

# C. per group: drawn length and section set (FE splits change member counts, not geometry)
def groups(ms, pts):
    G = defaultdict(lambda: dict(L=0.0, t=0.0, sec=set(), n=0))
    for m in ms:
        p0, p1 = pts(m); g = G[m['group']]; L = math.dist(p0, p1); g['L'] += L; g['n'] += 1
        g['t'] += mass_t(p0, p1, m['r'], m['t'], m['mat']); g['sec'].add((m['mat'], round(m['r'], 4), round(m['t'], 5)))
    return G
GP = groups(prod, lambda m: (m['p0'], m['p1'])); GR = groups(rec['members'], lambda m: (N[m['a']], N[m['b']]))
rows = {}
for g in sorted(set(GP) | set(GR)):
    a, b = GP.get(g), GR.get(g)
    if a and b and abs(a['L']-b['L']) < 0.05 and a['sec'] == b['sec']:
        continue
    rows[g] = dict(prod=None if not a else dict(n=a['n'], L=round(a['L'], 2), t=round(a['t'], 3), sec=sorted(a['sec'])),
                   rec=None if not b else dict(n=b['n'], L=round(b['L'], 2), t=round(b['t'], 3), sec=sorted(b['sec'])))
out['group_differences'] = rows
out['delta_by_group_t'] = round(sum((GR[g]['t'] if g in GR else 0)-(GP[g]['t'] if g in GP else 0) for g in rows), 2)
(HERE/'results'/f"diff_{os.environ.get('DIFF_LABEL', 'branch')}.json").write_text(json.dumps(out, indent=1))
print('groups differing', len(rows), 'delta', out['delta_by_group_t'])
for g, v in rows.items():
    print(g, 'P', v['prod'] and (v['prod']['n'], v['prod']['L'], v['prod']['t'], v['prod']['sec'][:3]), '| R', v['rec'] and (v['rec']['n'], v['rec']['L'], v['rec']['t'], v['rec']['sec'][:3]))
