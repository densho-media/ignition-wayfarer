"""WSI Phase I review page (artifact) and the register file: problem register, owner decisions, readiness, SSI-1.2 changes.

    python3 work/wayfarer-systems-integration/wsi/build_page.py     # -> results/wsi.html, results/wsi_register.json
"""
import html
import json

from common import R, J, REFS

E = html.escape


def f0(v):
    return '—' if v is None else f'{v:,.0f}'


def f1(v):
    return '—' if v is None else f'{v:,.1f}'


def f2(v):
    return '—' if v is None else f'{v:,.2f}'


def table(head, rows, cls=''):
    h = ''.join(f'<th>{E(x)}</th>' for x in head)
    b = ''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)
    return f'<div class="tw"><table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def register(cp2, cp4, rem, mem):
    pref = cp4['preferred'] or {}
    pr = pref.get('reconverged', {})
    problems = [
        ('WSI-P01', 'OPEN', 'Global stability closure: strength-sized structure reaches lambda 0.63 static / 1.02 follower at departure (target 1.95). Closure costs '
         'stiffening mass: Al +313..516 t, CFRP-HM rails +187..260 t (round 1, not yet closed).', 'PSA (closure) + WSI (loop)'),
        ('WSI-P02', 'OPEN', 'I-08 spin resonance: first global mode 0.047 Hz (departure) to 0.072 Hz (end) crosses the 0.068 Hz ring spin during every burn; '
         'closure target f1 >= 0.095 Hz at all states.', 'PSA / owner rule'),
        ('WSI-P03', 'OPEN', 'Mass spiral: each tonne of dry mass costs ~3.9 t of departure; Al stability closure moves the point +6..10 % and must be resized.', 'WSI'),
        ('WSI-P04', 'RESOLVED', 'Hub-cone aft legs crossed the MRU flight lane (members 3091/3095, x 91.2): the two legs beside az 255/285 omitted; mru_violations() = 0.', 'PSA'),
        ('WSI-P05', 'OPEN', 'Hub path capped: the 1.9 m hub bore can only thicken; AL5083 fails (util 1.07), Ti-6Al-4V passes; the stability mode keeps returning '
         'to the hub. Favours the bypass interface if it closes.', 'PSA'),
        ('WSI-P06', 'RESOLVED (rule + area)', f'LOW at the joint point: nominal -103 kW, one loop lost -305 kW. Grow LOW tabs by '
         f'{rem["c14"]["low_growth"]["area_m2"]["one_loop_lost"]:.0f} m2 so one loop lost carries nominal; recovery capped at 100 %.', 'ISSA thermal'),
        ('C-01', 'PARTLY RESOLVED', f'Shutdown bridge vs defense buffer: dedicated {rem["c01"]["dedicated"]["mass_t"]:.1f} t store on the services bus; defense keeps '
         '209 MJ. Pump power at part flow depends on the EM-pump fixed losses (0.3-30 %); the shutdown transient (decay heat, Li freeze) stays OPEN.', 'ISSA + Track R'),
        ('C-11', 'RESOLVED (pending EOS check)', 'He-3 at 3.0 K with the consistent density (61.6, not 58.61 kg/m3) and 8 % ullage allows +0.3 K; bulk hold time '
         'with one head lost ~1 year; destratification pumps per vessel.', 'ISSA cryo'),
        ('C-14', 'RESOLVED', 'One LOW loop lost: cryocoolers capped at 100 %, re-cool at reduced rate; vessel hold times 244 d (H2) to 572 d (D2); no 332 K float.', 'ISSA'),
        ('I-01', 'IN PROGRESS', 'Operating point converged with the PSA structure (this phase); final closure pending.', 'WSI'),
        ('I-02', 'RESOLVED', 'L2 station x 41.0 carried by a module frame (PSA III.0: utilisation 0.81 H).', 'PSA'),
        ('I-03', 'OPEN', 'LOW tab lugs and spar (now with the grown tabs): first mode >= 1 Hz, tip <= 0.30 m.', 'PSA / ISSA'),
        ('I-04', 'OPEN', 'EXT-TA rail lugs EXT-L1..L4 on the aft frames.', 'PSA'),
        ('I-05', 'RESOLVED', f'H6a slides: FE axial span at departure {mem["checks"][-1]["axial_span_mm"]:.0f} mm whole ship, within the slide travel per section.', 'ISSA / PSA'),
        ('I-06 / J-01', 'CLOSED (not adopted)', 'Defense-buffer relocation not needed: the dedicated shutdown store removes the C-01 conflict; yard-only aft route stays.', 'ISSA'),
        ('I-07', 'OPEN (requirement set)', 'TAC 600-800 Hz and EM-pump 50-400 Hz: unit mounts isolated (5-10 Hz mount mode, transmissibility < 4 % at 50 Hz); frame local '
         'modes not tuned.', 'PSA / ISSA'),
        ('I-08', 'OPEN', 'See WSI-P02.', 'PSA / owner'),
        ('J-02', 'CLOSED', 'Concept G screened: no aft location outside the excluded x -70..-20 holds more than ~3 % of the H2 (G-HULL); annular storage between the '
         'HOT blades is not feasible (MW-class 20 K load, blocks HOT view).', 'WSI'),
        ('J-03', 'DONE', 'MRU forward end x 92.0 kept; cone legs adjusted (WSI-P04).', 'ISSA / PSA'),
        ('WSI-P07', 'OPEN', 'Thrust convention: with thrust on the four nozzle pickups (not the 12 ring nodes) the ring-node HM closures drop to 0.72-0.80; '
         'the nozzle-thrust reruns (a43e132) restore lambda 1.95: bypass HM 1,275.9 t FE (+171 t aft cage), hub HM 1,413.5 t; f1 at departure 0.091 / 0.084 Hz '
         'vs 0.095 (I-08 short ~4 %), both stopped at the 16-pass cap. The f1 continuation D_byp_ring_HM_nozf1 (a2d08ee) closes both: 1,284.9 t FE, lambda 1.95-2.01, f1 0.0950 / 0.121 / 0.141 Hz; '
         'end fitting closed in D_byp_ring_HM_lead (dd6b3dd): 1,283.0 t FE, lambda 1.99 / 2.04 / 2.15, f1 0.098 / 0.125 / 0.145 Hz, no member strength-short; '
         'reconverged point 13,642 t (+3.3 % over the sizing point; one re-size at the new point remains). '
         'Original critical strain energy in the spine, tie:03, aft frames and rails. All ring-node lambda (Phase II, round 1) are unconservative screening values. '
         'Puller sensitivity (same thrust at the Brow) is stable to 12: the problem is the compression path (research finding, not a proposal).', 'PSA'),
        ('WSI-P08', 'OPEN', 'Closed-loop TVC: on the nozzle-thrust bypass point (1656bc4) stable at all states with a 0.004 Hz attitude loop and 0.03 Hz sensor roll-off (gain margin x2, delay x2-3); confirmed on nozf1 (k +-15 %, mass +-10 % stable); unstable with an aft IMU (doubling 70-280 s), 3x delay or damping 0.002 at all states (slow, detectable): notch or IMU at the bending node in Phase IV. Earlier PD loop was only marginally stable (min damping 0.0006, negative at left 0.5/0); aft IMU unstable. A structural '
         'notch filter or IMU near the bending node is a design requirement. Ring spin 2x (0.133 Hz) sits on the second bending pair at left 0.5/0 (1-3 %).', 'PSA / ISSA GNC'),
        ('RAD-R', 'OPEN (Track R)', 'Radiation: independent Track R item; no crew-safety claim is made here.', 'Track R')]
    decisions = [
        ('WSI-D1', 'Structural interface at the rotor bay: hub path (capped, needs Ti) or bypass collar (closes better at left 0, heavier collar).',
         'Recommend bypass (TD-F): the only variant that closes lambda 1.95 and f1 0.095 Hz with nozzle thrust (lead 1,283.0 t FE). It is a habitat-interface change and needs owner approval.'),
        ('WSI-D2', 'Rail material: CFRP-HM (Track R) for the primary longerons, Al-Li frames and Ti hub/pickups.', 'Recommend: saves ~270-350 t structure and ~1 kt '
         'departure against Al at equal lambda; no fictional material needed.'),
        ('WSI-D3', 'Propellant arrangement: keep T-A (stretched farm).', 'Recommend: T-B costs +0.8 kt for modularity; G is not feasible outside the excluded zone.'),
        ('WSI-D4', 'Which profile sizes the ship: 0.016 c maximum (13.2 kt) or a reference profile (0.014 c: 10.5 kt; 0.012 c: 8.4 kt).',
         'Owner choice; 0.016 c stays the maximum reference until decided.'),
        ('WSI-D5', 'I-08: stiffen to f1 >= 0.095 Hz, or an operating rule (spin-down / balance limits in burns).', 'Recommend stiffness if its mass is < 5 %; else the rule.'),
        ('WSI-D6', 'C-11: He-3 at 3.0 K, corrected density, 8 % ullage.', 'Recommend (after an EOS check).'),
        ('WSI-D7', 'C-01: dedicated 2.4 t shutdown store; defense buffer stays whole.', 'Recommend.'),
        ('WSI-D8', 'C-14: LOW tab growth (~350 m2) + 100 % recovery cap with one loop lost.', 'Recommend.')]
    ssi12 = ['Farm vessels, cryo stations and the Brow translation follow the WSI farm stretch (cg and masses from the WSI tanks block)',
             'Hub cone: the two aft legs beside az 255/285 omitted; MRU rail forward end stays x 92.0 (mru_violations = 0)',
             'Hub path material Ti-6Al-4V (AL5083 fails at 22 MN)', 'Primary longerons CFRP-HM (pending WSI-D2); frames Al; pickups and thrust ring Ti',
             'New item: dedicated shutdown store on the services bus x -92..-80 (LOW cold plate, cell limit 330 K)', 'LOW tabs grown ~350 m2 (lugs I-03 re-checked)',
             'Structural requirement f1 >= 0.095 Hz at all depletion states (I-08) next to lambda >= 1.95',
             'He-3 vessels: ullage 8 %, density 61.6 kg/m3 at 3.0 K; destratification pump per He-3 vessel']
    readiness = [('Shared configuration (WSI-0.1, one authority, regenerates)', 'READY'), ('Coupled convergence (numerical)', 'READY'),
                 ('Physical satisfaction: stability + I-08', 'NOT YET (closure runs)'), ('Propellant arrangement', 'READY (T-A)'),
                 ('Integrated 3D model and checks', 'READY (CP3 file)'), ('Thermal / electrical at the joint point', 'READY with WSI-D7/D8'),
                 ('Shutdown transient (C-01)', 'OPEN'), ('Radiation / crew dose', 'OPEN (Track R)'), ('Canon / Drive / production', 'UNCHANGED (not authorised)')]
    return dict(problems=problems, decisions=decisions, ssi_1_2=ssi12, readiness=readiness)


