"""DPA-1 (issue #46): directional protection architecture and operating-mode screening. Standard library only. Research, not canon.

    python3 lab/studies/directional-protection/model.py          writes results/dpa1.json and figures/*.svg, prints the headline (~2 s)

What it does, all on the released production model (main, read only):

1. Geometry. Reads the Fiji engine (src/wayfarer/fiji_crown.py on the Vertex generator), its four placements (vertex_cluster), the
   radiator layout (architecture), the Brow, EYE wells, Crown and Dust Lance (forward_shield, [forward_defense]) and finds the aftmost
   annular assembly of each engine: the collimating loop L4 with its armour, joints, leads, jumpers and seats. It screens how far that
   assembly can translate along the engine axis before it meets L3 or leaves the released 390 m envelope.
2. Plume modes. A narrow and a wide plume half-angle (CANDIDATE values, the stroke-to-angle mapping is OPEN) with the conical divergence
   factor (1 + cos theta) / 2, the thrust and propellant consequences for one braking burn, the single-leg 0.016 c mission and the
   unadopted 0.0157 c four-burn compromise.
3. Dust. The dust-impacts study's environment and impact rules (lab/studies/dust-impacts, Vertex T02/2.6 imports, unchanged) along a
   single-leg Fiji mission (accelerate bow first, coast, flip, brake engine first), with no credit for any plume or field (the Science
   Baseline), the removal a Fiction Delta would have to supply, the flip, engine-out braking and deployed-EYE exposure.
4. Plume-grain screen (EXTRAPOLATION). Energy fluence a ballistic exhaust deposits on a grain crossing it, the largest grain it could
   vaporise, the momentum it removes and how far the residue spreads before it arrives. A screen of what a real plume can and cannot do,
   never credited as protection.
5. Observation geometry. Lines of sight from the current Brow wells and from candidate aft-of-Brow mounts past the Brow rim, the
   blades, the engines and the plumes, per flight attitude.
6. Concepts, the operating-state matrix and the interface/state data for DPA-2..DPA-4.

Every number carries a class: MODEL (read from the production model), SOURCE (an owner or canon value through the spec), THEORY,
EXTRAPOLATION, CANDIDATE (this study's assumption) or OPEN.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
DUST = ROOT / 'lab' / 'studies' / 'dust-impacts'
sys.path.insert(0, str(DUST / 'imports' / 'vertex_2_6_874dca7'))

import architecture  # noqa: E402
import layout  # noqa: E402
import fiji_crown as fc  # noqa: E402
import forward_shield as fs  # noqa: E402
import spec as spec_mod  # noqa: E402
import vertex_cluster as vc  # noqa: E402
import vertex_engine as ve  # noqa: E402
import protect as P  # noqa: E402  (dust-impacts imports: T02 environment + Vertex 2.6 impact rules, unchanged)

C = 299792458.0
G0 = 9.80665
AU = P.AU
DAY = 86400.0
V_CRUISE = 0.016 * C                          # SOURCE: mission target speed (LOCKED canon)
FIJI_JSON = ROOT / 'data' / 'architecture' / 'fiji_crown.json'

# ---------- CANDIDATE assumptions of this study (none is canon; each is listed in results['assumptions']) -------------------------------
CAND = {
    'theta_narrow_deg': (10.0, 'nominal narrow plume half-angle (90 % jet power inside); display/screening value, OPEN'),
    'theta_wide_deg': (30.0, 'wide braking plume half-angle (90 % jet power inside); display/screening value, OPEN'),
    'plume_r0_m': (3.0, 'plume radius where it leaves the L4 plane (plasma column 1.4 m expanded through the nozzle), OPEN'),
    'destination_au': (324.33, 'reference single-leg end point: the dust-impacts study turn-around, a comparison distance, not a destination'),
    'start_au': (1.0, 'ignition at 1 AU, outward and radial (T02 path ASSUMPTION)'),
    't_flip_s': (300.0, 'flip duration at cruise, engines off (dust-impacts / Vertex 2.6 value)'),
    'attitude_deg': (0.2, 'attitude error during burns (dust-impacts PROTOTYPE)'),
    'proton_range_m': (1.0e-4, 'CSDA range of 4 MeV protons in silicate grain material (~100 um, PSTAR-class order of magnitude)'),
    'h_vap_J_kg': (1.0e7, 'heat to vaporise silicate from cold, incl. melting (dust-impacts NOTES ~10 MJ/kg)'),
    'stroke_clearance_m': (0.10, 'minimum gap kept between moving L4 hardware and L3 hardware'),
    'eye_aperture_m': (2.5, 'EYE clear aperture (SOURCE via forward_defense eye wells: 2.5 m facet aperture)'),
    'eye_deploy_r_m': (47.5, 'aft-of-Brow EYE turret radius when deployed for forward survey (2.5 m outside the rim)'),
    'eye_stow_r_m': (39.0, 'aft-of-Brow EYE turret radius stowed: behind the Brow, inside the Crown housing (r 41 m), outside the blades'),
    'eye_stow_dx_m': (2.5, 'turret stowed this far aft of the Brow rim aft face'),
    'stern_lance_beyond_exit_m': (8.0, 'stern Dust Lance tip this far aft of the engines\' L4 aft faces when deployed'),
    'optic_fail_J': (100.0, 'grain energy that ruins an exposed EYE window (dust-impacts optics class)'),
    'added_mass_t': ((20.0, 50.0), 'mechanism mass band: four L4 carriages and latches, four EYE turrets with booms, one stern lance'),
}


def cv(k):
    return CAND[k][0]


# ---------- 1. geometry from the production model --------------------------------------------------------------------------------------
L4_PREFIXES = ('VTX_L4_', 'VTX_Loop_Seat_L4')


def _extent(parts_):
    xs, rr0, rr1 = [], 1e9, 0.0
    for p in parts_:
        for v in ve.mesh_of(p)[0]:
            xs.append(v[0]); r = math.hypot(v[1], v[2]); rr0 = min(rr0, r); rr1 = max(rr1, r)
    return dict(x_aft=min(xs), x_fwd=max(xs), r_in=rr0, r_out=rr1)


def engine_geometry(s):
    parts_ = fc.parts(s)
    st = fc.stations(s)
    rows = []
    for p in parts_:
        e = _extent([p])
        rows.append(dict(name=p['name'], category=p['category'], shape=p['shape'], **{k: round(v, 3) for k, v in e.items()}))
    rows.sort(key=lambda r: r['x_aft'])
    aftmost = rows[0]
    l4 = [p for p in parts_ if p['name'].startswith(L4_PREFIXES)]
    l3 = [p for p in parts_ if p['name'].startswith(('VTX_L3_', 'VTX_Loop_Seat_L3'))]
    hoop = [p for p in parts_ if p['name'] == 'VTX_Cage_Hoop_L4']
    E4, E3, H = _extent(l4), _extent(l3), _extent(hoop)
    groups = {}
    for p in l4:
        fam = p['name'].rstrip('0123456789').rstrip('_')
        groups.setdefault(fam, dict(category=p['category'], count=0))['count'] += 1
    env = fc.envelope(s)
    return dict(
        stations={k: (round(v, 3) if isinstance(v, float) else v) for k, v in st.items() if not isinstance(v, list)},
        loops=[dict(name=f'L{j + 1}', x=round(l['x'], 3), r=round(l['r'], 3)) for j, l in enumerate(st['loops'])],
        part_count=len(parts_), aftmost_part=aftmost,
        l4=dict(parts=len(l4), families=groups, **{k: round(v, 3) for k, v in E4.items()}, note='the aftmost annular assembly: collimating '
                'loop L4 (eight segments and joints, winding, armour ring and header, lead turret and branch, lithium and cryogen jumpers, '
                'eight inclined seats); the cage hoop L4 and the longerons stay put and become the guide'),
        l3=dict(parts=len(l3), **{k: round(v, 3) for k, v in E3.items()}),
        cage_hoop_l4={k: round(v, 3) for k, v in H.items()},
        envelope={k: round(v, 3) for k, v in env.items()},
        top_aft=[r for r in rows[:6]])


def ship_geometry(s):
    pls = vc.placements(s)
    st = fc.stations(s)
    eng = engine_geometry(s)
    exits = []
    for pl in pls:
        a = vc.to_ship(pl, (st['exit'], 0.0, 0.0)); b = vc.to_ship(pl, (eng['l4']['x_aft'], 0.0, 0.0))
        exits.append(dict(engine=pl['label'], azimuth_deg=pl['azimuth_deg'], exit=[round(c, 3) for c in a], exit_r=round(math.hypot(a[1], a[2]), 3),
                          l4_aft_x=round(b[0], 3), axis=[round(c, 5) for c in pl['axes'][0]]))
    lay = architecture.radiator_layout(s)
    cr = fs.crown(s)
    fd = s['forward_defense']
    lance_len = fd['dust_lance']['length']['value']
    # forward extent: the production Lance tip (fingerprint of the current baseline, read rather than recomputed)
    fp = json.loads((ROOT / 'references' / json.loads((ROOT / 'references' / 'baselines.json').read_text())['current'].split('references/')[-1]
                     / 'geometry_fingerprint.json').read_text())
    fsh = fp['subsystems/WF_FORWARD_SHIELD.blend']['objects']
    lance = [o for n, o in fsh.items() if n.startswith('Dust_Lance') and 'max' in o]
    lance_tip = max(o['max'][0] for o in lance); lance_root = min(o['min'][0] for o in lance)
    rim = [o for n, o in fsh.items() if n.startswith('Shield_Rim') and 'min' in o][0]
    eye = fp['subsystems/WF_EYE.blend']['objects']
    eye_ap = [o for n, o in eye.items() if n.startswith('EYE_Aperture') and 'min' in o]
    eye_x = round(sum(0.5 * (o['min'][0] + o['max'][0]) for o in eye_ap) / len(eye_ap), 3)
    eye_r = round(sum(math.hypot(0.5 * (o['min'][1] + o['max'][1]), 0.5 * (o['min'][2] + o['max'][2])) for o in eye_ap) / len(eye_ap), 3)
    aft = min(e['l4_aft_x'] for e in exits)
    hot = lay['hot_x']
    return dict(
        engines=exits, pitch_radius_m=s['propulsion_cluster']['pitch_radius_m'], cant_deg=s['propulsion_cluster']['cant_deg'],
        engine_envelope_r=eng['envelope']['max_radius'],
        brow=dict(radius=45.0, face_x=round(lance_root, 3), rim_aft_x=round(rim['min'][0], 3), crown_x=[round(cr['x0'], 3), round(cr['x1'], 3)],
                  crown_r=[cr['inner_r'], cr['outer_r']], crown_bays=len(cr['bays']), crown_bay_azimuths_deg=[round(math.degrees(b['azimuth']), 1) for b in cr['bays']]),
        eye=dict(x=eye_x, r=eye_r, azimuths_deg=[45.0, 135.0, 225.0, 315.0], well_depth_m=fd['eye_wells']['depth_m'], aperture_m=cv('eye_aperture_m')),
        lance=dict(root_x=round(lance_root, 3), tip_x=round(lance_tip, 3), length_m=lance_len),
        blades=dict(azimuths_deg=lay['blades'], r_root=lay['r_root'], r_outer=lay['r_outer'], hot_aft_x=round(hot[0], 3),
                    chamfer_m=fc.config(s)['root']['chamfer_axial_m']),
        rings=dict(radius=30.0, x=[round(layout.at(s, x), 3) for x in s['prototype']['rotor_centers_x']]),
        overall=dict(aft_x=round(aft, 3), fwd_x=round(lance_tip, 3), length_m=round(lance_tip - aft, 3), envelope_m=fc.config(s).get('envelope_m', 390.0)))


def stroke_screen(s, eng, ship):
    """How far L4 can translate. Forward: until its hardware meets L3's plus the clearance. Aft: until the ship leaves the envelope."""
    fwd = eng['l3']['x_aft'] - eng['l4']['x_fwd'] - cv('stroke_clearance_m')
    # the L4 forward face includes the seats, which ride forward to the hoop; the coil body itself sits further aft
    coil = [p for p in fc.parts(s) if p['name'].startswith(('VTX_L4_Segment', 'VTX_L4_Joint', 'VTX_L4_Winding', 'VTX_L4_Armour'))]
    ec = _extent(coil)
    fwd_coil = eng['l3']['x_aft'] - ec['x_fwd'] - cv('stroke_clearance_m')
    aft_budget = ship['overall']['envelope_m'] - ship['overall']['length_m']
    return dict(
        l4_coil_x=[round(ec['x_aft'], 3), round(ec['x_fwd'], 3)], l3_x=[eng['l3']['x_aft'], eng['l3']['x_fwd']],
        forward_stroke_whole_group_m=round(fwd, 3), forward_stroke_coil_m=round(fwd_coil, 3),
        aft_stroke_within_envelope_m=round(aft_budget, 3), envelope_m=ship['overall']['envelope_m'], overall_length_m=ship['overall']['length_m'],
        note='Forward (retract toward L3) shortens the nozzle; aft (extend) lengthens it and is limited by the released envelope. The seats '
             'already lean forward to the hoop, so a translating L4 rides on carriages along the eight longeron ends or on new guide rails '
             '(DPA-2). Negative stroke means the group as drawn already overlaps that limit.')


