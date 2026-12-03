"""WSI-1.0 architecture generators (owner 2026-12-02 production-integration brief): the parts the architecture owns
(src/wayfarer/architecture.py OWNERS) drawn from data/architecture. Each physical component is drawn once: where the architecture owns a
part, the older production generator skips it (revision.structure cage, storage deck/keel/collar ties, the forward bypass collar).

structure(c, s): the PSA-sized primary structure, one mesh per member group (longerons, frames, diagonals, deck, keels, collar, guides, ties,
transition and hub cone), node fittings at every primary joint, and the sector interfaces the radiator root booms and stays land on.
The FE-only members (load introduction links, vessel-wall links) are analysis geometry and are never drawn; the thrust ring, the nozzle
pickups and the spine stay with revision.structure, which draws them in their production form (PSA sized the same parts)."""
import math
from functools import lru_cache

import architecture
from common import cylinder_mesh, empty, material, mesh, tag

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


def _route_points(s):
    """Axis points of the HUM-001 suited crew routes (human_entry.route_bodies), the route the production model protects."""
    import human_entry
    return [p for bodies in human_entry.route_bodies(s).values() for _, axis in bodies for p in axis]


def route_clip(s, M):
    """WSI-1.0 crew bore (WSI-P27): PSA sized a solid spine with no crew route; the production suited route (HUM-001) is protected, so
    every drawn member span that would enter the suited envelope (radius + member radius + 0.05 m) is cut back to it. Returns the members
    with their spans clipped (a member may split in two) and the number cut. The cut ends need portal frames round the route, OPEN for PSA;
    mass stays with the ledger."""
    R = s['human_entry']['mannequin']['suited_envelope_diameter_m']/2; P = _route_points(s)
    lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
    out, cut = [], 0
    for m in M:
        a, b = m['p0'], m['p1']; c = R+m['r']+0.05
        if any(min(a[i], b[i])-c > hi[i] or max(a[i], b[i])+c < lo[i] for i in range(3)):
            out.append(m); continue
        near = [p for p in P if all(min(a[i], b[i])-c <= p[i] <= max(a[i], b[i])+c for i in range(3))]
        if not near:
            out.append(m); continue
        L = math.dist(a, b); n = max(2, int(L/0.05)+1); inside = []
        for k in range(n+1):
            q = [a[i]+(b[i]-a[i])*k/n for i in range(3)]
            inside.append(any(math.dist(q, p) < c for p in near))
        if not any(inside):
            out.append(m); continue
        cut += 1; k = 0
        while k <= n:
            if inside[k]:
                k += 1; continue
            j = k
            while j+1 <= n and not inside[j+1]:
                j += 1
            if j > k:
                out.append({**m, 'p0': tuple(a[i]+(b[i]-a[i])*k/n for i in range(3)), 'p1': tuple(a[i]+(b[i]-a[i])*j/n for i in range(3)), 'route_cut': True})
            k = j+1
    return out, cut


def structure(c, s):
    M, cuts = route_clip(s, [m for m in architecture.members(s) if m['fam'] in DRAWN]); groups = {}
    R = s['human_entry']['mannequin']['suited_envelope_diameter_m']/2; P = _route_points(s)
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
        rc = sum(1 for m in ms if m.get('route_cut'))
        if rc:
            obj['route_cut_spans'] = rc
            obj['engineering_status'] = ('OPEN WSI-P27: %d member spans cut back to the HUM-001 suited crew route; PSA portal frames round the '
                                         'route not designed (mass unchanged in the ledger)' % rc)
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
        if any(math.dist(p, q) < R+r+0.05 for q in P if abs(q[0]-p[0]) < R+r+0.05):
            continue          # a joint on the cut route (its members end at the portal, WSI-P27)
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


def _P(x, a, u, t):
    """Point at axial x on the blade plane at azimuth a (rad): u radial from the axis along the plane, t normal to it (+ toward the blade's
    local +z, the SP-51 crawler face)."""
    return (x, u*math.cos(a)-t*math.sin(a), u*math.sin(a)+t*math.cos(a))


