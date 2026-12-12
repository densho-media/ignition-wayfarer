"""#57 Habitat district separation and reinforced Fiji Crown thrust transfer: the parametric lab variant (VARIANT, not canon).

Pure (standard library + src/wayfarer): reads the released spec, rebuilds the production Crown frame (vertex_cluster.frame) and the
candidate, screens both with the project's beam FE (src/wayfarer/fe_frame.py), and writes results/hcb.json. Blender only draws what this
module returns (gen_variant.py, make_review.py).

    python3 lab/variants/habitat-crown-bracing/variant.py            # ~1-2 min

Two independent parts, one parameter table (PARAMS, every value PROTOTYPE unless a source is named):

  HD  habitat district: the six split LOW tabs move off the rotor bay to the same blade planes, radii and face area over the farm's aft end;
      the bypass-collar aft legs keep their chord nodes and incline aft onto the existing x 55.51 body nodes. Nothing is deleted.
  CT  Crown thrust transfer: per engine two triangulated A-frames from the cradle to a two-ring thrust girder (the thrust ring plus an aft
      ring 2 m behind it, posts and diagonals), replacing the two thrust struts and the two flank ties; the Crown optionally moves aft by
      dx (0 = the released station). Spokes, chords, cradles, trunnions, hub struts and pickups are kept.

Screening only: linear beam FE, PROTOTYPE allowables (PSA materials.toml factors), fixed hull boundary at the trans:00 top (x -160.49),
no joint flexibility, no thermal stress. A heavier or sized member is not a verified capacity."""
import copy
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / 'src' / 'wayfarer'), str(ROOT / 'src')]
import spec  # noqa: E402
import layout  # noqa: E402
import vertex_cluster as vc  # noqa: E402
import vertex_engine as ve  # noqa: E402
import fe_frame as fe  # noqa: E402
import architecture as ar  # noqa: E402

PARAMS = dict(
    # ---- HD habitat district ----
    tab_fwd_start_x=76.60,          # relocated LOW tabs start aft-face of the farm deck (deck t-planes end at x 76.48) + 0.12 m
    leg_land_x=55.51,               # bypass-collar aft legs land on the existing body nodes at x 55.51 (r 5.0, az +-8.6 deg of the sector)
    # ---- CT Crown thrust transfer ----
    shifts_m=[0.0, 2.0, 4.0, 6.0],  # Crown aft displacement cases; 0 = released station
    girder_depth_m=2.0,             # aft ring of the thrust girder this far aft of the strut-foot plane (structure.ring_depth_m = 2.0)
    girder_ring_r=0.36,             # aft ring tube radius (production thrust ring 0.359 m)
    post_r=0.30,                    # girder posts and diagonals
    aframe_r=0.80,                  # candidate primary A-frame strut outer radius (production thrust strut 0.72)
    flank_r=0.60,                   # candidate flank strut outer radius (production flank tie 0.544)
    # ---- loads and allowables ----
    ratings_MN={'verified': 21.77, 'wide': 43.4, 'narrow': 46.1},   # #22 SOURCE; DPA-2 wide 0.94 x narrow; FDA rating 46.12
    dlf=1.25,                       # ignition / ripple dynamic load factor on thrust (PROTOTYPE)
    tvc_deg=1.0,                    # thrust misalignment per engine for the lateral case (PROTOTYPE)
    field_radial_MN=13.94,          # inter-engine radial pull per engine, Vertex coil-set screen (vertex_structure.inter_engine NOMINAL); Fiji value OPEN
    t_min=0.004, sizing_iterations=10, sizing_target=0.95, finish_passes=6,
    review_shift_m=2.0,             # the shifted case drawn in the review file: the largest shift inside the released 390 m envelope
)
TI = dict(E=114e9, G=44e9, rho=4430.0, Ftu=950e6, Fty=880e6)        # PSA materials.toml, Ti-6Al-4V (Grade 5) at 293 K
FS_U, FS_Y, KNOCK = 1.4, 1.25, 0.65                                    # PSA materials.toml factors
ALLOW = min(TI['Ftu'] / FS_U, TI['Fty'] / FS_Y)
G0 = 9.80665


def load_spec():
    return spec.load()[0]


def shifted(s, dx):
    """Spec copy with the Crown moved aft by dx (placements follow front_x_m); the thrust ring and the hull stay."""
    s2 = copy.deepcopy(s); s2['propulsion_cluster']['front_x_m'] -= dx
    return s2


# ---------------------------------------------------------------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------------------------------------------------------------

