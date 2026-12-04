"""Builds work/primary-structural-architecture/REVIEW_PSA_PHASE4.blend on top of WSI's REVIEW_WSI_1_1.blend (the converged WSI-1.1 ship):
the PSA Phase IV structure of the WSI-1.1 record in WORK_ collections, one per review view, framed cameras, packed.

    /snap/bin/blender -b /mnt/project-files/review/REVIEW_WSI_1_1.blend --python work/primary-structural-architecture/phase4/make_review_p4.py

Reads results/p4_review/*.json (post4.py). PSA nodes are in the WSI research frame; production X = research X + wsi_dx (-33.24 for
WSI-1.1, WSI make_review_wsi11.py architecture.dx). Production GEN_ content is untouched, only hidden where a WORK view replaces it.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
WD = ROOT/'work'/'primary-structural-architecture'
sys.path.insert(0, str(WD/'phase3'))
RES = WD/'results'/'p4_review'
OUTF = WD/'REVIEW_PSA_PHASE4.blend'
LEAD = 'P4_WSI11i2h_byp'


def _p3():
    """make_review_p3's helpers without running its main()."""
    src = (WD/'phase3'/'make_review_p3.py').read_text().rsplit('\nmain()', 1)[0]
    g = {'__file__': str(WD/'phase3'/'make_review_p3.py'), '__name__': 'p3'}; exec(compile(src, 'make_review_p3', 'exec'), g); return g


P3 = _p3()
coll, tubes, bins, ramp, mat, find_layer, FAM_COL, MAT_COL = (P3[k] for k in ('coll', 'tubes', 'bins', 'ramp', 'mat', 'find_layer', 'FAM_COL', 'MAT_COL'))


def build(d, root):
    dx = d['wsi_dx']; nodes = [(x+dx, y, z) for x, y, z in d['nodes']]; mem = d['members']
    top = coll('WORK_PSA_P4_WSI-1.1_it2', root)
    def V(name, h=True):
        return coll(f'WORK_P4_{name}', top, hide=h)
    seg = lambda ms, rmin=0.04, k=1.0: [(nodes[m['a']], nodes[m['b']], max(rmin, m['r']*k)) for m in ms]
    c = V('01_structure_by_family', h=False)
    for fam, rgb in FAM_COL.items():
        s = seg([m for m in mem if m['fam'] == fam])
        if s:
            tubes(f'P4_fam_{fam}', s, c, mat('P4_fam_'+fam, rgb))
    c = V('02_materials')
    for mid, rgb in MAT_COL.items():
        s = seg([m for m in mem if m['mat'] == mid])
        if s:
            tubes(f'P4_mat_{mid}', s, c, mat('P4_mat_'+mid, rgb))
    c = V('03_utilisation_limit_envelope')
    bins(mem, lambda m: m['util'] if m['mat'] != 'IFACE' else None, [0.5, 0.75, 0.9, 1.0], ramp(5, (0.2, 0.6, 0.3), (0.95, 0.85, 0.2), (0.9, 0.1, 0.1)),
         nodes, 'P4_util', c)
    if d.get('buckle'):
        c = V(f'04_critical_buckling_mode_lambda_{d["lam"]:.2f}_x8m')
        bins(mem, lambda m: 0, [], [(0.9, 0.3, 0.6)], nodes, 'P4_buckle', c, rmin=0.06, disp=d['buckle'], dscale=8.0)
    c = V(f'05_first_bending_mode_{d["f1"]:.3f}Hz_x8m')
    bins(mem, lambda m: 0, [], [(0.3, 0.6, 0.95)], nodes, 'P4_mode1', c, rmin=0.06, disp=d['mode1'], dscale=8.0)
    # 06 pair-loss bypass zones and the damage events they are sized for
    c = V('06_pair_loss_bypass_zones_and_events')
    tubes('P4_byp_context', seg([m for m in mem if m['bypass'] is None and m['mat'] != 'IFACE'], 0.03, 0.5), c, mat('P4_grey', (0.45, 0.45, 0.5)))
    tubes('P4_byp_zone_members', seg([m for m in mem if m['bypass'] is not None]), c, mat('P4_bypass', (0.95, 0.45, 0.1)))
    ev = mat('P4_event', (0.9, 0.1, 0.1), alpha=0.25)
    for x in d['stations']:
        for az in (30.0, 150.0, 270.0):
            q = (x+dx, 5.0*math.cos(math.radians(az)), 5.0*math.sin(math.radians(az)))
            tubes(f'P4_event_R2.5_X{x:+.1f}_az{az:.0f}', [(q, (q[0]+0.01, q[1], q[2]), 2.5)], c, ev, sides=16)
    # 07 WSI hardening members (SH-01..10) as PSA sized them
    c = V('07_WSI_hardening_SH01-10')
    tubes('P4_hard_context', seg([m for m in mem if not m['hard'] and m['mat'] != 'IFACE'], 0.03, 0.5), c, mat('P4_grey', (0.45, 0.45, 0.5)))
    hs = [m for m in mem if m['hard']]
    if hs:
        tubes('P4_hard_members', seg(hs, 0.08), c, mat('P4_hard', (0.2, 0.85, 0.9)))
    # 08 R9 spine: slides coloured by FE travel (full tanks), crushable stops, the S-HUB sleeve (accepted residual risk)
    c = V('08_R9_spine_stops_travel_sleeve')
    tubes('P4_spine', seg([m for m in mem if m['fam'] == 'spine'], 0.1), c, mat('P4_spine', (0.2, 0.8, 0.5), alpha=0.6))
    edges = [0.03, 0.04, 0.05]; cols = ramp(4, (0.2, 0.6, 0.9), (0.95, 0.85, 0.2), (0.9, 0.2, 0.1))
    for k in range(4):
        pts = [s for s in d['slides'] if s['travel_m'] is not None and sum(1 for e in edges if abs(s['travel_m']) > e) == k]
        if pts:
            lo = ['', '30', '40', '50'][k]; hi = ['30', '40', '50', ''][k]
            tubes(f'P4_slide_stop_travel_{lo}..{hi}mm', [(nodes[s['a']], (nodes[s['a']][0]+0.6, nodes[s['a']][1], nodes[s['a']][2]), 0.35)
                                                         for s in pts], c, mat(f'P4_trav{k}', cols[k]), sides=10)
    sl = d['sleeve']
    tubes('P4_R9D_sleeve_S-HUB_accepted_residual_risk', [((sl['x0']+dx, 0, 0), (sl['x1']+dx, 0, 0), sl['r'])], c,
          mat('P4_sleeve', (0.6, 0.1, 0.7), alpha=0.35), sides=24)
    return top