def closeout_register(co):
    """WSI-1.0 closeout: D1-D8 implementation, problem states, six-state readiness, production readiness, WSI-D9."""
    L = co['ledger']; S = co['structure']; D = co['dynamics']; sy = co['systems']; he = co['he3']; itf = co['interfaces']
    f1 = S['f1_Hz']; f1min = min(f1.values()); lam = S['lam_min']; low = sy['low']; st = sy['store']; tl = sy['thermal_ledger']
    sc = D.get('spin_scan') or []; band = D.get('band15_2x_left') or []
    chk = {c['check']: c for c in S['checks']}
    impl = [
        ('D1', 'APPROVED', f'Bypass TD-F is the preferred fictional configuration: collar around the rotor bay, ring bearings and couplings on the stationary spine; '
                           f'hub path kept as a research alternative (it does not close: f1 {min(co["compare"][1]["f1_Hz"].values()):.3f} Hz, radial deflection '
                           f'{co["compare"][1]["radial_mm"]:.0f} mm, hub bore REVIEW). Both rings, walkability, stationary-hub access, crew transfer, ECLSS and dynamic clearance checked (section C5).'),
        ('D2', 'APPROVED', 'CFRP-HM longerons (laminate 0-deg tube, Fc 450 MPa with notch knockdown), Al-Li 2195-class frames, diagonals, module frames, deck and collar, '
                           'Ti-6Al-4V pickups, thrust ring, transitions and explicit joints. Material, laminate and assembled (joint factor, K) properties are separate; '
                           'temperature and radiation limits listed per material. No CNT; FT-10 stays a sensitivity.'),
        ('D3', 'APPROVED', 'T-A is the reference propellant arrangement, T-B the modular alternative; G closed negative; no T-C.'),
        ('D4', 'APPROVED', '0.016 c is the maximum sizing velocity. Profiles recomputed from the final ship, split into FLOWN (same ship, less propellant) and DESIGN (a smaller ship sized for the lower velocity, ESTIMATE).'),
        ('D5', 'APPROVED', f'I-08 closed by stiffness: min lambda {lam:.2f} (>= 1.95) and f1 {f1min:.4f} Hz (>= 0.095) at every depletion state; spin-down only as contingency.'),
        ('D6', 'CONDITIONAL', f'H1 at 3.0 K, 61.6 kg/m3, 8 % ullage, destratification pumps. EOS check: {he["status"]} The control band is cut to +-0.15 K (the +0.3 K of the earlier H1 is invalid near the critical point). Volume unchanged.'),
        ('D7', 'APPROVED', f'Dedicated store {st["mass_t"]:.2f} t (usable {st["usable_J"]/1e6:.0f} MJ for a {st["bridge_worst_J"]/1e6:.0f} MJ worst bridge, nameplate {st["nameplate_J"]/1e6:.0f} MJ at DoD 0.8 and SOH 0.8, '
                           f'{st["discharge_power_W"]/1e6:.1f} MW at <= 60 C); defense buffer {st["defense_buffer_J"]/1e6:.0f} MJ untouched. 2.4 t grew to {st["mass_t"]:.2f} t because the pulse C-rate governs. C-01 transient OPEN.'),
        ('D8', 'APPROVED (+ WSI-D9 A)', f'LOW grows {low["planform_m2"]:.0f} m2 planform '
                           f'(= {low["growth_area_m2"]:,.0f} m2 radiating faces; the 351 m2 starting figure was planform at the ideal flux) so one lost loop carries nominal; recovery at the reduced rate; no 332 K. '
                           f'It fits inside the Brow shadow (r <= 37 m) and stays aft of the ring sweep (forward end x 93.4 unchanged) by moving the LOW/WARM boundary {low["placement"]["shift_m"]:.1f} m aft, '
                           f'which raises WARM from {low["placement"]["T_warm_K"][0]:.0f} to {low["placement"]["T_warm_K"][1]:.0f} K: above the FT-09 451 K baseline; owner chose WSI-D9 option A (489 K) on 2026-12-02.')]
    problems = [
        ('WSI-P01', 'CLOSED', f'Global stability: min lambda {lam:.2f} (nozzle-pickup thrust, follower and static, 5 depletion states).'),
        ('WSI-P02 / I-08', 'CLOSED (stiffness)', f'f1 {f1["1.0"]:.4f} / {f1["0.5"]:.4f} / {f1["0.0"]:.4f} Hz at left 1 / 0.5 / 0, above the 0.0667 Hz 1x spin and the 0.095 Hz rule.'),
        ('WSI-P03', 'CLOSED', f'Mass spiral converged: departure {L["departure_t"]:,.0f} t, last structure change {co["convergence"][-1].get("delta_t", 0):+.1f} t (< 2 t).'),
        ('WSI-P07', 'CLOSED', 'Thrust convention: all results at the 4 nozzle pickups; ring-node values historical.'),
        ('WSI-P08', 'BOUNDED (PSA/GNC)', 'Closed-loop TVC on the final structure: an IMU at the bending node (x ' + f"{D['states'][0]['node_imu_x']:.0f}" + ') with the slow attitude loop passes every criterion at '
                     + ', '.join(f"left {k}" for k, v in D['node_imu_summary'].items() if not v) + '; failing: '
                     + ('; '.join(f"left {k}: {', '.join(v)}" for k, v in D['node_imu_summary'].items() if v) or 'none')
                     + '. Requirement: total loop latency <= 2x nominal (delay margin x3 at departure). The scheduled notch (zz 0.02, zp 0.40) as drawn costs phase and does not pass at departure; '
                     'the forward IMU (x 40) and the aft IMU fail with baseline damping 0.002. Hardware-in-the-loop, measured damping and a tuned notch remain PSA/GNC items.'),
        ('WSI-P09', 'OPEN (Track R)', 'He-3 reference EOS check (HEPAK/REFPROP-class) of the 3.0 K density and the +-0.15 K band; bounded here by two independent representations.'),
        ('WSI-P10', 'OPEN (PSA/GNC)', f'2x ring-spin crossing: f1 sweeps {sc[0]["f1_Hz"]:.3f} -> {sc[-1]["f1_Hz"]:.3f} Hz and passes 0.1333 Hz near left {", ".join(f"{a:.1f}-{b:.1f}" for a, b in (c["between_left"] for c in D.get("crossing_2x") or []))}; '
                     f'within +-15 % at left {", ".join(f"{x:.1f}" for x in band)}. Excitation is ring imbalance (2x per rev); requirement: ring balance spec, structural damping >= 0.5 %, '
                     'transit the band once per burn; spin-down only as contingency (D5).' if sc else 'spin scan pending'),
        ('WSI-P11', 'CLOSED', 'TD-D aft deck layer moved 0.65 m forward (x 107.65) to clear the ring sweep (was -0.42 m); re-closed.'),
        ('WSI-P12', 'CLOSED', 'MRU yard lane (r 3.6 +- 0.85 at az 255/285): diag:14 and collar:14 tubes reached 0.10 m into it and five module frames and three rails sat inside the 0.05 m clearance; '
                    'these groups keep their area (mass, axial stiffness) with a smaller radius and thicker wall (final.py LANE caps), re-closed. MRU forward end x 92.0 unchanged.'),
        ('WSI-P13', 'BOUNDED (Track R)', 'Thermal bulkhead with L2 forward: the flat three-layer stack faces the 896 K L2 sheet, and the production study gives a flat stack a cold face near 900 K, so no venting lean; '
                    'the layer temperatures with L2 in front are bounded, not solved. A coupled bulkhead / L2 radiative model is the open item.'),
        ('WSI-P14', 'CLOSED', 'Radiator angular reference: ISSA wrote the blade planes as (90, 210, 330), the storage sectors; the production blades are at 30 / 150 / 270. '
                    'All WSI/PSA blade-attached items, the review model and the view factors now read blades.py (production phase + 120 k); 3 planes, invariant automated.'),
        ('WSI-P15', 'CLOSED', 'H6a trunks vs blade truss: ISSA trunks overlapped the 3 m production truss root chords by 0.37 m. Four-trunk column on the -z face (2.17 m off the plane), '
                    '0.15 m clear of the root chords and of the claimed casing envelope (r 6.12, spine_casing pack: built minimum 0.215 m), access panels 2.5 deg; root shading costs 123.0 MW of HOT reserve '
                    '(reactive 76.3 MW left; 91.6 MW when the clearance was taken to the bare casing skin r 6.0, which left 95 mm to the built module bands).'),
        ('WSI-P16', 'CLOSED', 'LOW tabs vs bypass collar truss: on the real planes the in-plane tab ran through the collar (gap -0.96 m). Split into two single-face panels at +-1.0 m, same face area, +7.16 t.'),
        ('C-01', 'PARTLY RESOLVED', 'Store sized (D7); the shutdown transient (decay heat, Li freeze) stays OPEN for Track R.'),
        ('C-11', 'CONDITIONAL', 'D6 with the corrected band; WSI-P09 open.'),
        ('C-14', 'RESOLVED', f'LOW growth; nominal margin {tl["low"]["nominal_margin_W"]/1e3:+.0f} kW, one loop lost {tl["low"]["one_loop_margin_W"]/1e3:+.0f} kW, recovery both loops {tl["low"]["recovery_both_loops_margin_W"]/1e3:+.0f} kW (partial 125 % re-cool).'),
        ('I-03', 'CLOSED', 'LOW tabs split into two single-face panels straddling the collar truss (WSI-P16); one clevis lug per panel on the collar nodes, first mode >= 1 Hz kept.'),
        ('I-04', 'CLOSED', itf['I-04 EXT-TA lugs']['verdict']),
        ('I-05', 'CLOSED', f'Structural shortening {chk.get("I-05 H6a slide travel", {}).get("structural_shortening_mm", 0):.0f} mm of the H6a trunk span; within slide travel; hot growth in bellows.'),
        ('I-07', 'CLOSED (requirement)', ' / '.join(f'{k}: {v["verdict"]}' for k, v in itf.items() if k.startswith(('L2', 'cryo')))),
        ('I-08', 'CLOSED', 'See WSI-P02.'),
        ('RAD-R', 'OPEN (Track R)', 'Radiation dose: no crew-safety claim.')]
    d9 = ('WSI-D9', 'WARM loop temperature for the LOW growth (D8 consequence)', [
        ('A: one-loop-lost growth, WARM 489 K (CHOSEN by the owner 2026-12-02)', 'Implements D8 as approved; WARM water at about 2.1 MPa saturation, design 2.5 MPa; FT-09 junction 523 K keeps 35 K margin.'),
        ('B: nominal +10 % only, WARM about 476 K', 'Smaller shift; one lost LOW loop needs a cooler derate.'),
        ('C: nominal only, WARM about 463 K', 'Closest to FT-09; one lost loop needs the surge cap and a longer re-cool.')])
    six = [('Numerical convergence', 'REACHED', f'coupled loop structure -> propellant -> tanks -> cryo -> radiators -> loads -> structure; last change {co["convergence"][-1].get("delta_t", 0):+.1f} t'),
           ('Structural calculation closure', 'REACHED (screening FE)', f'lambda {lam:.2f}, f1 {f1min:.4f} Hz, max utilisation {S["max_utilisation"]:.2f}; linear buckling and beam FE, no nonlinear or test data'),
           ('Spatial integration', 'REACHED with notes' if not any(c['verdict'] == 'CLASH' for c in S['checks']) else 'OPEN (clash)', 'bypass vs rings, hub bore, MRU lanes, LOW tabs, deck vs sweep; see C5'),
           ('Fictional acceptance (Track F)', 'READY FOR OWNER REVIEW', 'D1-D8 implemented; WSI-D9 decided (A, WARM 489 K); FT-09 revision approved for WSI-1.0, applied at promotion'),
           ('Remaining science', 'OPEN', 'C-01 shutdown transient, WSI-P09 He-3 EOS, WSI-P08/P10 hardware GNC and damping, RAD-R dose, CFRP-HM radiation qualification'),
           ('Production readiness', 'NOT STARTED (next task)', 'promotion into data/ and the generators after owner review; production geometry unchanged here')]
    prod = ['Parameters: structure families, sections and materials (wsi_config.json structure/structural_materials) into data/wayfarer_3d.toml with PROTOTYPE status',
            'Generators: bypass collar, TD-D deck (x 107.65), Ti fittings and the guide ring into src/wayfarer/components/ (structure system 11_STRUCTURE)',
            f'Farm stretch and Brow translation (ship {co["ledger"]["dimensions"]["ship_length_m"]:.1f} m), LOW/WARM boundary, shutdown store and He-3 pumps',
            'Technology register: apply the approved FT-09 revision (WSI-D9 A, WARM 489 K) to its adopted values; FT-10 stays sensitivity',
            'Baseline: full pipeline, accept a new geometry baseline, runtime export (Godot), then Pages through main']
    return dict(implementation=impl, problems=problems, decision_d9=d9, readiness_six=six, production=prod)


