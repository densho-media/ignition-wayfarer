"""Detail pack m8_forward (docs/MODULES.md): the forward exterior production identity, module WF-FWD; revision M8.2 (Phase 4 S3, owner
S1 art gate 2026-10-24: M8.1 REVISE in the selected VC+ moderated grammar, keeping the bay/module construction). M8.BROW.AFT (panel
modules, lane deck, utility trays, caps, fasteners and stencils on the Brow's aft face between the existing joints) and M8.CROWN.RIM (the
sector module on the Aegis Crown housing's aft plate and the rim girder's markings), both on the anchor WF-FWD.FORWARD_SHIELD.ORIGIN, the
forward-shield asset's origin (ship frame).

M8.2 against M8.1: the materials are the shared exterior families ([production.exterior.families], xf_*): light shell cladding on the
structural columns, a mid-value structure deck on the service lane with exposed graphite utility trays on brackets and GU deep-blue lane
boundary lines (functional wayfinding), graphite protected band and Crown doubler, light access panels against the graphite Crown housing,
ochre caps; fasteners only where panels are serviced (lane deck, Crown panels and doubler), none on the calm cladding fields; markings
sized by production_detail.marking_height for their reading distance. Both stay static: the Crown's carriages, shutters, covers and heads move, the housing plate and the rim girder the
detail sits on do not, and no element is parented to anything that moves.

M8.3 (#187): the Brow panels are laid out from the forward shield's own panel handling fixtures (forward_shield.brow_panel_fixtures). M8.2
put a panel over the post of every one of the 216; now each stands in a service port (plate, guard collar, worksite socket, tether loop)
in a service row, with panels, seam clamps and captive bolts round it and handrails from the lane to reach it. The seven nodes keep their
names; the access parts join `fasteners`, the family drawn only near a person.

Owned with data/detail/m8_forward.toml (manifest, [params.brow] and [params.crown]) and the generated assets
assets/wayfarer/detail/WF_DETAIL_M8_BROW_AFT.blend and WF_DETAIL_M8_CROWN_RIM.blend, which WF_FORWARD_SHIELD links. Scope M8 ([production.m8]:
its own switch, L4_VISUAL_CANDIDATE until the owner's art review, the Crown bays in crown_sectors, the exterior materials and the Godot draw
ranges); migrated unchanged from production_detail.py (MOD phase 2). Reads forward_shield; changes nothing in it: the sunward face, the EYE
wells, the Crown windows, shutters, covers, carriages and their travel, the Lance, the truss chords and the rim hardware stay as they are.
"""
import math
import production_detail as pd

PACK = 'm8_forward'


# M8.1: the exterior production identity (ship frame). Everything sits aft of the skin's aft face inside the truss envelope, on the Crown
# housing's aft plate, or as a marking film on the rim girder's outer face; nothing reaches the sunward face, the EYE wells, the Crown
# windows, shutters, covers, carriages or their travel, the Lance, the truss chords or the rim hardware.
def m8_element(assembly, family, name, material, cls, function, vs, fs, bevel=0.0, **meta):
    q = pd.element(assembly, family, name, material, cls, function, vs, pd.outward(vs, fs), bevel)
    q.update(meta)
    return q


def brow_frame(s):
    """The aft face's fixed geometry: the cone (skin_aft_at), its slope, the forward-chord keep-outs and the existing joint lines."""
    import forward_shield as fsh
    c = s['forward_shield']['rear_construction']; t = fsh.truss(s)
    keep = t['member_radius']+fsh.clearance(s)
    rings = sorted({r['radius'] for k, r in enumerate(t['rings']) if f"Truss_Ring_{k+1:02}" not in t['removed']})
    return dict(skin=lambda r: fsh.skin_aft_at(s, r), truss=lambda r: fsh.truss_aft_at(s, r), slope=lambda r: (fsh.skin_aft_at(s, r)-fsh.skin_aft_at(s, r+1e-3))/1e-3,
                keep=keep, rings=rings, knee=[fsh.cone_start_radius(s)] if fsh.steep_cone(s) else [], hoops=list(c['joint_hoop_r_m']), joint_w=c['joint_width_m'], joint_deg=list(c['joint_deg_offsets']),
                spokes=[sp['azimuth'] for sp in t['spokes']], member=t['member_radius'], wells=well_keepouts(s))


def well_keepouts(s):
    """[(y, z, radius)] the aft-face panels stay clear of: the outer lance canisters; no wells at r4 (the wells sit in the hub, inside the panel zone's inner edge); with an
    outer Eye layout (forward_defense.eye_layout) each cone well with its alternate-truss collar, the collar's member radius and the clearance."""
    import forward_shield as fsh
    lances = [(q['y'], q['z'], q['radius']+fsh.clearance(s)) for q in fsh.canister_keepouts(s)]
    if not fsh.eye_layout_active(s):
        return lances
    import eye_truss_study as ets
    R = ets.collar_radius(s)+fsh.prototype(s)['truss_member_radius_m']+fsh.clearance(s)
    return lances+[(w['y'], w['z'], R) for w in fsh.wells(s)]


def clear_of_wells(f, q):
    """True when an element (vertices, or a stencil's centre) keeps out of every outer-Eye well keep-out."""
    pts = [q['centre']] if 'text' in q else q['vs']
    return all(math.hypot(y-wy, z-wz) >= R for _, y, z in pts for wy, wz, R in f['wells'])