def tr_nodes(s):
    """Thrust-ring nodes at the strut-foot plane (aft face of the 2 m ring), r 5.5 m."""
    return vc.ring_nodes(s)


def aft_ring_nodes(s):
    x0 = tr_nodes(s)[0][0] - PARAMS['girder_depth_m']
    return [(x0, n[1], n[2]) for n in tr_nodes(s)]


def _az(p):
    return math.degrees(math.atan2(p[2], p[1])) % 360


def _clear(s, a, b, r):
    return vc.clear_of_keepouts(s, a, b, r)


def crown_members(s, design):
    """Member list (name, family, p0, p1, outer radius, role) of the Crown frame for design 'B' (production) or 'C' (candidate).
    Cradle rings, trunnions, spokes, chords, hub and hub struts come from production in both."""
    out = []
    for p in vc.frame(s):
        n = p['name']
        if p.get('shape') == 'tube' or 'points' in p:
            g = p
            fam = ('hub_strut' if n.startswith('CL_Hub_Thrust') else 'strut' if '_Thrust_Strut_' in n else 'flank' if 'Flank_Tie' in n
                   else 'spoke' if 'Spoke' in n else 'chord' if 'Chord' in n else 'trunnion' if 'Trunnion' in n else 'other')
            if fam == 'trunnion':
                continue                               # modelled as rigid engine-to-cradle links below
            if design == 'C' and fam in ('strut', 'flank'):
                continue                               # replaced by the A-frames
            pts = g['points']
            if p.get('placement'):
                pl = vc.placements(s)[p['placement'] - 1]; pts = [vc.to_ship(pl, q) for q in pts]
            out.append(dict(name=n, fam=fam, p0=tuple(pts[0]), p1=tuple(pts[-1]), r=g['radius'], role='production'))
    if design == 'C':
        out += aframes(s)
        T, A = tr_nodes(s), aft_ring_nodes(s)
        for k in range(12):
            out.append(dict(name=f'VAR_CT_AftRing_{k:02}', fam='girder_ring', p0=A[k], p1=A[(k + 1) % 12], r=PARAMS['girder_ring_r'], role='girder'))
            out.append(dict(name=f'VAR_CT_Post_{k:02}', fam='girder_web', p0=T[k], p1=A[k], r=PARAMS['post_r'], role='girder'))
            out.append(dict(name=f'VAR_CT_Diag_{k:02}', fam='girder_web', p0=T[k], p1=A[(k + 1) % 12], r=PARAMS['post_r'], role='girder'))
    return out


def aframes(s):
    """Per engine: two A-frames (cradle hub-side points loc 150 / 210 to a thrust-ring node and the aft-ring node of the next azimuth,
    a triangle with the girder post as its base) and two flank struts (cradle loc 90 / 270 to the nearest girder node on their own side).
    Landings avoid the comms gimbal sweeps (vertex_cluster.keepouts) and never cross the engine body."""
    T, A = tr_nodes(s), aft_ring_nodes(s); out = []
    ra, rf = PARAMS['aframe_r'], PARAMS['flank_r']
    for pl in vc.placements(s):
        j = pl['n']; az_e = pl['azimuth_deg'] % 360
        for side, loc in (('A', 150), ('B', 210)):
            c = vc.cradle_point(s, pl, loc)
            # the two girder nodes on this side of the engine azimuth, nearest first, both rings
            cand = sorted(range(12), key=lambda k: (abs(((_az(T[k]) - _az(c) + 180) % 360) - 180)))
            picks = []
            for k in cand:
                for ring, P in (('TR', T), ('AR', A)):
                    if len(picks) < 2 and (ring, k) not in picks and all(pk[0] != ring for pk in picks) and _clear(s, c, P[k], ra * 1.1):
                        picks.append((ring, k))
                if len(picks) == 2:
                    break
            for ring, k in picks:
                P = T if ring == 'TR' else A
                out.append(dict(name=f'VAR_CT_N{j}_AFrame_{side}_{ring}{k:02}', fam='aframe', p0=c, p1=P[k], r=ra, role='primary thrust path'))
        used = {int(m['name'][-2:]) for m in out if m['name'].startswith(f'VAR_CT_N{j}_AFrame')}
        for side, loc in (('A', 90), ('B', 270)):
            c = vc.cradle_point(s, pl, loc)
            sd = 1 if ((_az(c) - az_e + 180) % 360) - 180 > 0 else -1
            own = [k for k in range(12) if (((_az(A[k]) - az_e + 180) % 360) - 180) * sd > 0 and abs(((_az(A[k]) - az_e + 180) % 360) - 180) < 75]
            near = sorted(own, key=lambda k: (k in used, math.dist(c, A[k])))   # its own side; spread onto a node the A-frames do not use
            k = next((k for k in near if _clear(s, c, A[k], rf * 1.1)), None)
            if k is None:                                              # own side blocked by a comms sweep: the nearest clear node
                k = next(k for k in sorted(range(12), key=lambda k: math.dist(c, A[k])) if _clear(s, c, A[k], rf * 1.1))
            out.append(dict(name=f'VAR_CT_N{j}_Flank_{side}_AR{k:02}', fam='flankstrut', p0=c, p1=A[k], r=rf, role='flank thrust path'))
    return out


