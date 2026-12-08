"""Shared: rebuild the PSA FE case on the *production* hardening (issue #22). STUDY.

Runs the archived PSA Phase IV tools unchanged (d6c7861, archived in lab/studies/primary-structural-architecture; PSA_ROOT overrides), but
the hardening is read from a Wayfarer commit of this branch (data/architecture/structure_hardening.toml + src/wayfarer/architecture.py)
and mapped with the production frame shift, so the FE topology is the one production draws. Sections come from the closure and are
checked against production's own hardened_members (sections_match)."""
import copy, json, os, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; REPO = HERE.parents[2]
sys.path.insert(0, str(REPO/'lab'/'studies'/'primary-structural-architecture'))
import psa_env  # noqa: E402
PSA = psa_env.install()
for sub in ('phase2', 'phase3', 'phase4'):
    sys.path.insert(0, str(PSA/sub))
os.chdir(PSA)
REC = PSA/'results/p3_closure/P4_WSI11i2h_byp.json'
IT2_MEMBERS = PSA/'results/p4_members/P4_WSI11i2_robust_byp@56bcb3c_members.json'


def production(ref):
    """dx and the per-group sections of production's hardened_members at ref (run in a clean interpreter on a checkout of ref)."""
    code = ("import sys,json;sys.path[:0]=['src/wayfarer'];import spec,architecture;s=spec.load()[0];H,_=architecture.hardened_members(s);"
            "P={e['id'] for e in architecture.tomllib.loads((architecture.ROOT/architecture.HARDENING).read_text()).get('keepout',[]) if e.get('land')=='portal'} if hasattr(architecture,'tomllib') else None;"
            "import tomllib;T=tomllib.loads((architecture.ROOT/architecture.HARDENING).read_text());P={e['id'] for e in T.get('keepout',[]) if e.get('land')=='portal'};"
            "G={};[G.setdefault(m['group']+('-hp' if m.get('hardening') in P and m['fam']!='iface' and m['i']!=-1 else ''),set()).add((m['mat'],round(m['r'],9),round(m['t'],9))) for m in H if m['fam']!='iface'];"
            "print(json.dumps(dict(dx=architecture.dx(s),groups={g:sorted(v) for g,v in G.items()})))")
    wt = Path(tempfile.mkdtemp(prefix='wf22_'))/'wt'
    subprocess.run(['git', '-C', str(REPO), 'worktree', 'add', '-q', '--detach', str(wt), ref], check=True)
    try:
        out = subprocess.run([sys.executable, '-c', code], cwd=wt, capture_output=True, text=True, check=True).stdout
    finally:
        subprocess.run(['git', '-C', str(REPO), 'worktree', 'remove', '--force', str(wt)], check=True)
    return json.loads(out.strip().splitlines()[-1])


def load(ref, snapshot=None, tag='prod'):
    """(closure dict, Build3, depletion history, production info): the record's sections on the production hardening at ref."""
    import harden4, case3 as cs3
    info = production(ref)
    harden4.DX = info['dx']; os.environ['HARDEN_REF_MEMBERS'] = str(IT2_MEMBERS)
    d = json.loads(REC.read_text()); d = copy.deepcopy(d); d['hardening']['ref'] = ref; d['tag'] = f'P22_{tag}'
    if snapshot:
        d['snapshot'] = dict(d['snapshot'], body_snapshot=str(snapshot), read_from=None)
    p = PSA/'results/p3_closure'/f"P22_{tag}.json"; p.write_text(json.dumps(d))
    d, b, hs, bkw = cs3.load_case(str(p), None, None, None, {}, n=3)
    # production sections that deliberately differ from the record (documented in structure_hardening.toml): take production's value
    for g, secs in info['groups'].items():
        if g in b.sec and len(secs) == 1 and secs[0][0] == b.sec[g]['mat'] and abs(secs[0][1]-b.sec[g]['r']) < 1e-9 and secs[0][2] != round(b.sec[g]['t'], 9):
            info.setdefault('production_overrides', {})[g] = dict(record_t=b.sec[g]['t'], production_t=secs[0][2]); b.sec[g]['t'] = secs[0][2]
    b.update_sections()
    # sections: every production group's section equals the FE group's (the record's)
    mism = {}
    for g, secs in info['groups'].items():
        if g in ('spine',) or g.startswith('hard:SH-01'):
            continue
        s = b.sec.get(g)
        want = [(s['mat'], round(s['r'], 9), round(s['t'], 9))] if s else None
        if want is None or secs != [list(w) for w in want]:
            mism[g] = dict(production=secs, fe=want)
    info['sections_match'] = not mism; info['section_mismatches'] = mism
    return d, b, hs, info, p