def brow_bands(s, f):
    """Radial bands of the aft face between the joints and the forward ring chords: [(r0, r1)] before splitting into panels."""
    q = pd.params(s, PACK)['brow']; seam = q['seam_m']; r0, r1 = q['r_m']
    cuts = [(h-f['joint_w']/2-seam/2, h+f['joint_w']/2+seam/2) for h in f['hoops']]+[(R-f['keep']-seam/2, R+f['keep']+seam/2) for R in f['rings']]
    cuts.append((q['protected_r_m']-f['joint_w']/2-seam/2, q['protected_r_m']+f['joint_w']/2+seam/2))
    cuts += [(k-f['joint_w']-seam, k+f['joint_w']+seam) for k in f['knee']]          # no flat panel spans the bend of the steep cone
    out, at = [], r0
    for a, b in sorted(set(cuts)):
        if a > at:
            out.append((at, min(a, r1)))
        at = max(at, b)
    if at < r1:
        out.append((at, r1))
    return [(a, b) for a, b in out if b-a > .3]


def brow_columns(s, f, b):
    """Angular columns (degrees, unwrapped) of the Brow module of Crown bay azimuth b (degrees): the service lane on the bay azimuth between
    the joints, and the structural columns either side up to the spoke chords. Returned as functions of r (the gaps are lengths)."""
    q = pd.params(s, PACK)['brow']; h = q['lane_half_deg']; seam = q['seam_m']
    jg = lambda r: math.degrees((f['joint_w']/2+seam/2)/r); kg = lambda r: math.degrees((f['keep']+seam/2)/r)
    return [('lane', lambda r: b-h+jg(r), lambda r: b+h-jg(r)),
            ('structure', lambda r: b+h+jg(r), lambda r: b+15.0-kg(r)),
            ('structure', lambda r: b-15.0+kg(r), lambda r: b-h-jg(r))]


def brow_point(f, r, off, phi):
    """Point off metres aft of the skin's aft face (along -X) at radius r and azimuth phi (radians)."""
    return (f['skin'](r)-off, r*math.cos(phi), r*math.sin(phi))


def brow_axes(f, r, phi):
    """(tangential, along-cone radial, aft normal) unit vectors on the aft face."""
    k = f['slope'](r); n = math.sqrt(1+k*k)
    return ((0.0, -math.sin(phi), math.cos(phi)), (-k/n, math.cos(phi)/n, math.sin(phi)/n), (-1/n, -k*math.cos(phi)/n, -k*math.sin(phi)/n))


def brow_fixtures(s):
    """The generator's panel handling fixtures: radius, azimuth (degrees) and grip centre (aft end of the target flange)."""
    import forward_shield as fsh
    out = []
    for q in fsh.brow_panel_fixtures(s):
        for k in range(0, len(q['vertices']), FIXTURE_VERTICES):
            flange_end = q['vertices'][k+36:k+48]; grip = tuple(sum(p[i] for p in flange_end)/12 for i in range(3))
            out.append(dict(r=math.hypot(*grip[1:]), azimuth_deg=math.degrees(math.atan2(grip[2], grip[1])), grip=grip))
    return out


FIXTURE_VERTICES = 48     # forward_shield.brow_panel_fixtures: post (2 x 12) then flange (2 x 12)


def unwrap(deg, near_deg):
    return near_deg+(deg-near_deg+180) % 360-180


def split(a, b, largest, gap):
    """[a, b] as the fewest equal pieces no longer than largest, gap apart."""
    n = max(1, math.ceil((b-a)/largest-1e-9)); w = (b-a-gap*(n-1))/n
    return [(a+i*(w+gap), a+i*(w+gap)+w) for i in range(n)]


def brow_rows(q, b0, b1, port_r, label):
    """Radial rows of one band: the service row centred on the handling fixture, or the row that carries the sector number whole, with
    panels no longer than panel_max_m either side."""
    seam, half, least = q['seam_m'], q['port']['plate_half_m'], q['port']['min_neighbour_m']
    if port_r is not None:
        s0, s1 = port_r-half, port_r+half
    elif label:
        s0, s1 = q['panel']['stencil_row_m']
    else:
        return split(b0, b1, q['panel_max_m'], seam)
    s0 = s0 if s0-b0 >= least else b0; s1 = s1 if b1-s1 >= least else b1
    return (split(b0, s0-seam, q['panel_max_m'], seam) if s0 > b0 else [])+[(s0, s1)]+(split(s1+seam, b1, q['panel_max_m'], seam) if s1 < b1 else [])


def brow_layout(s, f, bay_deg, fixtures):
    """Panels and service ports of one bay: dicts with kind (panel, port), zone, column, r (r0, r1), deg (d0, d1) and the port's fixture.
    Seams follow the handling fixtures, so no panel lies over one."""
    q = pd.params(s, PACK)['brow']; seam, port = q['seam_m'], q['port']; out = []
    for column, (zone, lo, hi) in enumerate(brow_columns(s, f, bay_deg)):
        for b0, b1 in brow_bands(s, f):
            protected = b1 <= q['protected_r_m']+1e-6
            mine = [x for x in fixtures if b0 < x['r'] < b1 and lo(b0) < unwrap(x['azimuth_deg'], bay_deg) < hi(b0)]
            if len(mine) > 1:
                raise ValueError(f'{len(mine)} handling fixtures in one Brow panel column (bay {bay_deg:g} deg, r {b0:.1f}-{b1:.1f})')
            fixture = mine[0] if mine else None
            for r0, r1 in brow_rows(q, b0, b1, fixture and fixture['r'], protected and zone == 'lane'):
                d0, d1 = max(lo(r0), lo(r1)), min(hi(r0), hi(r1)); g = math.degrees(seam/r0)
                item = dict(zone='protected' if protected else zone, column=column)
                if protected and abs(r1-b1) < 1e-6:
                    r1 -= q['boundary_line_m']+.02
                    out.append(dict(item, kind='boundary', r=(r1+.02, b1), deg=(d0, d1)))
                spans = [(d0, d1)]
                if fixture and r0 < fixture['r'] < r1:
                    c = unwrap(fixture['azimuth_deg'], bay_deg); e = math.degrees(port['plate_half_m']/fixture['r']); least = math.degrees(port['min_neighbour_m']/r0)
                    e0 = c-e if c-e-g-d0 >= least else d0; e1 = c+e if d1-c-e-g >= least else d1
                    out.append(dict(item, kind='port', r=(r0, r1), deg=(e0, e1), fixture=dict(fixture, azimuth_deg=c)))
                    spans = [(d0, e0-g)]*(e0 > d0)+[(e1+g, d1)]*(e1 < d1)
                elif zone == 'lane' and b1 == brow_bands(s, f)[-1][1]:
                    e = math.degrees(q['panel']['label_panel_half_m']/r1); spans = [(d0, bay_deg-e-g), (bay_deg-e, bay_deg+e), (bay_deg+e+g, d1)]
                for a, b in spans:
                    out += [dict(item, kind='panel', r=(r0, r1), deg=x) for x in split(a, b, math.degrees(q['panel_max_width_m']/r1), g)]
    return out