def nodes_of_interest(s):
    return dict(thrust_ring=tr_nodes(s), aft_ring=aft_ring_nodes(s), stations=vc.stations(s),
                placements=[dict(n=p['n'], az=p['azimuth_deg'], origin=p['origin']) for p in vc.placements(s)])


# ---------------------------------------------------------------------------------------------------------------------------------
# FE model
# ---------------------------------------------------------------------------------------------------------------------------------

def tube(r, t):
    t = min(t, r * 0.999); ri = r - t
    A = math.pi * (r * r - ri * ri); I = math.pi / 4 * (r ** 4 - ri ** 4)
    return dict(A=A, Iy=I, Iz=I, J=2 * I, c=r, r_out=r, t=t)


class Model:
    """Crown frame on a fixed hull: thrust ring (production section) + trans:00 longerons and diagonals to fixed nodes at x -160.49 r 5.0."""

    def __init__(self, s, design, walls=None):
        self.s, self.design = s, design
        self.F = fe.Frame(); F = self.F; self.key = {}; self.el = []
        self.members = crown_members(s, design)
        self.walls = walls or {}
        est = ve.stations(vc.engine_spec(s)); xc = (est['collar_fwd'] + est['collar_aft']) / 2
        self.xc = xc

        def node(p):
            k = tuple(round(v, 3) for v in p)
            if k not in self.key:
                self.key[k] = F.node(p)
            return self.key[k]
        self.node = node
        # hull: thrust ring nodes at the foot plane and fixed trans nodes
        T = tr_nodes(s); x_top = -160.4938
        self.tr = [node(p) for p in T]
        hull = [node((x_top, 5.0 * math.cos(math.radians(30 * k)), 5.0 * math.sin(math.radians(30 * k)))) for k in range(12)]
        for h in hull:
            F.fix(h)
        ring_sec = tube(0.3588, 0.01527); trans_sec = tube(0.314, 0.0126)        # production 'ring' and 'trans:00' (PSA record)
        # production 'pickup' group: a square of four nodes at r 2.6 m (x -169.07) with three spokes each to the thrust ring, tied to the
        # spine axis (PSA iface links to x -162.24 / -163.24, here one fixed spine node): it braces the ring in its plane
        pk_sec = tube(0.4692, 0.020); if_sec = tube(0.30, 0.020)
        spine = node((-162.74, 0.0, 0.0)); F.fix(spine)
        sq = {az: node((-169.07, 2.6 * math.cos(math.radians(az)), 2.6 * math.sin(math.radians(az)))) for az in (0, 90, 180, 270)}
        spokes = {0: (-30, 0, 30), 90: (60, 90, 120), 180: (150, 180, 210), 270: (240, 270, 300)}   # nearest ring nodes (PSA lands two on +-8.6 deg sector nodes)
        for az, n_ in sq.items():
            self._beam(n_, sq[(az + 90) % 360], pk_sec, f'HULL_Pickup_Square_{az}', fixed=True)
            self._beam(n_, spine, if_sec, f'HULL_Pickup_Iface_{az}', fixed=True)
            for a_ in spokes[az]:
                self._beam(n_, self.tr[int(round((a_ % 360) / 30)) % 12], pk_sec, f'HULL_Pickup_Spoke_{az}_{a_ % 360}', fixed=True)
        for k in range(12):
            self._beam(self.tr[k], self.tr[(k + 1) % 12], ring_sec, 'HULL_ThrustRing_%02d' % k, fixed=True)
            self._beam(self.tr[k], hull[k], trans_sec, 'HULL_Trans_L_%02d' % k, fixed=True)
            self._beam(self.tr[k], hull[(k + 1) % 12], trans_sec, 'HULL_Trans_D_%02d' % k, fixed=True)
        # engines: master node on the axis at the collar station; rigid links to the cradle at the trunnion azimuths
        self.eng = {}
        g = ve.config(vc.engine_spec(s))['geometry']; R = vc.config(s)['cradle_radius_m']
        cr = {}
        for pl in vc.placements(s):
            j = pl['n']; e = node(vc.to_ship(pl, (xc, 0, 0))); self.eng[j] = (e, pl)
            ring = [node(vc.cradle_point(s, pl, a)) for a in range(0, 360, 15)]
            cr[j] = ring
            sec = tube(vc.config(s)['member_radius_m'], self.walls.get(f'CL_N{j}_Cradle', 0.03))
            for i in range(24):
                self._beam(ring[i], ring[(i + 1) % 24], sec, f'CL_N{j}_Cradle_{i:02}', sized=f'CL_N{j}_Cradle')
            for az in g['trunnion_azimuths_deg']:
                F.beam(e, node(vc.cradle_point(s, pl, az)), fe.rigid(), 0, 0, name=f'RIGID_N{j}_trunnion_{int(az)}')
        # hub: rigid body on its axis node
        st = vc.stations(s); self.hub = node((st['collar'], 0.0, 0.0))
        # members
        for m in self.members:
            a = self._snap(m['p0']); b = self._snap(m['p1'])
            for p, n in ((m['p0'], a), (m['p1'], b)):
                pass
            sec = tube(m['r'], self.walls.get(m['name'], 0.02))
            self._beam(a, b, sec, m['name'], sized=m['name'], fam=m['fam'])
        # rigid links from the hub axis node to every node on the hub (rim points)
        for k_, n in list(self.key.items()):
            if abs(math.hypot(k_[1], k_[2])) <= vc.config(s)['hub_radius_m'] + 1e-3 and st['hub_aft'] - 0.01 <= k_[0] <= st['hub_fwd'] + 0.01 and n != self.hub:
                F.beam(self.hub, n, fe.rigid(), 0, 0, name='RIGID_hub')
        if design == 'C':
            for n in [node(p) for p in aft_ring_nodes(s)]:
                pass

    def _snap(self, p):
        """Snap a member end to the nearest existing thrust-ring node (feet sit 0.2-0.5 m inboard of the node centre) or cradle node."""
        best = None
        for k_, n in self.key.items():
            d = math.dist(k_, p)
            if d < 0.65 and (best is None or d < best[0]):
                best = (d, n)
        return best[1] if best else self.node(p)

    def _beam(self, a, b, sec, name, sized=None, fixed=False, fam='hull'):
        i = self.F.beam(a, b, sec, TI['E'], TI['G'], name=name)
        self.el.append(dict(i=i, name=name, sized=sized, fixed=fixed, fam=fam, L=math.dist(self.F.nodes[a], self.F.nodes[b])))

    # ---- loads ----
    def apply(self, case, T_MN):
        F = self.F; F.loads = {}
        s = self.s; pls = {j: pl for j, (e, pl) in self.eng.items()}
        n_on = case.get('engines', [1, 2, 3, 4]); Te = T_MN * 1e6 / 4 * PARAMS['dlf']
        Mship = 18810.8e3; m_e = 262.27e3
        a = (T_MN * 1e6 * len(n_on) / 4) / Mship
        for j, (e, pl) in self.eng.items():
            X, Y, Z = pl['axes']
            f = [0.0, 0.0, 0.0]
            if j in n_on:
                th = math.radians(case.get('tvc', 0.0))
                d = [X[i] * math.cos(th) + Z[i] * math.sin(th) for i in range(3)]      # tangential misalignment: a roll couple
                f = [Te * d[i] for i in range(3)]
            f[0] -= m_e * a                                                             # inertia relief of the engine itself
            fr = case.get('field', 0.0) * 1e6
            if fr:
                u = (0.0, pl['origin'][1], pl['origin'][2]); L = math.hypot(u[1], u[2])
                f[1] -= fr * u[1] / L; f[2] -= fr * u[2] / L
            if case.get('lateral_g'):
                f[2] -= m_e * G0 * case['lateral_g']
            F.load(e, F=f)

    def solve(self):
        return self.F.solve()


