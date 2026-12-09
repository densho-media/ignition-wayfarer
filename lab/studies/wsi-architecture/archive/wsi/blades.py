"""WSI-1.0 radiator geometry correction (owner brief 2026-12-02 20:18Z): one angular reference and one radiator layout for the three
physical radiator blades.

Root cause. The production ship places its three blades at prototype.radiator_phase_deg + 120 k = 30 / 150 / 270 deg
(data/wayfarer_3d.toml; thermal_geometry, revision.radiator, radiator_zones.plates; checked on the built assets). ISSA Phase II
wrote the blade planes as the literal (90, 210, 330) (consolidate.py radiator_envelope, phase4/viewfactor.AZ, phase2/placement,
make_review*), mistaking the storage sectors for the blades (eps_g1.py: "sectors=(90,210,330), keel_lanes=(30,150,270)"). WSI and
PSA inherited the literal: the radiator envelope, the blade-attached SSI items and mounts (RAD-HOT-MAN-*, RAD-L2-*, RAD-LOWTAB-*,
H6A trunk saddles), c11.PROD_BLADE and the c11.ROWS 'hot loop H6a' azimuths, and the review blend, which drew a second set of WSI
plates 60 deg off the real blades. The PSA rails and keels were right (paired around 30 / 150 / 270).

Correction. This module is the only place WSI takes the blade planes from: it reads the production phase and count, so the WSI
configuration, the PSA body model and the review geometry can no longer disagree with the ship. `apply(cfg)` rewrites the
configuration (blade planes, zone stations, blade-attached items and mounts, EXT-TA moved off the 270 deg blade); `patch_psa()`
patches the PSA ledger placement at runtime (WSI owns the shared configuration; PSA files are not edited). `layout()` is the one
WSI-1.0 radiator layout, from the production geometry, the ISSA L2 section and the WSI-D8/D9 placement; `spec_overlay()` feeds it to
the production generators so the review model draws ONE set of physical blades.

    python3 work/wayfarer-systems-integration/wsi/blades.py      # -> results/final/radiators.json (layout, checks, recalculation)

STUDY / PROTOTYPE, Track F working configuration (WSI-1.0); noncanon; production geometry, canon and Drive unchanged.
"""
import copy
import json
import math
import re
import sys
import tomllib

import pin  # noqa: E402
from common import ROOT, R, ISSA

OLD_BLADES = (90.0, 210.0, 330.0)          # the ISSA literal (wrong)
EXT_TA_AZ = 210.0                          # EXT-TA moved off the 270 deg blade: between the 150 and 270 deg blades (mid-wedge)
JOINT_M = 0.5                              # L2/WARM expansion joint, as the production WARM/LOW joint (radiators.zones.joint_m)


def reference():
    """Blade planes from the production parameters (the one angular reference)."""
    d = tomllib.loads((ROOT/'data/wayfarer_3d.toml').read_text())
    ph = float(d['prototype']['radiator_phase_deg']); n = int(d['radiators']['count'])
    return dict(phase_deg=ph, count=n, blades=[(ph+360.0*k/n) % 360.0 for k in range(n)],
                source='data/wayfarer_3d.toml prototype.radiator_phase_deg + 360 k / radiators.count (production thermal_geometry / radiator_zones.plates)')


def az_map():
    """Old literal -> production plane, blade by blade (90 -> 30, 210 -> 150, 330 -> 270)."""
    return {o: n for o, n in zip(OLD_BLADES, reference()['blades'])}


def _spec():
    sys.path.insert(0, str(ROOT/'src/wayfarer'))
    import spec
    return spec.load()[0]


def casing_envelope_r(s):
    """Radius the built casing claims (spine_casing detail pack envelope: casing skin, module bands, rail beds, lettering), not the bare
    casing skin: clearances to the casing are taken to the claimed envelope."""
    import tomllib
    def find(v):
        if isinstance(v, dict):
            if 'envelope_max' in v:
                return v['envelope_max']
            v = list(v.values())
        if isinstance(v, list):
            for w in v:
                e = find(w)
                if e:
                    return e
        return None
    e = find(tomllib.loads((pin.CACHE/'data/detail/spine_casing.toml').read_text()))
    return max(abs(e[1]), abs(e[2]))