# ---------- 2. plume modes, thrust and mission ------------------------------------------------------------------------------------------
def divergence(theta_deg):
    """Conical-source divergence factor lambda = (1 + cos theta) / 2 (THEORY; the classic conical-nozzle correction)."""
    return (1.0 + math.cos(math.radians(theta_deg))) / 2.0


def fiji_ship():
    d = json.loads(FIJI_JSON.read_text())
    c = d['configurations'][d['selected']]
    ops = next(m for m in c['operations']['modes'] if m['mode'] == 'economy')
    return dict(config=d['selected'], inputs_hash=d['inputs_hash'], ve=c['ve_m_s'], departure_t=c['ship']['departure_t'], dry_t=c['ship']['dry_t'],
                thrust_MN=c['ship']['thrust_MN'], jet_TW=c['ship']['jet_TW'], flow_kg_s=ops['departure']['flow_kg_s'],
                four_burn_v_c=c['verdicts']['four_burn_v_c'], margin_t=c['verdicts']['margin_t'], district_t=c['district_t'])


def plume_modes(ship):
    lam_n, lam_w = divergence(cv('theta_narrow_deg')), divergence(cv('theta_wide_deg'))
    rel = lam_w / lam_n
    ve_n = ship['ve']; ve_w = ve_n * rel
    m0 = ship['departure_t']
    R1 = math.exp(V_CRUISE / ve_n)
    m1 = m0 / R1                                           # after the bow-first acceleration
    out = {}
    for mode, vb in (('NARROW', ve_n), ('WIDE', ve_w)):
        R2 = math.exp(V_CRUISE / vb); m2 = m1 / R2
        prop = (m1 - m2) * 1e3
        t = prop / ship['flow_kg_s']
        out[mode] = dict(ve_eff_Mm_s=vb / 1e6, braking_propellant_t=(m1 - m2), braking_days=t / DAY, end_t=m2,
                         thrust_start_MN=ship['thrust_MN'] * vb / ve_n, accel_start_g=ship['thrust_MN'] * 1e6 * vb / ve_n / (m1 * 1e3) / G0)
    acc_prop = m0 - m1
    v4 = ship['four_burn_v_c'] * 2.0 / (1.0 + 1.0 / rel)   # rocket equation: 2 v / ve + 2 v / (rel ve) = 4 v0 / ve
    return dict(
        lambda_narrow=lam_n, lambda_wide=lam_w, thrust_ratio_wide=rel, accelerate=dict(propellant_t=acc_prop, days=acc_prop * 1e3 / ship['flow_kg_s'] / DAY,
                                                                                      end_t=m1),
        braking=out, braking_extra_propellant_t=out['WIDE']['braking_propellant_t'] - out['NARROW']['braking_propellant_t'],
        single_leg=dict(departure_t=m0, end_t_narrow=out['NARROW']['end_t'], end_t_wide=out['WIDE']['end_t'],
                        closes='a single leg at 0.016 c closes in both modes (it uses about a third of the four-burn budget)'),
        four_burn=dict(released_v_c=ship['four_burn_v_c'], wide_braking_v_c=v4, delta_v_c=v4 - ship['four_burn_v_c'],
                       note='the unadopted 0.0157 c four-burn compromise with both braking burns in wide mode; not a target change'))


