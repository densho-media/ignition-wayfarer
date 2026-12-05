"""FDA Phase IV: Distributed Fiji Crown (Concept D), owner brief 2026-12-05 12:26Z. Design-led Track F development.

Four self-contained Fiji fusion engines, each with its own fusion region, lattice, confinement, seed field, field control, reaction-mass
injection, exhaust conditioning, magnetic nozzle, local radiation and thermal management, structural pickups and monitoring, around a
central service hub (real machinery, not a decorative drum). Each fusion region is integrated with its own nozzle: no plasma is carried
over any distance. The engines take the production Vertex positions (pitch 24 m, the same stations), so the propulsion district stays in
its WSI-1.1 envelope (31.5 m axial, r 37 m) and the ship keeps its 390 x 90 x 90 m envelope.

    python3 lab/studies/fiji-drive-architecture/phase4/fda4.py      # writes phase4/results/fda4.json

"Distributed Fiji Crown" is an architectural designation for this study, not canon. Canon topology is ONE Fiji core feeding four nozzles
(LOCKED); D departs from it and is an owner decision, never a silent replacement. Concepts A, B and C (Phase III) stay completed
alternatives; A is the like-for-like comparison here. Phase I/II/III files are read, never changed. Nothing here changes data/, src/ or the
released WSI-1.1 ship.

Equal assumptions with Concept A (brief "Science"): same fusion power at the same design acceleration (0.5 g, 0.25 g alternative), the same
fuel (D-He3, Phase I split), canon exhaust velocity and directed efficiency, the same Fiji law (fda2 B(T), 132 T at 1,000 K), beta 0.9
(FT-P3-04 working value), the same cage material (FT-14B 6 MJ/kg, build-up 2.45), the same shield areal masses, the same radiation budget
(4e-5 of fusion power, FT-12 x FT-13), the same HOT rules (FT-15, 2,400 K floor, 10 % reserve), the same FORTRESS-F rule (fortress_compact),
the same mission (WSI-1.1 farm, 0.016 c) and the same mass conventions (the drive district replaces the 250 t lumped package).

Evidence classes as Phase III: CANON, WSI, IMPORTED, THEORY, LITERATURE (recalled, not re-read), DERIVED, ESTIMATE, PROTOTYPE, FICTION
(approved register value), PROPOSED (a new proposal, not adopted).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(TASK)); sys.path.insert(0, str(TASK/'phase2')); sys.path.insert(0, str(TASK/'phase3'))
import fda    # noqa: E402  Phase I
import fda2   # noqa: E402  Phase II
import fda3   # noqa: E402  Phase III (read-only use of its functions and its published results)

OUT = HERE/'results'
G0, C, DAY, MU0, MEV, SIGMA = fda.G0, fda.C, fda.DAY, fda.MU0, fda.MEV, fda.SIGMA
Q3 = fda3.Q
P3 = json.loads((TASK/'phase3/results/fda3.json').read_text())

# ---------------------------------------------------------------------------------------------------------------------------------
# Parameters (PROTOTYPE unless marked)
# ---------------------------------------------------------------------------------------------------------------------------------
Q = dict(
    n_engines=4,
    beta=0.9, T_lattice_K=1000.0,             # as Concept A (FT-P3-04 working value; owner D5 heat-controlled law)
    shield_gap_m=2.0,                         # shield aft face to the plasma front (seed ring S1 and the lattice end plug sit in it); 2.0 m
                                              # chosen by the exposure scan (0.8 m: own shield 26 % in sight, 2.0 m: 20 %, 3.5 m: 15 % but
                                              # the blades see more and the nozzle shortens)
    crown_gap_m=2.0,                          # plasma aft end to the local shadow crown's forward face (scan: 0.6 m 26 %, 2.0 m 19 %)
    crown_thickness_m=0.63,                   # heat grade (LiH 0.6 m + W 3 cm), as Concept A's collar
    loop_gap_m=0.8,                           # crown aft face to the first nozzle loop (L1): keeps the nozzle 7 m long
    shield_crew_thickness_m=2.66,             # crew grade LiH 2.6 m + W 6 cm (Concept A areal rule)
    hub_radius_m=5.6, hub_x_prod=[-179.24, -168.49],  # central service hub: the production cluster's magnetic reaction hub (r 5.6, x -179.24..
                                                      # -176.24) extended forward to the thrust ring for the hub machinery (PROTOTYPE)
    baffle=dict(core_radius_m=[6.0, 4.8], x_prod=[-193.63, -179.24], vane_r_m=[6.0, 28.0], vane_az_deg=[0, 90, 180, 270], vane_t_m=0.35),
                                                      # the production cross-fire baffle (vertex_cluster): its core is kept (hub aft end)
    crossfire_vanes=False,                            # the four baffle vanes are removed in D: with a steady source they intercept 13.6 % of the
                                                      # radiated power to save 3.6 % on the neighbours (sensitivity 'with_crossfire_vanes')
    hub_spoke_count=4,
    services_engine_t=dict(seed_field_power=4.0, field_control_monitoring=2.0, ignition_support=2.0, fuel_feed=2.0,
                           cryo_and_lithium_loops=4.0),      # per engine: the equipment Concept A holds once in its 60 t service bay
    hub_t=dict(propellant_manifold_and_isolation=12.0, electrical_switchgear=10.0, supervisory_control_and_sync=3.0,
               thermal_headers=8.0, ignition_store_charging=4.0, maintenance_garage_and_robots=8.0),
    engine_lines_t_each=3.0,                  # hub-to-engine trunk: hydrogen, fuel, power, coolant, data (no plasma)
    struct_rule='as Concept A assemblies: 1.4 x F_10g / 4 / 1.6 GPa x L x 1,580 kg/m3 x 1.25',
    vector_limit_deg=3.0,                     # PROTOTYPE magnetic-nozzle thrust-vector authority (detachment-point steering)
    onset_s=20.0,                             # smoothstep onset/offset of the 10 g emergency burn (FORTRESS DLF 1.02 case)
)
ENG_SERV_T = sum(Q['services_engine_t'].values())
HUB_T = sum(Q['hub_t'].values())


def setup_phase3_state():
    """Reproduce the Phase III preferred-concept state (fda3.run sets these before its final pass): Concept A's drive model and its blade
    area factor. Read from the published fda3.json so A is exactly the concept the owner was shown."""
    fda3.DRV.clear(); fda3.DRV.update(P3['drive_model'])
    Q3['hot_area_factor'] = P3['params']['hot_area_factor']


# ---------------------------------------------------------------------------------------------------------------------------------
# 1. Envelope (unchanged from WSI-1.1)
# ---------------------------------------------------------------------------------------------------------------------------------

def envelope(ref):
    e = ref['vertex_cluster']; pd = ref['propulsion_district']
    return dict(evidence='WSI-1.1 (Phase III reference) + PROTOTYPE rule', ship_m=[390, 90, 90], overall_hardware_m=ref['ship']['overall_hardware_m'],
                district_x_prod=pd['x_prod'], district_length_m=pd['length_m'], district_radius_m=pd['radius_m'],
                engine=dict(front_x=e['front_x_prod'], aft_x=e['aft_x_prod'], length_m=e['engine_length_m'], max_radius_m=e['engine_max_radius_m'],
                            pitch_m=e['pitch_m'], cant_deg=e['cant_deg'], azimuth_deg=e['azimuth_deg']),
                central_bay_radius_m=pd['central_bay']['radius_m'],
                rule='Concept D is designed inside the Vertex envelope: every engine part stays inside r 11.44 m about its axis and between '
                     'its front and aft stations; the hub stays inside the central bay; nothing aft of x -200.02 or outside r 37 m.')


# ---------------------------------------------------------------------------------------------------------------------------------
# 2. Phase I F4 reconciliation
# ---------------------------------------------------------------------------------------------------------------------------------

def f4_reconciliation(mass_factor_D, fabs_factor_D):
    """Phase I F4 (four cores) used two PROTOTYPE factors on the F2 basis: absorbed fraction x1.5 and drive mass x1.25. F3 (1.388 g) sits on
    different assumptions (CNT-class structure, field extent 1.0, 2,400 K HOT), so 0.202 vs 1.388 is not a like-for-like comparison and
    0.266 vs 0.202 is F2 vs F2 plus two guessed penalties. Here the penalties come from the Phase IV models (D/A drive mass at equal power,
    D/A in-sight radiation share) and F4 is re-run on both bases."""
    s, arch = fda.load(); P = fda.PARAMS; base = fda.baseline(s, arch); phys = fda.physics_limits(s, base)
    cands = {c['id']: c for c in fda.candidates(base, phys, P)}
    rows = []
    for label, basis, mf, af in (('F2 (one core, Phase I)', 'F2', 1.0, 1.0), ('F4 Phase I (PROTOTYPE x1.25 mass, x1.5 absorbed)', 'F2', 1.25, 1.5),
                                 ('F4 rebased: Phase IV D/A factors on F2', 'F2', mass_factor_D, fabs_factor_D),
                                 ('F3 (one core, stretch basis)', 'F3', 1.0, 1.0),
                                 ('F4 on the F3 basis, Phase I factors', 'F3', 1.25, 1.5),
                                 ('F4 on the F3 basis, Phase IV D/A factors', 'F3', mass_factor_D, fabs_factor_D)):
        c = dict(cands[basis]); c['mass_factor'] = c.get('mass_factor', 1.0)*mf; c['f_abs'] = c['f_abs']*af
        lim = {law: fda.closure_limit(base, c, P, law) for law in ('existing', 'fortress_keel')}
        rows.append(dict(case=label, basis=basis, mass_factor=mf, f_abs_factor=af, f_abs=c['f_abs'], limit_g=lim))
    return dict(evidence='Phase I model (fda.close / closure_limit, unchanged) + DERIVED factors from this study', rows=rows,
                phase1_published=dict(F2=0.2656, F4=0.2020, F3=1.3883, law='fortress_keel'),
                note='Phase I limit_g is the largest departure acceleration at which the four-burn ship closes at any mass (its own Phase I '
                     'ledger, not the WSI-1.1 compact ledger of Phases III-IV). The comparison that matters is the same basis with and '
                     'without the four-core penalty.')


# ---------------------------------------------------------------------------------------------------------------------------------
# 3. Concept D geometry (production frame), one parametric description read by the ray cast, the ledgers and make_review4.py
# ---------------------------------------------------------------------------------------------------------------------------------

def vertex_stations():
    sys.path.insert(0, str(ROOT/'src/wayfarer'))
    import spec, vertex_engine as ve
    s = spec.load()[0]
    st = ve.stations(s); g = ve.config(s)['geometry']
    return s, ve, st, g


def engine_geometry(L, ref, R_sh=6.0, R_core=None, R_crown=6.0, sweep=0.0):
    """Engine-local stations (x from the engine front, negative aft) and the production placement of the four engines. L is the fda2
    layout of one engine's core at P_fus/4 (radii, plasma radius and length); its axial stations are re-placed here."""
    _, _, st, vg = vertex_stations()
    e = ref['vertex_cluster']; front = e['front_x_prod']
    a = L['plasma_radius_m']; Lp = L['plasma_length_m']; R = L['radii']
    sh_f = st['shield_fwd']; sh_a = sh_f-Q['shield_crew_thickness_m']
    pf = sh_a-Q['shield_gap_m']; pa = pf-Lp
    cr_f = pa-Q['crown_gap_m']; cr_a = cr_f-Q['crown_thickness_m']
    # nozzle loops: Vertex L1..L4 radii kept (the visible layered magnets); L4 keeps the exit station, L1 sits aft of the crown, the
    # Vertex spacings scaled into the remaining length
    vl = st['loops']; x_exit = vl[-1]['x']; x1 = cr_a-Q['loop_gap_m']
    span_v = vl[0]['x']-vl[-1]['x']; k = (x1-x_exit)/span_v
    loops = [dict(name=l['name'], x=x_exit+(l['x']-x_exit)*k, r=l['r'], minor=vg['loops'][i]['cryostat_minor_m'],
                  winding_minor=vg['loops'][i]['winding_minor_m']) for i, l in enumerate(vl)]
    seed = [dict(name='S1 (was C1)', x=sh_a-0.35, r=R['seed'], minor=0.45), dict(name='S2 (was C2)', x=cr_f+0.35, r=R['seed'], minor=0.45)]
    bands = [pf-(i+0.5)*Lp/3 for i in range(3)]
    if R_core is None:
        R_core = crew_core_radius(ref, front, a, pa, pf, sh_a)
    eng = []
    for i, az in enumerate(e['azimuth_deg']):
        ph = math.radians(az)
        eng.append(dict(name=f'N{i+1}', azimuth_deg=az, y=e['pitch_m']*math.cos(ph), z=e['pitch_m']*math.sin(ph)))
    return dict(
        evidence='PROTOTYPE Track F representation on the production Vertex stations (WSI-1.1)', front_x=front, pitch_m=e['pitch_m'],
        cant_deg=e['cant_deg'], engines=eng, max_radius_m=e['engine_max_radius_m'], aft_x=e['aft_x_prod'],
        local=dict(nose=st['nose'], cartridge=[0.0, st['cartridge_aft']], cartridge_r=vg['cartridge_radius_m'],
                   collar=[st['collar_fwd'], st['collar_aft']], collar_r=vg['collar_outer_radius_m'],
                   shield=[sh_a, sh_f], plasma=[pa, pf], crown=[cr_a, cr_f], exit=x_exit, loops=loops, seed_rings=seed, bands=bands),
        plasma_radius_m=a, plasma_length_m=Lp, radii=R, B_T=L['B_T'], beta=L['beta'],
        shield_radius_m=R_sh, shield_core_radius_m=R_core, crown_radius_m=R_crown, crown_inner_m=R['tip'], blade_sweep_m=sweep,
        hub=dict(radius_m=Q['hub_radius_m'], x=Q['hub_x_prod'], baffle=Q['baffle']),
        fusion_region_prod=[front+pa, front+pf], shield_prod=[front+sh_a, front+sh_f], crown_prod=[front+cr_a, front+cr_f],
        overall_length_m=ref['ship']['overall_hardware_m'], envelope_ok=dict(
            radius=max(l['r']+l['minor'] for l in loops) <= e['engine_max_radius_m']+1e-6 and R_sh <= e['engine_max_radius_m'],
            length=True, district=True),
        stations_moved_from_vertex=dict(shield_aft_m=sh_a-st['shield_aft'], L1_m=loops[0]['x']-vl[0]['x'], L2_m=loops[1]['x']-vl[1]['x'],
                                         L3_m=loops[2]['x']-vl[2]['x'], L4_m=0.0))


