"""WSI-1.0 ship architecture (Track F working configuration, PROTOTYPE): the one authority for the integrated ship's configuration,
placement, structural member set and mass ledger. Standard library only.

data/architecture/wsi_1_0.json holds what the joint ISSA-PSA-WSI integration fixed and the owner accepted on 2026-12-02 (equipment and
mounts, the T-A farm vessels, utility routes, keep-outs, thermal interfaces, the radiator layout, the mass ledger with one owner per row,
the mission point); data/architecture/wsi_1_0_structure.json holds the PSA-sized primary structure (nodes and members). Both carry their
provenance. The research workspaces that produced them (work/ship-systems-architecture, work/primary-structural-architecture,
work/wayfarer-systems-integration) are history; nothing in src/ reads them.

Frame: the data are in the WSI frame, ship axes with the drive end at X -144.75 m. x() maps a WSI X to the production frame (centred
ship, data/wayfarer_3d.toml ship.length), so the data follow the drive end whatever the ship length. Azimuths and radii are unchanged.

Ownership (owner 2026-12-02, "one physical component, one authoritative geometry representation"): dimensions and datums stay in
data/wayfarer_3d.toml; placement, structure members, equipment and the mass ledger come from here; the generators draw each physical
component once, from whichever of the two owns it (OWNERS).

    python3 src/wayfarer/architecture.py      # prints the summary and the checks
"""
import json
import math
from functools import lru_cache
from pathlib import Path

import layout

ROOT = Path(__file__).resolve().parents[2]
WSI_AFT_X = -144.75             # drive end in the WSI frame
CONFIG = 'data/architecture/wsi_1_0.json'
STRUCTURE = 'data/architecture/wsi_1_0_structure.json'
BODIES = 'data/architecture/wsi_1_0_bodies.json'

# Who draws and who weighs each physical component (owner rule 2026-12-02). 'generator' is the production module that builds it.
OWNERS = {
    'primary structure (FE members, fittings, pickups, collars, deck, keels)': ('components/architecture.structure', 'ledger STRUCTURE (provisional)'),
    'T-A farm vessels': ('components/storage (fuel_storage)', 'ledger TANKAGE + PROPELLANT'),
    'radiator blades, HOT / L2 / WARM / LOW sections, bulkhead': ('components/revision.thermal (radiator_zones, thermal_geometry)', 'ledger radiators_thermal + ISSA rows'),
    'H6a trunk columns, HOT manifolds, split LOW tabs': ('components/architecture_parts.thermal_hardware', 'ledger ISSA thermal rows'),
    'L2 power units, cryo stations, He-3 pumps, store, ECLSS hub, LOG-G1, Module 10, MRU, EXT-TA, buses': ('components/architecture.machinery', 'ledger ISSA / WSI rows'),
}


def enabled(s):
    a = s.get('architecture') or {}
    return bool(a.get('enabled'))


@lru_cache(maxsize=4)
def _read(rel):
    return json.loads((ROOT/rel).read_text())


def config(s=None):
    rel = (s or {}).get('architecture', {}).get('config', CONFIG)
    return _read(rel)


def structure(s=None):
    rel = (s or {}).get('architecture', {}).get('structure', STRUCTURE)
    return _read(rel)


def dx(s):
    """WSI frame -> production frame shift along X."""
    return layout.origin(s, 'AFT')-WSI_AFT_X


def x(s, xw):
    return xw+dx(s)


def pz(az_deg, r):
    a = math.radians(az_deg)
    return r*math.cos(a), r*math.sin(a)


def blades(s):
    """The three radiator blade planes: production phase + 360 k / count (one angular reference)."""
    n = s['radiators']['count']; ph = s['prototype']['radiator_phase_deg']
    return [(ph+360.0*k/n) % 360.0 for k in range(n)]


def ledger(s=None):
    return (s or {}).get('architecture', {}).get('flown_ledger') or config(s)['ledger']


