"""DPA-6 (issue #51): generate the forward shield twice with the production generator, once as released (BASELINE) and once with the four
Brow EYE wells and their outer-Eye alternate truss taken out (CANDIDATE), and diff them part by part. Variant, not canon.

    /snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/gen_closure.py -- --out runs/brow-closure

The CANDIDATE is the production generator `components/forward.py` run unchanged on the released spec, with two functions of the pure module
answering as if the Brow carried no EYE wells: `forward_shield.wells` returns no well and `forward_shield.alternate` returns no outer-Eye
truss. Every downstream consequence (uncut skin and layer, the four Eye cells and the 24 lance-panel cells filled with standard bumper
plates, the base 12-spoke truss and its posts restored, no eyelids, lids, baffles, windows, coamings, EYE lances or H02 service path) is
therefore the generator's own answer, not geometry drawn here. Nothing in src/ or data/ changes.

Writes <out>/FWD_CANDIDATE.blend (the candidate forward shield, for make_review.py) and results/closure_geometry.json (the diff).
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in ('src/wayfarer', 'src/wayfarer/build', 'src/wayfarer/components'):
    sys.path.insert(0, str(ROOT / p))

a = argparse.ArgumentParser(); a.add_argument('--out', type=Path, default=ROOT / 'runs' / 'brow-closure')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
a.out.mkdir(parents=True, exist_ok=True)

import spec as spec_mod  # noqa: E402
import forward_shield as fsh  # noqa: E402
import forward  # noqa: E402

S = spec_mod.load(ROOT)[0]
ORIG = dict(wells=fsh.wells, alternate=fsh.alternate)


def closed(on):
    """Patch the two pure-module answers (CANDIDATE) or restore them (BASELINE)."""
    fsh.wells = (lambda s: []) if on else ORIG['wells']
    fsh.alternate = (lambda s: None) if on else ORIG['alternate']


def record(o):
    """Geometry record of one generated object: kind, provenance, a world-space vertex hash, surface area, closed volume, curve length."""
    r = dict(name=o.name, type=o.type, kind=str(o.get('kind', '')), source_ref=str(o.get('source_ref', '')), canon_status=str(o.get('canon_status', '')),
             design_class=str(o.get('design_class', '')))
    if o.type not in ('MESH', 'CURVE'):
        r['hash'] = hashlib.sha1(repr([round(v, 4) for v in o.matrix_world.translation]).encode()).hexdigest()[:12]
        return r
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    vs = sorted((round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)) for v in bm.verts)
    r['hash'] = hashlib.sha1(repr((vs, len(bm.faces))).encode()).hexdigest()[:12]
    r['verts'] = len(bm.verts); r['area_m2'] = round(sum(f.calc_area() for f in bm.faces), 4)
    r['volume_m3'] = round(abs(bm.calc_volume()), 4) if all(e.is_manifold for e in bm.edges) and bm.edges else None
    xs = [v[0] for v in vs]; rr = [math.hypot(v[1], v[2]) for v in vs]
    r['x'] = [min(xs), max(xs)] if xs else None; r['r'] = [round(min(rr), 3), round(max(rr), 3)] if rr else None
    bm.free(); ev.to_mesh_clear()
    if o.type == 'CURVE':
        r['length_m'] = round(sum((sp.points[i + 1].co.xyz - sp.points[i].co.xyz).length for sp in o.data.splines for i in range(len(sp.points) - 1)), 4)
        r['member_radius_m'] = round(o.data.bevel_depth, 4)
    return r


def generate(mode):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    closed(mode == 'CANDIDATE')
    c = bpy.data.collections.new(f'GEN_WF_FORWARD_SHIELD'); bpy.context.scene.collection.children.link(c)
    forward.forward_shield(c, S)
    bpy.context.view_layer.update()
    recs = {o.name: record(o) for o in c.objects}
    closed(False)
    return recs


base = generate('BASELINE')
cand = generate('CANDIDATE')
bpy.ops.wm.save_as_mainfile(filepath=str(a.out / 'FWD_CANDIDATE.blend'))

removed = sorted(n for n in base if n not in cand)
added = sorted(n for n in cand if n not in base)
modified = sorted(n for n in base if n in cand and base[n]['hash'] != cand[n]['hash'])
unchanged = sorted(n for n in base if n in cand and base[n]['hash'] == cand[n]['hash'])


def by_kind(names, recs):
    out = {}
    for n in names:
        q = recs[n]; k = out.setdefault(q['kind'], dict(count=0, area_m2=0.0, length_m=0.0, source_refs=set(), statuses=set(), examples=[]))
        k['count'] += 1; k['area_m2'] += q.get('area_m2') or 0.0; k['length_m'] += q.get('length_m') or 0.0
        k['source_refs'].add(q['source_ref']); k['statuses'].add(q['canon_status'])
        if len(k['examples']) < 3:
            k['examples'].append(n)
    for k in out.values():
        k['area_m2'] = round(k['area_m2'], 3); k['length_m'] = round(k['length_m'], 3)
        k['source_refs'] = sorted(k['source_refs']); k['statuses'] = sorted(k['statuses'])
    return out


geo = dict(
    method='components/forward.py run twice on the released spec in one Blender session (BASELINE; CANDIDATE with forward_shield.wells -> [] '
           'and forward_shield.alternate -> None); objects compared by name and by a world-space vertex hash (1 mm)',
    counts=dict(baseline=len(base), candidate=len(cand), removed=len(removed), added=len(added), modified=len(modified), unchanged=len(unchanged)),
    removed=by_kind(removed, base), added=by_kind(added, cand),
    modified={n: dict(kind=base[n]['kind'], area_before_m2=base[n].get('area_m2'), area_after_m2=cand[n].get('area_m2'),
                      verts_before=base[n].get('verts'), verts_after=cand[n].get('verts')) for n in modified},
    removed_names=removed, added_names=added, modified_names=modified)
(HERE / 'results').mkdir(exist_ok=True)
(HERE / 'results' / 'closure_geometry.json').write_text(json.dumps(geo, indent=1, sort_keys=True) + '\n')
print('WF_CLOSURE', json.dumps(geo['counts']))
for k, v in sorted(geo['removed'].items()):
    print('  removed', k, v['count'], v['area_m2'], v['length_m'])
for k, v in sorted(geo['added'].items()):
    print('  added', k, v['count'], v['area_m2'], v['length_m'])
for n in modified:
    print('  modified', n, geo['modified'][n])