def loft(rings, cap):
    """A closed solid through equal-length rings of points; cap lists the faces that close its first and last ring."""
    n = len(rings[0]); last = n*(len(rings)-1)
    fs = [(n*i+k, n*i+(k+1) % n, n*(i+1)+(k+1) % n, n*(i+1)+k) for i in range(len(rings)-1) for k in range(n)]
    return [p for ring in rings for p in ring], fs+[tuple(reversed(c)) for c in cap]+[tuple(last+i for i in c) for c in cap]


def annulus(rings):
    """A closed ring-shaped solid through its section's equal-length point rings."""
    n, m = len(rings[0]), len(rings)
    return [p for ring in rings for p in ring], [(n*i+k, n*i+(k+1) % n, n*((i+1) % m)+(k+1) % n, n*((i+1) % m)+k) for i in range(m) for k in range(n)]


def panel_solid(f, q, r0, r1, d0, d1, rim):
    """A panel on the cone: a slab with chamfered edges or, with a rim, a pressed field field_step_m proud of a flat clamping rim."""
    w = q['panel']; base, top = q['standoff_m'], q['standoff_m']+q['thickness_m']; low = top-w['field_step_m']
    k = max(1, math.ceil((d1-d0)/w['arc_step_deg']))

    def ring(inset, off):
        a0, a1 = r0+inset, r1-inset; i0, i1 = math.degrees(inset/a0), math.degrees(inset/a1)
        inner = [(a0, d0+i0+(d1-d0-2*i0)*i/k) for i in range(k+1)]; outer = [(a1, d1-i1-(d1-d0-2*i1)*i/k) for i in range(k+1)]
        return [brow_point(f, r, off, math.radians(d)) for r, d in inner+outer]
    if rim:
        rings = [ring(0, base), ring(0, low), ring(w['rim_m'], low), ring(w['rim_m']+w['field_step_m'], top)]
    else:
        rings = [ring(0, base), ring(0, top-w['edge_chamfer_m']), ring(w['edge_chamfer_m'], top)]
    return loft(rings, [(i, i+1, 2*k-i, 2*k+1-i) for i in range(k)])


def seat(f, r, deg, off, size):
    """A box of size (tangential, radial, height) standing on the surface off metres aft of the skin."""
    phi = math.radians(deg); axes = brow_axes(f, r, phi); c = brow_point(f, r, off, phi); h = size[2]
    return pd.box(tuple(c[i]+axes[2][i]*(h/2-.002) for i in range(3)), axes, (size[0], size[1], h+.004))


def brow_part(family, name, material, function, solid):
    cls = 'ARTISTIC' if family in ('markings', 'boundary') else 'ENGINEERING_FLEXIBLE'
    return m8_element('M8.BROW.AFT', family, name, material, cls, function, *solid)


def port_elements(f, q, name, item):
    """The service port round one handling fixture: a plate whose opening leaves the grip free, a guard collar, plate bolts, alignment ticks,
    the tool drive on the fixture, a foot-restraint socket and a tether loop."""
    p, top = q['port'], q['standoff_m']+q['thickness_m']; x = item['fixture']; r, deg = x['r'], x['azimuth_deg']; (r0, r1), (d0, d1) = item['r'], item['deg']
    n = p['sides']; angles = [2*math.pi*(k+.5)/n for k in range(n)]; hole, wide = p['opening_radius_m'], p['opening_radius_m']+p['collar_width_m']
    near = lambda u, v, off: brow_point(f, r+v, off, math.radians(deg)+u/(r+v))
    circle = lambda rad, off: [near(rad*math.cos(a), rad*math.sin(a), off) for a in angles]

    def edge(off):
        pts = []
        for a in angles:
            m = max(abs(math.cos(a)), abs(math.sin(a))); u, v = math.cos(a)/m, math.sin(a)/m
            pts.append(brow_point(f, r+v*(r1-r if v > 0 else r-r0), off, math.radians(deg+u*(d1-deg if u > 0 else deg-d0))))
        return pts
    beside = lambda u, v, size: seat(f, r+v, deg+math.degrees(u/(r+v)), top, size)
    out = [brow_part('panels', name, 'xf_structure', 'service port plate round a panel handling fixture',
                     annulus([edge(q['standoff_m']), edge(top), circle(hole, top), circle(hole, q['standoff_m'])])),
           brow_part('fasteners', name+'_Collar', 'xf_shell', 'guard collar: keeps the grip clear and leads a tool in',
                     annulus([circle(wide, top-.004), circle((hole+wide)/2, top+p['collar_proud_m']), circle(hole-.004, top-.004)]))]
    phi = math.radians(deg); g = x['grip']; h = p['drive_proud_m']
    out.append(brow_part('fasteners', name+'_Drive', 'xf_machinery', 'tool drive on the handling fixture (interface OPEN)',
                         pd.box((g[0]-h/2+.002, g[1], g[2]), ((0, -math.sin(phi), math.cos(phi)), (0, math.cos(phi), math.sin(phi)), (-1, 0, 0)), (p['drive_m'], p['drive_m'], h+.004))))
    b = p['bolt_inset_m']; side = q['retainer']['bolt_m']
    for i, (rr, dd) in enumerate(((r0+b, d0), (r0+b, d1), (r1-b, d0), (r1-b, d1))):
        dd += math.degrees(b/rr)*(1 if dd == d0 else -1)
        out.append(brow_part('fasteners', f'{name}_Bolt{i}', 'xf_fastener', 'captive bolt of the service port plate', seat(f, rr, dd, top, side)))
    L, W, H = p['tick_m']; mid = wide+.02+L/2
    for i, (u, v, size) in enumerate(((0, mid, (W, L, H)), (mid, 0, (L, W, H)), (-mid, 0, (L, W, H)))):
        out.append(brow_part('markings', f'{name}_Tick{i}', 'xf_mark_light', 'alignment tick for the panel handling tool', beside(u, v, size)))
    a, h = p['socket_m'], p['socket_proud_m']; u, v = p['socket_at_m']
    out.append(brow_part('fasteners', name+'_Socket', 'xf_fastener', 'worksite socket for a foot restraint or tool post (loads OPEN)', beside(u, v, (a, a, h))))
    out.append(brow_part('fasteners', name+'_SocketHole', 'xf_machinery', 'worksite socket opening', beside(u, v, (a/2, a/2, h+.002))))
    u, v = p['tether_at_m']; w, t, rad = p['tether_span_m'], p['tether_proud_m'], p['tether_bar_m']
    for i, sign in enumerate((-1, 1)):
        out.append(brow_part('fasteners', f'{name}_TetherLeg{i}', 'xf_service', 'tether loop beside the fixture (rating OPEN)', beside(u+sign*w/2, v, (rad, rad, t))))
    phi = math.radians(deg)+u/(r+v); axes = brow_axes(f, r+v, phi); c = near(u, v, top)
    out.append(brow_part('fasteners', name+'_TetherBar', 'xf_service', 'tether loop beside the fixture (rating OPEN)',
                         pd.box(tuple(c[i]+axes[2][i]*t for i in range(3)), axes, (w+rad, rad, rad))))
    return out