def mission(s):
    """The flown mission at the architecture's ledger: departure, end of mission and the four burns by the same rocket equation the
    operating point uses (operating_point.mission's mass ratio per burn), so the burn masses stay consistent with the drive."""
    import first_ignition
    L = ledger(s); q = s['physics']['operating_point']; n = q['mission_burns']
    fi = first_ignition.result(s); dv = fi['ramp_m_s3']*fi['time_s']**2/2; R = math.exp(dv/q['exhaust_velocity_m_s'])
    m0 = L['departure_t']*1e3; end = L['end_of_mission_t']*1e3; P = m0-end
    masses = [m0/R**i for i in range(n+1)]
    return dict(burns=n, mass_ratio_per_burn=R, propellant_kg=P, end_mass_kg=end, added_tank_kg=L['tankage_t']*1e3, departure_mass_kg=m0,
                burn_masses_kg=masses, burn_expelled_kg=[a-b for a, b in zip(masses, masses[1:])], source=f'architecture {L.get("config_id") or config(s)["provenance"]["config_id"]} ledger',
                rocket_equation_residual=masses[-1]/end-1.0)


def members(s):
    """Primary structure members in the production frame: (name, family, group, material, p0, p1, r, t)."""
    S = structure(s); d = dx(s); N = [(n[0]+d, n[1], n[2]) for n in S['nodes']]
    return [dict(i=i, fam=m['fam'], group=m['group'], mat=m['mat'], primary=m['primary'], p0=N[m['a']], p1=N[m['b']], r=m['r'], t=m['t'], N_MN=m['N_MN'])
            for i, m in enumerate(S['members'])]


HARDENING = 'data/architecture/structure_hardening.toml'


def _circle(x, R, n=16):
    return [(x, R*math.cos(2*math.pi*k/n), R*math.sin(2*math.pi*k/n)) for k in range(n)]


def _clip(m, inside, n_per_m=20):
    """Spans of member m outside the predicate inside(point, member): [(p0, p1, cut_at_p0, cut_at_p1)]."""
    a, b = m['p0'], m['p1']; L = math.dist(a, b); n = max(2, int(L*n_per_m)+1)
    P = [tuple(a[i]+(b[i]-a[i])*k/n for i in range(3)) for k in range(n+1)]; ins = [inside(p, m) for p in P]
    if not any(ins):
        return None
    out, k = [], 0
    while k <= n:
        if ins[k]:
            k += 1; continue
        j = k
        while j+1 <= n and not ins[j+1]:
            j += 1
        if j > k:
            out.append((P[k], P[j], k > 0, j < n))
        k = j+1
    return out


def _closest_on_segment(p, a, b):
    d = [b[i]-a[i] for i in range(3)]; L2 = sum(u*u for u in d)
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, sum((p[i]-a[i])*d[i] for i in range(3))/L2))
    return tuple(a[i]+t*d[i] for i in range(3))