def mass_sensitivity(ship):
    """d(four-burn v)/d(dry mass) at fixed propellant: v is proportional to ln(m0 / m_end)."""
    d = json.loads(FIJI_JSON.read_text())['configurations']['FICTIONAL_PRODUCTION']['ship']
    m0, me = d['departure_t'], d['end_t']
    ve_ = ship['ve']
    v = ve_ / 4 * math.log(m0 / me)
    dv_dm = ve_ / 4 * (1 / m0 - 1 / me) * 1e-3          # per kg added to both m0 and m_end (dry mass)
    lo, hi = CAND['added_mass_t'][0]
    return dict(v_c_from_ledger=v / C, dv_c_per_t=dv_dm * 1e3 / C, band_t=[lo, hi],
                v_c_change=[dv_dm * 1e3 * lo / C, dv_dm * 1e3 * hi / C], released_margin_t=ship['margin_t'],
                note='each added tonne of dry mass lowers the four-burn speed; the released compromise already misses 0.016 c by 215 t (FDA)')


# ---------- 3. dust along a single Fiji leg --------------------------------------------------------------------------------------------
def single_leg(ship, ve_brake=None, brake_thrust_factor=1.0, n=120, dest_au=None, inbound=False):
    """Segments of one leg: accelerate bow first, coast, flip at cruise, brake engine first to rest at the end point. Constant flow and
    exhaust speed in each burn (power-limited Fiji rating), so each burn has its own duration; the profile shape is P.burn_profile."""
    ve_a = ship['ve']; ve_b = ve_brake or ship['ve']
    m0 = ship['departure_t'] * 1e3
    Ra = math.exp(V_CRUISE / ve_a); m1 = m0 / Ra
    Rb = math.exp(V_CRUISE / ve_b)
    mdot = ship['flow_kg_s']
    ta = (m0 - m1) / mdot
    tb = (m1 - m1 / Rb) / mdot / brake_thrust_factor          # engine-out: half the engines, half the flow, twice the time
    segs = []

    def burn(phase, orient, r0, sign, decel, ratio, tdur):
        prof = P.burn_profile(ratio, n); x = 0.0
        for dt, f in prof:
            v = V_CRUISE * (1 - f) if decel else V_CRUISE * f
            ds = v * dt * tdur
            segs.append(dict(phase=phase, orient=orient, r=r0 + sign * (x + ds / 2) / AU, v=max(v, 1.0), ds=ds, dt=dt * tdur))
            x += ds
        return x

    sa = sum(dt * f for dt, f in P.burn_profile(Ra, n)) * V_CRUISE * ta
    sd = sum(dt * (1 - f) for dt, f in P.burn_profile(Rb, n)) * V_CRUISE * tb
    near = cv('start_au'); D = max(dest_au if dest_au is not None else cv('destination_au'), near + (sa + sd) / AU)
    sg = -1 if inbound else +1                                # inbound: from D in to 1 AU (an arrival braking through the Kuiper belt)
    r_start, r_end = (D, near) if inbound else (near, D)
    burn('accelerate', 'BOW_FIRST', r_start, sg, False, Ra, ta)
    r_c0, r_c1 = r_start + sg * sa / AU, r_end - sg * sd / AU
    k = 60
    L = (r_c1 - r_c0) * AU
    L = abs(L)
    for i in range(k if L > 1 else 0):
        segs.append(dict(phase='coast', orient='BOW_FIRST', r=r_c0 + (r_c1 - r_c0) * (i + 0.5) / k, v=V_CRUISE, ds=L / k, dt=L / k / V_CRUISE))
    segs.append(dict(phase='flip', orient='BROADSIDE', r=r_c1, v=V_CRUISE, ds=V_CRUISE * cv('t_flip_s'), dt=cv('t_flip_s')))
    burn('brake', 'ENGINE_FIRST', r_c1, sg, True, Rb, tb)
    meta = dict(direction='inbound' if inbound else 'outbound', accelerate_days=ta / DAY, brake_days=tb / DAY, accelerate_AU=sa / AU, brake_AU=sd / AU,
                coast_AU=abs(r_c1 - r_c0), start_AU=r_start, end_AU=r_end, trip_days=sum(x['dt'] for x in segs) / DAY)
    return segs, meta