def handrail(f, q, name, a, b, off, function):
    """A handrail between two (radius, azimuth in degrees) points, clear_m over the surface off metres aft of the skin, on posts."""
    h = q['rail']; high = off+h['clear_m']+h['radius_m']; at = lambda r, d, o: brow_point(f, r, o, math.radians(d)); p0, p1 = at(*a, high), at(*b, high)
    length = math.dist(p0, p1)
    if length < h['min_length_m']:
        return []
    out = [brow_part('fasteners', name, 'xf_service', function, pd.rod(p0, p1, h['radius_m'], n=6))]; n = max(2, math.ceil(length/h['post_pitch_m'])+1)
    for i in range(n):
        t = .04+.92*i/(n-1); r, d = a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t; foot = at(r, d, off-.004); head = tuple(p0[k]+(p1[k]-p0[k])*t for k in range(3))
        out.append(brow_part('fasteners', f'{name}_Post{i}', 'xf_fastener', 'handrail post', pd.rod(foot, head, h['post_radius_m'], n=4)))
    return out


def retainers(f, q, name, item, items):
    """What holds a panel down: seam clamps shared with the next panel outward, captive bolts through the rim at the joints, and on the lane
    deck captive bolts inboard of the utility trays, where a tool reaches them."""
    h = q['retainer']; seam = q['seam_m']; (r0, r1), (d0, d1) = item['r'], item['deg']; top = q['standoff_m']+q['thickness_m']; out = []
    bolt = lambda tag, r, d, off, text: out.append(brow_part('fasteners', f'{name}_{tag}', 'xf_fastener', text, seat(f, r, d, off, h['bolt_m'])))
    if item['zone'] == 'lane':
        for i, r in enumerate((r0+h['lane_end_inset_m'], r1-h['lane_end_inset_m'])):
            a, b = d0+math.degrees(item['inset_m'][0]/r), d1-math.degrees(item['inset_m'][1]/r)
            for j, d in enumerate((a, b) if math.radians(b-a)*r > .3 else ()):
                bolt(f'Deck{i}{j}', r, d, top, 'captive deck bolt')
        return out
    low = top-q['panel']['field_step_m']; rim = q['panel']['rim_m']; mates = [x for x in items if x['kind'] == 'panel' and x['column'] == item['column']]
    outward = [x['deg'] for x in mates if abs(x['r'][0]-r1-seam) < 1e-6]; inward = [x['deg'] for x in mates if abs(r0-x['r'][1]-seam) < 1e-6]
    over = lambda spans, d: any(a+.2 < d < b-.2 for a, b in spans); wide = math.radians(d1-d0)*r0 > h['pair_above_m']
    for i, share in enumerate(h['pair_share'] if wide else (.5,)):
        d = d0+(d1-d0)*share
        if over(outward, d):
            W, L, H = h['clamp_m']
            out.append(brow_part('fasteners', f'{name}_Clamp{i}', 'xf_fastener', 'seam clamp: one captive bolt holds the rims of both panels', seat(f, r1+seam/2, d, low, (W, L, H))))
            bolt(f'ClampBolt{i}', r1+seam/2, d, low+H, 'captive clamp bolt')
        else:
            bolt(f'RimOut{i}', r1-rim/2, d, low, 'captive rim bolt')
        if not over(inward, d):
            bolt(f'RimIn{i}', r0+rim/2, d, low, 'captive rim bolt')
    return out


