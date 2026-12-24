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
from common import cylinder_mesh, empty, material, mesh, revolve_mesh, tag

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
    'hard': ('Structure_Hardening', (.46, .42, .36), 'hardening member (WSI-P27, data/architecture/structure_hardening.toml): ring frame, portal '
             'cage or spine frame that carries the clipped members (first-order sizing, PSA to verify)'),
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


SADDLE_WIDTH = 1.35                   # of the member's radius


def land_on_tanks(s, M):
    """A member whose line passes through a tank's skin with both ends outside lands on the skin instead: it ends one radius off the surface at
    either side of the tank, each end carried by a saddle. Returns the members and the saddles (end, foot on the skin, radius); the structural
    record keeps the uncut members."""
    import eva_ship
    tanks = [p for p in eva_ship.solids(s) if p['part'] == 'tank']; out, saddles = [], []
    for m in M:
        a, b, r = m['p0'], m['p1'], m['r']; at = lambda u: tuple(a[i]+(b[i]-a[i])*u for i in range(3)); spans = [(0.0, 1.0)]
        for t in tanks if m['fam'] in ('deck', 'guide') else ():
            off = lambda u: eva_ship.distance_m(t, at(u))-r
            nearest = min((k/40 for k in range(41)), key=off)
            if off(nearest) >= 0 or min(off(0.0), off(1.0)) <= 0:
                continue
            lo, hi = _crossing(off, 0.0, nearest), _crossing(off, 1.0, nearest)
            spans = [part for u, v in spans for part in ((u, min(v, lo)), (max(u, hi), v)) if part[1] > part[0]]
            saddles += [(at(u), _foot(t, at(u)), SADDLE_WIDTH*r) for u in (lo, hi)]
        out += [m] if spans == [(0.0, 1.0)] else [{**m, 'p0': at(u), 'p1': at(v)} for u, v in spans]
    return out, saddles


def _crossing(off, outside, inside):
    for _ in range(30):
        middle = (outside+inside)/2
        outside, inside = (middle, inside) if off(middle) > 0 else (outside, middle)
    return outside


def _foot(tank, p):
    a, b = tank['a'], tank['b']; along = [b[i]-a[i] for i in range(3)]
    u = max(0.0, min(1.0, sum((p[i]-a[i])*along[i] for i in range(3))/sum(v*v for v in along)))
    q = [a[i]+along[i]*u for i in range(3)]; d = math.dist(p, q)
    return tuple(q[i]+(p[i]-q[i])*(tank['radius_m']-0.02)/d for i in range(3))