def crew_core_radius(ref, front, a, pa, pf, sh_a):
    """Crew-grade shield radius about the engine axis: covers every straight line from any point of this engine's plasma to the habitat
    rings, the T-A farm front and the Brow (ship cone seen from an engine 24 m off the axis), plus 0.3 m."""
    st = ref['stations_prod']; off = ref['vertex_cluster']['pitch_m']; need = 0.0
    xs = front+sh_a
    for x_t, r_t in ((st['rings_x'][0], 31.5), (st['farm_x'][0], 34.2), (st['brow_x'][0], 45.0)):
        Y = off+r_t
        for xp in (front+pa, front+pf):
            need = max(need, a+(Y-a)*(xs-xp)/(x_t-xp))
    return need+0.3


# ---------------------------------------------------------------------------------------------------------------------------------
# 4. Four-source exposure Monte Carlo
# ---------------------------------------------------------------------------------------------------------------------------------

def _cyl(O, u, cy, cz, R, x0, x1):
    """First entry distance of rays into a solid cylinder (axis along x through (cy, cz), radius R, x0 < x1); inf if missed."""
    n = len(O); inf = np.full(n, np.inf)
    oy = O[:, 1]-cy; oz = O[:, 2]-cz
    qa = u[:, 1]**2+u[:, 2]**2; qb = 2*(oy*u[:, 1]+oz*u[:, 2]); qc = oy**2+oz**2-R*R
    d = qb*qb-4*qa*qc
    with np.errstate(invalid='ignore', divide='ignore'):
        sq = np.sqrt(np.maximum(d, 0))
        c0 = np.where(qa > 1e-12, (-qb-sq)/(2*qa), np.where(qc <= 0, -np.inf, np.inf))
        c1 = np.where(qa > 1e-12, (-qb+sq)/(2*qa), np.where(qc <= 0, np.inf, -np.inf))
        s0 = (x0-O[:, 0])/u[:, 0]; s1 = (x1-O[:, 0])/u[:, 0]
    s_lo = np.minimum(s0, s1); s_hi = np.maximum(s0, s1)
    lo = np.maximum(np.maximum(c0, s_lo), 0.0); hi = np.minimum(c1, s_hi)
    ok = (d >= 0) & (lo < hi) & (hi > 0)
    return np.where(ok, lo, inf)


def _annulus(O, u, cy, cz, x, r0, r1):
    n = len(O)
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (x-O[:, 0])/u[:, 0]
    py = O[:, 1]+t*u[:, 1]-cy; pz = O[:, 2]+t*u[:, 2]-cz; r = np.hypot(py, pz)
    return np.where((t > 0) & (r >= r0) & (r <= r1), t, np.full(n, np.inf))


def _torus(O, u, cy, cz, x, R, m, K=72):
    """First hit of rays on a torus (axis along x through (cy, cz), major R, minor m) by sampling the ray inside the torus' bounding slab
    and cylinder; grazing hits shorter than the sample step are missed (a few per cent of the item's share)."""
    n = len(O); out = np.full(n, np.inf)
    b = _cyl(O, u, cy, cz, R+m, x-m, x+m)
    idx = np.nonzero(np.isfinite(b))[0]
    if not len(idx):
        return out
    Oi = O[idx]; ui = u[idx]
    oy = Oi[:, 1]-cy; oz = Oi[:, 2]-cz
    qa = ui[:, 1]**2+ui[:, 2]**2; qb = 2*(oy*ui[:, 1]+oz*ui[:, 2]); qc = oy**2+oz**2-(R+m)**2
    d = np.maximum(qb*qb-4*qa*qc, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        c1 = np.where(qa > 1e-12, (-qb+np.sqrt(d))/(2*qa), np.inf)
        s0 = (x-m-Oi[:, 0])/ui[:, 0]; s1 = (x+m-Oi[:, 0])/ui[:, 0]
    hi = np.minimum(c1, np.maximum(s0, s1)); lo = b[idx]
    f = np.linspace(0, 1, K)[None, :]
    T = lo[:, None]+(hi-lo)[:, None]*f
    px = Oi[:, 0][:, None]+T*ui[:, 0][:, None]; py = oy[:, None]+T*ui[:, 1][:, None]; pz = oz[:, None]+T*ui[:, 2][:, None]
    dd = (np.hypot(py, pz)-R)**2+(px-x)**2
    hit = dd <= m*m
    any_ = hit.any(1); first = np.argmax(hit, 1)
    out[idx[any_]] = T[any_, first[any_]]
    return out


def exposure4(g, ref, n=200_000, seed=4, R_sh=None, R_crown=None, sweep=None, sources=None, vanes=None):
    """Straight lines from the four plasma columns (each emits a quarter of the power; rays drawn uniformly over the four volumes, or only
    from `sources`). First hit among: each engine's forward shield (solid cylinder), local shadow crown (annulus), nozzle loops (tori),
    cartridge and collar (solid cylinders), the hub, the HOT blades (Phase III planes with the aft-root sweep), and the forward ship.
    Shares are split into own engine, neighbour engines (adjacent, diagonal), hub, blades, forward ship and open sky. The lattice of each
    core belongs to FT-12 (its own share, not counted here, as in Phase III). THEORY: geometry only."""
    rng = np.random.default_rng(seed)
    R_sh = R_sh or g['shield_radius_m']; R_cr = R_crown or g['crown_radius_m']; sw = g['blade_sweep_m'] if sweep is None else sweep
    E = g['engines']; lo = g['local']; f = g['front_x']; a = g['plasma_radius_m']
    src = rng.choice(sources if sources is not None else range(len(E)), size=n)
    rr = a*np.sqrt(rng.random(n)); th = rng.random(n)*2*np.pi
    ey = np.array([E[k]['y'] for k in src]); ez = np.array([E[k]['z'] for k in src])
    O = np.stack([f+lo['plasma'][0]+(lo['plasma'][1]-lo['plasma'][0])*rng.random(n), ey+rr*np.cos(th), ez+rr*np.sin(th)], 1)
    u = rng.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]
    items = []                       # (engine index or None, kind, distances)
    for k, e in enumerate(E):
        cy, cz = e['y'], e['z']
        items.append((k, 'shield', _cyl(O, u, cy, cz, R_sh, f+lo['shield'][0], f+lo['shield'][1])))
        items.append((k, 'crown', _annulus(O, u, cy, cz, f+lo['crown'][1], g['crown_inner_m'], R_cr)))
        items.append((k, 'crown', _cyl(O, u, cy, cz, R_cr, f+lo['crown'][0], f+lo['crown'][1]-0.02)))
        for lp in lo['loops']:
            items.append((k, 'loops', _torus(O, u, cy, cz, f+lp['x'], lp['r'], lp['minor'])))
        items.append((k, 'forward_body', _cyl(O, u, cy, cz, lo['collar_r'], f+lo['collar'][1], f+lo['collar'][0])))
        items.append((k, 'forward_body', _cyl(O, u, cy, cz, lo['cartridge_r'], f+lo['cartridge'][1], f+lo['cartridge'][0])))
    items.append((None, 'hub', _cyl(O, u, 0.0, 0.0, g['hub']['radius_m'], g['hub']['x'][0], g['hub']['x'][1])))
    bf = Q['baffle']
    items.append((None, 'hub', _cyl(O, u, 0.0, 0.0, 0.5*sum(bf['core_radius_m']), bf['x_prod'][0], bf['x_prod'][1])))
    for az in (bf['vane_az_deg'] if (Q['crossfire_vanes'] if vanes is None else vanes) else ()):
        ph = math.radians(az); nrm = np.array([0.0, -math.sin(ph), math.cos(ph)]); den = u@nrm
        with np.errstate(divide='ignore', invalid='ignore'):
            t = -(O@nrm)/den
        Pp = O+t[:, None]*u; r = Pp[:, 1]*math.cos(ph)+Pp[:, 2]*math.sin(ph)
        ok = (t > 0) & (r >= bf['vane_r_m'][0]) & (r <= bf['vane_r_m'][1]) & (Pp[:, 0] >= bf['x_prod'][0]) & (Pp[:, 0] <= bf['x_prod'][1])
        items.append((None, 'crossfire_vanes', np.where(ok, t, np.inf)))
    hx0 = ref['stations_prod']['hot_x'][0]; hx1 = hx0+172.3
    t_bl = np.full(n, np.inf)
    for phi in np.radians([30.0, 150.0, 270.0]):
        nrm = np.array([0.0, -math.sin(phi), math.cos(phi)]); den = u@nrm
        with np.errstate(divide='ignore', invalid='ignore'):
            t = -(O@nrm)/den
        Pp = O+t[:, None]*u; r = Pp[:, 1]*math.cos(phi)+Pp[:, 2]*math.sin(phi)
        ok = (t > 0) & (r >= 6.5) & (r <= 37.0) & (Pp[:, 0] <= hx1) & (Pp[:, 0] >= hx0+sw*(r-6.5)/30.5)
        t_bl = np.where(ok & (t < t_bl), t, t_bl)
    items.append((None, 'hot_blades', t_bl))
    T = np.stack([it[2] for it in items], 1); first = np.argmin(T, 1); hit = np.isfinite(T.min(1))
    # relation of each hit engine to the ray's source
    def rel(k, s):
        if k == s:
            return 'own'
        d = abs(E[k]['azimuth_deg']-E[s]['azimuth_deg']) % 360
        return 'diagonal' if abs(d-180) < 1 else 'adjacent'
    out = {}
    for j, (k, kind, _) in enumerate(items):
        sel = (first == j) & hit
        if not sel.any():
            continue
        if k is None:
            out[kind] = out.get(kind, 0.0)+float(sel.mean())
        else:
            for s in range(len(E)):
                m = sel & (src == s)
                if m.any():
                    key = f"{rel(k, s)}_{kind}"
                    out[key] = out.get(key, 0.0)+float(m.mean())
    with np.errstate(divide='ignore', invalid='ignore'):
        tr = (ref['stations_prod']['rings_x'][0]-O[:, 0])/u[:, 0]
    Pr = O+tr[:, None]*u
    out['forward_ship_unshielded'] = float((~hit & (tr > 0) & (np.hypot(Pr[:, 1], Pr[:, 2]) <= 45.0)).mean())
    out['open_sky'] = float((~hit).mean())-out['forward_ship_unshielded']
    groups = dict(own=sum(v for k, v in out.items() if k.startswith('own_')),
                  neighbours=sum(v for k, v in out.items() if k.startswith(('adjacent_', 'diagonal_'))),
                  adjacent=sum(v for k, v in out.items() if k.startswith('adjacent_')), diagonal=sum(v for k, v in out.items() if k.startswith('diagonal_')),
                  hub=out.get('hub', 0.0), crossfire_vanes=out.get('crossfire_vanes', 0.0), hot_blades=out.get('hot_blades', 0.0))
    groups['in_sight'] = groups['own']+groups['neighbours']+groups['hub']+groups['crossfire_vanes']+groups['hot_blades']
    return dict(items={k: v for k, v in sorted(out.items())}, groups=groups, rays=n)