def layout(placement=None):
    """WSI-1.0 radiator layout along X (front of each band; all on the three production blade planes, root r 6.5, outer r 37).
    HOT: production aft edge; its front moves 0.5 m aft of the ISSA front so the L2/WARM expansion joint fits without shrinking a sized
    section. Bulkhead: the production three-layer stack at the HOT front, flat (see bulkhead_note). L2: the ISSA 9.38 m section.
    WARM / LOW: the WSI-D8 placement (systems.json, WSI-D9 A: WARM 489 K)."""
    s = _spec(); import radiator_zones as rz, thermal_geometry as tg
    if placement is None:
        placement = json.loads((R/'final/systems.json').read_text())['low']['placement']
    blade = tg.blade_of(s); bh = rz.bulkhead_cfg(s)
    i3 = json.loads((ISSA/'results/i3d_radiators.json').read_text())['section']
    L2 = i3['length_m']; per_m_hot = i3['per_m_hot_W']
    warm_x = tuple(placement['warm_x']); low_x = tuple(placement['low_x'])
    l2_x1 = warm_x[0]-JOINT_M; l2_x0 = l2_x1-L2
    stack = bh['layers'][-1]['offset_m']+bh['clearance_m']                 # 1.1 + 0.4 m
    hot_front = l2_x0-stack
    issa_front = blade['front_x_m']-L2                                     # ISSA C1.1: L2 at 41.02-50.4, HOT front 39.52
    return dict(blades=reference()['blades'], phase_deg=reference()['phase_deg'], r_root=s['radiators']['root_radius']['value'],
                r_outer=s['radiators']['outer_radius']['value'], r_bulkhead_inner=rz.inner_radius_m(s), casing_r=tg.casing_radius(s),
                hot_x=(blade['aft_x_m'], hot_front), bulkhead_x=(hot_front, l2_x0),
                bulkhead_layers_x=[hot_front+L['offset_m'] for L in bh['layers']], l2_x=(l2_x0, l2_x1), l2_warm_joint_x=(l2_x1, warm_x[0]),
                warm_x=warm_x, warm_low_boundary_x=tuple(placement['boundary_x']), low_x=low_x, low_tabs_x=(93.4, 106.45),
                low_tabs=dict(x=(93.4, 106.45), r=(31.5, math.sqrt(37.0**2-LOWTAB_T**2)), t_offset_m=LOWTAB_T, note=LOWTAB_NOTE),
                T_K=dict(HOT=s['radiators']['temperature']['value'], L2=896.0, WARM=placement['T_warm_K'][1], LOW=320.0),
                hot_length_m=hot_front-blade['aft_x_m'], hot_length_issa_m=issa_front-blade['aft_x_m'], hot_length_prod_m=blade['blade_length_m'],
                hot_front_shift_m=hot_front-issa_front, per_m_hot_W=per_m_hot, l2_length_m=L2, joint_m=JOINT_M,
                width_m=blade['net_width_m'], physical_area_m2=(hot_front-blade['aft_x_m'])*blade['net_width_m'],
                manifold_x=(-111.6, hot_front), manifold_pitch_m=1.47, manifolds_per_blade=math.ceil((hot_front+111.6)/1.47),
                manifolds_issa_count=math.ceil((hot_front+111.6)/1.47)+1, inactive_hot_x=(blade['aft_x_m'], -111.6),
                casing_envelope_r=casing_envelope_r(s))


H6A_NOTE = ('ISSA placed the four H6a trunks of each blade (two supply/return pairs, D 0.75 m) at the blade root, 0.75 and 1.65 m either side '
            'of the blade plane, assuming a 0.45 m thick blade. The production blade is a 3 m deep truss (root chords at +-1.5 m, r 0.14): '
            'the return trunks overlap the root chords on both faces. On the +z face the SP-51 crawler rail runs on the casing 2.3 m off the '
            'blade plane, and access panels sit 30 deg off each blade on the -z side. WSI-1.0 puts the four trunks in one column on the -z '
            'face, just outside the truss (trunk centres 2.17 m off the plane, 0.15 m clear of the root chords) between the truss and the access panels, stacked radially from the casing '
            '(supply A, return A, supply B, return B, 0.95 m pitch), on the shared saddles ISSA specified. The +z face stays clear for the crawler. '
            'Branches feed the blade root headers (the production blade coolant trunks, which are the H6a section headers) at the six section anchors.')