def structure(c, s):
    H, hrep = architecture.hardened_members(s)
    M, cuts = route_clip(s, [m for m in H if m['fam'] in DRAWN]); M, saddles = land_on_tanks(s, M); groups = {}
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
        hd = sorted({m['hardening'] for m in ms if m.get('hardening')})
        if hd:
            obj['hardening'] = ', '.join(hd)
            if fam == 'hard':
                obj['engineering_status'] = 'PROTOTYPE (WSI-P27 hardening, first-order sizing; PSA to verify)'
                obj['mass_owner'] = 'architecture ledger (WSI hardening structure row)'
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
    vs, fs = [], []; HD = _hardening(s); bore = next((e for e in HD.get('keepout', []) if e['id'] == 'SH-02'), None); collars = 0
    fl = HD.get('fitting_limit')
    for k, d in deg.items():
        if d < 3:
            continue
        r = max(0.12, min(1.25*rmax[k], 1.2)); p = at[k]
        if fl and fl.get('outer_r') and math.hypot(p[1], p[2])+r > fl['outer_r']:
            r = max(0.3, fl['outer_r']-math.hypot(p[1], p[2]))      # WSI-P22: a fitting stays inside the shield shadow
        if any(math.dist(p, q) < R+r+0.05 for q in P if abs(q[0]-p[0]) < R+r+0.05):
            continue          # a joint on the cut route (its members end at the portal, WSI-P27)
        if bore and bore['x'][0] <= p[0] <= bore['x'][1] and math.hypot(p[1], p[2]) < bore['r']+r:
            # a joint at the spine inside the crew trunk span: an annular Ti collar on the spine wall (WSI-P27 SH-02), never a solid node
            w = min(r, 0.45); v, f = revolve_mesh((p[0]-w, 0, 0), (p[0]+w, 0, 0), [(0, bore['r']), (2*w, bore['r']), (2*w, bore['r']+w), (0, bore['r']+w)], 24)
            collars += 1
        else:
            lo_x, hi_x = p[0]-r, p[0]+r
            if fl and math.hypot(p[1], p[2]) < fl['r_max']:
                b0, b1 = fl['band_x']
                if p[0] < b0 < hi_x:
                    hi_x = b0-0.05
                if lo_x < b1 < p[0]:
                    lo_x = b1+0.05
            v, f = cylinder_mesh((lo_x, p[1], p[2]), (hi_x, p[1], p[2]), r, 12)
        n = len(vs); vs += v; fs += [tuple(i+n for i in q) for q in f]
    obj = mesh(c, 'Arch_Node_Fittings', vs, fs, material('Structure_Fitting_Ti', (.62, .63, .66)), kind='primary_structure')
    _stamp(obj, s, family='fitting', role='explicit node fittings, Ti-6Al-4V (PSA joints): one per primary joint of >= 3 members',
           nodes=sum(1 for d in deg.values() if d >= 3), spine_collars=collars, mass_owner='architecture ledger STRUCTURE (fittings inside the structure total)')
    vs, fs = _segments([dict(p0=end, p1=foot, r=r) for end, foot, r in saddles], 12)
    _stamp(mesh(c, 'Arch_Tank_Saddles', vs, fs, material('Structure_Fitting_Ti', (.62, .63, .66)), kind='primary_structure'), s, family='fitting',
           role='saddles that carry the deck and guide members on the tank skin', saddles=len(saddles), mass_owner='architecture ledger STRUCTURE (fittings)')
    sleeves(c, s, [(m['p0'], m['p1'], m['r']) for m in M if m['fam'] in DRAWN], 'Arch_Casing_Sleeves_Structure',
            'primary members through the casing (CL-01)')
    for k, v in hrep.items():
        obj[f'hardening_{k}'] = (f"{v['problem']}: {v['resized']} members re-sized to the PSA hardened record (+{v['added_kg']/1e3:.2f} t)" if 'resized' in v else
                                 f"{v['problem']}: {v['clipped']} members clipped or repointed, {v['added']} added ({v['added_kg']/1e3:.2f} t added, {v['removed_kg']/1e3:.2f} t removed)")


def _hardening(s):
    import tomllib
    p = architecture.ROOT/architecture.HARDENING
    return tomllib.loads(p.read_text()) if p.exists() else {}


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
            sf = [x for q in _hardening(s).get('station_frame', []) for x in q['x']]
            if any(abs(xx-x) < 0.05 for x in sf):
                e['frame_offset_m'] = 0.0
                e['engineering_status'] = 'PROTOTYPE WSI-P17: the datum load enters a station frame at this station (structure_hardening SH-08)'
            elif off > 0.05:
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


LOW_TAB_THICKNESS_M = 0.06
LOW_TAB_ROLE = {
    'RELEASED': 'LOW forward tab: single-face panel 1.0 m off the blade plane, straddling the bypass collar truss (outer face white, inner face '
                'low-e), hung from the collar truss nodes on sliding clevises',
    'CANOPY': 'LOW forward tab over the farm (EC-H, #111): single-face panel beside the collar truss, white face outward to space, low-e back '
              'toward the vessels, hung from the collar:15/16 truss nodes on sliding clevises; same face area as the released tab'}