CASES = [
    dict(id='LC1', name='four engines, rating x DLF'),
    dict(id='LC2', name='diagonal pair N1+N4 (allowed mode)', engines=[1, 4]),
    dict(id='LC3', name='engine-out transient: N1 tripped, three running', engines=[2, 3, 4]),
    dict(id='LC4', name=f"TVC: {PARAMS['tvc_deg']} deg tangential misalignment on every engine", tvc=PARAMS['tvc_deg']),
    dict(id='LC5', name='LC1 + inter-engine radial field (Vertex coil-set screen; Fiji OPEN)', field=PARAMS['field_radial_MN']),
]


def element_demand(f, el, sec):
    """Smallest wall (outer radius as drawn) that carries this element's forces with util <= 1: exact tube section, strength
    (axial + bending at the ultimate allowable) and Euler buckling with knockdown. Bisection; a solid bar if nothing thinner holds."""
    r = sec['r_out']
    def ok(t):
        return util(f, el, tube(r, t)) <= 1.0
    if ok(1e-4):
        return 1e-4, True
    lo, hi = 1e-4, r
    if not ok(hi):
        return r, False
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if ok(mid) else (mid, hi)
    sig = fe.stress(f, tube(r, hi)) / ALLOW
    return hi, sig >= 0.999


def util(f, el, sec):
    sig = fe.stress(f, sec) / ALLOW
    buck = 0.0
    if f['N'] < 0:
        Pcr = KNOCK * math.pi ** 2 * TI['E'] * sec['Iy'] / el['L'] ** 2
        buck = FS_U * abs(f['N']) / Pcr
    return max(sig, buck)