def h6a_layout(lay=None):
    """H6a trunk column (blade-local: u radial from the axis along the blade plane, t tangential, + toward the crawler side). Checks the
    clearances to the blade truss, the casing, the SP-51 crawler lane and the casing access panels, and the root shading (ISSA trunk_view
    method) against the ISSA placement."""
    lay = lay or layout(); s = _spec()
    H = json.loads((ISSA/'results/i3d_h6a.json').read_text()); n = H['network']; G = H['geometry']
    a = n['D_trunk']/2+n['t_trunk']; gap = 0.15
    truss_half = s['radiators']['geometry']['truss_depth_m']/2; chord_r = 0.14
    t_col = -(truss_half+chord_r+gap+a)                                       # -2.15: outside the truss on the -z face
    casing = lay['casing_envelope_r']; u0 = math.sqrt((casing+gap+a)**2-t_col**2)   # lowest trunk 0.15 m clear of the claimed casing envelope
    pitch = 2*a+gap+0.04
    trunks = [dict(id=f'{p}_{leg}', pair=p, leg=leg, u=u0+k*pitch, t=t_col) for k, (p, leg) in
              enumerate((('A', 'Supply'), ('A', 'Return'), ('B', 'Supply'), ('B', 'Return')))]
    q = s['survival']; rr = casing+q['crawler_rail_standoff_m']; ang = q['crawler_rail_offset_m']/rr
    lane = dict(az_offset_deg=math.degrees(ang), half_width_m=0.30, height_m=0.60, side='+t')
    panel_off = 30.0; panel_half = math.degrees(0.09)                       # casing access panels at blade - 30 deg (pack_spine_casing keepouts)
    checks = []
    for tr in trunks:
        R = math.hypot(tr['u'], tr['t']); az = math.degrees(math.atan2(tr['t'], tr['u'])); half = math.degrees(math.asin(a/R))
        checks.append(dict(trunk=tr['id'], casing_clear_m=R-a-casing, truss_clear_m=abs(tr['t'])-a-truss_half-chord_r,
                           panel_clear_deg=(panel_off-panel_half)-(abs(az)+half), crawler_side='opposite (-t)', az_deg=az))

    def shade(ts, r0=lay['r_root'], r1=lay['r_outer'], N=3000):
        span = r1-r0; tot = 0.0
        for i in range(N):
            r = r0+(i+0.5)*span/N; iv = []
            for rt, h in ts:
                d = math.hypot(r-rt, h); al = math.asin(min(1.0, a/d)); pc = math.pi/2-math.atan2(h, r-rt); iv.append((pc-al, pc+al))
            iv.sort(); u = []
            for lo, hi in iv:
                lo, hi = max(lo, -math.pi/2), min(hi, math.pi/2)
                if lo >= hi:
                    continue
                if u and lo <= u[-1][1]:
                    u[-1] = (u[-1][0], max(u[-1][1], hi))
                else:
                    u.append((lo, hi))
            tot += sum(0.5*(math.sin(hi)-math.sin(lo)) for lo, hi in u)*span/N
        return tot
    half_t = 0.075                                                            # sheet half thickness (radiator_thickness_m / 2)
    issa = shade([(G['r_trunk_axis'], G['t_supply']-0.225), (G['r_trunk_axis'], G['t_return']-0.225)])
    new = shade([(tr['u'], abs(tr['t'])-half_t) for tr in trunks])/2.0          # the -z face sees the column, the +z face none: mean per face
    RD = json.loads((ISSA/'results/i3d_radiators.json').read_text())['trunk_view']
    loss_issa = RD['loss_bound_W']; loss_new = loss_issa*new/issa
    return dict(trunks=trunks, D_m=n['D_trunk'], r_outer_m=a, x=(-111.6, lay['hot_x'][1]), branches_x=[-111.6+(k+0.5)*(lay['hot_x'][1]+111.6)/6 for k in range(6)],
                checks=checks, crawler_lane=lane, shade_equiv_m=dict(issa=issa, wsi=new), trunk_shading_W=dict(issa=-loss_issa, wsi=-loss_new, change=loss_issa-loss_new),
                note=H6A_NOTE, issa_clash=dict(return_trunk_to_root_chord_m=math.hypot(G['r_trunk_axis']-lay['r_root'], G['t_return']-truss_half)-a-chord_r))