def hardened_members(s):
    """The PSA members with the production hardening applied (data/architecture/structure_hardening.toml): repointed cone legs, members
    clipped out of the crew trunk, the storm shelter, the airlock and the docking ports, each cut end landed on the named alternative path
    (spine wall, ring frame, portal cage), plus the added members (inner spine frame, rings, portals). Returns (members, report): the new
    members carry fam 'hard' with their own group, material and radius; report lists per entry the clipped and added members and the added
    mass (thin tubes, kg; the removed lengths are reported too)."""
    import fnmatch, tomllib
    M = members(s); p = ROOT/HARDENING
    if not enabled(s) or not p.exists():
        return M, {}
    H = tomllib.loads(p.read_text()); rep = {}
    tube = lambda a, b, r, t, mat: DENSITY[mat]*2*math.pi*r*t*math.dist(a, b)
    def new(grp, mat, a, b, r, t, eid):
        q = dict(i=-1, fam='hard', group=grp, mat=mat, primary=True, p0=a, p1=b, r=r, t=t, N_MN=0.0, hardening=eid)
        rep[eid]['added_kg'] += tube(a, b, r, t, mat); rep[eid]['added'] += 1
        return q
    for e in H.get('panel_split', []):           # a sector panel kinked outward at a mid-azimuth node (K-brace round equipment)
        rep[e['id']] = dict(problem=e['problem'], clipped=0, added=0, added_kg=0.0, removed_kg=0.0)
        a_mid = math.radians(e['mid_az']); R = e['r']; out, adds = [], []
        def at(x):
            return (x, R*math.cos(a_mid), R*math.sin(a_mid))
        for m in M:
            if m['i'] in e['diagonals'] or m['i'] in e['frames']:
                assert m['group'].split(':')[0] in ('diag', 'frame'), (e['id'], m['i'], m['group'])
                rep[e['id']]['clipped'] += 1; rep[e['id']]['removed_kg'] += tube(m['p0'], m['p1'], m['r'], m['t'], m['mat'])
                if m['i'] in e['frames']:        # the frame chord through the panel becomes two chords via the mid node
                    k = at(m['p0'][0]); adds += [dict(m, p0=m['p0'], p1=k, hardening=e['id']), dict(m, p0=k, p1=m['p1'], hardening=e['id'])]
                else:                            # the diagonal becomes two, each across one half panel
                    adds += [dict(m, p0=m['p0'], p1=at(m['p1'][0]), hardening=e['id']), dict(m, p0=at(m['p0'][0]), p1=m['p1'], hardening=e['id'])]
                continue
            out.append(m)
        xs = sorted({q['p0'][0] for q in adds})
        L = e['longeron']; adds.append(new(f"hard:{e['id']}", L['mat'], at(xs[0]), at(xs[-1]), L['tube_r'], L['t'], e['id']))
        for q in adds[:-1]:
            rep[e['id']]['added'] += 1; rep[e['id']]['added_kg'] += tube(q['p0'], q['p1'], q['r'], q['t'], q['mat'])
        M = out+adds
    for e in H.get('station_frame', []):         # added ring frames at named stations (rail radius)
        rep[e['id']] = dict(problem=e['problem'], clipped=0, added=0, added_kg=0.0, removed_kg=0.0)
        for x in e['x']:
            C = _circle(x, e['r'], 24); M = M+[new(f"hard:{e['id']}", e['mat'], a, b, e['tube_r'], e['t'], e['id']) for a, b in zip(C, C[1:]+C[:1])]
    for e in H.get('radial_shift', []):          # move every node at or beyond r_from radially by dr (keeps the truss depth)
        rep[e['id']] = dict(problem=e['problem'], clipped=0, added=0, added_kg=0.0, removed_kg=0.0, moved=0)
        def mv(q):
            h = math.hypot(q[1], q[2])
            return q if h < e['r_from'] else (q[0], q[1]*(h+e['dr'])/h, q[2]*(h+e['dr'])/h)
        out = []
        for m in M:
            n = dict(m, p0=mv(m['p0']), p1=mv(m['p1']))
            if n['p0'] != m['p0'] or n['p1'] != m['p1']:
                n['hardening'] = e['id']; rep[e['id']]['moved'] += 1
                rep[e['id']]['removed_kg'] += DENSITY[m['mat']]*2*math.pi*m['r']*m['t']*(math.dist(m['p0'], m['p1'])-math.dist(n['p0'], n['p1']))
            out.append(n)
        M = out
    for e in H.get('repoint', []):
        rep[e['id']] = dict(problem=e['problem'], clipped=0, added=0, added_kg=0.0, removed_kg=0.0)
        out = []
        for m in M:
            if any(fnmatch.fnmatchcase(m['group'], g) for g in e['groups']):
                for end in ('p0', 'p1'):
                    q = m[end]
                    if abs(q[0]-e['from_x']) < 0.02 and math.hypot(q[1], q[2]) < 1e-3:
                        o = m['p1' if end == 'p0' else 'p0']; a = math.atan2(o[2], o[1])
                        old = math.dist(m['p0'], m['p1'])
                        m = dict(m, **{end: (e['to_x'], e['to_r']*math.cos(a), e['to_r']*math.sin(a))}, hardening=e['id'])
                        rep[e['id']]['removed_kg'] += DENSITY[m['mat']]*2*math.pi*m['r']*m['t']*max(0.0, old-math.dist(m['p0'], m['p1']))
                        rep[e['id']]['clipped'] += 1
            out.append(m)
        f = e.get('inner_frame')
        if f:
            C = _circle(f['x'], f['r'])
            out += [new(f"hard:{e['id']}", f['mat'], a, b, f['tube_r'], f['t'], e['id']) for a, b in zip(C, C[1:]+C[:1])]
        M = out
    for e in H.get('keepout', []):
        R = rep.setdefault(e['id'], dict(problem=e['problem'], clipped=0, added=0, added_kg=0.0, removed_kg=0.0))
        sel = lambda m: m['fam'] != 'rail' and any(fnmatch.fnmatchcase(m['group'], g) for g in e['groups'])
        if e['shape'] == 'cyl':
            x0, x1 = e['x']
            inside = lambda q, m: x0 <= q[0] <= x1 and math.hypot(q[1], q[2]) < e['r']
        else:
            lo, hi = e['lo'], e['hi']
            inside = lambda q, m: all(lo[i]-m['r'] <= q[i] <= hi[i]+m['r'] for i in range(3))
        out, planes, cuts = [], set(), []
        for m in M:
            spans = _clip(m, inside) if sel(m) else None
            if spans is None:
                out.append(m); continue
            R['clipped'] += 1; R['removed_kg'] += DENSITY[m['mat']]*2*math.pi*m['r']*m['t']*math.dist(m['p0'], m['p1'])
            if abs(m['p0'][0]-m['p1'][0]) < 1e-3:
                planes.add(round(m['p0'][0], 3))
            for a, b, ca, cb in spans:
                q = dict(m, p0=a, p1=b, hardening=e['id']); out.append(q); cuts.append((q, ca, cb))
                R['removed_kg'] -= DENSITY[m['mat']]*2*math.pi*m['r']*m['t']*math.dist(a, b)
        added = []
        if e['land'] == 'ring' and planes:
            g = e['ring']
            for x in sorted(planes):
                C = _circle(x, g['r'], 24); added += [new(f"hard:{e['id']}", g['mat'], a, b, g['tube_r'], g['t'], e['id']) for a, b in zip(C, C[1:]+C[:1])]
        elif e['land'] == 'portal' and cuts:
            g = e['portal']; w = g['tube_r']+0.05; cr = g.get('clamp_r', 1e9)
            y0, z0, y1, z1 = lo[1]-w, lo[2]-w, hi[1]+w, hi[2]+w
            def clamp(q):            # a portal stays inside the casing: points past clamp_r follow the casing
                h = math.hypot(q[1], q[2]); return q if h <= cr else (q[0], q[1]*cr/h, q[2]*cr/h)
            def rect(x, dense=True):
                C = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
                if not dense:
                    return [clamp(q) for q in C]
                out = []
                for a, b in zip(C, C[1:]+C[:1]):
                    n = max(1, int(math.dist(a, b)/0.5))
                    out += [clamp(tuple(a[i]+(b[i]-a[i])*k/n for i in range(3))) for k in range(n)]
                return out
            xs = sorted({lo[0]-w, hi[0]+w} | {x for x in planes if lo[0] < x < hi[0]})
            for x in xs:
                C = rect(x); added += [new(f"hard:{e['id']}", g['mat'], a, b, g['tube_r'], g['t'], e['id']) for a, b in zip(C, C[1:]+C[:1]) if math.dist(a, b) > 1e-3]
            for k in range(4):
                added.append(new(f"hard:{e['id']}", g['mat'], rect(xs[0], False)[k], rect(xs[-1], False)[k], g['tube_r'], g['t'], e['id']))
        if added:            # each cut end lands on the nearest point of the added ring or portal members
            for q, ca, cb in cuts:
                for end, cut in (('p0', ca), ('p1', cb)):
                    if cut:
                        c = min((_closest_on_segment(q[end], a['p0'], a['p1']) for a in added), key=lambda c: math.dist(c, q[end]))
                        if math.dist(c, q[end]) < 3.0:
                            q[end] = c
        M = out+added
    portal = {e['id'] for e in H.get('keepout', []) if e.get('land') == 'portal'}
    for e in H.get('resize', []):                # the verified record's sections (PSA hardening sizing), last so every span is final
        R = rep.setdefault(e['id'], dict(problem='SH-03' if e['group'].startswith('collar') else 'WSI-P27', clipped=0, added=0, added_kg=0.0,
                                         removed_kg=0.0, resized=0))
        for k, m in enumerate(M):
            if m['group'] != e['group'] or m['i'] == -1 or (e.get('spans') == 'portal' and m.get('hardening') not in portal):
                continue
            R['added_kg'] += tube(m['p0'], m['p1'], e['r'], e['t'], m['mat'])-tube(m['p0'], m['p1'], m['r'], m['t'], m['mat'])
            R['resized'] += 1; M[k] = dict(m, r=e['r'], t=e['t'])
    import reconciled
    if reconciled.collar_legs_rerouted(s):
        M, rep['EC-1'] = reconciled.reroute_collar(s, M)
    import outer_frame
    if outer_frame.enabled(s):
        M, rep['OF-1'] = outer_frame.strengthen_ship(s, M)
    return M, rep