def size(s, design, T_MN, cases=None):
    """Fully stressed sizing of the Crown frame walls (outer radii as drawn) for every case at T_MN; hull members keep their sections."""
    walls = {}
    for it in range(PARAMS['sizing_iterations']):
        M = Model(s, design, walls)
        req = {}
        for c in cases or CASES:
            M.apply(c, T_MN); R = M.solve()
            for e in M.el:
                if not e['sized']:
                    continue
                f = R['forces'][e['i']]; sec = M.F.elements[e['i']]['sec']
                t, _ = element_demand(f, e, sec)
                req[e['sized']] = max(req.get(e['sized'], 0.0), t)
        new = {k: max(PARAMS['t_min'], v / PARAMS['sizing_target']) for k, v in req.items()}
        walls = {k: (new[k] if it == 0 else 0.5 * new[k] + 0.5 * walls.get(k, new[k])) for k in new} if it < PARAMS['sizing_iterations'] - 1 else new
    for _ in range(PARAMS['finish_passes']):     # monotone finish: only thicken, so load shed by stiffening cannot leave a member over
        M = Model(s, design, walls); req = {}
        for c in cases or CASES:
            M.apply(c, T_MN); R = M.solve()
            for e in M.el:
                if e['sized']:
                    t, _ = element_demand(R['forces'][e['i']], e, M.F.elements[e['i']]['sec'])
                    req[e['sized']] = max(req.get(e['sized'], 0.0), t)
        if all(req[k] <= walls[k] for k in req):
            break
        walls = {k: max(walls[k], req[k] / PARAMS['sizing_target']) for k in walls}
    return walls


