"""DPA-3 (issue #48): deployable EYE turrets and the directional stern Dust Lance, pure pose and state module. Standard library only.
Variant, not canon.

    python3 lab/variants/eye-lance-modes/poses.py        writes results/dpa3.json and prints the headline (~10 s)

It builds the DPA-1 recommendations E1 (aft-of-Brow EYE turrets) and L1 (telescoping stern Lance), which the owner accepted as candidate
directions on 2026-12-10 (D3, D4), on the released production model, coordinated with the DPA-2 L4 exhaust poses (R1-R4). Nothing here
changes the production model. analyze.py (Blender) checks the poses against the built ship (sweep clearances, ray-cast lines of sight)
and writes results/dpa3_geometry.json; make_review.py draws them in VAR_DPA3 collections.

1. The EYE turret: four units at the EYE azimuths (45, 135, 225, 315 deg). A pylon on the Brow aft face carries a one-axis hinge 2.5 m
   aft of the rim; a 5 m arm swings the optical head through 180 deg in its own azimuth plane, from a stowed cradle behind the rim (inside
   the Brow shadow) to a deployed station outside the r 45 m silhouette. A two-axis gimbal points the head; an armoured lid closes its
   window. The optics are the released EYE telescopes moved, not new optics; their size, mass and FOV stay OPEN.
2. The stern Dust Lance: a four-stage telescoping mast on the cluster axis from the hub aft face with the forward Lance's 1.5 m
   replaceable tip cartridge. Its field zone is the canon forward-Lance rule mirrored (charged and ionised matter only; strength OPEN).
3. States, interlocks, fault and power-loss behaviour, and a coordination table with the DPA-2 L4 poses that keeps every subsystem on
   its own actuator, power feed and local safe state (no shared single-point failure).
4. Bounded evidence the geometry and existing models answer: mass bands, root loads at the braking start, first bending modes, plume
   clearances, window and body exposure on the dust-impacts rules (DPA-1 legs), and the residual gaps per flight state. No protection
   credit: the Science Baseline credits zero for the Lance field and the plume (FD-DPA-P effectiveness OPEN).

Every number carries a class: MODEL (read from the production model), SOURCE, THEORY, CANDIDATE (this variant's choice) or OPEN.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
sys.path.insert(0, str(ROOT / 'lab' / 'studies' / 'directional-protection'))

import model as D1  # noqa: E402  (DPA-1 study: ship geometry, single-leg segments, dust-impacts rules; read only)
import spec as spec_mod  # noqa: E402
import vertex_cluster as vc  # noqa: E402
import forward_shield as fs  # noqa: E402

P = D1.P
DPA1 = ROOT / 'lab' / 'studies' / 'directional-protection' / 'results' / 'dpa1.json'
DPA2 = ROOT / 'lab' / 'variants' / 'fiji-exhaust-modes' / 'results' / 'dpa2.json'
GEOM = HERE / 'results' / 'dpa3_geometry.json'
G0 = 9.80665
C = 299792458.0

# ---------- CANDIDATE choices of this variant (none is canon; each is listed in results['assumptions']) ----------------------------------
CAND = {
    'eye_azimuths_deg': ([45.0, 135.0, 225.0, 315.0], 'the released EYE facet azimuths F1-F4 (15 deg from the nearest Crown bays)'),
    'hinge_aft_of_rim_m': (2.5, 'hinge axis this far aft of the Brow rim aft face (DPA-1 stow offset)'),
    'hinge_r_m': (43.5, 'hinge radius: the arm sweeps from r 38.5 m (stowed, inside the Brow shadow) to r 48.5 m (deployed)'),
    'arm_len_m': (5.0, 'hinge to gimbal centre'),
    'head_radius_m': (1.6, 'optical head outer radius (2.5 m clear aperture plus tube, baffle and lid ring)'),
    'head_len_m': (4.0, 'optical head length along its pointing axis (window at the front end)'),
    'aperture_m': (2.5, 'clear aperture (the released EYE facet aperture, forward_defense eye wells)'),
    'pylon_radius_m': (0.45, 'pylon from the Brow aft face to the hinge (box section drawn as a tube)'),
    'arm_radius_m': (0.40, 'arm tube outer radius (CFRP, wall below)'),
    'arm_wall_m': (0.012, 'arm wall thickness'),
    't_swing_s': (90.0, 'arm swing through 180 deg (2 deg/s), engines off'),
    't_lid_s': (15.0, 'lid open or close'),
    't_point_s': (60.0, 'gimbal slew between the stowed and any pointing direction'),
    'lance_root_x_from_hub_aft_m': (0.0, 'Lance root on the cluster hub aft face (vertex_cluster stations hub_aft)'),
    'lance_stage_radii_m': ([0.70, 0.58, 0.46, 0.34], 'telescoping stage outer radii: inside the free axial lane (cluster lines start at r 0.82 m)'),
    'lance_stage_len_m': (6.0, 'length of each stage (the stowed mast is one stage long)'),
    'lance_wall_m': (0.015, 'stage wall thickness'),
    'lance_tip_m': (1.5, 'replaceable tip cartridge length (the forward Lance cartridge, forward_defense dust_lance geometry)'),
    'lance_tip_r_m': (0.25, 'tip cartridge radius (forward Lance tip radius)'),
    'lance_tip_margin_m': (0.01, 'deployed tip stops this far inside the released 390 m envelope'),
    'lance_dpa1_beyond_l4_m': (8.0, 'DPA-1 alternative: tip 8 m aft of the L4 faces (exceeds the envelope while deployed)'),
    't_lance_s': (120.0, 'Lance deploy or retract, engines off'),
    'head_mass_t': ((2.0, 6.0), 'moved EYE optical head with its gimbal (released telescope mass OPEN in canon); load and mode cases use the upper value'),
    'cfrp_rho': (1600.0, 'arm and pylon CFRP density, kg/m3'),
    'cfrp_E': (120e9, 'CFRP axial modulus, Pa (quasi-isotropic high-modulus lay-up)'),
    'lance_rho': (1800.0, 'Lance stage density, kg/m3 (C/C or CFRP class, non-magnetic)'),
    'cowl_areal_kg_m2': ((20.0, 40.0), 'stowed cradle cowl areal density (sacrificial bumper plus backing)'),
    'lid_areal_kg_m2': ((40.0, 80.0), 'armoured lid areal density'),
    'hinge_drive_t': ((0.3, 0.6), 'hinge drive, brake, stored-energy retract spring and two latches per turret'),
    'lance_drive_t': ((0.5, 1.0), 'Lance stage drives, brakes and latches'),
    'cowl_thickness_m': ([0.005, 0.020], 'cowl and lid face thickness screened (dust-impacts 5 mm PROTOTYPE skin and a 20 mm candidate)'),
    'exposure_au': ([5.0, 40.0, 100.0], 'distances for per-hour exposure of a deployed head at cruise'),
}


def cv(k):
    return CAND[k][0]


def _r(x, n=4):
    if isinstance(x, float):
        return round(x, n) if abs(x) >= 1e-3 or x == 0 else float('%.4g' % x)
    if isinstance(x, (list, tuple)):
        return [_r(v, n) for v in x]
    if isinstance(x, dict):
        return {k: _r(v, n) for k, v in x.items()}
    return x


# ---------- 1. EYE turret kinematics -------------------------------------------------------------------------------------------------
def brow_frame(s):
    g = D1.ship_geometry(s)
    return g


def turret_base(s, geo):
    rim = geo['brow']['rim_aft_x']
    return dict(rim_aft_x=rim, hinge_x=rim - cv('hinge_aft_of_rim_m'), hinge_r=cv('hinge_r_m'))


def head_pose(base, az_deg, hinge_deg, polar_deg, point_az_deg=None):
    """Head centre and pointing axis in the ship frame.
    hinge_deg: 0 stowed (arm pointing radially inward from the hinge), 180 deployed (outward); the arm swings aft through 90 (the head
    passes aft of the hinge, never forward through the Brow). polar_deg: pointing angle from +X (0 forward along the bow, 180 aft);
    point_az_deg: azimuth of the pointing about +X (default: the turret's own azimuth, i.e. outboard)."""
    a = math.radians(az_deg); ph = math.radians(hinge_deg)
    x = base['hinge_x'] - cv('arm_len_m') * math.sin(ph)
    r = base['hinge_r'] - cv('arm_len_m') * math.cos(ph)
    c = (x, r * math.cos(a), r * math.sin(a))
    pa = math.radians(az_deg if point_az_deg is None else point_az_deg); pp = math.radians(polar_deg)
    d = (math.cos(pp), math.sin(pp) * math.cos(pa), math.sin(pp) * math.sin(pa))
    return dict(centre=c, r=r, x=x, axis=d, window=tuple(c[i] + d[i] * cv('head_len_m') / 2 for i in range(3)))


EYE_STATES = [  # id, hinge, polar (from +X), lid, note
    dict(id='STOWED', hinge_deg=0.0, polar_deg=180.0, lid='CLOSED', arm='LATCHED', note='head in the cradle behind the rim, window aft '
         'under the armoured lid, cowl outboard and aft. Default and safe state; docking, EVA, acceleration, flip.'),
    dict(id='DEPLOYING', hinge_deg=90.0, polar_deg=180.0, lid='CLOSED', arm='FREE', note='arm swinging aft of the hinge (engines off).'),
    dict(id='FORWARD', hinge_deg=180.0, polar_deg=0.0, lid='OPEN', arm='LATCHED', note='bow-first survey along the velocity, outside the '
         'Brow shadow (r 48.5 m). Lid opens only in a budgeted window (thin dust, short dwell).'),
    dict(id='AFT', hinge_deg=180.0, polar_deg=180.0, lid='OPEN', arm='LATCHED', note='looking aft along body -X. While the engines burn '
         'the plumes fill the view along the axis; useful engines off, or bow first toward the departure side.'),
    dict(id='OFF_AXIS', hinge_deg=180.0, polar_deg=145.0, lid='OPEN', arm='LATCHED', note='braking (engine first) survey outside the '
         'plume exclusion cone: 35 deg off the velocity, outboard. The pointing is any direction the line-of-sight map shows clear.'),
    dict(id='FAULT_HELD', hinge_deg=180.0, polar_deg=90.0, lid='CLOSED', arm='BRAKED', note='arm cannot retract: brake holds, lid '
         'spring-closes, the head slews edge-on (pointing radially outboard) so neither stream sees the window; recovery by EVA drone.'),
    dict(id='POWER_LOSS', hinge_deg=0.0, polar_deg=180.0, lid='CLOSED', arm='LATCHED', note='stored-energy spring retracts the arm to the '
         'cradle and the lid spring-closes; the stow latch engages passively. Same end pose as STOWED.'),
]

LANCE_STATES = [
    dict(id='STOWED', ext=0.0, field='OFF', mast='LATCHED', note='one stage long on the hub aft face; docking, EVA, engine removal, service.'),
    dict(id='DEPLOYING', ext=0.5, field='OFF', mast='FREE', note='stages run out, engines off (flip window).'),
    dict(id='DEPLOYED', ext=1.0, field='STANDBY', mast='LATCHED', note='full length, latched; field coils at standby.'),
    dict(id='FIELD_ON', ext=1.0, field='ON', mast='LATCHED', note='braking (engine first): pre-energised elongated field zone around and '
         'behind the tip. Acts on charged and ionised matter only (canon boundary, LOCKED); strength OPEN (OD-018).'),
    dict(id='FAULT_HELD', ext=0.5, field='OFF', mast='BRAKED', note='a stage jams: brakes hold the mast where it is; field off. The '
         'engines may burn (the mast stays on axis, in tension).'),
    dict(id='POWER_LOSS', ext=None, field='DECAYING', mast='BRAKED', note='brakes engage, the field decays (stored energy OPEN); no '
         'uncommanded motion. Retraction waits for power.'),
]

EYE_INTERLOCKS = [
    'Arm swings only with the engines off (flip window, coast, or at rest); the gimbal may slew under thrust.',
    'Arm latched at a station (0 or 180 deg) before any burn; lid open only with the arm latched at 180 deg.',
    'Stored-energy retract and spring-closed lid on loss of power or command (fail-closed, fail-stowed).',
    'No more than two turrets deployed at once outside budgeted survey windows (the open-window exposure of DPA-1 section 6).',
    'Docking, EVA near the Brow and Crown engagement sectors: arm STOWED (the deployed head is outside the r 45 m silhouette).',
]
LANCE_INTERLOCKS = [
    'Mast moves only with the engines off; latched at a station before thrust. Under thrust the mast hangs aft in tension.',
    'Field ON only with the mast DEPLOYED and latched; no field in DOCKED or EVA (canon forward-Lance field states).',
    'Engine removal, MRU work at the hub and docking: STOWED.',
]


def turret_table(s, geo):
    base = turret_base(s, geo)
    rows = {}
    for st in EYE_STATES:
        rows[st['id']] = [dict(az=az, **{k: v for k, v in head_pose(base, az, st['hinge_deg'], st['polar_deg']).items()})
                          for az in cv('eye_azimuths_deg')]
    sweep = []
    for k in range(0, 181, 15):
        h = head_pose(base, 45.0, float(k), 180.0)
        sweep.append(dict(hinge_deg=k, x=h['x'], r=h['r']))
    hd = cv('head_radius_m')
    stowed = rows['STOWED'][0]; dep = rows['FORWARD'][0]
    return dict(base=base, poses=rows, sweep=sweep,
                stowed=dict(r=stowed['r'], x=stowed['x'], r_in=stowed['r'] - hd, r_out=stowed['r'] + hd,
                            inside_brow_shadow=stowed['r'] + hd < geo['brow']['radius'],
                            fwd_end_x=stowed['x'] + cv('head_len_m') / 2, aft_of_rim_m=geo['brow']['rim_aft_x'] - (stowed['x'] + cv('head_len_m') / 2)),
                deployed=dict(r=dep['r'], x=dep['x'], window_inner_edge_r=dep['r'] - cv('aperture_m') / 2,
                              rim_clear_m=dep['r'] - cv('aperture_m') / 2 - geo['brow']['radius'],
                              outside_silhouette_m=dep['r'] + hd - geo['brow']['radius']),
                attach='pylon on the Brow aft face at r 43.5 m, under Crown housing partition 02/05/08/11 (ribs at the EYE azimuths) and outboard '
                       'of the EYE spoke node (Alt_EyeN_Spoke_out_aft, r 38.9 m): the load path into the Brow rear truss (MODEL names)',
                services='power and data along the pylon; optical head swap via a radial guide from the cradle to the H02 hand-off station '
                         '(Eye_Service_FN_Handoff_Station, r 27.2 m): about 11 m, a CANDIDATE extension of the H02 raceway')


# ---------- 2. stern Dust Lance -------------------------------------------------------------------------------------------------------
def lance_table(s, geo):
    st = vc.stations(s)
    root = st['hub_aft'] + cv('lance_root_x_from_hub_aft_m')
    env_aft = geo['overall']['fwd_x'] - geo['overall']['envelope_m']
    tip_target = env_aft + cv('lance_tip_margin_m')
    n = len(cv('lance_stage_radii_m')); L = cv('lance_stage_len_m'); tip = cv('lance_tip_m')
    stowed_len = L + tip
    deployed_len = root - tip_target
    ext_per_stage = (deployed_len - stowed_len) / (n - 1)
    overlap = L - ext_per_stage
    l4 = geo['overall']['aft_x']
    dpa1_tip = l4 - cv('lance_dpa1_beyond_l4_m')
    stages = []
    for i, r in enumerate(cv('lance_stage_radii_m')):
        stages.append(dict(stage=i + 1, r=r, len=L, aft_stowed=root - L, aft_deployed=root - L - i * ext_per_stage))
    d2 = json.loads(DPA2.read_text())
    # plume clearance: wide cone of N1 from its L4 plane (DPA-2 WIDE pose), nearest point to the axis at the tip plane
    cl = {}
    for mode in ('NARROW', 'WIDE'):
        p = d2['poses'][mode]
        th = math.radians(p['theta_deg']); r0 = D1.cv('plume_r0_m'); e = p['engines'][0]
        c0 = e['l4_centre']; ax = e['exhaust_dir']
        rc = math.hypot(c0[1], c0[2]); cant = math.atan2(math.hypot(ax[1], ax[2]), -ax[0])
        out = []
        for name, x in (('lance tip (in envelope)', tip_target), ('lance tip (DPA-1 8 m)', dpa1_tip)):
            z = max(c0[0] - x, 0.0)
            inner = rc + z * math.tan(cant) - (r0 + z * math.tan(th))
            out.append(dict(at=name, x=x, aft_of_l4_m=z, plume_inner_edge_r=inner, clear_of_lance_m=inner - cv('lance_tip_r_m')))
        z_axis = (rc - r0) / (math.tan(th) - math.tan(cant))
        cl[mode] = dict(theta_deg=p['theta_deg'], rows=out, plume_reaches_axis_aft_of_l4_m=z_axis)
    rem = vc.removal_sweep(s)
    return dict(root_x=root, stowed_tip_x=root - stowed_len, deployed_tip_x=tip_target, stowed_len_m=stowed_len, deployed_len_m=deployed_len,
                ext_per_stage_m=ext_per_stage, stage_overlap_m=overlap, overlap_frac=overlap / L, stages=stages,
                envelope_aft_x=env_aft, l4_aft_x_narrow=l4, l4_aft_x_wide=l4 + d2['stroke']['wide_m'],
                standoff_narrow_m=l4 - tip_target, standoff_wide_m=l4 + d2['stroke']['wide_m'] - tip_target,
                dpa1_alternative=dict(tip_x=dpa1_tip, length_m=root - dpa1_tip, beyond_envelope_m=env_aft - dpa1_tip,
                                      standoff_narrow_m=l4 - dpa1_tip, standoff_wide_m=l4 + d2['stroke']['wide_m'] - dpa1_tip,
                                      note='DPA-1 L1 length; outside the released 390 m envelope by this much while deployed (owner question Q2)'),
                lane=dict(free_radius_m=0.82, engine_inner_edge_r=geo['engines'][0]['exit_r'] - geo['engine_envelope_r'],
                          note='the cluster trunks start at r 0.82 m on the axis forward of the hub aft face; aft of it the lane is empty to the '
                               'engine envelopes (MODEL, analyze.py)'),
                plume=cl,
                removal=dict(engine_passage_r=rem['passage_radius'], axis_offset_m=geo['pitch_radius_m'], clear_m=geo['pitch_radius_m'] - rem['passage_radius'] - cv('lance_stage_radii_m')[0],
                             note='each engine leaves aft along its own axis at r 24 m; the mast on the cluster axis is outside every removal passage. '
                                  'STOWED for removal anyway (the MRU works at the hub).'),
                comms='the aft HGA, optical terminal and beacons sit at r 5.6-10.9 m (x -168 to -172); a parallel aft beam from them clears the '
                      'mast (r <= 0.7 m)',
                field='elongated axial zone around and behind the tip (canon forward-Lance topology mirrored). Strength, coils, power and the '
                      'ionisation that would make neutral grains respond are OPEN (OD-018); neutral dust is not diverted (LOCKED).')


# ---------- 3. bounded mass, loads and modes --------------------------------------------------------------------------------------------
def mass_loads(s, geo, tur, lan, d1):
    lo_h, hi_h = cv('head_mass_t')
    arm_m = 2 * math.pi * cv('arm_radius_m') * cv('arm_wall_m') * cv('arm_len_m') * cv('cfrp_rho') / 1e3
    pylon_len = cv('hinge_aft_of_rim_m')
    pylon_m = 2 * math.pi * cv('pylon_radius_m') * cv('arm_wall_m') * pylon_len * cv('cfrp_rho') / 1e3
    hr, hl = cv('head_radius_m') + 0.2, cv('head_len_m') + 0.4
    cowl_A = 2 * math.pi * hr * hl * 0.5 + math.pi * hr ** 2       # outboard half of the cradle plus its aft end
    lid_A = math.pi * cv('head_radius_m') ** 2
    per = []
    for k in (0, 1):
        per.append(arm_m + pylon_m + cv('hinge_drive_t')[k] + cowl_A * cv('cowl_areal_kg_m2')[k] / 1e3 + lid_A * cv('lid_areal_kg_m2')[k] / 1e3)
    stg = sum(2 * math.pi * r * cv('lance_wall_m') * cv('lance_stage_len_m') * cv('lance_rho') for r in cv('lance_stage_radii_m')) / 1e3
    tipm = math.pi * cv('lance_tip_r_m') ** 2 * cv('lance_tip_m') * cv('lance_rho') / 1e3 * 0.5
    lance = [stg + tipm + cv('lance_drive_t')[k] for k in (0, 1)]
    tot = [4 * per[k] + lance[k] for k in (0, 1)]
    dvdt = d1['mass_sensitivity']['dv_c_per_t']
    g_brake = d1['plume']['braking']['NARROW']['accel_start_g']
    a = g_brake * G0
    M = hi_h * 1e3
    root_moment = M * a * cv('arm_len_m') + arm_m * 1e3 * a * cv('arm_len_m') / 2     # deployed arm radial, thrust along +X
    E = cv('cfrp_E'); I_arm = math.pi * cv('arm_radius_m') ** 3 * cv('arm_wall_m')
    k_arm = 3 * E * I_arm / cv('arm_len_m') ** 3
    f_arm = math.sqrt(k_arm / (M + 0.24 * arm_m * 1e3)) / (2 * math.pi)
    sigma = root_moment * cv('arm_radius_m') / I_arm
    # stored-energy retract under braking thrust: gravity-like moment about the hinge at the worst arm angle (arm along -X... radial)
    spring = M * a * cv('arm_len_m')
    rmin = cv('lance_stage_radii_m')[-1]
    I_l = math.pi * rmin ** 3 * cv('lance_wall_m')
    mu = stg * 1e3 / lan['deployed_len_m']
    Ll = lan['deployed_len_m']
    f_l = (1.875 ** 2 / (2 * math.pi)) * math.sqrt(E * I_l / (mu * Ll ** 4))
    tension = (stg + tipm) * 1e3 * a
    return dict(
        turret=dict(arm_t=arm_m, pylon_t=pylon_m, cowl_m2=cowl_A, lid_m2=lid_A, per_turret_t=per, head_t=[lo_h, hi_h],
                    note='added mechanism per turret (pylon, arm, hinge drive and latches, cradle cowl, lid). The optical head is the released EYE '
                         'telescope moved out of its well, not added; while the wells are kept for review the optics would be duplicated'),
        lance=dict(stages_t=stg, tip_t=tipm, total_t=lance, note='mast, tip cartridge and drives; field coils and their power OPEN (OD-018)'),
        total_t=tot, dpa1_band_t=d1['mass_sensitivity']['band_t'],
        four_burn_dv_c=[dvdt * m for m in tot],
        loads=dict(braking_start_g=g_brake, root_moment_kNm=root_moment / 1e3, arm_root_stress_MPa=sigma / 1e6, retract_spring_kNm=spring / 1e3,
                   lance_tension_kN=tension / 1e3, note='DPA-1 narrow braking start (the highest braking acceleration). Thrust is along +X: the '
                   'deployed arm (radial) bends; the Lance hangs aft and is in tension, never in compression, whenever an engine burns'),
        modes=dict(arm_f1_Hz=f_arm, lance_f1_Hz=f_l, note='Euler-Bernoulli cantilevers (arm with the upper head mass at the tip; Lance with its '
                   'thinnest stage over the whole length, a lower bound). Attitude control bandwidth and the pointing jitter budget are OPEN'))


# ---------- 4. exposure on the dust-impacts rules (no protection credit) -----------------------------------------------------------
def exposure(s, geo, d1):
    ship = D1.fiji_ship()
    V = D1.V_CRUISE
    rows = []
    hd = cv('head_radius_m')
    # deployed head bow first: window (lid open) and body ring + arm in the stream, per hour at cruise
    A_win = 4 * math.pi * (cv('aperture_m') / 2) ** 2
    A_body = 4 * (math.pi * (hd ** 2 - (cv('aperture_m') / 2) ** 2) + 2 * cv('arm_radius_m') * cv('arm_len_m') + hd * 2 * hd * 0.0)
    for case in ('LOW', 'NOMINAL', 'HIGH'):
        k = P.K_CRATER[case]
        for r in cv('exposure_au'):
            for name, A, E in (('four open windows', A_win, D1.cv('optic_fail_J')), ('four head rings and arms, 5 mm', A_body, P.perforation_energy(0.005, k)),
                               ('four head rings and arms, 20 mm', A_body, P.perforation_energy(0.020, k))):
                m = 2 * E / V ** 2
                n = sum(P.N_pop(m, r, P.E.CASE[case])[p] for p in P.POPS)
                rows.append(dict(case=case, r_AU=r, item=name, area_m2=A, fail_J=E, per_hour=A * n * V * 3600.0))
    # stowed cowls lead engine first in braking (the Brow aft face is part of the stern disc): per braking burn, inbound and outbound
    hr = hd + 0.2
    A_cowl = 4 * math.pi * hr ** 2
    burns = []
    for case in ('NOMINAL', 'HIGH'):
        k = P.K_CRATER[case]
        for leg, kw in (('outbound', {}), ('inbound', dict(inbound=True))):
            segs, meta = D1.single_leg(ship, **kw)
            for t in cv('cowl_thickness_m'):
                item = P.lead_item(f'four stowed cowls, {t * 1000:.0f} mm', A_cowl)
                n, _ = P.events(item, segs, P.perforation_energy(t, k), case, by_phase=True)
                burns.append(dict(case=case, leg=leg, thickness_m=t, area_m2=A_cowl, events=n))
    lance_A = math.pi * cv('lance_tip_r_m') ** 2
    return dict(deployed_per_hour=rows, stowed_braking=burns, lance_tip_area_m2=lance_A,
                note='Science Baseline: no field, plume, Crown or veil credit. The cowls stand in the stern disc during braking; the tip '
                     'cartridge is the Lance\'s sacrificial first-contact surface and is replaced like the forward one')


# ---------- 5. coordination, single-point failures, gaps --------------------------------------------------------------------------
SUBSYSTEMS = [
    dict(id='L4 carriages (DPA-2)', actuator='strut drives and eight latch pins per engine', power='engine service panel feed (per engine)',
         controller='engine controller', safe_state='NARROW_LATCHED: pins spring-engage, struts brake'),
    dict(id='EYE turrets (E1)', actuator='hinge drive, gimbal, lid per turret', power='Brow distribution (forward bus), one feed per turret',
         controller='EYE controller, one per turret', safe_state='STOWED by stored-energy spring; lid spring-closed'),
    dict(id='Stern Dust Lance (L1)', actuator='stage drives and brakes; field coils', power='aft bus from the cluster power bay (L1 bus)',
         controller='Lance controller', safe_state='mast braked where it is, field off'),
    dict(id='Forward Lance and Crown (released)', actuator='released', power='Brow distribution', controller='forward defense',
         safe_state='canon field states'),
]
SPF = [  # failure, what is lost, what continues
    ('One engine lost (diagonal pair safed)', 'half the plume cover (FD-DPA-P OPEN); braking time x2', 'EYE turrets, the stern Lance (its own aft bus), '
     'the other two L4 carriages'),
    ('Loss of the aft bus', 'stern Lance drive and field (mast braked, field decays)', 'L4 carriages on their engine feeds; EYE turrets on the forward bus'),
    ('Loss of the forward bus', 'EYE turrets (they retract on stored energy) and the forward Lance field', 'stern Lance, L4 carriages, engines'),
    ('Ship-wide power loss', 'every drive and field', 'nothing moves uncommanded: L4 pins and struts hold, turrets spring-stow, Lance brakes; '
     'only passive protection remains'),
    ('Turret arm jam deployed', 'that turret (FAULT_HELD, lid closed, edge-on)', 'the other three turrets; burns may proceed'),
    ('Lance stage jam', 'Lance length (FAULT_HELD); field off', 'turrets, L4, engines; the mast stays on axis in tension'),
    ('Protection-state controller lost', 'coordination', 'each subsystem holds its last latched state and its own local interlocks'),
]


def gaps(d1):
    nom = d1['dust']['NOMINAL']['legs']
    return [
        dict(state='ACCELERATION / COAST (bow first)', observation='FORWARD turrets see along the velocity outside the Brow shadow; Brow wells too',
             gap='deployed heads stand outside the Brow shadow; open windows take DPA-1 rates (10-13 grains >100 J per hour at 5-40 AU, NOMINAL)'),
        dict(state='FLIP (broadside, engines off)', observation='turrets STOWED; Lance deploying', gap='whole side exposed (DPA-1); no observation '
             'along the turning velocity except from the Brow wells while the bow still leads'),
        dict(state='BRAKING (engine first)', observation='turrets OFF_AXIS outside the plume exclusion cone; never along the velocity while burning',
             gap=f"leading stern disc: {nom['inbound']['engine_fronts']['events']:.0f} engine-front and {nom['inbound']['stern_disc']['events']:.0f} "
                 f"stern-disc breaches inbound to 1 AU (NOMINAL), {nom['nominal']['engine_fronts']['events']:.1f} and "
                 f"{nom['nominal']['stern_disc']['events']:.1f} outbound; Lance field and plume credited zero"),
        dict(state='ENGINE-OUT braking', observation='the exclusion cone narrows to the lit pair', gap=f"braking path x2: "
             f"{nom['inbound_engine_out_pair']['engine_fronts']['events']:.0f} / {nom['inbound_engine_out_pair']['stern_disc']['events']:.0f} inbound"),
        dict(state='POWER LOSS', observation='none (turrets stowed, lids closed)', gap='Science Baseline exposure only; Lance field decays'),
    ]


# ---------- 6. replay / protection state (shared by make_review.py, render_review.py, make_film.py; reusable by DPA-4/DPA-5) ----------
FPS = 24
PHASES = [  # (first, last, phase, caption)
    (1, 36, 'ACCELERATION', 'ACCELERATION, bow first. EYE turrets STOWED behind the Brow rim, lids closed. Stern Lance STOWED. L4 NARROW.'),
    (37, 60, 'COAST: DEPLOY F1', 'COAST, engines off. Turret F1 swings out past the rim (180 deg, 90 s), outside the Brow shadow.'),
    (61, 84, 'COAST: FORWARD SURVEY', 'FORWARD survey: F1 lid open, looking along the velocity (+X). Exposed: budgeted window only.'),
    (85, 100, 'COAST: STOW', 'Lid closes, F1 swings back into its cradle. Turrets stow before the flip.'),
    (101, 148, 'FLIP', 'FLIP, engines off (300 s). Velocity turns in the body frame. Stern Lance runs out to {lance_len:.1f} m; L4 to WIDE (DPA-2); F1/F2 swing out last.'),
    (149, 172, 'BRAKING', 'BRAKING, engine first: thrust +X, velocity -X. Lance field ON (strength OPEN, no credit). F1/F2 latched out; lids open.'),
    (173, 220, 'BRAKING: OFF-AXIS', 'F1/F2 look 35 deg off the velocity, outside the plume cone. Along the velocity: blind while the engines burn.'),
    (221, 244, 'FAULT: POWER LOSS', 'FAULT: aft and forward buses lost. Turrets spring-stow, lids close; Lance brakes and its field decays.'),
    (245, 268, 'ENGINE-OUT', 'ENGINE-OUT: N1 and N4 safed, N2/N3 brake wide. Lance and turrets keep their own feeds: no shared failure.'),
    (269, 290, 'SAFE', 'SAFE for docking, EVA and service: turrets STOWED, Lance STOWED, L4 NARROW. The released Brow wells are unchanged.'),
]
FLIP = (101, 148)


def _ease(u):
    u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


def eye_at(j, f):
    """(hinge_deg, polar_deg, point_az_offset_deg, lid) of turret j (0..3 = F1..F4) at frame f."""
    if j == 0 and 37 <= f <= 100:
        if f <= 60:
            return 180.0 * _ease((f - 37) / 23), 180.0 - 180.0 * _ease((f - 50) / 10), 0.0, 'CLOSED'
        if f <= 84:
            return 180.0, 0.0, 0.0, 'OPEN' if f >= 63 else 'CLOSED'
        return 180.0 - 180.0 * _ease((f - 88) / 12), 180.0 * _ease((f - 85) / 6), 0.0, 'CLOSED'
    if j in (0, 1) and 120 <= f <= 244:              # deploy at the end of the flip (engines off), braking survey, power-loss stow
        if f <= 146:
            return 180.0 * _ease((f - 120) / 24), 180.0 - 35.0 * _ease((f - 136) / 10), 0.0, 'CLOSED'
        if f <= 220:
            return 180.0, 145.0, 0.0, 'OPEN' if f >= 158 else 'CLOSED'
        return 180.0 - 180.0 * _ease((f - 223) / 18), 145.0 + 35.0 * _ease((f - 221) / 4), 0.0, 'CLOSED'
    return 0.0, 180.0, 0.0, 'CLOSED'


def lance_at(f):
    if f < 105:
        return 0.0, 'OFF'
    if f <= 140:
        return _ease((f - 105) / 35), 'OFF'
    if f <= 148:
        return 1.0, 'STANDBY'
    if f <= 220:
        return 1.0, 'ON'
    if f <= 268:
        return 1.0, 'OFF'
    return 1.0 - _ease((f - 269) / 18), 'OFF'


def plume_at(e, f):
    if f <= 36:
        return 'NARROW'
    if 149 <= f <= 220:
        return 'WIDE'
    if 245 <= f <= 268:
        return 'WIDE' if e in ('N2', 'N3') else 'OFF'
    return 'OFF'


def l4_at(f):
    """DPA-2 carriage position (0 NARROW, 1 WIDE) on this timeline: moves in the flip, back for the safe state."""
    if f < 110:
        return 0.0
    if f <= 140:
        return _ease((f - 110) / 30)
    if f <= 268:
        return 1.0
    return 1.0 - _ease((f - 269) / 18)


def velocity_angle_at(f):
    if f <= FLIP[0]:
        return 0.0
    if f >= FLIP[1]:
        return 180.0
    return 180.0 * _ease((f - FLIP[0]) / (FLIP[1] - FLIP[0]))


def phase_at(f):
    return next((ph for f0, f1, ph, _ in PHASES if f0 <= f <= f1), None)


def attitude_at(f):
    a = velocity_angle_at(f)
    return 'BOW_FIRST' if a < 45 else ('ENGINE_FIRST' if a > 135 else 'BROADSIDE')


KEYFRAMES = sorted(set(range(1, 291, 2)) | {f for f0, f1, _, _ in PHASES for f in (f0, f1)})


def replay(lance_len):
    rows = []
    for f in KEYFRAMES:
        va = velocity_angle_at(f); th = any(plume_at(e, f) != 'OFF' for e in ('N1', 'N2', 'N3', 'N4'))
        rows.append(dict(frame=f, phase=phase_at(f), attitude=attitude_at(f), velocity_body=[math.cos(math.radians(va)), math.sin(math.radians(va)), 0.0],
                         incoming_dust_body=[-math.cos(math.radians(va)), -math.sin(math.radians(va)), 0.0],
                         thrust_on_ship=[1.0, 0.0, 0.0] if th else None,
                         l4_stroke_frac=l4_at(f), plumes={e: plume_at(e, f) for e in ('N1', 'N2', 'N3', 'N4')},
                         eye={f'F{j + 1}': dict(zip(('hinge_deg', 'polar_deg', 'point_az_offset_deg', 'lid'), eye_at(j, f))) for j in range(4)},
                         lance=dict(zip(('extension_frac', 'field'), lance_at(f)))))
    return dict(fps=FPS, frames=[1, PHASES[-1][1]], phases=[dict(first=a, last=b, phase=p, caption=c.format(lance_len=lance_len)) for a, b, p, c in PHASES],
                keyframes=rows, time_compression='coast hours, the 300 s flip and 17-day braking shown in seconds (DISPLAY timeline, not a mission clock)',
                note='PROTECTION_STATE rows for DPA-4: three separate vectors (body axis +X, thrust on the ship, velocity/incoming dust) plus every '
                     'subsystem state; DPA-4 replaces the frame clock with mission time')


def inputs_hash():
    h = hashlib.sha256()
    for p in [ROOT / 'src/wayfarer/vertex_cluster.py', ROOT / 'src/wayfarer/forward_shield.py', ROOT / 'data/wayfarer_3d.toml', DPA1, DPA2, Path(__file__)]:
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def build():
    s = spec_mod.load()[0]
    geo = D1.ship_geometry(s)
    d1 = json.loads(DPA1.read_text()); d2 = json.loads(DPA2.read_text())
    tur = turret_table(s, geo)
    lan = lance_table(s, geo)
    ml = mass_loads(s, geo, tur, lan, d1)
    out = dict(
        variant='DPA-3 deployable EYE turrets and directional stern Dust Lance (issue #48, program #45)',
        status='CANDIDATE (lab variant; no production change)', inputs_hash=inputs_hash(), dpa1_inputs_hash=d1['inputs_hash'], dpa2_inputs_hash=d2['inputs_hash'],
        model_base=d1['model_base'],
        assumptions={k: dict(value=v[0], note=v[1], cls='CANDIDATE') for k, v in CAND.items()},
        ship=dict(brow=geo['brow'], eye_wells=geo['eye'], overall=geo['overall'], blades=geo['blades'], rings=geo['rings'], cls='MODEL'),
        turret=tur, eye_states=EYE_STATES, eye_interlocks=EYE_INTERLOCKS,
        lance=lan, lance_states=LANCE_STATES, lance_interlocks=LANCE_INTERLOCKS,
        mass_loads=ml, exposure=exposure(s, geo, d1),
        coordination=dict(subsystems=SUBSYSTEMS, single_point=[dict(failure=a, lost=b, continues=c) for a, b, c in SPF],
                          rule='Coordinated by the protection state, never by shared hardware: each subsystem has its own actuator, feed, controller '
                               'and passive safe state, and holds its last latched state if the coordinator is lost.'),
        gaps=gaps(d1), replay=replay(lan['deployed_len_m']),
        interfaces=dict(
            EYE_TURRET_0j=dict(azimuths_deg=cv('eye_azimuths_deg'), states=[x['id'] for x in EYE_STATES], fields=['hinge_deg', 'polar_deg',
                               'point_az_deg', 'lid', 'arm_latch'], hinge_range_deg=[0, 180], stations_deg=[0, 180]),
            STERN_LANCE=dict(states=[x['id'] for x in LANCE_STATES], fields=['extension_frac', 'extension_m', 'field', 'mast_latch'],
                             length_m=[lan['stowed_len_m'], lan['deployed_len_m']], field_strength='OPEN (OD-018)'),
            PROTECTION_STATE=dict(fields=['attitude', 'velocity_body', 'incoming_dust_body', 'thrust_on_ship', 'l4_stroke_frac', 'plumes', 'eye', 'lance'],
                                  rows='replay.keyframes', consumers='DPA-4 (mission replay), DPA-5 (film)')),
        open=['EYE telescope mass, FOV and pointing accuracy (canon OPEN)', 'Lance field strength, coils, power, ionisation (OD-018)',
              'cowl and lid thickness and material (OD-014 class)', 'attitude control bandwidth and pointing jitter',
              'plume radiation and glare onto the deployed heads and the Lance (DPA-1 section 8)', 'whether a deployable may pass the 390 m envelope (Q2)',
              'service-life cycles of hinges, stages and lids', 'Crown engagement sectors with a deployed turret beside them'],
    )
    if GEOM.exists():
        out['geometry'] = json.loads(GEOM.read_text())
    return _r(out)


def main():
    out = build()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'dpa3.json').write_text(json.dumps(out, indent=1) + '\n')
    t, l, m = out['turret'], out['lance'], out['mass_loads']
    print('turret stowed', t['stowed'], '\n deployed', t['deployed'])
    print('lance', {k: l[k] for k in ('root_x', 'stowed_tip_x', 'deployed_tip_x', 'stowed_len_m', 'deployed_len_m', 'stage_overlap_m', 'standoff_narrow_m', 'standoff_wide_m')})
    print(' dpa1 alt', l['dpa1_alternative'])
    print(' plume', {k: [(r['at'], r['clear_of_lance_m']) for r in v['rows']] for k, v in l['plume'].items()})
    print('mass', m['turret']['per_turret_t'], m['lance']['total_t'], m['total_t'], m['four_burn_dv_c'])
    print('loads', m['loads'], '\nmodes', m['modes'])
    for r in out['exposure']['stowed_braking']:
        print(' cowl', r)
    print('geometry merged:', 'geometry' in out)


if __name__ == '__main__':
    main()
