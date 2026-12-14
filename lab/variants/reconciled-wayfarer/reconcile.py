"""DUST-8 (issue #79, program #61): the reconciled Wayfarer candidate. Variant, not canon. Standard library only.

    python3 lab/variants/reconciled-wayfarer/reconcile.py            (~0.1 s; results/reconciled.json)
    python3 lab/variants/reconciled-wayfarer/reconcile.py --check    (exit 1 if results/reconciled.json is not what the pinned inputs give)

Reads the pinned predecessor records (never writes them) and converges them into one configuration:

    #51 Bow Shield closure + DPA-3 turrets and stern Lance     lab/variants/brow-eye-closure        (B1-B5 accepted as directions)
    #57 Crown girder at the released station + collar legs     lab/variants/habitat-crown-bracing   (H1-H5 accepted as directions)
    #66 Dust Protection System candidate (C37K)                lab/variants/whole-ship-dust-protection (W1-W6 accepted as directions)
    #74 whole-ship structural re-verification                  lab/studies/crown-structural-reverification (accepted as evidence)
    #78 engine survivability and thermal interfaces            lab/studies/dust-protection-engine-thermal (released; T1-T6 not answered)
    DPA-4 / #59 mission replay and cinematic edition           lab/studies/mission-replay
    #67 Dust Protection System page                            tools/story_protection.py from the #66 site.py

Every change carries its basis: an owner-accepted direction, a retained program constraint that forces it, or nothing (then it is
PENDING, drawn only in the review file's pending frame and kept out of the reconciled ledger). Conflicts and residual risks are listed,
never resolved silently. Zero protection credit for any field, plume, curtain or fiction layer.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / 'results' / 'reconciled.json'
LAB = ROOT / 'lab'

SRC = dict(
    dws=LAB / 'variants/whole-ship-dust-protection/results/dws.json',
    dws_states=LAB / 'variants/whole-ship-dust-protection/results/states.json',
    dws_clear=LAB / 'variants/whole-ship-dust-protection/results/clearances.json',
    det=LAB / 'studies/dust-protection-engine-thermal/results/det.json',
    hcb=LAB / 'variants/habitat-crown-bracing/results/hcb.json',
    closure=LAB / 'variants/brow-eye-closure/results/closure.json',
    wsc_c=LAB / 'studies/crown-structural-reverification/results/wsc_C_verified_released.json',
    wsc_c_free=LAB / 'studies/crown-structural-reverification/results/wsc_C_verified_released_freeR.json',
    wsc_c_rer=LAB / 'studies/crown-structural-reverification/results/wsc_C_verified_rerouted.json',
    wsc_b=LAB / 'studies/crown-structural-reverification/results/wsc_B_verified_released.json',
    wsc_ctrl=LAB / 'studies/crown-structural-reverification/results/wsc_PSA_control.json',
    collar_fix=LAB / 'studies/crown-structural-reverification/results/collar_fix.json',
    ledger74=LAB / 'studies/crown-structural-reverification/results/ledger.json',
    thermal74=LAB / 'studies/crown-structural-reverification/results/thermal_gate.json',
    dpa4=LAB / 'studies/mission-replay/results/dpa4.json',
    film=LAB / 'studies/mission-replay/film/renders/dpa5_cinema_film.json',
    film_vtt=LAB / 'studies/mission-replay/film/renders/dpa5_cinema_film.vtt',
    page=ROOT / 'tools/story_protection.py',
    page_js=ROOT / 'web/engineering/protection.js',
)
OWN = dict(leg_low=HERE / 'results' / 'leg_low_contact.json', clear=HERE / 'results' / 'clearances.json')
# the predecessor records' own input hashes: reconciled.json is only valid for these
PINS = dict(dws='f14e305bf64a351b', det='e228e817fe626fba', hcb='4b7f181340080b31', closure='acf6d7262a930491', dpa4='d9f05f0d9d3053e4')
FIXED = dict(v_target_c=0.016, rating_MN=21.77, unverified_g=0.25, ceiling_K=2400.0, envelope_m=390.0, lambda_target=2.2)
# #23 / #74 linear mission trade: +182 t of structure gave +193 t departure and 0.01570 -> 0.01546 c on the four-burn at the released tanks
TRADE = dict(dm_struct_t=182.0, dm_departure_t=193.0, dv_c=0.01546 - 0.01570, source='lab/studies/mat2-integration (#23) via #74 REPORT section 9')


def digest(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def load(k):
    return json.loads(SRC[k].read_text())


def git_head():
    try:
        return subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return 'unknown'


def r(x, n=2):
    return None if x is None else round(x, n)


# ---------------------------------------------------------------------------------------------------------------------------------
# owner decisions as recorded on the issues and pull requests (GitHub, 2026-12-11 to 2026-12-13); text there is the record
DECISIONS = [
    dict(id='B1', src='#51 (2026-12-12)', status='ACCEPTED_DIRECTION', text='Bow Shield closure and retirement of the obsolete well hardware'),
    dict(id='B2', src='#51', status='DEFERRED', text='EYE canon amendment: prepare only; no owner-workbook writes until the optics requirements are reconciled'),
    dict(id='B3', src='#51', status='ACCEPTED_DIRECTION_WITH_CONDITION',
         text='deployed-and-latched turret operating principle; investigate an independent compact protected emergency observation; blind flip and '
              'power-loss intervals are NOT accepted as a production requirement'),
    dict(id='B4', src='#51', status='ACCEPTED_DIRECTION', text='turret-head service by the existing EVA drone instead of the H02 window-cartridge path'),
    dict(id='B5', src='#51', status='ACCEPTED_DIRECTION', text='stays a lab candidate until a separate protected release'),
    dict(id='H1', src='#57 (2026-12-12)', status='ACCEPTED_DIRECTION', text='Crown thrust girder and A-frames at the released station, to whole-ship re-verification'),
    dict(id='H2', src='#57', status='ACCEPTED_DIRECTION_WITH_CONDITION', text='collar-leg reroute accepted; LOW radiator-tab move only after a thermal check'),
    dict(id='H3', src='#57', status='ACCEPTED_DIRECTION', text='keep the Crown station; preserve the stern Lance and the envelope'),
    dict(id='H4', src='#57', status='PARKED', text='higher-thrust successor (#74 later answered it as evidence; rating stays 21.77 MN)'),
    dict(id='W1', src='PR #76 (2026-12-12)', status='ACCEPTED_DIRECTION', text='fixed segments and the optimized Shield Skirt'),
    dict(id='W2', src='PR #76', status='ACCEPTED_DIRECTION', text='combined stern 0.1 allocation, without implying whole-mission closure'),
    dict(id='W3', src='PR #76', status='ACCEPTED_DIRECTION', text='fixed, removable Engine Armour'),
    dict(id='W4', src='PR #76', status='ROUTED', text='bore survivability investigated in #78, not resolved'),
    dict(id='W5', src='PR #76', status='ACCEPTED_DIRECTION', text='Strike Net is impact monitoring, separate from emergency observation'),
    dict(id='W6', src='PR #76', status='DEFERRED', text='K9 register rows deferred to their own protected authorization'),
    dict(id='T1-T6', src='#78 / PR #81 (2026-12-12)', status='OPEN', text='release of the study authorized; R1, curtain loss, plume requirements, injector guard, '
         'turret table and ledger booking not answered'),
    dict(id='C1-C6', src='#74 / PR #83 (2026-12-13)', status='EVIDENCE_ACCEPTED', text='structural research accepted as candidate evidence; 21.77 MN retained; '
         'not a qualification, a higher-thrust release or a fictional-material adoption; C1-C6 not answered individually'),
    dict(id='TERMS', src='PR #95 (2026-12-13)', status='ACCEPTED', text='Bow Shield, Stern Shield, Shield Skirt, Engine Armour, Strike Net, Dust Protection System'),
]


def build():
    dws, st, det, hcb, clo = load('dws'), load('dws_states')['states'], load('det'), load('hcb'), load('closure')
    wc, wcf, wcr, wb, wctl = load('wsc_c'), load('wsc_c_free'), load('wsc_c_rer'), load('wsc_b'), load('wsc_ctrl')
    cfix, led, tg, d4, film = load('collar_fix'), load('ledger74'), load('thermal74'), load('dpa4'), load('film')
    pins_now = dict(dws=dws['inputs_hash'], det=det['inputs_hash'], hcb=hcb['inputs_hash'], closure=clo['inputs_hash'], dpa4=d4['inputs_hash'])

    # ---------- applied changes -----------------------------------------------------------------------------------------------------
    cowl = dws['geometry']['cowl']; ca = det['cowl_alt']; sup = det['supports']
    applied = [
        dict(id='A1', what='Bow Shield closure: wells, eyelids, lids, windows, EYE lances, H02 path and outer-Eye truss out; skin, layer, plates and '
             'base truss restored; four DPA-3 EYE turrets on the Bow Shield rim; stern Lance', source='#51 gen_closure.py (production generator run '
             'without wells)', basis='B1, B4 accepted', geometry='drawn (VAR_DWS_BROW_CLOSURE, VAR_DWS_TURRETS, VAR_DWS_LANCE)'),
        dict(id='A2', what='Crown thrust girder, A-frames and flank struts at the released station (candidate C)', source='#57 hcb.json C, dx 0',
             basis='H1, H3 accepted; #74 evidence', geometry='drawn (VAR_DWS_CROWN_57); member OD as #57 drew it: #74 sized walls inside it'),
        dict(id='A3', what='Collar-leg reroute: the twelve ring-side collar:14 legs land on the x 55.51 nodes', source='#57 hcb.json habitat.legs',
             basis='H2 accepted (leg part)', geometry='drawn (VAR_RWC_COLLAR); was in the #59 film, not in the #66 review file'),
        dict(id='A4', what='Collar:15-21 stiffened, member radius x1.10 (x1.05 is the floor)', source='#74 collar_fix.json',
             basis='forced: the accepted reroute alone drops lambda to {:.2f} (robust limit {:.1f} MN, below the retained {} MN); x1.05 gives {:.2f}, '
                   'x1.10 {:.2f}'.format(wcr['check']['lam_min'], wcr['check']['robust_lambda_limit_MN'], FIXED['rating_MN'], cfix[0]['lam_static'],
                                         cfix[1]['lam_static']),
             geometry='not drawn: +10 % member radius on collar:15-21; the farm-deck clearance (0.39-0.70 m in #57) is the check before adoption'),
        dict(id='A5', what='Dust Protection System C37K: Stern Shield (100 segments, x -186, r 1-37.6 m), Shield Skirt (84 segments, x 155), '
             'Engine Armour (cowl rings, lips, Crown-face facing), Strike Net (236 tiles)', source='#66 dws.json C37K', basis='W1-W3, W5 accepted',
             geometry='drawn (VAR_DWS_STERN_BROW, _BROW_SKIRT, _STERN_FRAME, _COWL_ARMOUR, _STRIKE_NET)'),
        dict(id='A6', what=f'Engine Armour inner edge from r {cowl["r_in"]:.2f} to r {ca["r_in_m"]:.1f} m; the band joins the Crown-face facing '
             f'(facing r 2.15-{ca["r_in_m"]:.1f} m), same areal mass ({ca["moved_mass_t"]:.2f} t moved)', source='#78 det.json cowl_alt (R1 part)',
             basis=f'forced by the retained {FIXED["ceiling_K"]:.0f} K ceiling: the r 4.35-5.0 m band runs at '
                   f'{det["thermal"]["C37K_WIDE"]["cowl_T_K_trackF"][0]} K (Track F, WIDE); at r 5.0 m the hottest band is {ca["hottest_T_K_trackF"]} K',
             geometry='drawn (VAR_RWC_ENGINE_ARMOUR replaces the #66 cowl and facing plates)'),
        dict(id='A7', what='Stern Shield frame and edge frames in C/SiC instead of CFRP, with sliding joints and flexure posts',
             source='#78 det.json supports, growth (R1 part)',
             basis=f'forced: the frame runs at about {sup["frame_T_K"]} K against a {sup["cfrp_limit_K"]:.0f} K CFRP limit',
             geometry='same members, material changed (VAR_RWC_CSiC); joints not drawn'),
        dict(id='A8', what='Strike Net tiles on the Stern Shield and Engine Armour become a refractory sensor class (acoustic emission on the shaded '
             'edge frames, impact-plasma grids)', source='#78 det.json sensors (R1 part)',
             basis=f'forced: PVDF melts near {det["sensors"]["pvdf_melt_K"]:.0f} K, the stern runs at {det["sensors"]["stern_T_K"][0]}-'
                   f'{det["sensors"]["stern_T_K"][1]} K', geometry='same tile positions, class changed; mass neutral (#78)'),
        dict(id='A9', what='EYE turret table: F1 FORWARD and latched through acceleration and coast (engines off to move), lid closed except budgeted '
             'windows; power loss ends STOWED with lids closed', source='#78 det.json eye_states (T5 proposal)',
             basis='B3 accepted (deployed-and-latched principle); the #66 states kept every turret stowed in acceleration and coast',
             geometry='turret poses re-keyed in the review file (frames 20, 30, 80 and their fiction twins)'),
    ]
    pending = [
        dict(id='P1', what='Two-foil refractory shield between each Engine Armour ring and its L4 cryostat', mass_t=0.9, source='#78 R1',
             why_pending='T1 unanswered; needed only if plume light brings the band behind L4 near the ceiling (E2 OPEN)', geometry='frame 3 only'),
        dict(id='P2', what='Injector-ring guard (facing extended over r 1.95-2.64 m, twelve injector ports)', mass_t=det['bore']['injector_guard']['mass_t'],
             source='#78 R1+G', why_pending='T4 unanswered; removes 0.40 of the 1.01 bore residual; throat contact OPEN', geometry='frame 3 only'),
        dict(id='P3', what='LOW radiator tabs moved forward over the farm (x 76.60-89.65, 430 m2 kept)', mass_t=0.0, source='#57 hcb.json tabs_after',
             why_pending='H2 condition: WSI thermal check open; deficit {low}-{high} kW against a 0 W one-loop-lost margin (#74)'.format(
                 low=r(tg['cases']['low']['low_deficit_W'] / 1e3, 1), high=r(tg['cases']['high']['low_deficit_W'] / 1e3, 1)),
             geometry='frame 3 only (ghost)'),
    ]

    # ---------- mass ledger (t) against the production ledger ------------------------------------------------------------------------
    clo_band = clo['ledger']['net_vs_production_t']['value']
    crown_drawn, crown_free = wc['check']['crown_mass_t'], wcf['check']['crown_mass_t']
    cradle_row = led['fda']['cradle_t']
    legs_t = 2.5                                                         # #57 REPORT section 3: twelve legs, +0.40 m each, Al-Li
    stiff = {f'x{c["radius_factor"]:.2f}': c['added_t'] for c in cfix}
    dps_66 = dws['options']['C37K']['installed_t']
    r1_forced = sup['csic_t'] - sup['cfrp_t'] + sup['edge_frames_csic_t'] - sup['stern_edge_frames_t']
    dps = dps_66 + r1_forced
    rows = [
        dict(item='Bow Shield closure, turrets and stern Lance (#51)', low=clo_band[0], high=clo_band[1], cls='CANDIDATE band; OPEN removals only lower it'),
        dict(item='Crown frame over the FDA cradle row (#74, candidate C)', low=crown_free - cradle_row, high=crown_drawn - cradle_row,
             cls=f'THEORY (PSA check): {crown_free:.1f} t free radius to {crown_drawn:.1f} t drawn radii, less the {cradle_row:.1f} t cradle row the '
                 'frame replaces; upper bounds (hub row unbroken)'),
        dict(item='Collar-leg reroute (#57)', low=legs_t, high=legs_t, cls='ESTIMATE (#57 section 3)'),
        dict(item='Collar:15-21 stiffening (#74)', low=stiff['x1.05'], high=stiff['x1.10'], cls='THEORY (#74 collar_fix)'),
        dict(item='Dust Protection System, #66 C37K + forced #78 items', low=dps, high=dps,
             cls=f'ESTIMATE: {dps_66:.2f} t (#66) + {r1_forced:.2f} t C/SiC frame and edge frames (#78); armour band moved, mass neutral'),
    ]
    tot_lo, tot_hi = sum(x['low'] for x in rows), sum(x['high'] for x in rows)
    nominal = clo_band[1] + crown_drawn - cradle_row + legs_t + stiff['x1.10'] + dps     # the drawn configuration, upper closure band
    dep = d4['drive']['departure_t']; dry = d4['drive']['dry_t']; prop_used = d4['headline']['propellant_t']
    onboard = dep - dry
    f_burn = prop_used / dep
    per_t_c = TRADE['dv_c'] / TRADE['dm_struct_t']
    pend_t = sum(p['mass_t'] for p in pending)

    def mission(dm):
        return dict(dm_t=r(dm, 1), departure_share=r(dm / dep, 4),
                    single_leg_extra_propellant_t=r(f_burn * dm, 1),
                    single_leg_propellant_t=r(prop_used + f_burn * dm, 1), propellant_onboard_t=r(onboard, 1),
                    single_leg_closes=bool(prop_used + f_burn * dm <= onboard),
                    four_burn_c=r(d4['drive']['four_burn_v_c'] + per_t_c * dm, 5))
    mass = dict(rows=[dict(x, low=r(x['low']), high=r(x['high'])) for x in rows], applied_low_t=r(tot_lo), applied_high_t=r(tot_hi),
                applied_nominal_t=r(nominal),
                pending_t=r(pend_t),
                note='against the production ledger (FDA S2, 18,811 t departure): the #59 film disclosed at most about 18 t (closure band plus 2.64 t of '
                     'girder at the #57 screen), the #66 shield 88.8 t sat outside that disclosure, and #74 moved the Crown from a 13.7 t ledger row to a '
                     '154-206 t frame. The Crown term dominates; C3 (titanium at the rating or a FICTIONAL frame with a register entry) decides it.',
                mission_nominal=mission(nominal), mission_low=mission(tot_lo), mission_high=mission(tot_hi + pend_t),
                four_burn_baseline_c=d4['drive']['four_burn_v_c'], four_burn_margin_t=d4['drive']['four_burn_margin_t'],
                trade=TRADE, fictional_crown_alternative=dict(
                    note='indicative only: if C3 made the frame FICTIONAL with the FDA divisor 3 (its 4.8 GPa strength class), the Crown term would fall to about a '
                         'third; the PSA sizing is shell-buckling (stiffness) governed, so that divisor would also need a stiffness advance',
                    crown_t=r(crown_drawn / led['fda']['fictional_divisor'], 1), over_cradle_row_t=r(crown_drawn / led['fda']['fictional_divisor'] - cradle_row, 1),
                    nominal_t=r(nominal - (crown_drawn - crown_drawn / led['fda']['fictional_divisor'])),
                    mission=mission(nominal - (crown_drawn - crown_drawn / led['fda']['fictional_divisor'])),
                    standing='Track F; needs a technology-register entry (K9-like protected change); not applied'))

    # ---------- structure --------------------------------------------------------------------------------------------------------
    def srow(tag, w):
        c = w['check']; fo = c['fda_operations']
        return dict(run=tag, crown_t=r(c['crown_mass_t'], 1) if c['crown_mass_t'] else None, hull_u=r(fo['util_hull_max'], 3), governing=fo['util_hull_governing'],
                    lam_min=r(c['lam_min'], 2), robust_limit_MN=r(c['robust_lambda_limit_MN'], 1), f1_Hz=r(c['f1_full_Hz'], 3))
    structure = dict(rating_MN=FIXED['rating_MN'], lambda_target=FIXED['lambda_target'],
                     runs=[srow('PSA control (rigid district)', wctl), srow('B released frame, released legs', wb), srow('C candidate, released legs', wc),
                           srow('C candidate, free radius', wcf), srow('C candidate, legs rerouted (A3 alone)', wcr)],
                     stiffening=[dict(factor=c['radius_factor'], added_t=r(c['added_t'], 2), lam=r(c['lam_static'], 2),
                                      robust_limit_MN=r(c['lam_static'] * FIXED['rating_MN'] / FIXED['lambda_target'], 1)) for c in cfix],
                     reconciled=dict(config='C at the released station, legs rerouted, collar:15-21 x1.10', hull_u=r(wc['check']['fda_operations']['util_hull_max'], 3),
                                     lam=r(cfix[1]['lam_static'], 2), robust_limit_MN=r(cfix[1]['lam_static'] * FIXED['rating_MN'] / FIXED['lambda_target'], 1),
                                     f1_Hz=r(wc['check']['f1_full_Hz'], 3),
                                     note='hull utilisation from the released-leg C run (the reroute leaves the strength envelope unchanged, #74 section 7); '
                                          'lambda from the stiffening run; f1 below the 0.105/0.095 Hz targets (G3)'),
                     shield_loads=dict(engine_armour_t=r(wc['info']['crown']['shield']['engine_armour_t'], 2), stern_shield_t=r(wc['info']['crown']['shield']['stern_shield_t'], 2),
                                       skirt_t=r(wc['info']['crown']['shield']['skirt_t'], 2), note='#74 carried the #66 masses; the forced #78 frame mass (+1.67 t) '
                                       'is not in its model: 0.2 % of the 1,860 t structure, within the screen, not re-run'),
                     gates=['G1 engine-out isolation transient', 'G2 single-member fail-safety', 'G3 first mode (engine radius in the FDA snapshot)',
                            'G4 WSI thermal check of the LOW tab move', 'joints, fittings, thermal stress, fatigue'])

    # ---------- thermal and power ----------------------------------------------------------------------------------------------------
    rel = det['relay']['C37K_WIDE']
    thermal = dict(
        hot_view_blocked=dws['radiator']['hot_view_blocked']['C37K'], net_rejection_loss=dws['radiator']['net_rejection_loss_share']['C37K'],
        stern_absorbed_GW_trackF=r(rel['absorbed_W'] / 1e9, 2), relayed_onto_hot_MW=r(rel['onto_hot_blades_W'] / 1e6, 1),
        stern_T_K_trackF=[min(det['thermal']['C37K_WIDE']['stern_T_K_trackF'][:-1]), max(det['thermal']['C37K_WIDE']['stern_T_K_trackF'])],
        armour_hottest_K=dict(dws66=det['thermal']['C37K_WIDE']['cowl_T_K_trackF'][0], reconciled=ca['hottest_T_K_trackF']),
        wide_plume_margin_deg=dict(dws66=det['halo']['WIDE']['margin_deg'], reconciled=ca['WIDE']['margin_deg']),
        curtain_loss_ms=[min(x for x in det['thermal']['C37K_WIDE']['stern_trip_survive_s'] if x) * 1e3,
                         max(x for x in det['thermal']['C37K_WIDE']['stern_trip_survive_s'] if x) * 1e3],
        plume_requirement_share=det['plume_allowance']['C37K_WIDE']['limiting'][1]['max_plume_radiated_share'],
        plume_wing_requirement_share=det['halo']['WIDE']['max_share_beyond_edge'],
        strike_net_W=dws['budgets']['power']['strike_net_W'], passive_W=0.0, root_margin='-1.6 GW (unchanged; noted by #66)',
        low_tab_move='not applied (P3)', ledgers_booked=False,
        note='the 1.07 GW on the stern and 90 MW relayed onto the HOT blades are in no ledger yet (T6, E5); the radiator area is unchanged')
    for k in ('curtain_loss_ms',):
        thermal[k] = [r(v, 2) for v in thermal[k]]

    # ---------- protection states (the #66 eight, reconciled) ------------------------------------------------------------------------
    eye = {row['state']: row for row in det['eye_states']['rows']}
    F1_FWD = dict(state='FORWARD', hinge_deg=180.0, polar_deg=0.0, lid='CLOSED')
    STOW = dict(state='STOWED', hinge_deg=0.0, polar_deg=180.0, lid='CLOSED')
    states = []
    for s in st:
        tur = [dict(t) for t in s['mechanisms']['turrets']]
        change = None
        if s['id'] in ('ACCELERATION', 'COAST'):
            tur[0] = dict(F1_FWD); change = 'F1 FORWARD and latched (B3; #78 T5)'
        if s['id'] == 'POWER_LOSS':
            tur = [dict(STOW) for _ in tur]; change = 'POWER_LOSS ends STOWED, lids closed (#78; the #66 snapshot was the retract at 28 deg)'
        unc = [dict(u) for u in s['uncovered']]
        risks = []
        if s['attitude'] in ('ENGINE_FIRST',) or s['id'] == 'FLIP':
            risks.append('E1: an FT-13 curtain loss under thrust strips the inner Stern Shield and inner Engine Armour in 0.5-2.4 ms (no passive stern survives)')
        if s['id'] in ('FLIP', 'POWER_LOSS'):
            risks.append('no forward or independent observation in this state (B3 condition: not accepted as a production requirement)')
        states.append(dict(id=s['id'], attitude=s['attitude'], leads=s['leads'], turrets=tur, turret_change=change, l4=s['mechanisms']['l4'],
                           plumes=s['mechanisms']['plumes'], lance=s['mechanisms']['lance'], uncovered=unc, fiction=[dict(f, credit=0) for f in s['fiction']],
                           residual_risks=risks, eye_finding=(eye.get(s['id']) or {}).get('finding')))

    # ---------- interfaces, access, observation --------------------------------------------------------------------------------------
    dcl = load('dws_clear')['clearances']
    leg = json.loads(OWN['leg_low'].read_text())
    own_cl = json.loads(OWN['clear'].read_text()) if OWN['clear'].exists() else None
    interfaces = [
        dict(interface='Stern Shield ports / engine removal', value='port r 11.94 m vs engine envelope 11.44 m; C/SiC growth moves port centres 0.103 m against 0.5 m',
             status='holds (#66, #78)'),
        dict(interface='Stern Shield / Lance', value='1.0 m port clears stage 1 (0.70 m) and its lane (0.82 m)', status='holds (#66)'),
        dict(interface='Engine Armour / WIDE plume', value=f'inner edge r 5.0 m: WIDE edge angle {ca["WIDE"]["edge_angle_deg"]} deg, margin {ca["WIDE"]["margin_deg"]} deg '
             '(was 7.4); wing share beyond the edge must stay under about 1e-6 (E3)', status='geometry holds; E3 OPEN'),
        dict(interface='Crown-face facing / injector feeds', value='0.03 m to the fuel feed (#66); twelve insulated pass-throughs needed (#78)', status='detail-stage cut-outs; OPEN'),
        dict(interface='Engine Armour / L4 cryostat', value='0.16 m (NARROW) to 1.15 m (WIDE); about 0.13 MW onto each jacket in Track F', status='foil shield P1 pending'),
        dict(interface='Stern Shield posts / Crown hub', value='eight posts 6.7 m; flexure feet for growth', status='load carried in #74; feet OPEN'),
        dict(interface='Shield Skirt / turret swing', value='skirt hangs 6.9 m aft of the swing; deployed heads look past it', status='holds (#66)'),
        dict(interface='Turret sweep / restored truss', value='0.888 m at the stowed end (#51)', status='holds'),
        dict(interface='Collar-leg feet / busway', value='feet straddle the hull rail and Bus1/Bus2 runs (0.004 m at the fitting)', status='fittings as at x 55.51; detail OPEN (#57)'),
        dict(interface='Collar:15-21 stiffening / farm deck', value='+10 % member radius against 0.39-0.70 m (#57)', status='to check before adoption'),
        dict(interface='Ring A aft side', value='0.94 -> 1.60 m to the nearest collar leg', status='improves (#57)'),
        dict(interface='Collar-leg heads / LOW blade front cells', value='member envelope overlaps the front cell by {:.2f} m rerouted against {:.2f} to {:.2f} m '
             'released, at the head end (leg_low_contact.json)'.format(-leg['summary']['rerouted'][0], -leg['summary']['released'][1], -leg['summary']['released'][0]),
             status='existing interface (the legs meet the collar node in the blade plane); #57 reported no contact; blade-root detail OPEN'),
        dict(interface='Envelope', value='aft end x -200; stern x -186, cowl aft face x -199.9; Lance deployed tip x -200.0', status='holds, 0.01 m Lance margin'),
    ]
    access = [
        'Stern Shield: each segment one lift; cools to 600 K about 6 s after cut-off (#78); drones/EVA after the engines are off and the HOT blades no longer load it',
        'Engine Armour: cools in about 15 min; leaves aft with each engine (removal path unchanged)',
        'Crown hub: reached by lifting two HUB segments (#66)',
        'Shield Skirt: from the Bow Shield service routes',
        'Turret heads: EVA drone at the cradle (B4); the H02 window-cartridge path is removed with the wells',
        'Collar-leg feet: on the existing x 55.51 node fittings beside the busway',
    ]
    observation = dict(
        primary='four EYE turrets (B3: one deployed and latched before every burn and every Crown engagement)',
        monitoring='Strike Net (rate and location only, never a view; W5)',
        gaps=[dict(state='FLIP', duration='the assumed 300 s turn until F1/F2 latch OFF_AXIS'), dict(state='POWER_LOSS', duration='until power returns (turrets fail stowed)'),
              dict(state='BRAKING', duration='no look along the velocity inside the plume exclusion cone')],
        independent='OPEN: no piece delivered the independent compact protected emergency observation B3 asks for; the wells were the only passive '
                    'forward view. Requirement, not a design: works with every turret stowed and without ship power, sees the leading hemisphere, '
                    'shares no optics with the EYE turrets.')

    # ---------- conflicts and residual risks ----------------------------------------------------------------------------------------
    conflicts = [
        dict(id='X1', between='#57 H2 (accepted reroute) vs #74', finding=f'the reroute alone drops lambda to {wcr["check"]["lam_min"]:.2f}; its robust limit '
             f'{wcr["check"]["robust_lambda_limit_MN"]:.1f} MN is below the retained 21.77 MN', handling='A4 stiffening added as a forced companion; owner C2'),
        dict(id='X2', between='#66 W3 Engine Armour vs the 2,400 K ceiling (#78)', finding='inner band 2,486 K in Track F', handling='A6 inner edge to r 5.0 m (mass neutral); owner T1'),
        dict(id='X3', between='#66 CFRP frame and PVDF tiles vs #78 temperatures', finding='1,590 K frame, 943-1,590 K stern faces', handling='A7, A8; owner T1'),
        dict(id='X4', between='#66 states vs #51 B3', finding='every turret stowed in acceleration and coast; power-loss snapshot mislabelled', handling='A9; owner T5'),
        dict(id='X5', between='FDA ledger vs #57/#74 Crown', finding=f'{cradle_row:.1f} t cradle row vs a {crown_free:.0f}-{crown_drawn:.0f} t titanium frame',
             handling='both carried; the candidate books titanium; owner C3 (register entry for a FICTIONAL frame)'),
        dict(id='X6', between='#59 film disclosure vs reconciled mass', finding=f'film: at most about 18 t (0.10 %); reconciled: about {nominal:.0f} t '
             f'({nominal / dep * 100:.1f} %) drawn nominal', handling='disclosed here; film text update path F1-F3'),
        dict(id='X7', between='#59 and #67 presentation vs reconciled state', finding='stale geometry, names, numbers and turret poses (section presentation)',
             handling='bounded update path; no render or page change in this PR'),
        dict(id='X9', between='#57 clearance record vs this review file', finding='the collar-leg member envelopes overlap the LOW blade front cells at the '
             'head end, released and rerouted alike; #57 recorded no contact', handling='recorded as an existing blade-root interface (leg_low_contact.json); detail OPEN'),
        dict(id='X8', between='B3 condition vs every piece', finding='no independent emergency observation exists; blind intervals remain', handling='named requirement; owner O1'),
    ]
    residual = [
        dict(id='R1', risk='GAP-BOW: Bow Shield beyond its 2 m stand-off, bow first', value='6,714 expected critical events per reference leg', cls='ESTIMATE, OPEN'),
        dict(id='R2', risk='exhaust bores (end plugs 0.61, injector rings 0.40)', value=f'{dws["residual"]["ref_NOMINAL"]["bores"]:.2f} per reference leg', cls='ESTIMATE, named'),
        dict(id='R3', risk='HIGH dust, inbound braking and short legs', value=f'stern {dws["residual"]["inbound_NOMINAL"]["disc"]:.0f}+{dws["residual"]["inbound_NOMINAL"]["armoured"]:.0f} '
             'inbound NOMINAL; handled only by the mission rule K3', cls='ESTIMATE'),
        dict(id='R4', risk='E1 curtain loss', value='inner Stern Shield and Engine Armour consumable; 0.5-2.4 ms to the ceiling against a 1.4 s trip', cls='THEORY, OPEN'),
        dict(id='R5', risk='E2/E3 plume radiation and wings', value='requirements 2.3e-5 and about 1e-6 of the jet power; unknown', cls='OPEN'),
        dict(id='R6', risk='Crown not qualified', value='G1-G4; no frame single-member fail-safe; f1 0.067 Hz', cls='THEORY'),
        dict(id='R7', risk='observation gaps', value='flip, power loss, along the velocity while braking', cls='CANDIDATE rule'),
        dict(id='R8', risk='heat not booked', value='1.07 GW stern, 90 MW onto HOT blades', cls='THEORY'),
        dict(id='R9', risk='four-burn return', value=f'does not close at 0.016 c before this candidate ({d4["drive"]["four_burn_v_c"]:.4f} c); the candidate lowers it further', cls='ESTIMATE'),
    ]

    # ---------- presentation handoff (#67 page, #59 film) ----------------------------------------------------------------------------
    film_shots = film.get('shots') or []
    vtt = SRC['film_vtt'].read_text()
    stale_caps = [w for w in ('Brow', 'stern disc 61', 'engine fronts 21') if w in vtt]
    page_js = SRC['page_js'].read_text() + SRC['page'].read_text()
    presentation = dict(
        page=dict(route='engineering/protection/', source='lab/variants/whole-ship-dust-protection/site.py --json (#66)', stale=[
            'installed mass 88.8 t (reconciled DPS 90.46 t; the page shows the shield alone, which is right, but not the forced #78 items)',
            'Engine Armour drawn and described from r 4.35 m (reconciled r 5.0 m, band on the facing)',
            'turret poses: all stowed in acceleration and coast; power loss shown at 28 deg (reconciled: F1 forward latched; stowed)',
            'Strike Net described as PVDF and impact-plasma tiles everywhere (stern tiles refractory)',
            'no curtain-loss (E1) or heat-ledger (E5) line; no Crown structure or mass context'],
            update_path='point story_protection.py at a reconciled site.py --json with the same contract (WF_DUST_PROTECTION_SYSTEM), add an E1 row and the '
                        'turret table; the page code is reused unchanged; one small web change, separately approved (every main push publishes)',
            uses_reconciled_names='TERMS' and all(n in page_js for n in ('Stern Shield', 'Engine Armour', 'Shield Skirt'))),
        film=dict(file='lab/studies/mission-replay/film/renders/dpa5_cinema_film.mp4', stale_geometry=[
            'no Stern Shield, Shield Skirt, Engine Armour or Strike Net (the film predates #66): every engine-first shot shows the bare stern',
            'turrets stowed in acceleration and coast (reconciled: F1 forward latched)',
            'collar legs and Crown girder as reconciled (no change needed)'],
            stale_captions=[f'"{w}" appears in the VTT' for w in stale_caps] + [
                'end card: "engine fronts 21, stern disc 61" are the zero-passive DPA-4 counts; with the reconciled stern the reference leg gives 0.015 '
                '(disc) and 0.085 (armoured) plus 1.01 in the bores',
                'end card: "candidates add at most 18 t (0.10 %)"; reconciled nominal about {:.0f} t ({:.1f} %)'.format(nominal, nominal / dep * 100)],
            rerender=[dict(shot=x['id'], film_s=x['film_s'], frames=int(round(x['film_s'] * film['fps'])), why=FILM_STALE[x['id']])
                      for x in film_shots if x['id'] in FILM_STALE],
            update_path=[
                'F1 text only: a revised VTT and end card with the reconciled names and counts (no render)',
                'F2 shot-bounded re-render of the shots listed under rerender with the reconciled geometry, reusing make_cinema.py and the DPA-4 rows; '
                '{} of {} frames at about 15 s per frame per process in the cloud (SW, relative only: about {:.1f} h with two processes)'.format(
                    sum(int(round(x['film_s'] * film['fps'])) for x in film_shots if x['id'] in FILM_STALE), film['frames'],
                    sum(int(round(x['film_s'] * film['fps'])) for x in film_shots if x['id'] in FILM_STALE) * 15 / 2 / 3600),
                'F3 a new final cinematic release: separately gated (issue #79); not started'],
            shots=len(film_shots)))

    adoption = [
        dict(step='canon: EYE telescopes from the Bow Shield wells to the turret heads (owner workbooks G1/G2)', needs='B2 authorization and the optics gate G3'),
        dict(step='technology register / fiction deltas: Crown frame class (C3), K9 rows', needs='protected authorization (K9, W6)'),
        dict(step='production geometry: forward generator without wells, Crown girder, collar legs and stiffening, Dust Protection System generators', needs='one '
             'protected production change with the full pipeline (AGENTS.md step 4) and a new baseline'),
        dict(step='ledgers: Crown mass, DPS mass, stern heat and the 90 MW relay in the WSI/FDA ledgers', needs='T6 and C3 answers, then a ledger change'),
        dict(step='mission: re-run DPA-4 with the reconciled mass (single leg and four-burn)', needs='a goal; this record gives the linear estimate only'),
        dict(step='gates before qualification: G1-G4, E1-E7, plume wing data, joints', needs='research goals'),
    ]

    return dict(variant='lab/variants/reconciled-wayfarer', issue=79, program=61, status='CANDIDATE; lab only; nothing promoted; zero protection credit for every '
                'field, plume, curtain or fiction layer; counts are ESTIMATEs on the dust-impacts rules; structure is a linear screen',
                main=None, pins=PINS, pins_now=pins_now, fixed=FIXED, decisions=DECISIONS, applied=applied, pending=pending, mass=mass, structure=structure,
                thermal=thermal, states=states, interfaces=interfaces, access=access, observation=observation, conflicts=conflicts, residual=residual,
                presentation=presentation, adoption=adoption,
                clearances_rwc=None if own_cl is None else dict(own_cl['summary'], dws_review_reproduced=own_cl['dws_review_reproduced']),
                clearances_66=dict({k: min((x['min_clearance_m'] for x in v if x['min_clearance_m'] is not None), default=None) for k, v in dcl.items()}),
                inputs_hash=digest([SRC[k] for k in sorted(SRC)] + [Path(__file__)]))


# film shots that show something the reconciliation changes (the stern engine first, the Shield Skirt aft of the Bow Shield, F1 in acceleration)
FILM_STALE = dict(climb='F1 stowed under thrust (reconciled: forward and latched)', brow='Bow Shield close: F1 stowed; Shield Skirt absent',
                  coast='F1 stowed in coast', flip='the stern turns into view without the Stern Shield', l4='Engine Armour absent at the L4 close-up',
                  turrets='Shield Skirt absent aft of the Bow Shield', brake='bare stern engine first', brakepass='bare stern; grains pass to the bare stern',
                  arrival='bare stern at rest; power-loss/stow poses')


def main():
    a = argparse.ArgumentParser(); a.add_argument('--check', action='store_true'); a = a.parse_args()
    res = build()
    stale = {k: (v, res['pins_now'][k]) for k, v in PINS.items() if res['pins_now'][k] != v}
    if stale:
        print('WF_RWC predecessor inputs moved:', stale); sys.exit(2)
    if a.check:
        old = json.loads(OUT.read_text())
        old.pop('main', None); new = dict(res); new.pop('main', None)
        same = json.dumps(old, sort_keys=True) == json.dumps(json.loads(json.dumps(new)), sort_keys=True)
        print('WF_RWC check', 'current' if same else 'STALE'); sys.exit(0 if same else 1)
    res['main'] = git_head()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + '\n')
    m = res['mass']
    print('WF_RWC applied {:.1f}-{:.1f} t (nominal {:.1f}), pending {:.1f} t; four-burn {} c; lambda {}; armour {} K'.format(
        m['applied_low_t'], m['applied_high_t'], m['applied_nominal_t'], m['pending_t'], m['mission_nominal']['four_burn_c'],
        res['structure']['reconciled']['lam'], res['thermal']['armour_hottest_K']['reconciled']))


if __name__ == '__main__':
    main()