def evaluate(s, design, T_MN, walls):
    M = Model(s, design, walls)
    rows = {}; hull_u = 0.0; hull_gov = None; node_R = {}
    crown_u = 0.0; crown_gov = None
    for c in CASES:
        M.apply(c, T_MN); R = M.solve(); cu_h = cu_c = 0.0
        for e in M.el:
            f = R['forces'][e['i']]; sec = M.F.elements[e['i']]['sec']; u = util(f, e, sec)
            if e['fixed']:
                if u > hull_u:
                    hull_u, hull_gov = u, (e['name'], c['id'])
            elif e['sized'] and u > crown_u:
                crown_u, crown_gov = u, (e['name'], c['id'])
            if e['fixed']:
                cu_h = max(cu_h, u)
            elif e['sized']:
                cu_c = max(cu_c, u)
        # hull reactions at the fixed trans tops: peak axial node load vs mean; radial sum at the thrust ring
        ax = [abs(v[0]) for v in R['reactions'].values()]
        rows[c['id']] = dict(hull_util=cu_h, crown_util=cu_c, peak_node_axial_MN=max(ax) / 1e6, mean_node_axial_MN=sum(ax) / len(ax) / 1e6, peak_to_mean=max(ax) / (sum(ax) / len(ax)) if sum(ax) else 0.0,
                             max_engine_disp_mm=max(math.sqrt(sum(R['u'][e][i] ** 2 for i in range(3))) for e, _ in M.eng.values()) * 1e3,
                             ring_hoop_max_MN=max(abs(R['forces'][e['i']]['N']) for e in M.el if e['name'].startswith('HULL_ThrustRing')) / 1e6,
                             ring_moment_max_MNm=max(math.hypot(R['forces'][e['i']]['My'], R['forces'][e['i']]['Mz']) for e in M.el if e['name'].startswith('HULL_ThrustRing')) / 1e6)
    mass = {}
    for e in M.el:
        if e['sized']:
            sec = M.F.elements[e['i']]['sec']
            fam = next((m['fam'] for m in M.members if m['name'] == e['sized']), 'cradle')
            mass[fam] = mass.get(fam, 0.0) + sec['A'] * e['L'] * TI['rho'] / 1e3
    # local modes (Rayleigh, engine masses on the frame): 1 g per direction, f = 1/(2 pi) sqrt(g/delta)
    modes = {}
    for d, vec in (('axial', (1, 0, 0)), ('lateral_y', (0, 1, 0)), ('lateral_z', (0, 0, 1))):
        M.F.loads = {}
        for j, (e, pl) in M.eng.items():
            M.F.load(e, F=[262.27e3 * G0 * v for v in vec])
        R = M.solve()
        dm = max(abs(sum(R['u'][e][i] * vec[i] for i in range(3))) for e, _ in M.eng.values())
        modes[d] = 1 / (2 * math.pi) * math.sqrt(G0 / dm)
    # thrust-line efficiency: axial share of the primary members' force at LC1
    M.apply(CASES[0], T_MN); R = M.solve(); ax = rad = 0.0
    for e in M.el:
        m = next((m for m in M.members if m['name'] == e['sized'] and m['fam'] in ('strut', 'flank', 'aframe', 'flankstrut')), None)
        if m:
            N = abs(R['forces'][e['i']]['N']); d = [m['p1'][i] - m['p0'][i] for i in range(3)]; L = math.dist(m['p0'], m['p1'])
            ax += N * abs(d[0]) / L; rad += N * math.hypot(d[1], d[2]) / L
    return dict(design=design, thrust_MN=T_MN, crown_mass_t=sum(mass.values()), crown_mass_by_family_t=mass,
                crown_util_max=crown_u, crown_governing=crown_gov, hull_util_max=hull_u, hull_governing=hull_gov,
                hull_strength_limit_MN=T_MN / hull_u if hull_u else None, cases=rows, local_modes_Hz=modes,
                primary_radial_to_axial=rad / ax if ax else None, dof=R['dof'])


# ---------------------------------------------------------------------------------------------------------------------------------
# habitat district
# ---------------------------------------------------------------------------------------------------------------------------------

def habitat(s):
    """Ring-bay figures before and after, from the spec and the drawn PSA members (no Blender)."""
    P = PARAMS
    ring = dict(A=(62.06, 66.06), B=(68.06, 72.06), r_outer=30.0, r_inner=24.49)
    lay = layout.origins(s)
    H, _ = ar.hardened_members(s)
    legs = [m for m in H if m['group'] == 'collar:14' and min(math.hypot(*m['p0'][1:]), math.hypot(*m['p1'][1:])) < 5.5]
    chord_r = 0.757
    tabs = dict(x=(lay['RADIATOR_ZONE_FRONT'], 73.21), r=(31.51, 37.0), off_m=1.0, per_blade=2, blades=(30, 150, 270))
    L_tab = tabs['x'][1] - tabs['x'][0]
    new_tabs = dict(tabs, x=(P['tab_fwd_start_x'], P['tab_fwd_start_x'] + L_tab))
    face_area = 2 * 3 * L_tab * (tabs['r'][1] - tabs['r'][0])

    def leg_gap(x_foot):
        """Axial gap from ring A's aft face to the nearest leg surface over the ring's radial span r 24.5-30 (legs at az +-8.6 deg)."""
        g = []
        for r in (24.49, 27.0, 30.0):
            x = x_foot + (r - 5.0) / (33.95 - 5.0) * (60.36 - x_foot)
            g.append(ring['A'][0] - x - chord_r)
        return min(g), g
    before_leg = min(leg_gap(59.51)[0], leg_gap(60.36)[0])
    after_leg = leg_gap(P['leg_land_x'])[0]
    new_legs = []
    for m in legs:
        p0, p1 = (m['p0'], m['p1']) if math.hypot(*m['p0'][1:]) < math.hypot(*m['p1'][1:]) else (m['p1'], m['p0'])
        new_legs.append(dict(old_foot=p0, new_foot=(P['leg_land_x'], p0[1], p0[2]), head=p1, r=m['r'], t=m['t'], N_MN=m['N_MN']))
    return dict(rings=ring, low_front_x=lay['RADIATOR_ZONE_FRONT'], deck_aft_face_x=74.00, ring_gap_m=ring['B'][0] - ring['A'][1],
                tabs_before=tabs, tabs_after=new_tabs, tab_face_area_m2=face_area,
                gaps_before=dict(ringA_aft_to_LOW_front=ring['A'][0] - lay['RADIATOR_ZONE_FRONT'], ringA_aft_to_collar_leg=before_leg,
                                 ring_outer_to_LOW_tab=tabs['r'][0] - ring['r_outer'], ring_outer_to_collar_chord=33.95 - chord_r - ring['r_outer'],
                                 ringB_fwd_to_deck=74.00 - ring['B'][1], ring_to_ring=ring['B'][0] - ring['A'][1]),
                gaps_after=dict(ringA_aft_to_LOW_front=ring['A'][0] - lay['RADIATOR_ZONE_FRONT'], ringA_aft_to_collar_leg=after_leg,
                                ring_outer_to_LOW_tab=None, ring_outer_to_collar_chord=33.95 - chord_r - ring['r_outer'],
                                ringB_fwd_to_deck=74.00 - ring['B'][1], ring_to_ring=ring['B'][0] - ring['A'][1],
                                ringB_fwd_to_moved_tab=P['tab_fwd_start_x'] - ring['B'][1]),
                legs=new_legs)