CASING = 'data/architecture/casing_penetrations.toml'


@lru_cache(maxsize=2)
def _casing(rel):
    import tomllib
    p = ROOT/rel
    return tomllib.loads(p.read_text()) if p.exists() else {}


def casing(s):
    return _casing(CASING) if enabled(s) else {}


def casing_crossings(s, a, b, step=0.05):
    """Points where the straight segment a -> b (production frame) crosses the casing mid-surface: [(point, casing part)]."""
    C = casing(s).get('casing', [])
    if not C:
        return []
    def R(x):
        c = next((c for c in C if c['x'][0] <= x <= c['x'][1]), None)
        return (c['r']-c['thickness']/2, c['part']) if c else (None, None)
    L = math.dist(a, b); n = max(2, int(L/step)+1); out = []; prev = None
    for k in range(n+1):
        q = tuple(a[i]+(b[i]-a[i])*k/n for i in range(3)); rc, part = R(q[0])
        if rc is None:
            prev = None; continue
        side = math.hypot(q[1], q[2]) > rc
        if prev is not None and side != prev[0]:
            out.append((tuple((u+v)/2 for u, v in zip(q, prev[1])), part))
        prev = (side, q)
    return out


def sleeve_mass_kg(s, r_part):
    S = casing(s).get('sleeve')
    if not S:
        return 0.0
    ri = r_part+S['gap']; return S['density']*math.pi*((ri+S['wall'])**2-ri**2)*S['length']+S['boot_kg']