def placement_scan(L, ref):
    """Evidence for the shield and crown gaps: in-sight shares for three gaps each (crown r 5.5, shield r 6, sweep 40 m)."""
    keep = (Q['shield_gap_m'], Q['crown_gap_m']); rows = []
    try:
        for sg in (0.8, 2.0, 3.5):
            for cg in (0.6, 2.0, 3.5):
                Q['shield_gap_m'], Q['crown_gap_m'] = sg, cg
                g = engine_geometry(L, ref)
                e = exposure4(g, ref, n=50_000, R_sh=6.0, R_crown=5.5, sweep=40.0)
                rows.append(dict(shield_gap_m=sg, crown_gap_m=cg, L1_x_local=g['local']['loops'][0]['x'],
                                 nozzle_length_m=g['local']['crown'][0]-g['local']['exit'], own_shield=e['items'].get('own_shield', 0.0),
                                 own_crown=e['items'].get('own_crown', 0.0), own_loops=e['items'].get('own_loops', 0.0),
                                 neighbours=e['groups']['neighbours'], hub=e['groups']['hub'], vanes=e['groups']['crossfire_vanes'], blades=e['groups']['hot_blades'],
                                 in_sight=e['groups']['in_sight']))
    finally:
        Q['shield_gap_m'], Q['crown_gap_m'] = keep
    return rows


def design_shields(g, ref, base):
    """Same rules as Phase III shield_design, per engine: the crew-grade core covers the ship cone (crew_core_radius); a heat-grade ring out
    to R_outer and the HOT aft-root sweep keep the blades at or below 10 % of the absorbed-heat budget; the smallest cost (shield rings +
    blade area lost at three times the HOT areal mass) wins. Then the local shadow crown: the smallest radius that puts the engine's own
    nozzle loops within 1.5x of the floor set by the crown's exhaust opening."""
    sp = fda3.split(); target = 0.10*Q3['f_abs_canon']/sp['radiated']
    crew_kg_m2 = 780*2.6+19300*0.06+150; heat_kg_m2 = 780*0.6+19300*0.03+150
    hot_kg_m2 = (base['hot_system_t']*1e3)/(3*30.5*172.3)
    rc = g['shield_core_radius_m']
    crown_trials = []
    floor = exposure4(g, ref, n=80_000, R_crown=10.5, sweep=0.0)['items'].get('own_loops', 0.0)
    R_cr = 10.5
    for Rc in (4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 8.0, 9.0, 10.0, 10.5):
        e = exposure4(g, ref, n=80_000, R_crown=Rc, sweep=0.0)
        crown_trials.append(dict(R_crown_m=Rc, own_loops=e['items'].get('own_loops', 0.0), own_crown=e['items'].get('own_crown', 0.0)))
        if e['items'].get('own_loops', 0.0) <= 1.5*floor+2e-4:
            R_cr = Rc; break
    g['crown_radius_m'] = R_cr
    trials = []; best = None
    for R_out in sorted({max(rc, 5.0), 6.0, 7.0, 8.0, 9.0, 10.0, 11.0}):
        if R_out < rc:
            continue
        for c in (0.0, 10.0, 20.0, 30.0, 40.0, 55.0, 70.0, 90.0):
            e = exposure4(g, ref, n=80_000, R_sh=R_out, R_crown=R_cr, sweep=c)
            lost = 3*0.5*c*30.5
            m = 4*(math.pi*rc**2*crew_kg_m2+math.pi*(R_out**2-rc**2)*heat_kg_m2)
            trials.append(dict(R_outer_m=R_out, sweep_m=c, blade_share=e['groups']['hot_blades'], shields_t=m/1e3, in_sight=e['groups']['in_sight']))
            if e['groups']['hot_blades'] <= target:
                cost = m+lost*hot_kg_m2*3
                if best is None or cost < best['cost_kg']:
                    best = dict(R_core_m=rc, R_outer_m=R_out, sweep_m=c, blade_share=e['groups']['hot_blades'], shields_t=m/1e3,
                                blade_area_lost_m2=lost, blade_area_lost_share=lost/(3*30.5*172.3), cost_kg=cost)
                break
    return dict(r_core_m=rc, blade_share_target=target, chosen=best, trials=trials, crown=dict(radius_m=R_cr, floor_own_loops=floor, trials=crown_trials),
                areal_kg_m2=dict(crew_grade=crew_kg_m2, heat_grade=heat_kg_m2, hot=hot_kg_m2))


def radiation4(g, ex, P_fus):
    sp = fda3.split(); rad = sp['radiated']*P_fus; budget = Q3['f_abs_canon']*P_fus
    G = ex['groups']; tot = G['in_sight']*rad
    rim_area = 4*4*math.pi*(g['shield_radius_m']**2+g['crown_radius_m']**2)
    rim_W = rim_area*0.85*SIGMA*3000.0**4
    return dict(radiated_TW=rad/1e12, in_sight_share=G['in_sight'], intercept_TW={k: v*rad/1e12 for k, v in G.items() if k != 'in_sight'},
                intercept_total_TW=tot/1e12, budget_GW=budget/1e9, rim_radiator_m2=rim_area, rim_radiator_GW=rim_W/1e9,
                gap_factor_drawn=tot/budget, gap_factor_after_rims=max(0.0, tot-rim_W)/budget,
                per_engine_absorbed_if_closed_GW=budget/4/1e9,
                note='Same ladder as Phase III: drawn interception -> 3,000 K rims -> remaining gap carried by FT-12/13 (not resolved).')


# ---------------------------------------------------------------------------------------------------------------------------------
# 5. Concept D mass ledger (per engine and hub) at fusion power P_fus and departure mass m_t
# ---------------------------------------------------------------------------------------------------------------------------------

def core_field(P_fus, n=4):
    W1, L1 = fda3.field_energy(P_fus/n, Q['T_lattice_K'], Q['beta'])
    return W1, L1


GEO = {}       # the chosen engine geometry (shields, crown) once designed


def ledger_D(P_fus, m_t, geo=None):
    geo = geo or GEO
    s = Q3['s_work_ft14b']; F_em = 10*G0*m_t*1e3; n = Q['n_engines']
    W1, L1 = core_field(P_fus, n)
    core_each = fda3.field_mass(W1, s)
    struct_each = 1.4*F_em/n/1.6e9*31.93*1580*1.25
    W_noz = Q3['nozzle_B_T']**2/(2*MU0)*math.pi*Q3['nozzle_r_m']**2*Q3['nozzle_L_m']
    noz_each = fda3.field_mass(W_noz, s)
    ak = geo.get('areal', dict(crew_grade=780*2.6+19300*0.06+150, heat_grade=780*0.6+19300*0.03+150))
    rc, ro, rcr, rin = geo.get('R_core', 3.2), geo.get('R_sh', 6.0), geo.get('R_crown', 6.0), geo.get('R_in', 1.8)
    shield_each = math.pi*rc**2*ak['crew_grade']+math.pi*(ro**2-rc**2)*ak['heat_grade']
    crown_each = math.pi*(rcr**2-rin**2)*ak['heat_grade']
    inj_each = 22.0e3
    serv_each = ENG_SERV_T*1e3
    lines_each = Q['engine_lines_t_each']*1e3
    each = dict(fusion_region_field_system=core_each, forward_shield=shield_each, local_shadow_crown=crown_each, nozzle_coils=noz_each,
                thrust_structure=struct_each, reaction_mass_injection=inj_each, local_services=serv_each, hub_trunk_lines=lines_each)
    hub = HUB_T*1e3
    total = n*sum(each.values())+hub
    return dict(per_engine_t={k: v/1e3 for k, v in each.items()}, engine_t=sum(each.values())/1e3, hub_t=hub/1e3,
                hub_items_t=Q['hub_t'], total_t=total/1e3, field_each_TJ=W1/1e12, field_total_TJ=n*W1/1e12, nozzle_field_each_TJ=W_noz/1e12,
                plasma=dict(radius_m=L1['plasma_radius_m'], length_m=L1['plasma_length_m'], volume_m3=L1['plasma_volume_m3'], B_T=L1['B_T']))


def drive_mass_D(P_fus, m_t):
    return ledger_D(P_fus, m_t)['total_t']


def ledger_A(P_fus, m_t):
    """Concept A at (P_fus, m_t) by the Phase III drive model (core field from the stored field, assemblies ~ mass, the rest as drawn)."""
    A = P3['concepts']['A']; W, _ = fda3.field_energy(P_fus, Q['T_lattice_K'], Q['beta'])
    core = fda3.field_mass(W, Q3['s_work_ft14b'])/1e3
    k = m_t/P3['drive_model']['m_ref_t']
    m = dict(A['masses_t']); m['core_field_system'] = core
    asm = A['assembly_each_t']
    m['assemblies'] = 4*(asm['structure']*k+asm['nozzle_coils']+asm['mixing_injector']+asm['shadow_collar']+asm['services'])
    return dict(items_t=m, total_t=sum(m.values()), field_core_TJ=W/1e12, field_channels_TJ=A['field']['channels_TJ'],
                field_nozzles_TJ=A['field']['nozzles_TJ'])