def collar_sector(x_foot):
    """Local screen of one bypass-collar sector (az 150, the most loaded): legs fixed at their body nodes, the girder's forward end loaded with
    the PSA chord forces at 21.77 MN (inner -1.00 MN, outer +1.12 MN), drawn section r 0.757 / t 42 mm (Al-Li 2195)."""
    E, G = 76e9, 28.5e9; sec = tube(0.757, 0.042); allow = 455e6 / 1.25
    F = fe.Frame(); nd = {}
    def n(x, r, az):
        k = (round(x, 3), round(r, 3), round(az, 3))
        if k not in nd:
            a = math.radians(az); nd[k] = F.node((x, r * math.cos(a), r * math.sin(a)))
        return nd[k]
    az = 150.0
    ci = [n(x, 33.95, az) for x in (60.36, 67.38, 74.41)]; co = [n(x, 35.95, az) for x in (60.36, 67.38, 74.41)]
    els = []
    def b(a, c, nm):
        els.append((F.beam(a, c, sec, E, G, name=nm), nm, math.dist(F.nodes[a], F.nodes[c])))
    for i in range(2):
        b(ci[i], ci[i + 1], f'inner{i}'); b(co[i], co[i + 1], f'outer{i}'); b(ci[i], co[i + 1], f'diag{i}')
    for i in range(3):
        b(ci[i], co[i], f'vert{i}')
    feet = []
    for d in (-8.6, 8.6):
        for x in ((59.51, 60.36) if x_foot is None else (x_foot, x_foot + 0.85)):
            f_ = n(x, 5.0, az + d); F.fix(f_); feet.append(f_); b(f_, ci[0], f'leg{x:.2f}{d:+.0f}')
    # the forward end is held laterally and radially by the deck ring (springs), loaded axially with the chord forces
    for c in (ci[2], co[2]):
        for dof in (1, 2):
            F.spring(c, dof, 5e8)
    F.load(ci[2], F=(-1.00e6, 0, 0)); F.load(co[2], F=(1.12e6, 0, 0))
    # an axial push through the bypass as a whole (both chords in compression, the girder carrying spine load around the rotor bay)
    R1 = F.solve()
    F.loads = {}; F.load(ci[2], F=(-1.2e6, 0, 0)); F.load(co[2], F=(-1.2e6, 0, 0)); R2 = F.solve()
    out = {}
    for tag, R in (('couple', R1), ('axial', R2)):
        u = max(fe.stress(R['forces'][i], sec) / allow for i, _, _ in els)
        legs = [R['forces'][i]['N'] / 1e6 for i, nm, _ in els if nm.startswith('leg')]
        disp = max(abs(R['u'][c][0]) for c in (ci[2], co[2])) * 1e3
        out[tag] = dict(util_max=u, leg_axial_MN=legs, end_axial_disp_mm=disp)
    return out


def envelope(s, dx):
    import fiji_crown as fc
    g = json.loads((ROOT / 'data/architecture/fiji_crown.json').read_text())['geometry']
    overall = g['overall_length_m']; env = json.loads((ROOT / 'data/architecture/fiji_crown.json').read_text())['decisions']['envelope_m']
    lance_margin = 0.01                              # DPA-3 stern Lance tip 0.01 m inside the 390 m envelope (DPA-6 section 8)
    return dict(dx=dx, overall_m=overall + dx, envelope_m=env, margin_production_m=env - overall - dx, margin_with_stern_lance_m=lance_margin - dx)