def frame_stations(s):
    """Production X of the architecture's ring frames (frame and module-frame members, rounded to 1 mm)."""
    S = structure(s); d = dx(s); N = S['nodes']
    return sorted({round(N[m['a']][0]+d, 3) for m in S['members'] if m['fam'] in ('frame', 'modframe') and abs(N[m['a']][0]-N[m['b']][0]) < 1e-6})


def snap_to_frame(s, x):
    """The architecture frame station nearest to x: where a radiator root boom or stay lands on the WSI-1.0 cage."""
    return min(frame_stations(s), key=lambda f: abs(f-x))


DENSITY = dict(CFRPHM=1600.0, ALLI2195=2710.0, AL6061=2700.0, AL5083=2660.0, TI64=4430.0, IFACE=0.0)   # kg/m3 (PSA matlib)


@lru_cache(maxsize=2)
def _structure_groups(rel):
    """PSA structure as one part per member group (WSI frame): mass from the members (thin tubes), scaled so the total is the PSA structure
    mass (joints and fittings), centre and own inertia from the members as point masses."""
    T = _read(rel); N = T['nodes']; G = {}
    for m in T['members']:
        rho = DENSITY[m['mat']]
        if not rho:
            continue
        a, b = N[m['a']], N[m['b']]; L = math.dist(a, b); mass = rho*2*math.pi*m['r']*m['t']*L
        G.setdefault(m['group'], []).append((mass, [(u+v)/2 for u, v in zip(a, b)]))
    total = sum(q[0] for g in G.values() for q in g); k = T['structure_t']*1e3/total; out = []
    for grp, q in G.items():
        M = sum(x[0] for x in q)*k; c = [sum(x[0]*x[1][i] for x in q)*k/M for i in range(3)]
        I = [sum(x[0]*k*sum((x[1][j]-c[j])**2 for j in range(3) if j != i) for x in q) for i in range(3)]
        out.append(dict(name=f'structure {grp}', m=M, c=tuple(c), I=tuple(I), owner='PSA structure'))
    return out