def h6a_column(lay=None):
    """Column summary for the mass model and mounts: base and top radius, mean radius and azimuth offset from the blade plane."""
    h = h6a_layout(lay); tr = h['trunks']
    R = [math.hypot(x['u'], x['t']) for x in tr]; az = [math.degrees(math.atan2(x['t'], x['u'])) for x in tr]
    return dict(r_base_m=R[0], r_top_m=R[-1], r_mean_m=sum(R)/len(R), az_offset_deg=sum(az)/len(az), az_base_deg=az[0])


def spec_overlay(s, lay=None):
    """Production spec -> WSI-1.0 radiator spec for the production generators (revision.radiator, radiator_zones_geometry,
    bulkhead_geometry): the HOT blade shortened to the WSI front (physical_area), sections LOW / WARM / L2 at the WSI lengths and
    temperatures, the bulkhead stack flat. Capacities are not taken from this overlay (radiators.json carries the ISSA/WSI values)."""
    lay = lay or layout(); s = copy.deepcopy(s); r = s['radiators']; z = r['zones']
    r['physical_area'] = dict(r['physical_area'], value=lay['physical_area_m2'],
                              basis='WSI-1.0 review overlay: HOT blade front at x %.2f (L2 section, bulkhead and joint ahead of it)' % lay['hot_x'][1])
    secs = {x['id']: x for x in z['sections']}
    z['sections'] = [dict(secs['LOW'], T_K=lay['T_K']['LOW'], length_m=lay['low_x'][1]-lay['low_x'][0]),
                     dict(secs['WARM'], T_K=lay['T_K']['WARM'], length_m=lay['warm_x'][1]-lay['warm_x'][0]),
                     dict(id='L2', T_K=lay['T_K']['L2'], load_W=1.0, length_m=lay['l2_length_m'], net_factor=1.0,
                          circuit='L2 Brayton reject (NaK headers, K heat pipes; ISSA DR-3D-02)')]
    z['joint_m'] = JOINT_M
    z['bulkhead'] = dict(z['bulkhead'], layers=[dict(L, slope_deg=0.0) for L in z['bulkhead']['layers']])
    return s


LOWTAB_T = 1.0                             # LOW tab panels straddle the bypass collar truss, 1.0 m either side of the blade plane
LOWTAB_NOTE = ('The bypass collar (TD-F) is a planar truss in each blade plane at r 35-37 m from x 93.6 forward (chords r 0.76 m at the '
               'rotor bay). ISSA drew the LOW forward tabs as one double-faced sheet in the blade plane, r 31.5-37 m, x 93.4-106.45: on the real '
               'planes that sheet runs through the collar truss (it cleared it only at the wrong azimuths). WSI-1.0 splits each tab into two '
               'single-face panels 1.0 m either side of the plane (outer face white, inner face low-emissivity toward the truss), hung from the '
               'collar truss nodes on sliding clevises: the same radiating face area (two faces per blade), the collar unchanged, +1 panel '
               'structure per blade (+7.2 t, ledger row).')
BULKHEAD_NOTE = ('The production V-groove stack leans its forward layers 5 and 10 deg so its cold face vents to space and runs near 490 K in '
                 'front of a 440 K WARM sheet. In WSI-1.0 the section in front of the bulkhead is L2 at 896 K, and the production study gives a '
                 'flat stack a cold face near 900 K: matched to L2, so the stack needs no venting lean. Leaning layers would overhang the 9.38 m '
                 'L2 sheet (layer 3 reaches 5.3 m forward at the rim) and remove about a third of its mean length. WSI-1.0 keeps the three layers, '
                 'their materials, gores, gates, trusses, hub and rim, flat at offsets 0.5 / 0.8 / 1.1 m from the HOT front, from the casing '
                 'gap (r 6.1) to r 37 m. Its layer temperatures with L2 forward are bounded, not solved (WSI-P13).')