def thermal_hardware(c, s):
    """The WSI-1.0 blade hardware the production radiator generator has no parameters for, on the three production blade planes:
    the H6a four-trunk column on the -z face with its shared saddles and section branches, the forward-pointing HOT fin manifolds and the
    split LOW forward tabs. Mass stays in the architecture ledger (ISSA thermal rows); these meshes carry none."""
    C = architecture.config(s)['radiators']; h = C['h6a']; d = architecture.dx(s); lay = architecture.radiator_layout(s)
    CF = architecture.config(s)
    m_tr = material('H6a_Trunk', (.42, .40, .38)); m_sad = material('H6a_Saddle', (.30, .31, .33)); m_man = material('Hot_Fin_Manifold', (.20, .22, .24))
    m_tab = material('RadiatorZoneLOW_Tab', (.66, .84, .98))
    r_tr = h['r_outer_m']; x0, x1 = h['x'][0]+d, h['x'][1]+d
    for a_deg in architecture.blades(s):
        a = math.radians(a_deg); tag_ = f'{a_deg:.0f}'
        xa = h6a_aft_station(s)                   # the column runs from the ISSA aft manifold (drive HX interface, pumps) to the HOT front
        trunks = [dict(p0=_P(xa, a, t['u'], t['t']), p1=_P(x1-0.3, a, t['u'], t['t']), r=r_tr) for t in h['trunks']]
        o = mesh(c, f'Arch_H6a_Trunk_Column_{tag_}', *_segments(trunks, 12), m_tr, kind='radiator_trunk')
        _stamp(o, s, role='H6a Li supply/return trunks, two redundant pairs (A low, B high), insulated (FT-01); column on the -z face 2.17 m off the '
               'blade plane, 0.15 m clear of the root chords, +z face kept for the SP-51 crawler', blade_az=a_deg, trunks=len(h['trunks']),
               diameter_m=round(h['D_m'], 4), mass_owner='architecture ledger TH-H6A-TRUNKS', note=h['note'],
               aft_run='OPEN WSI-P21: WSI-1.0 places the column over the active HOT root; ISSA drew its aft manifold (pumps, valves, drive HX '
                       'interface) at the legacy drive HX, inside the Vertex cluster bay. Here the manifold sits just forward of the cluster bay and the '
                       'column starts there; the H6a-to-cluster hot interface is not designed')
        sad = []
        for q in CF['mounts']:
            if q.get('item') == 'TH-H6A-TRUNKS' and abs(q.get('blade_az', -1)-a_deg) < 1e-6:
                sad.append(dict(p0=_P(q['x']+d, a, h['trunks'][0]['u']-r_tr-0.12, h['trunks'][0]['t']), p1=_P(q['x']+d, a, h['trunks'][-1]['u']+r_tr, h['trunks'][0]['t']),
                                r=0.10 if q['type'] == 'anchor' else 0.07))
        o = mesh(c, f'Arch_H6a_Saddles_{tag_}', *_segments(sad, 8), m_sad, kind='radiator_trunk_support')
        _stamp(o, s, role='H6a shared saddle towers (anchor thick, slide thin) on PSA casing frames', blade_az=a_deg, saddles=len(sad),
               mass_owner='architecture ledger TH-H6A-TRUNKS')
        br = []
        for x in h['branches_x']:
            for k, side in ((0, -1), (2, 1)):
                t = h['trunks'][k]; br.append(dict(p0=_P(x+d, a, t['u'], t['t']+r_tr), p1=_P(x+d, a, lay['r_root']+0.65, side*0.2), r=0.12))
        o = mesh(c, f'Arch_H6a_Branches_{tag_}', *_segments(br, 8), m_tr, kind='radiator_trunk')
        _stamp(o, s, role='section branches: pair A to the -z root header, pair B through the root transition band to the +z header',
               blade_az=a_deg, branches=len(br), mass_owner='architecture ledger TH-H6A-TRUNKS')
        man, x = [], lay['manifold_x'][0]
        while x <= lay['hot_x'][1]+1e-6:
            for sgn in (-1, 1):
                man.append(dict(p0=_P(x, a, lay['r_root']+0.4, sgn*0.12), p1=_P(x, a, lay['r_outer']-0.3, sgn*0.12), r=0.05))
            x += lay['manifold_pitch_m']
        o = mesh(c, f'Arch_Hot_Fin_Manifolds_{tag_}', *_segments(man, 6), m_man, kind='radiator_manifold')
        _stamp(o, s, role='HOT fin manifolds (DR-3D-04): Li heat-pipe fins point forward 1.47 m from each radial manifold', blade_az=a_deg,
               manifolds=len(man)//2, pitch_m=lay['manifold_pitch_m'], planform_m2=0.0, emitting=False,
               mass_owner='architecture ledger HOT fin manifolds')
        lt = lay['low_tabs']; tx0, tx1 = lt['x'][0]+d, lt['x'][1]+d; r0, r1 = lt['r']
        for sgn, side in ((-1, 'A'), (1, 'B')):
            w = sgn*lt['t_offset_m']; th = 0.03
            vs = [_P(xx, a, rr, w+dt) for dt in (-th, th) for xx, rr in ((tx0, r0), (tx1, r0), (tx1, r1), (tx0, r1))]
            fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
            o = mesh(c, f'Arch_LOW_Tab_{tag_}_{side}', vs, fs, m_tab, kind='radiator_tab')      # own kind: not a blade cell (FGR-005 blade measures)
            _stamp(o, s, role='LOW forward tab: single-face panel 1.0 m off the blade plane, straddling the bypass collar truss (outer face white, '
                   'inner face low-e), hung from the collar truss nodes on sliding clevises', blade_az=a_deg, thermal_zone='LOW', radiator_section='LOW',
                   planform_m2=(tx1-tx0)*(r1-r0), emitting_faces=1, mass_owner='architecture ledger RAD-LOWTAB + WSI split-panel row', note=lt['note'])


ASSEMBLIES = 'data/architecture/wsi_1_0_assemblies.json'
RELOCATIONS = 'data/architecture/relocations.toml'      # route-clearing placement changes (declared)


