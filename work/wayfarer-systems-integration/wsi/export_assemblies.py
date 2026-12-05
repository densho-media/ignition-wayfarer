"""ISSA engineering assemblies -> data/architecture/wsi_1_0_assemblies.json (WSI-1.0 production promotion, CP-4).

Reads the ISSA 3D-integration review (work/ship-systems-architecture/REVIEW_I3D.blend, ISSA C1.0 assemblies at M2-M3) and writes every
promoted part as mesh data in the WSI frame, with the WSI-1.0 placement corrections applied, so the production generator
(components/architecture_parts.machinery) draws the same assemblies without primitive envelopes:

  * blade-attached parts (H6a in-line and aft manifold hardware, L2 section internals, NaK branches) move from the ISSA literal blade planes
    90/210/330 to the production planes 30/150/270 (WSI radiator correction 2026-12-02);
  * H6a in-line parts follow their trunk from the ISSA placement to the WSI four-trunk column on the -z face (blades.h6a_layout);
  * L2 internals move 0.4994 m aft with the WSI HOT front;
  * EXT-TA turns from az 270 to az 210 (WSI-1.0), the cryocooler stations take their WSI positions (farm forward end);
  * parts that the production model or another WSI generator already draws are not exported (one geometry per component): trunks, root
    headers and saddles (WSI column, production blade headers), L2 face sheets (production radiator_zones), farm, HOT manifolds and LOW tabs
    (CP-3), CMGs, star trackers and nav beacon (production exterior hardware), the superseded MRU rail, the L1 bus duplicate slot.

    /snap/bin/blender -b work/ship-systems-architecture/REVIEW_I3D.blend --python work/wayfarer-systems-integration/wsi/export_assemblies.py
"""
import json
import math
import re
import subprocess
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(bpy.data.filepath).resolve().parents[2]
CFG = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())
RAD = json.loads((ROOT/'work/ship-systems-architecture/results/i3d_radiators.json').read_text())
OUT = ROOT/'data/architecture/wsi_1_0_assemblies.json'
ROT = -60.0                                  # ISSA blade planes 90/210/330 -> production 30/150/270
LAY = CFG['radiators']['layout']; H6 = CFG['radiators']['h6a']
L2_SHIFT = LAY['l2_x'][0]-41.02056207739442    # ISSA L2 root x 41.0206 -> WSI 40.5206

# collection -> (family, production subsystem, rule)
GROUPS = {
    'WORK_I3D_C_POWER_UNIT_1': ('power_unit', 'POWER_STORAGE', 'keep'), 'WORK_I3D_C_POWER_UNIT_2': ('power_unit', 'POWER_STORAGE', 'keep'),
    'WORK_I3D_C_POWER_UNIT_3': ('power_unit', 'POWER_STORAGE', 'keep'),
    'WORK_I3D_C_DISTRICT_SERVICES': ('district_services', 'POWER_STORAGE', 'district'),
    'WORK_I3D_D_H6A_BLADE_90': ('h6a_hardware', 'THERMAL', 'h6a'), 'WORK_I3D_D_H6A_BLADE_210': ('h6a_hardware', 'THERMAL', 'h6a'),
    'WORK_I3D_D_H6A_BLADE_330': ('h6a_hardware', 'THERMAL', 'h6a'),
    'WORK_I3D_E_L2_SECTION_90': ('l2_internals', 'THERMAL', 'l2'), 'WORK_I3D_E_L2_SECTION_210': ('l2_internals', 'THERMAL', 'l2'),
    'WORK_I3D_E_L2_SECTION_330': ('l2_internals', 'THERMAL', 'l2'),
    'WORK_I3D_E_L2_TRANSPORT_LOOPS': ('nak_loops', 'THERMAL', 'nak'),
    'WORK_I3D_F_ELECTRICAL': ('electrical', 'POWER_STORAGE', 'keep'),
    'WORK_I3D_G_ECLSS': ('eclss', 'HABITAT', 'keep'),
    'WORK_I3D_H_LOGISTICS': ('logistics', 'SERVICE', 'logistics'),
    'WORK_I3D_I_CRYO_GNC': ('cryo_gnc', 'STORAGE', 'cryo'),
    'WORK_I3D_X_MRU': ('mru', 'SERVICE', 'mru'),
    'WORK_I3D_X_REMOVAL_SWEEPS': ('removal_envelopes', 'SERVICE', 'envelope'),
}
SKIP_H6A = re.compile(r'_(A|B)_(Supply|Return)$|_Header[AB]$|_Slide\d+$|_Anchor\d+$')
MESHES, PARTS, SKIPPED = {}, [], {}


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, 'X')


