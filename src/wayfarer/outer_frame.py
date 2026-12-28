"""The outer frame: three beams along the outer edges of the radiators that carry the drive's push past the crew rings and the tanks.

Members and tube sizes come from data/architecture/outer_frame.json, which lab/studies/outer-frame sizes and exports; [reconciled.outer_frame]
switches it on and owns the choices the sizing does not make. Track F: the beam material and the smart sections are technology entries."""
import json, math
from functools import lru_cache

import architecture

PARTS = {
    'beam': ('chord', 'lace'),
    'engine': ('collar', 'post', 'hub', 'spoke', 'tie', 'tieweb', 'foot'),
    'shield': ('wheel', 'wheelrim'),
    'deck': ('deck', 'deckweb', 'farm', 'farmweb', 'bow'),
    'knee': ('knee',),
}


def config(s):
    return s['reconciled'].get('outer_frame', {})


def enabled(s):
    return bool(config(s).get('enabled')) and architecture.enabled(s)


@lru_cache(maxsize=2)
def _record(path):
    return json.loads((architecture.ROOT/path).read_text())


def record(s):
    return _record(config(s)['data'])


def part_of(family, zone):
    return next(part for part, keys in PARTS.items() if (family if part == 'beam' else zone) in keys)


def sized_members(s):
    """Every tube of the sizing record in the ship's axes: part, group, material, end points, outer radius and wall."""
    q = record(s); shift = architecture.dx(s); nodes = [(n[0]+shift, n[1], n[2]) for n in q['nodes']]
    prefix = {drawn: family for family, drawn in q['family_names'].items()}; out = []
    for family, zone, a, b in q['members']:
        group = f'{prefix[family]}:{zone}'; section = q['sections'][group]
        out.append(dict(part=part_of(family, zone), family=family, group=group, mat=section['mat'], p0=nodes[a], p1=nodes[b], r=section['r'], t=section['t']))
    return out


def members(s):
    """The sized tubes and the cradle links that seat the engines on them."""
    drawn = sized_members(s)
    return drawn+cradle_links(s, drawn)


def outer_face_r(s, az_deg, x):
    """Radius of the outward face of the beam at this azimuth, at station x: where outside hardware stands."""
    az = math.radians(az_deg); reach = []
    for m in sized_members(s):
        a, b = sorted((m['p0'], m['p1']))
        if m['family'] == 'chord' and abs(plane_of(m)-az_deg) < 1e-6 and a[0] <= x <= b[0]:
            share = (x-a[0])/(b[0]-a[0]); reach.append(sum((p+share*(q-p))*u for p, q, u in zip(a[1:], b[1:], (math.cos(az), math.sin(az))))+m['r'])
    return max(reach)


def cradle_links(s, drawn):
    """Short struts from each collar's aft posts to the engine's cradle ring, which holds the trunnion pins."""
    import vertex_cluster as vc
    aft_x = min(min(m['p0'][0], m['p1'][0]) for m in drawn if m['group'] == 'oframe:collar'); post = next(m for m in drawn if m['group'] == 'oframe:post')
    corners = {m[end] for m in drawn if m['group'] == 'oframe:collar' for end in ('p0', 'p1') if abs(m[end][0]-aft_x) < 1e-3}; out = []
    for engine in vc.placements(s):
        seats = [vc.cradle_point(s, engine, turn) for turn in range(0, 360, 15)]
        for corner in sorted(p for p in corners if min(math.dist(p, q) for q in seats) < 4.0):
            out.append(dict(post, p0=min(seats, key=lambda q: math.dist(corner, q)), p1=corner))
    return out


def plane_of(member):
    """Azimuth in degrees of the beam a member belongs to."""
    y, z = member['p0'][1]+member['p1'][1], member['p0'][2]+member['p1'][2]
    return min((30.0, 150.0, 270.0), key=lambda az: abs((math.degrees(math.atan2(z, y))-az+180) % 360-180))


def faces_blade(s, member):
    """Whether a beam member lies in the beam's inner side, next to a glowing blade."""
    az = math.radians(plane_of(member)); out = lambda p: p[1]*math.cos(az)+p[2]*math.sin(az); c = config(s)
    return max(out(member['p0']), out(member['p1'])) < c['inner_side_r_m'] and member['p0'][0] < c['shoes_x_m'][1]


def chord_joints(s):
    """Where a smart section ends on every chord: (point, unit vector along the chord, chord radius); the first of each chord is a leg adjuster."""
    chords = [m for m in members(s) if m['family'] == 'chord']; every = config(s)['sections_every_bays']; out = []
    for az in sorted({plane_of(m) for m in chords}):
        lines = {}
        for m in sorted((m for m in chords if plane_of(m) == az), key=lambda m: min(m['p0'][0], m['p1'][0])):
            aft, fore = sorted((m['p0'], m['p1'])); key = next((k for k, last in lines.items() if math.dist(last[-1][1], aft) < 1e-3), len(lines))
            lines.setdefault(key, []).append((aft, fore, m['r']))
        for line in lines.values():
            for k in range(0, len(line), every):
                aft, fore, r = line[k]; length = math.dist(aft, fore); u = tuple((q-p)/length for p, q in zip(aft, fore))
                out.append(dict(point=tuple(p+0.5*length*v for p, v in zip(aft, u)) if k == 0 else aft, along=u, r=r, leg=k == 0))
    return out