# ---------------------------------------------------------------------------------------------------------------------------------
# 6. The compact ship with a given drive model (Phase III design_ship with the drive model swapped)
# ---------------------------------------------------------------------------------------------------------------------------------

def design_ship_with(base, fw, a_g, drive_fn, hot_area_factor):
    keep_fn, keep_h = fda3.drive_mass_t, Q3['hot_area_factor']
    fda3.drive_mass_t = drive_fn; Q3['hot_area_factor'] = hot_area_factor
    try:
        return fda3.design_ship(base, fw, a_g, Q['beta'])
    finally:
        fda3.drive_mass_t = keep_fn; Q3['hot_area_factor'] = keep_h


def fictional_closure_with(base, fc_net, ve_ceiling, drive_fn, hot_area_factor):
    keep_fn, keep_h = fda3.drive_mass_t, Q3['hot_area_factor']
    fda3.drive_mass_t = drive_fn; Q3['hot_area_factor'] = hot_area_factor
    try:
        r = fda3.fictional_closure(base, fc_net, ve_ceiling)
        for row in r['rows']:
            row['verdict'] = row['verdict'].replace('Concept A today', 'this concept today')
            row['concept_drive_t'] = row.pop('concept_A_drive_t')
        return r
    finally:
        fda3.drive_mass_t = keep_fn; Q3['hot_area_factor'] = keep_h


# ---------------------------------------------------------------------------------------------------------------------------------
# 7. F3-01: drawn Vertex mass versus calculated engineering mass versus adopted design mass
# ---------------------------------------------------------------------------------------------------------------------------------

D_ROLE = {   # what each drawn Vertex category becomes in Concept D (the one geometry and mass owner of each component)
    'STRUCTURE': ('thrust_structure', 'kept: cage longerons, hoops, seats, collar and trunnions carry the engine thrust to the pickups'),
    'MAGNETIC_NOZZLE': ('nozzle_coils', 'kept: L1-L4 become the open magnetic nozzle (re-spaced aft of the local crown)'),
    'SHIELDING': ('forward_shield + local_shadow_crown', 'kept and re-sized: the Vertex shadow shield becomes the crew-grade forward shield; '
                                                         'the burn-facing armour becomes the local shadow crown and loop armour'),
    'MAGNETIC_COILS': ('fusion_region_field_system', 'C1/C2 closure coils become the seed rings S1/S2 at the ends of the Fiji lattice'),
    'TARGET_INJECTION': ('reaction_mass_injection + local_services', 'obsolete as a target launcher; its cartridge becomes the core '
                                                                      'cartridge (fuel feed, reaction-mass plenum, ignition support)'),
    'ELECTRICAL': ('local_services', 'pulse power obsolete; seed-field power conditioning and field control take its space'),
    'FUEL': ('local_services', 'target magazine obsolete; D-He3 gas feed and isotope buffer'),
    'HOT_THERMAL': ('local_services', 'kept: lithium loops of the shield face, crown and loop armour'),
    'CRYOGENIC': ('local_services', 'kept: coil cold loop'),
    'SERVICE': ('local_services', 'kept: service panel and quick-disconnects'),
    'INSTRUMENTATION': ('local_services', 'kept: field, plasma and structure monitoring'),
    'FUSION_REACTION': ('fusion_region_field_system', 'the burn-point marker becomes the Fiji fusion region'),
}

CAUSES = [
    ('drawn volume vs solid material', 'Drawn tubes and boxes are solid envelopes; mass_estimate multiplies by a solid fraction (structure 0.25, '
     'coil 0.55, cryostat 0.20) that stands for hollow sections, but the drawn section sizes were chosen for visibility and stiffness under the '
     'Vertex 1.2 loads with today\'s materials (Ti-6Al-4V 4,430 kg/m3), not for FT-14B.'),
    ('hollow parts and shells', 'Closed revolves (shield, cartridge, collar) count their full solid; open revolve shells count a 0.05 m skin.'),
    ('cavities and equipment', 'The cartridge and collar volumes hold equipment drawn as a solid at power/fuel densities (pulse power 34 t, '
     'target magazine 8.5 t) that D does not need.'),
    ('visual simplification', 'Armour shoes are drawn as continuous tori at 12,000 kg/m3 x 0.6 (284 t per engine): a sacrificial W/B4C '
     'blanket sized for pulsed X-ray fluence, not for a steady Fiji core whose surfaces are cooled through FT-13.'),
    ('research envelopes', 'Loop windings are drawn at REBCO-in-steel density over the whole cryostat cross-section (309 t per engine); the '
     'Phase III/IV coil rule is the virial floor of the stored field times the build-up at the FT-14B allowable (24 t per nozzle).'),
]


def f3_01(geo_ledger):
    s, ve, st, vg = vertex_stations()
    mt = ve.config(s)['materials']; by = {}; mats = {}
    for p in ve.parts(s):
        key = p['material'] if p['material'] in mt['density_kg_m3'] else 'sensor'
        vol = ve._volume(p)
        m = vol*mt['density_kg_m3'][key]*mt['solid_fraction'][key]
        c = by.setdefault(p['category'], dict(drawn_volume_m3=0.0, envelope_full_density_t=0.0, drawn_mass_t=0.0, parts=0))
        c['drawn_volume_m3'] += vol; c['envelope_full_density_t'] += vol*mt['density_kg_m3'][key]/1e3; c['drawn_mass_t'] += m/1e3; c['parts'] += 1
        mm = mats.setdefault(key, 0.0); mats[key] = mm+m/1e3
    drawn = sum(c['drawn_mass_t'] for c in by.values())
    pe = geo_ledger['per_engine_t']
    calc_today = dict(pe)
    # today's materials instead of FT-14B for the field-bearing items (s_work 1.2 MJ/kg) and the structure (same form, Ti at 900 MPa/1.5)
    k_today = Q3['s_work_ft14b']/Q3['s_work_today']
    calc_today['fusion_region_field_system'] = pe['fusion_region_field_system']*k_today
    calc_today['nozzle_coils'] = pe['nozzle_coils']*k_today
    calc_today['thrust_structure'] = pe['thrust_structure']*(1.6e9/1580)/(600e6/4430)
    rows = []
    for cat, c in sorted(by.items(), key=lambda kv: -kv[1]['drawn_mass_t']):
        rows.append(dict(category=cat, parts=c['parts'], drawn_volume_m3=c['drawn_volume_m3'], envelope_full_density_t=c['envelope_full_density_t'],
                         drawn_mass_t=c['drawn_mass_t'], d_owner=D_ROLE.get(cat, ('local_services', ''))[0], d_fate=D_ROLE.get(cat, ('', ''))[1]))
    return dict(evidence='DERIVED from the production generator (vertex_engine.parts/_volume, materials table) + this study\'s ledgers',
                drawn_per_engine_t=drawn, drawn_cluster_t=4*drawn, wsi_ledger_drive_t=250.0, by_category=rows, by_material_t=mats,
                calculated_track_f_per_engine_t=pe, calculated_track_f_engine_t=geo_ledger['engine_t'],
                calculated_today_per_engine_t=calc_today, calculated_today_engine_t=sum(calc_today.values()),
                adopted_design_mass=dict(status='PROPOSED (not adopted)', per_engine_t=geo_ledger['engine_t'], hub_t=geo_ledger['hub_t'],
                                         district_t=geo_ledger['total_t']),
                causes=CAUSES,
                rule=['One component, one geometry, one mass owner: the fda4 ledger owns every Concept D mass; make_review4.py draws the same '
                      'components from the same parametric description; the drawn-volume estimate (vertex_engine.mass_estimate) stays a '
                      'representation check, never a design mass.',
                      'Calculated engineering mass (this ledger, by named rules and FT values) is kept apart from an adopted fictional design '
                      'mass (an owner decision; until then the WSI ledger keeps its 250 t lumped package and the gap is reported).',
                      'The drawn production Vertex cluster (4 x %.0f t) is a visual and research envelope; it is not added to the WSI ledger '
                      'and is not subtracted from it.' % drawn])


# ---------------------------------------------------------------------------------------------------------------------------------
# 8. Central versus distributed functions (common-mode failures)
# ---------------------------------------------------------------------------------------------------------------------------------

FUNCTIONS = [
    dict(function='propellant and reaction-mass distribution', central='hub hydrogen manifold, four isolation valve pairs, cross-feed',
         local='engine plenum and injector ring, local accumulator for 60 s of emergency flow', common_mode='manifold rupture upstream of the '
         'isolation valves', mitigation='two manifold halves (N1/N4 and N2/N3 diagonal pairs) with a normally closed cross-tie'),
    dict(function='electrical distribution', central='hub switchgear on the L1 ring bus, two independent feeders per engine', local='engine '
         'seed-field power conditioning and field control supply', common_mode='hub switchgear fire', mitigation='feeders split by diagonal '
         'pair; each engine can hold its field from its own capacitor bank long enough for a controlled dump'),
    dict(function='ignition support', central='seed-field charging store, charges one engine at a time', local='seed rings S1/S2 and their '
         'local energy bank', common_mode='none for running engines (ignition only)', mitigation='a running engine can seed a neighbour'),
    dict(function='synchronisation', central='master burn clock and thrust schedule', local='engine controller holds the last schedule and '
         'its own clock', common_mode='bad command broadcast', mitigation='local plausibility limits; diagonal-pair voting'),
    dict(function='supervisory control', central='Burn Watch console and the drive supervisor', local='autonomous engine controller '
         '(fuel gating, field dump, safe shutdown)', common_mode='supervisor fault', mitigation='each engine shuts itself down safely without '
         'the hub; shutdown never depends on a shared command'),
    dict(function='thermal distribution', central='HOT supply and return headers to the blades', local='engine lithium loops and heat '
         'exchanger', common_mode='HOT header leak (shared by every heat source of the ship)', mitigation='header split per blade; engines '
         'throttle to the remaining blade capacity'),
    dict(function='structural thrust transfer', central='hub pickup ring and FORTRESS braced core', local='engine collar, trunnions and '
         'cage', common_mode='pickup ring damage (passive, inspected)', mitigation='damage-tolerant ring: any three of four trunnion bays '
         'carry the diagonal-pair thrust'),
    dict(function='maintenance coordination', central='hub robot garage, inspection schedule, spares', local='engine rail and segment '
         'exchange points', common_mode='none in flight', mitigation='robots park per engine'),
    dict(function='emergency isolation', central='hub isolation of lines and bus', local='engine fuel gating and field dump (first and '
         'independent)', common_mode='none: isolation acts locally first', mitigation='-'),
    dict(function='fusion region, lattice, confinement, field control, nozzle, radiation and thermal management, monitoring',
         central='-', local='each engine (self-contained)', common_mode='none by design', mitigation='-'),
]