def radiator_html():
    rad = J(R/'final'/'radiators.json')
    try:
        au = J(R/'final'/'review_radiator_checks.json')
    except Exception:  # noqa: BLE001
        au = {}
    lay = rad['layout']; rc = rad['recalc']; hr = rc['hot_reserve']; h6 = rc['h6a']
    zones = [('HOT', f'{lay["hot_x"][0]:.2f} – {lay["hot_x"][1]:.2f}', f'{lay["T_K"]["HOT"]:.0f}', f'{lay["hot_length_m"]:.2f} (ISSA {lay["hot_length_issa_m"]:.2f})'),
             ('Bulkhead (3 flat layers)', ' / '.join(f'{x:.2f}' for x in lay['bulkhead_layers_x']), '—', 'non-emitting'),
             ('L2', f'{lay["l2_x"][0]:.2f} – {lay["l2_x"][1]:.2f}', f'{lay["T_K"]["L2"]:.0f}', f'{lay["l2_length_m"]:.2f}'),
             ('L2/WARM expansion joint', f'{lay["l2_warm_joint_x"][0]:.2f} – {lay["l2_warm_joint_x"][1]:.2f}', '—', 'non-emitting'),
             ('WARM', f'{lay["warm_x"][0]:.2f} – {lay["warm_x"][1]:.2f}', f'{lay["T_K"]["WARM"]:.0f}', f'{lay["warm_x"][1]-lay["warm_x"][0]:.2f}'),
             ('LOW (incl. WSI-D8 growth)', f'{lay["low_x"][0]:.2f} – {lay["low_x"][1]:.2f}', f'{lay["T_K"]["LOW"]:.0f}', f'{lay["low_x"][1]-lay["low_x"][0]:.2f}'),
             ('LOW tabs (split panels, ±1.0 m)', f'{lay["low_tabs_x"][0]:.2f} – {lay["low_tabs_x"][1]:.2f}', f'{lay["T_K"]["LOW"]:.0f}', 'r 31.5–37.0')]
    vf = [(E(r['section']), f'{r["issa_literal"]:.4f} / {r["issa_literal_no_bulkhead"]:.4f}', f'{r["production"]:.4f} / {r["production_no_bulkhead"]:.4f}', 'yes' if r['identical'] else 'NO') for r in rc['view_factors']['rows']]
    res = [(E(a), f'{b/1e6:+,.1f}') for a, b in hr['items']]
    res += [('Nominal reserve before → after', f'{hr["nominal_before_W"]/1e6:,.1f} → {hr["nominal_after_W"]/1e6:,.1f}'),
            ('Reactive reserve before → after', f'{hr["reactive_before_W"]/1e6:,.1f} → {hr["reactive_after_W"]/1e6:,.1f}')]
    tr = [(E(c['trunk']), f'{c["az_deg"]:+.2f}°', f'{c["casing_clear_m"]:.2f}', f'{c["truss_clear_m"]:.2f}', f'{c["panel_clear_deg"]:.1f}°') for c in h6['checks']]
    own = [(E(o['component']), E(o['geometry']), E(o['mass']), E(o['area'])) for o in rad['owners']]
    near = [(E(n['object']), f'{n["clearance_m"]:.3f}', f'{n["blade"]:.0f}°', E(n['trunk'])) for n in (au.get('h6a_clearance') or {}).get('nearest', [])[:6]]
    pil = au.get('planes_in_layer') or {}
    acc = [('Exactly 3 physical blade planes in complete and exterior layers', ', '.join(f'{k}: {v}' for k, v in pil.items()) or 'not run'),
           ('Blade planes = production phase + 120 k (automated invariant)', 'PASS' if not rad['invariant'] and not au.get('invariant') else E(str(rad['invariant']))),
           ('Simplified WSI thermal plates in complete or exterior', ', '.join(f'{k}: {len(v)}' for k, v in (au.get('engineering_proxies_in_complete_or_exterior') or {}).items())),
           ('Production THERMAL assembly hidden (one geometry per component)', ', '.join(f'{k}: {"visible" if v else "hidden"}' for k, v in (au.get('production_thermal_visible') or {}).items())),
           ('Production inspect: blade rotation, WF.RADIATOR count, zone cells on blade planes', 'added to validation/inspect.py WF_THERMAL; see validation'),
           ('Production unit tests (RadiatorPlanes)', 'tests/test_radiator_zones.py, 12 tests')]
    figs = [('final/before/before_section_radx.jpg', 'BEFORE: transverse cut at x 60 through the old review blend. Six planes: the production blades at 30/150/270 plus WSI plates at 90/210/330'),
            ('final/cam_wsi_wsi_16b_section_radiator_planes_radx.jpg', 'AFTER: the same cut. Three planes at 30/150/270, WSI sections on the production blades'),
            ('final/before/before_section_root.jpg', 'BEFORE: blade roots, ISSA H6a trunks inside the 3 m blade truss'),
            ('final/cam_wsi_wsi_16b_section_radiator_planes_radroot.jpg', 'AFTER: blade roots, the four-trunk H6a column on the −z face, clear of truss, casing and crawler rail'),
            ('final/before/cam_wsi_wsi_02_exterior_complete.jpg', 'BEFORE: exterior'),
            ('final/cam_wsi_wsi_02_exterior_complete.jpg', 'AFTER: exterior, three blades'),
            ('final/cam_wsi_wsi_02_exterior_therm.jpg', 'AFTER: thermal farm, HOT / L2 / WARM / LOW on each blade'),
            ('final/cam_wsi_wsi_07b_thermal_engineering_therm.jpg', 'AFTER: engineering layer only, functional colours'),
            ('final/cam_wsi_wsi_07_thermal_bulk.jpg', 'AFTER: the flat three-layer bulkhead between HOT and L2')]
    fig = ''.join(f'<figure><img src="{i}" alt="{E(c)}" loading="lazy"><figcaption>{E(c)}</figcaption></figure>' for i, c in figs)
    return f"""<section id="r0" class="close"><h2>Radiator geometry correction · three blades on the production planes</h2>
<p><b>Root cause.</b> {E(rad['root_cause'])}</p>
<p><b>Correction.</b> One angular reference (<code>wsi/blades.py</code>) reads the blade planes from <code>data/wayfarer_3d.toml</code> ({E(str(rad['reference']['blades']))}). Every WSI and PSA input that carried the literal is rewritten from it, and the review model draws the radiators with the production generators, extended for an L2 section, instead of a second set of plates. Simplified WSI thermal plates appear only in the engineering layer. The production ship is unchanged.</p>
<section class="figs">{fig}</section>
<h3>R1 · Graded blade, forward to aft (x m)</h3>{table(['Zone', 'x m', 'T K', 'Length m'], zones)}
<p class="mut">Width {lay['width_m']:.1f} m, physical HOT area {lay['physical_area_m2']:,.0f} m² per face per blade. HOT fin manifolds: {lay['manifolds_per_blade']} per blade at {lay['manifold_pitch_m']} m pitch, pointing forward. {E(rad['bulkhead'])}</p>
<h3>R2 · View factors (receiving section to the HOT region of the other two blades; with / without bulkhead)</h3>{table(['Section', 'Old literal', 'Production planes', 'Identical'], vf)}
<p class="mut">{E(rc['view_factors']['finding'])}</p>
<h3>R3 · HOT reserve (MW)</h3>{table(['Item', 'MW'], res)}
<p class="mut">{E(hr['note'])}. Both reserves stay positive.</p>
<h3>R4 · H6a supply/return trunks</h3><p>{E(h6['note'])}</p>{table(['Trunk', 'Azimuth vs blade', 'Casing clear m', 'Truss clear m', 'Access panel clear'], tr)}
{table(['Nearest built object', 'Clearance m', 'Blade', 'Trunk'], near) if near else ''}
<h3>R5 · One physical component, one geometry</h3>{table(['Component', 'Geometry owner', 'Mass owner', 'Area'], own)}
<h3>R6 · Acceptance</h3>{table(['Check', 'Result'], acc)}
</section>"""


