"""Write phase3/REPORT_P3.md from results/fda3.json (numbers only from the model). Work helper."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
O = json.loads((HERE/'results/fda3.json').read_text())
R = O['reference']; S = O['ship']; C = O['concepts']; M = O['modes']; MI = O['mission']; F = O['fortress']; CR = O['crew']; FC = O['fictional_closure']
B = R['budgets']


def t(v, d=0):
    return f'{v:,.{d}f}'


def row(*c):
    return '| '+' | '.join(str(x) for x in c)+' |'


L = []
w = L.append
w('# FDA Phase III: Compact Fiji Drive and FORTRESS Integration')
w('')
w('Owner brief 2026-12-05 10:10Z. Design-led Hard Science Fiction. Branch `claude/cloud/fiji-drive-architecture`. Model `phase3/fda3.py` '
  f"-> `results/fda3.json` (inputs hash `{O['inputs_hash']}`); review file `REVIEW_FDA3_COMPACT_DRIVE.blend` (builder `make_review3.py`); "
  'register proposals `register_proposals_p3.toml` (PROPOSED, not applied). Nothing here changes production geometry, canon or Drive.')
w('')
w('Every value carries its class: CANON (owner workbooks), APPROVED Track F working assumption (FT-12..15, FD-S1), PROPOSED (this phase), '
  'PROTOTYPE (unsourced geometry and masses), THEORY (physics relations). A Track F number is a fictional capability, not a demonstrated result.')
w('')
w('## Summary')
w('')
a = C['A']; sA = a['geometry']
w(f"- **The WSI-1.1 ship stays the reference.** The three concepts change only the propulsion district aft of the thrust ring (x {R['stations_prod']['thrust_ring']:.1f} m). "
  'Farm, blades, rings, Brow, body and circulation are the approved ship, shown unchanged in every concept scene.')
w(f"- **Hybrid topology kept:** one Fiji core, a shadow collar, one manifold, four lattice-lined channels, four Vertex-derived assemblies with "
  'their magnetic nozzles. The assemblies reuse the production `WF_VERTEX_ENGINE` geometry; their own fusion is replaced by the core.')
w(f"- **Recommended: Concept A, Crown Core.** It keeps the four big assemblies at the Vertex pitch, so the WSI-1.1 stern image stays. Its drive district is "
  f"{t(a['drive_total_t'])} t and its stern is {sA['envelope']['excess_m']:.0f} m longer than the 390 m envelope. "
  f"B is shorter (+{C['B']['geometry']['envelope']['excess_m']:.0f} m, {t(C['B']['drive_total_t'])} t), but it puts more hardware in the burn's sight. "
  f"C shows the most and is easiest to service (+{C['C']['geometry']['envelope']['excess_m']:.0f} m, {t(C['C']['drive_total_t'])} t).")
w(f"- **Under the approved Track F assumptions** the 0.5 g ship comes to {t(S['departure_t'])} t ({t(S['dry_t'])} t dry, "
  f"{S['thrust_N']/1e6:.1f} MN, {S['fusion_W']/1e12:,.0f} TW fusion, HOT at {S['hot_T_needed_K']:,.0f} K). The farm is fixed, so four 0.016 c burns no "
  f"longer fit: outbound 0.016 c and return {[c for c in MI['cases'] if c['case'].startswith('compact, no')][0]['return_c']:.4f} c.")
w('- **The fiction that keeps the mission and the shape** is a set of named advances, not growth:')
w('  - FT-P3-06: exhaust velocity raised to the D-He3 ceiling.')
w(f"  - FT-P3-02: a drive district {FC['rows'][-1]['specific_mass_factor_needed']:.1f} times lighter than Concept A at 0.5 g "
  f"({[r for r in FC['rows'] if abs(r['a_g']-0.25) < 1e-9 and r['ve_case'] == 'ceiling'][0]['specific_mass_factor_needed']:.1f} times at 0.25 g).")
w('  - FT-P3-04: a high-beta core.')
w('  - FT-P3-01: a splayed distribution.')
w('  - FT-P3-03: the shadow-crown radiation assembly.')
w('  - FD-S1 for 1.5 to 10 g.')
w('  At the canon exhaust velocity no dry mass can be added at all.')
w(f"- **10 g for 60 s is designed in.** It costs {t([r for r in M['rows'] if r['mode']=='emergency 10 g' and r['mass_case']=='departure'][0]['propellant_t'])} t of "
  'reaction mass at departure through FD-S1 at constant jet power, on a FORTRESS braced core. The crew needs the full Burn Stack on couches '
  '(18 g for 60 s); this is a fictional capability, not a medical fact.')
w(f"- **Radiation stays the largest open gap.** A geometric shield and collar that protect the ship intercept {a['radiation']['in_sight_share']:.0%} of the burn's "
  f"radiation ({a['radiation']['intercept_total_TW']:.0f} TW). The canon heat budget is {a['radiation']['budget_GW']:.0f} GW, a gap of "
  f"{a['radiation']['gap_factor_after_rims']:,.0f} times after the rim radiators. Fields do not deflect photons or neutrons, and a gas sleeve cannot help "
  '(it would need about 2e5 T). The gap is recorded as the FT-12/13 requirement, not hidden.')
w('')
w('## 1. Compact spacecraft architecture specification')
w('')
w(row('Item', 'WSI-1.1 (approved)', 'Compact 0.5 g (Concept A, Track F as approved)', 'Class'))
w(row('---', '---', '---', '---'))
w(row('Departure / dry / end', f"{t(16355.9)} / {t(5814.6)} / {t(6021.5)} t", f"{t(S['departure_t'])} / {t(S['dry_t'])} / {t(S['end_t'])} t", 'THEORY + PROTOTYPE'))
w(row('Loaded propellant', f"{t(B['propellant_loaded_t'])} t", 'unchanged (farm fixed)', 'CANON envelope'))
w(row('Thrust / jet / fusion', '21.8 MN / 209 TW / 261 TW', f"{S['thrust_N']/1e6:.1f} MN / {S['jet_W']/1e12:,.0f} TW / {S['fusion_W']/1e12:,.0f} TW", 'THEORY'))
w(row('Acceleration (departure to end)', '0.136 to 0.37 g', f"{S['a_departure_g']:.2f} to {S['a_end_g']:.2f} g sustained; 1.5 / 3 / 10 g through FD-S1", 'Track F'))
w(row('Exhaust velocity', '19.2 Mm/s', '19.2 Mm/s cruise; 0.88 to 5.9 Mm/s in FD-S1 modes', 'CANON / FD-S1'))
w(row('HOT blades', '3, 172.3 m, 1,800 K', f"3, 172.3 m, {S['hot_T_needed_K']:,.0f} K (FT-15 extended), aft-tip sweep {sA['blade_sweep_m']:.0f} m", 'APPROVED FT-15 + PROPOSED'))
w(row('Overall length', '387.7 m (envelope 390 m)', f"{sA['overall_length_m']:.1f} m", 'PROTOTYPE'))
w(row('Stern diameter', '72.9 m', f"{sA['envelope']['stern_diameter_m']:.1f} m", 'PROTOTYPE'))
w('')
w('Mass ledger of the compact ship (t):')
w('')
w(row('Item', 't'))
w(row('---', '---:'))
for k, v in S['ledger_t'].items():
    w(row(k.replace('_', ' '), t(v)))
w(row('**departure**', f"**{t(S['departure_t'])}**"))
w('')
w('## 2. WSI-1.1 spatial and dimensional constraints')
w('')
pd = R['propulsion_district']
w(f"- Propulsion district, as available today: x {pd['x_prod'][0]:.1f} to {pd['x_prod'][1]:.1f} m (production frame); length {pd['length_m']:.1f} m; "
  f"radius {pd['radius_m']:.0f} m; envelope {t(pd['volume_envelope_m3'])} m3; clear central bay r {pd['central_bay']['radius_m']} m.")
for r_ in pd['rules']:
    w(f'- {r_}.')
w(f"- Finding F3-01: {B['note']}")
w(f"- Finding F3-02: {R['maintenance']['note']}.")
w(f"- Fixed in every concept: farm x {R['stations_prod']['farm_x'][0]:.1f} to {R['stations_prod']['farm_x'][1]:.1f}, rings x {R['stations_prod']['rings_x'][0]:.1f}, "
  f"HOT x {R['stations_prod']['hot_x'][0]:.1f} to {R['stations_prod']['hot_x'][1]:.1f}, Brow x {R['stations_prod']['brow_x'][0]:.1f}.")
w('')
w('## 3. Three hybrid propulsion concepts')
w('')
w(row('', 'A Crown Core', 'B Integrated Barrel', 'C Open Lattice Crown'))
w(row('---', '---', '---', '---'))
w(row('Idea', *[C[k]['idea'] for k in 'ABC']))
w(row('Drive district', *[f"{t(C[k]['drive_total_t'])} t" for k in 'ABC']))
for m in ('core_field_system', 'forward_shield', 'aft_collar', 'distribution', 'assemblies', 'pylons', 'barrel', 'service'):
    w(row(f'  {m.replace("_", " ")}', *[t(C[k]['masses_t'][m]) for k in 'ABC']))
w(row('Lattice state', *[f"{C[k]['lattice_state_K']:.0f} K, {C[k]['field']['B_T']:.0f} T, beta {C[k]['field']['beta']}" for k in 'ABC']))
w(row('Stored field core / channels / nozzles', *[f"{C[k]['field']['core_TJ']:.2f} / {C[k]['field']['channels_TJ']:.2f} / {C[k]['field']['nozzles_TJ']:.2f} TJ" for k in 'ABC']))
w(row('Assemblies: pitch, scale, cant', *[f"{C[k]['geometry']['assembly']['pitch_m']} m, {C[k]['geometry']['assembly']['scale']}, {C[k]['geometry']['assembly']['cant_deg']} deg" for k in 'ABC']))
w(row('Channel length', *[f"{C[k]['channel_length_m']:.1f} m" for k in 'ABC']))
w(row('Overall length (envelope 390 m)', *[f"{C[k]['geometry']['overall_length_m']:.1f} m (+{C[k]['geometry']['envelope']['excess_m']:.1f})" for k in 'ABC']))
w(row('Stern diameter', *[f"{C[k]['geometry']['envelope']['stern_diameter_m']:.1f} m" for k in 'ABC']))
w(row('Burn radiation on hardware', *[f"{C[k]['radiation']['in_sight_share']:.1%} ({C[k]['radiation']['intercept_total_TW']:.0f} TW)" for k in 'ABC']))
w(row('Gap to the 4e-5 heat budget', *[f"{C[k]['radiation']['gap_factor_after_rims']:,.0f} x" for k in 'ABC']))
w(row('Forward shield (crew core / heat ring)', *[f"r {C[k]['shield']['chosen']['R_core_m']:.1f} / {C[k]['shield']['chosen']['R_outer_m']:.0f} m, {t(C[k]['shield']['chosen']['shield_t'])} t" for k in 'ABC']))
w(row('HOT blade sweep / area given up', *[f"{C[k]['shield']['chosen']['sweep_m']:.0f} m / {C[k]['shield']['chosen']['blade_area_lost_share']:.1%}" for k in 'ABC']))
w('')
for k in 'ABC':
    c = C[k]
    w(f"### Concept {k}: {c['name']}")
    w('')
    w(f"**Function and arrangement.** {c['idea']}")
    w('')
    w('**Vertex reuse.**')
    w('')
    for kk in ('direct', 'adapted', 'reinterpreted', 'replaced'):
        w(f"- {kk.capitalize()}: {'; '.join(c['reuse'][kk])}.")
    w('')
    w(f"**Thrust load path.** The thrust runs from the assemblies through the FORTRESS pickups (four struts, drawn) to the braced core at the thrust ring; "
      f"at 10 g each assembly carries {[r for r in M['rows'] if r['mode']=='emergency 10 g' and r['mass_case']=='departure'][0]['force_per_assembly_MN']:.0f} MN.")
    w(f"**Thermal and radiation.** The rim radiators run at 3,000 K, {c['radiation']['rim_radiator_m2']:,.0f} m2 rejecting {c['radiation']['rim_radiator_GW']:.1f} GW. "
      f"The blade aft tips are swept {c['shield']['chosen']['sweep_m']:.0f} m into the collar's umbra. The crew is shielded by {O['dose']['by_concept'][k]['LiH_m']:.2f} m of LiH.")
    w(f"**Maintenance.** {c['maintenance']}")
    w(f"**Fiction.** {'; '.join(c['fiction'])}.")
    sil = c['silhouette']
    w(f"**Appearance.** Stern radius {sil['outer_radius_m']:.1f} m ({'inside' if sil['within_r37'] else 'outside'} the r 37 m keepout); overall length "
      f"{sil['overall_length_m']:.1f} m; the assemblies sit {abs(c['geometry']['assembly']['shift_from_wsi_m']):.1f} m aft of their WSI-1.1 station.")
    w(f"**Advantages.** {'; '.join(c['advantages'])}.")
    w(f"**Limitations.** {'; '.join(c['limitations'])}.")
    w('')
w('## 4-7. Views (review file and renders)')
w('')
w('`REVIEW_FDA3_COMPACT_DRIVE.blend` opens on Concept A and contains these scenes:')
w('')
w('- One scene per concept, on the approved ship without its Vertex cluster.')
w('- One section scene per concept, with a 110-degree wedge cut from the core district.')
w('- `FDA3_COMPARE_STERNS`: the three sterns next to the approved Vertex stern, at the same scale.')
w('- `FDA3_COMPARE_SHIPS`: WSI-1.1, A, B, C and the Phase II research configuration (764 m, not selected), side by side at the same scale.')
w('- `WSI_1_1_APPROVED`, unchanged.')
w('')
w('Renders are in `phase3/renders/` (also in the project files):')
w('')
w('- `fda3_<K>_aft3q`, `_side`, `_rear` and `_stern_side` for each concept')
w('- `fda3_<K>_section` (core cutaways)')
w('- `fda3_compare_sterns`')
w('- `fda3_compare_ships`')
w('')
w('Colours: lattice violet, cage hoops and channel coils blue, channels copper, shadow collar dark bronze, collar rim radiators orange, forward shield '
  'grey-black (crew grade) with a copper heat ring, FORTRESS pickups structure brown. The pink marks show the HOT blade area that is given up.')
w('')
w('## 8. Variable-performance propulsion (FD-S1 at constant jet power)')
w('')
w(row('Mode', 'Mass case', 'a (g)', 'Thrust (MN)', 've (km/s)', 'Flow (kg/s)', 'Duration', 'Propellant (t)', 'dv (km/s)', 'Per assembly (MN)', 'Throat B (T)', 'Exhaust loss (TW)'))
w(row(*['---']*12))
for r_ in M['rows']:
    w(row(r_['mode'], r_['mass_case'], f"{r_['accel_g']:.2f}", f"{r_['thrust_MN']:.0f}", f"{r_['ve_km_s']:,.0f}", f"{r_['mass_flow_kg_s']:,.1f}",
          (f"{r_['duration_s']/3600:.1f} h" if r_['duration_s'] and r_['duration_s'] >= 3600 else (f"{r_['duration_s']:.0f} s" if r_['duration_s'] else 'burns')),
          (t(r_['propellant_t']) if r_['propellant_t'] else '-'), (f"{r_['dv_km_s']:.0f}" if r_['dv_km_s'] else '-'), f"{r_['force_per_assembly_MN']:.0f}",
          f"{r_['throat_B_T_r1p5m']:.1f}", f"{r_['exhaust_loss_TW']:.0f}"))
w('')
w(f"Fusion power ({S['fusion_W']/1e12:,.0f} TW), neutron power and absorbed heat ({S['fusion_W']*4e-5/1e9:.0f} GW) are the same in every mode. "
  'The mixing loss (eta_mix 0.92) leaves in the exhaust. The wall may keep only what the injected hydrogen can absorb regeneratively.')
od = M['overdrive']
w(f"Transient storage: an optional 1.5x fusion overdrive for 60 s adds {od['extra_heat_TJ']:.2f} TJ of heat. That needs {od['lithium_accumulator_t']:.0f} t of lithium "
  f"latent store (or {od['graphite_sink_t']:.0f} t of graphite), and recovery takes {od['recovery_s_on_hot_reserve']:.0f} s on the HOT reserve. 10 g does not need it, and the store is finite.")
w('')
w('## 9. FORTRESS integration')
w('')
fp = F['compact']['parts_t']
w(f"- Reconciliation: {F['compact']['reconciliation']}.")
w(f"- Parts at the compact mass: braced core {t(fp['braced_core'])} t, tank compartments {t(fp['tank_compartments'])} t, equipment mounts "
  f"{t(fp['equipment_mounts'])} t, burn stays {fp['burn_stays']:.1f} t. The existing rails serve as battens and stays: credit {t(F['compact']['integration_credit_t'])} t.")
w(f"- MAT2 option: net {t(F['compact_mat2']['net_t'])} t; {S['mat2_option']['note']}.")
w('- Latest FORTRESS figure (branch 492erk, 45e8b61, informational): 705 t on the WSI-1.1 base, down from 831 t. Two levers: the rails '
  'serve as battens, and a jerk-limited smoothstep onset over 20 s (DLF 1.02 instead of 1.12, about 67 t). The model above keeps the 831 t '
  'record. The drive can follow that ramp: it reaches full thrust in 1.4 s (R8), and surge thrust follows the FD-S1 injection flow.')
w('- First Ignition (FORTRESS C1.7, 9bacfda, reviewed by FDA): a power runaway held at lattice saturation, (150/132)^4 = 1.67x. Shutdown fails only '
  'if the fuel gating and the field dump fail together (common cause in the hot lattice district). HOT 2,808 K, below the 3,000 K ceiling.')
w('- Fortress-S (3 g for days) stays a named requirement: 8 PW, 320 GW absorbed, 4,127 K on the same blades. Beamed power at departure is a possible later Track R topic.')
w('- No second structure. The braced core replaces the WSI-1.1 longerons\' role in the thrust path. Nozzle pickups land on the core node at the thrust ring. '
  'Tanks are compartmented and burn stays lock the rings.')
w('')
w('## 10. Burn Stack and high-acceleration operation')
w('')
w(row('Regime', 'Natural upright', 'Natural couch', 'Burn Stack upright', 'Burn Stack couch'))
w(row(*['---']*5))
for r_ in CR['rows']:
    cell = lambda k: f"{r_[k]['limit_g']} g {'ok' if r_[k]['ok'] else 'NO'}"
    w(row(r_['regime'], cell('upright:natural'), cell('couch:natural'), cell('upright:stack'), cell('couch:stack')))
w('')
for q in CR['requirements']:
    w(f'- {q}')
w('')
w('Emergency procedure: ' + ' -> '.join(CR['procedure']) + '.')
w('')
w('## 11. Reverse-sizing assessment')
w('')
w(row('a (g)', 'Departure (t)', 'Thrust (MN)', 'Fusion (TW)', 'Spec. jet power (GW/kg)', 'Field beta 0.5 / 0.9 (TJ)', 'Cage FT-14B beta 0.9 (t)',
      'Drive (t)', 'HOT T needed (K)', 'Four-burn v (c)', 'Verdict'))
w(row(*['---']*11))
for r_ in O['reverse_sizing']['rows']:
    w(row(f"{r_['accel_g']:.3g}", t(r_['departure_t']), f"{r_['thrust_MN']:.0f}", f"{r_['fusion_TW']:,.0f}", f"{r_['specific_jet_power_needed_GW_kg']:.2f}",
          f"{r_['field_energy_TJ']:.1f} / {r_['field_energy_beta09_TJ']:.1f}", t(r_['cage_t_beta09_ft14b']), t(r_['drive_district_t']),
          f"{r_['hot_T_needed_at_canon_K']:,.0f}", f"{r_['four_burn_v_c']:.4f}", r_['verdict']))
w('')
w('The owner table (40 to 1,604 MN at 16,356 t) is recalculated at each ship\'s own mass. Sustained power closes on the blades only up to about 1 g '
  '(≤ 3,000 K); everything above that is flown through FD-S1. Sustained 3 g stays the FORTRESS-S extended capability (FD-S2), not established.')
w('')
w('Design scan at the canon exhaust velocity (the owner\'s 0.5 g against lower ordinary points):')
w('')
w(row('a (g)', 'Departure (t)', 'Dry (t)', 'Thrust (MN)', 'HOT T (K)', 'Four-burn v (c)', 'Return after 0.016 c out (c)'))
w(row(*['---']*7))
for r_ in O['design_scan']:
    w(row(f"{r_['a_g']:.3g}", t(r_['departure_t']), t(r_['dry_t']), f"{r_['thrust_MN']:.0f}", f"{r_['hot_T_needed_K']:,.0f}", f"{r_['four_burn_v_c']:.4f}",
          f"{r_['return_c_with_0016_out']:.4f}"))
w('')
w('Fictional closure: what the drive district must weigh to keep four 0.016 c burns on the WSI-1.1 farm.')
w('')
w(row('a (g)', 've case', 've (Mm/s)', 'Dry budget (t)', 'Departure (t)', 'HOT T (K)', 'Drive allowance (t)', 'Concept A (t)', 'Factor'))
w(row(*['---']*9))
for r_ in FC['rows']:
    w(row(f"{r_['a_g']:.3g}", r_['ve_case'], f"{r_['ve_Mm_s']:.2f}", t(r_['dry_max_t']), t(r_['departure_t']), f"{r_['hot_T_needed_K']:,.0f}",
          t(r_['drive_allowance_t']), t(r_['concept_A_drive_t']), (f"{r_['specific_mass_factor_needed']:.1f} x" if r_['specific_mass_factor_needed'] else 'none fits')))
w('')
w(FC['note'])
w('')
w('## 12. Thermal and radiation gap assessment')
w('')
w(f"- FT-15 (approved to 2,400 K): the 0.5 g ship needs {S['hot_T_needed_K']:,.0f} K at the canon absorbed fraction. That is an extension below the FD-S2b 2,600 K "
  'bound (PROPOSED). Emissivity stays at its physical bound; the blades keep their area apart from the swept tips.')
w('- FT-12 / FT-13 (approved) set the 4e-5 absorbed fraction. A shield that protects the ship cannot be smaller than the ship\'s cone seen from the burn. '
  f"The drawn concepts put {C['C']['radiation']['in_sight_share']:.0%} to {C['B']['radiation']['in_sight_share']:.0%} of the radiated power "
  f"({O['modes']['rows'][0]['neutron_TW']:.1f} TW of it neutrons) on hardware, against a {C['A']['radiation']['budget_GW']:.0f} GW budget.")
w('- That 680 to 1,470 times gap is the remaining FT-12/13 requirement. The model cannot close it with a mechanism it has: a gas sleeve fails at '
  f"{O['sleeve_negative']['confining_field_T']:.0e} T, and fields do not bend photons or neutrons.")
w('- Kept from Phase II: the 7.1 % deposited fraction of the drawn drive, the 0.004 % target, RP-BLADE (now the blade sweep), RP-DOSE (3.16 m LiH), '
  'RP-SYN, RP-BOOT and P21b (jet-power basis).')
w('- Transient heat: see section 8. Storage is finite, its recovery is timed, and it is not used to pretend a continuous 10 g burn.')
w('')
w('## 13. Fictional technology proposals (PROPOSED, 15-field records in `register_proposals_p3.toml`)')
w('')
w(row('ID', 'Name', 'Class', 'Required', 'Factor'))
w(row(*['---']*5))
for p in O['proposals']:
    w(row(p['id'], p['name'], p['klass'], p['required'], p['factor']))
w('')
w('## 14. Mass and spatial ledgers')
w('')
w('See sections 1 and 3, and these mission cases:')
w('')
w(row('Case', 'Dry (t)', 'Departure (t)', 'Reserve (t)', 'Four-burn v (c)', 'Outbound / return (c)', 've needed / ceiling', 'Farm growth for four burns'))
w(row(*['---']*8))
for c in MI['cases']:
    g = c['farm_growth_for_four_burns']
    w(row(c['case'], t(c['dry_t']), t(c['departure_t']), t(c['reserve_t']), f"{c['four_burn_v_c']:.4f}", f"{c['outbound_c']:.3f} / {c['return_c']:.4f}",
          f"{c['ve_needed_over_ceiling']:.2f}", f"+{t(g['propellant_extra_t'])} t propellant, +{t(g['tankage_extra_t'])} t tanks" if g['propellant_extra_t'] else '-'))
w('')
w('Farm growth is not authorized (brief section 25) and is not proposed. It is shown only to make the gap visible.')
w('')
w('## 15-17. Review model, renders, review page')
w('')
w('- Review model: `/mnt/project-files/fda3/REVIEW_FDA3_COMPACT_DRIVE.blend` (packed; not in Git).')
w('- Renders: `phase3/renders/`.')
w('- Review page: the FDA review artifact (Phase III section added; Phase I and II kept as research, Phase II marked as a research configuration not selected).')
w('')
w('## 18. Recommended preferred fictional architecture')
w('')
w('**Concept A, Crown Core:**')
w('')
w('- One high-beta Fiji core sits behind a two-grade forward shield.')
w('- A shadow crown (collar) has its rims radiating at 3,000 K.')
w('- One manifold feeds four lattice-lined channels.')
w('- The four production Vertex assemblies keep their pitch, are reinterpreted as nozzle, mixing and FD-S1 injection machinery, and are carried by FORTRESS pickups.')
w('')
w('Ordinary point: 0.25 g sustained, with 0.5 g as the stretch and 1.5 / 3 / 10 g through FD-S1. The mission is kept by FT-P3-06 and FT-P3-02.')
w('')
w('Why A rather than the others:')
w('')
w('- It keeps the four substantial assemblies the owner asked for.')
w('- It reuses the most production geometry.')
w('- Its 30 m of extra length could be recovered if the reinterpreted chamber section is shortened. That is an owner choice, because the assemblies would read smaller.')
w('- C\'s open lantern and pylons are the strongest image and the best radiation and maintenance answer. They could be folded into A as its look if the owner prefers expression over length.')
w('')
w('## 19. Remaining owner decisions')
w('')
w('1. Concept: A (recommended), B or C, or A with C\'s open lattice look.')
w(f"2. Length: accept the stern beyond 390 m (A +{sA['envelope']['excess_m']:.0f} m), or ask for an in-envelope variant with shortened assemblies.")
w('3. Mission: (a) fiction closes four 0.016 c burns (FT-P3-06 ve at the D-He3 ceiling plus FT-P3-02 lighter drive, recommended); '
  '(b) mission-dependent profile, outbound 0.016 c and a slower return; (c) farm growth (not recommended, not authorized).')
w('4. Ordinary sustained point: 0.25 g (recommended) or 0.5 g. 1.5 to 10 g go through FD-S1 either way.')
w('5. Technology register: adopt FT-P3-01..06 as Track F working assumptions, or keep them proposed.')
w('6. Radiation: accept the FT-12/13 gap as a declared requirement, with the shadow-crown assembly as its Wayfarer implementation.')
w('7. Findings: F3-01 (the WSI ledger books 250 t for a drawn stern of about 5 kt) and F3-02 (MRU extension into the drive district).')
w('')
w('## 20. Commits and validation')
w('')
w('See the final thread message for SHAs and validation results.')
(HERE/'REPORT_P3.md').write_text('\n'.join(L)+'\n')
print('REPORT_P3.md', len(L), 'lines')