def _quad_normal(corners):
    a, b = ([corners[k][i]-corners[0][i] for i in range(3)] for k in (1, 3))
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def _slab(corners, normal, thickness_m):
    """A thin box on a planar quad: the emitting face on the normal side, the back face behind it."""
    h = thickness_m/2
    if sum(u*v for u, v in zip(_quad_normal(corners), normal)) < 0:
        corners = corners[::-1]
    vs = [tuple(p[i]-normal[i]*h for i in range(3)) for p in corners]+[tuple(p[i]+normal[i]*h for i in range(3)) for p in corners]
    return vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def thermal_hardware(c, s):
    """The WSI-1.0 blade hardware the production radiator generator has no parameters for, on the three production blade planes:
    the H6a four-trunk column on the -z face with its shared saddles and section branches, the forward-pointing HOT fin manifolds and the
    split LOW forward tabs. Mass stays in the architecture ledger (ISSA thermal rows); these meshes carry none."""
    C = architecture.config(s)['radiators']; h = C['h6a']; d = architecture.dx(s); lay = architecture.radiator_layout(s)
    CF = architecture.config(s)
    m_tr = material('H6a_Trunk', (.42, .40, .38)); m_sad = material('H6a_Saddle', (.30, .31, .33)); m_man = material('Hot_Fin_Manifold', (.20, .22, .24))
    m_tab = material('RadiatorZoneLOW_Tab', (.66, .84, .98))
    import reconciled
    low_tab_mode = reconciled.low_tabs_mode(s); low_tab_panels = reconciled.low_tab_panels(s)
    r_tr = h['r_outer_m']; x0, x1 = h['x'][0]+d, h['x'][1]+d
    for a_deg in architecture.blades(s):
        a = math.radians(a_deg); tag_ = f'{a_deg:.0f}'
        xa = h6a_aft_station(s)                   # the column runs from the ISSA aft manifold (drive HX interface, pumps) to the HOT front
        trunks = [dict(p0=_P(xa, a, t['u'], t['t']), p1=_P(x1-0.3, a, t['u'], t['t']), r=r_tr) for t in h['trunks']]
        o = mesh(c, f'Arch_H6a_Trunk_Column_{tag_}', *_segments(trunks, 12), m_tr, kind='radiator_trunk')
        _stamp(o, s, role='H6a Li supply/return trunks, two redundant pairs (A low, B high), insulated (FT-01); column on the -z face 2.17 m off the '
               'blade plane, 0.15 m clear of the root chords, +z face kept for the SP-51 crawler', blade_az=a_deg, trunks=len(h['trunks']),
               diameter_m=round(h['D_m'], 4), mass_owner='architecture ledger TH-H6A-TRUNKS', note=h['note'],
               aft_run='WSI-P21: the column starts at the aft manifold (pumps, valves, drive HX interface), 1.2 m forward of the Vertex cluster bay; '
                       'section S0 on the aft HOT sheet is fed from the manifold (branches, valves, bellows, fin manifolds). OPEN: the H6a-to-cluster '
                       'hot interface and the aft sheet view to the drive bay (WSI-P21b)')
        sad = []
        for q in CF['mounts']:
            if q.get('item') == 'TH-H6A-TRUNKS' and abs(q.get('blade_az', -1)-a_deg) < 1e-6:
                sad.append(dict(p0=_P(q['x']+d, a, h['trunks'][0]['u']-r_tr-0.12, h['trunks'][0]['t']), p1=_P(q['x']+d, a, h['trunks'][-1]['u']+r_tr, h['trunks'][0]['t']),
                                r=0.10 if q['type'] == 'anchor' else 0.07))
        o = mesh(c, f'Arch_H6a_Saddles_{tag_}', *_segments(sad, 8), m_sad, kind='radiator_trunk_support')
        _stamp(o, s, role='H6a shared saddle towers (anchor thick, slide thin) on PSA casing frames', blade_az=a_deg, saddles=len(sad),
               mass_owner='architecture ledger TH-H6A-TRUNKS')
        br = []
        S0 = h.get('aft_section')
        for x in h['branches_x']+([S0['stations']['branch_x']] if S0 else []):
            for k, side in ((0, -1), (2, 1)):
                t = h['trunks'][k]; br.append(dict(p0=_P(x+d, a, t['u'], t['t']+r_tr), p1=_P(x+d, a, lay['r_root']+0.65, side*0.2), r=0.12))
        o = mesh(c, f'Arch_H6a_Branches_{tag_}', *_segments(br, 8), m_tr, kind='radiator_trunk')
        _stamp(o, s, role='section branches: pair A to the -z root header, pair B through the root transition band to the +z header',
               blade_az=a_deg, branches=len(br), mass_owner='architecture ledger TH-H6A-TRUNKS')
        man, x = [], lay['manifold_x'][0]
        import thermal_geometry
        ch = thermal_geometry.chamfer(s)       # R3 (FDA Phase VI): manifolds stop 0.3 m inside the chamfer edge of the aft-outer corner
        while x <= lay['hot_x'][1]+1e-6:
            r_top = lay['r_outer']-0.3
            if ch is not None and x-lay['hot_x'][0] < ch['a']:
                r_top = min(r_top, lay['r_root']+(lay['r_outer']-lay['r_root'])*(x-lay['hot_x'][0])/ch['a']-0.3)
            if r_top > lay['r_root']+0.4+0.2:
                for sgn in (-1, 1):
                    man.append(dict(p0=_P(x, a, lay['r_root']+0.4, sgn*0.12), p1=_P(x, a, r_top, sgn*0.12), r=0.05))
            x += lay['manifold_pitch_m']
        o = mesh(c, f'Arch_Hot_Fin_Manifolds_{tag_}', *_segments(man, 6), m_man, kind='radiator_manifold')
        _stamp(o, s, role='HOT fin manifolds (DR-3D-04): Li heat-pipe fins point forward 1.47 m from each radial manifold', blade_az=a_deg,
               manifolds=len(man)//2, pitch_m=lay['manifold_pitch_m'], planform_m2=0.0, emitting=False,
               mass_owner='architecture ledger HOT fin manifolds')
        for panel in (q for q in low_tab_panels if q['az_deg'] == a_deg):
            o = mesh(c, panel['name'], *_slab(panel['corners'], panel['normal'], LOW_TAB_THICKNESS_M), m_tab, kind='radiator_tab')      # own kind: not a blade cell (FGR-005 blade measures)
            _stamp(o, s, role=LOW_TAB_ROLE[low_tab_mode], blade_az=a_deg, thermal_zone='LOW', radiator_section='LOW',
                   planform_m2=panel['face_area_m2'], emitting_faces=1, emitting_normal=[round(v, 6) for v in panel['normal']],
                   low_tabs=low_tab_mode, mass_owner='architecture ledger RAD-LOWTAB + WSI split-panel row', note=lay['low_tabs']['note'])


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