def centre(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return sum(bb, Vector())/8.0


def local_ut(p, az):
    a = math.radians(az)
    return p.y*math.cos(a)+p.z*math.sin(a), -p.y*math.sin(a)+p.z*math.cos(a)


def from_ut(x, u, t, az):
    a = math.radians(az)
    return Vector((x, u*math.cos(a)-t*math.sin(a), u*math.sin(a)+t*math.cos(a)))


def blade_of(cname):
    return float(cname.rsplit('_', 1)[1])


def issa_trunks(c, az):
    """ISSA trunk axes of one blade (u, t), from the trunk segment objects."""
    out = {}
    for o in c.objects:
        m = re.search(r'_(A|B)_(Supply|Return)$', o.name)
        if m:
            out[f'{m.group(1)}_{m.group(2)}'] = local_ut(centre(o), az)
    return out


def mesh_key(me):
    if me.name not in MESHES:
        MESHES[me.name] = dict(v=[[round(c, 4) for c in v.co] for v in me.vertices], f=[list(p.vertices) for p in me.polygons])
    return me.name


def props(o):
    keep = ('meaning', 'mass_t', 'maturity', 'register', 'failure_domain', 'interfaces', 'material', 'modules', 'replacement', 'note', 'track')
    return {k: (o[k] if isinstance(o[k], (int, float, str)) else str(o[k])) for k in keep if k in o.keys()}


def colour(o):
    m = o.active_material
    return [round(c, 3) for c in (m.diffuse_color[:3] if m else (0.5, 0.5, 0.5))]


def add(o, fam, sub, T=Matrix.Identity(4), name=None, extra=None):
    if o.type != 'MESH' or not o.data.polygons:
        return
    M = T @ o.matrix_world
    PARTS.append(dict(name=re.sub(r'^I3D_', '', name or o.name), family=fam, subsystem=sub, mesh=mesh_key(o.data),
                      matrix=[round(M[i][j], 6) for i in range(4) for j in range(4)], colour=colour(o), props=dict(props(o), **(extra or {}))))


def skip(o, why):
    SKIPPED.setdefault(why, []).append(o.name)


AFT_RUN = []


def h6a(c, fam, sub):
    AFT_RUN.extend(min((o.matrix_world @ Vector(v)).x for v in o.bound_box) for o in c.objects if re.search(r'_(A|B)_(Supply|Return)$', o.name))
    az0 = blade_of(c.name); az1 = (az0+ROT) % 360.0; tr = issa_trunks(c, az0)
    wsi = {f"{t['pair']}_{t['leg']}": (t['u'], t['t']) for t in H6['trunks']}
    for o in c.objects:
        if SKIP_H6A.search(o.name):
            skip(o, 'H6a trunk / root header / saddle: drawn by the WSI column (architecture_parts.thermal_hardware) and the production blade headers')
            continue
        p = centre(o); u, t = local_ut(p, az0)
        if 'CrossFeed' in o.name:          # between the pairs: the column centre shift
            du = sum(wsi[k][0]-tr[k][0] for k in tr)/4; dt = sum(wsi[k][1]-tr[k][1] for k in tr)/4
        else:
            k = min(tr, key=lambda q: (tr[q][0]-u)**2+(tr[q][1]-t)**2); du, dt = wsi[k][0]-tr[k][0], wsi[k][1]-tr[k][1]
        # blade-local move to the WSI column (in the ISSA plane), then the turn to the production plane
        d = from_ut(0.0, du, dt, az0)
        T = rx(ROT) @ Matrix.Translation(d)
        nm = o.name.replace(f'_{az0:.0f}_', f'_{az1:.0f}_')
        add(o, fam, sub, T, nm, dict(blade_az=az1, issa_blade_az=az0, wsi_move='to the WSI four-trunk column, production blade plane'))


def l2(c, fam, sub):
    az0 = blade_of(c.name); az1 = (az0+ROT) % 360.0
    for o in c.objects:
        if '_FaceM' in o.name or '_FaceP' in o.name:
            skip(o, 'L2 face sheets: production radiator_zones_geometry draws the L2 sheet (area authority)')
            continue
        T = Matrix.Translation((L2_SHIFT, 0, 0)) @ rx(ROT)
        add(o, fam, sub, T, o.name.replace(f'_{az0:.0f}_', f'_{az1:.0f}_'), dict(blade_az=az1, issa_blade_az=az0, wsi_move='production blade plane, 0.4994 m aft with the HOT front'))


def loops():
    """NaK transport loops from the ISSA polylines: main runs as built; each branch keeps its loop end, runs round the casing wall to the
    production blade plane and rises to the turned L2 header."""
    tubes = []
    for q in RAD['loops']:
        if q['kind'] == 'box':          # flow-control valves and EM pumps: exported as meshes (nak_loops family)
            continue
        if q['kind'] == 'seg':
            tubes.append(dict(name=f"NaK_U{q['unit']}_{q['leg']}", points=[q['p0'], q['p1']], r=q['r']))
            continue
        pts = [Vector(p) for p in q['points']]; p0 = pts[0]
        rest = [rx(ROT) @ p for p in pts[1:]]
        rest = [Vector((p.x+L2_SHIFT if p.x > 40.6 else p.x, p.y, p.z)) for p in rest]
        a0 = math.degrees(math.atan2(p0.z, p0.y)); a1 = math.degrees(math.atan2(rest[0].z, rest[0].y)); r0 = math.hypot(p0.y, p0.z)
        da = (a1-a0+180.0) % 360.0-180.0; n = max(1, int(abs(da)/8.0))
        arc = [Vector((p0.x, r0*math.cos(math.radians(a0+da*k/n)), r0*math.sin(math.radians(a0+da*k/n)))) for k in range(1, n+1)]
        leg = re.sub(r'(\d+)$', lambda m: f'{(float(m.group(1))+ROT) % 360:.0f}', q['leg'])
        tubes.append(dict(name=f"NaK_U{q['unit']}_{leg}", points=[list(p0)]+[list(p) for p in arc+rest], r=q['r']))
    return tubes


def main():
    eq = {e['id']: e for e in CFG['equipment']}
    for cname, (fam, sub, rule) in GROUPS.items():
        c = bpy.data.collections[cname]
        if rule == 'h6a':
            h6a(c, fam, sub); continue
        if rule == 'l2':
            l2(c, fam, sub); continue
        for o in c.objects:
            n = o.name
            if rule == 'nak' and not ('FlowControl' in n or 'EMPump' in n):
                skip(o, 'NaK loop runs: rebuilt from the ISSA polylines on the production blade planes (tubes)'); continue
            if rule == 'district' and n.endswith('L1_Bus_Slot'):
                skip(o, 'L1 bus slot: the electrical family draws the L1 bus itself (EL_L1Bus)'); continue
            if rule == 'district' and (n.startswith('I3D_RemovalRoute') or n.startswith('I3D_Path_')):
                add(o, 'removal_envelopes', 'SERVICE'); continue
            if rule == 'logistics' and (n.endswith('MRU_Rail') or o.hide_render):
                skip(o, 'superseded MRU rail (the WSI MRU twin rail is in the mru family)'); continue
            if rule == 'logistics' and 'Dry_Store' in n:
                skip(o, 'relocated dry store: production storage draws the dry containers; BODY-M10 envelope in the ledger'); continue
            if rule == 'cryo' and 'GNC' in n:
                if 'Flight_computers' in n:
                    add(o, 'avionics', 'HABITAT'); continue
                skip(o, 'CMGs, star trackers and nav beacon: production exterior hardware and attitude generators draw them'); continue
            if rule == 'cryo' and 'Cryo_' in n:
                k = 'CRYO-'+n.split('Cryo_')[1]; cg = Vector(eq[k]['cg']); T = Matrix.Translation(cg-centre(o))
                add(o, fam, sub, T, extra=dict(wsi_move='WSI cryocooler station at the farm forward end', equipment=k)); continue
            if rule == 'mru' and 'EXT_TA' in n:
                p = centre(o); a0 = math.degrees(math.atan2(p.z, p.y)) % 360.0
                add(o, 'ext_ta', 'SERVICE', rx(210.0-a0 if abs(a0-270.0) < 45 else 0.0), extra=dict(wsi_move='EXT-TA from az 270 to az 210 (WSI-1.0)', issa_az=round(a0, 1)))
                continue
            add(o, fam, sub)
    sha = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    out = dict(schema='wsi-assemblies/1', config_id=CFG['provenance']['config_id'], frame='wsi-research (production adds architecture.dx)',
               source='work/ship-systems-architecture/REVIEW_I3D.blend (ISSA C1.0 3D integration) + results/i3d_radiators.json loops',
               exported_at_sha=sha, transforms=dict(blade_turn_deg=ROT, l2_shift_m=L2_SHIFT, h6a='to the WSI column', ext_ta_az=210.0),
               h6a_aft_x=round(min(AFT_RUN), 4),
               meshes=MESHES, parts=PARTS, tubes=loops(), skipped={k: sorted(v) for k, v in SKIPPED.items()})
    OUT.write_text(json.dumps(out, separators=(',', ':')))
    fams = {}
    for p in PARTS:
        fams[p['family']] = fams.get(p['family'], 0)+1
    print('WSI_ASSEMBLIES', OUT, OUT.stat().st_size, 'parts', len(PARTS), 'meshes', len(MESHES), 'tubes', len(out['tubes']), fams,
          {k: len(v) for k, v in SKIPPED.items()})


main()
