"""The seven telescoping Dust Lances and the two sacrificial front layers they carry (issue 91, lab/studies/front-protection). Pure geometry in
the ship frame, metres, +X bow; forward_shield.py owns the dome, components/forward.py draws what this module returns."""
import math
import forward_shield as fsh

TUBE_SIDES = 24
CHORD_SIDES = 6


def table(s):
    return s['forward_shield']['lance_set']


def layers_table(s):
    return s['forward_shield']['front_layers']


def active(s):
    return fsh.dome(s) is not None


def axes(s):
    """Lance 1 on the ship axis, then the outer lances from +Y toward +Z. sag_m: how far the face lies behind the nose where the lance stands;
    each lance is the same part, set back with the face by set_back_m, which also keeps the low side of its mouth behind the sloping layers."""
    t = table(s); n = t['outer_count']; r = t['outer_radius_m']; sag = lambda q: fsh.face_x_at(s, 0.0)-fsh.face_x_at(s, q)
    return [dict(index=1, y=0.0, z=0.0, r=0.0, azimuth=0.0, sag_m=0.0, set_back_m=0.0)]+[
        dict(index=k+2, y=r*math.cos(2*math.pi*k/n), z=r*math.sin(2*math.pi*k/n), r=r, azimuth=2*math.pi*k/n, sag_m=sag(r), set_back_m=sag(r+t['base_collar_radius_m'])) for k in range(n)]


def layer_travels_m(s):
    q = layers_table(s)
    return [far-near for near, far in zip(q['stowed_standoff_m'], q['extended_standoff_m'])]


def stage_travels_m(s):
    """Travel of each moving stage from stowed to extended: the stages that carry a layer take the layer's travel, those between share evenly."""
    q = layers_table(s); fixed = {0: 0.0, **dict(zip(q['carried_by_stage'], layer_travels_m(s)))}
    out = []
    for k in range(1, len(table(s)['stage_radii_m'])+1):
        lo = max(i for i in fixed if i <= k); hi = min(i for i in fixed if i >= k)
        out.append(fixed[lo] if lo == hi else fixed[lo]+(fixed[hi]-fixed[lo])*(k-lo)/(hi-lo))
    return out


def canister(s):
    """The canister of the lance on the axis; the others stand set_back_m behind it."""
    t = table(s); face = fsh.stations(s)['face']
    return dict(x0=face-t['canister_aft_of_nose_m'], x1=face+t['canister_proud_m'], radius=t['canister_radius_m'], face=face)


def stages(s):
    """The moving stages, aft to forward, stowed: x0, x1, radius and travel."""
    t = table(s); face = fsh.stations(s)['face']
    return [dict(index=k+1, x0=face-aft, x1=face+head, radius=r, travel_m=travel)
            for k, (aft, head, r, travel) in enumerate(zip(t['stage_aft_of_nose_m'], t['stage_head_ahead_of_nose_m'], t['stage_radii_m'], stage_travels_m(s)))]


def overlaps_m(s):
    """Axial overlap left in every sliding joint with the lances extended."""
    can = canister(s); outer_x1, outer_travel, out = can['x1'], 0.0, []
    for q in stages(s):
        out.append(outer_x1+outer_travel-(q['x0']+q['travel_m'])); outer_x1, outer_travel = q['x1'], q['travel_m']
    return out


def tip(s):
    st = fsh.stations(s); last = stages(s)[-1]
    return dict(x0=last['x1'], x1=st['lance_tip'], r0=last['radius'], r1=fsh.prototype(s)['lance_tip_radius_m'], travel_m=last['travel_m'])


def tip_extended_x(s):
    q = tip(s)
    return q['x1']+q['travel_m']


def carrier_name(stage_index):
    return f'Front_Carrier_{stage_index}'


def carrier_travels_m(s):
    """How far each carrier frame of the packaged ship goes from pulled in to extended, by component ID."""
    return {f"WF.FORWARD.LANCE.CARRIER.{q['index']}": round(q['travel_m'], 4) for q in stages(s)} if active(s) else {}


def layer_stage(s, layer):
    return stages(s)[layers_table(s)['carried_by_stage'][layer['index']-1]-1]


def layer_travel_m(s, layer):
    return layer_stage(s, layer)['travel_m'] if active(s) else 0.0