def closeout_html(co, creg):
    L = co['ledger']; S = co['structure']; D = co['dynamics']; P = co['profiles']; itf = co['interfaces']
    conv = [(E(r['tag']), f1(r.get('sized_for_structure_t')), f1(r['structure_fe_t']), f1(r.get('stiffening_t')), f2(r['lam_min']),
             f'{min(r["f1_Hz"].values()):.4f}', 'yes' if r['closed'] else 'no', f0(r.get('departure_t')), f1(r.get('delta_t')), E(r['note'])) for r in co['convergence']]
    mp = L['mass_properties']
    mpr = [(E(k), f0(v['mass_t']), ' / '.join(f'{x:.2f}' for x in v['cg_m']), ' / '.join(f'{x:.3e}' for x in v['inertia_kg_m2'])) for k, v in mp.items()]
    led = [('Departure', f0(L['departure_t'])), ('Dry (departure minus loaded propellant)', f0(L['dry_t'])), ('End of mission (dry + residual)', f0(L['end_of_mission_t'])),
           ('Installed structure (FE + casing + ring structure)', f1(L['structure_installed_t'])), ('  of which FE members and joints', f1(L['structure_fe_t'])),
           ('Tankage', f0(L['tankage_t'])), ('Usable propellant', f0(L['propellant_usable_t'])), ('Loaded propellant', f0(L['propellant_loaded_t'])),
           ('Residual and boil-off reserve', f1(L['residual_reserve_t'])), ('Payload category (ECLSS CO2 reserve)', f2(L['payload_t'])), ('WSI rows (store, LOW growth, He-3 pumps)', f2(L['wsi_rows_t'])),
           ('Ship length m', f1(L['dimensions']['ship_length_m'])), ('Acceleration g (departure / end)', f'{L["acceleration_g"]["departure"]:.3f} / {L["acceleration_g"]["end"]:.3f}')]
    fam = [(E(k), f1(v)) for k, v in sorted(S['by_family_t'].items(), key=lambda kv: -kv[1])]
    stab = [(f'{s["left"]:.2f}', E(s['case']), f2(s['lam']), f'{s["f1"]:.4f}') for s in S['stability_5_states']]
    dfl = S['deflection_departure'] or {}
    dyn = [(f'{s["left"]:.2f}', ' / '.join(f'{x:.3f}' for x in s['f_elastic_Hz']), f0(s['node_imu_x']), 'yes' if s['baseline_zeta0002'] else 'no',
            'yes' if s['baseline_aft_imu'] else 'no', 'yes' if s['notch_imu40'] else 'no', 'yes' if s['node_imu'] else 'no', 'yes' if s['notch_node_imu'] else 'no',
            'yes' if s['notch_aft_imu'] else 'no') for s in D['states']]
    scan = ' · '.join(f'{x["left"]:.1f}: {x["f1_Hz"]:.4f}' for x in D.get('spin_scan') or [])
    chk = [(E(c['check']), E(json.dumps(c.get('worst') or {k: v for k, v in c.items() if k not in ('check', 'verdict', 'note')}, default=lambda o: round(o, 3))[:160]), E(c['verdict'])) for c in S['checks']]
    i07 = [(E(k), str(v['members']), E(f'{v["band_Hz"][0]:.0f}-{v["band_Hz"][1]:.0f}'), E(v['verdict'])) for k, v in itf.items() if 'band_Hz' in v]
    cmp_ = [(E(c['name']), f1(c['structure_fe_t']), f1(c['stiffening_t']), f2(c['lam_min']), f'{min(c["f1_Hz"].values()):.4f}', 'yes' if c['closed'] else 'no',
             f0(c['radial_mm']), f0(c['lateral_mm']), E(' · '.join(f'{k.split(" (")[0]}: {v}' for k, v in c['checks'].items()))) for c in co['compare']]
    prof = []
    for r in P['rows']:
        b = r.get('burns') or []
        prof.append((E(r['kind']), f'{r["v_c"]:.3f} c', f0(r['departure_t']), f0(r.get('propellant_t')), f1(r.get('ship_length_m')),
                     E(' · '.join(f'{x["a_start_g"]:.2f}-{x["a_end_g"]:.2f} g {x["days"]:.0f} d' for x in b)) if b else '—'))
    sy = co['systems']; tl = sy['thermal_ledger']; st = sy['store']
    th = [('Cryo input / reject kW', f'{tl["cryo_input_W"]/1e3:,.0f} / {tl["cryo_reject_W"]/1e3:,.0f}'), ('LOW capacity kW (320 K)', f0(tl['low']['capacity_W']/1e3)),
          ('LOW margin nominal / one loop lost / recovery kW', f'{tl["low"]["nominal_margin_W"]/1e3:+,.0f} / {tl["low"]["one_loop_margin_W"]/1e3:+,.0f} / {tl["low"]["recovery_both_loops_margin_W"]/1e3:+,.0f}'),
          ('WARM K required (FT-09 revision WSI-D9 A, adopted 490)', f'{tl["T_warm_K"]:.1f}'), ('HOT reactive reserve MW', f0(tl['hot_reserve_reactive_W']/1e6)),
          ('Store usable / nameplate MJ', f'{st["usable_J"]/1e6:.0f} / {st["nameplate_J"]/1e6:.0f}'), ('Store power MW, mass t', f'{st["discharge_power_W"]/1e6:.1f}, {st["mass_t"]:.2f}'),
          ('Store heat (30 s)', f'{st["heat_W"]/1e3:.0f} kW, ~3.8 K rise'), ('Defense buffer MJ (untouched)', f0(st['defense_buffer_J']/1e6)),
          ('L2 surplus at end of life kW', f0(sy['electrical']['surplus_EOL_W']/1e3))]
    he = co['he3']; ad = he['adopted']
    he3 = [('T, band', f'{ad["T_K"]} K ± {ad["control_band_K"]} K'), ('Density table / scaling kg/m³', f'{ad["rho_table"]:.1f} / {ad["rho_scaling"]:.1f} (spread {ad["rho_spread_pct"]:.1f} %)'),
           ('Expansion in band (table / scaling)', f'{ad["expansion_table_pct"]:.1f} % / {ad["expansion_scaling_pct"]:.1f} %'), ('Ullage needed / held', f'{100*ad["needed_ullage"]:.1f} % / 8 %'),
           ('Vapour pressure kPa', f'{ad["P_kPa"]:.0f}-{ad["P_top_kPa"]:.0f}'), ('Status', he['status'])]
    imp = [(E(a), E(b), E(c)) for a, b, c in creg['implementation']]
    pr = [(E(a), E(b), E(c)) for a, b, c in creg['problems']]
    six = [(E(a), E(b), E(c)) for a, b, c in creg['readiness_six']]
    d9 = creg['decision_d9']
    imgs = [('final/cam_wsi_wsi_01_complete_complete.jpg', 'WSI-1.0 complete ship: bypass structure, stretched farm, grown LOW'),
            ('final/cam_wsi_wsi_17_habitat_interface_habcut.jpg', 'Habitat cutaway at the rotor bay: bypass collar, ring sweep, stationary hub bore, couplings'),
            ('final/cam_wsi_wsi_17_habitat_interface_habx.jpg', 'Transverse section at x 100: collar outside the ring sweep, crew-transfer bore free'),
            ('final/cam_wsi_wsi_18_bypass_vs_hub_bypass.jpg', 'Bypass (WSI-1.0) against the hub research alternative'),
            ('final/cam_wsi_wsi_03_primary_structure_aft.jpg', 'Aft thrust structure: nozzle pickups, Ti transitions, CFRP-HM rails, Al-Li frames'),
            ('final/cam_wsi_wsi_15_section_longitudinal_long.jpg', 'Longitudinal section, departure load paths')]
    fig = ''.join(f'<figure><img src="{i}" alt="{E(c)}" loading="lazy"><figcaption>{E(c)}</figcaption></figure>' for i, c in imgs)
    return f"""<section id="c0" class="close"><h2>Closeout · WSI-1.0 structural acceptance and final integration</h2>
<p>WSI-1.0 replaces WSI-0.1 as the one joint configuration. The ship departs at <b>{L['departure_t']:,.0f} t</b> and is <b>{L['dimensions']['ship_length_m']:.1f} m</b> long. Its bypass primary structure, with CFRP-HM longerons, Al-Li frames and Ti fittings, closes min λ <b>{S['lam_min']:.2f}</b> and f1 <b>{min(S['f1_Hz'].values()):.3f} Hz</b> at every depletion state with thrust at the four nozzle pickups. Closure means a converged screening calculation. It is not physical validation.</p>
<p class="mut">WSI-D9, the WARM temperature that the approved LOW growth implies, was decided by the owner on 2 December 2026: option A, 489 K. D1–D8 are implemented.</p>
<section class="figs">{fig}</section>
<h3>C1 · D1–D8 implementation</h3>{table(['Decision', 'State', 'Implementation'], imp)}
<h3>C2 · Convergence history (coupled loop on PSA closure3, nozzle thrust)</h3>{table(['Run', 'Sized for t', 'FE t', 'Stiffening t', 'min λ', 'min f1 Hz', 'Closed', 'Departure t', 'Δ t', 'Note'], conv)}
<h3>C3 · Ledger, dimensions and mass properties</h3>{table(['Quantity', 't'], led)}{table(['State', 'FE mass t', 'CG x / y / z m', 'Ixx / Iyy / Izz kg m²'], mpr)}
<p class="mut">{E(L['mass_properties_note'])}. {E(L['payload_note'])}. Ledger {E(L['check'])}, {L['rows']} rows, one owner each.</p>
<details><summary>Structure by family (FE, t)</summary>{table(['Family', 't'], fam)}</details>
<h3>C4 · Structural and dynamic assessment</h3>{table(['Propellant left', 'Case', 'λ', 'f1 Hz'], stab)}
<p>Maximum utilisation {S['max_utilisation']:.2f}. Departure deflection {dfl.get('max_radial_mm', 0):.0f} mm radial, {dfl.get('max_lateral_mm', 0):.0f} mm lateral and {dfl.get('axial_span_mm', 0):.0f} mm axial (the axial part is taken by the vessel slides and the MRU rail joints). Ring spin is 4.0 rpm: 1× 0.0667 Hz, 2× 0.1333 Hz.</p>
{table(['Left', 'Elastic Hz', 'Node IMU x', 'PSA ζ 0.002', 'PSA aft IMU', 'Notch, IMU x 40', 'Node IMU', 'Notch + node IMU', 'Notch, aft IMU'], dyn)}
<p class="mut">The 2× spin scan gives f1 at each propellant fraction left: {E(scan)}. Criteria (PROTOTYPE): stable nominal, gain ×2, delay ×2, k ±15 %, m ±10 %, ζ 0.002, gimbal out, gain ×0.5, delay ×3.</p>
<h3>C5 · Spatial integration (bypass, final FE members)</h3>{table(['Check', 'Worst', 'Verdict'], chk)}
{table(['Machinery (I-07)', 'Members near', 'Band Hz', 'Verdict'], i07)}
<h3>C6 · Bypass vs hub</h3>{table(['Variant', 'FE t', 'Stiffening t', 'min λ', 'min f1 Hz', 'Closed', 'Radial mm', 'Lateral mm', 'Checks'], cmp_)}
<h3>C7 · Thermal, electrical and He-3</h3>{table(['Quantity', 'Value'], th)}{table(['He-3 (D6)', 'Value'], he3)}
<ul>{''.join(f'<li>{E(x)}</li>' for x in he['findings'])}</ul>
<h3>C8 · Profiles (0.016 c maximum)</h3>{table(['Kind', 'Cruise', 'Departure t', 'Propellant t', 'Length m', 'Burns (accel., days)'], prof)}
<p class="mut">{E(P['rule'])}</p>
<h3>C9 · Problem and interface register</h3>{table(['Id', 'State', 'What'], pr)}
<h3>C10 · {E(d9[0])}: {E(d9[1])}</h3>{table(['Option', 'Consequence'], [(E(a), E(b)) for a, b in d9[2]])}
<h3>C11 · Readiness in six states</h3>{table(['State', 'Verdict', 'Basis'], six)}
<h3>C12 · Production readiness (next task: promotion)</h3><ol>{''.join(f'<li>{E(x)}</li>' for x in creg['production'])}</ol>
</section>
<h2 id="hist" style="margin-top:12px">Phase I record (WSI-0.1, historical and superseded)</h2>"""