def fault_tolerance(F_em_each, F_cruise, m0_t, x_cg_prod, nozzle_x_prod):
    """Engine-out and reduced-engine modes. Engine thrust is capped at its rating (F_em_each, the 10 g emergency nozzle force); fewer
    engines never give the full acceleration. Asymmetric thrust is trimmed by magnetic-nozzle vectoring (PROTOTYPE authority)."""
    L = x_cg_prod-nozzle_x_prod; pitch = 24.0; rows = []
    for name, n, off in (('4 engines', 4, 0.0), ('3 engines (one out)', 3, pitch/3), ('diagonal pair', 2, 0.0),
                         ('adjacent pair', 2, pitch*math.cos(math.radians(45))), ('1 engine', 1, pitch)):
        vec = math.degrees(math.asin(min(1.0, off/L))) if off else 0.0
        trimmed = vec <= Q['vector_limit_deg']
        rows.append(dict(mode=name, engines=n, cruise_fraction=n/4, emergency_g_cap=10.0*n/4, centroid_offset_m=off, lever_m=L,
                         vector_needed_deg=vec, trimmed_by_vectoring=trimmed,
                         balanced=off == 0.0,
                         note=('balanced' if off == 0.0 else
                               f'thrust centroid {off:.1f} m off the axis: needs {vec:.1f} deg of nozzle vectoring on the remaining engines'
                               + ('' if trimmed else ' (beyond the 3 deg authority: throttle the opposite engine to make a balanced set)'))))
    return dict(evidence='THEORY (moments) + PROTOTYPE vector authority', rows=rows, cg_x_prod=x_cg_prod, nozzle_x_prod=nozzle_x_prod,
                functions=FUNCTIONS,
                verdict='Not fully redundant: shared hub functions (manifold, switchgear, HOT headers, pickup ring) remain; each has a '
                        'split by diagonal pair so one failure costs at most a diagonal pair, and safe shutdown never depends on the hub.')



# ---------------------------------------------------------------------------------------------------------------------------------
# 9. CP3: per-engine FD-S1 modes, the 10 g profile, independent operation, FORTRESS, radiation and thermal, register, maintenance
# ---------------------------------------------------------------------------------------------------------------------------------

def _accel_at(t, a0, a1, t_up, hold, t_down, shape='smoothstep'):
    def ss(u):
        u = min(1.0, max(0.0, u))
        return u*u*(3-2*u) if shape == 'smoothstep' else u
    if t < t_up:
        return a0+(a1-a0)*ss(t/t_up)
    if t < t_up+hold:
        return a1
    return a1+(a0-a1)*ss((t-t_up-hold)/t_down)


def burn_profile(base, ship, a1, hold, t_up, t_down, a0=None, n_eng=4, shape='smoothstep', dt=0.05):
    """Integrate a burn at constant directed jet power (FD-S1): thrust follows a(t) on the current mass; ve = 2 eta P / F, capped at canon
    (below the plain-drive acceleration the drive runs at canon ve); propellant = integral of F/ve. Fewer engines: jet power n/4."""
    P = ship['jet_W']*n_eng/4; ve0 = base['ve_m_s']; m = ship['departure_t']*1e3
    a0 = ship['a_departure_g'] if a0 is None else a0
    T = t_up+hold+t_down; t = 0.0; used = 0.0; peak_F = 0.0; F_hold = None; ve_min = ve0
    while t < T-1e-9:
        a = _accel_at(t+dt/2, a0, a1, t_up, hold, t_down, shape)
        F = a*G0*m; eta = 1.0 if a <= 0.5+1e-9 else Q3['eta_mix_10g']
        ve = min(ve0, 2*eta*P/F); md = F/ve
        used += md*dt; m -= md*dt; t += dt; peak_F = max(peak_F, F); ve_min = min(ve_min, ve)
    return dict(a_peak_g=a1, hold_s=hold, ramp_up_s=t_up, ramp_down_s=t_down, shape=shape, engines=n_eng, propellant_t=used/1e3,
                peak_thrust_MN=peak_F/1e6, peak_per_engine_MN=peak_F/n_eng/1e6, ve_min_km_s=ve_min/1e3, duration_s=T)


def fd_s1_modes(base, ship):
    """Per-engine FD-S1 table (brief: cruise, high-performance, emergency; plus ordinary and surge). Each engine runs at a quarter of the
    fusion and jet power; the core's absorbed heat does not change with FD-S1 (constant power); the nozzle, injector and pickup loads do."""
    P = ship['jet_W']; Pf = ship['fusion_W']; m0 = ship['departure_t']*1e3; me = ship['end_t']*1e3; ve0 = base['ve_m_s']; sp = fda3.split()
    rows = []
    for name, a, dur, profile, recovery in (
            ('cruise (canon ve)', None, None, 'steady; thrust falls off as mass drops', 'none'),
            ('ordinary 0.5 g', 0.5, None, 'steady at departure (the design point); 0.25 g alternative', 'none'),
            ('high-performance 1.5 g', 1.5, 6*3600.0, 'ramp 0.05 g/s, hold up to 6 h per event (proposed limit: crew on couches, '
             'natural 1.84 g for a week), ramp down', 'none for the drive; crew rest one watch'),
            ('surge 3 g', 3.0, 3600.0, 'ramp 0.25 g/s, hold up to 1 h, ramp down', 'nozzle and crown soak 10 min; inspection before the next surge'),
            ('emergency 10 g', 10.0, 60.0, 'smoothstep 20 s up, hold 60 s, 20 s down (FORTRESS DLF 1.02)',
             'injection stops at once; cruise resumes; full inspection (cage, pickups, crown tiles) before any further surge')):
        for case, m in (('departure', m0), ('end', me)):
            if a is None:
                F = 2*P/ve0; ve = ve0; eta = 1.0
            else:
                F = a*G0*m; eta = 1.0 if a <= 0.5 else Q3['eta_mix_10g']; ve = min(ve0, 2*eta*P/F); F = max(F, 0.0)
                if ve >= ve0:
                    F = 2*P/ve0
            md = F/ve
            rows.append(dict(regime=name, mass_case=case, active_engines=4, accel_g=F/m/G0, thrust_total_MN=F/1e6, thrust_per_engine_MN=F/4/1e6,
                             fusion_per_engine_TW=Pf/4/1e12, jet_per_engine_TW=P/4/1e12, ve_km_s=ve/1e3, flow_per_engine_kg_s=md/4,
                             absorbed_per_engine_GW=Q3['f_abs_canon']*Pf/4/1e9, nozzle_wall_allowed_per_engine_GW=md/4*Q3['regen_J_kg']/1e9,
                             pickup_load_per_engine_MN=F/4*1.02/1e6, neutron_per_engine_TW=sp['neutron']*Pf/4/1e12,
                             duration_s=dur, propellant_t=(md*dur/1e3 if dur else None), profile=profile, recovery=recovery))
    return dict(evidence='THEORY (F = 2P/ve) + FICTION FD-S1 + PROPOSED FT-P3-05 eta_mix (kept per engine)', rows=rows,
                rating=dict(thrust_per_engine_MN=10*G0*m0/4/1e6, at_wsi_16356t_MN=10*G0*16356e3/4/1e6,
                            note='The 10 g rating at the D design departure mass replaces the ~401 MN per engine quoted at 16,356 t.'))


def emergency_ledger(base, ship):
    hold = burn_profile(base, ship, 10.0, 60.0, 1e-6, 1e-6)
    ss = burn_profile(base, ship, 10.0, 60.0, Q['onset_s'], Q['onset_s'])
    lin = burn_profile(base, ship, 10.0, 60.0, (10.0-0.5)/0.5, (10.0-0.5)/0.5, shape='linear')
    surge = burn_profile(base, ship, 3.0, 3600.0, (3.0-0.5)/0.25, (3.0-0.5)/0.25, shape='linear')
    hp6 = burn_profile(base, ship, 1.5, 6*3600.0, 20.0, 20.0, shape='linear', dt=1.0)
    hp24 = burn_profile(base, ship, 1.5, 24*3600.0, 20.0, 20.0, shape='linear', dt=2.0)
    three = burn_profile(base, ship, 7.5, 60.0, Q['onset_s'], Q['onset_s'], n_eng=3)
    pair = burn_profile(base, ship, 5.0, 60.0, Q['onset_s'], Q['onset_s'], n_eng=2)
    return dict(evidence='THEORY (integrated rocket flow at constant jet power) + PROTOTYPE onset', hold_only_10g=hold, smoothstep_10g=ss,
                linear_0p5gs_10g=lin, surge_3g_1h=surge, high_performance_1p5g_6h=hp6, high_performance_1p5g_24h=hp24,
                three_engines_7p5g=three, diagonal_pair_5g=pair,
                phase3_reference_t=P3['modes']['rows'][6]['propellant_t'],
                note='The ramps add the propellant flown above the plain-drive acceleration on the way up and down; the 131 t of Phase III was '
                     'the 60 s hold alone at Concept A\'s mass and is not reused.')


def independent_ops(base, ship, ft):
    m = ship['departure_t']*1e3; L = 390.0; I = m*(L**2)/12          # ESTIMATE: slender-body moment of inertia about a transverse axis
    F_e = ship['thrust_N']/4; lever = ft['cg_x_prod']-ft['nozzle_x_prod']; pitch = 24.0; arm = pitch*math.cos(math.radians(45))
    dF = 0.01*F_e
    torque_diff = 2*dF*arm
    trip = dict(case='one engine trips at 10 g', moment_GNm=3*10*G0*m/4*pitch/3/1e9, alpha_rad_s2=3*10*G0*m/4*pitch/3/I)
    trip['rotation_deg_0p2s'] = math.degrees(0.5*trip['alpha_rad_s2']*0.2**2); trip['rotation_deg_1p4s'] = math.degrees(0.5*trip['alpha_rad_s2']*1.4**2)
    W1 = J_CACHE['ledger']['field_each_TJ']*1e12
    rows = [
        dict(mode='all four', thrust_fraction=1.0, balanced=True, note='design operation; master clock desynchronises the four thrust ripples'),
        dict(mode='individual start', thrust_fraction=0.0, balanced=True, note='seed field charged one engine at a time: %.1f h at 100 MW per engine '
             '(A: %.1f h for the single core); fuel and injection off until the lattice is at field' % (W1/100e6/3600, J_CACHE['A_core_TJ']*1e12/100e6/3600)),
        dict(mode='sequential ignition', thrust_fraction=None, balanced=True, note='diagonal pairs: N1+N4 light together (balanced, 50 %), then '
             'N2+N3; never a single engine alone above trim thrust'),
        dict(mode='reduced-engine cruise', thrust_fraction=0.5, balanced=True, note='diagonal pair at full power: half thrust, no moment, half '
             'the absorbed heat; the idle pair cools or is serviced'),
        dict(mode='differential throttling', thrust_fraction=1.0, balanced=False, note='1 %% of one pair\'s thrust differential gives %.1f MN m '
             'of pitch/yaw torque (angular acceleration %.1e rad/s2): attitude trim without RCS' % (torque_diff/1e6, torque_diff/I)),
        dict(mode='three engines (one failed)', thrust_fraction=0.75, balanced=False, note='thrust centroid 8 m off the axis: %.1f deg of nozzle '
             'vectoring on the three (authority 3 deg), or drop to the diagonal pair' % ft['rows'][1]['vector_needed_deg']),
        dict(mode='diagonal pair', thrust_fraction=0.5, balanced=True, note='balanced; each pickup carries its usual load; the quadrupole field '
             'becomes a dipole pair (net field leaks further: the habitat field check is an open item)'),
        dict(mode='shutdown', thrust_fraction=0.0, balanced=True, note='per engine: fuel gating closes, burn-down 0.10 s, thrust ramps out in 1.4 s '
             '(R8), field dumped slowly into the lithium loop (%.2f TJ per engine; A 1.62 TJ in one event)' % (W1/1e12)),
        dict(mode='failed-engine isolation', thrust_fraction=0.5, balanced=True, note='hub isolation valves and feeder breakers close; the diagonal '
             'partner trips within 0.2 s (pair-trip interlock) so the ship keeps a balanced pair'),
        dict(mode='maintenance', thrust_fraction=0.5, balanced=True, note='one diagonal pair serviced (cage segments, crown tiles, injector ring) '
             'while the other pair keeps a reduced cruise if needed'),
        dict(mode='restart', thrust_fraction=None, balanced=True, note='recharge the seed field (1.9 h at 100 MW, or from a running engine\'s '
             'field supply), re-light as a pair'),
    ]
    return dict(evidence='THEORY (moments, rigid body) + PROTOTYPE procedures', moment_of_inertia_kg_m2=I, lever_m=lever, rows=rows, engine_trip=trip,
                trip_rule='Pair-trip interlock: any engine trip above 1.5 g trips its diagonal partner within 0.2 s: the ship turns by %.3f deg '
                          'instead of %.2f deg in the 1.4 s thrust decay' % (trip['rotation_deg_0p2s'], trip['rotation_deg_1p4s']),
                verdict='Fewer engines never give the full acceleration: thrust is capped per engine (10 g rating /4). Only the diagonal pair is a '
                        'balanced reduced mode; three engines need vectoring or drop to the pair.')