def _rot(v, d):
    a = math.radians(d); y, z = v[1], v[2]
    return [v[0], y*math.cos(a)-z*math.sin(a), y*math.sin(a)+z*math.cos(a)]


def _rename(s, m):
    for o, n in m.items():
        s = re.sub(rf'(?<=-){int(o)}(?=$|-)', str(int(n)), s)
    return s


def apply(cfg, lay=None):
    """Correct a WSI configuration in place: blade planes from production, zone stations, blade-attached items and mounts rotated to
    their blade (ids renamed with it), H6a trunks ending at the HOT front, EXT-TA moved off the 270 deg blade. Idempotent."""
    lay = lay or layout(); m = az_map(); env = cfg['dimensions']['radiator_envelope']; col = h6a_column(lay)
    if env.get('angular_reference') == 'production':
        return cfg
    env.update(blades=lay['blades'], phase_deg=lay['phase_deg'], angular_reference='production',
               angular_source=reference()['source'], hot_x=list(lay['hot_x']), bulkhead_x=list(lay['bulkhead_x']),
               bulkhead_layers_x=lay['bulkhead_layers_x'], l2_x=list(lay['l2_x']), l2_warm_joint_x=list(lay['l2_warm_joint_x']),
               warm_x=list(lay['warm_x']), warm_low_boundary_x=list(lay['warm_low_boundary_x']), low_x=list(lay['low_x']),
               low_tabs_x=list(lay['low_tabs_x']), T_K=lay['T_K'], bulkhead='flat three-layer stack (WSI-P13); '+BULKHEAD_NOTE[:120]+' ...',
               correction='WSI radiator geometry correction 2026-12-02: blades on the production planes (was the ISSA literal 90/210/330)')
    d = {o: n-o for o, n in m.items()}
    for it in cfg['equipment']:
        i0 = it['id']
        k = next((o for o in OLD_BLADES if re.search(rf'-{int(o)}$', i0)), None)
        if i0.startswith('RAD-') and k is not None:
            it['id'] = _rename(i0, m); it['cg'] = _rot(it['cg'], d[k]); it['angular_reference'] = 'production'
            e = it.get('envelope', {})
            if i0.startswith('RAD-HOT-MAN'):
                e.update(x=list(lay['manifold_x']), count=lay['manifolds_per_blade'])
            if i0.startswith('RAD-L2'):
                e.update(x=list(lay['l2_x'])); it['cg'][0] = sum(lay['l2_x'])/2
            if i0.startswith('RAD-LOWTAB'):
                e.update(r=list(lay['low_tabs']['r']), t_offset_m=[-LOWTAB_T, LOWTAB_T], panels=2, note=LOWTAB_NOTE)
        elif i0 == 'TH-H6A-TRUNKS':
            it['envelope']['x'] = [it['envelope']['x'][0], lay['hot_x'][1]]; it['envelope']['r'] = [col['r_base_m']-0.4, col['r_top_m']+0.4]
            it['envelope']['column'] = dict(az_offset_deg=col['az_offset_deg'], per_blade=4, blades=lay['blades'])
            it['note'] = 'trunks end at the HOT front (aft of bulkhead layer 1): no trunk crosses the bulkhead; L2 is fed by the NaK loops inside the casing'
        elif i0 == 'EXT-TA':
            it['cg'] = _rot(it['cg'], EXT_TA_AZ-it['envelope']['az']); it['envelope']['az'] = EXT_TA_AZ
            it['note'] = 'moved from az 270 (inside the 270 deg blade plane, r 6.5-13) to az 210, mid-wedge between the 150 and 270 deg blades'
    tr = [q for q in cfg['mounts'] if q['item'] == 'TH-H6A-TRUNKS']
    for q in cfg['mounts']:
        if q['item'].startswith('RAD-') or q['item'] == 'TH-H6A-TRUNKS':
            q['item'] = _rename(q['item'], m); q['id'] = _rename(q['id'], m)
            if 'az' in q and float(q['az']) in m:
                q['az'] = m[float(q['az'])]
                if q['item'] == 'TH-H6A-TRUNKS':        # saddle at the foot of the trunk column (-z face, outside the truss)
                    q['blade_az'] = q['az']; q['az'] = q['az']+col['az_base_deg']; q['r'] = col['r_base_m']
                    q['note'] = 'shared saddle of the four-trunk column (ISSA saddle concept), on a PSA casing frame'
        if q['item'] == 'EXT-TA':
            q['az'] = EXT_TA_AZ+(float(q['az'])-270.0)
        if q['id'].startswith('L2-') and q['type'] == 'anchor':
            q['x'] = lay['l2_x'][0]; q['note'] = 'L2 aft anchor at the section root, forward of bulkhead layer 3 (was x 41.0)'
        if q['id'].startswith('L2-') and q['type'] == 'slide':
            q['x'] = lay['l2_x'][1]
        if q['id'].startswith('LT-'):
            q['note'] = 'clevis to the bypass collar truss node (x 93.6), one per split panel; the panels slide on the forward clevis'
    by_az = {}
    for q in tr:
        by_az.setdefault(q['az'], []).append(q)
    x0, x1 = tr[0]['x'], lay['hot_x'][1]
    for qs in by_az.values():
        qs.sort(key=lambda q: int(q['id'].rsplit('S', 1)[1]))
        for j, q in enumerate(qs):
            q['x'] = x0+(x1-x0)*j/(len(qs)-1)
    for ti in cfg.get('thermal_interfaces', []):
        if ti['id'] == 'TI-L2':
            ti['interfaces'] = 'L2 section x %.2f-%.2f; aft anchor at the section root (x %.2f)' % (*lay['l2_x'], lay['l2_x'][0])
        if ti['id'] == 'TI-WARM':
            ti['interfaces'] = 'WARM section x %.2f-%.2f' % tuple(lay['warm_x'])
    return cfg