def faces(ship_geo):
    r_e = ship_geo['engine_envelope_r']
    A_eng = 4 * math.pi * r_e ** 2
    A_disc = math.pi * 45.0 ** 2
    return dict(
        brow=dict(P.lead_item('Brow (2 m disruptor stand-off)', A_disc), leads='BOW_FIRST'),
        engine_fronts=dict(P.lead_item('engine fronts: the four L4 loops, armour and seats lead', A_eng), leads='ENGINE_FIRST'),
        stern_disc=dict(P.lead_item('rest of the projected disc engine first (Brow aft face, ring and blade edges, hull end)', A_disc - A_eng),
                        leads='ENGINE_FIRST'),
    )


def dust_exposure(ship, ship_geo, case='NOMINAL'):
    k = P.K_CRATER[case]
    E_bare = P.perforation_energy(0.005, k)                   # 5 mm face (dust-impacts PROTOTYPE skin)
    E_brow = P.bumper_defeat_energy(2.0, case)                # canon 2.0 m disruptor stand-off
    F = faces(ship_geo)
    out = {}
    wide = ship['ve'] * divergence(cv('theta_wide_deg')) / divergence(cv('theta_narrow_deg'))
    for label, kw in (('nominal', {}), ('engine_out_pair', dict(brake_thrust_factor=0.5)), ('wide_braking', dict(ve_brake=wide)),
                      ('inbound', dict(inbound=True)), ('inbound_engine_out_pair', dict(inbound=True, brake_thrust_factor=0.5)),
                      ('inbound_wide_braking', dict(inbound=True, ve_brake=wide))):
        segs, meta = single_leg(ship, **kw)
        row = dict(meta=meta)
        for key, item, E in (('brow', F['brow'], E_brow), ('engine_fronts', F['engine_fronts'], E_bare), ('stern_disc', F['stern_disc'], E_bare)):
            tot, ph = P.events(item, segs, E, case, by_phase=True)
            row[key] = dict(events=tot, by_phase=ph, fail_energy_J=E)
        # grains of any size over 1e-15 kg reaching the leading face in braking (what a protective mode would meet)
        n_all = 0.0
        for sg in segs:
            if sg['orient'] == 'ENGINE_FIRST':
                n_all += math.pi * 45.0 ** 2 * sg['ds'] * sum(P.N_pop(1e-15, sg['r'], P.E.CASE[case])[p] for p in P.POPS)
        row['braking_all_grains'] = n_all
        # flip, broadside (dust-impacts / Vertex 2.6 rules on this leg's flip)
        fl = P.flips(segs, case)
        row['flip'] = {kk: {'events': vv['events'], 'area_m2': vv['area_m2']} for kk, vv in next(iter(fl.values())).items() if isinstance(vv, dict)}
        out[label] = row
    target = P.TARGET
    req = {}
    for leg in ('nominal', 'inbound'):
      for key in ('engine_fronts', 'stern_disc'):
        n = out[leg][key]['events']
        req[f'{leg}:{key}'] = dict(events=n, removal_needed=max(0.0, 1 - target / n) if n > 0 else 0.0,
                        note='fraction of the braking grains above the 5 mm failure energy a Fiction Delta must remove (not merely vaporise) '
                             'to reach the dust-impacts design rule of 0.1 expected events')
    return dict(case=case, target_events=target, legs=out, required_removal=req)