def brow_aft_elements(s):
    import forward_shield as fsh
    q = pd.params(s, PACK)['brow']; f = brow_frame(s); A = 'M8.BROW.AFT'; out = []; fixtures = brow_fixtures(s)
    off0, off1 = q['standoff_m'], q['standoff_m']+q['thickness_m']; seam = q['seam_m']
    at = lambda r, off, phi: brow_point(f, r, off, phi)
    fn = {'lane': 'service-lane deck panel in line with the Crown bay and its carriage-service hatch (crawler side, 50!AG-A02)',
          'structure': 'structural cladding module over the truss bay (replaceable panel, 14 regenerative_brow)',
          'protected': 'protected-equipment cladding over the hub, the EYE mounts and the Lance root'}
    mats = {'lane': q['lane_material'], 'structure': 'xf_shell', 'protected': 'xf_machinery'}
    bands = brow_bands(s, f); tray_centre = .05+q['lane_line_m']+.10+q['tray_width_m']/2; tray_top = off1+q['tray_bracket_m']+q['tray_height_m']
    for bay in fsh.crown(s)['bays']:
        j = bay['index']; b = math.degrees(bay['azimuth']); columns = brow_columns(s, f, b); items = brow_layout(s, f, b, fixtures); lane_lo, lane_hi = columns[0][1:]
        for col, (kind, lo, hi) in enumerate(columns):
            for r0, r1 in bands:
                c0, c1 = q['panel']['carrier_off_m']
                out.append(brow_part('panels', f'Prod_BrowCarrier_{j:02}_{col}_{r0:.1f}', 'xf_joint', 'panel carrier and seam gasket behind the panels: every seam reads dark',
                                     pd.bent(at, r0, r1, c0, c1, max(lo(r0), lo(r1)), min(hi(r0), hi(r1)), step_deg=2.5, n=1)))
        for i, item in enumerate(items):
            (r0, r1), (d0, d1), zone = item['r'], item['deg'], item['zone']; name = f"Prod_Brow{item['kind'].title()}_{j:02}_{item['column']}_{r0:.1f}_{i}"
            if item['kind'] == 'boundary':
                out.append(brow_part('boundary', name, 'xf_joint', 'closeout groove at the protected-equipment zone boundary (hub, EYE mounts, Lance root)',
                                     pd.bent(at, r0, r1, off0, off1, d0, d1, step_deg=2.5)))
            elif item['kind'] == 'port':
                out += port_elements(f, q, name, item)
            else:
                out.append(brow_part('panels', name, mats[zone], fn[zone], panel_solid(f, q, r0, r1, d0, d1, rim=zone != 'lane')))
                clear_of_tray = q['retainer']['lane_side_inset_m']; plain = q['retainer']['lane_end_inset_m']
                item['inset_m'] = (clear_of_tray if d0 < lane_lo(r0)+.3 else plain, clear_of_tray if d1 > lane_hi(r0)-.3 else plain)
                out += retainers(f, q, name, item, items)
            if item['kind'] == 'port' and zone != 'lane':     # from the lane edge to the port, over the panels between them
                r = item['fixture']['r']+q['rail']['row_offset_m']; sign = 1 if item['fixture']['azimuth_deg'] > b else -1; g = math.degrees(q['rail']['end_gap_m']/r)
                out += handrail(f, q, name.replace('Port', 'Rail'), (r, b+sign*(q['lane_half_deg']+2*g)), (r, (d0 if sign > 0 else d1)-sign*g), off1,
                                'handrail from the service lane to the panel handling fixture (loads OPEN)')
        for r0, r1 in bands[:-1]:
            if r1 > q['protected_r_m']+1e-6:
                a, c = r0+q['rail']['lane_end_m'], r1-q['rail']['lane_end_m']
                for side, edge, sign in (('L', lane_lo, 1), ('R', lane_hi, -1)):
                    line = lambda r: edge(r)+sign*math.degrees(tray_centre/r)
                    out += handrail(f, q, f'Prod_BrowRail_{j:02}_{side}_{r0:.1f}', (a, line(a)), (c, line(c)), tray_top,
                                    'handrail on the lane tray cover: crew travel along the service lane (loads OPEN)')
        # inspection caps at the forward-chord nodes of the spoke on this module's +15 deg side (one cap per node)
        sp = math.radians(b+15.0)
        for R in f['rings']:
            r = R+q['cap_offset_m']; phi = sp-(f['keep']+q['cap_radius_m']+.15)/r
            t_, s_, n_ = brow_axes(f, r, phi); c0 = at(r, off1, phi)
            vs, fs = pd.rod(tuple(c0[i]-n_[i]*.004 for i in range(3)), tuple(c0[i]+n_[i]*q['cap_thickness_m'] for i in range(3)), q['cap_radius_m'], n=16)
            out.append(m8_element(A, 'caps', f'Prod_BrowCap_{j:02}_{R:g}', 'xf_service', 'ENGINEERING_FLEXIBLE',
                                  'node inspection cap: view port onto the truss node attachment behind the panels (ochre maintenance cover)', vs, fs))
        # the lane: boundary lines on the deck edges and the utility trays on brackets inside them (M8.2)
        out += lane_elements(s, f, b, j)
        # lane stencils: the sector number on the protected band and the service-lane label at the lane's outer end, sized for their
        # reading distance ([production.exterior] marking_read_m), off-white on the graphite band and the mid-value deck
        hs, hl = pd.marking_height(s, 'sector_id'), pd.marking_height(s, 'lane_label')
        for text, r, h, mat in ((f'S{j:02}', q['stencil_r_m'], hs, 'xf_mark_light'),
                                (f'C{j:02} SERVICE LANE', bands[-1][1]-.25-hl, hl, 'xf_mark_light')):
            phi = math.radians(b); t_, s_, n_ = brow_axes(f, r, phi); c0 = at(r, off1+.002, phi)
            out.append(pd.lettering(A, 'markings', f'Prod_BrowStencil_{j:02}_{h:g}', mat,
                                 'restrained stencil: sector number and service-lane identification (ASB Spacecraft 17)', text, c0, t_, s_, h, curve_steps=q['stencil_curve_steps']))
    return [q for q in out if clear_of_wells(f, q)]      # an outer Eye layout's wells and collars leave a gap in the cladding