def layer_holes(s, layer):
    radius = layer_stage(s, layer)['radius'] if layer['index'] == len(layers_table(s)['stowed_standoff_m']) else stages(s)[layer_stage(s, layer)['index']]['radius']
    return [dict(y=a['y'], z=a['z'], radius=radius+fsh.clearance(s)) for a in axes(s)]


def lance_radius_ahead_of_nose(s, ahead_m):
    """Outer radius of a stowed lance this far ahead of the nose."""
    can = canister(s); x = can['face']+ahead_m
    if x <= can['x1']:
        return can['radius']
    for q in stages(s):
        if x <= q['x1']:
            return q['radius']
    t = tip(s)
    return t['r0']+(t['r1']-t['r0'])*(x-t['x0'])/(t['x1']-t['x0']) if x <= t['x1'] else 0.0


def braces(s):
    """Four braces from the aft end of every outer canister to the aft chord nodes of the truss rings on either side of it."""
    t = table(s); can = canister(s); tr = fsh.truss(s); m = tr['member_radius']; out = []
    inside = max(r['radius'] for r in tr['rings'] if r['radius'] < t['outer_radius_m']); outside = min(r['radius'] for r in tr['rings'] if r['radius'] > t['outer_radius_m'])
    for a in axes(s)[1:]:
        near = sorted(tr['spokes'], key=lambda sp: abs((sp['azimuth']-a['azimuth']+math.pi) % (2*math.pi)-math.pi))[:2]
        for sp in near:
            for ring_r in (inside, outside):
                node = (fsh.truss_aft_at(s, ring_r)+m, ring_r*math.cos(sp['azimuth']), ring_r*math.sin(sp['azimuth']))
                d = (node[1]-a['y'], node[2]-a['z']); L = math.hypot(*d)
                foot = (can['x0']+0.5-a['set_back_m'], a['y']+d[0]/L*can['radius']*0.95, a['z']+d[1]/L*can['radius']*0.95)
                out.append(dict(name=f"Lance_Brace_{a['index']:02}_{sp['index']:02}_{ring_r:g}", a=foot, b=node, radius=t['brace_radius_m']))
    return out


def turned_profile(profile, sides=TUBE_SIDES):
    """A closed surface of revolution about local X through (x, radius) points; radius 0 closes an end."""
    vs, fs, rows = [], [], []
    for x, r in profile:
        if r <= 0:
            rows.append([len(vs)]); vs.append((x, 0.0, 0.0))
        else:
            rows.append(list(range(len(vs), len(vs)+sides)))
            vs += [(x, r*math.cos(2*math.pi*i/sides), r*math.sin(2*math.pi*i/sides)) for i in range(sides)]
    for lo, hi in zip(rows, rows[1:]):
        for i in range(sides):
            j = (i+1) % sides
            quad = [lo[i % len(lo)], lo[j % len(lo)], hi[j % len(hi)], hi[i % len(hi)]]
            face = tuple(dict.fromkeys(quad))
            if len(face) >= 3:
                fs.append(face)
    return vs, fs


def tilted_like_face(s, mesh, r, ahead_m=0.0):
    """A ring built about a lance axis at radius r, on local +Y, leaned so that it lies on the curved face."""
    vs, fs = mesh; here = fsh.face_x_at(s, r)-ahead_m
    return [(x+fsh.face_x_at(s, math.hypot(r+y, z))-here, y, z) for x, y, z in vs], fs


def canister_mesh(s, r=0.0):
    """Canister, flared base collar with its fins and the open mouth, about the axis of a lance at radius r."""
    t = table(s); can = canister(s); face = can['face']; mouth_r = stages(s)[0]['radius']+0.03
    body = turned_profile([(can['x0'], 0.0), (can['x0'], can['radius']*0.7), (can['x0']+0.35, can['radius']), (can['x1'], can['radius']),
                           (can['x1'], mouth_r), (can['x1']-0.4, mouth_r)])
    flare = turned_profile([(face-0.02, t['base_collar_radius_m']), (face+0.12, t['base_collar_radius_m']), (face+0.22, t['base_collar_radius_m']-0.18),
                            (face+0.22, can['radius'])])
    parts = [body]; seat = [flare]; half = 0.05; r0, r1 = can['radius']-0.02, t['base_collar_radius_m']-0.10
    for k in range(t['base_fin_count']):
        a = 2*math.pi*(k+0.5)/t['base_fin_count']; c, sn = math.cos(a), math.sin(a); vs = []
        for w in (-half, half):
            for x, fin_r in ((face+0.10, r0), (face+0.10, r1), (can['x1']-0.06, r0)):
                vs.append((x, fin_r*c-w*sn, fin_r*sn+w*c))
        seat.append((vs, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]))
    return fsh.merged([*parts, tilted_like_face(s, fsh.merged(seat), r, next(a['set_back_m']-a['sag_m'] for a in axes(s) if a['r'] == r))])