def eye_exposure(ship, case='NOMINAL'):
    """Grains above the optic failure energy on four deployed 2.5 m windows facing the stream at cruise, per hour, at three distances."""
    A = 4 * math.pi * (cv('eye_aperture_m') / 2) ** 2
    out = []
    for r in (5.0, 40.0, 100.0, 300.0):
        m = 2 * cv('optic_fail_J') / V_CRUISE ** 2
        n = sum(P.N_pop(m, r, P.E.CASE[case])[p] for p in P.POPS)
        out.append(dict(r_AU=r, per_hour=A * n * V_CRUISE * 3600.0, threshold_kg=m))
    return dict(area_m2=A, fail_J=cv('optic_fail_J'), rows=out,
                note='bare windows, no port, lid or layer; the Brow wells sit behind the 2 m disruptor and a 4.5 m port, which the deployed turret '
                     'gives up')


# ---------- 4. plume-grain screen (EXTRAPOLATION, never credited) ---------------------------------------------------------------------
def plume_screen(ship, ship_geo):
    """Energy fluence a ballistic conical plume deposits on a grain that crosses it on a line parallel to the engine axis at distance d,
    with the ship moving at V into the grain: Phi = P_jet (1 + V/ve)^3 / (pi V tan(theta) d) per engine (d >= r0; ship-frame energy flux
    P/(pi r(z)^2) integrated over the grain's transit, corrected to the grain frame). The fluence falls as 1/tan(theta): a wider plume puts
    LESS energy on every grain at a given distance, and meets it closer to the ship. Grain heating is range-limited for grains smaller than
    the proton range. Momentum: the plume delivers ~2 Phi / (ve + V) per area, compared with the grain's own rho d V."""
    P1 = ship['jet_TW'] * 1e12 / 4
    vex = ship['ve']; V = V_CRUISE
    r0 = cv('plume_r0_m'); Rp = cv('proton_range_m'); hv = cv('h_vap_J_kg'); rho = P.RHO_GRAIN
    cant = math.radians(ship_geo['cant_deg'])
    thr = (2.0 / 3.0) * hv * rho * Rp                            # fluence that vaporises a grain smaller than the range
    # points in the stern cross-section (y, z), ship frame; the fluence sums the four plumes, each at its own distance d_j
    eng = [(e['exit'][1], e['exit'][2]) for e in ship_geo['engines']]
    a30 = math.radians(30.0); a45 = math.radians(45.0)
    pts = {'L4 face of N1 (10 m off its axis, outboard)': (eng[0][0] + 10 * math.cos(a45), eng[0][1] + 10 * math.sin(a45)),
           'hub axis between the four engines': (0.0, 0.0),
           'HOT blade aft edge (r 20 m, 30 deg)': (20 * math.cos(a30), 20 * math.sin(a30)),
           'Brow aft face behind N1 (r 44 m, 45 deg)': (44 * math.cos(a45), 44 * math.sin(a45))}
    out = {}
    for mode, th in (('NARROW', cv('theta_narrow_deg')), ('WIDE', cv('theta_wide_deg'))):
        t = math.tan(math.radians(th))
        rows = []
        for name, (y, z) in pts.items():
            ds = [math.hypot(y - ey, z - ez) for ey, ez in eng]
            phi = sum(P1 * (1 + V / vex) ** 3 / (math.pi * V * t * max(d, r0)) for d in ds)
            d = min(ds)
            z_in = max(d - r0, 0.0) / (t + math.tan(cant))      # distance aft of the L4 plane where the line enters the nearest plume
            dmax = 1.5 * phi / (hv * rho) if phi >= thr else 0.0
            mmax = rho * math.pi * dmax ** 3 / 6
            # residue of a grain of 10 um and of dmax: excess energy per kg -> expansion speed -> cloud radius at arrival
            res = []
            E_b = P.perforation_energy(0.005, P.K_CRATER['NOMINAL'])
            d_b = (6 * (2 * E_b / V ** 2) / (math.pi * rho)) ** (1 / 3)   # smallest grain that breaches a bare 5 mm face at cruise
            for dg in (d_b, 2 * d_b, 4 * d_b):
                f_abs = min(1.0, dg / Rp)
                e_abs = phi * f_abs * 1.5 / (rho * dg)            # J/kg absorbed
                u = math.sqrt(max(2 * (e_abs - hv), 0.0))
                rc = u * z_in / V
                mg = rho * math.pi * dg ** 3 / 6
                Eg = 0.5 * mg * V ** 2
                fl = Eg / (math.pi * rc ** 2) if rc > 0 else float('inf')
                dp = 2 * phi * f_abs / (vex + V) * math.pi * dg ** 2 / 4 / (mg * V)
                res.append(dict(d_m=dg, grain_J=Eg, vaporised=e_abs >= hv, absorbed_J_kg=e_abs, expansion_m_s=u, cloud_radius_m=rc,
                                arrival_J_m2=fl if math.isfinite(fl) else None, arrives_concentrated=not (fl < P.BUMPER['NOMINAL']['F_allow']),
                                momentum_removed=dp))
            rows.append(dict(point=name, nearest_axis_m=d, fluence_J_m2=phi, enters_m_ahead=z_in, vaporise_threshold_J_m2=thr, d_max_m=dmax, m_max_kg=mmax,
                             residue=res))
        out[mode] = dict(theta_deg=th, rows=rows)
    return dict(P_jet_per_engine_TW=P1 / 1e12, V=V, evidence='EXTRAPOLATION (ballistic plume; MeV ion stopping in grains at 4,800 km/s untested)',
                modes=out, allow_J_m2=P.BUMPER['NOMINAL']['F_allow'],
                finding='A real ballistic plume heats every grain it crosses; the energy per grain falls as 1/tan(theta), so widening lowers it. The '
                        'vapour keeps its momentum (removed fraction below 1e-3) and spreads only by its own expansion over the short distance '
                        'to the ship, so it arrives concentrated far above the 1e4 J/m2 wall allowance. Destroyed is not removed.')