@lru_cache(maxsize=2)
def _assemblies(rel):
    import json
    return json.loads((architecture.ROOT/rel).read_text())


def assemblies(s):
    return _assemblies((s.get('architecture') or {}).get('assemblies', ASSEMBLIES))


def h6a_aft_station(s):
    """Production x where the H6a column and its aft manifold start: 1.2 m forward of the Vertex cluster's forward bay face (the ISSA
    aft manifold, drawn at the legacy drive HX inside today's cluster bay, moves forward rigidly to clear it; WSI-P21)."""
    d = architecture.dx(s); x = assemblies(s)['h6a_aft_x']+d
    import vertex_cluster
    if vertex_cluster.active(s):
        st = vertex_cluster.stations(s); x = max(x, st['bay']+st['bay_length']/2+1.2)
    return x


RING_ASSETS = ('HABITAT_A', 'HABITAT_B')


def _owner_asset(p):
    """The production asset that holds an ISSA part. ISSA's HABITAT rows split three ways because WF_HABITAT is only the assembly of the
    two ring assets: the ring ECLSS units (ECLSS_A*, ECLSS_B*) ride in their rotating ring, the axial hub ORUs, ducts and flight
    computers are non-rotating spine equipment (SERVICE)."""
    import re
    if p['subsystem'] != 'HABITAT':
        return p['subsystem']
    m = re.match(r'ECLSS_([AB])\d', p['name'])
    return f'HABITAT_{m.group(1)}' if m else 'SERVICE'


def machinery(c, s, subsystem):
    """The ISSA engineering assemblies of one production subsystem (data/architecture/wsi_1_0_assemblies.json, exported from the ISSA 3D
    integration with the WSI-1.0 placement corrections): one mesh per part as ISSA built it (M2-M3), in the production frame. Mass stays in
    the architecture ledger; the parts carry their ISSA meaning, mass share, maturity and register as properties."""
    from mathutils import Matrix
    import bpy
    A = assemblies(s); d = architecture.dx(s); shift = Matrix.Translation((d, 0, 0)); mats = {}; made = {}; n = 0
    import tomllib
    RL = tomllib.loads((architecture.ROOT/RELOCATIONS).read_text())['relocation']
    for p in A['parts']:
        if _owner_asset(p) != subsystem:
            continue
        rl = next((r for r in RL if p['name'].startswith(tuple(r['match']))), None)
        if rl and rl.get('skip'):
            continue
        T = shift if not rl else Matrix.Translation((rl.get('dx', 0.0), rl.get('dy', 0.0), rl.get('dz', 0.0))) @ shift
        if p['family'] == 'h6a_hardware' and '_Aft_' in p['name']:
            if p['name'].endswith('_Aft_PumpRemoval'):
                continue          # ISSA path to the legacy drive-bay hatch: no longer a route (WSI-P21)
            T = Matrix.Translation((h6a_aft_station(s)-(A['h6a_aft_x']+d), 0, 0)) @ shift
        key = p['mesh']
        if key not in made:
            m = A['meshes'][key]; me = bpy.data.meshes.new('Arch_'+key); me.from_pydata([tuple(v) for v in m['v']], [], [tuple(f) for f in m['f']]); me.update()
            made[key] = me
        col = tuple(p['colour']); mk = f"Arch_{p['family']}_{'%.2f_%.2f_%.2f' % col}"
        if mk not in mats:
            mats[mk] = material(mk, col)
        me = made[key]
        if not me.materials:
            me.materials.append(mats[mk])
        o = bpy.data.objects.new('Arch_'+p['name'], me); c.objects.link(o)
        o.matrix_world = T @ Matrix([p['matrix'][4*i:4*i+4] for i in range(4)])
        if rl:
            o['relocation'] = rl['id']
        tag(o, 'Arch_'+p['name'], kind='architecture_assembly', source=p['props'].get('register') or 'ISSA C1.0 via WSI-1.0')
        if subsystem in RING_ASSETS:      # ring-mounted units turn with their rotor (parented in the rotor frame like the hub parts)
            rotor = bpy.data.objects[f'Rotor_{RING_ASSETS.index(subsystem)+1}']
            o.parent = rotor; o.matrix_parent_inverse = rotor.matrix_world.inverted()
        _stamp(o, s, family=p['family'], mass_owner='architecture ledger (ISSA rows)',
               **{('issa_row_share_t' if k == 'mass_t' else k): v for k, v in p['props'].items()})   # a pointer to the ledger row's share, never summed
        n += 1
    if subsystem == 'THERMAL':
        mat = material('NaK_Loop', (.62, .46, .20))
        for q in A['tubes']:
            pts = [(x+d, y, z) for x, y, z in q['points']]
            ms = [dict(p0=a, p1=b, r=q['r']) for a, b in zip(pts, pts[1:])]
            o = mesh(c, 'Arch_'+q['name'], *_segments(ms, 10), mat, kind='architecture_assembly')
            _stamp(o, s, family='nak_loops', role='NaK transport loop from the L2 power unit to the L2 section headers (inside the casing, branches '
                   'turned to the production blade planes)', mass_owner='architecture ledger (ISSA L2 rows)')
            n += 1
    return n