def patch_psa(lay=None):
    """PSA body placement (c11.ROWS, c11.PROD_BLADE) on the production blade planes and the WSI-1.0 stations (runtime patch)."""
    import c11
    lay = lay or layout(); m = az_map(); bl = tuple(lay['blades'])
    c11.PROD_BLADE['radiators_thermal']['az'] = bl
    for k, rule in c11.ROWS.items():
        if 'sid' in rule:
            rule['sid'] = tuple(_rename(x, m) if x.startswith('RAD-') else x for x in rule['sid'])
        if k == 'hot loop H6a':
            col = h6a_column(lay)
            rule.update(az=tuple((b+col['az_offset_deg']) % 360 for b in bl), r=col['r_mean_m'], x=(-111.6, lay['hot_x'][1]))
        if k == 'bulkhead relocation':
            rule.update(x=tuple(lay['bulkhead_x']))
        if k == 'WARM pump upgrade (451 K, +mass flow)':
            rule.update(x=tuple(lay['warm_x']))
        if k == 'L2 NaK transport loops + pumps (Stage E)':
            rule.update(x=(rule['x'][0], lay['l2_x'][0]))
    return c11


def invariant(planes, ref=None, tol=0.5):
    """Physical radiator assemblies: exactly `count` planes, each on phase + 360 k / count (deg). Returns a list of errors."""
    ref = ref or reference(); errs = []
    if len(planes) != ref['count']:
        errs.append(f'{len(planes)} physical radiator planes, expected {ref["count"]}')
    for a in planes:
        if min(abs((a-b+180) % 360-180) for b in ref['blades']) > tol:
            errs.append(f'radiator plane at {a:.2f} deg is off the production planes {ref["blades"]}')
    return errs