def aft_section_parts(s):
    """WSI-P21 (hardening 2026-12-03): H6a section S0 on the aft HOT sheet, fed from the aft manifold. Each blade gets the S1 hardware set
    (isolation valves, bellows, cross-feed, inspection port) moved to the S0 stations (radiators.h6a.aft_section, from
    work/wayfarer-systems-integration/wsi/p21_aft_section.py); the production blade-root coolant trunks are the S0 headers."""
    S0 = architecture.config(s)['radiators']['h6a'].get('aft_section')
    if not S0:
        return []
    out = []
    for p in assemblies(s)['parts']:
        if p['family'] == 'h6a_hardware' and '_S1_' in p['name']:
            key = p['name'].split('_S1_')[1]; M = list(p['matrix']); M[3] += S0['s1_shift_m'][key]
            props = dict(p['props'], meaning=p['props']['meaning'].replace('section 1', 'section 0 (aft sheet, WSI-P21)'), wsi_move='WSI-P21 S0 copy of S1')
            out.append(dict(p, name=p['name'].replace('_S1_', '_S0_'), matrix=M, props=props))
    return out


def machinery(c, s, subsystem):
    """The ISSA engineering assemblies of one production subsystem (data/architecture/wsi_1_0_assemblies.json, exported from the ISSA 3D
    integration with the WSI-1.0 placement corrections): one mesh per part as ISSA built it (M2-M3), in the production frame. Mass stays in
    the architecture ledger; the parts carry their ISSA meaning, mass share, maturity and register as properties."""
    from mathutils import Matrix, Vector
    import bpy
    A = assemblies(s); d = architecture.dx(s); shift = Matrix.Translation((d, 0, 0)); mats = {}; made = {}; n = 0
    import tomllib
    RL = tomllib.loads((architecture.ROOT/RELOCATIONS).read_text())['relocation']
    for p in A['parts']+aft_section_parts(s):
        if _owner_asset(p) != subsystem:
            continue
        rl = next((r for r in RL if p['name'].startswith(tuple(r['match']))), None)
        if rl and rl.get('skip'):
            continue
        if rl and rl.get('shifts'):          # per-prefix moves inside one entry
            sh = next(v for k2, v in rl['shifts'].items() if p['name'].startswith(k2))
            T = Matrix.Translation(tuple(sh)) @ shift
        else:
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
        W = T @ Matrix([p['matrix'][4*i:4*i+4] for i in range(4)])
        if rl and rl.get('pieces'):
            # a straight run cut where it crossed the hub sweeps (WSI-P26): each piece is the run clamped to its x range and shifted;
            # the hub service risers and trays (hub_services) carry it across the cut
            m = A['meshes'][key]; wv = [W @ Vector(v) for v in m['v']]
            for k, pc in enumerate(rl['pieces']):
                a, b = pc['x']; sh = Vector((pc.get('dx', 0.0), pc.get('dy', 0.0), pc.get('dz', 0.0)))
                vs = [(min(max(v.x, a), b)+sh.x, v.y+sh.y, v.z+sh.z) for v in wv]
                o = mesh(c, f"Arch_{p['name']}_P{k+1}", vs, [tuple(f) for f in m['f']], mats[mk], kind='architecture_assembly')
                o['relocation'] = rl['id']; o['piece_x'] = [max(a, min(v.x for v in wv)), min(b, max(v.x for v in wv))]
                _stamp(o, s, family=p['family'], mass_owner='architecture ledger (ISSA rows)',
                       **{('issa_row_share_t' if k2 == 'mass_t' else k2): v2 for k2, v2 in p['props'].items()})
                n += 1
            continue
        o = bpy.data.objects.new('Arch_'+p['name'], me); c.objects.link(o)
        o.matrix_world = W
        if rl:
            o['relocation'] = rl['id']
        tag(o, 'Arch_'+p['name'], kind='architecture_assembly', source=p['props'].get('register') or 'ISSA C1.0 via WSI-1.0')
        if subsystem in RING_ASSETS:      # ring-mounted units turn with their rotor (parented in the rotor frame like the hub parts)
            rotor = bpy.data.objects[f'Rotor_{RING_ASSETS.index(subsystem)+1}']
            o.parent = rotor; o.matrix_parent_inverse = rotor.matrix_world.inverted()
        _stamp(o, s, family=p['family'], mass_owner='architecture ledger (ISSA rows)',
               **{('issa_row_share_t' if k == 'mass_t' else k): v for k, v in p['props'].items()})   # a pointer to the ledger row's share, never summed
        n += 1
    if subsystem == 'SERVICE':
        n += hub_services(c, s)
    if subsystem == 'THERMAL':
        mat = material('NaK_Loop', (.62, .46, .20))
        nk = architecture.casing(s).get('nak'); segs = []
        def _nak(y, z):
            r = math.hypot(y, z)
            return (y*nk['main_r']/r, z*nk['main_r']/r) if nk and abs(r-nk['from_r']) < 1e-3 else (y, z)
        for q in A['tubes']:
            pts = [(x+d, *_nak(y, z)) for x, y, z in q['points']]
            segs += [(a, b, q['r']) for a, b in zip(pts, pts[1:])]
            ms = [dict(p0=a, p1=b, r=q['r']) for a, b in zip(pts, pts[1:])]
            o = mesh(c, 'Arch_'+q['name'], *_segments(ms, 10), mat, kind='architecture_assembly')
            _stamp(o, s, family='nak_loops', role='NaK transport loop from the L2 power unit to the L2 section headers (inside the casing, branches '
                   'turned to the production blade planes)', mass_owner='architecture ledger (ISSA L2 rows)')
            if nk:
                o['casing_clearance'] = f"mains moved in from r {nk['from_r']} to {nk['main_r']} m (WSI-P23): clear of the 150 mm casing"
            n += 1
        for o in [o for o in c.all_objects if o.name.endswith('_DrainLine') and o.type == 'MESH']:
            vs = [o.matrix_world @ v.co for v in o.data.vertices]; a = min(vs, key=lambda v: v.x); b = max(vs, key=lambda v: v.x)
            if math.hypot(a.y, a.z) > math.hypot(b.y, b.z):
                a, b = b, a
            segs.append((tuple(a), tuple(b), 0.05))
        sleeves(c, s, segs, 'Arch_Casing_Sleeves_Thermal', 'NaK branches and H6a drain lines through the casing (CL-02)'); n += 1
    return n