def blade_shoes(s):
    """Sliding holders between a blade's outer edge and its beam; the blade grows along them and never takes the drive's push."""
    c = config(s); x0, x1 = c['shoes_x_m']; n = c['shoes_per_blade']; tip = s['radiators']['outer_radius']['value']
    inner = min(math.hypot(m['p0'][1], m['p0'][2])-m['r'] for m in members(s) if m['family'] == 'lace' and x0 < m['p0'][0] < x1)
    return [dict(x=x0+(x1-x0)*k/(n-1), az_deg=az, r0=tip, r1=max(tip+0.1, inner)) for az in (30.0, 150.0, 270.0) for k in range(n)]


def end_covers(s):
    """The sheet on the front end of each beam that closes its opening in the rim back cover."""
    c = config(s); chords = [m for m in members(s) if m['family'] == 'chord']; bow_x = max(max(m['p0'][0], m['p1'][0]) for m in chords); out = []
    for az in sorted({plane_of(m) for m in chords}):
        a = math.radians(az); corners = sorted({p for m in chords if plane_of(m) == az for p in (m['p0'], m['p1']) if abs(p[0]-bow_x) < 1e-3})
        out.append(dict(az_deg=az, x=c['end_cover_x_m'], r=c['end_cover_r_m'], corners=corners,
                        centre=(c['end_cover_centre_r_m']*math.cos(a), c['end_cover_centre_r_m']*math.sin(a))))
    return out


def strengthen_ship(s, ship_members):
    """The ship's own members at the sizes that share the full push with the beams: walls take the added section, and only slender tubes and the tank deck's grow outward."""
    factors = record(s)['ship_group_factors']; out = []
    rep = dict(problem='full thrust of 46.1 MN shared with the outer beams (OF-1)', resized=0, added_kg=0.0)
    for m in ship_members:
        f = factors.get(m['group'])
        if f:
            r = m['r']*f['r_m']/f['was_r_m']; wall = m['t']*f['area']*m['r']/r; rep['resized'] += 1
            rep['added_kg'] += architecture.DENSITY[m['mat']]*2*math.pi*(r*wall-m['r']*m['t'])*math.dist(m['p0'], m['p1'])
            m = dict(m, r=r, t=wall, hardening='OF-1 full thrust')
        out.append(m)
    return out, rep


def check(s):
    """Clearances against the envelopes the frame passes: [(name, ok, value)]."""
    import habitat_ring, layout, reconciled
    M = members(s); radius = lambda p: math.hypot(p[1], p[2]); c = config(s); out = []
    outer = max(max(radius(m['p0']), radius(m['p1']))+m['r'] for m in M)
    limit = s['forward_shield']['diameter']['value']/2-c['shadow_margin_m']; out.append(('inside the Bow Shield shadow', outer <= limit, round(outer, 3)))
    bow = max(m['p1'][0] for m in M)
    out.append(('ends at the Bow Shield base', bow <= c['bow_end_x_m']+0.6, round(bow, 2)))
    half = habitat_ring.sweep_half(s); ring_x = layout.origin(s, 'RING_A'); spacing = s['habitat']['ring_plane_spacing']['value']
    near = [m for m in M if m['family'] in ('chord', 'lace') and ring_x-half < max(m['p0'][0], m['p1'][0]) and min(m['p0'][0], m['p1'][0]) < ring_x+spacing+half]
    gap = min(min(radius(m['p0']), radius(m['p1']))-m['r'] for m in near)-c['ring_sweep_r_m']; out.append(('clear of the turning rings', gap >= 1.0, round(gap, 3)))
    blade = [min(radius(m['p0']), radius(m['p1']))-m['r']-s['radiators']['outer_radius']['value'] for m in M if m['family'] == 'chord' and m['group'].split(':')[1] != '0leg']
    out.append(('clear of the blade tips', min(blade) > 0.05, round(min(blade), 3)))
    engines = reconciled.engine_axes(s); worst = 99.0
    for m in M:
        if m['part'] in ('engine', 'beam') and min(m['p0'][0], m['p1'][0]) < engines[0]['origin'][0]:
            for k in range(13):
                p = tuple(a+(b-a)*k/12 for a, b in zip(m['p0'], m['p1'])); worst = min(worst, reconciled.nearest_engine_distance(engines, p[1], p[2], p[0])-m['r'])
    out.append(('clear of the engine cartridges', worst >= c['engine_front_r_m'], round(worst, 3)))
    return out