def hot_reserve(lay, nominal_issa_W, reactive_issa_W):
    """HOT reserve after the correction: the ISSA C1.1 reserve less the L2/WARM joint (HOT front 0.5 m aft, the section with the reserve)
    and the H6a column's root shading. systems.py writes the result into the thermal ledger; this is the one place it is computed."""
    dW = lay['hot_front_shift_m']*lay['per_m_hot_W']; dT = h6a_layout(lay)['trunk_shading_W']['change']
    return dict(shift_m=lay['hot_front_shift_m'], per_m_hot_W=lay['per_m_hot_W'], change_W=dW, trunk_shading_change_W=dT,
                nominal_before_W=nominal_issa_W, nominal_after_W=nominal_issa_W+dW+dT, reactive_before_W=reactive_issa_W, reactive_after_W=reactive_issa_W+dW+dT,
                items=[('L2/WARM joint: HOT front 0.5 m aft', dW), ('H6a trunk column clear of the blade truss (root shading bound)', dT)],
                note='the L2/WARM expansion joint (0.5 m, non-emitting) is taken from the HOT front, the section with the reserve; L2, WARM and LOW keep '
                     'their sized lengths. Active HOT is the manifold span (ISSA H6a header x_hot0 -111.6 to the HOT front); the aft sheet from the '
                     'blade aft edge to -111.6 has no manifolds and is not counted (ISSA Phase V/VI capacity = (162 - L2) m x per-metre rejection)')


def recalc(lay=None):
    """What the correction changes in the calculations."""
    lay = lay or layout(); sys.path.insert(0, str(ISSA/'phase4')); import viewfactor as vf
    out = {}
    # view factors: same section, same hot region, blades at the ISSA literal and at the production planes (rotation invariance)
    rows = []
    for name, (a, b) in (('L2', lay['l2_x']), ('WARM', lay['warm_x']), ('LOW', lay['low_x'])):
        vals = {}
        for tag, az in (('issa_literal', OLD_BLADES), ('production', tuple(lay['blades']))):
            vf.AZ = az
            vals[tag] = vf.view_factor(a, b, -111.6, lay['hot_x'][1], n=20000, baffle=(lay['bulkhead_layers_x'][0], lay['r_outer']))[0]
            vals[tag+'_no_bulkhead'] = vf.view_factor(a, b, -111.6, lay['hot_x'][1], n=20000)[0]
        rows.append(dict(section=name, x=(a, b), **vals, identical=abs(vals['issa_literal']-vals['production']) < 1e-12 and
                         abs(vals['issa_literal_no_bulkhead']-vals['production_no_bulkhead']) < 1e-12))
    vf.AZ = OLD_BLADES
    out['view_factors'] = dict(rows=rows, method='ISSA phase4 Monte Carlo (20,000 cosine rays, seed 7, casing blocks), receiving section on one blade to '
                               'the 1800 K region of the other two; with and without bulkhead layer 1 as an opaque disk to r 37',
                               finding='identical at both angular references: blade-to-blade view factors depend only on the 120 deg spacing, and the '
                                       'casing, rings and Brow are axisymmetric. Heat rejection and mutual heating are unaffected by the rotation.')
    sysd = json.loads((R/'final/systems.json').read_text())['thermal_ledger']
    out['hot_reserve'] = hot_reserve(lay, sysd['hot_reserve_nominal_issa_W'], sysd['hot_reserve_reactive_issa_W'])
    h6 = h6a_layout(lay)
    out['h6a'] = h6
    out['hot_length'] = dict(production_m=lay['hot_length_prod_m'], issa_m=lay['hot_length_issa_m'], wsi_m=lay['hot_length_m'],
                             planform_per_blade_m2=lay['physical_area_m2'])
    # what the azimuth enters
    out['azimuth_dependent'] = [
        dict(item='PSA FE blade-body attachments (HOT manifolds, L2 sections, LOW tabs, H6a trunks, production radiators body)',
             effect='lumps now sit on the blade planes, on the keel / rail-pair azimuths (30/150/270) instead of mid-wedge: shorter links, closure rerun'),
        dict(item='EXT-TA envelope az 270 r 6.5-13 x -133.5..-125', effect='was inside the 270 deg blade root: moved to az 210, lugs 202/218'),
        dict(item='LOW forward tabs (93.4-106.45, r 31.5-37) vs the bypass collar', effect='member check rerun'),
        dict(item='L2 power units (inside the hull, r <= 5.3)', effect='none: piped to the blade roots by the NaK loops (az 10/50/130/170/250/290 bracket 30/150/270)'),
        dict(item='MRU lanes (az 255/285, r <= 4.45), buses (30/150/270, r 5)', effect='none: inside the casing'),
        dict(item='rings, Brow, casing', effect='none: axisymmetric (sweep and shadow independent of azimuth)')]
    return out