def consequences(dx, mass_delta_t):
    """Mass, CG and mission consequences of a Crown shift dx and a structure mass change (screening)."""
    FDA = json.loads((ROOT / 'data/architecture/fiji_crown.json').read_text())['configurations']['FICTIONAL_PRODUCTION']
    M0 = FDA['ship']['departure_t']; dry = FDA['ship']['dry_t']
    lines_t_per_m = 4 * 0.20                         # four engines' trunk, HOT header and service runs per metre of shift (PROTOTYPE)
    hub_struts_t = 0.0                               # sized and counted in the Crown frame mass
    added = mass_delta_t + lines_t_per_m * dx
    cg_shift = -(1100.0 * dx) / M0                    # district moves aft; ship CG aft (m)
    dv_c = -1.28e-6 * added                          # DPA-1 four-burn speed per tonne of dry mass (THEORY)
    root = json.loads((ROOT / 'data/architecture/fiji_crown.json').read_text())['root']
    d0 = 25.0                                        # burn to the chamfered blade root edge, order of the 25 m chamfer (screen)
    dep = root['blade_deposition_GW'] * (d0 / (d0 + dx)) ** 2
    return dict(added_dry_t=added, cg_shift_m=cg_shift, four_burn_dv_c=dv_c, departure_t=M0 + added, dry_t=dry + added,
                blade_deposition_GW=dep, blade_deposition_released_GW=root['blade_deposition_GW'], blade_target_GW=root['blade_target_GW'])


def main():
    s0 = load_spec()
    res = dict(variant='habitat-crown-bracing', issue=57, status='CANDIDATE (lab variant, not canon)', params=PARAMS,
               allowable_MPa=ALLOW / 1e6, factors=dict(FS_u=FS_U, FS_y=FS_Y, knockdown=KNOCK, dlf=PARAMS['dlf']), material='Ti-6Al-4V (PSA materials.toml)',
               inputs_hash=__import__('hashlib').sha256((ROOT / 'data/wayfarer_3d.toml').read_bytes() + (ROOT / 'data/architecture/fiji_crown.json').read_bytes()).hexdigest()[:16])
    res['habitat'] = habitat(s0)
    res['collar_sector'] = dict(released=collar_sector(None), inclined=collar_sector(PARAMS['leg_land_x']))
    crown = []
    for dx in PARAMS['shifts_m']:
        s = shifted(s0, dx)
        for design in ('B', 'C'):
            if design == 'B' and dx not in (0.0, 4.0):
                continue
            row = dict(design=design, dx=dx, envelope=envelope(s, dx), ratings={})
            for rk, T in PARAMS['ratings_MN'].items():
                w = size(s, design, T)
                ev = evaluate(s, design, T, w)
                row['ratings'][rk] = ev
                if rk == 'narrow':
                    w2 = size(s, design, T, cases=CASES[:4])
                    row['narrow_thrust_only_sizing_t'] = evaluate(s, design, T, w2)['crown_mass_t']
                print(f"{design} dx={dx} {rk} {T} MN: crown {ev['crown_mass_t']:.1f} t u {ev['crown_util_max']:.2f}  hull u {ev['hull_util_max']:.2f} "
                      f"{ev['hull_governing']}  peak/mean {ev['cases']['LC1']['peak_to_mean']:.2f}  ring M {ev['cases']['LC1']['ring_moment_max_MNm']:.2f} MNm  "
                      f"modes {min(ev['local_modes_Hz'].values()):.2f} Hz  rad/ax {ev['primary_radial_to_axial']:.2f}  LC1 hull u {ev['cases']['LC1']['hull_util']:.2f}", flush=True)
            row['members'] = [dict(m, p0=list(m['p0']), p1=list(m['p1'])) for m in crown_members(s, design) if m['role'] != 'production'] if design == 'C' else []
            row['walls_narrow'] = size(s, design, PARAMS['ratings_MN']['narrow']) if design == 'C' else {}
            crown.append(row)
    res['crown'] = crown
    res['review'] = dict(shift_m=PARAMS['review_shift_m'])
    b0 = next(r for r in crown if r['design'] == 'B' and r['dx'] == 0.0)
    for r in crown:
        dm = r['ratings']['narrow']['crown_mass_t'] - b0['ratings']['narrow']['crown_mass_t']
        r['consequences_at_narrow'] = consequences(r['dx'], dm)
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'hcb.json').write_text(json.dumps(res, indent=1, default=float))
    print('WF_HCB written', HERE / 'results' / 'hcb.json')


if __name__ == '__main__':
    main()