def fortress_d(base, ship, fw, ft):
    fc = ship['fortress']; fcA = fda3.fortress_compact(fw, P3['ship']['departure_t'])
    m = ship['departure_t']*1e3; F10 = 10*G0*m
    pick = F10/4*1.02
    # thermal expansion of the hub-to-engine trunks (lithium lines, Ti-6Al-4V class alpha 1.0e-5/K, 293 -> 1,800 K over ~12 m)
    dl = 1.0e-5*(1800-293)*12.0
    return dict(evidence='IMPORTED fortress-wsi (via fda3.fortress_compact) + THEORY + PROTOTYPE',
                net_t=fc['net_t'], net_A_t=fcA['net_t'], parts_t=fc['parts_t'], reconciliation=fc['reconciliation'],
                latest_fortress_thread_t=705.0, latest_note='FORTRESS thread 45e8b61: 705 t with the rails as battens and a smoothstep onset (DLF 1.02); '
                                                           'this model keeps the Phase III rule (831 t class at A) so D and A compare on one basis',
                pickups=dict(count=4, load_10g_each_MN=pick/1e6, load_1p5g_each_MN=1.5*G0*m/4*1.02/1e6,
                             path='engine cage -> thrust collar -> four trunnions -> cluster cradle -> thrust struts and flank ties -> thrust ring -> '
                                  'FORTRESS braced core (no second primary structure: the hub carries services and its own struts, not the engines)'),
                cases=[
                    dict(case='symmetric thrust', note='four equal pickup loads; the thrust ring sees the WSI-1.1 cluster pattern'),
                    dict(case='differential thrust', note='1 %% pair differential: %.1f MN m, carried by the ring and core in bending (small)' % (
                        2*0.01*ship['thrust_N']/4*24*math.cos(math.radians(45))/1e6)),
                    dict(case='engine failure at 10 g', note='transient moment %.1f GN m until the pair-trip interlock acts (0.2 s); '
                                                              'design case for the thrust ring bending' % (3*F10/4*8.0/1e9)),
                    dict(case='emergency onset', note='smoothstep 20 s: DLF 1.02 on every pickup (FORTRESS)'),
                    dict(case='transients', note='per-engine thrust rise 1.4 s; the master clock staggers pair ignition'),
                    dict(case='vibration', note='four sources with independent ripple: the clock spreads their phases; the first cradle-ring '
                                                'mode stays an open check (needs the FE model)'),
                    dict(case='thermal expansion', note='hub-to-engine lithium trunks grow %.2f m from cold to hot: expansion loops and sliding '
                                                         'supports at the hub isolation blocks' % dl),
                    dict(case='isolation', note='each engine isolates at the hub (valves, breakers) and locally (fuel gating, field dump)'),
                    dict(case='damage tolerance', note='a lost trunnion bay: the engine stops; its diagonal partner is tripped; the other pair '
                                                       'flies on the remaining cradle paths'),
                    dict(case='restraints, compartments, burn stays', note='unchanged from FORTRESS-F (rings locked, stays set, vessels compartmented)'),
                    dict(case='MAT2', note='braced core in MAT2: FORTRESS net %.0f t (vs %.0f t)' % (
                        fda3.fortress_compact(fw, ship['departure_t'], mat2=True)['net_t'], fc['net_t']))])


def radiation_thermal(g, ex, radD, ship, base, ref):
    sp = fda3.split(); P = ship['fusion_W']; rad = sp['radiated']*P
    A3 = P3['concepts']['A']; gA = A3['geometry']
    rA = gA['radii']; aA = A3['field']['plasma_radius_m']; LA = A3['field']['plasma_length_m']
    lat_A = 2*math.pi*rA['lattice'][0]*LA; lat_D = 4*2*math.pi*g['radii']['lattice'][0]*g['plasma_length_m']
    cur_A = 2*math.pi*rA['tip']*LA; cur_D = 4*2*math.pi*g['radii']['tip']*g['plasma_length_m']
    # dose at the rings from four sources (same mission fusion energy, Phase III rule)
    E = ship['mission_fusion_J']; n_tot = E*sp['neutron']/(2.45*MEV); d = ref['stations_prod']['rings_x'][0]-0.5*sum(g['fusion_region_prod'])
    dist = math.hypot(d, g['pitch_m']-31.5)
    fl = n_tot/(4*math.pi*(dist*100)**2); unsh = fl*Q3['neutron_h_Sv_cm2']; att = Q3['dose_budget_Sv']*0.9/unsh
    return dict(
        evidence='THEORY (geometry, T^4) + this study\'s exposure MC + Phase III rules',
        ft12=dict(name='FT-12 shadowed lattice', lattice_surface_m2=dict(A=lat_A, D=lat_D), wall_flux_ratio_D_over_A=lat_A/lat_D,
                  verdict='Four lattices face the plasma with %.2f x the surface: the flux per m2 falls to %.2f of A, the hardware to keep cool '
                          'and renew grows by the same factor. FT-12 is unchanged per m2, larger in total.' % (lat_D/lat_A, lat_A/lat_D)),
        ft13=dict(name='FT-13 propellant curtain', curtain_area_m2=dict(A=cur_A, D=cur_D), column_ratio_D_over_A=cur_A/cur_D,
                  verdict='The same curtain flow spread over %.2f x the area gives %.2f of A\'s column density: each engine needs a richer '
                          'curtain for the same stopping (FT-13 harder per engine).' % (cur_D/cur_A, cur_A/cur_D)),
        ft15=dict(name='FT-15 refractory HOT', hot_T_needed_K=dict(A=P3['ship']['hot_T_needed_K'], D=ship['hot_T_needed_K']),
                  verdict='D needs %.0f K at 0.5 g (A %.0f K; FT-15 2,400 K, FD-S2b 2,600 K): the swept blade roots (%.0f %% of the HOT '
                          'area) and the heavier ship push it up.' % (ship['hot_T_needed_K'], P3['ship']['hot_T_needed_K'], 100*(1-J_CACHE['haf']))),
        combined=dict(in_sight=radD['in_sight_share'], groups=ex['groups'], gap_factor=radD['gap_factor_after_rims'],
                      phase3_gap_range=[680, 1470], verdict='D sits above the Phase III range: %.0f x. Not resolved; FT-12/13 carry it.' % radD['gap_factor_after_rims']),
        mutual=dict(adjacent=ex['groups']['adjacent'], diagonal=ex['groups']['diagonal'], hub=ex['groups']['hub'], blades=ex['groups']['hot_blades'],
                    note='the baffle core (kept) hides the diagonal engine; adjacent engines see each other\'s crowns, shields, loops and '
                         'cartridges at %.1f %% of the radiated power' % (100*ex['groups']['adjacent'])),
        crew_dose=dict(distance_m=dist, unshielded_Sv=unsh, attenuation_needed=att, LiH_m=math.log(1/att)/Q3['LiH_removal_per_cm']/100,
                       note='each engine\'s crew-grade shield core covers the ship cone from its own position; the dose is set by the mission '
                            'fusion energy, not by the number of engines'),
        per_engine_heat=dict(radiated_TW=rad/4/1e12, budget_GW=Q3['f_abs_canon']*P/4/1e9))


def register_reassessment(fcl, LD, Lsum, md, emg, ve_ledger):
    r5 = [r for r in fcl['rows'] if abs(r['a_g']-0.5) < 1e-9 and r['ve_case'] == 'ceiling'][0]
    r25 = [r for r in fcl['rows'] if abs(r['a_g']-0.25) < 1e-9 and r['ve_case'] == 'ceiling'][0]
    beta_D = fda3.beta_needed(J_CACHE['P_fus']/4, Q3['drive_budget_t']['core_field']*1e3/4, Q3['s_work_ft14b'])
    return [
        dict(id='FT-P3-01', name='Splayed magnetic distribution', verdict='UNNECESSARY in D (withdrawn for D, kept for A)',
             reason='each fusion region exhausts straight into its own nozzle; no plasma is carried between components'),
        dict(id='FT-P3-02', name='Compact drive specific mass', verdict='RECALCULATED for four engines',
             reason='at the D-He3 ceiling the district must weigh <= %.0f t at 0.5 g (D as calculated %.0f t: x%.1f lighter; A needed x2.7) and '
                    '<= %.0f t at 0.25 g (x%.1f; A x1.5)' % (r5['drive_allowance_t'], r5['concept_drive_t'], r5['specific_mass_factor_needed'],
                                                            r25['drive_allowance_t'], r25['specific_mass_factor_needed'])),
        dict(id='FT-P3-03', name='Shadow crown radiation-management assembly', verdict='ADAPTED to distributed form',
             reason='four forward shields and four local crowns replace one shield and one collar; rims at 3,000 K; the gap is %.0f x (A 1,000 x)'
                    % J_CACHE['gap']),
        dict(id='FT-P3-04', name='High-beta Fiji core', verdict='REASSESSED for local confinement',
             reason='beta 0.9 kept; four small columns (a %.2f m) store %.2f x the field of one (gap and fringe scale with surface); at the '
                    'allocation per engine (105 t) the beta needed is %s' % (LD['plasma']['radius_m'], LD['field_total_TJ']/J_CACHE['A_core_TJ'],
                                                                             'above 0.95 (not reachable)' if beta_D is None else f'{beta_D:.2f}')),
        dict(id='FT-P3-05', name='Mixing efficiency of the surge injector', verdict='KEPT per engine',
             reason='eta_mix >= 0.92 at 10 g per engine; each injector ring takes %.0f kg/s at %.0f MN' % (
                 [r for r in md['rows'] if r['regime'] == 'emergency 10 g' and r['mass_case'] == 'departure'][0]['flow_per_engine_kg_s'],
                 [r for r in md['rows'] if r['regime'] == 'emergency 10 g' and r['mass_case'] == 'departure'][0]['thrust_per_engine_MN'])),
        dict(id='FT-P3-06', name='Cruise exhaust-velocity uplift', verdict='LEDGER: theoretical ceiling vs realistic recoverable',
             reason='ceiling %.2f Mm/s (all fuel burnt, no added mass); canon fuel cycle with unburnt fuel exhausted %.2f Mm/s; with 95 %% fuel '
                    'recovery %.2f Mm/s; canon %.2f Mm/s' % (ve_ledger['rows'][0]['ve_Mm_s'], ve_ledger['rows'][2]['ve_Mm_s'],
                                                            ve_ledger['rows'][1]['ve_Mm_s'], ve_ledger['rows'][3]['ve_Mm_s']))]