# ---------- 5. observation geometry ----------------------------------------------------------------------------------------------------
def observation(ship_geo):
    """Per attitude: can each EYE concept look along the velocity, and how far off the velocity must a target be to clear the plumes."""
    cant = ship_geo['cant_deg']; r_e = ship_geo['engines'][0]['exit_r']; r0 = cv('plume_r0_m')
    br = ship_geo['brow']
    stow_r, dep_r = cv('eye_stow_r_m'), cv('eye_deploy_r_m')
    out = {}
    for mode, th in (('NARROW', cv('theta_narrow_deg')), ('WIDE', cv('theta_wide_deg'))):
        t, tc = math.tan(math.radians(th)), math.tan(math.radians(cant))
        # aft-looking line at r stow (engine azimuth, the worst case) enters the engine's plume this far aft of the L4 plane
        d0 = stow_r - r_e
        z_in = (d0 - r0) / (t + tc)
        # plume cores reach the cluster axis (stern lance) this far aft
        z_axis = (r_e - r0) / (t - tc) if t > tc else float('inf')
        out[mode] = dict(theta_deg=th, aft_line_enters_plume_m=z_in, min_offaxis_clear_deg=th + cant, plumes_reach_axis_m=z_axis)
    rim_clear = math.degrees(math.atan2(br['radius'] - stow_r, cv('eye_stow_dx_m')))
    return dict(
        modes=out,
        brow_wells=dict(x=ship_geo['eye']['x'], r=ship_geo['eye']['r'], bow_first='looks along the velocity through its 4.5 m port; the Brow is '
                        'between it and the dust', engine_first='looks backward (away from the velocity); the ship and plumes are behind it'),
        aft_turret=dict(stowed_r=stow_r, deployed_r=dep_r, forward_view_stowed_min_deg=rim_clear,
                        note='stowed behind the rim it sees forward only beyond this angle from the axis (the rim blocks the rest); deployed to '
                             f'r {dep_r} m it sees forward along the axis, outside the Brow shadow. Facing aft at r {stow_r} m it clears the blades (r '
                             f'{ship_geo["blades"]["r_outer"]} m) and engine envelopes (r {round(r_e + ship_geo["engine_envelope_r"], 1)} m) but its line '
                             'enters the plumes downstream; along the velocity it always looks into the plumes while they burn.'))


# ---------- 6. concepts, matrix, interfaces --------------------------------------------------------------------------------------------
CONCEPTS = {
    'engine_end': [
        dict(id='X0', name='Fixed L4 (released)', what='no motion; one plume shape', verdict='baseline; protected'),
        dict(id='X1', name='L4 retracts forward (wide)', what='the L4 assembly slides forward toward L3 on carriages along the cage; a shorter '
             'nozzle opens the field lines sooner and widens the plume', verdict='RECOMMENDED candidate: inside the released envelope; physics '
             'trend right (shorter expansion, wider plume); stroke limited by L3'),
        dict(id='X2', name='L4 extends aft (narrow/long)', what='slides aft: a longer nozzle collimates further', verdict='rejected for the wide '
             'mode (wrong trend); aft stroke is limited by the 390 m envelope'),
        dict(id='X3', name='Current shaping without motion', what='change L4/L3 currents only', verdict='kept as the fall-back and fine trim; no '
             'moving cryostat, but the brief asks for visible motion and the field-only reach is OPEN'),
    ],
    'eye': [
        dict(id='E0', name='Brow wells (released)', what='four fixed wells at r 31 m in the Brow face', verdict='best protected bow first; blind '
             'along the velocity in braking'),
        dict(id='E1', name='Aft-of-Brow turrets', what='four turrets stowed behind the Brow rim (r 39 m, inside the Crown housing, at the EYE '
             'azimuths between Crown bays) that deploy outboard past the rim for forward survey and swing aft for braking views',
             verdict='RECOMMENDED: one set serves both attitudes; protected when stowed bow first; exposed when deployed'),
        dict(id='E2', name='Stern EYE', what='fixed sensors at the thrust ring looking aft', verdict='rejected: inside the plume glare and heat; '
             'trailing (useless) bow first'),
        dict(id='E3', name='Mid-body masts', what='deployable masts outboard of the blades', verdict='rejected: exposed in both attitudes, long '
             'booms through the ring sweep'),
    ],
    'lance': [
        dict(id='L0', name='Forward Lance (released)', what='12 m mast and charged-matter field ahead of the Brow', verdict='kept; useful bow first only'),
        dict(id='L1', name='Stern Lance', what='a telescoping mast on the cluster axis from the hub, between the four engines, deployed past the L4 '
             'faces for braking, retracted for service and engine removal', verdict='RECOMMENDED: sits in the clear lane between the plumes; its '
             'field meets the residue the plumes ionise'),
        dict(id='L2', name='Plume-field umbrella only', what='use the reconfigured nozzle field as the charged-matter diverter, no mast',
             verdict='kept as part of the Fiction Delta; not enough alone (neutral residue)'),
        dict(id='L3', name='Pivoting forward Lance', what='swing the forward Lance aft', verdict='rejected: the ship is in the way'),
    ],
}