def mass_parts(s, left):
    """Every mass of the ship with `left` (0..1) of the mission propellant aboard, production frame: the placed bodies of the architecture
    (interpolated between its depletion states, propellant drains in proportion) and the PSA structure. Parts as mass_model._part."""
    B = _read((s or {}).get('architecture', {}).get('bodies', BODIES))['states']; d = dx(s)
    st = sorted(B, key=lambda q: q['left']); lo = max((q for q in st if q['left'] <= left+1e-12), key=lambda q: q['left'])
    hi = min((q for q in st if q['left'] >= left-1e-12), key=lambda q: q['left'])
    w = 0.0 if hi['left'] == lo['left'] else (left-lo['left'])/(hi['left']-lo['left']); out = []
    for a, b in zip(lo['bodies'], hi['bodies']):
        m = a['m']+w*(b['m']-a['m']); c = [u+w*(v-u) for u, v in zip(a['c'], b['c'])]
        I = [a['I'][i][i]+w*(b['I'][i][i]-a['I'][i][i]) for i in range(3)]
        out.append(dict(name=a['name'], m=m, c=(c[0]+d, c[1], c[2]), I=tuple(I), owner=a.get('owner')))
    for q in _structure_groups((s or {}).get('architecture', {}).get('structure', STRUCTURE)):
        out.append(dict(q, c=(q['c'][0]+d, q['c'][1], q['c'][2])))
    return out


def radiator_layout(s):
    """The accepted radiator layout (WSI frame values mapped to production X)."""
    lay = dict(config(s)['radiators']['layout']); d = dx(s)
    for k, v in list(lay.items()):
        if k.endswith('_x') and isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(u, (int, float)) for u in v):
            lay[k] = [v[0]+d, v[1]+d]
        elif k == 'bulkhead_layers_x':
            lay[k] = [u+d for u in v]
    return lay


DEVIATIONS = 'data/architecture/deviations.toml'


def deviations(s):
    """Production checks against the declared WSI-1.0 deviations: (matched, undeclared, stale). Every failure of the listed checks must
    match one declared entry (undeclared otherwise) and every entry must still match a failure (stale otherwise)."""
    import tomllib
    import fuel_loads, fuel_storage, mass_model, operating_point, power_loads, vertex_cluster
    if not enabled(s):
        return [], [], []
    D = tomllib.loads((ROOT/DEVIATIONS).read_text())['deviation']
    runs = {'operating_point.check': operating_point.check, 'fuel_loads.check': fuel_loads.check, 'fuel_storage.check': fuel_storage.check, 'mass_model.check': mass_model.check,
            'power_loads.check': power_loads.check, 'vertex_cluster.check': vertex_cluster.problems, 'spec.length_envelope': length_envelope}
    matched, undeclared, used = [], [], set()
    for name, fn in runs.items():
        for f in fn(s):
            d = next((d for d in D if d['check'] == name and f.startswith(d['match'])), None)
            if d:
                matched.append((d['id'], f)); used.add(d['id'])
            else:
                undeclared.append(f'{name}: {f}')
    # built-geometry entries (check 'inspect.*') are matched by the vehicle inspection, which also refuses anything past their limit_m
    return matched, undeclared, [d['id'] for d in D if d['id'] not in used and not d['check'].startswith('inspect.')]


def length_envelope(s):
    """The body + Lance length against the Drive WORKING envelope (ship.length min/max): one failure string, or none."""
    import forward_shield
    env = s['ship']['length']; o = forward_shield.overall_length(s)
    return [] if env['min'] <= o <= env['max'] else [f"overall length {o:.2f} m (body + Lance) outside the {env['min']:.0f}-{env['max']:.0f} m WORKING envelope"]


CLASHES = 'data/architecture/clashes.toml'