def lane_elements(s, f, b, j):
    """The service lane of Crown bay j (azimuth b deg) on its deck panels: a GU deep-blue boundary line along each deck edge (functional
    wayfinding) and an exposed graphite utility tray inside each line (power and data to the Crown bay; routing PROTOTYPE, no rating) on
    small brackets; both break at the forward ring chords' keep-outs like the deck panels."""
    q = pd.params(s, PACK)['brow']; A = 'M8.BROW.AFT'; out = []; seam = q['seam_m']
    deck = q['standoff_m']+q['thickness_m']; jg = lambda r: (f['joint_w']/2+seam/2)/r
    lo = lambda r: math.radians(b-q['lane_half_deg'])+jg(r); hi = lambda r: math.radians(b+q['lane_half_deg'])-jg(r)
    lw, tw, th, bh = q['lane_line_m'], q['tray_width_m'], q['tray_height_m'], q['tray_bracket_m']
    def strip(name, mat, cls, function, edge, r0, r1, off, w, h, family, n=None):
        k = n or max(2, int((r1-r0)/1.0)+1); vs = []
        for i in range(k):
            r = r0+(r1-r0)*i/(k-1); phi = edge(r); t_, s_, n_ = brow_axes(f, r, phi); c = brow_point(f, r, off, phi)
            for dt, dn in ((-w/2, 0), (w/2, 0), (w/2, h), (-w/2, h)):
                vs.append(tuple(c[m]+t_[m]*dt+n_[m]*dn for m in range(3)))
        fs = [(4*i+m, 4*i+(m+1) % 4, 4*(i+1)+(m+1) % 4, 4*(i+1)+m) for i in range(k-1) for m in range(4)]+[(3, 2, 1, 0), (4*(k-1), 4*(k-1)+1, 4*(k-1)+2, 4*(k-1)+3)]
        out.append(m8_element(A, family, name, mat, cls, function, vs, fs))
    for r0, r1 in brow_bands(s, f):
        if r1 <= q['protected_r_m']+1e-6:
            continue                                                  # the protected band has no lane
        r0 = max(r0, q['protected_r_m']+.1); a, c = r0+.08, r1-.08
        for side, base, sgn in (('L', lo, 1), ('R', hi, -1)):
            line = lambda r, base=base, sgn=sgn: base(r)+sgn*(.05+lw/2)/r
            tray = lambda r, base=base, sgn=sgn: base(r)+sgn*(.05+lw+.10+tw/2)/r
            strip(f'Prod_BrowLaneLine_{j:02}_{side}_{r0:.1f}', 'xf_wayfinding', 'ARTISTIC', 'GU deep-blue service-lane boundary line (functional wayfinding)',
                  line, a, c, deck+.001, lw, .003, 'lane_lines')
            if c-a < 1.2:
                continue
            strip(f'Prod_BrowLaneTray_{j:02}_{side}_{r0:.1f}', 'xf_machinery', 'ENGINEERING_FLEXIBLE',
                  'exposed utility tray: power and data to the Crown bay (routing PROTOTYPE, no rating)', tray, a+.15, c-.15, deck+bh, tw, th, 'trays')
            for i in range(max(2, int((c-a-.3)/q['tray_bracket_pitch_m'])+1)):
                r = a+.25+(c-a-.5)*i/max(1, int((c-a-.3)/q['tray_bracket_pitch_m']))
                phi = tray(r); t_, s_, n_ = brow_axes(f, r, phi); c0 = brow_point(f, r, deck+bh/2, phi)
                vs, fs = pd.box(c0, (t_, s_, n_), (tw+.06, .08, bh))
                out.append(m8_element(A, 'trays', f'Prod_BrowTrayBracket_{j:02}_{side}_{r0:.1f}_{i}', 'xf_structure', 'ENGINEERING_FLEXIBLE',
                                      'tray bracket on the lane deck', vs, fs))
    return out


def brow_aft_check(s, els):
    f = brow_frame(s); fails = []
    for q in els:
        pts = [q['centre']] if 'text' in q else q['vs']
        for x, y, z in pts:
            r = math.hypot(y, z)
            if not 7.4 <= r <= 41.0:
                fails.append(f"{q['name']}: r {r:.2f} outside the aft-face panel zone"); break
            if x > f['skin'](r)-.005 or x < f['truss'](r):
                fails.append(f"{q['name']}: x {x:.3f} at r {r:.2f} leaves the space between the skin's aft face and the truss"); break
            if any(abs(r-R) < f['keep'] for R in f['rings']):
                fails.append(f"{q['name']}: inside a forward ring chord's keep-out at r {r:.2f}"); break
            if any(math.hypot(y-wy, z-wz) < R for wy, wz, R in f['wells']):
                fails.append(f"{q['name']}: inside an EYE well's collar keep-out"); break
            phi = math.atan2(z, y)
            if any(abs(r*math.sin(phi-a)) < f['keep'] and math.cos(phi-a) > 0 for a in f['spokes']):
                fails.append(f"{q['name']}: inside a spoke chord's keep-out"); break
    return fails+buried_fixtures(s, els)


def buried_fixtures(s, els):
    """Handling fixtures whose grip a panel, plate or collar comes closer to than the port opening."""
    clear = pd.params(s, PACK)['brow']['port']['opening_radius_m']-.02; fails = []
    parts = [(q['name'], [p[1:] for p in q['vs']], q['fs']) for q in els if q.get('family') in ('panels', 'fasteners') and 'Carrier' not in q['name'] and not q['name'].endswith('_Drive')]
    boxes = [(name, vs, fs, min(p[0] for p in vs), max(p[0] for p in vs), min(p[1] for p in vs), max(p[1] for p in vs)) for name, vs, fs in parts]
    for x in brow_fixtures(s):
        y, z = x['grip'][1:]
        for name, vs, fs, y0, y1, z0, z1 in boxes:
            if y0-clear < y < y1+clear and z0-clear < z < z1+clear and any(face_distance((y, z), [vs[i] for i in face]) < clear for face in fs):
                fails.append(f"{name}: within {clear:.2f} m of the handling fixture at r {x['r']:.1f}, {x['azimuth_deg']:.0f} deg"); break
    return fails