STATES = ['STOWED / docked / EVA', 'ACCELERATION (bow first)', 'COAST (bow first, engines off)', 'FLIP (engines off)', 'BRAKING (engine first)',
          'OFF-AXIS OBSERVATION', 'ENGINE-OUT (diagonal pair)', 'FAULT / POWER LOSS']

MATRIX = [
    # state, leading face, engines/plume, L4, Brow wells, aft turrets, forward lance field, stern lance, gaps
    ('STOWED / docked / EVA', 'none (low speed)', 'off', 'NARROW latch', 'lids closed', 'stowed, lids closed', 'off, lances folded (canon DOCKED/EVA)',
     'retracted (engine removal and MRU clear)', 'none at docking speeds'),
    ('ACCELERATION (bow first)', 'Brow', 'four engines, NARROW', 'NARROW latch, thrust on', 'open (survey ahead)', 'stowed behind the rim', 'on (canon)',
     'retracted (trailing)', 'blades and rings rely on the Brow shadow and attitude (0.2 deg)'),
    ('COAST (bow first, engines off)', 'Brow', 'off', 'free to move (no thrust load)', 'open', 'deployed for windows only (exposed)', 'on', 'retracted',
     'deployed turret exposure per hour (eye_exposure)'),
    ('FLIP (engines off)', 'broadside', 'off', 'MOVES to WIDE here: the only zero-thrust window', 'lids closed', 'stowed', 'on', 'DEPLOYS here',
     'whole side exposed for the flip duration; no protection mode works broadside'),
    ('BRAKING (engine first)', 'engine fronts and stern disc', 'four engines, WIDE (candidate)', 'WIDE latch, thrust on', 'closed (look backward only)',
     'aft view outside the plume cone', 'on (trailing, no use)', 'deployed, field on', 'the whole stern disc leads with no Brow: the gap this programme is about'),
    ('OFF-AXIS OBSERVATION', 'either', 'NARROW in braking (smaller exclusion cone) or a short engines-off pause', 'NARROW', 'bow first: open',
     'deployed to the target side', 'on', 'as braking', 'along the velocity in braking is never visible through burning plumes'),
    ('ENGINE-OUT (diagonal pair)', 'engine fronts', 'two engines, other pair safed', 'lit pair WIDE, safed pair latched', 'closed', 'aft view',
     'on', 'deployed', 'half the plume cover, twice the braking time; the safed pair\'s fronts lead unprotected'),
    ('FAULT / POWER LOSS', 'whatever leads', 'engines down or holding', 'latched where it is; carriages never drive under thrust', 'lids fail CLOSED',
     'retract on stored energy, else latch', 'field decays (stored energy OPEN)', 'retract on stored energy, else latch', 'no active protection: '
     'only the passive Brow (bow first) or stern armour (engine first) remains'),
]

INTERFACES = {
    'DFC_L4_CARRIAGE (DPA-2)': dict(
        parts='VTX_L4_* (segments, joints, winding, armour, armour header, lead turret and branch, jumpers) and VTX_Loop_Seat_L4_1..8',
        guide='eight longeron ends at the cage hoop L4 (VTX_Cage_Hoop_L4 stays fixed)', axis='engine -X (canted 2 deg outward)',
        state=dict(l4_position=dict(unit='m', range='[-stroke, 0]', meaning='0 = released position; negative = toward L3'),
                   plume_mode=dict(values=['NARROW', 'WIDE', 'TRANSIT', 'FAULT_LATCHED']), latch=dict(values=['LATCHED', 'FREE']),
                   thrust_interlock='carriage moves only at engine thrust 0 (flip or shutdown)'),
        loads='L4 reacts its share of the nozzle thrust (OPEN; up to MN class per engine at the rating); latches carry it, the drive never does',
        services='flexible lithium, cryogen and current leads over the stroke (the jumpers already loop)', protected='production geometry unchanged'),
    'EYE_TURRET_0j (DPA-3)': dict(
        location='Brow rim aft face, r 39 m stowed, EYE azimuths 45/135/225/315 deg (15 deg from the nearest Crown bays)',
        state=dict(eye_mode=dict(values=['STOWED', 'FORWARD', 'AFT', 'OFF_AXIS', 'FAULT_STOWED']), azimuth_deg='target side', elevation_deg='pointing',
                   lid=dict(values=['OPEN', 'CLOSED'])),
        clearances='Crown housing r 41-44.5 m x 171.9-174.9 m; bypass collar chords r 33-35 m in the blade planes; ring sweep r 30 m', loads='OPEN',
        protected='Brow wells stay in the production model until DPA-3 shows the turret survey'),
    'STERN_LANCE (DPA-3)': dict(
        location='cluster axis from the hub aft face, between the four engines (clear lane r < 12.6 m)',
        state=dict(lance_extension=dict(unit='m', range='[0, deployed length]'), field_on='bool', field_strength='OPEN (OD-018 class)'),
        clearances='engine removal passage and MRU rail, hub crawlers; retracted inside the hub when stowed', loads='OPEN'),
    'PROTECTION_STATE (DPA-4)': dict(
        state=dict(attitude=dict(values=['BOW_FIRST', 'BROADSIDE', 'ENGINE_FIRST']), velocity_vs_body='angle between velocity and body +X',
                   thrust_vs_body='thrust direction (body +X when accelerating, -X... the exhaust always leaves along body -X)',
                   dust_incidence='velocity direction in the body frame', protection_mode=dict(values=STATES)),
        rule='keep body axis, thrust/exhaust direction and velocity/dust direction as three separate vectors'),
}