HUB_SERVICES = 'data/architecture/hub_services.toml'


def _sector(x0, x1, r0, r1, a0, a1, n=None):
    """Closed annular sector (x0..x1, r0..r1, azimuth a0..a1 degrees, a1 > a0; a full ring when a1-a0 >= 360): vertices and faces."""
    full = a1-a0 >= 359.999; n = n or max(2, int((a1-a0)/6)+1)
    angs = [math.radians(a0+(a1-a0)*k/n) for k in range(n+(0 if full else 1))]; m = len(angs); vs = []
    for x in (x0, x1):
        for r in (r0, r1):
            vs += [(x, r*math.cos(a), r*math.sin(a)) for a in angs]
    I = lambda xi, ri, k: (xi*2+ri)*m+(k % m)
    fs = []; segs = range(m if full else m-1)
    for k in segs:
        fs += [(I(0, 0, k), I(0, 1, k), I(0, 1, k+1), I(0, 0, k+1)), (I(1, 0, k), I(1, 0, k+1), I(1, 1, k+1), I(1, 1, k)),
               (I(0, 1, k), I(1, 1, k), I(1, 1, k+1), I(0, 1, k+1)), (I(0, 0, k), I(0, 0, k+1), I(1, 0, k+1), I(1, 0, k))]
    if not full:
        for k in (0, m-1):
            q = (I(0, 0, k), I(1, 0, k), I(1, 1, k), I(0, 1, k)); fs.append(q if k == 0 else tuple(reversed(q)))
    return vs, fs