def face_distance(p, face):
    """Distance in the plane from p to a convex face, zero inside it."""
    edges = list(zip(face, face[1:]+face[:1])); turn = [(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]) for a, b in edges]
    if all(x > 1e-9 for x in turn) or all(x < -1e-9 for x in turn):
        return 0.0
    out = math.inf
    for a, b in edges:
        d = (b[0]-a[0], b[1]-a[1]); L2 = d[0]**2+d[1]**2
        u = max(0.0, min(1.0, ((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/L2)) if L2 else 0.0
        out = min(out, math.dist(p, (a[0]+u*d[0], a[1]+u*d[1])))
    return out


def crown_frame(s):
    import exterior_hardware as eh
    import forward_shield as fsh
    cr = fsh.crown(s); rc = s['forward_shield']['rear_construction']; st = fsh.stations(s); hw = eh.table(s)
    return dict(x0=cr['x0'], r_in=cr['inner_r'], r_out=cr['outer_r'], R=st['shield_r'], rim=st['rim'], rib_half=rc['rib_width_m']/2,
                hatch_r=tuple(rc['hatch_r_m']), hatch_half=rc['hatch_tangential_m']/2, hatch_depth=rc['hatch_depth_m'], n=len(cr['bays']),
                bays={b['index']: b['azimuth'] for b in cr['bays']},
                beacons=[(sum(st['rim'])/2, math.radians(d), hw['beacon_radius_m']) for d in hw['rim_beacon_deg']])


def crown_rim_elements(s):
    q = pd.params(s, PACK)['crown']; f = crown_frame(s); A = 'M8.CROWN.RIM'; out = []; x0 = f['x0']; half = 180.0/f['n']
    plate = lambda r, off, phi: (x0-off, r*math.cos(phi), r*math.sin(phi))          # aft of the housing's aft plate
    film = lambda x, rr, phi: (x, rr*math.cos(phi), rr*math.sin(phi))               # on the rim girder's outer face
    for j in pd.crown_sectors(s):
        b = f['bays'][j]; B = math.degrees(b); cs, sn = math.cos(b), math.sin(b)
        local = lambda r, u, off: (x0-off, r*cs-u*sn, r*sn+u*cs)
        # graphite doubler frame round the existing ochre carriage-service hatch
        h0, h1 = f['hatch_r']; hu = f['hatch_half']; g = q['frame_gap_m']; w = q['frame_width_m']; o0 = q['standoff_m']; o1 = o0+q['frame_thickness_m']
        R0, R1, U = h0-g-w, h1+g+w, hu+g+w
        bars = [((R0, -U), (h0-g, U)), ((h1+g, -U), (R1, U)), ((h0-g, -U), (h1+g, -hu-g)), ((h0-g, hu+g), (h1+g, U))]
        for i, ((ra, ua), (rb, ub)) in enumerate(bars):
            vs = [local(r, u, o) for r in (ra, rb) for u in (ua, ub) for o in (o0, o1)]
            out.append(m8_element(A, 'frames', f'Prod_CrownDoubler_{j:02}_{i}', 'xf_machinery', 'ENGINEERING_FLEXIBLE',
                                  'doubler frame round the carriage-service hatch (hatch and mechanism unchanged; service path OPEN)', vs, pd.BOX_FACES, .01))
        for (ra, ua) in ((R0+.08, -U+.08), (R0+.08, U-.08), (R1-.08, -U+.08), (R1-.08, U-.08), (R0+.08, 0.0), (R1-.08, 0.0)):
            vs, fs = pd.box(local(ra, ua, o1+.006), ((1.0, 0, 0), (0, cs, sn), (0, -sn, cs)), (.012, .06, .06))
            out.append(m8_element(A, 'fasteners', f'Prod_CrownDoublerBolt_{j:02}_{len(out)}', 'xf_fastener', 'ENGINEERING_FLEXIBLE',
                                  'doubler fastener', vs, fs))
        # replaceable access panels either side of the hatch, off the partition ribs
        p0, p1 = q['panel_r_m']; seam = q['panel_seam_m']; po0, po1 = q['standoff_m'], q['standoff_m']+q['panel_thickness_m']
        for side in (-1, 1):
            a = math.degrees((U+seam)/p0); e = half-math.degrees((f['rib_half']+q['rib_keep_m'])/p0); n = q['panels_per_side']
            for k in range(n):
                lo = a+(e-a)*k/n+(math.degrees(seam/2/p0) if k else 0.0); hi = a+(e-a)*(k+1)/n-(math.degrees(seam/2/p0) if k < n-1 else 0.0)
                q0, q1 = (B+lo, B+hi) if side > 0 else (B-hi, B-lo)
                vs, fs = pd.bent(plate, p0, p1, po0, po1, q0, q1, step_deg=1.0)
                out.append(m8_element(A, 'panels', f'Prod_CrownPanel_{j:02}_{side:+d}_{k}', 'xf_shell', 'ENGINEERING_FLEXIBLE',
                                      'replaceable access panel on the housing aft plate (carriage bay equipment behind; access OPEN)', vs, fs, .008,
                                      span=(p0, p1, q0, q1)))
                for rr, pp in ((p0+.12, q0), (p0+.12, q1), (p1-.12, q0), (p1-.12, q1)):
                    ph = math.radians(pp)+(.12/rr if pp == q0 else -.12/rr)
                    vs, fs = pd.box(plate(rr, po1+.006, ph), ((1.0, 0, 0), (0, math.cos(ph), math.sin(ph)), (0, -math.sin(ph), math.cos(ph))), (.012, .06, .06))
                    out.append(m8_element(A, 'fasteners', f'Prod_CrownPanelBolt_{j:02}_{len(out)}', 'xf_fastener', 'ENGINEERING_FLEXIBLE',
                                          'panel fastener', vs, fs))
        # thermal-break closeouts where the plate meets the rim girder and the inner wall
        e = half-math.degrees((f['rib_half']+q['rib_keep_m'])/f['r_in'])
        for i, (ra, rb) in enumerate(((f['r_in']+.02, f['r_in']+.02+q['closeout_m']), (f['r_out']-.05-q['closeout_m'], f['r_out']-.05))):
            vs, fs = pd.bent(plate, ra, rb, q['standoff_m'], q['standoff_m']+q['closeout_thickness_m'], B-e, B+e, step_deg=1.0)
            out.append(m8_element(A, 'closeouts', f'Prod_CrownCloseout_{j:02}_{i}', 'xf_joint', 'ENGINEERING_FLEXIBLE',
                                  'thermal-break closeout at the housing joint (insulating seal; material and seal design OPEN)', vs, fs, span=(ra, rb, B-e, B+e)))
        # rim girder outer face: the sector boundary half-stripes (two neighbouring modules make one stripe) and the sector number
        R = f['R']; fm = q['film_m']; dh = math.degrees(q['stripe_half_m']/R); xa, xb = f['rim'][0]+.05, f['rim'][1]-.05
        for side in (-1, 1):
            edge = B+side*half; q0, q1 = (edge-dh, edge) if side > 0 else (edge, edge+dh)
            pieces = [(xa, xb)]
            for xc, ab, br in f['beacons']:
                if abs(math.remainder(math.radians(edge)-ab, 2*math.pi)) < 1e-6:
                    pieces = [(xa, xc-br-q['beacon_keep_m']), (xc+br+q['beacon_keep_m'], xb)]
            for i, (u0, u1) in enumerate(pieces):
                vs, fs = pd.bent(film, u0, u1, R+.0005, R+.0005+fm, q0, q1, step_deg=.5)
                out.append(m8_element(A, 'markings', f'Prod_CrownBoundary_{j:02}_{side:+d}_{i}', 'xf_mark', 'ARTISTIC',
                                      'sector boundary half-stripe on the rim girder (identification only)', vs, fs, film=True))
        tan = (0.0, -sn, cs)
        out.append(pd.lettering(A, 'markings', f'Prod_CrownNumeral_{j:02}', 'xf_mark', 'Crown sector number on the rim girder (restrained stencil)',
                             f'C{j:02}', film(sum(f['rim'])/2, R+.0005+fm, b), tan, (1.0, 0.0, 0.0), pd.marking_height(s, 'bay_numeral'), curve_steps=q['stencil_curve_steps']))
        out[-1]['wrap_r'] = R+.0005+fm          # wrapped onto the rim cylinder (a flat plane would stand proud at its ends)
        # the hatch stencil, off-white on the graphite housing plate, in the band between the doubler and the outer closeout: the service
        # stencil height, capped by that band (M8.1's 0.20 m was unreadable at the bay camera)
        band = f['r_out']-.05-q['closeout_m']-R1; hh = min(pd.marking_height(s, 'service_stencil'), band-.03)
        out.append(pd.lettering(A, 'markings', f'Prod_CrownHatchStencil_{j:02}', 'xf_mark_light',
                             'carriage-service hatch identification (restrained stencil)', f'C{j:02} CARRIAGE SERVICE',
                             local(R1+band/2, 0.0, q['standoff_m']+.002), tan, (0.0, cs, sn), hh, curve_steps=q['stencil_curve_steps']))
    return out


def crown_rim_check(s, els):
    f = crown_frame(s); q = pd.params(s, PACK)['crown']; fails = []
    h0, h1 = f['hatch_r']; g = q['frame_gap_m']/2
    for e in els:
        pts = [e['centre']] if 'text' in e else e['vs']
        for x, y, z in pts:
            r = math.hypot(y, z); phi = math.atan2(z, y)
            if r > f['R']+.005:
                fails.append(f"{e['name']}: r {r:.4f} leaves the 90 m silhouette"); break
            if r >= f['R']-1e-6:                                     # rim marking film
                if not f['rim'][0] <= x <= f['rim'][1]:
                    fails.append(f"{e['name']}: marking off the rim girder"); break
                if any(math.hypot(x-xc, r*math.remainder(phi-ab, 2*math.pi)) < br+.1 for xc, ab, br in f['beacons']):
                    fails.append(f"{e['name']}: over a rim beacon"); break
                continue
            if not (f['r_in'] <= r <= f['r_out'] and f['x0']-.2 <= x <= f['x0']-.001):
                fails.append(f"{e['name']}: x {x:.3f} r {r:.2f} off the housing's aft plate (inside the housing or ahead of it)"); break
            for k in range(f['n']):                                  # partitions and ribs at the bay azimuths + half a bay
                a = 2*math.pi*(k+.5)/f['n']
                if abs(r*math.sin(phi-a)) < f['rib_half']+.1 and math.cos(phi-a) > 0:
                    fails.append(f"{e['name']}: on a partition rib"); break
            j = min(f['bays'], key=lambda i: abs(math.remainder(phi-f['bays'][i], 2*math.pi)))
            d = phi-f['bays'][j]; u = r*math.sin(d); rr = r*math.cos(d)
            if h0-g < rr < h1+g and abs(u) < f['hatch_half']+g and 'text' not in e:
                fails.append(f"{e['name']}: over the carriage-service hatch"); break
    return fails


pd.BUILDERS['M8.BROW.AFT'] = brow_aft_elements
pd.BUILDERS['M8.CROWN.RIM'] = crown_rim_elements
pd.CHECKS['M8.BROW.AFT'] = brow_aft_check
pd.CHECKS['M8.CROWN.RIM'] = crown_rim_check