def ve_ledger(base, s_phys, ship, fc_net):
    """FT-P3-06: fuel, propellant and directed-energy ledger. Per kg of reacted D-He3: directed energy eta*eps (eta canon 0.8 = charged
    share 0.865 x nozzle conversion 0.925); exhaust mass per kg reacted sets ve = sqrt(2 eta eps / m_ex)."""
    op = s_phys['physics']['operating_point']; eps = op['dhe3_specific_energy_J_kg']; eta = op['directed_efficiency']
    bu = op['burnup']; rec = op['recovery']; sp = fda3.split()
    canon_mex = 2*eta*eps/base['ve_m_s']**2
    cases = [('theoretical ceiling (burn-up 1, no added mass)', 1.0),
             ('canon burn-up %.2f, unburnt fuel recovered %.0f %%' % (bu, 100*rec), 1+(1/bu-1)*(1-rec)),
             ('canon burn-up %.2f, unburnt fuel exhausted' % bu, 1/bu),
             ('canon ve (implied exhaust mass per kg reacted)', canon_mex)]
    U = base['propellant_usable_t']; res = base['residual_t']; dv4 = 4*base['dv_per_burn_m_s']
    fixed = base['dry_t']-base['drive_package_t']
    rows = []
    for label, mex in cases:
        ve = math.sqrt(2*eta*eps/mex); R = math.exp(dv4/ve); dry_max = U/(R-1)-res
        rows.append(dict(case=label, exhaust_mass_per_reacted=mex, ve_Mm_s=ve/1e6, dry_max_t=dry_max,
                         district_allowance_t=dry_max-fixed-fc_net-(ship['ledger_t']['hot_upgrade_ft15'])-50.0))
    return dict(evidence='CANON operating point (eps, eta, burn-up, recovery) + THEORY', directed_chain=dict(
                    charged=sp['charged'], radiated=sp['radiated'], neutron=sp['neutron'], nozzle_conversion=eta/sp['charged'], directed=eta),
                rows=rows, realistic='realistic recoverable: %.2f Mm/s (canon burn-up, unburnt fuel leaves with the exhaust); %.2f Mm/s needs the '
                                     'unburnt fuel recovered from the exhaust stream (fiction)' % (rows[2]['ve_Mm_s'], rows[1]['ve_Mm_s']))


def maintenance_d(g, f301):
    seg_t = [r for r in f301['by_category'] if r['category'] == 'MAGNETIC_NOZZLE'][0]['drawn_mass_t']
    return dict(
        evidence='PROTOTYPE (F3-02 extension) + drawn masses as conservative handling masses',
        finding_F3_02='The MRU rails stop at WSI x -92.7 (prod %.1f); the propulsion district runs from prod -168.5 to -200.0' % (-92.7+fda3.DX),
        extension=dict(mru_rail_extension_m=(-92.7+fda3.DX)-(-168.49), route='MRU rail along the hull from WSI -92.7 to the thrust ring, then '
                       'the hub garage; four rail spurs out to each engine collar along the service trunks; the Vertex exchange rails on each cage'),
        levels=[
            dict(level='robotic inspection', what='crawlers on the cage exchange rails: loops, armour shoes, crown face, shield face, injector ring',
                 when='between burns, engine cold or at idle field'),
            dict(level='in-flight component replacement', what='loop cryostat segments (8 per loop), armour shoes, crown and shield face tiles, injector '
                 'ring segments, service-panel quick-disconnects', when='engine shut down and isolated; the diagonal partner pair may run'),
            dict(level='external access', what='EVA and drones at the collar, trunnions and panel; inside the cage only with the engine safed'),
            dict(level='heavy handling', what='the hub garage handling frame lifts up to segment and tile scale (drawn segment ~%.1f t)' % (seg_t/32)),
            dict(level='full engine replacement', what='shipyard or a station with a handling frame: the engine (%.0f t calculated) slides aft along '
                 'its axis after the trunnion pins and the panel are released; not in flight (no spare carried)' % J_CACHE['engine_t']),
            dict(level='shipyard only', what='Fiji lattice, seed rings, forward shield LiH body, crown LiH body, nozzle windings')],
        modular='Each engine is a removable module with one service panel and four pins; a failed engine is isolated and flown around (diagonal pair) '
                'until a yard; Concept A has one non-removable core whose failure stops the drive.',
        fixtures=['four handling posts per engine (Vertex)', 'cage exchange rails (Vertex)', 'hub garage handling frame (new)', 'MRU rail spurs (new)'],
        isolation='per-engine hub isolation (valves and breakers) and local safing (fuel gating, field dump) before any access')


def burn_stack_ops():
    return dict(evidence='IMPORTED human-acceleration (headline limits) + PROTOTYPE procedure; fictional limits are not medical fact',
                steps=[
                    ('preparation', 'Burn Watch called; engines at idle field; FD-S1 injectors primed; hub isolation valves open on all four branches'),
                    ('couches', 'crew to couches (refuge and ring couch bays); restraints; Burnmod readiness check for 10 g'),
                    ('orientation', 'ship turned to the burn attitude by differential throttling of the idle pair or RCS'),
                    ('spin-down and lock', 'rings stopped and locked (every burn), burn stays set, vessels compartmented'),
                    ('ignition', 'diagonal pair N1+N4, then N2+N3: thrust balanced at every step; master clock staggers the ripple phases'),
                    ('ramp', 'cruise to 1.5 g at 0.05 g/s; surge at 0.25 g/s; emergency smoothstep 20 s to 10 g'),
                    ('emergency', 'hold <= 60 s at 10 g on the four engines; any engine trip trips its diagonal partner (balanced pair, 5 g cap)'),
                    ('recovery', 'ramp down 20 s; injection stops; cruise resumes; crew rest and medical check; inspection of cage, crowns, pickups'),
                    ('return', 'rings unlocked and spun up after the drive is back at cruise and the Burn Watch stands down')],
                crew_limits=dict(natural_couch=dict(g_60s=9.6, g_1h=4.11, g_7d=1.84), stack_couch=dict(g_60s=18.01, g_1h=8.49, g_7d=5.16),
                                 natural_upright_7d=1.28, stack_upright=dict(g_1h=8.14, g_7d=2.85)))


def capability(ship, md, ft):
    """Drive, structural, crew and operational-authorization capability kept apart (brief)."""
    m = ship['departure_t']
    return [dict(regime=r, drive=d, structure=s_, crew=c, authorization=a) for r, d, s_, c, a in (
        ('cruise / ordinary 0.5 g', '%.2f g at departure, rising as mass falls' % ship['a_departure_g'], 'FORTRESS-F, 1.5 g design case',
         'unmodified crew, upright work (limit 1.28 g a week)', 'Burn Watch, routine'),
        ('high-performance 1.5 g', 'FD-S1 at constant jet power (ve %.0f km/s)' % [x for x in md['rows'] if x['regime'] == 'high-performance 1.5 g'][0]['ve_km_s'],
         'FORTRESS-F', 'couches (natural 1.84 g a week) or Burn Stack upright (2.85 g)', 'captain; up to 6 h per event (proposed)'),
        ('surge 3 g ~1 h', 'FD-S1', 'FORTRESS-F', 'natural couch 4.11 g for 1 h; upright needs the Burn Stack (8.14 g)', 'captain + Burn Watch'),
        ('emergency 10 g ~60 s', '4 engines at %.0f MN each; 3 engines cap 7.5 g; diagonal pair cap 5 g' % (10*G0*m*1e3/4/1e6),
         'FORTRESS-F 10 g with DLF 1.02 at departure mass', 'Burn Stack on couches (18 g for 60 s); natural crew limit 9.6 g: beyond it',
         'emergency only, any watch officer, logged; inspection before reuse'),
        ('Fortress-S (3 g for days)', 'not this drive: FD-S2 (12.7x specific power) stays a separate objective', '-', '-', '-'))]


def mission_profiles(base, ship, mi):
    """Mission-dependent profiles on the fixed WSI-1.1 tanks (no tank growth, return and reserves kept): the reserve (one emergency and
    one surge, integrated profiles) is held on every leg; the rest is spent on the burns."""
    ve = base['ve_m_s']; U = base['propellant_usable_t']; res = base['residual_t']; dry = ship['dry_t']; v1 = 0.016*C
    R_ = mi['reserve_t']; m_end = dry+res+R_; m0 = m_end+(U-R_)
    dv = ve*math.log(m0/m_end)
    out = []
    # one way: accelerate to v and brake at the target
    v_ow = min(v1, dv/2); out.append(dict(profile='one-way (2 burns)', v_c=[v_ow/C, v_ow/C], margin_dv_Mm_s=(dv-2*v_ow)/1e6,
                                          note='0.016 c out and braked, with the reserve held' if v_ow >= v1 else 'below 0.016 c'))
    out.append(dict(profile='round trip, 0.016 c out (4 burns)', v_c=[0.016, 0.016, max(0.0, (dv-2*v1)/2/C), max(0.0, (dv-2*v1)/2/C)],
                    margin_dv_Mm_s=0.0, note='outbound kept at the reference velocity; the return is slower'))
    out.append(dict(profile='round trip, symmetric (4 equal burns)', v_c=[dv/4/C]*4, margin_dv_Mm_s=0.0, note='every leg at the same speed'))
    ve4 = 4*base['dv_per_burn_m_s']/math.log(m0/m_end)
    out.append(dict(profile='four burns at 0.016 c (the reference mission)', v_c=[0.016]*4, margin_dv_Mm_s=None,
                    note='needs ve %.2f Mm/s at this dry mass (canon %.2f; ceiling %.2f) or a lighter ship: see ve_ledger and fictional_closure_D'
                         % (ve4/1e6, ve/1e6, mi['ve_ceiling_Mm_s'])))
    return dict(evidence='THEORY (rocket equation) on the fixed tanks', reserve_t=R_, mission_dv_Mm_s=dv/1e6, rows=out, ve_needed_four_burns_Mm_s=ve4/1e6)


J_CACHE = {}

# ---------------------------------------------------------------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------------------------------------------------------------