def stage_mesh(s, stage):
    """One tube with a seal band at its head."""
    x0, x1, r = stage['x0'], stage['x1'], stage['radius']; band = r+0.02
    return turned_profile([(x0, 0.0), (x0, r), (x1-0.16, r), (x1-0.16, band), (x1, band), (x1, 0.0)])


def tip_mesh(s):
    q = tip(s); L = q['x1']-q['x0']; mid_r = q['r0']+(q['r1']-q['r0'])*0.25
    return turned_profile([(q['x0'], q['r0']+0.05), (q['x0']+0.14, q['r0']+0.05), (q['x0']+0.14, q['r0']-0.03), (q['x0']+0.25*L, mid_r), (q['x1']-0.05, q['r1']), (q['x1'], q['r1']-0.05), (q['x1'], 0.0)])


def strut_mesh(a, b, radius, sides=CHORD_SIDES):
    d = [b[i]-a[i] for i in range(3)]; L = math.sqrt(sum(x*x for x in d)); d = [x/L for x in d]
    ref = (1.0, 0.0, 0.0) if abs(d[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = (d[1]*ref[2]-d[2]*ref[1], d[2]*ref[0]-d[0]*ref[2], d[0]*ref[1]-d[1]*ref[0]); n = math.sqrt(sum(x*x for x in u)); u = [x/n for x in u]
    v = (d[1]*u[2]-d[2]*u[1], d[2]*u[0]-d[0]*u[2], d[0]*u[1]-d[1]*u[0])
    vs = [tuple(p[i]+radius*(math.cos(q)*u[i]+math.sin(q)*v[i]) for i in range(3)) for p in (a, b) for q in (2*math.pi*k/sides for k in range(sides))]
    return vs, [(k, (k+1) % sides, sides+(k+1) % sides, sides+k) for k in range(sides)]


def frame_x(s, r):
    """X of a layer's aft face at radius r, measured from its aft face on the axis: the same for both layers, since they are parallel."""
    return fsh.face_x_at(s, r)-fsh.stations(s)['face']


def frame_beam_mesh(s):
    """One radial ladder beam along local +Y behind a layer, following the dome with a straight chord every third bay."""
    q = layers_table(s); m = q['frame_chord_radius_m']; depth = q['frame_depth_m']; r0 = q['frame_ring_offset_m']; r1 = fsh.shield_radius(s)-0.2
    n = 3*round((r1-r0)/q['frame_bay_m']/3); nodes = [r0+(r1-r0)*i/n for i in range(n+1)]
    fore = [(frame_x(s, r)-m, r, 0.0) for r in nodes]; aft = [(frame_x(s, r)-depth+m, r, 0.0) for r in nodes]
    parts = [strut_mesh(c[i], c[i+3], m) for c in (fore, aft) for i in range(0, n, 3)]
    parts += [strut_mesh(*((fore[i], aft[i+1]) if i % 2 else (aft[i], fore[i+1])), q['frame_lace_radius_m'], 4) for i in range(len(nodes)-1)]
    return fsh.merged(parts)


def frame_ring_radii(s):
    q = layers_table(s); r = table(s)['outer_radius_m']; outer = q['frame_outer_ring_m']
    return [q['frame_ring_offset_m'], r-q['frame_ring_offset_m'], r+q['frame_ring_offset_m'], outer, fsh.shield_radius(s)-0.2]


def frame_rings_mesh(s, segments=72):
    q = layers_table(s); m = q['frame_chord_radius_m']; parts = []
    for r in frame_ring_radii(s):
        for x in (frame_x(s, r)-m, frame_x(s, r)-q['frame_depth_m']+m):
            vs = [(x+m*math.sin(b), (r+m*math.cos(b))*math.cos(a), (r+m*math.cos(b))*math.sin(a))
                  for a in (2*math.pi*i/segments for i in range(segments)) for b in (2*math.pi*j/4 for j in range(4))]
            parts.append((vs, [(4*i+j, 4*((i+1) % segments)+j, 4*((i+1) % segments)+(j+1) % 4, 4*i+(j+1) % 4) for i in range(segments) for j in range(4)]))
    return fsh.merged(parts)


def layer_collar_mesh(s, layer):
    """Collars that join a layer frame to the head of its stage on all seven lances."""
    q = layers_table(s); inner = layer_stage(s, layer)['radius']+0.02; outer = q['frame_ring_offset_m']; parts = []
    for a in axes(s):
        vs, fs = tilted_like_face(s, turned_profile([(-q['frame_depth_m'], inner), (-q['frame_depth_m'], outer), (-0.02, outer), (-0.02, inner), (-q['frame_depth_m'], inner)]), a['r'])
        c, sn = math.cos(a['azimuth']), math.sin(a['azimuth'])
        parts.append(([(x-a['sag_m'], y*c-z*sn+a['y'], y*sn+z*c+a['z']) for x, y, z in vs], fs))
    return fsh.merged(parts)


def screen(s):
    """(name, ok, detail) for the fit of lances, layers and frames, stowed and extended."""
    t = table(s); q = layers_table(s); can = canister(s); clr = fsh.clearance(s); face = can['face']; st = fsh.stations(s); out = []
    over = overlaps_m(s)
    out.append(('sliding joints keep their overlap extended', min(over) >= t['minimum_overlap_m'], f'{min(over):.2f} m'))
    radii = [can['radius'], *t['stage_radii_m']]
    out.append(('stages nest', all(a-b >= 0.1 for a, b in zip(radii, radii[1:])), f'{radii}'))
    lay = fsh.disruptor_layers(s); frame_aft = [layer['aft_hub']-q['frame_depth_m'] for layer in lay]
    out.append(('near frame stows ahead of the canister mouths', frame_aft[0] >= can['x1']+0.1, f"{frame_aft[0]-can['x1']:.2f} m"))
    out.append(('layers stow without touching', all(f-layer['front_hub'] >= 0.1 for f, layer in zip(frame_aft[1:], lay)), f'{frame_aft[1]-lay[0]["front_hub"]:.2f} m'))
    out.append(('stowed layers end behind the lance tips', lay[-1]['front_hub']+0.1 <= st['lance_tip'], f"{st['lance_tip']-lay[-1]['front_hub']:.2f} m"))
    truss = fsh.truss(s); m = truss['member_radius']
    ring_gap = min(abs(r['radius']-t['outer_radius_m'])-can['radius']-m for r in truss['rings'])
    spoke_gap = min(t['outer_radius_m']*abs(math.sin(sp['azimuth']-a['azimuth'])) for sp in truss['spokes'] for a in axes(s)[1:])-can['radius']-m
    out.append(('canisters clear the truss rings and spokes', min(ring_gap, spoke_gap) >= clr, f'{min(ring_gap, spoke_gap):.2f} m'))
    out.append(('canisters clear the hull', t['outer_radius_m']-can['radius']-fsh.body_radius(s) >= clr, f"{t['outer_radius_m']-can['radius']-fsh.body_radius(s):.2f} m"))
    import hull_geometry
    gaps = []
    for d in hull_geometry.dock_corridors(s):
        u = (math.cos(d['theta']), math.sin(d['theta'])); a, b = ((d['x'], d[k]*u[0], d[k]*u[1]) for k in ('r0', 'r1'))
        gaps += [fsh.segment_distance(a, b, (can['x0']-c['set_back_m'], c['y'], c['z']), (can['x1']-c['set_back_m'], c['y'], c['z']))-d['radius']-can['radius'] for c in axes(s)[1:]]
        gaps += [fsh.segment_distance(a, b, w['a'], w['b'])-d['radius']-w['radius'] for w in braces(s)]
    out.append(('canisters and braces clear the docking corridors', min(gaps) >= clr, f'{min(gaps):.2f} m'))
    return out