def main():
    H = R/'history'
    cfg = J(H/'wsi_config_WSI-0.1.json'); cp1 = J(H/'wsi_cp1_WSI-0.1.json'); cp2 = J(R/'wsi_cp2.json'); cp4 = J(R/'wsi_cp4.json'); rem = J(R/'wsi_remaining.json')
    mem = J(H/'wsi_members_WSI-0.1.json'); reg = register(cp2, cp4, rem, mem)
    co = J(R/'wsi_closeout.json'); creg = closeout_register(co); reg['closeout'] = creg
    (R/'wsi_register.json').write_text(json.dumps(reg, indent=1))
    pref = cp4['preferred']; pr = pref['reconverged'] if pref else {}
    sp = cp1['starting_points']
    hist_rows = [('Production main (approved)', '1,670 dry + propellant', '289.5', '150 (line)', '—'),
                 ('ISSA C1.0 (8b30b71 parent)', '8,655', '310.2', '150 (line)', '—')]
    hist_rows += [(E(s['name']), f0(s['departure_t']), f1(s['ship_length_m']), f0(s['structure_t']), f2(s['a_end_g'])) for s in sp]
    for c in cp4['candidates']:
        hist_rows.append((f'WSI closure round 1: {E(c["tag"])}', f0(c['departure_t']), f1(c['ship_length_m']), f0(c['structure_total_t']), f2(c['a_end_g'])))
    td = []
    for k in ('A', 'B', 'D', 'E', 'F'):
        try:
            d = J(f'{R.parents[1]}/primary-structural-architecture/results/p3_runs/H_hub_TD-{k}_full_wsi.json')
        except Exception:  # noqa: BLE001
            continue
        st = {(s['left'], s['case']): s for s in d['stability']}
        cell = lambda l: ' / '.join(f2((st.get((l, c)) or {}).get('lam')) for c in ('static', 'follower'))
        td.append((f'TD-{k}', f0(d['structure_t']), f0(d.get('deck_t')), cell(1.0), cell(0.5), cell(0.0)))
    clo = [(E(c['tag']), f0(c['strength_t']), f0(c['stiffening_t']), f0(c['structure_total_t']), f2(c['lam_min']), f'{(c["f1_min_Hz"] or 0):.3f}',
            'yes' if c['closed'] else 'no', f0(c['departure_t'])) for c in cp4['candidates']]
    mats = [(m['id'], m['track'], f0(m['rho']), f0(m['E_GPa']), f0(m['Fcy_MPa']), f1(m['specific_modulus_MJ_kg']), f2(m['rail_mass_for_AL_EI']), E(str(m['alpha_ppm_K'])),
             E(m['creep']), E(str(m['joint_efficiency'])), E(m['radiation'])) for m in cp2['materials']]
    gc = [(m['material'], m['track'], f0(m['rail_t']), f0(m['departure_t']), f2(m['rom_fixed_lambda']['lam'])) for m in cp2['global_closure']['options']]
    props = [(E(c['id']), f0(c['departure_t']), f1(c.get('ship_length_m')), f1(c['cg_x']), f'{c["I_pitch"]:.2e}', f2(c['rom_lambda']['0.0']), f2(c['rom_lambda']['1.0']),
              f0(c.get('shell_area_m2')), f0(c.get('cryo_input_kW'))) for c in cp2['propellant']['candidates']]
    gs = [(E(g['id']), E(g['what']), E(g['verdict'])) for g in cp2['propellant']['g_screens']]
    pmax = cp2['profiles'][0]
    prof = []
    for p in cp2['profiles']:
        Rn = p['departure_t']/p['end_t']; op_prop = pmax['end_t']*(Rn-1)
        prof.append((E(p['id']), f'{p["v_c"]:.3f} c', f0(p['departure_t']), f0(p['propellant_t']), f1(p['ship_length_m']), f1(p['burn_days_each']),
                     f2(p['cruise_time_ratio']), f0(pmax['end_t']+op_prop)))
    conv = [(h['it'], f0(h['structure_t']), f0(h['departure_t']), f0(h['propellant_t']), f1(h['ship_m'])) for h in pr.get('history', [])]
    led = [(E(r['item']), f1(r['t']), E(r['owner']), E(r['cat'])) for r in (pref['ledger']['rows'] if pref else [])]
    c11 = [(E(o['id']), f1(o['rho_kg_m3']), f2(o['beta_per_K']), f'{100*o["ullage"]:.1f} %', f2(o['allowed_warm_K']), f0(o['cooler_input_3K_W']/1e3),
            f0(o['hold_days_one_head_lost'])) for o in rem['c11']['options']]
    c01 = [(E(r['model']), f2(r['part_flow_power_W']/1e6), f0(r['bridge_J']/1e6), 'yes' if r['closes'] else 'no') for r in rem['c01']['cases']]
    low = [(E(r['case']), f0(r['load_W']/1e3), f0(r['capacity_W']/1e3), f0(r['margin_W']/1e3)) for r in rem['c14']['low_cases']['rows']]
    chk = [(E(c['check']), E(str(c.get('item', c.get('member', '')))), E(c['verdict'])) for c in mem['checks']]
    dfl = mem['checks'][-1]
    probs = [(E(a), E(b), E(c), E(d)) for a, b, c, d in reg['problems']]
    decs = [(E(a), E(b), E(c)) for a, b, c in reg['decisions']]
    rdy = [(E(a), E(b)) for a, b in reg['readiness']]
    imgs = [('cam_wsi_wsi_01_complete_complete.jpg', 'Complete joint ship (WSI-0.1): PSA structure, ISSA machinery, stretched farm, translated Brow'),
            ('cam_wsi_wsi_03_primary_structure_aft.jpg', 'Aft thrust structure: thrust ring, transition, rails, frames, SSI mounts'),
            ('cam_wsi_wsi_15_section_longitudinal_long.jpg', 'Longitudinal half-section, load paths: red compression, blue tension'),
            ('cam_wsi_wsi_13_research_alternatives_aft.jpg', 'Research alternatives: G-HULL (blue ghost) and the rejected G-ANNULAR sectors (red)')]
    fig = ''.join(f'<figure><img src="{i}" alt="{E(c)}" loading="lazy"><figcaption>{E(c)}</figcaption></figure>' for i, c in imgs)
    cL = co['ledger']; cS = co['structure']
    head_kpi = [('WSI-1.0 departure', f'{cL["departure_t"]:,.0f} t'), ('Ship length', f'{cL["dimensions"]["ship_length_m"]:.1f} m'),
                ('Installed structure', f'{cL["structure_installed_t"]:,.0f} t'), ('min λ · min f1', f'{cS["lam_min"]:.2f} · {min(cS["f1_Hz"].values()):.3f} Hz'),
                ('Max utilisation', f'{cS["max_utilisation"]:.2f}'), ('Dry mass', f'{cL["dry_t"]:,.0f} t')]
    kpi = ''.join(f'<div class="k"><span>{E(a)}</span><b>{E(b)}</b></div>' for a, b in head_kpi)
    page = f'''<title>Wayfarer Systems Integration</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600&family=IBM+Plex+Mono:wght@400;600&display=swap">
<style>
:root{{--bg:#f6f5f1;--fg:#1d1f22;--mut:#5d6168;--line:#d9d6cc;--card:#ffffff;--acc:#b4532a;--ok:#2f7a4a;--warn:#a0661a;--bad:#a8322a}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161a;--fg:#e8e6e0;--mut:#9aa0a8;--line:#2c3038;--card:#1b1e23;--acc:#e08a5a;--ok:#6cc08a;--warn:#e0a85a;--bad:#e07a6a;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#14161a;--fg:#e8e6e0;--mut:#9aa0a8;--line:#2c3038;--card:#1b1e23;--acc:#e08a5a;--ok:#6cc08a;--warn:#e0a85a;--bad:#e07a6a;color-scheme:dark}}
body{{background:var(--bg);color:var(--fg);font:15px/1.55 "IBM Plex Sans",system-ui,sans-serif;padding-block:24px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:1080px;margin:0 auto;display:flex;flex-direction:column;gap:28px}}
h1{{font-size:1.9rem;margin:0;text-wrap:balance}} h2{{font-size:1.2rem;margin:0 0 8px;border-bottom:2px solid var(--acc);padding-bottom:4px;text-wrap:balance}}
.eyebrow{{font:600 .75rem "IBM Plex Mono",monospace;letter-spacing:.08em;text-transform:uppercase;color:var(--acc)}}
p{{margin:.4em 0;max-width:70ch}} .mut{{color:var(--mut);font-size:.9rem}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}}
.k{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px;display:flex;flex-direction:column;gap:2px;min-width:0}}
.k span{{font-size:.8rem;color:var(--mut)}} .k b{{font:600 1.15rem "IBM Plex Mono",monospace}}
.tw{{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:var(--card)}}
table{{border-collapse:collapse;width:100%;font-size:.85rem}} th,td{{padding:6px 9px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
th{{font:600 .72rem "IBM Plex Mono",monospace;letter-spacing:.04em;text-transform:uppercase;color:var(--mut);white-space:nowrap}}
td{{font-variant-numeric:tabular-nums}} tbody tr:last-child td{{border-bottom:0}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}} figure{{margin:0;min-width:0}} figure img{{width:100%;border-radius:6px;display:block}}
figcaption{{font-size:.8rem;color:var(--mut);margin-top:4px}}
details{{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px}} summary{{cursor:pointer;font-weight:600}}
nav{{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.85rem}} nav a{{color:var(--acc)}}
code{{font-family:"IBM Plex Mono",monospace;font-size:.85em;overflow-wrap:anywhere}}
</style>
<main>
<header><div class="eyebrow">WSI Phase I closeout · WSI-1.0 · joint ISSA–PSA · Track F working configuration · noncanon</div>
<h1>Wayfarer Systems Integration</h1>
<p>WSI-1.0 is the one joint configuration that drives both the ISSA machinery and the PSA primary structure. It implements the owner decisions D1–D8 of 2 December 2026 and converges structurally at the final point. The closeout comes first below. The Phase I record that led to it follows as history.</p>
<p class="mut">Branch <code>claude/cloud/wayfarer-systems-integration</code> · ISSA {REFS["issa"]} · PSA {REFS["psa_phase2"]}/{REFS["psa_phase3"]}+ · production main {REFS["main"]} unchanged · review file <code>REVIEW_WSI_RADFIX_2026-12-02.blend</code> (radiator correction; before: <code>REVIEW_WSI_FINAL_2026-12-02.blend</code>) (Phase I record: <code>REVIEW_WSI_CP3.blend</code>)</p></header>
<div class="kpis">{kpi}</div>
<nav><a href="#r0">Radiator correction</a><a href="#c0">Closeout</a><a href="#hist">Phase I record</a><a href="#s1">Config</a><a href="#s2">Starting points</a><a href="#s3">Convergence</a><a href="#s4">Propellant</a><a href="#s5">Structure</a><a href="#s6">Materials</a><a href="#s7">Ledger</a><a href="#s8">Stability</a><a href="#s9">SSI-1.2</a><a href="#s10">Thermal & electrical</a><a href="#s11">3D model</a><a href="#s14">Profiles</a><a href="#s15">Problems</a><a href="#s16">Decisions</a><a href="#s17">Readiness</a></nav>
{radiator_html()}
{closeout_html(co, creg)}
<section class="figs">{fig}</section>
<section id="s1"><h2>1 · Shared configuration</h2><p><code>results/wsi_config.json</code> ({E(cfg["id"])}) holds coordinates, dimensions, topology (PSA H, six paired rails, stationary hub), materials, propellant and the 13 T-A vessels, SSI-1.1 equipment and mounts, load cases, thermal interfaces, utility routes, maintenance envelopes, keep-outs and technology dependencies, each once. Both teams read it; PSA's <code>wsi_bodies.py</code> reproduces 11,989.1 t without structure exactly.</p></section>
<section id="s2"><h2>2 · Starting points and 14 · historical vs integrated</h2>{table(['Point', 'Departure t', 'Length m', 'Structure t', 'End accel. g'], hist_rows)}
<p class="mut">The combined point adds 19 t over C1.1's one-pass 13,193 t because cryo and radiators are re-iterated for the longer farm. The ledger closes to the departure once the 150 t line and the 329.5 t production tankage rows leave.</p></section>
<section id="s3"><h2>3 · Convergence history</h2><p>Numerical convergence is reached in a few iterations. It is not physical satisfaction: no closure run yet meets λ ≥ 1.95 and f1 ≥ 0.095 Hz. Each tonne of dry mass costs about 3.9 t of departure through propellant, tankage, cryo and radiators.</p>
{table(['Iteration', 'Structure t', 'Departure t', 'Propellant t', 'Ship m'], conv)}
<p class="mut">Preferred round-1 closure {E(pref["tag"]) if pref else ""}: reconverged departure {f0(pr.get("departure_t"))} t ({f1(pr.get("shift_vs_sizing_point_pct"))} % against the S-COMB sizing point).</p></section>
<section id="s4"><h2>4 · Propellant distribution trade</h2>{table(['Candidate', 'Departure t', 'Length m', 'CG x m', 'I pitch kg m²', 'ROM λ fixed', 'ROM λ follower', 'Shell m²', 'Cryo kW'], props)}
{table(['Concept G option', 'Where', 'Verdict'], gs)}<p>T-A stays the preferred arrangement. T-B adds 0.8 kt for its modularity. Concept G can only help where the owner excluded it (x −70..−20, +15 % λ in PSA's FE). Elsewhere it is either negligible (3 % of the H2 inside the aft hull) or not feasible.</p></section>
<section id="s5"><h2>5 · Structural comparison (PSA FE on S-COMB)</h2>{table(['Deck', 'PSA t', 'Deck t', 'λ left 1 (static / follower)', 'λ left 0.5', 'λ left 0'], td)}
<h3>Closure runs (round 1, λ only, 10 passes)</h3>{table(['Run', 'Strength t', 'Stiffening t', 'Total t', 'min λ', 'min f1 Hz', 'Closed', 'Reconverged departure t'], clo)}
<p class="mut">ROM (planar beam, frequency-matched to the FE 0.0956 Hz): the global beam mode gives 1.08 fixed-direction and 3.93 follower. The FE critical modes are local (farm walls and deck at departure, the aft thrust structure at end of burn), and they govern.</p></section>
<section id="s6"><h2>6 · Structural materials (WSI-D)</h2>{table(['Material', 'Track', 'ρ', 'E GPa', 'Fc MPa', 'E/ρ MJ/kg', 'Rail mass for Al EI', 'α ppm/K', 'Creep', 'Joint eff.', 'Radiation'], mats)}
{table(['Rail material (global EI ×1.8)', 'Track', 'Rails t', 'Departure t', 'ROM λ fixed'], gc)}
<p>The hot-loop composite properties (FT-01, 100 MPa at 2,000 K) are not reused for cold structure. FT-10 (CNT composite) is registered as a sensitivity only, and the closure path uses Track R CFRP-HM.</p></section>
<section id="s7"><h2>7 · Integrated ledger ({E(pref["tag"]) if pref else ""}, reconverged)</h2><details><summary>{E(pref["ledger"]["check"]) if pref else ""}: {len(led)} rows, one owner each</summary>{table(['Item', 't', 'Owner', 'Category'], led)}</details></section>
<section id="s8"><h2>8 · Load cases and stability</h2><p>Loads are thrust-bounded (PSA-D01): limit ×1.4 ultimate, with 1.5 g as a separate envelope. λ is a multiple of the operating thrust of 21.77 MN, and the target is 1.95 (1.87 on limit thrust). New closure criterion I-08: f1 ≥ 0.095 Hz at every depletion state (ring spin 0.068 Hz).</p></section>
<section id="s9"><h2>9 · SSI-1.2 changes</h2><ul>{''.join(f"<li>{E(x)}</li>" for x in reg["ssi_1_2"])}</ul></section>
<section id="s10"><h2>10 · Thermal and electrical ledgers (C-01, C-11, C-14)</h2>
<h3>C-14 · LOW at the joint point (320 K)</h3>{table(['Case', 'Load kW', 'Capacity kW', 'Margin kW'], low)}<p>LOW must grow about {rem["c14"]["low_growth"]["area_m2"]["one_loop_lost"]:.0f} m² (about 1.8 t) so that one lost loop still carries nominal load. Re-cool is capped at 100 % and no 332 K float is allowed. Vessel hold times are months.</p>
<h3>C-01 · Shutdown bridge after an L1 pickup fault</h3>{table(['EM-pump model', 'Part-flow power MW', 'Bridge MJ', 'Steady surplus holds'], c01)}<p>{E(rem["c01"]["dedicated"]["verdict"])}. {E(rem["c01"]["flow_vs_power"])}. The transient stays OPEN.</p>
<h3>C-11 · He-3 storage</h3>{table(['Option', 'ρ kg/m³', 'β /K', 'Ullage', 'Allowed warm K', '3 K-stage input kW', 'Hold d (head lost)'], c11)}<p>{E(rem["c11"]["recommendation"])}</p></section>
<section id="s11"><h2>11–13 · Integrated 3D model, views and sections</h2><p><code>REVIEW_WSI_CP3.blend</code> has 16 view layers: complete, exterior, primary structure, load paths, ISSA machinery, propellant, thermal, electrical, habitats, logistics and maintenance, structural interfaces, clearance envelopes, research alternatives, fictional reference, and longitudinal and transverse sections. Everything is regenerated from the JSON files; production parts that are replaced are hidden, not deleted.</p>
{table(['Check', 'Item', 'Verdict'], chk)}<p class="mut">Departure deflection: {dfl["max_radial_mm"]:.1f} mm radial (rule 50 mm), {dfl["max_lateral_mm"]:.1f} mm lateral, {dfl["axial_span_mm"]:.0f} mm axial (taken by the slides). The two hub-cone clashes were fixed by PSA after this check.</p></section>
<section id="s14"><h2>WSI-E · Mission profiles</h2>{table(['Profile', 'Cruise', 'Departure t (ship sized for it)', 'Propellant t', 'Length m', 'Burn d each', 'Cruise time ×', 'Departure t (0.016 c ship flown at it)'], prof)}
<p class="mut">These use strength-sized structure; the stability closure adds the same family of increments. Lower velocity is an operational trade: the maximum ship flown slower simply loads less propellant (last column).</p></section>
<section id="s15"><h2>15 · Problem register</h2>{table(['Id', 'State', 'What', 'Owner'], probs)}</section>
<section id="s16"><h2>16 · Owner decisions</h2>{table(['Id', 'Question', 'Recommendation'], decs)}</section>
<section id="s17"><h2>17 · Readiness</h2>{table(['Area', 'State'], rdy)}</section>
</main>'''
    (R/'wsi.html').write_text(page)
    print('page', len(page))


if __name__ == '__main__':
    main()