def _radial_box(x0, x1, r0, r1, az, w):
    """A box standing radially at azimuth az (degrees): x0..x1 along the ship, r0..r1 out from the axis, w wide tangentially."""
    a = math.radians(az); u = (math.cos(a), math.sin(a)); t = (-math.sin(a), math.cos(a)); vs = []
    for x in (x0, x1):
        for r in (r0, r1):
            for sgn in (-1, 1):
                vs.append((x, u[0]*r+t[0]*sgn*w/2, u[1]*r+t[1]*sgn*w/2))
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return vs, fs


def hub_services(c, s):
    """WSI-P25/P26 (hardening 2026-12-03): the stationary service path across both habitat hubs (data/architecture/hub_services.toml):
    risers, manifolds, spine trays in the stator gaps, jogs and the ECLSS bundles from the hub rack. One mesh per element, each naming what
    it carries; mass in the WSI hardening mass row."""
    import tomllib
    p = architecture.ROOT/HUB_SERVICES
    if not p.exists():
        return 0
    H = tomllib.loads(p.read_text()); n = 0
    m_tray = material('Hub_Service_Tray', (.52, .50, .44)); m_duct = material('Hub_Service_ECLSS_Duct', (.40, .52, .46))
    m_el = material('Hub_Service_Riser', (.58, .48, .30))

    def put(name, vf, mat, **props):
        o = mesh(c, name, *vf, mat, kind='architecture_assembly')
        _stamp(o, s, family='hub_services', problem='WSI-P25/P26', mass_owner='architecture ledger (WSI hardening services row)',
               engineering_status='PROTOTYPE (WSI-P25/P26 hardening routing; sizes first-order)', **props)
        return o
    for k, q in H['manifold'].items():
        put(f'Arch_HubSvc_Manifold_{k.title()}', _sector(*q['x'], *q['r'], 0.0, 360.0, 60), m_tray,
            role=f'{k} hub service manifold: annular distribution and isolation box on the spine (risers and trays meet here)',
            **({'houses': '; '.join(q['houses'])} if q.get('houses') else {})); n += 1
    for q in H['riser']:
        put(f"Arch_HubSvc_Riser_{q['id']}", _radial_box(*q['x'], *q['r'], q['az'], q['width']), m_el, role='hub service riser', carries='; '.join(q['carries'])); n += 1
    T = H['tray_section']
    for q in H['tray']:
        half = math.degrees(T['width']/2/T['r'][1])
        # crew-port detours: over a port's x span the tray steps out tangentially (jog, run, jog), clear of the suited climb out of the bore
        dets = sorted((d['x'][0], d['x'][1], d['jog'], d['az'][q['id']]) for d in H.get('tray_detour', []) if q['id'] in d['az'])
        pieces, x = [], T['x'][0]
        for a, b, j, az in dets:
            lo_, hi_ = min(q['az'], az)-half, max(q['az'], az)+half
            pieces += [(x, a, q['az']-half, q['az']+half), (a, a+j, lo_, hi_), (a+j, b-j, az-half, az+half), (b-j, b, lo_, hi_)]
            x = b
        pieces.append((x, T['x'][1], q['az']-half, q['az']+half))
        vs, fs = [], []
        for x0, x1, a0, a1 in pieces:
            v, f = _sector(x0, x1, *T['r'], a0, a1, 2 if a1-a0 < 12 else None)
            fs += [tuple(i+len(vs) for i in face) for face in f]; vs += v
        put(f"Arch_HubSvc_Tray_{q['id']}", (vs, fs), m_duct if 'ECLSS' in q['carries'][0] else m_tray,
            role='spine service tray in the stator gap (sleeved through the vestibule end walls)' + (', stepped out round the crew port' if dets else ''),
            carries='; '.join(q['carries'])); n += 1
    for q in H['jog']:
        put(f"Arch_HubSvc_Jog_{q['id']}", _sector(*q['x'], *q['r'], *q['az']), m_duct if 'ECLSS' in q['carries'] else m_el, role='tangential jog', carries=q['carries']); n += 1
    for q in H.get('rail', []):
        lo, hi = q['lo'], q['hi']
        vs = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        put(f"Arch_HubSvc_{q['id']}", (vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]), m_el,
            role=q['role']); n += 1
    for q in H['bundle']:
        put(f"Arch_HubSvc_Bundle_{q['id']}", _radial_box(*q['x'], *q['r'], q['az'], q['width']), m_duct, role='ECLSS bundle from the hub rack (RL-02) to the riser',
            carries='; '.join(q['carries'])); n += 1
    return n


