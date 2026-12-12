"""DUST-5 (issue #66, program #61): the whole-ship dust protection candidate of G.U. WAYFARER 001. Standard library only. Variant, not canon.

    python3 lab/variants/whole-ship-dust-protection/variant.py      writes results/dws.json and results/states.json (about 20 s)

DUST-4 (#65) chose a passive-first layered architecture and sized the passive stern (D5) as a uniform annulus 6.6 m aft of the hull plus
26 mm of armour over the whole engine fronts, about 100 t. The author's 2026-12-12 direction keeps that architecture and asks this piece to
optimise the passive stern: component-shaped replaceable segments instead of an obligatory uniform ring, reuse of the thrust structure,
complete installed mass (supports and engine armour included), coverage and maintenance access compared, radiator view, exhaust clearance,
service passages and interlocks kept, fixed segments unless a deployable option earns its place, and a stern that reads as the Brow's
counterpart. It also asks whether the 0.1 exposure criterion is per region or combined.

What this script does (inputs pinned; it stops if a pin moves):

1. Reads the built ship's stern map (`results/stern_map.json`, survey.py): for every 0.4 m cell of the r 45 m disc, the first part a
   grain meets engine first, and where. That map decides what each stern segment protects and at what stand-off.
2. Lays out the candidate geometry: the Stern Brow (a segmented bumper disc with four engine ports and a Lance port, on the #57 thrust
   girder), the engine cowl armour rings and the Crown aft-face armour, and the Strike Net tiles. Pure geometry; make_review.py draws it.
3. Sizes the passive layers on the DPA-4 reference leg with the dust-impacts rules (DUST-4's own segments and functions, imported, not
   copied): the bumper that keeps the disc at its budget when every shadowed part acts as its own rear wall, the cowl armour, and what
   cannot be covered (the four exhaust bores). Per region and combined.
4. Sizes the supports (screening: CFRP spokes and hoops for stiffness and braking load), compares four installed options (uniform
   annulus U, component-shaped to the Brow radius C45, to the blade radius with a Brow skirt C37K, deployable D) for mass, coverage and access, and estimates the radiator view the
   Stern Brow takes from the HOT blades and its own temperature (Monte Carlo view factors).
5. Writes the state track (`results/states.json`): what every layer does in each DPA-4 replay state, read from the DPA-4 rows and the
   DUST-4 state matrix (no new simulation), with the incoming-material direction, the uncovered zones and their counts, and the fiction
   overlay kept apart from the modelled mechanisms.

Classes: MODEL (read from the built ship or a pinned result), ESTIMATE (dust-impacts rules, extrapolated 40-480 times above any test:
ranking, not capability), CANDIDATE (a choice of this variant), PROTOTYPE (an unsourced physical choice), FICTIONAL (zero credit), OPEN.
"""
import hashlib
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'lab' / 'studies' / 'dust-protection-system'))
import architecture as A  # noqa: E402  (DUST-4: segments(), R = DPA-4 replay, P = dust-impacts rules)

P, R = A.P, A.R
MAP = HERE / 'results' / 'stern_map.json'
ARCH = ROOT / 'lab/studies/dust-protection-system/results/architecture.json'
DPA1 = ROOT / 'lab/studies/directional-protection/results/dpa1.json'
DPA2 = ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json'
DPA3 = ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json'
DPA4 = ROOT / 'lab/studies/mission-replay/results/dpa4.json'
HCB = ROOT / 'lab/variants/habitat-crown-bracing/results/hcb.json'
CLOSURE = ROOT / 'lab/variants/brow-eye-closure/results/closure.json'
PINS = dict(architecture='bff1fb3d27319da6', dpa1='1fff304ea7bbaf74', dpa2='1d355552535d58b4', dpa3='de25c79a27ecd07e',
            dpa4='d9f05f0d9d3053e4', hcb='4b7f181340080b31', closure='acf6d7262a930491')
CASES = ('LOW', 'NOMINAL', 'HIGH')
G0 = 9.80665
SIGMA = 5.670374e-8

# ---------- candidate and prototype choices (each named, each with its reason) --------------------------------------------------------
PARAMS = dict(
    stern_x=(-186.0, 'CANDIDATE', 'Stern Brow plane: 6.76 m aft of the aftmost Crown part it shadows (hub aft face, x -179.24, MODEL), '
                                  'so the nearest shadowed part keeps the DUST-4 NOMINAL stand-off (6.59 m); aft of the stowed Lance tip '
                                  '(-186.74 sits in the Lance port) and 13 m forward of the engine exit plane'),
    port_margin=(0.5, 'PROTOTYPE', 'engine port radius = engine envelope (11.44 m, MODEL) plus this: the engine leaves aft through it'),
    lance_port_r=(1.0, 'PROTOTYPE', 'central port for the stern Lance (stage 1 radius 0.70 m, DPA-3) and its free lane (0.82 m)'),
    rim_r=(45.0, 'MODEL', 'Brow radius: the silhouette the stern protection must cover engine first'),
    blade_r=(37.0, 'MODEL', 'radiator blade outer radius: inside it the disc shadows the V-groove bulkhead, outside it the Brow aft face'),
    bands=([1.0, 6.5, 12.6, 18.6, 24.6, 30.8, 37.6], 'CANDIDATE', 'Stern Brow ring boundaries (m): hub frame ring at 6.5, outer hoop 0.6 m '
                                                               'past the blade radius (the bulkhead edge at r 37 is shadowed with margin)'),
    rim_bands=([37.6, 41.0, 45.0], 'CANDIDATE', 'option C45 only: the stern rim rings out to the Brow radius'),
    skirt_bands=([37.0, 41.0, 45.0], 'CANDIDATE', 'Brow skirt rings (m): 0.6 m overlap with the Stern Brow edge; the inner edge keeps 1 m '
                                                 'from the arch collars and tanks at x 155 (BVH, results/clearances.json)'),
    lip_r=(12.44, 'CANDIDATE', 'cowl lip: a bumper-grade ring on each cowl armour edge from the engine envelope (11.44 m) to this radius, '
                               'closing the port margin (the engine axes converge 0.45 m between the cowl and the Stern Brow planes)'),
    skirt_x=(155.0, 'CANDIDATE', 'Brow skirt plane: 16.4 m aft of the Brow rim aft face (x 171.39) and 6.9 m aft of the turret swing '
                                 '(head window at x 161.9 in DEPLOYING, DPA-3): the stowed turrets sit in its shadow'),
    skirt_struts=(24, 'CANDIDATE', 'struts from the Brow rim girder aft face to the skirt, between the turret pylons'),
    seg_arc_m=(6.5, 'PROTOTYPE', 'largest segment arc: a segment is one EVA-drone or crawler lift (B4), most 15-35 m2'),
    cowl_x=(-199.85, 'CANDIDATE', 'engine cowl armour plane: 0.16 m aft of the L4 aft face in NARROW (-199.69, DPA-2), inside the '
                                  '390 m envelope (-200.0); the L4 carriage only moves forward (WIDE), so the fixed ring never fouls it'),
    cowl_gap=(0.3, 'PROTOTYPE', 'clearance between the cowl inner edge and the WIDE plume display envelope at the cowl plane'),
    wall_F_foil=(0.1, 'PROTOTYPE', 'the V-groove bulkhead sheets are thin specular foils: allowed cloud fluence taken as 0.1 of the '
                                   'NOMINAL 5 kg/m2 wall (1e3 J/m2)'),
    crown_tube_wall_kg_m2=(17.7, 'MODEL', 'thinnest #57 Crown member wall: Ti-6Al-4V at t_min 4 mm (hcb.json params), above the '
                                          'NOMINAL 5 kg/m2 wall, so Crown members act as their own rear wall'),
    support_f_req_hz=(0.5, 'PROTOTYPE', 'first out-of-plane mode of every support member: far above the attitude loop and the 300 s flip'),
    support_E=(120e9, 'PROTOTYPE', 'quasi-isotropic CFRP tube modulus (Pa)'),
    support_rho=(1600.0, 'PROTOTYPE', 'CFRP density (kg/m3)'),
    support_sigma=(500e6, 'PROTOTYPE', 'CFRP allowable (Pa); FS 1.4 and DLF 1.25 as #57'),
    support_t_min=(0.0015, 'PROTOTYPE', 'minimum tube wall (m)'),
    spokes=(4, 'CANDIDATE', 'main radial spokes at az 0/90/180/270: the only lanes between the four engine ports'),
    edge_frame_kg_m=(0.45, 'PROTOTYPE', 'segment edge frame (CFRP channel, fasteners, handling points) per metre of segment perimeter'),
    hub_posts=(8, 'CANDIDATE', 'posts from the Crown hub aft face (r 4.5 m, x -179.24; its annulus spans r 3.4-5.6 m) to the hub frame ring '
                              '(r 6.5 m, x -185.65): a first route from the #57 aft ring crossed the cluster fuel and power runs (BVH)'),
    hub_post_r=(4.5, 'CANDIDATE', 'radius of the post feet on the Crown hub aft face'),
    tile_kg=(0.6, 'ESTIMATE', 'Strike Net tile with harness (PVDF film and impact-plasma grid on a 0.5 m plate; New Horizons SDC class)'),
    tile_w=(0.15, 'ESTIMATE', 'Strike Net average power per tile with its share of the battery-backed logger'),
    hinge_kg=(6.0, 'PROTOTYPE', 'deployable option: hinge, latch, spring and actuator per segment'),
    radiator_rays=(40000, 'CANDIDATE', 'Monte Carlo rays per view-factor estimate (seeded)'),
)
PV = {k: v[0] for k, v in PARAMS.items()}
X_HUB_AFT = -179.24          # aftmost NEAR part on the map (CL_STRUCTURE hub aft face), checked in build()
CREDIT_NOTE = 'ESTIMATE on the dust-impacts rules: a ranking on extrapolated rules, not a demonstrated protection or capability'