def clashes(s, contacts):
    """Vehicle-inspection contacts ('A:B') against the declared clash register: (by_id, undeclared, stale). by_id maps each entry id to
    its matched contacts; undeclared lists contacts no entry covers; stale lists entries that match nothing."""
    import fnmatch, tomllib
    E = tomllib.loads((ROOT/CLASHES).read_text())['clash'] if enabled(s) else []
    hit = lambda pats, n: any(fnmatch.fnmatchcase(n, q) for q in pats)
    by_id = {e['id']: [] for e in E}; undeclared = []
    for c in contacts:
        a, b = c.split(':', 1)
        e = next((e for e in E if hit(e['a'], a) and hit(e['b'], b)), None)
        (by_id[e['id']] if e else undeclared).append(c)
    return by_id, undeclared, [k for k, v in by_id.items() if not v]


def undeclared(s, check_name, failures):
    """The failures of one production check that no declared deviation covers (all of them when the architecture is off)."""
    import tomllib
    if not enabled(s):
        return list(failures)
    D = [d for d in tomllib.loads((ROOT/DEVIATIONS).read_text())['deviation'] if d['check'] == check_name]
    return [f for f in failures if not any(f.startswith(d['match']) for d in D)]


def check(s):
    """Consistency of the architecture data with the spec: length, farm, blades, ledger closure, one owner per ledger row."""
    if not enabled(s):
        return []
    out = []; C = config(s); D = C['dimensions']; L = C['ledger']
    if abs(s['ship']['length']['value']-D['ship_length_m']) > 1e-3:
        out.append(f'ship.length {s["ship"]["length"]["value"]} vs architecture {D["ship_length_m"]:.4f} m')
    if abs(dx(s)-(layout.origin(s, 'AFT')-WSI_AFT_X)) > 1e-9:
        out.append('frame shift inconsistent')
    if sorted(round(b, 6) for b in blades(s)) != sorted(round(b, 6) for b in D['radiator_envelope']['blades']):
        out.append(f'radiator planes {blades(s)} vs architecture {D["radiator_envelope"]["blades"]}')
    rows = L['rows']; tot = sum(r['t'] for r in rows)
    if abs(tot-L['departure_t']) > 0.5:
        out.append(f'ledger rows {tot:,.2f} t do not close to departure {L["departure_t"]:,.2f} t')
    names = [r['item'] for r in rows]
    if len(set(names)) != len(names):
        out.append('ledger: a row appears twice')
    if any(not r.get('owner') for r in rows):
        out.append('ledger: a row without owner')
    m = mission(s)
    if abs(m['rocket_equation_residual']) > 1e-3:
        out.append(f'mission: ledger end mass and rocket equation differ by {100*m["rocket_equation_residual"]:.3f} %')
    if 'zones' in s['radiators']:                 # radiator zones where the architecture put them (1 mm: WSI anchors LOW at its front)
        import radiator_zones, thermal_geometry
        lay = radiator_layout(s); key = dict(LOW='low_x', WARM='warm_x', L2='l2_x')
        for z in radiator_zones.placed(s):
            if z['id'] in key and max(abs(z['x0']-lay[key[z['id']]][0]), abs(z['x1']-lay[key[z['id']]][1])) > 1e-3:
                out.append(f"radiator zone {z['id']} at {z['x0']:.4f}-{z['x1']:.4f} vs architecture {lay[key[z['id']]]}")
        hot = thermal_geometry.blade_of(s)
        if abs(hot['front_x_m']-lay['hot_x'][1]) > 1e-3 or abs(hot['aft_x_m']-lay['hot_x'][0]) > 1e-3:
            out.append(f"HOT blade {hot['aft_x_m']:.4f}-{hot['front_x_m']:.4f} vs architecture {lay['hot_x']}")
    if C['provenance'].get('track') != 'F':
        out.append('architecture must be labelled Track F')
    return out


if __name__ == '__main__':
    import spec
    s = spec.load()[0]; C = config(s); L = ledger(s)
    print(C['provenance']['config_id'], 'enabled', enabled(s), 'dx', round(dx(s), 4))
    print('departure', round(L['departure_t'], 1), 't, dry', round(L['dry_t'], 1), 't, length', round(C['dimensions']['ship_length_m'], 3), 'm, blades', blades(s))
    print('members', len(structure(s)['members']), 'checks', check(s) or 'PASS')