def sleeves(c, s, segs, name, what):
    """WSI-P23 (hardening 2026-12-03): a Ti sleeve wherever a segment (a, b, part radius) crosses the casing mid-surface
    (data/architecture/casing_penetrations.toml): a collar fixed to the casing, a sliding / thermal-isolation gap round the part, a boot."""
    S = architecture.casing(s).get('sleeve')
    if not S:
        return None
    vs, fs, kg, k = [], [], 0.0, 0
    for a, b, r in segs:
        for p, part in architecture.casing_crossings(s, a, b):
            L = math.dist(a, b); e = [(b[i]-a[i])/L for i in range(3)]; h = S['length']/2; ri = r+S['gap']
            v, f = revolve_mesh(tuple(p[i]-e[i]*h for i in range(3)), tuple(p[i]+e[i]*h for i in range(3)),
                                [(0.0, ri), (2*h, ri), (2*h, ri+S['wall']), (0.0, ri+S['wall'])], 16)
            m = len(vs); vs += v; fs += [tuple(i+m for i in q) for q in f]; kg += architecture.sleeve_mass_kg(s, r); k += 1
    if not k:
        return None
    o = mesh(c, name, vs, fs, material('Casing_Sleeve_Ti', (.70, .68, .62)), kind='architecture_assembly')
    _stamp(o, s, family='casing_sleeve', problem='WSI-P23', role=f'casing penetration sleeves: {what}; Ti collar on the casing, '
           f"{S['gap']*1e3:.0f} mm sliding and thermal-isolation gap, flexible boot", sleeves=k, ledger_estimate_kg=round(kg, 1),
           mass_owner='architecture ledger (WSI hardening casing-sleeve row)', engineering_status='PROTOTYPE (WSI-P23 hardening)')
    return o