def note(root, d):
    c = coll('WORK_PSA_P4_00_README', root)
    lines = ['PSA PHASE IV REVIEW (STUDY / NONCANON, NOT APPROVED)',
             f"WSI-1.1 converged point (it2 closure): structure {d['structure_t']:.0f} t members (+ joints = line), lambda {d['lam']:.2f}, f1 {d['f1']:.3f} Hz",
             'Toggle the WORK_P4 view collections (01 shown). Production 11_STRUCTURE, 13_THERMAL and WSI review layers hidden, never deleted.',
             '03 utilisation: red > 1   04/05 mode shapes scaled to 8 m',
             '06 orange: pair-loss bypass zones X -55 / +1 / +57 (research); red spheres R 2.5 m events',
             '07 cyan: WSI hardening SH-01..10 members as sized by PSA',
             '08 spine slides: blue < 30 mm ... red > 50 mm travel; violet sleeve = rotor-bay spine cut, accepted residual risk (owner 2026-12-04)',
             'MAT2 (-226 t complete) is a numbers comparison on WSI-1.0: see REPORT_PSA_PHASE4.md']
    cu = bpy.data.curves.new('P4_readme', 'FONT'); cu.body = '\n'.join(lines); cu.size = 4.0
    o = bpy.data.objects.new('P4_README', cu); c.objects.link(o); o.location = (-150.0, 0.0, 70.0); o.rotation_euler = (math.radians(90), 0, 0)
    o.data.materials.append(mat('P4_text', (1, 1, 1), emit=1.0))


def cameras(root):
    c = coll('WORK_PSA_P4_cameras', root)
    def cam(name, loc, tgt, lens=30):
        cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 5000
        o = bpy.data.objects.new(name, cd); c.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    main = cam('P4_CAM_whole_structure', (150.0, -330.0, 150.0), (0.0, 0.0, 0.0))
    cam('P4_CAM_bypass_X+1', (-15.0, -70.0, 35.0), (-32.0, 0.0, 0.0), 28)
    cam('P4_CAM_rotor_bay_spine', (110.0, -140.0, 60.0), (68.0, 0.0, 0.0), 35)
    bpy.context.scene.camera = main


def main():
    root = coll('WORK_PSA_PHASE4', bpy.context.scene.collection)
    d = json.loads((RES/f'{LEAD}.json').read_text())
    note(root, d); build(d, root); cameras(root)
    for c in bpy.data.collections:
        if c.name.startswith(('11_STRUCTURE', '13_THERMAL')) or c.name == 'WORK_WSI_11':
            lc = find_layer(bpy.context.view_layer.layer_collection, c.name)
            if lc:
                lc.hide_viewport = True
            c.hide_render = True
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTF), compress=True)
    print('saved', OUTF)


main()
