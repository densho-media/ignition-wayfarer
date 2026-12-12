"""DUST-7 (issue #78, program #61): engine survivability and thermal interfaces of the DUST-5 passive stern. Standard library only.
Study, not canon.

    python3 lab/studies/dust-protection-engine-thermal/study.py        writes results/det.json (about 1-2 min)

DUST-5 (#66, PR #76) placed a Stern Brow (bumper segments at x -186, ports r 11.94 m round each engine), cowl armour and lips
(x -199.8, r 4.35-12.44 m round each engine axis), a Crown-face facing (x -191.3, r 2.15-4.35 m) and a Strike Net on the actual ship,
and left the engine side OPEN: exposed bores, nozzle and plume radiation onto the stern, support joints, thermal distortion, the
radiator view and service. This study asks what the engines do to those parts, and what the parts do to the engines, on the pinned
#66 geometry and the pinned Fiji engine stations, with bounded calculations only:

1. Radiation view screen (Monte Carlo on an axisymmetric model of each engine read from `src/wayfarer/fiji_crown.py`, the DPA-2 engine
   poses and the DUST-5 candidate): which share of the light from (a) the plasma column, (b) the 3,000 K crown and shield rim radiators
   and (c) a unit plume line source lands on each new part, binned by distance from the engine axis. Converted to flux and to a grey
   equilibrium temperature with the DUST-5 blade load (943 K) for: Track F, FT-13 curtain working (photons through optical depth 7.5),
   and Track R, curtain lost (the full photon output until the trip, 1.4 s transient as FDA-5 rates the shield ring).
2. Plume halo: the jet angle beyond which exhaust reaches the cowl armour's inner edge (NARROW and WIDE L4 poses) and the share of jet
   power the edge can take at the 2,400 K ceiling: a requirement on an OPEN distribution, not a claim.
3. Bores: which engine part a grain meets first inside the exhaust opening (ray survey along +X in each bore), what the exhaust does to a
   grain crossing it (momentum and heat; zero credit), and the dust mass a bore ingests against the propellant flow.
4. Cryostat, supports and sensors: the radiation the hot cowl armour throws onto the L4 cryostat 0.16 m forward of it; support
   materials and thermal growth at the computed temperatures; whether the Strike Net's PVDF film survives on the stern.
5. Bounded passive alternatives at system level (mass and heat), and a reconciled telescope (EYE turret) state table.

Classes: MODEL (read from pinned geometry or results), THEORY (a calculation on stated physics), ESTIMATE (material property or rough
value, cited), CANDIDATE / PROTOTYPE (a choice of this study), SPECULATIVE (Track F premise, zero credit), OPEN.
Nothing here changes `data/`, `src/`, the baseline, the register, Drive, the interlocks, the verified 21.77 MN rating or the mission.
"""
import hashlib
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
sys.path.insert(0, str(ROOT / 'src'))
import spec  # noqa: E402
import fiji_crown as FC  # noqa: E402

DWS = ROOT / 'lab/variants/whole-ship-dust-protection/results/dws.json'
STATES = ROOT / 'lab/variants/whole-ship-dust-protection/results/states.json'
DPA2 = ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json'
FDA5 = ROOT / 'lab/studies/fiji-drive-architecture/phase5/results/fda5.json'
FIJI = ROOT / 'data/architecture/fiji_crown.json'
ARCH = ROOT / 'lab/studies/dust-protection-system/results/architecture.json'
PINS = dict(dws='f14e305bf64a351b', dpa2='1d355552535d58b4')
SIGMA = 5.670374e-8
SEED = 78

# ---------- choices and sourced values (each named, each classed) ----------------------------------------------------------------------
PARAMS = dict(
    curtain_tau=(7.5, 'MODEL', 'FT-13 curtain optical depth (FDA-5 radiation ledger); SPECULATIVE premise, Track F only'),
    trip_s=(1.4, 'MODEL', 'curtain-loss transient the FDA-5 shield ring is rated for (trip to shutdown)'),
    rim_T_K=(3000.0, 'MODEL', 'crown and shield rim radiators (fiji_crown.py, FDA-5)'),
    rim_eps=(0.85, 'ESTIMATE', 'rim and fin envelope emissivity (refractory, roughened)'),
    blade_T_K=(943.0, 'MODEL', 'DUST-5 Stern Brow segment temperature from the HOT blades alone (dws.json radiator)'),
    ceiling_K=(2400.0, 'MODEL', 'the program 2,400 K ceiling: no new part may need a hotter one'),
    cc_cp=(1400.0, 'ESTIMATE', 'C/C specific heat near 1,500 K, J/kg K (carbon, handbook class)'),
    bumper_kg_m2=(0.35, 'MODEL', 'DUST-5 Stern Brow bumper areal mass'),
    cowl_kg_m2=(48.0, 'MODEL', 'DUST-5 cowl armour: 26.6 mm C/C at 1,800 kg/m3'),
    pvdf_melt_K=(450.0, 'ESTIMATE', 'PVDF melting point about 177 C (polymer handbook); the Strike Net film (DUST-5 tile_kg note)'),
    cfrp_limit_K=(450.0, 'ESTIMATE', 'epoxy CFRP service ceiling about 180 C; polyimide CFRP about 590 K'),
    csic_E=(90e9, 'ESTIMATE', 'C/SiC tube modulus, Pa (ceramic-matrix composite class, usable above 1,500 K in vacuum)'),
    csic_rho=(2000.0, 'ESTIMATE', 'C/SiC density, kg/m3'),
    csic_cte=(3.0e-6, 'ESTIMATE', 'C/SiC in-plane CTE, 1/K'),
    cc_cte=(1.0e-6, 'ESTIMATE', 'C/C in-plane CTE, 1/K'),
    cryo_jacket_eps=(0.10, 'ESTIMATE', 'L4 cryostat outer jacket emissivity (polished metal / outer MLI layer)'),
    mli_pass=(2e-3, 'ESTIMATE', 'share of the heat on the jacket that reaches the cold mass through good MLI and intercepts (order of magnitude)'),
    plume_len_m=(40.0, 'PROTOTYPE', 'plume line source length aft of the L4 plane for the view screen (emission per metre uniform)'),
    grain_um=(100.0, 'PROTOTYPE', 'grain diameter for the exhaust-crossing screen'),
    n_column=(240000, 'CANDIDATE', 'Monte Carlo rays from the plasma column (seeded)'),
    n_rim=(120000, 'CANDIDATE', 'rays from each rim radiator'),
    n_plume=(120000, 'CANDIDATE', 'rays from the plume line source'),
)
V = {k: v[0] for k, v in PARAMS.items()}
if '--quick' in sys.argv:
    V.update(n_column=6000, n_rim=3000, n_plume=3000)


