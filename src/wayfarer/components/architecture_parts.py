"""WSI-1.0 architecture generators (owner 2026-12-02 production-integration brief): the parts the architecture owns
(src/wayfarer/architecture.py OWNERS) drawn from data/architecture. Each physical component is drawn once: where the architecture owns a
part, the older production generator skips it (revision.structure cage, storage deck/keel/collar ties, the forward bypass collar).

structure(c, s): the PSA-sized primary structure, one mesh per member group (longerons, frames, diagonals, deck, keels, collar, guides, ties,
transition and hub cone), node fittings at every primary joint, and the sector interfaces the radiator root booms and stays land on.
The FE-only members (load introduction links, vessel-wall links) are analysis geometry and are never drawn; the thrust ring, the nozzle
pickups and the spine stay with revision.structure, which draws them in their production form (PSA sized the same parts)."""
import math
import architecture
from common import cylinder_mesh, empty, material, mesh

# member family -> (display material name, colour, role)
FAMILY = {
    'rail': ('Structure_Longeron_CFRP', (.22, .23, .25), 'CFRP-HM longeron (paired rails per sector, PSA-sized)'),
    'frame': ('Structure', (.30, .40, .48), 'Al-Li 2195 ring frame'),
    'modframe': ('Structure', (.30, .40, .48), 'Al-Li 2195 module frame (assembly division)'),
    'diag': ('Structure_Diagonal', (.36, .44, .50), 'Al-Li 2195 shear diagonal'),
    'trans': ('Structure_Fitting_Ti', (.62, .63, .66), 'Ti-6Al-4V thrust transition cone (thrust ring to the cage)'),
    'cone': ('Structure_Fitting_Ti', (.62, .63, .66), 'Ti-6Al-4V hub cone (spine to cage at the bypass)'),
    'tie': ('Structure_Tie', (.45, .47, .50), 'Al 5083 spine lateral tie (spine to frame)'),
    'collar': ('Structure_Bypass_Collar', (.40, .34, .30), 'TD-F bypass collar: Al-Li girder truss outside the habitat ring sweep'),
    'deck': ('Fuel_Deck', (.42, .44, .47), 'T-A farm thrust deck (Al-Li, PSA-sized)'),
    'keel': ('Fuel_Guide', (.36, .38, .42), 'T-A farm keel rail (Al 6061)'),
    'guide': ('Fuel_Guide', (.36, .38, .42), 'T-A farm forward guide frame (Al 5083)'),
}
DRAWN = tuple(FAMILY)                  # 'ring', 'spine', 'pickup' are drawn by revision.structure; 'iface' is analysis only
SIDES = 10


def _segments(ms, sides=SIDES):
    vs, fs = [], []
    for m in ms:
        v, f = cylinder_mesh(m['p0'], m['p1'], max(0.03, m['r']), sides)
        n = len(vs); vs += v; fs += [tuple(i+n for i in q) for q in f]
    return vs, fs


def _stamp(obj, s, **props):
    C = architecture.config(s)['provenance']
    obj['architecture'] = C['config_id']; obj['track'] = 'F'; obj['engineering_status'] = 'PROTOTYPE (Track F working configuration, PSA-sized)'
    obj['source_ref'] = 'architecture_wsi_1_0'; obj['provenance'] = f"{C['source_branch']} {C['source_commit']} ({C['closure_tag']})"
    for k, v in props.items():
        obj[k] = v
    return obj


def structure(c, s):
    M = architecture.members(s); groups = {}
    for m in M:
        if m['fam'] in DRAWN:
            groups.setdefault((m['fam'], m['group']), []).append(m)
    mats = {}
    for (fam, grp), ms in sorted(groups.items()):
        name, col, role = FAMILY[fam]
        mats.setdefault(name, material(name, col))
        obj = mesh(c, f"Arch_{grp.replace(':', '_').replace('-', '_')}", *_segments(ms), mats[name], kind='primary_structure')
        _stamp(obj, s, family=fam, group=grp, role=role, members=len(ms), material_code=ms[0]['mat'],
               mass_owner='architecture ledger STRUCTURE', max_axial_MN=round(max(abs(m['N_MN']) for m in ms), 3))
    # Node fittings: a Ti-6Al-4V joint where three or more primary members meet, sized by the largest member.
    deg, rmax, at = {}, {}, {}
    for m in M:
        if not m['primary'] or m['fam'] not in DRAWN:
            continue
        for p in (m['p0'], m['p1']):
            k = tuple(round(u, 4) for u in p); deg[k] = deg.get(k, 0)+1; rmax[k] = max(rmax.get(k, 0.0), m['r']); at[k] = p
    vs, fs = [], []
    for k, d in deg.items():
        if d < 3:
            continue
        r = max(0.12, min(1.25*rmax[k], 1.2)); p = at[k]
        v, f = cylinder_mesh((p[0]-r, p[1], p[2]), (p[0]+r, p[1], p[2]), r, 12)
        n = len(vs); vs += v; fs += [tuple(i+n for i in q) for q in f]
    obj = mesh(c, 'Arch_Node_Fittings', vs, fs, material('Structure_Fitting_Ti', (.62, .63, .66)), kind='primary_structure')
    _stamp(obj, s, family='fitting', role='explicit node fittings, Ti-6Al-4V (PSA joints): one per primary joint of >= 3 members',
           nodes=sum(1 for d in deg.values() if d >= 3), mass_owner='architecture ledger STRUCTURE (fittings inside the structure total)')


def sector_interfaces(c, s, stations, radius):
    """IF_SECTOR_<j>_<n>: where the radiator root booms and stays land on the architecture frames (thermal_geometry.stations snaps them to
    the frame stations), one per blade plane."""
    p = s['prototype']; st = s['structure']; phase = math.radians(p['ring_phase_deg'])
    sectors = [phase+n*math.tau/st['ring_nodes'] for n in st['sector_pickup_nodes']]
    frames = architecture.frame_stations(s); vs, fs = [], []
    for n, xx in enumerate(stations):
        off = min(abs(xx-f) for f in frames)
        for j, a in enumerate(sectors):
            e = empty(c, f'IF_SECTOR_{j}_{n}', (xx, radius*math.cos(a), radius*math.sin(a))); e['architecture'] = 'WSI-1.0'
            e['frame_offset_m'] = round(off, 3)
            if off > 0.05:
                e['engineering_status'] = ('OPEN WSI-P17: radiator load enters the paired longerons %.2f m from the nearest frame through a clamp '
                                           'fitting; PSA applied blade loads at the frames' % off)
            ca, sa = math.cos(a), math.sin(a)
            for dx_ in (-0.6, 0.6):           # clamp fitting across the paired longerons (8.6 deg either side of the plane at r 5)
                for r in (radius-0.55, radius+0.65):
                    for w in (-1.35, 1.35):
                        vs.append((xx+dx_, r*ca-w*sa, r*sa+w*ca))
            k = len(vs)-8; fs += [tuple(k+i for i in q) for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
    obj = mesh(c, 'Arch_Radiator_Load_Fittings', vs, fs, material('Structure_Fitting_Ti', (.62, .63, .66)), kind='primary_structure')
    _stamp(obj, s, family='fitting', role='radiator root boom and stay load fittings: Ti clamp across the paired longerons at each station and blade plane',
           mass_owner='architecture ledger STRUCTURE (fittings)')