DECISIONS = [
    ('D1', 'Accept X1 (L4 retracts forward toward L3) as the DPA-2 candidate, with the mode change only in the engines-off flip window', 'X1'),
    ('D2', 'Accept the wide braking plume as a declared Fiction Delta (plume-coupled field mode, FD-DPA-P) with effectiveness OPEN; it is not '
           'credited until a model supports it', 'declare, effectiveness OPEN'),
    ('D3', 'Accept E1 (four aft-of-Brow turrets) for DPA-3 and keep the Brow wells in the production model until DPA-3 shows the survey', 'E1, wells kept'),
    ('D4', 'Accept L1 (telescoping stern Lance) for DPA-3, retracted for engine removal and docking', 'L1'),
    ('D5', 'Choose the braking leading-face passive protection: stern armour or petals on the engine fronts and the Brow aft face (mass) or '
           'accept residual risk; no active mode removes the need today', 'passive stern protection study in DPA-3/DPA-4'),
    ('D6', 'Confirm the plume half-angles 10 and 30 deg as display/screening values for DPA-2 and DPA-5 (not physics results)', 'confirm'),
]


# ---------- build ----------------------------------------------------------------------------------------------------------------------
def inputs_hash():
    h = hashlib.sha256()
    for p in [Path(__file__), FIJI_JSON, ROOT / 'data/wayfarer_3d.toml', *sorted((DUST / 'imports' / 'vertex_2_6_874dca7').glob('*.py'))]:
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def _r(x):
    if isinstance(x, float):
        return float(f'{x:.5g}') if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: _r(v) for k, v in x.items() if not k.startswith('_')}
    if isinstance(x, (list, tuple)):
        return [_r(v) for v in x]
    return x


def build():
    s = spec_mod.load()[0]
    eng = engine_geometry(s)
    geo = ship_geometry(s)
    stroke = stroke_screen(s, eng, geo)
    ship = fiji_ship()
    modes = plume_modes(ship)
    sens = mass_sensitivity(ship)
    dust = {c: dust_exposure(ship, geo, c) for c in ('LOW', 'NOMINAL', 'HIGH')}
    eyeexp = eye_exposure(ship)
    screen = plume_screen(ship, geo)
    obs = observation(geo)
    return _r(dict(
        study='lab/studies/directional-protection (DPA-1, issue #46)', inputs_hash=inputs_hash(),
        model_base=dict(fiji_crown_json=ship['inputs_hash'], configuration=ship['config'],
                        baseline=json.loads((ROOT / 'references' / 'baselines.json').read_text())['current']),
        assumptions={k: dict(value=v[0], why=v[1]) for k, v in CAND.items()},
        engine=eng, ship=geo, stroke=stroke, fiji=ship, plume=modes, mass_sensitivity=sens, dust=dust, eye_exposure=eyeexp,
        plume_screen=screen, observation=obs, concepts=CONCEPTS,
        matrix=dict(columns=['state', 'leading face', 'engines / plume', 'L4', 'Brow wells', 'aft turrets', 'forward Lance field', 'stern Lance',
                             'exposure gap'], rows=MATRIX),
        interfaces=INTERFACES, decisions=DECISIONS))


def main():
    out = build()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'dpa1.json').write_text(json.dumps(out, indent=1) + '\n')
    import figures
    figures.write_all(out, HERE / 'figures')
    d = out['dust']['NOMINAL']['legs']
    print('aftmost part:', out['engine']['aftmost_part']['name'], '| L4 group', out['engine']['l4']['parts'], 'parts, x',
          out['engine']['l4']['x_aft'], 'to', out['engine']['l4']['x_fwd'])
    print('stroke: forward (coil)', out['stroke']['forward_stroke_coil_m'], 'm, aft within envelope', out['stroke']['aft_stroke_within_envelope_m'], 'm')
    print('wide thrust ratio', round(out['plume']['thrust_ratio_wide'], 4), '| braking +', round(out['plume']['braking_extra_propellant_t'], 1),
          't | four-burn', round(out['plume']['four_burn']['wide_braking_v_c'], 5), 'c')
    for k in d:
        print(k, {f: round(d[k][f]['events'], 1) for f in ('brow', 'engine_fronts', 'stern_disc')}, 'brake days', round(d[k]['meta']['brake_days'], 1))
    print('removal needed', {k: round(v['removal_needed'], 5) for k, v in out['dust']['NOMINAL']['required_removal'].items()})


if __name__ == '__main__':
    sys.path.insert(0, str(HERE))
    main()