def ledger_owners():
    """One physical radiator component - one geometry definition - one mass owner (no duplicated area or mass)."""
    return [
        dict(component='HOT blade sheet + root (3 blades)', geometry='revision.radiator (production generator, WSI overlay length)', mass='radiators_thermal (production 100 t, HISTORICAL)', area='HOT, x hot_x'),
        dict(component='HOT forward-pointing fin manifolds', geometry='WSI blade-attached hardware on the HOT sheet (no extra area)', mass='ISSA HOT fin manifolds 17.88 t', area='none (part of HOT)'),
        dict(component='Thermal bulkhead (3 layers)', geometry='revision.bulkhead_geometry (flat overlay)', mass='inside radiators_thermal; relocation 2 t HISTORICAL (moved)', area='none (non-emitting)'),
        dict(component='L2 section sheets', geometry='revision.radiator_zones_geometry section L2', mass='ISSA L2 sections 7.31 t + L2 section hardware 31.69 t', area='L2, x l2_x'),
        dict(component='WARM section sheets', geometry='revision.radiator_zones_geometry section WARM', mass='inside radiators_thermal (production zone allowance)', area='WARM, x warm_x'),
        dict(component='LOW section sheets (incl. WSI-D8 growth)', geometry='revision.radiator_zones_geometry section LOW', mass='inside radiators_thermal + WSI LOW growth 2.78 t (converted WARM panels, pressure upgrade)', area='LOW, x low_x'),
        dict(component='LOW forward tabs (two single-face panels per blade, straddling the collar truss)', geometry='WSI panels 1.0 m either side of the blade plane (r 31.5-37, x 93.4-106.45)', mass='ISSA LOW tabs 7.16 t + WSI split-panel row 7.16 t', area='LOW tabs (unchanged face area)'),
        dict(component='H6a supply/return trunks', geometry='WSI four-trunk column on the -z face of each blade truss (r 6.53-9.27, 2.17 m off the plane), 25 shared saddles, 6 branches to the root header, x -111.6..HOT front', mass='ISSA hot loop H6a 565.2 t', area='none'),
        dict(component='simplified WSI thermal plates', geometry='engineering view layer only (WSI_ENG_THERMAL)', mass='none (diagram)', area='none (diagram)')]


def main():
    lay = layout(); ref = reference()
    out = dict(reference=ref, root_cause=__doc__.split('Correction.')[0].split('Root cause.')[1].strip(), layout=lay, bulkhead=BULKHEAD_NOTE,
               az_map={str(int(k)): v for k, v in az_map().items()}, invariant=invariant(lay['blades']), recalc=recalc(lay), owners=ledger_owners())
    (R/'final/radiators.json').write_text(json.dumps(out, indent=1, default=float))
    r = out['recalc']
    print('blades', lay['blades'], 'invariant', out['invariant'] or 'PASS')
    print('HOT', [round(v, 3) for v in lay['hot_x']], 'bulkhead', [round(v, 2) for v in lay['bulkhead_layers_x']], 'L2', [round(v, 3) for v in lay['l2_x']],
          'WARM', [round(v, 3) for v in lay['warm_x']], 'LOW', [round(v, 3) for v in lay['low_x']])
    print('H6a', [(c['trunk'], round(c['casing_clear_m'], 2), round(c['truss_clear_m'], 2), round(c['panel_clear_deg'], 1)) for c in r['h6a']['checks']],
          'shade', {k: round(v, 3) for k, v in r['h6a']['shade_equiv_m'].items()}, 'ISSA clash', round(r['h6a']['issa_clash']['return_trunk_to_root_chord_m'], 3))
    print('HOT reserve change MW', round(r['hot_reserve']['change_W']/1e6, 2), round(r['hot_reserve']['trunk_shading_change_W']/1e6, 2), 'nominal', round(r['hot_reserve']['nominal_after_W']/1e6, 1),
          'reactive', round(r['hot_reserve']['reactive_after_W']/1e6, 1))
    for x in r['view_factors']['rows']:
        print(x['section'], round(x['production'], 5), round(x['production_no_bulkhead'], 5), 'identical' if x['identical'] else 'DIFFERENT')


if __name__ == '__main__':
    main()