def digest(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def pinned():
    dws = json.loads(DWS.read_text()); dpa2 = json.loads(DPA2.read_text())
    if dws['inputs_hash'] != PINS['dws'] or dpa2['inputs_hash'] != PINS['dpa2']:
        sys.exit('pinned input moved: dws %s dpa2 %s' % (dws['inputs_hash'], dpa2['inputs_hash']))
    return dws, dpa2


# ---------- geometry ----------------------------------------------------------------------------------------------------------------------
def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def mul(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(a):
    n = math.sqrt(dot(a, a)); return (a[0]/n, a[1]/n, a[2]/n)


class Engine:
    """One Fiji engine as annular boxes (x1, x2, r1, r2) in its own frame (x along the axis, forward +), plus azimuthal plate sets."""

    def __init__(self, name, l4_centre, axis, l4_x, st, core, ve_geo, loops, pose):
        self.name = name
        self.a = norm(tuple(axis))
        self.O = add(tuple(l4_centre), mul(self.a, -l4_x))          # local x = 0 at the engine front
        e1 = norm(cross(self.a, (0.0, 0.0, 1.0))); e2 = cross(self.a, e1)
        self.e1, self.e2 = e1, e2
        pa, pf = core['plasma_x_m']; R = core['radii']; cr_a, cr_f = core['crown_x_m']
        Rc, rin = core['crown_radius_m'], core['crown_inner_radius_m']
        Rs = ve_geo['shield_aft_radius_m']; sh_a, sh_f = st['shield_aft'], st['shield_fwd']
        self.pa, self.pf, self.a_pl = pa, pf, core['plasma_radius_m']
        self.cr_a, self.cr_f, self.Rc = cr_a, cr_f, Rc
        self.sh_a, self.Rs = sh_a, Rs
        self.dx_l4 = 0.0 if pose == 'NARROW' else 0.99                 # DPA-2: only the L4 carriage moves, forward
        b = []
        b.append(('shield', sh_a, sh_f, 0.0, Rs))
        b.append(('shield_rim', sh_a, sh_a+1.2, Rs-0.05, Rs+0.3+0.7))
        for c in st['coils']:
            m = c['cryostat_minor_m']; b.append(('seed_' + c['name'], c['x']-m, c['x']+m, c['r']-m, c['r']+m))
        b.append(('lattice_end_plug', pf+0.45, pf+0.95, 0.0, R['root']))
        b.append(('lattice_aft_ring', pa-0.95, pa-0.45, R['tip'], R['root']))
        for xb in core['bands_x_m']:
            b.append(('hoop_band', xb-0.35, xb+0.35, R['band'][0], R['band'][1]))
        b.append(('crown', cr_a, cr_f, rin, Rc))
        b.append(('crown_rim', cr_a-0.1, cr_f+0.1, Rc, Rc+1.4))
        b.append(('injector_ring', cr_a-0.35-0.24, cr_a-0.35+0.24, rin+0.55-0.24, rin+0.55+0.24))
        d = core['dump_ring']; xd = st['coils'][0]['x']+d['dx_from_seed_m']
        b.append(('dump_ring', xd-d['minor_m'], xd+d['minor_m'], d['R_m']-d['minor_m'], d['R_m']+d['minor_m']))
        for lp in loops:
            m = lp['cryostat_minor_m']; x = lp['x'] + (self.dx_l4 if lp['name'] == 'L4' else 0.0)
            # cryostat torus plus the inboard armour shoes (armour_offset + 2 armour_minor) as one annular box
            b.append(('loop_' + lp['name'], x-m, x+m, lp['r']-m-ve_geo['armour_offset_m']-2*ve_geo['armour_minor_m'], lp['r']+m))
        self.boxes = b
        # radial plate sets: (name, r_cross, half-width m, count, phase deg, x1, x2)
        self.plates = [('lattice_vane', 0.5*(R['lattice'][0]+R['lattice'][1]), 0.08, core['lattice_vanes'], 180.0/core['lattice_vanes'], pa-0.6, pf+0.6),
                       ('lattice_longeron', R['root']+0.15, 0.14, core['lattice_root_longerons'], 0.0, pa-0.9, pf+0.9),
                       ('cage_longeron', ve_geo['max_radius_m']-ve_geo['cage_longeron_radius_m'], ve_geo['cage_longeron_radius_m'],
                        ve_geo['cage_longerons'], 22.5, st['exit'], st['shield_fwd'])]
        self.env = (st['exit']-0.7, 0.0, 0.0, ve_geo['max_radius_m'])       # neighbour engines: solid envelope

    def to_local(self, p):
        q = sub(p, self.O); return (dot(q, self.a), dot(q, self.e1), dot(q, self.e2))

    def dir_local(self, d):
        return (dot(d, self.a), dot(d, self.e1), dot(d, self.e2))

    def to_world(self, x, y, z):
        return add(self.O, add(mul(self.a, x), add(mul(self.e1, y), mul(self.e2, z))))

    def axis_point_at_world_x(self, X):
        xl = (X - self.O[0]) / self.a[0]
        return add(self.O, mul(self.a, xl))


def box_hit(o, d, x1, x2, r1, r2, tmin):
    """Earliest t > tmin where the ray o + t d (engine frame) is inside the solid annulus x1<=x<=x2, r1<=r<=r2."""
    if abs(d[0]) < 1e-12:
        if not (x1 <= o[0] <= x2):
            return None
        lo, hi = -1e18, 1e18
    else:
        ta, tb = (x1-o[0])/d[0], (x2-o[0])/d[0]
        lo, hi = min(ta, tb), max(ta, tb)
    lo = max(lo, tmin)
    if lo > hi:
        return None
    A = d[1]*d[1]+d[2]*d[2]; B = 2*(o[1]*d[1]+o[2]*d[2]); C0 = o[1]*o[1]+o[2]*o[2]
    if A < 1e-14:
        return lo if r1*r1 <= C0 <= r2*r2 else None
    def roots(rr):
        disc = B*B-4*A*(C0-rr)
        if disc < 0:
            return None
        s = math.sqrt(disc); return ((-B-s)/(2*A), (-B+s)/(2*A))
    out = roots(r2*r2)
    if out is None:
        return None
    lo2, hi2 = max(lo, out[0]), min(hi, out[1])
    if lo2 > hi2:
        return None
    if r1 <= 0:
        return lo2
    inn = roots(r1*r1)
    if inn is None:
        return lo2
    # inside [lo2, hi2] but outside (inn0, inn1)
    if lo2 < inn[0] or lo2 > inn[1]:
        return lo2
    return inn[1] if inn[1] <= hi2 else None


def plate_hit(o, d, rc, hw, n, phase, x1, x2, tmin):
    A = d[1]*d[1]+d[2]*d[2]
    if A < 1e-14:
        return None
    B = 2*(o[1]*d[1]+o[2]*d[2]); C0 = o[1]*o[1]+o[2]*o[2]-rc*rc
    disc = B*B-4*A*C0
    if disc < 0:
        return None
    s = math.sqrt(disc)
    best = None
    for t in sorted(((-B-s)/(2*A), (-B+s)/(2*A))):
        if t <= tmin:
            continue
        x = o[0]+t*d[0]
        if not (x1 <= x <= x2):
            continue
        y, z = o[1]+t*d[1], o[2]+t*d[2]
        phi = math.degrees(math.atan2(z, y)) - phase
        step = 360.0/n
        k = round(phi/step); dphi = math.radians(abs(phi-k*step))
        if rc*dphi <= hw:
            best = t; break
    return best


class Scene:
    def __init__(self, engines, stern_x, port_r, rmin, rmax, cowl, facing_x, facing_r):
        self.E = engines
        self.stern_x, self.port_r, self.rmin, self.rmax = stern_x, port_r, rmin, rmax
        self.cowl = cowl                                   # (x, r_in, r_out, lip_r)
        self.facing_x, self.facing_r = facing_x, facing_r

    def trace(self, p, d, own):
        """First hit of a world ray from engine `own` (index; its full model, the others as envelopes). Returns (label, t, world point,
        info)."""
        best = (1e18, 'open', None)
        for i, e in enumerate(self.E):
            o = e.to_local(p); dl = e.dir_local(d)
            if i == own:
                for name, x1, x2, r1, r2 in e.boxes:
                    t = box_hit(o, dl, x1, x2, r1, r2, 1e-6)
                    if t is not None and t < best[0]:
                        best = (t, name, i)
                for name, rc, hw, n, ph, x1, x2 in e.plates:
                    t = plate_hit(o, dl, rc, hw, n, ph, x1, x2, 1e-6)
                    if t is not None and t < best[0]:
                        best = (t, name, i)
                # Crown-face facing on the own engine (engine-frame annulus at the world facing plane)
                xf = (self.facing_x - e.O[0]) / e.a[0]
                t = box_hit(o, dl, xf-0.0266, xf, self.facing_r[0], self.facing_r[1], 1e-6)
                if t is not None and t < best[0]:
                    best = (t, 'crown_facing', i)
            else:
                x1, x2, r1, r2 = e.env
                t = box_hit(o, dl, x1, x2, r1, r2, 1e-6)
                if t is not None and t < best[0]:
                    best = (t, 'neighbour_engine', i)
        # ship-frame planes: Stern Brow, cowl armour and lips
        for label, X in (('stern_brow', self.stern_x), ('cowl', self.cowl[0])):
            if abs(d[0]) < 1e-12:
                continue
            t = (X - p[0]) / d[0]
            if t <= 1e-6 or t >= best[0]:
                continue
            q = add(p, mul(d, t))
            if label == 'stern_brow':
                R = math.hypot(q[1], q[2])
                if not (self.rmin <= R <= self.rmax):
                    continue
                rho = min(math.dist(q, e.axis_point_at_world_x(X)) for e in self.E)
                if rho < self.port_r:
                    continue
                best = (t, 'stern_brow', None)
            else:
                for j, e in enumerate(self.E):
                    rho = math.dist(q, e.axis_point_at_world_x(X))
                    if self.cowl[1] <= rho <= self.cowl[3]:
                        best = (t, 'cowl_armour' if rho <= self.cowl[2] else 'cowl_lip', j)
                        break
        t, label, idx = best
        if label == 'open':
            return 'forward' if d[0] > 0 else 'aft_open', None, None
        q = add(p, mul(d, t))
        return label, q, idx


def iso(rng):
    u = 2*rng.random()-1; ph = 2*math.pi*rng.random(); s = math.sqrt(1-u*u)
    return (u, s*math.cos(ph), s*math.sin(ph))


def lambert(rng, n):
    """Cosine-weighted direction about unit normal n."""
    u, v = rng.random(), rng.random()
    r, ph = math.sqrt(u), 2*math.pi*v
    a = norm(cross(n, (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0))); b = cross(n, a)
    w = math.sqrt(max(0.0, 1-u))
    return norm(add(mul(n, w), add(mul(a, r*math.cos(ph)), mul(b, r*math.sin(ph)))))


BINS = [11.94, 12.5, 13.5, 15.0, 18.0, 22.0, 28.0, 40.0]
COWL_BINS = [4.348, 5.0, 6.0, 7.5, 9.0, 10.5, 11.44, 12.44]


def survey(scene, source, n, rng, own=0):
    """Fire n rays from a source of engine `own`; tally first hits, with Stern Brow and cowl hits binned by distance from the nearest
    engine axis and by face."""
    tally = {}; sb = {}; cw = {}
    e = scene.E[own]
    for _ in range(n):
        if source == 'column':
            r = e.a_pl*math.sqrt(rng.random()); ph = 2*math.pi*rng.random()
            x = e.pa + (e.pf-e.pa)*rng.random()
            p = e.to_world(x, r*math.cos(ph), r*math.sin(ph)); d = iso(rng)
        elif source in ('crown_rim', 'shield_rim'):
            if source == 'crown_rim':
                x = e.cr_a-0.1 + (e.cr_f-e.cr_a+0.2)*rng.random(); rr = e.Rc+1.4+1e-3
            else:
                x = e.sh_a + 1.2*rng.random(); rr = e.Rs+1.0+1e-3
            ph = 2*math.pi*rng.random()
            nl = (0.0, math.cos(ph), math.sin(ph))
            p = e.to_world(x, rr*nl[1], rr*nl[2])
            nw = norm(sub(e.to_world(x, nl[1], nl[2]), e.to_world(x, 0, 0)))
            d = lambert(rng, nw)
        elif source == 'plume':
            x = (-31.2 + e.dx_l4) - V['plume_len_m']*rng.random()
            p = e.to_world(x, 0.0, 0.0); d = iso(rng)
        label, q, idx = scene.trace(p, d, own)
        tally[label] = tally.get(label, 0) + 1
        if label == 'stern_brow':
            rho = min(math.dist(q, en.axis_point_at_world_x(scene.stern_x)) for en in scene.E)
            k = next((i for i in range(len(BINS)-1) if rho < BINS[i+1]), len(BINS)-2)
            face = 'aft' if d[0] > 0 else 'fwd'
            sb.setdefault(face, [0]*(len(BINS)-1))[k] += 1
        elif label in ('cowl_armour', 'cowl_lip'):
            rho = math.dist(q, scene.E[idx].axis_point_at_world_x(scene.cowl[0]))
            k = next((i for i in range(len(COWL_BINS)-1) if rho < COWL_BINS[i+1]), len(COWL_BINS)-2)
            face = 'aft' if d[0] > 0 else 'fwd'
            key = ('own_' if idx == own else 'nbr_') + face
            cw.setdefault(key, [0]*(len(COWL_BINS)-1))[k] += 1
    f = {k: v/n for k, v in sorted(tally.items(), key=lambda kv: -kv[1])}
    return dict(n=n, shares=f, stern_bins={k: [c/n for c in v] for k, v in sb.items()},
                cowl_bins={k: [c/n for c in v] for k, v in cw.items()})


def stern_bin_areas(scene, cell=0.1):
    """Area of the Stern Brow in each distance-from-nearest-axis bin (grid integration)."""
    areas = [0.0]*(len(BINS)-1)
    n = int(scene.rmax/cell)
    for i in range(-n, n+1):
        for j in range(-n, n+1):
            y, z = (i+0.5)*cell, (j+0.5)*cell
            R = math.hypot(y, z)
            if not (scene.rmin <= R <= scene.rmax):
                continue
            q = (scene.stern_x, y, z)
            rho = min(math.dist(q, e.axis_point_at_world_x(scene.stern_x)) for e in scene.E)
            if rho < scene.port_r:
                continue
            k = next((m for m in range(len(BINS)-1) if rho < BINS[m+1]), len(BINS)-2)
            areas[k] += cell*cell
    return areas


def ring_area(a, b):
    return math.pi*(b*b-a*a)


# ---------- the study ----------------------------------------------------------------------------------------------------------------------
def build(pose, stern_x, dws, dpa2, s):
    st = FC.stations(s); core = FC.config(s)['core']; es = FC.engine_spec(s); vg = es['vertex_engine']['geometry']
    import vertex_engine as VE
    loops = VE.stations(es)['loops']
    E = [Engine(r['engine'], r['l4_centre'], r['axis'], -31.2 + (0.0 if pose == 'NARROW' else 0.99), st, core, vg, loops, pose)
         for r in dpa2['poses'][pose]['engines']]
    g = dws['geometry']; c = g['cowl']
    return Scene(E, stern_x, g['port_r'], g['lance_port_r'], 37.6, (c['x'], c['r_in'], c['r_out'], c['lip_r']), -191.3, (2.15, 4.35))


def temps_from(q_list, base_K):
    return [round((base_K**4 + q/(2*SIGMA))**0.25) for q in q_list]


def eye_states(st):
    """Reconciled EYE turret (telescope) state table. Reads the DUST-5 state track; the sources compared are DUST-4 REPORT section 6,
    DPA-3 REPORT section 5 (turret states and interlocks), the Brow closure observation rule B3 and DUST-5 REPORT section 5. Proposes
    operating rules inside the existing interlocks; changes none."""
    d5 = {r['id']: [t['state'] + ('/lid ' + t['lid'].lower() if t['state'] != 'STOWED' else '') for t in r['mechanisms']['turrets']]
          for r in st['states']}
    rows = [
        ('STOWED', 'docked, EVA near the Brow', 'stowed', 'stowed, latched', 'STOWED for docking and EVA', 'all STOWED, lids closed', 'consistent'),
        ('ACCELERATION', 'bow first, thrust', 'L07: a turret deployed and latched before the burn',
         'all stowed (DPA-4 replay)', 'STOWED listed for acceleration; arm moves only engines off; a latched arm may stay out under thrust',
         'F1 FORWARD, deployed and latched before the burn (engines off), lid closed except budgeted windows; others STOWED',
         'conflict: DUST-5 and the DPA-3 use column against B3 and DUST-4; B3 governs (the closure removed the wells)'),
        ('COAST', 'bow first, engines off', 'not stated (L01, L04, L06)', 'all stowed in the Brow shadow', 'arm may move (engines off)',
         'F1 stays FORWARD latched, lid closed; Strike Net logs', 'gap: DUST-4 M1 needs a cue, which stowed turrets cannot give'),
        ('SURVEY', 'coast window', 'one turret forward, lid open', 'F1 FORWARD, lid open', 'lid open only with the arm latched deployed',
         'F1 FORWARD, lid open for the budgeted window', 'consistent'),
        ('FLIP', 'broadside, engines off, 300 s', 'turrets swing (reconfiguration)', 'table: broadside; state track: engine first with F1/F2 '
         'OFF_AXIS (the end-of-flip pose)', 'F1/F2 swing out last, engines off', 'F1 leaves FORWARD at the flip start; F1/F2 OFF_AXIS '
         'last, lids closed until the burn; label the DUST-5 snapshot "end of flip"', 'label conflict only'),
        ('BRAKING', 'engine first, thrust', 'not stated', 'F1/F2 OFF_AXIS, lids open', 'OFF_AXIS braking survey outside the exclusion cone',
         'F1/F2 OFF_AXIS latched, lids open; never along the velocity under thrust (GAP-VELOCITY)', 'consistent'),
        ('ENGINE_OUT', 'engine first, diagonal pair', 'as braking', 'as braking', 'exclusion cone of the lit pair', 'as braking', 'consistent'),
        ('POWER_LOSS', 'any', 'turrets spring-stow, lids close: blind forward', 'F1/F2 shown DEPLOYING at hinge 28 deg (mid-retract snapshot)',
         'POWER_LOSS: stored-energy retract, spring-closed lid', 'POWER_LOSS (retracting to STOWED), lids closed; Strike Net on battery '
         'gives rate and location, never a view', 'label conflict: the snapshot is POWER_LOSS, not DEPLOYING'),
        ('SENSOR_LOSS', 'any (M6)', 'turret stows, lid closes; Strike Net gives rate and location', 'not shown',
         'FAULT_HELD on an arm jam (edge-on, lid closed)', 'failed turret STOWED or FAULT_HELD; one other turret may deploy engines off',
         'consistent'),
    ]
    keys = ('state', 'attitude', 'dust4', 'dust5', 'dpa3_rule', 'proposed', 'finding')
    out = [dict(zip(keys, r), dust5_track=d5.get(r[0])) for r in rows]
    return dict(rows=out, rules_kept=['arm moves only with the engines off', 'latched at 0 or 180 deg before any burn',
                                      'lid open only with the arm latched deployed', 'fail-stowed and fail-closed on power or command loss',
                                      'at most two turrets deployed outside budgeted survey windows', 'no switching under thrust'],
                strike_net='impact monitoring only (rate and location), never emergency observation; stern tiles need a refractory sensor class',
                open=['blind 300 s flip until F1/F2 deploy (B3)', 'blind interval after power loss (no passive optic remains after the closure)',
                      'no look along the velocity while braking (GAP-VELOCITY)'])


def main():
    dws, dpa2 = pinned()
    s = spec.load()[0]
    fda5 = json.loads(FDA5.read_text()); fiji = json.loads(FIJI.read_text())
    rng = random.Random(SEED)
    led = fda5['radiation_ledger'] if 'radiation_ledger' in fda5 else {}
    # ---- power cases (per engine) ----
    fusion_TW = fda5['ships']['calculated|canon|0.5g']['fusion_TW']
    photons_TW, neutrons_TW = 171.5, 9.5                                   # FDA-5 REPORT radiation ledger at the design point (THEORY)
    per_engine_ph = photons_TW*1e12/4
    leak = math.exp(-V['curtain_tau'])
    P = dict(column_trackF_W=per_engine_ph*leak, column_trackR_W=per_engine_ph, fusion_TW=fusion_TW, photons_TW=photons_TW,
             neutrons_TW=neutrons_TW, curtain_transmission=leak,
             scale_to_0p25g=round(fda5['ships']['calculated|canon|0.25g']['fusion_TW']/fusion_TW, 4))
    st = FC.stations(s); core = FC.config(s)['core']; vg = FC.engine_spec(s)['vertex_engine']['geometry']
    Rc = core['crown_radius_m']; Rs = vg['shield_aft_radius_m']
    rim_flux = V['rim_eps']*SIGMA*V['rim_T_K']**4
    crown_env = 2*math.pi*(Rc+1.4)*(core['crown_x_m'][1]-core['crown_x_m'][0]+0.2)
    shield_env = 2*math.pi*(Rs+1.0)*1.2
    P['crown_rim_W'] = rim_flux*crown_env; P['shield_rim_W'] = rim_flux*shield_env
    P['rim_note'] = ('drawn rim envelopes (fin tips) at 3,000 K: %.2f GW per engine; FDA-5 states a 0.01 TW rim capability for the ship, '
                     'which the drawn envelopes do not reach (%.1f GW for four engines)') % ((P['crown_rim_W']+P['shield_rim_W'])/1e9,
                                                                                         4*(P['crown_rim_W']+P['shield_rim_W'])/1e9)
    thrust = dpa2['thrust']['braking']
    P['jet_W_per_engine'] = {k: 0.5*v['thrust_start_MN']*1e6*v['ve_eff_Mm_s']*1e6/4 for k, v in thrust.items()}

    # ---- radiation view screen: candidate (x -186) and alternatives ----
    stations = dict(C37K=-186.0, AFT=-196.5, UMBRA=-176.0)
    view = {}
    for alt, sx in stations.items():
        for pose in ('NARROW', 'WIDE'):
            if alt != 'C37K' and pose == 'NARROW':
                continue
            sc = build(pose, sx, dws, dpa2, s)
            areas = stern_bin_areas(sc)
            res = dict(stern_x=sx, pose=pose, stern_bin_edges=BINS, stern_bin_area_m2=[round(a, 1) for a in areas],
                       cowl_bin_edges=COWL_BINS)
            for src, n in (('column', V['n_column']), ('crown_rim', V['n_rim']), ('shield_rim', V['n_rim']), ('plume', V['n_plume'])):
                res[src] = survey(sc, src, int(n) if alt == 'C37K' and pose == 'WIDE' else int(n)//2, rng)
            view[alt + '_' + pose] = res
            print('WF_VIEW', alt, pose, {k: round(v['shares'].get('stern_brow', 0), 5) for k, v in res.items() if isinstance(v, dict) and 'shares' in v})

    def stern_load(res, P_col, include_rims=True):
        """Per-bin absorbed flux on the Stern Brow (W/m2), four engines (each bin sees every engine by symmetry), both faces."""
        areas = res['stern_bin_area_m2']; q = [0.0]*len(areas)
        srcs = [('column', P_col)] + ([('crown_rim', P['crown_rim_W']), ('shield_rim', P['shield_rim_W'])] if include_rims else [])
        for src, Pw in srcs:
            for face, b in res[src]['stern_bins'].items():
                for k, frac in enumerate(b):
                    if areas[k] > 0:
                        q[k] += 4*frac*Pw/areas[k]
        return q

    def cowl_load(res, P_col):
        """Absorbed flux on the cowl armour and lips of one engine, by bin (own engine plus three neighbours), both faces."""
        q = [0.0]*(len(COWL_BINS)-1)
        areas = [ring_area(COWL_BINS[k], COWL_BINS[k+1]) for k in range(len(q))]
        for src, Pw in (('column', P_col), ('crown_rim', P['crown_rim_W']), ('shield_rim', P['shield_rim_W'])):
            for key, b in res[src]['cowl_bins'].items():
                for k, frac in enumerate(b):
                    q[k] += frac*Pw/areas[k]                     # own + neighbour hits on engine j summed by symmetry
        return q, areas

    thermal = {}
    for key, res in view.items():
        qF = stern_load(res, P['column_trackF_W']); qR = stern_load(res, P['column_trackR_W'])
        cF, careas = cowl_load(res, P['column_trackF_W']); cR, _ = cowl_load(res, P['column_trackR_W'])
        tot = lambda r, Pc: 4*(r['column']['shares'].get('stern_brow', 0)*Pc + r['crown_rim']['shares'].get('stern_brow', 0)*P['crown_rim_W']
                                + r['shield_rim']['shares'].get('stern_brow', 0)*P['shield_rim_W'])
        base = V['blade_T_K']                                                  # blade load as DUST-5 (not re-solved per station)
        thermal[key] = dict(
            stern_total_W_trackF=round(tot(res, P['column_trackF_W'])),
            stern_total_W_trackR=round(tot(res, P['column_trackR_W'])),
            stern_flux_W_m2_trackF=[round(x) for x in qF],
            stern_T_K_trackF=temps_from(qF, base),
            stern_trip_dT_K_trackR=[round(x*V['trip_s']/(V['bumper_kg_m2']*V['cc_cp'])) for x in qR],
            cowl_flux_W_m2_trackF=[round(x) for x in cF],
            cowl_T_K_trackF=temps_from(cF, 0.0),
            cowl_trip_dT_K_trackR=[round(x*V['trip_s']/(V['cowl_kg_m2']*V['cc_cp'])) for x in cR],
            cowl_bin_area_m2=[round(a, 1) for a in careas],
            stern_trip_survive_s=[float('%.2g' % (V['bumper_kg_m2']*V['cc_cp']*max(V['ceiling_K']-T, 0)/q)) if q > 0 else None
                                  for T, q in zip(temps_from(qF, base), [x-y for x, y in zip(qR, qF)])],
            cowl_trip_survive_s=[float('%.2g' % (V['cowl_kg_m2']*V['cc_cp']*max(V['ceiling_K']-T, 0)/q)) if q > 0 else None
                                 for T, q in zip(temps_from(cF, 0.0), [x-y for x, y in zip(cR, cF)])],
            plume_unit_share={k: round(v, 6) for k, v in res['plume']['shares'].items() if k in ('stern_brow', 'cowl_armour', 'cowl_lip', 'crown_facing')},
            plume_cowl_bins=res['plume']['cowl_bins'], plume_stern_bins=res['plume']['stern_bins'])

    # ---- plume radiation allowance: share of jet power the plume may radiate before a receiver bin reaches the ceiling ----
    allow = {}
    for key in ('C37K_WIDE', 'C37K_NARROW', 'AFT_WIDE'):
        res = view[key]; th = thermal[key]
        jet = P['jet_W_per_engine']['WIDE' if 'WIDE' in key else 'NARROW']
        qcap = 2*SIGMA*V['ceiling_K']**4
        worst = []
        for k, a in enumerate(res['stern_bin_area_m2']):
            fr = sum(b[k] for b in res['plume']['stern_bins'].values())
            if fr > 0 and a > 0:
                room = qcap - th['stern_flux_W_m2_trackF'][k] - 2*SIGMA*V['blade_T_K']**4
                worst.append(('stern_brow', BINS[k], max(room, 0)*a/(4*fr*jet)))
        careas = th['cowl_bin_area_m2']
        for k, a in enumerate(careas):
            fr = sum(b[k] for b in res['plume']['cowl_bins'].values())
            if fr > 0:
                room = qcap - th['cowl_flux_W_m2_trackF'][k]
                worst.append(('cowl', COWL_BINS[k], max(room, 0)*a/(fr*jet)))
        worst.sort(key=lambda w: w[2])
        allow[key] = dict(jet_W_per_engine=jet, limiting=[dict(part=w[0], bin_from_m=w[1], max_plume_radiated_share=float('%.3g' % w[2])) for w in worst[:4]])

    # ---- plume halo: direct exhaust onto the cowl inner edge ----
    cowl = dws['geometry']['cowl']; prof = dpa2['poses']
    halo = {}
    for pose in ('NARROW', 'WIDE'):
        l4x = dpa2['poses'][pose]['engines'][0]['l4_centre'][0]
        r0 = dpa2['assumptions']['plume_r0_m']['value']; th = dpa2['poses'][pose]['theta_deg']
        dx = l4x - cowl['x']
        theta_c = math.degrees(math.atan2(cowl['r_in'] - r0, dx))
        edge_area = ring_area(cowl['r_in'], cowl['r_in']+1.0)
        jet = P['jet_W_per_engine'][pose]
        halo[pose] = dict(l4_to_cowl_m=round(dx, 3), plume_theta_deg=th, cowl_edge_angle_deg=round(theta_c, 1), margin_deg=round(theta_c-th, 1),
                          display_rule='90 % of jet power inside theta (DPA-2 D6): up to 10 % may lie beyond, distribution OPEN',
                          edge_band_m2=round(edge_area, 1),
                          max_share_beyond_edge=float('%.2g' % (2*SIGMA*V['ceiling_K']**4*edge_area/jet)),
                          jet_W_per_engine=jet)

    # ---- bores: first part met along +X, exhaust crossing, ingestion ----
    sc = build('WIDE', -186.0, dws, dpa2, s); e = sc.E[0]
    bore = {}; nb = 0
    for i in range(-30, 31):
        for j in range(-30, 31):
            y, z = i*0.1, j*0.1
            if math.hypot(y, z) > 2.95:
                continue
            p = e.to_world(-40.0, y, z); d = e.a
            label, q, idx = sc.trace(p, d, 0)
            bore[label] = bore.get(label, 0) + 1; nb += 1
    bore = {k: round(v*0.01, 2) for k, v in sorted(bore.items(), key=lambda kv: -kv[1])}
    mdot = fiji['radiation']['ship_exhaust_flow_kg_s']/4
    ve = thrust['WIDE']['ve_eff_Mm_s']*1e6; v_rel = ve + 0.016*299792458.0
    rho_exh = mdot/(math.pi*3.0**2*ve)
    dgr = V['grain_um']*1e-6; mg = 2500*math.pi/6*dgr**3; Ag = math.pi*dgr**2/4
    L = 40.0; t_cross = L/(0.016*299792458.0)
    dv = rho_exh*v_rel**2*Ag/mg*t_cross
    heat = 0.5*rho_exh*v_rel**3*Ag*t_cross
    exhaust = dict(exhaust_density_kg_m3=float('%.3g' % rho_exh), relative_speed_m_s=round(v_rel), grain_um=V['grain_um'],
                   grain_dv_m_s=float('%.3g' % dv), grain_dv_over_v=float('%.3g' % (dv/(0.016*299792458.0))),
                   heat_on_grain_J=float('%.3g' % heat), grain_vaporise_J=float('%.3g' % (mg*1.0e7)),
                   note='momentum drag is negligible; the heat may vaporise grains below about a millimetre, but vapour keeps its momentum: '
                        'zero credit (program rule), and the vapour still reaches the bore parts')
    region_rho = {'zodiacal 1 AU': 9.7e-20, 'Kuiper-belt peak 42 AU': 1.3e-20, 'interstellar': 8.2e-24}
    bore_area = dws['map']['engine_parts']['BORE']/4
    ingest = {k: dict(kg_s=float('%.2g' % (r*0.016*299792458.0*bore_area)), share_of_flow=float('%.2g' % (r*0.016*299792458.0*bore_area/mdot)))
              for k, r in region_rho.items()}

    # ---- cryostat: the cowl armour radiates onto the L4 cryostat ----
    cowl_T = thermal['C37K_WIDE']['cowl_T_K_trackF']
    l4_r = [9.9-0.6, 9.9+0.6]; a_l4 = ring_area(*l4_r)
    def to_jacket(Tc):
        eff = 1/(1/0.85 + 1/V['cryo_jacket_eps'] - 1)
        return eff*SIGMA*(Tc**4 - 300.0**4)*a_l4
    k_l4 = next(k for k in range(len(COWL_BINS)-1) if COWL_BINS[k+1] > l4_r[0])
    Tc = max(cowl_T[k_l4:k_l4+2])
    cryo = dict(l4_annulus_m2=round(a_l4, 1), cowl_T_behind_l4_K=Tc, to_jacket_W=round(to_jacket(Tc)),
                to_cold_mass_W=round(to_jacket(Tc)*V['mli_pass']), at_ceiling_to_jacket_W=round(to_jacket(V['ceiling_K'])),
                at_ceiling_to_cold_mass_W=round(to_jacket(V['ceiling_K'])*V['mli_pass']),
                note='per engine; the cowl armour forward face looks at the L4 cryostat across 0.16 m (NARROW) or 1.15 m (WIDE)')

    # ---- relay: Stern Brow re-emission onto the HOT blades (forward face share times its view of the blades) ----
    F_sb = dws['radiator']['segment_view_to_hot_blades']
    relay = {k: dict(absorbed_W=v['stern_total_W_trackF'], onto_hot_blades_W=round(0.5*v['stern_total_W_trackF']*F_sb),
                     share_of_allowance=float('%.3g' % (v['stern_total_W_trackF']/(4e-5*fusion_TW*1e12))))
             for k, v in thermal.items()}
    relay['note'] = ('the Stern Brow re-radiates what it absorbs from both faces; its forward face sees the HOT blades with F %.3f (DUST-5). '
                     'R3 (FDA-5) keeps the blades out of each crown\'s direct view; the Stern Brow relays part of that light back. '
                     'share_of_allowance: absorbed power against the 4e-5 machinery deposition allowance of the whole ship') % F_sb
    # ---- cowl inner radius alternative: r_in 5.0 m, the r 4.35-5.0 band moved to the Crown-face facing ----
    r5 = 5.0
    cowl_alt = {}
    for pose in ('NARROW', 'WIDE'):
        l4x = dpa2['poses'][pose]['engines'][0]['l4_centre'][0]; r0 = dpa2['assumptions']['plume_r0_m']['value']
        th5 = math.degrees(math.atan2(r5 - r0, l4x - cowl['x']))
        cowl_alt[pose] = dict(edge_angle_deg=round(th5, 1), margin_deg=round(th5 - dpa2['poses'][pose]['theta_deg'], 1))
    band = ring_area(cowl['r_in'], r5)
    cowl_alt.update(r_in_m=r5, band_m2_per_engine=round(band, 1), moved_mass_t=round(4*band*V['cowl_kg_m2']/1000, 2),
                    hottest_T_K_trackF=thermal['C37K_WIDE']['cowl_T_K_trackF'][1],
                    note='the band leaves the cowl and joins the Crown-face facing (x -191.3), which the crown body hides from the column; '
                         'same areal mass, 8.5 m deeper behind the exit plane; the facing grows from r 4.35 to 5.0 m')

    # ---- bore residual apportioned to the first parts met; optional injector-ring guard ----
    bore_res = dws['residual']['ref_NOMINAL']['bores']
    core_parts = {k: v for k, v in bore.items() if k in ('lattice_end_plug', 'injector_ring')}
    tot = sum(core_parts.values())
    bore_split = {k: round(bore_res*v/tot, 2) for k, v in core_parts.items()}
    guard = dict(area_m2_per_engine=bore.get('injector_ring', 0.0), mass_t=round(4*bore.get('injector_ring', 0.0)*V['cowl_kg_m2']/1000, 2),
                 residual_removed=bore_split.get('injector_ring'), column_share=view['C37K_WIDE']['column']['shares'].get('injector_ring', 0.0),
                 column_W_per_engine_trackF=round(view['C37K_WIDE']['column']['shares'].get('injector_ring', 0.0)*P['column_trackF_W']),
                 note='an inward extension of the Crown-face facing over the injector ring (r 1.95-2.64 m) with twelve injector ports; '
                      'it takes the column light the ring takes now, and the exhaust contact at the throat is OPEN')

    # ---- supports, growth, sensors ----
    supp = dws['geometry']['supports']['C37K']['mass_t']['total']
    scale = (V['csic_rho']/V['csic_E'])/(1600.0/120e9)
    T_frame = max(thermal['C37K_WIDE']['stern_T_K_trackF'])
    dT = T_frame - 200.0
    growth = dict(frame_T_K=T_frame, frame_dT_K=round(dT),
                  rim_growth_csic_m=round(37.6*V['csic_cte']*dT, 3), rim_growth_cc_m=round(37.6*V['cc_cte']*dT, 3),
                  port_centre_shift_m=round(24.64*V['csic_cte']*dT, 3), port_margin_m=0.5,
                  note='C/SiC frame against C/C segments: slotted or sliding joints take the difference; the engines (on the Crown) do not grow '
                       'with the frame, so the port centres move against the engines by the shift')
    perim = sum(seg['perimeter_m'] for seg in dws['geometry']['segments'])
    edge_t = perim*dws['params']['edge_frame_kg_m']['value']/1000
    supports = dict(cfrp_t=supp, stern_edge_frames_t=round(edge_t, 2), edge_frames_csic_t=round(edge_t*V['csic_rho']/1600.0, 2), cfrp_limit_K=V['cfrp_limit_K'], frame_T_K=T_frame, csic_t=round(supp*scale, 2),
                    mass_scale=round(scale, 2), verdict='CFRP is not tenable at the frame temperature; a C/SiC (or C/C) frame screens '
                    'at about %.2f t more on the same stiffness rule, edge frames %.2f t more on density' % (supp*scale-supp, edge_t*(V['csic_rho']/1600.0-1)))
    sensors = dict(pvdf_melt_K=V['pvdf_melt_K'], stern_T_K=[min(thermal['C37K_WIDE']['stern_T_K_trackF']), T_frame],
                   cowl_T_K=[min(cowl_T), max(cowl_T)],
                   verdict='PVDF film tiles cannot sit on the stern faces; use refractory impact sensors (acoustic emission on the cool '
                           'side of the edge frames, impact-plasma grids) or move the stern tiles behind the segments')
    def cool_s(m_kg_m2, T0, T1):
        return m_kg_m2*V['cc_cp']/(2*SIGMA)/3*(1/T1**3 - 1/T0**3)
    service = dict(stern_cool_s=round(cool_s(V['bumper_kg_m2'], max(thermal['C37K_WIDE']['stern_T_K_trackF']), 600.0)),
                   cowl_cool_s=round(cool_s(V['cowl_kg_m2'], cowl_alt['hottest_T_K_trackF'], 600.0)),
                   note='radiative cool-down to 600 K after cut-off, both faces to cold sky, once the HOT blades no longer load the Stern '
                        'Shield; drones and EVA approach after that')
    eye = eye_states(json.loads(STATES.read_text()))
    out = dict(study='lab/studies/dust-protection-engine-thermal (DUST-7, issue #78, program #61)', contract='WF_DUST7_ENGINE_THERMAL',
               status='STUDY; nothing promoted; zero protection credit for plume, curtain, fields; every flux a bounded screen',
               model_base=dict(dws=PINS['dws'], dpa2=PINS['dpa2'], fiji_crown=json.loads(FIJI.read_text()).get('inputs_hash'),
                               fda5=fda5.get('inputs_hash')),
               params={k: dict(value=v[0], cls=v[1], note=v[2]) for k, v in PARAMS.items()},
               power=P, view=view, thermal=thermal, plume_allowance=allow, halo=halo,
               bore=dict(first_hit_m2=bore, residual_split=bore_split, injector_guard=guard, exhaust=exhaust, ingestion=ingest, bore_area_m2_per_engine=round(bore_area, 2)),
               eye_states=eye, cryostat=cryo, service=service, relay=relay, cowl_alt=cowl_alt, supports=supports, growth=growth, sensors=sensors)
    out['rays'] = dict(column=V['n_column'], rim=V['n_rim'], plume=V['n_plume'], mode='quick' if '--quick' in sys.argv else 'full')
    out['inputs_hash'] = digest([DWS, DPA2, FDA5, FIJI, Path(__file__), ROOT / 'src/wayfarer/fiji_crown.py'])
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'det.json').write_text(json.dumps(out, indent=1))
    print('WF_DONE', out['inputs_hash'])


if __name__ == '__main__':
    main()