def run():
    setup_phase3_state()
    s, wsi = fda.load(); base = fda.baseline(s, wsi)
    ref = fda3.reference(base, wsi); fw = fda3.fortress(base)
    fda3._VE['ve'] = base['ve_m_s']
    shipA = P3['ship']
    P_A = shipA['fusion_W']
    env = envelope(ref)
    # pass 1: geometry at Concept A's fusion power (equal-power comparison), shields and crown designed by the same rules
    W1, L1 = core_field(P_A)
    scan = placement_scan(L1, ref)
    g = engine_geometry(L1, ref)
    sd = design_shields(g, ref, base)
    ch = sd['chosen'] or dict(R_outer_m=sd['trials'][-1]['R_outer_m'], sweep_m=sd['trials'][-1]['sweep_m'], blade_area_lost_share=0.0)
    g = engine_geometry(L1, ref, R_sh=ch['R_outer_m'], R_core=sd['r_core_m'], R_crown=sd['crown']['radius_m'], sweep=ch['sweep_m'])
    GEO.update(R_core=sd['r_core_m'], R_sh=ch['R_outer_m'], R_crown=sd['crown']['radius_m'], R_in=g['crown_inner_m'], areal=sd['areal_kg_m2'])
    hafD = 1-ch.get('blade_area_lost_share', 0.0)
    ex = exposure4(g, ref, n=240_000)
    radD = radiation4(g, ex, P_A)
    ex_v = exposure4(g, ref, n=120_000, vanes=True)
    vanes_sens = dict(with_crossfire_vanes=ex_v['groups'], without=ex['groups'],
                      verdict='removed: the production cross-fire vanes take %.1f %% of the radiated power to cut the neighbours\' share from '
                              '%.1f %% to %.1f %%' % (100*ex_v['groups']['crossfire_vanes'], 100*ex['groups']['neighbours'], 100*ex_v['groups']['neighbours']))
    # equal assumptions at Concept A's design point
    LA = ledger_A(P_A, shipA['departure_t']); LD = ledger_D(P_A, shipA['departure_t'])
    # each concept closed on its own ship (fixed point) at 0.5 g and 0.25 g
    ships = {}
    for a_g in (0.5, 0.25):
        sA = design_ship_with(base, fw, a_g, lambda P, m: ledger_A(P, m)['total_t'], P3['params']['hot_area_factor'])
        sD = design_ship_with(base, fw, a_g, drive_mass_D, hafD)
        ships[f'{a_g:g}g'] = dict(A=sA, D=sD)
    sD5 = ships['0.5g']['D']
    LD5 = ledger_D(sD5['fusion_W'], sD5['departure_t'])
    A3 = P3['concepts']['A']
    cmp_rows = dict(
        fusion_region=dict(A='one column on the axis', D='four columns, one per engine'),
        plasma_volume_m3=dict(A=A3['field']['plasma_volume_m3'], D=4*LD['plasma']['volume_m3']),
        plasma_radius_m=dict(A=A3['field']['plasma_radius_m'], D=LD['plasma']['radius_m']),
        plasma_length_m=dict(A=A3['field']['plasma_length_m'], D=LD['plasma']['length_m']),
        core_field_TJ=dict(A=LA['field_core_TJ'], D=LD['field_total_TJ']),
        plasma_transport_field_TJ=dict(A=LA['field_channels_TJ'], D=0.0),
        nozzle_field_TJ=dict(A=LA['field_nozzles_TJ'], D=4*LD['nozzle_field_each_TJ']),
        magnetic_total_TJ=dict(A=LA['field_core_TJ']+LA['field_channels_TJ']+LA['field_nozzles_TJ'], D=LD['field_total_TJ']+4*LD['nozzle_field_each_TJ']),
        drive_district_t=dict(A=LA['total_t'], D=LD['total_t']),
        in_sight_share=dict(A=A3['radiation']['in_sight_share'], D=radD['in_sight_share']),
        gap_factor=dict(A=A3['radiation']['gap_factor_after_rims'], D=radD['gap_factor_after_rims']),
        lattice_surface_m2=dict(A=2*math.pi*A3['geometry']['radii']['lattice'][0]*A3['field']['plasma_length_m'],
                                D=4*2*math.pi*g['radii']['lattice'][0]*g['plasma_length_m']),
        shield_and_crown_area_m2=dict(A=math.pi*(A3['geometry']['shield_radius_m']**2+A3['geometry']['collar_radius_m']**2),
                                      D=4*math.pi*(g['shield_radius_m']**2+g['crown_radius_m']**2-g['crown_inner_m']**2)),
        seed_field_charge_h_at_100MW=dict(A=LA['field_core_TJ']*1e12/100e6/3600, D=LD['field_each_TJ']*1e12/100e6/3600),
    )
    mass_factor = LD['total_t']/LA['total_t']; fabs_factor = radD['in_sight_share']/A3['radiation']['in_sight_share']
    f4 = f4_reconciliation(mass_factor, fabs_factor)
    f301 = f3_01(LD5)
    x_cg = 125.77+fda3.DX
    ft = fault_tolerance(10*G0*sD5['departure_t']*1e3/4, sD5['thrust_N'], sD5['departure_t'], x_cg, g['front_x']+g['local']['plasma'][0])
    J_CACHE.update(ledger=LD5, A_core_TJ=LA['field_core_TJ'], haf=hafD, gap=radD['gap_factor_after_rims'], P_fus=sD5['fusion_W'],
                   engine_t=LD5['engine_t'])
    md4 = fd_s1_modes(base, sD5)
    emg = emergency_ledger(base, sD5)
    md3 = fda3.modes(base, sD5)
    for r in md3['rows']:                       # the mission reserve takes the integrated profiles, not the hold-only values
        if r['mass_case'] == 'departure' and r['mode'] == 'emergency 10 g':
            r['propellant_t'] = emg['smoothstep_10g']['propellant_t']
        if r['mass_case'] == 'departure' and r['mode'] == 'surge 3 g':
            r['propellant_t'] = emg['surge_3g_1h']['propellant_t']
    mi = fda3.mission(base, sD5, md3)
    fcl = fictional_closure_with(base, sD5['fortress']['net_t'], mi['ve_ceiling_Mm_s']*1e6, drive_mass_D, hafD)
    vel = ve_ledger(base, s, sD5, sD5['fortress']['net_t'])
    ops = independent_ops(base, sD5, ft)
    fortD = fortress_d(base, sD5, fw, ft)
    rt = radiation_thermal(g, ex, radD, sD5, base, ref)
    maint = maintenance_d(g, f301)
    reg = register_reassessment(fcl, LD5, None, md4, emg, vel)
    cap = capability(sD5, md4, ft)
    profiles = mission_profiles(base, sD5, mi)
    out = dict(
        study='FDA Phase IV: Distributed Fiji Crown (Concept D)', version='CP3', brief='owner brief 2026-12-05 12:26Z',
        designation='"Distributed Fiji Crown" is an architectural designation for this study, not canon',
        canon_topology='one Fiji core -> four nozzles (LOCKED); D departs from it: owner decision, not a silent replacement',
        params=dict(Q, services_engine_total_t=ENG_SERV_T, hub_total_t=HUB_T), envelope=env,
        geometry=g, placement_scan=scan, shields=sd, exposure=ex, crossfire_vanes=vanes_sens, radiation=radD,
        equal_power=dict(P_fus_TW=P_A/1e12, departure_t=shipA['departure_t'], A=LA, D=LD, comparison=cmp_rows,
                         mass_factor_D_over_A=mass_factor, in_sight_factor_D_over_A=fabs_factor),
        ships={k: {c: dict(departure_t=v['departure_t'], dry_t=v['dry_t'], thrust_MN=v['thrust_N']/1e6, fusion_TW=v['fusion_W']/1e12,
                           jet_TW=v['jet_W']/1e12, hot_T_needed_K=v['hot_T_needed_K'], ledger_t=v['ledger_t'], four_burn_v_c=v['four_burn_v_c'],
                           a_end_g=v['a_end_g']) for c, v in d.items()} for k, d in ships.items()},
        ledger_D_design=LD5, f4=f4, f3_01=f301, fault_tolerance=ft, mission_D=mi, fictional_closure_D=fcl,
        modes=md4, emergency=emg, independent_ops=ops, fortress=fortD, radiation_thermal=rt, maintenance=maint, register=reg,
        ve_ledger=vel, capability=cap, burn_stack=burn_stack_ops(), mission_profiles=profiles,
        hot_area_factor_D=hafD)
    OUT.mkdir(exist_ok=True)
    h = hashlib.sha256()
    for p in (TASK/'fda.py', TASK/'phase2/fda2.py', TASK/'phase3/fda3.py', HERE/'fda4.py'):
        h.update(p.read_bytes())
    out['inputs_hash'] = h.hexdigest()[:16]
    (OUT/'fda4.json').write_text(json.dumps(out, indent=1, default=float))
    return out


def summary(o):
    g = o['geometry']; lo = g['local']
    print('geometry: plasma a %.2f Lp %.2f  x %.2f..%.2f prod; shield core r %.2f outer r %.1f sweep %.0f; crown r %.1f (in %.2f)' % (
        g['plasma_radius_m'], g['plasma_length_m'], *g['fusion_region_prod'], g['shield_core_radius_m'], g['shield_radius_m'], g['blade_sweep_m'],
        g['crown_radius_m'], g['crown_inner_m']))
    print('  loops', [(l['name'], round(l['x'], 2), l['r']) for l in lo['loops']], 'envelope', g['envelope_ok'])
    print('exposure groups', {k: round(v, 4) for k, v in o['exposure']['groups'].items()})
    print('exposure items', {k: round(v, 4) for k, v in o['exposure']['items'].items()})
    r = o['radiation']; print('radiation in sight %.3f gap drawn %.0f after rims %.0f' % (r['in_sight_share'], r['gap_factor_drawn'], r['gap_factor_after_rims']))
    e = o['equal_power']
    print('equal power %.0f TW: A %.0f t  D %.0f t  (x%.2f), in-sight x%.2f' % (e['P_fus_TW'], e['A']['total_t'], e['D']['total_t'], e['mass_factor_D_over_A'],
                                                                             e['in_sight_factor_D_over_A']))
    print('  D per engine', {k: round(v, 1) for k, v in e['D']['per_engine_t'].items()}, 'hub', e['D']['hub_t'])
    print('  A items', {k: round(v, 1) for k, v in e['A']['items_t'].items()})
    for k, v in e['comparison'].items():
        print('   ', k, v)
    for k, d in o['ships'].items():
        for c, v in d.items():
            print(f"  ship {k} {c}: dep {v['departure_t']:.0f} dry {v['dry_t']:.0f} F {v['thrust_MN']:.1f} MN fus {v['fusion_TW']:.0f} TW "
                  f"T {v['hot_T_needed_K']:.0f} K v4 {v['four_burn_v_c']:.4f} drive {v['ledger_t']['drive_district']:.0f}")
    for r in o['f4']['rows']:
        print('  F4', r['case'], {k: round(v, 3) for k, v in r['limit_g'].items()}, 'mf %.2f af %.2f' % (r['mass_factor'], r['f_abs_factor']))
    f = o['f3_01']; print('F3-01 drawn %.0f t/engine; calc TF %.0f; today %.0f' % (f['drawn_per_engine_t'], f['calculated_track_f_engine_t'], f['calculated_today_engine_t']))
    for r in f['by_category']:
        print('   ', r['category'], round(r['drawn_mass_t'], 1), round(r['envelope_full_density_t'], 1), r['d_owner'])
    for r in o['fault_tolerance']['rows']:
        print('  FT', r['mode'], r['note'])
    for c in o['mission_D']['cases']:
        print('  mission', c['case'], round(c['departure_t']), round(c['four_burn_v_c'], 4), round(c['return_c'], 4))
    for r in o['fictional_closure_D']['rows']:
        if r['ve_case'] == 'ceiling':
            print('  closure', r['a_g'], r['verdict'])
    for r in o['modes']['rows']:
        print(f"  mode {r['regime']:24s} {r['mass_case']:9s} a {r['accel_g']:5.2f} F/eng {r['thrust_per_engine_MN']:6.1f} MN ve {r['ve_km_s']:6.0f} "
              f"flow/eng {r['flow_per_engine_kg_s']:7.1f} prop {r['propellant_t'] or 0:6.0f} t")
    for k, v in o['emergency'].items():
        if isinstance(v, dict):
            print('  burn', k, {kk: (round(vv, 1) if isinstance(vv, float) else vv) for kk, vv in v.items()})
    print('  reserve', round(o['mission_D']['reserve_t']), [(r['profile'], [round(x, 4) for x in r['v_c']]) for r in o['mission_profiles']['rows']])
    print('  ', o['independent_ops']['trip_rule'])
    for r in o['ve_ledger']['rows']:
        print('  ve', r)
    for r in o['register']:
        print('  reg', r['id'], r['verdict'], '|', r['reason'])
    rt = o['radiation_thermal']; print('  ft12', rt['ft12']['verdict']); print('  ft13', rt['ft13']['verdict']); print('  ft15', rt['ft15']['verdict'])
    print('  dose', {k: v for k, v in rt['crew_dose'].items() if k != 'note'})
    print('  fortress', round(o['fortress']['net_t']), round(o['fortress']['net_A_t']), o['fortress']['pickups'])


if __name__ == '__main__':
    summary(run())