def _h(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def _r(x, n=4):
    if isinstance(x, float):
        return float(f'{x:.{n}g}') if x else 0.0
    if isinstance(x, dict):
        return {k: _r(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_r(v, n) for v in x]
    return x


def load(path, key='inputs_hash', pin=None):
    d = json.loads(Path(path).read_text())
    if pin and d.get(key) != pin:
        raise SystemExit(f'{path}: {key} {d.get(key)} != pinned {pin}; re-read the source before quoting it')
    return d


# ---------- geometry --------------------------------------------------------------------------------------------------------------
def engine_axes(d1):
    return [dict(engine=e['engine'], exit=e['exit'], axis=e['axis'], az=e['azimuth_deg']) for e in d1['ship']['engines']]


def axis_at(e, x):
    t = (x - e['exit'][0]) / e['axis'][0]
    return e['exit'][1] + e['axis'][1] * t, e['exit'][2] + e['axis'][2] * t


def r_engine(engines, y, z, x):
    """Distance of (y, z) from the nearest engine axis at station x, and that engine."""
    best = (1e9, None)
    for e in engines:
        cy, cz = axis_at(e, x)
        d = math.hypot(y - cy, z - cz)
        if d < best[0]:
            best = (d, e['engine'])
    return best


def segments_layout(engines, env_r, bands=None, x=None, family=None):
    """The Stern Brow segments in its plane: rings from PV['bands'], each ring cut into arcs no longer than seg_arc_m; a segment is the set
    of fine polar cells of its arc that lie outside the engine ports and the Lance port. Returns segments with cells (r0, r1, a0, a1 in
    degrees), area, perimeter estimate, centroid and family (HUB inside 12.6 m, WEB to the blade radius, RIM outside it)."""
    x = PV['stern_x'] if x is None else x; port = env_r + PV['port_margin']
    bands = bands or PV['bands']; segs = []
    use_ports = family != 'SKIRT'
    for i in range(len(bands) - 1):
        r0, r1 = bands[i], bands[i + 1]
        rm = 0.5 * (r0 + r1)
        n = max(4, 4 * math.ceil(2 * math.pi * rm / PV['seg_arc_m'] / 4))
        fam = family or ('HUB' if r1 <= 12.6 + 1e-6 else ('WEB' if r1 <= PV['bands'][-1] + 1e-6 else 'RIM'))
        nr = max(2, int(round((r1 - r0) / 0.25)))
        for k in range(n):
            a0, a1 = 360.0 * k / n, 360.0 * (k + 1) / n
            na = max(2, int(round(math.radians(a1 - a0) * rm / 0.25)))
            cells, area = [], 0.0
            for ir in range(nr):
                ra, rb = r0 + (r1 - r0) * ir / nr, r0 + (r1 - r0) * (ir + 1) / nr
                for ia in range(na):
                    aa, ab = a0 + (a1 - a0) * ia / na, a0 + (a1 - a0) * (ia + 1) / na
                    rc, ac = 0.5 * (ra + rb), math.radians(0.5 * (aa + ab))
                    y, z = rc * math.cos(ac), rc * math.sin(ac)
                    if use_ports and (rc < PV['lance_port_r'] or r_engine(engines, y, z, x)[0] < port):
                        continue
                    cells.append((ra, rb, aa, ab))
                    area += 0.5 * (rb * rb - ra * ra) * math.radians(ab - aa)
            if area < 1.0:
                continue
            # perimeter: cell edges not shared with another kept cell of this segment
            keep = {(ir, ia) for ir in range(nr) for ia in range(na)
                    if not use_ports or (r0 + (r1 - r0) * (ir + 0.5) / nr) >= PV['lance_port_r'] and r_engine(
                        engines, (r0 + (r1 - r0) * (ir + 0.5) / nr) * math.cos(math.radians(a0 + (a1 - a0) * (ia + 0.5) / na)),
                        (r0 + (r1 - r0) * (ir + 0.5) / nr) * math.sin(math.radians(a0 + (a1 - a0) * (ia + 0.5) / na)), x)[0] >= port}
            per = 0.0
            for ir, ia in keep:
                ra, rb = r0 + (r1 - r0) * ir / nr, r0 + (r1 - r0) * (ir + 1) / nr
                da = math.radians(a1 - a0) / na
                for nb, L in (((ir - 1, ia), ra * da), ((ir + 1, ia), rb * da), ((ir, ia - 1), rb - ra), ((ir, ia + 1), rb - ra)):
                    if nb not in keep:
                        per += L
            ac = math.radians(0.5 * (a0 + a1))
            segs.append(dict(id=f'{"SK" if fam == "SKIRT" else "SB"}_{fam}_{i}_{k:02d}', family=fam, ring=i, r=[r0, r1], az=[a0, a1], n_cells=len(cells),
                             area_m2=area, perimeter_m=per, centroid=[x, rm * math.cos(ac), rm * math.sin(ac)], cells=cells))
    return segs


def in_segments(segs, y, z):
    r = math.hypot(y, z); a = math.degrees(math.atan2(z, y)) % 360.0
    for s in segs:
        if s['r'][0] <= r < s['r'][1] and s['az'][0] <= a < s['az'][1]:
            for (ra, rb, aa, ab) in s['cells']:
                if ra <= r < rb and aa <= a < ab:
                    return s['id']
            return None
    return None


# ---------- the stern map: what each zone protects -------------------------------------------------------------------------------------
def zone_of(name, x):
    if name is None:
        return 'NONE'
    if name.startswith('DFC_'):
        return 'ENGINE'
    if x < -100:
        return 'CROWN'          # Crown and cluster frame, #57 girder, HGA, blade aft edges, Lance root
    if name.startswith(('Radiator_Bulkhead', 'Forward_Leading', 'Coolant_Chase', 'Blade_Datum', 'Hull_Aft')):
        return 'BULKHEAD'       # the V-groove bulkhead and the hot blade's forward edge, 170-250 m forward
    if x > 100:
        return 'BROW_AFT'       # the Brow aft face, Crown rim and housings (and the stowed turrets' cradles)
    return 'OTHER'


def classify(smap, engines, env_r, segs, cowl_in, skirt=()):
    A2 = smap['grid_m'] ** 2
    x = PV['stern_x']
    cells = []
    for y, z, name, xh in smap['rows']:
        zone = zone_of(name, xh)
        re_, eng = r_engine(engines, y, z, -199.0)
        if re_ <= env_r:
            where = 'COWL' if re_ >= cowl_in else ('CROWN_FACE' if name and name.startswith('DFC_SHIELDING') else 'BORE')
            cells.append(dict(y=y, z=z, zone=zone, name=name, x=xh, layer='L03', part=where, engine=eng, r_e=re_))
            continue
        seg = in_segments(segs, y, z)
        S = (xh - x) if xh is not None else None
        if not seg and re_ <= PV['lip_r']:                 # the cowl lip (bumper grade, at the cowl plane) closes the port margin
            seg = f'LIP_{eng}'
            S = (xh - PV['cowl_x']) if xh is not None else None
        if not seg and skirt:
            seg = in_segments(skirt, y, z)
            S = (xh - PV['skirt_x']) if xh is not None else None
            if seg and S is not None and S <= 0:          # the part is aft of the skirt: the skirt does not shadow it
                seg = None
        wall = 'FOIL' if zone == 'BULKHEAD' else 'STANDARD'
        cells.append(dict(y=y, z=z, zone=zone, name=name, x=xh, layer='L02' if seg else 'NONE', part=seg or 'UNCOVERED',
                          standoff=S, wall=wall))
    return cells, A2


def item(area):
    return dict(name='cell group', area_m2=area, leads='ENGINE_FIRST', theta_max_deg={}, broadside=False)


def wall_energy(S, wall, case):
    """Largest grain energy whose bumper cloud the rear wall survives at stand-off S (dust-impacts rule; foil at a fraction)."""
    f = PV['wall_F_foil'] if wall == 'FOIL' else 1.0
    return P.bumper_defeat_energy(S, case) * f


def disc_groups(cells, A2):
    g = {}
    for c in cells:
        if c['layer'] != 'L02' or c['standoff'] is None:      # a ray that meets nothing (the r 45 m edge) needs no protection
            continue
        S = c['standoff']
        Sb = round(math.exp(math.floor(math.log(S) / math.log(1.05)) * math.log(1.05)), 3)   # 5 % bins, lower edge (conservative)
        g[(c['wall'], Sb)] = g.get((c['wall'], Sb), 0.0) + A2
    return g


def disc_events(groups, segs_t, E_b, case):
    tot = 0.0
    for (wall, S), a in groups.items():
        tot += P.events(item(a), segs_t, min(E_b, wall_energy(S, wall, case)), case)
    return tot


def bumper_for(groups, segs_t, target, case):
    """Smallest bumper (by the largest grain it fully disrupts) that keeps the disc at the target; None if the walls cannot."""
    floor = disc_events(groups, segs_t, 1e30, case)
    if floor > target:
        return dict(E_J=None, kg_m2=None, events=floor, wall_limited=True)
    lo, hi = 1.0, 1e14
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if disc_events(groups, segs_t, mid, case) > target else (lo, mid)
    _, d = P.design_grain(hi)
    return dict(E_J=hi, grain_um=d * 1e6, kg_m2=P.T_OVER_D[case] * d * P.RHO_BUMPER, events=disc_events(groups, segs_t, hi, case),
                wall_limited=False)


def engine_groups(cells, A2):
    g = {}
    for c in cells:
        if c['layer'] == 'L03':
            g[c['part']] = g.get(c['part'], 0.0) + A2
    return g


def armour_for(area, segs_t, target, case):
    return P.armour_thickness(item(area), segs_t, case, target=target)


def bore_events(area, segs_t, case):
    return P.events(item(area), segs_t, P.perforation_energy(0.005, P.K_CRATER[case]), case)


# ---------- supports (screening) ---------------------------------------------------------------------------------------------------
def tube_for(L, mu_extra, a, fixed_fixed=False):
    """Lightest CFRP tube (radius from a short list, wall >= t_min) whose first out-of-plane mode reaches f_req and whose root stress under
    a*DLF stays within the allowable with FS 1.4. Cantilever unless fixed_fixed. mu_extra: non-structural mass per metre it carries."""
    E, rho, sig = PV['support_E'], PV['support_rho'], PV['support_sigma'] / 1.4
    lam = 22.37 if fixed_fixed else 3.516
    best = None
    for Rt in (0.08, 0.12, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5):
        t = PV['support_t_min']
        while t < Rt * 0.5:
            Aa = 2 * math.pi * Rt * t; I = math.pi * Rt ** 3 * t; mu = rho * Aa + mu_extra
            f = lam / (2 * math.pi) * math.sqrt(E * I / (mu * L ** 4))
            M = a * 1.25 * mu * L * L / (12.0 if fixed_fixed else 2.0)
            s = M * Rt / I
            if f >= PV['support_f_req_hz'] and s <= sig:
                m = rho * Aa * L
                if best is None or m < best['mass_kg']:
                    best = dict(R_m=Rt, t_m=t, mass_kg=m, f_hz=f, stress_MPa=s / 1e6, L_m=L)
                break
            t *= 1.08
    return best


def supports(option, bands_all, panel_kg_m2, a, rim_r):
    """Spoke-and-hoop frame of a stern disc (C, U, D): spokes from the hub ring (r 6.5) to the rim at the four free azimuths, hoops on the
    band boundaries spanning between spokes, posts to the Crown hub aft face. Panels hang between hoops; each hoop carries half of each
    neighbouring band's panels."""
    bands = [b for b in bands_all if 6.5 <= b <= rim_r + 1e-6]
    n = PV['spokes']
    hoops = []
    for i, rb in enumerate(bands[1:], 1):
        inner = bands[i - 1]; outer = bands[i + 1] if i + 1 < len(bands) else rb
        w = 0.5 * (rb - inner) + 0.5 * (outer - rb)
        span = 2 * math.pi * rb / n
        hoops.append(dict(r=rb, span_m=span, panel_line_kg_m=panel_kg_m2 * w, tube=tube_for(span, panel_kg_m2 * w, a, fixed_fixed=True)))
    # spoke: cantilever from r 6.5 to the rim; each spoke takes one span of every hoop (tube and the panels it carries), spread along it
    L = rim_r - 6.5
    mu_sp = sum(h['tube']['mass_kg'] + h['panel_line_kg_m'] * h['span_m'] for h in hoops) / L
    spoke = tube_for(L, mu_sp, a)
    ring = tube_for(2 * math.pi * 6.5 / PV['hub_posts'], 0.0, a, fixed_fixed=True)
    L_post = math.hypot(X_HUB_AFT - (PV['stern_x'] + 0.35), 6.5 - PV['hub_post_r'])
    post = tube_for(L_post, 0.0, a)                   # posts: stiffness sizing; their axial load is small
    hub_ring_kg = ring['mass_kg'] * PV['hub_posts']
    posts_kg = post['mass_kg'] * PV['hub_posts']
    hoops_kg = sum(h['tube']['mass_kg'] * n for h in hoops)
    return dict(option=option, spokes=dict(n=n, **spoke), hoops=hoops, hub_ring=ring, posts=dict(n=PV['hub_posts'], **post),
                mass_t=dict(spokes=spoke['mass_kg'] * n / 1e3, hoops=hoops_kg / 1e3, hub_ring=hub_ring_kg / 1e3, posts=posts_kg / 1e3,
                            total=(spoke['mass_kg'] * n + hoops_kg + hub_ring_kg + posts_kg) / 1e3))


# ---------- radiator view and segment temperature (Monte Carlo, seeded) --------------------------------------------------------------
def _cos_dir(rng, n):
    """Cosine-weighted direction about the unit normal n."""
    u, v = rng.random(), rng.random()
    r, th = math.sqrt(u), 2 * math.pi * v
    a = (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0.0, 0.0)
    t1 = (n[1] * a[2] - n[2] * a[1], n[2] * a[0] - n[0] * a[2], n[0] * a[1] - n[1] * a[0])
    L = math.sqrt(sum(c * c for c in t1)); t1 = tuple(c / L for c in t1)
    t2 = (n[1] * t1[2] - n[2] * t1[1], n[2] * t1[0] - n[0] * t1[2], n[0] * t1[1] - n[1] * t1[0])
    w = math.sqrt(max(0.0, 1 - u))
    return tuple(r * math.cos(th) * t1[i] + r * math.sin(th) * t2[i] + w * n[i] for i in range(3))


def disc_hit(p, d, x_plane, r_out, engines, port, r_lance):
    if abs(d[0]) < 1e-12:
        return False
    t = (x_plane - p[0]) / d[0]
    if t <= 0:
        return False
    y, z = p[1] + t * d[1], p[2] + t * d[2]
    r = math.hypot(y, z)
    if r > r_out or r < r_lance:
        return False
    return r_engine(engines, y, z, x_plane)[0] >= port


def radiator_view(engines, env_r, x_plane, r_out, blade, n_rays, seed=7, r_in=None):
    """Share of the HOT blades' view (both faces, cosine-weighted) that lands on a stern disc at x_plane, ignoring other blockers."""
    rng = random.Random(seed); hit = 0
    port = env_r + PV['port_margin']
    for i in range(n_rays):
        az = math.radians(blade['azimuths_deg'][i % 3])
        x = blade['hot_aft_x'] + rng.random() * (blade['hot_fwd_x'] - blade['hot_aft_x'])
        r = blade['r_root'] + rng.random() * (blade['r_outer'] - blade['r_root'])
        p = (x, r * math.cos(az), r * math.sin(az))
        s = 1 if rng.random() < 0.5 else -1
        n = (0.0, -s * math.sin(az), s * math.cos(az))
        if disc_hit(p, _cos_dir(rng, n), x_plane, r_out, engines, port if r_in is None else 0.0, PV['lance_port_r'] if r_in is None else r_in):
            hit += 1
    return hit / n_rays


def disc_sees_blades(x_plane, r_out, blade, n_rays, seed=11):
    """View factor from the forward face of a stern disc segment (r 6.5-37 m band between ports) to the three HOT blades."""
    rng = random.Random(seed); hit = 0
    for i in range(n_rays):
        r = math.sqrt(6.5 ** 2 + rng.random() * (37.0 ** 2 - 6.5 ** 2)); a = rng.random() * 2 * math.pi
        p = (x_plane, r * math.cos(a), r * math.sin(a))
        d = _cos_dir(rng, (1.0, 0.0, 0.0))
        for azd in blade['azimuths_deg']:
            az = math.radians(azd); nrm = (-math.sin(az), math.cos(az))          # blade plane through the axis
            den = d[1] * nrm[0] + d[2] * nrm[1]
            if abs(den) < 1e-12:
                continue
            t = -(p[1] * nrm[0] + p[2] * nrm[1]) / den
            if t <= 0:
                continue
            q = (p[0] + t * d[0], p[1] + t * d[1], p[2] + t * d[2])
            rq = q[1] * math.cos(az) + q[2] * math.sin(az)
            if blade['hot_aft_x'] <= q[0] <= blade['hot_fwd_x'] and blade['r_root'] <= rq <= blade['r_outer']:
                hit += 1
                break
    return hit / n_rays


# ---------- the state track (read from DPA-4 and the DUST-4 matrix; no new simulation) ------------------------------------------------
STATE_PICKS = [   # (state id, DPA-4 scenario, phase name, DUST-4 matrix column, caption)
    ('STOWED', 'ref', 'DEPARTURE', 'STOWED', 'Docked or at rest: every mechanism stowed and latched; the passive layers simply sit there.'),
    ('ACCELERATION', 'ref', 'ACCELERATION', 'ACCELERATION', 'Bow first under thrust: the dust comes at the Brow; the Stern Brow trails in the dark.'),
    ('COAST', 'ref', 'COAST', 'COAST', 'Coast at 0.016 c: engines off, the Brow still leads; turrets stowed in its shadow.'),
    ('SURVEY', 'ref', 'SURVEY', 'COAST_SURVEY', 'Coast survey: one turret swings past the rim and opens its lid for a budgeted look ahead.'),
    ('FLIP', 'ref', 'FLIP', 'FLIP', 'Flip, engines off: the ship turns end over end; for 300 s the whole side leads.'),
    ('BRAKING', 'ref', 'BRAKING', 'BRAKING', 'Braking, engine first: the Stern Brow, cowl armour and Crown face lead into the dust.'),
    ('ENGINE_OUT', 'engine_out', 'ENGINE-OUT', 'ENGINE_OUT', 'Engine out: the diagonal pair burns, the safed pair stays latched; the passive stern is unchanged.'),
    ('POWER_LOSS', 'power_loss', 'FAULT', 'FAULT_POWER_LOSS', 'Power loss: fields decay, turrets and Lance go to their own safe states; every passive segment keeps working, Strike Net logs on battery.'),
]
ROW_KEYS = ('t', 'phase', 'mode', 'attitude', 'body_deg', 'v', 'l4_state', 'lance_state', 'field', 'fwd', 'p_N1', 'p_N2', 'p_N3', 'p_N4',
            'F1_s', 'F1_h', 'F1_p', 'F1_lid', 'F2_s', 'F2_h', 'F2_p', 'F2_lid', 'F3_s', 'F3_h', 'F3_p', 'F3_lid', 'F4_s', 'F4_h', 'F4_p',
            'F4_lid', 'haz')


def pick_row(sc, phase_name, enums):
    rows = sc['rows']; pidx = enums['phase'].index(phase_name)
    idx = [i for i, p in enumerate(rows['phase']) if p == pidx]
    i = idx[len(idx) // 2] if phase_name not in ('FLIP',) else idx[-1]
    return {k: rows[k][i] for k in ROW_KEYS if k in rows}


def decode(row, enums):
    out = dict(row)
    for k, e in (('phase', 'phase'), ('mode', 'mode'), ('attitude', 'attitude'), ('l4_state', 'l4_state'),
                 ('lance_state', 'lance_state'), ('field', 'field'), ('fwd', 'fwd')):
        out[k] = enums[e][row[k]]
    for j in range(1, 5):
        out[f'p_N{j}'] = enums['plume'][row[f'p_N{j}']]
        out[f'F{j}_s'] = enums['eye_state'][row[f'F{j}_s']]
        out[f'F{j}_lid'] = enums['lid'][row[f'F{j}_lid']]
    return out


def state_track(dpa4, arch, residual):
    enums = dpa4['enums']; sc = {s['id']: s for s in dpa4['scenarios']}
    order = arch['states']['order']; cells = arch['states']['cells']; mat = arch['states']['matrix']
    layers = {l['id']: l for l in arch['layers']}
    out = []
    for sid, scen, phase, col, cap in STATE_PICKS:
        row = decode(pick_row(sc[scen], phase, enums), enums)
        j = order.index(col)
        att = row['attitude']
        lead = {'BOW_FIRST': 'Brow', 'ENGINE_FIRST': 'Stern Brow, cowl armour, Crown face, engine bores', 'BROADSIDE': 'whole side'}[att]
        if sid == 'STOWED':
            lead = 'none (docking speeds)'
        incoming = {'BOW_FIRST': [-1.0, 0.0, 0.0], 'ENGINE_FIRST': [1.0, 0.0, 0.0], 'BROADSIDE': [0.0, -1.0, 0.0]}[att]
        if sid == 'STOWED':
            incoming = None
        unc = []
        if att == 'BOW_FIRST' and sid != 'STOWED':
            unc.append(dict(zone='GAP-BOW', where='Brow face beyond its 2 m stand-off', events_leg=residual['brow'], cls='ESTIMATE',
                            note='bow first over the whole reference leg; a plain stand-off would need 43 m (DUST-4)'))
        if att == 'ENGINE_FIRST':
            unc.append(dict(zone='ENGINE_BORES', where='the four exhaust bores (the jet path, cannot be covered)',
                            events_leg=residual['bores'], cls='ESTIMATE', note='bare 5 mm rule on the injector ring and lattice ends; '
                            'their real capability OPEN'))
            if residual['disc'] > 0:
                unc.append(dict(zone='STERN_BUDGET', where='Stern Brow and the parts behind it', events_leg=residual['disc'],
                                cls='ESTIMATE', note='the budget the disc is sized to, not a demonstrated value'))
        if att == 'BROADSIDE' or sid == 'FLIP':
            unc.append(dict(zone='FLIP_SIDE', where='radiator faces, hull side and shield edge', events_leg=residual['flip_side'],
                            cls='MODEL (DPA-4)', note='300 s assumed; 4.2 per hour if the flip hangs (DUST-4)'))
        fiction = []
        for lid in ('L05', 'L08', 'L10', 'L11', 'L14'):
            if mat[lid][j] == 'F':
                fiction.append(dict(layer=lid, name=layers[lid]['name'], credit=0))
        acts = [dict(layer=lid, name=layers[lid]['name'], cell=mat[lid][j], meaning=cells[mat[lid][j]])
                for lid in sorted(mat) if mat[lid][j] in ('A', 'P', 'S', 'T')]
        out.append(dict(id=sid, scenario=scen, dpa4_phase=phase, dust4_state=col, caption=cap, attitude=att, leads=lead,
                        incoming_body=incoming, mechanisms=dict(l4=row['l4_state'], plumes=[row[f'p_N{k}'] for k in range(1, 5)],
                                                                turrets=[dict(state=row[f'F{k}_s'], hinge_deg=row[f'F{k}_h'],
                                                                              polar_deg=row[f'F{k}_p'], lid=row[f'F{k}_lid'])
                                                                         for k in range(1, 5)],
                                                                lance=row['lance_state'], field=row['field'], forward_field=row['fwd']),
                        dpa4_row=dict(t_s=row['t'], v_m_s=row.get('v'), body_deg=row['body_deg'], hazard_rate=row['haz']),
                        layers=acts, fiction=fiction, uncovered=unc,
                        passive_unchanged=True))
    return out


# ---------- Strike Net (L06) tile layout -----------------------------------------------------------------------------------------------
def strike_net(d1, segs, engines, env_r):
    tiles = []
    br = d1['ship']['brow']
    for k in range(12):                                   # Brow disruptor face, two rings (bow first)
        for r in (22.0, 40.0):
            a = math.radians(15 + 30 * k)
            tiles.append(dict(id=f'SN_BROW_F_{len(tiles):03d}', face='Brow front (disruptor layer)', p=[br['face_x'] + 0.05, r * math.cos(a), r * math.sin(a)], n=[1, 0, 0]))
    for k in range(12):                                   # Brow rim, facing out (flip side, oblique grains)
        a = math.radians(30 * k)
        tiles.append(dict(id=f'SN_BROW_RIM_{k:02d}', face='Brow rim', p=[0.5 * (br['face_x'] + br['rim_aft_x']), 45.05 * math.cos(a), 45.05 * math.sin(a)],
                          n=[0, math.cos(a), math.sin(a)]))
    for s in segs:                                        # one tile on every Stern Brow segment (rate and location per segment)
        c = s['cells'][len(s['cells']) // 2]
        rc, ac = 0.5 * (c[0] + c[1]), math.radians(0.5 * (c[2] + c[3]))
        xs = s['centroid'][0] if 'centroid' in s else PV['stern_x']          # the skirt segments sit in their own plane (x 155)
        face = 'Brow skirt' if s['family'] == 'SKIRT' else f'Stern Brow {s["family"]}'
        tiles.append(dict(id=f'SN_{s["id"]}', face=face, p=[xs - 0.08, rc * math.cos(ac), rc * math.sin(ac)], n=[-1, 0, 0]))
    for e in engines:                                     # four per engine cowl
        cy, cz = axis_at(e, PV['cowl_x'])
        for k in range(4):
            a = math.radians(45 + 90 * k); r = 0.5 * (env_r + 6.0)
            tiles.append(dict(id=f'SN_COWL_{e["engine"]}_{k}', face='engine cowl', p=[PV['cowl_x'] - 0.06, cy + r * math.cos(a), cz + r * math.sin(a)], n=[-1, 0, 0]))
    return tiles


# ---------- build -----------------------------------------------------------------------------------------------------------------
def build(n_rays=None):
    n_rays = n_rays or PV['radiator_rays']
    arch = load(ARCH, pin=PINS['architecture'])
    d1 = load(DPA1, pin=PINS['dpa1'])
    d2 = load(DPA2, pin=PINS['dpa2'])
    d3 = load(DPA3, pin=PINS['dpa3'])
    d4 = load(DPA4, pin=PINS['dpa4'])
    hcb = load(HCB, pin=PINS['hcb'])
    clo = load(CLOSURE, pin=PINS['closure'])
    smap = json.loads(MAP.read_text())
    engines = engine_axes(d1)
    env_r = 11.44                                        # [fiji_crown] envelope_radius_m (MODEL, data/wayfarer_3d.toml)
    near = [r[3] for r in smap['rows'] if r[2] and zone_of(r[2], r[3]) == 'CROWN']
    if abs(min(near) - X_HUB_AFT) > 0.05:
        raise SystemExit(f'stern map aftmost Crown part {min(near)} != {X_HUB_AFT}: re-run survey.py and re-check stern_x')
    hot_fwd = min(r[3] for r in smap['rows'] if r[2] and r[2].startswith('Radiator_Bulkhead')) - 0.5

    # cowl inner edge: the WIDE plume display envelope at the cowl plane (DPA-2: r0 3.0 m at the L4 plane, 30 deg), plus the gap
    wide = d2['poses']['WIDE']; narrow = d2['poses']['NARROW']
    l4w = wide['engines'][0]['l4_centre'][0]; l4n = narrow['engines'][0]['l4_centre'][0]
    r0 = d2['assumptions']['plume_r0_m']['value']
    rp = max(r0 + (l4w - PV['cowl_x']) * math.tan(math.radians(wide['theta_deg'])),
             r0 + (l4n - PV['cowl_x']) * math.tan(math.radians(narrow['theta_deg'])))
    cowl_in = rp + PV['cowl_gap']

    segs_geo = segments_layout(engines, env_r)                                          # Stern Brow to the blade radius
    skirt_geo = segments_layout(engines, env_r, PV['skirt_bands'], PV['skirt_x'], 'SKIRT')  # Brow skirt, r 37-45 m
    rim_geo = segments_layout(engines, env_r, PV['rim_bands'], PV['stern_x'], 'RIM')        # option C45: stern rim instead of the skirt
    cells, A2 = classify(smap, engines, env_r, segs_geo, cowl_in, skirt_geo)
    cells45, _ = classify(smap, engines, env_r, segs_geo + rim_geo, cowl_in)

    s = R.ship(); sc = {x['id']: x for x in R.SCENARIOS}
    legs = {k: A.segments(s, sc[k]) for k in ('ref', 'inbound', 'short')}
    ref = legs['ref']
    groups = disc_groups(cells, A2)
    eg = engine_groups(cells, A2)
    disc_area = sum(groups.values())

    # coverage of the map by layer (recommended layout: Stern Brow + Brow skirt)
    cov = {}
    for c in cells:
        lay = ('L02 skirt' if c['part'].startswith('SK_') else 'L02 cowl lip' if c['part'].startswith('LIP_') else 'L02 Stern Brow') if c['layer'] == 'L02' else (
            c['part'] if c['layer'] == 'L03' else 'UNCOVERED')
        cov[(c['zone'], lay)] = cov.get((c['zone'], lay), 0.0) + A2
    coverage = [dict(zone=z, covered_by=l, area_m2=a) for (z, l), a in sorted(cov.items(), key=lambda kv: -kv[1])]
    uncovered_disc = sum(a for (z, l), a in cov.items() if l == 'UNCOVERED' and z != 'NONE')

    # ---- sizing: per region (DUST-4 reading) and combined ------------------------------------------------------------------------
    target = P.TARGET
    bore_ref = bore_events(eg.get('BORE', 0.0), ref, 'NOMINAL')
    armoured = eg['COWL'] + eg.get('CROWN_FACE', 0.0)
    sizing = {}
    for mode in ('PER_REGION', 'COMBINED_STERN'):
        if mode == 'COMBINED_STERN':
            # the stern (disc + armoured cowls and Crown faces) shares one 0.1; the bores are reported apart: nothing fits there
            best = None
            for share in (0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
                td, ta = target * share, target * (1 - share)
                b = bumper_for(groups, ref, td, 'NOMINAL'); arm = armour_for(armoured, ref, ta, 'NOMINAL')
                if b['kg_m2'] is None or arm.get('mass_t') is None:
                    continue
                m = b['kg_m2'] * disc_area / 1e3 + arm['mass_t']
                if best is None or m < best[0]:
                    best = (m, share, td, ta, b, arm)
            _, share, t_disc, t_arm, b, arm = best
        else:
            t_disc = t_arm = target; share = None
            b = bumper_for(groups, ref, t_disc, 'NOMINAL'); arm = armour_for(armoured, ref, t_arm, 'NOMINAL')
        sizing[mode] = dict(target_disc=t_disc, target_armour=t_arm, disc_share=share, bumper=b, armour=arm,
                            bumper_t=b['kg_m2'] * disc_area / 1e3, armour_t=arm['mass_t'],
                            stern_events=b['events'] + t_arm, bores_events=bore_ref)
    design = sizing['COMBINED_STERN']
    Eb, tarm = design['bumper']['E_J'], design['armour']['t_m']

    # residuals of the design on each leg and dust case
    residual = {}
    for leg in ('ref', 'inbound', 'short'):
        for case in CASES if leg == 'ref' else ('NOMINAL',):
            k = P.K_CRATER[case]
            residual[f'{leg}_{case}'] = dict(
                disc=disc_events(groups, legs[leg], Eb, case),
                armoured=P.events(item(armoured), legs[leg], P.perforation_energy(tarm, k), case),
                bores=bore_events(eg.get('BORE', 0.0), legs[leg], case))
    expo = arch['exposure']
    track_res = dict(brow=expo['reference']['brow'], disc=residual['ref_NOMINAL']['disc'], bores=residual['ref_NOMINAL']['bores'],
                     flip_side=expo['reference']['flip_side'])

    # ---- installed options ----------------------------------------------------------------------------------------------------
    a_brake = d4['scenarios'][0]['summary']['max_accel_g'] * G0
    per_m = PV['edge_frame_kg_m']
    bump = design['bumper']['kg_m2']
    nom = arch['passive_stern']['by_case']['NOMINAL']

    def panels(segs_):
        A_ = sum(sg['area_m2'] for sg in segs_); per = sum(sg['perimeter_m'] for sg in segs_)
        return A_, per_m * per / A_
    A_sb, e_sb = panels(segs_geo); A_sk, e_sk = panels(skirt_geo); A_45, e_45 = panels(segs_geo + rim_geo)
    A_lip = 4 * math.pi * (PV['lip_r'] ** 2 - env_r ** 2)
    lip_t = (A_lip * bump + 4 * 2 * math.pi * (PV['lip_r'] + env_r) * per_m) / 1e3          # bumper plus its inner and outer edge rings
    tiles = strike_net(d1, segs_geo + skirt_geo, engines, env_r)
    net_t = len(tiles) * PV['tile_kg'] / 1e3
    sup_sb = supports('C37K', PV['bands'], bump + e_sb, a_brake, PV['bands'][-1])
    sup_45 = supports('C45', PV['bands'] + PV['rim_bands'][1:], bump + e_45, a_brake, PV['rim_r'])
    sup_U = supports('U', PV['bands'] + PV['rim_bands'][1:], nom['bumper_kg_m2'] + nom['wall_kg_m2'] + e_45, a_brake, PV['rim_r'])
    n_st = PV['skirt_struts']
    sk_span = 2 * math.pi * PV['skirt_bands'][-1] / n_st
    skirt_hoops = []
    for i, rb in enumerate(PV['skirt_bands']):
        inner = PV['skirt_bands'][max(0, i - 1)]; outer = PV['skirt_bands'][min(len(PV['skirt_bands']) - 1, i + 1)]
        w = 0.5 * (rb - inner) + 0.5 * (outer - rb)
        skirt_hoops.append(dict(r=rb, span_m=2 * math.pi * rb / n_st,
                                tube=tube_for(2 * math.pi * rb / n_st, (bump + e_sk) * w, a_brake, fixed_fixed=True)))
    sk_line = sum(h['tube']['mass_kg'] for h in skirt_hoops) + A_sk * (bump + e_sk) / n_st
    L_st = d1['ship']['brow']['rim_aft_x'] - PV['skirt_x']
    skirt_strut = tube_for(L_st, sk_line / L_st, a_brake)
    skirt_sup_t = (n_st * skirt_strut['mass_kg'] + sum(h['tube']['mass_kg'] * n_st for h in skirt_hoops)) / 1e3
    arm_rho = P.RHO_BUMPER
    cowl_t = eg['COWL'] * tarm * arm_rho / 1e3; crown_t = eg.get('CROWN_FACE', 0.0) * tarm * arm_rho / 1e3
    cowl_frame_t = 0.08 * (cowl_t + crown_t)
    n_seg = len(segs_geo) + len(skirt_geo)
    options = {
        'U': dict(name='Uniform annulus (DUST-4 D5 as sized)', plane_x=d1['ship']['blades']['hot_aft_x'] - nom['standoff_m'],
                  panels_t=A_45 * (nom['bumper_kg_m2'] + nom['wall_kg_m2'] + e_45) / 1e3, supports_t=sup_U['mass_t']['total'],
                  armour_t=nom['engine_armour_t'], cowl_frame_t=0.08 * nom['engine_armour_t'], net_t=net_t, hinges_t=0.0,
                  coverage='whole disc with a new 5 kg/m2 rear wall, and the engine fronts as one 26 mm plate including the four exhaust bores, '
                           'which cannot carry armour: not buildable as drawn',
                  access='a ring 6.6 m aft of the blade ends cuts through the #57 Crown frame volume (A-frames and flank struts reach x -178): '
                         'the girder, cradles and hub are reached only by removing ring panels'),
        'C45': dict(name='Component-shaped Stern Brow to the Brow radius', plane_x=PV['stern_x'], panels_t=A_45 * (bump + e_45) / 1e3 + lip_t,
                    supports_t=sup_45['mass_t']['total'], armour_t=cowl_t + crown_t, cowl_frame_t=cowl_frame_t, net_t=net_t, hinges_t=0.0,
                    coverage='disc to r 45 m outside the four engine ports (closed by the cowl lips) and the Lance port (no new rear wall: every shadowed part is its own '
                             'wall); cowl armour rings and Crown aft-face armour; the four exhaust bores uncovered (named)',
                    access=f'{len(segs_geo) + len(rim_geo)} segments, each one lift; the 70 m rim hoop spans between the four spokes'),
        'C37K': dict(name='Component-shaped Stern Brow to the blade radius plus a Brow skirt (recommended)', plane_x=PV['stern_x'],
                     panels_t=(A_sb * (bump + e_sb) + A_sk * (bump + e_sk)) / 1e3 + lip_t, supports_t=sup_sb['mass_t']['total'] + skirt_sup_t,
                     armour_t=cowl_t + crown_t, cowl_frame_t=cowl_frame_t, net_t=net_t, hinges_t=0.0,
                     coverage='as C45, with the r 37-45 m band (the Brow aft face and the stowed turrets) shadowed by a skirt hung from the Brow '
                              'rim girder 16.4 m aft of the rim instead of a stern rim 357 m away',
                     access=f'{n_seg} segments ({len(segs_geo)} Stern Brow, {len(skirt_geo)} skirt), each one lift; the skirt is reached from the '
                            'Brow service routes and hangs 6.9 m aft of the turret swing; engine ports keep the aft removal path; the Lance '
                            'runs out through its port; the Crown hub is reached by lifting two HUB segments'),
        'D': dict(name='Deployable Stern Brow (C37K on hinges)', plane_x=PV['stern_x'],
                  panels_t=(A_sb * (bump + e_sb) + A_sk * (bump + e_sk)) / 1e3 + lip_t, supports_t=(sup_sb['mass_t']['total'] + skirt_sup_t) * 1.15,
                  armour_t=cowl_t + crown_t, cowl_frame_t=cowl_frame_t, net_t=net_t, hinges_t=len(segs_geo) * PV['hinge_kg'] / 1e3,
                  coverage='as C37K when deployed; a sector bare for the whole burn if a segment fails stowed at the flip',
                  access='as C37K plus hinge, latch and actuator service on every Stern Brow segment'),
    }
    for o in options.values():
        o['installed_t'] = o['panels_t'] + o['supports_t'] + o['armour_t'] + o['cowl_frame_t'] + o['net_t'] + o['hinges_t']

    # radiator view and segment temperature
    blade = dict(d1['ship']['blades']); blade['hot_fwd_x'] = hot_fwd
    rv = dict(U=radiator_view(engines, env_r, options['U']['plane_x'], PV['rim_r'], blade, n_rays),
              C45=radiator_view(engines, env_r, PV['stern_x'], PV['rim_r'], blade, n_rays),
              C37K=radiator_view(engines, env_r, PV['stern_x'], PV['bands'][-1], blade, n_rays)
              + radiator_view(engines, env_r, PV['skirt_x'], PV['rim_r'], blade, n_rays, r_in=PV['skirt_bands'][0]))
    rv['D'] = rv['C37K']
    for k in options:
        options[k]['radiator_view_blocked'] = rv[k]
    F_sb = disc_sees_blades(PV['stern_x'], PV['bands'][-1], blade, n_rays)
    T_hot = 1800.0
    T_seg = T_hot * (F_sb * 0.9 / 2.0) ** 0.25
    net_loss = {k: v * (1 - (T_seg / T_hot) ** 4) for k, v in rv.items()}

    # deployable verdict
    d_adv = dict(radiator_view_gain_in_acceleration=rv['C37K'],
                 verdict='no meaningful advantage: the segments are needed for the whole braking burn (no switching under thrust), so a '
                         'deployable disc pays the same radiator view while it matters, gains about {:.2%} of the HOT view in acceleration '
                         'only, adds {:.1f} t of hinges and a failure mode (a segment stuck stowed at the flip leaves its sector bare for 37 '
                         'days), and loses power-loss independence unless spring-deployed. Fixed segments recommended.'.format(rv['C37K'], options['D']['hinges_t']))

    # interfaces and clearances checked in pure geometry (Blender checks the built ship in make_review.py)
    lance = d3['lance']
    turret_head_max_r = 48.5 + d3['assumptions']['head_radius_m']['value']
    checks = dict(
        envelope=dict(stern_x=PV['stern_x'], cowl_aft_face_x=PV['cowl_x'] - tarm, envelope_aft_x=d1['ship']['overall']['aft_x'] - 0.31,
                      ok=PV['cowl_x'] - tarm >= -200.0),
        hub_standoff_m=PV['stern_x'] * -1 + X_HUB_AFT, min_disc_standoff_m=min(c['standoff'] for c in cells if c['layer'] == 'L02' and c['standoff'] is not None),
        lance=dict(port_r=PV['lance_port_r'], stage1_r=lance['stages'][0]['r'], free_lane_r=lance['lane']['free_radius_m'],
                   stowed_tip_x=lance['stowed_tip_x'], ok=PV['lance_port_r'] > lance['stages'][0]['r']),
        engine_ports=dict(port_r=env_r + PV['port_margin'], envelope_r=env_r, removal='aft along each engine axis (MODEL.md): the port '
                          'radius exceeds the envelope at the Stern Brow plane, so the removal path is unchanged', ok=True),
        plume=dict(cowl_inner_r=cowl_in, wide_plume_r_at_cowl=rp, stern_x_forward_of_exit_m=PV['stern_x'] - (-199.03),
                   note='the Stern Brow stands 13 m forward of the exit plane; no plume display envelope reaches forward of its L4 plane'),
        turrets=dict(deployed_head_outer_r=turret_head_max_r, rim_r=PV['rim_r'],
                     note='the turrets stand at the Brow (x 164-171) and look aft from r 48.5 m, outside the r 45 m Stern Brow 357 m away: '
                          'their aft and off-axis lines of sight pass the disc (OFF_AXIS leans further out)'),
    )

    model_base = dict(main='6e76aaf', architecture=arch['inputs_hash'], dpa1=d1['inputs_hash'], dpa2=d2['inputs_hash'],
                      dpa3=d3['inputs_hash'], dpa4=d4['inputs_hash'], hcb=hcb['inputs_hash'], closure=clo['inputs_hash'],
                      stern_map=_h(MAP))
    states = state_track(d4, arch, track_res)
    seg_rows = [{k: v for k, v in sg.items() if k != 'cells'} for sg in segs_geo]
    out = dict(
        variant='lab/variants/whole-ship-dust-protection (DUST-5, issue #66, program #61)', contract='WF_DUST5_CANDIDATE',
        status='CANDIDATE; nothing promoted; zero protection credit for every field, plume, Crown or Veil; every count an ' + CREDIT_NOTE,
        model_base=model_base, params={k: dict(value=v[0], cls=v[1], note=v[2]) for k, v in PARAMS.items()},
        map=dict(cells=len(cells), grid_m=smap['grid_m'], hot_blade_fwd_x=hot_fwd, coverage=coverage, uncovered_disc_m2=uncovered_disc,
                 zones={z: sum(a['area_m2'] for a in coverage if a['zone'] == z) for z in {a['zone'] for a in coverage}},
                 engine_parts=eg, disc_area_m2=disc_area),
        geometry=dict(stern_x=PV['stern_x'], rim_r=PV['rim_r'], port_r=env_r + PV['port_margin'], lance_port_r=PV['lance_port_r'],
                      segments=seg_rows, n_segments=len(segs_geo), segment_area_m2=A_sb,
                      segment_area_range_m2=[min(sg['area_m2'] for sg in segs_geo), max(sg['area_m2'] for sg in segs_geo)],
                      families={f: sum(1 for sg in segs_geo + skirt_geo if sg['family'] == f) for f in ('HUB', 'WEB', 'SKIRT')},
                      cowl=dict(x=PV['cowl_x'], r_in=cowl_in, r_out=env_r, lip_r=PV['lip_r'], lip_area_m2=A_lip, thickness_m=tarm, area_m2=eg['COWL'],
                                crown_face_area_m2=eg.get('CROWN_FACE', 0.0)),
                      engines=engines, strike_net=tiles,
                      skirt=dict(x=PV['skirt_x'], r=[PV['skirt_bands'][0], PV['skirt_bands'][-1]], segments=[{k: v for k, v in sg.items() if k != 'cells'} for sg in skirt_geo],
                                 n_segments=len(skirt_geo), area_m2=A_sk, struts=dict(n=n_st, **skirt_strut), hoops=skirt_hoops),
                      supports=dict(C37K=sup_sb, C45=sup_45, U=sup_U)),
        criterion=dict(
            rule='dust-impacts TARGET 0.1: "<= 0.1 expected critical events per mission (P >= 0.9)"',
            reading='The rule is written per mission, so taken literally it is one budget for the whole ship. DUST-4 applied it per region '
                    '(Brow 0.1, engine fronts 0.1, stern disc 0.1), which lets the stern alone reach 0.2. This variant sizes the stern '
                    'to one combined 0.1 (disc plus armoured engine fronts, split for the least mass) and reports the parts that cannot meet '
                    'any budget separately: the Brow bow first (GAP-BOW) and the four exhaust bores. Whole-ship 0.1 is not met by any '
                    'architecture here; no efficacy is claimed.',
            per_region=sizing['PER_REGION'], combined_stern=sizing['COMBINED_STERN']),
        residual=residual, options=options, deployable=d_adv,
        radiator=dict(hot_view_blocked=rv, net_rejection_loss_share=net_loss, segment_view_to_hot_blades=F_sb, segment_T_K_estimate=T_seg,
                      note='share of the HOT blades\' cosine-weighted view that lands on the disc (both faces, other blockers ignored); '
                           'segment temperature from the blades alone (grey, two-sided); nozzle and plume radiation onto the cowls and the '
                           'disc stay OPEN'),
        budgets=dict(
            dust4_band_t=dict(LOW=arch['passive_stern']['by_case']['LOW']['total_panel_t'], NOMINAL=nom['total_panel_t'],
                              HIGH=arch['passive_stern']['by_case']['HIGH']['total_panel_t']),
            installed_C_t=options['C37K']['installed_t'],
            four_burn_change_c=-1.28e-6 * options['C37K']['installed_t'],
            single_leg_share=options['C37K']['installed_t'] / d4['scenarios'][0]['summary']['departure_t'],
            power=dict(passive_W=0.0, strike_net_W=len(tiles) * PV['tile_w'], cls='ESTIMATE'),
            heat='passive layers add no load to the -1.6 GW root margin; Strike Net adds about {:.0f} W'.format(len(tiles) * PV['tile_w'])),
        checks=checks,
        open=['Support structure is a screening estimate (stiffness and braking load only): no joint, thermal-distortion or plume-loading case',
              'Nozzle and plume radiation and backflow onto the cowls and the Stern Brow (DUST-4, DPA-2 x1.11 in WIDE)',
              'Capability of the injector ring and lattice ends inside the exhaust bores: the bare 5 mm rule is a placeholder',
              'Foil wall allowance of the V-groove bulkhead (0.1 of the NOMINAL wall) and its own damage tolerance (thermal leak through a hole)',
              'Strike Net tile mass, power and electronics (SDC-class estimate); its data path into PROTECTION_STATE',
              'Emergency observation (B3) stays a separate item: the Strike Net measures impacts and is not a view',
              'Whole-ship PSA re-verification with the #57 girder (#74) now also carries the Stern Brow on the Crown hub aft face'],
    )
    out['inputs_hash'] = hashlib.sha256(json.dumps(model_base, sort_keys=True).encode() + Path(__file__).read_bytes()).hexdigest()[:16]
    st = dict(contract='WF_DUST5_STATES', variant=out['variant'], inputs_hash=out['inputs_hash'],
              note='One row per protection state, read from the DPA-4 replay rows (scenario and phase named) and the DUST-4 state matrix; '
                   'nothing is simulated here. Fiction rows carry zero credit and are drawn only on request.',
              incoming_note='incoming_body: direction the material moves relative to the ship, body frame (+X bow)',
              states=states)
    return _r(out), _r(st), segs_geo + skirt_geo


def main():
    out, st, _ = build()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'dws.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    (HERE / 'results' / 'states.json').write_text(json.dumps(st, indent=1, ensure_ascii=False) + '\n')
    o = out['options']
    print('segments', out['geometry']['n_segments'], 'area', out['geometry']['segment_area_m2'], out['geometry']['families'])
    print('coverage', out['map']['zones'], 'engine parts', out['map']['engine_parts'])
    for k in ('PER_REGION', 'COMBINED_STERN'):
        z = out['criterion'][k.lower()] if False else out['criterion']['per_region' if k == 'PER_REGION' else 'combined_stern']
        print(k, 'bumper', z['bumper']['kg_m2'], 'armour', z['armour']['t_m'], z['armour']['mass_t'], 'share', z['disc_share'])
    for k, v in o.items():
        print(k, round(v['installed_t'], 1), {kk: round(vv, 2) for kk, vv in v.items() if kk.endswith('_t')})
    print('residual', out['residual'])
    print('radiator', out['radiator'])
    print('inputs_hash', out['inputs_hash'])


if __name__ == '__main__':
    main()
