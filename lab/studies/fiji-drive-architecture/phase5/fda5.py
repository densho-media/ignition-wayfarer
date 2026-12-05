"""FDA Phase V: Distributed Fiji Crown refinement (owner brief 2026-12-05 14:14Z). Concept D is the preferred fictional propulsion
architecture and D2 "Open technological" the preferred treatment; A, B, C and Phase II stay research alternatives. This is a refinement,
not another architecture comparison.

    python3 lab/studies/fiji-drive-architecture/phase5/fda5.py      # writes phase5/results/fda5.json and results/summary_cp1.txt

What it adds to Phase IV (fda4.py, read-only, reused function by function):
  1. Blade-root alternatives: swept root (Phase IV), preserved profile with local radiation management, reduced-sweep compromise.
  2. Radiation energy ledger: open sky, geometric interception, reflection, transmission, energy carried away by the exhaust, machinery
     deposition, and the speculative capability that remains (the 1,737x gap is kept as a finding).
  3. Mass architecture in three columns: calculated engineering mass (the ledger owns installed mass), geometric representation
     (drawn), and the adopted fictional design target (750-1,200 t class: a target, not a result), with the advances each item needs.
  4. FORTRESS on the FORTRESS thread's topology (705 t at WSI-1.1), one shared interface, no double credit.
  5. Operating envelope on one common basis (constant directed jet power, mixing loss above the plain-drive acceleration, changing mass).
  6. Missions: standard, maximum-velocity, high-performance, return, emergency reserve recomputed on the fictional design ship.
  7. Independent engine operation requirements; habitat stray field in asymmetric operation; vibration kept as a requirement.
  8. Register reconciliation FT-P3-01..06 for D and the proposed canon topology amendment (text only: canon and Drive unchanged).

Evidence classes as Phases III-IV. Nothing here changes data/, src/ or the released WSI-1.1 ship.
"""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
sys.path.insert(0, str(TASK/'phase4'))
import fda4   # noqa: E402  (imports fda, fda2, fda3)

fda, fda3 = fda4.fda, fda4.fda3
G0, C, MU0, SIGMA, MEV = fda.G0, fda.C, fda.MU0, fda.SIGMA, fda.MEV
Q3, Q4 = fda3.Q, fda4.Q
P4 = json.loads((TASK/'phase4/results/fda4.json').read_text())
OUT = HERE/'results'

Q = dict(
    fortress_topology=dict(source='FORTRESS thread 45e8b61 / main 45ff7f7 FX-S6 fortress-topology: braced core 734 -> 609 t, total 831 -> 705 t at '
                                  'WSI-1.1 16,356 t, rails as battens, smoothstep onset DLF 1.02', core_wsi_t=609.0, total_wsi_t=705.0),
    cradle=dict(length_m=12.0, stress_Pa=1.6e9, rho=1580.0, factor=1.4*1.25,
                note='kept Vertex cradle and thrust struts from the four trunnion bays to the thrust ring, re-rated for 4 x the 10 g pickup '
                     '(not booked in Phase IV: added here so nothing is missing)'),
    albedo_photon=0.08,            # ESTIMATE: share of intercepted photons (bremsstrahlung ~100 keV, synchrotron) scattered back out of W/LiH faces
    mu_H_cm2_g=0.29,               # LITERATURE (recalled, NIST XCOM): hydrogen total attenuation at ~100 keV (Compton-dominated); ionized H ~0.40 (Thomson)
    compton_deposit=0.14,          # THEORY (Klein-Nishina mean): ~14 % of a 100 keV photon's energy goes to the electron per scatter
    sigma_n_b=2.5,                 # LITERATURE (recalled): n-p elastic cross-section at ~2.45 MeV, barns
    curtain_thickness_m=0.30,      # PROTOTYPE: radial thickness of the FT-13 curtain between the burn and the lattice tips
    root_scan=dict(R_out=[7.0, 8.0, 9.0, 10.0, 11.0], sweep=[0.0, 10.0, 15.0, 20.0, 25.0, 30.0, 40.0, 55.0], n=300_000),
    # adopted fictional design target: the factor each ledger item must improve by, and the named advance (FT ids are proposals)
    fic_factors=dict(
        fusion_region_field_system=(4.0, 'field cage at 24 MJ/kg working (FT-14B 6 MJ/kg x4; the Phase II owner card named 24 MJ/kg fibre)'),
        shield_core=(2.0, 'crew-grade dose core: the FT-13 curtain moderates neutrons at the burn (39 mean free paths), halving the dose shield'),
        shield_ring=(4.0, 'heat-grade shadow ring rated for a curtain-loss transient (1.4 s to shutdown), not for steady interception'),
        local_shadow_crown=(5.0, 'crown becomes a frame for FT-P3-03 rim tiles; interception moves into the FT-13 curtain'),
        nozzle_coils=(4.0, 'same 24 MJ/kg field structure'),
        thrust_structure=(3.0, '4.8 GPa class UD carbon / CNT (FT-14B material in structure)'),
        reaction_mass_injection=(1.5, 'integrated injector ring (manufacturing)'),
        local_services=(1.4, 'equipment integration'),
        hub_trunk_lines=(1.0, 'none'),
        hub=(1.3, 'equipment integration'),
        cradle=(3.0, 'same 4.8 GPa class structure')),
    fic_stretch_extra=dict(shield_core=(2.0, 'stretch: end-capped curtain, the crew core halves again'),
                           shield_ring=(1.5, 'stretch: lighter refractory transient ring'),
                           local_shadow_crown=(1.6, 'stretch: crown frame in 24 MJ/kg material'),
                           fusion_region_field_system=(1.25, 'stretch: 30 MJ/kg cage')),
    stray=dict(B_limit_uT=dict(earth_field=50.0, sensitive_instruments=100.0, implant_guidance_public=500.0), habitat_x_offset_m=None),
)


# ---------------------------------------------------------------------------------------------------------------------------------
# 0. state: Phase IV geometry, base ship, FORTRESS on the shared topology
# ---------------------------------------------------------------------------------------------------------------------------------

PARTNER_LAG_S = 0.05   # FORTRESS FX-S8 interface requirement (2026-12-05); Phase IV and Phase V CP1 used 0.2 s

def state():
    fda4.setup_phase3_state()
    s, wsi = fda.load(); base = fda.baseline(s, wsi); ref = fda3.reference(base, wsi); fw = fda3.fortress(base)
    fda3._VE['ve'] = base['ve_m_s']
    PA = P4['equal_power']['P_fus_TW']*1e12
    W1, L1 = fda4.core_field(PA)
    sd = P4['shields']; ch = sd['chosen']
    g = fda4.engine_geometry(L1, ref, R_sh=ch['R_outer_m'], R_core=sd['r_core_m'], R_crown=sd['crown']['radius_m'], sweep=ch['sweep_m'])
    fda4.GEO.update(R_core=sd['r_core_m'], R_sh=ch['R_outer_m'], R_crown=sd['crown']['radius_m'], R_in=g['crown_inner_m'], areal=sd['areal_kg_m2'])
    return s, base, ref, fw, g, PA, L1, sd


_FC_KEEP = fda3.fortress_compact


def fortress_705(fw, departure_t, mat2=False):
    """FORTRESS on the FORTRESS thread's topology (one shared interface): the braced core is 609 t at WSI-1.1 instead of 734 t and the rails
    already serve as battens and stays, so no second integration credit is taken. Inertial loads scale with mass."""
    k = departure_t/fw['wsi_departure_t']; kcore = Q['fortress_topology']['core_wsi_t']/(fw['parts_t']['braced_core'])
    p = {n: v*k for n, v in fw['parts_t'].items()}; p['braced_core'] *= kcore
    m2 = 0.112*p['braced_core'] if mat2 else 0.0
    net = sum(p.values())-m2
    return dict(scale=k, parts_t=p, integration_credit_t=0.0, mat2_credit_t=m2, net_t=net,
                reconciliation=f"{Q['fortress_topology']['total_wsi_t']:.0f} t at {fw['wsi_departure_t']:.0f} t (FORTRESS topology, rails as battens) "
                               f"-> {net:.0f} t at {departure_t:.0f} t" + (' with a MAT2 core' if mat2 else ''))


def fortress_reconciliation(fw, dep_t):
    old = _FC_KEEP(fw, dep_t); new = fortress_705(fw, dep_t)
    at_wsi_old = _FC_KEEP(fw, fw['wsi_departure_t'])['net_t']
    return dict(evidence='IMPORTED fortress-wsi + FORTRESS FX-S6 topology + THEORY (inertial scaling)', departure_t=dep_t,
                phase4_rule_t=old['net_t'], fortress_topology_t=new['net_t'], at_wsi_phase4_rule_t=at_wsi_old,
                at_wsi_fortress_t=Q['fortress_topology']['total_wsi_t'], parts_t=new['parts_t'],
                verdict='Two routes to one structure: Phase IV took FORTRESS-F 831 t and a rails-as-battens credit (15 %% of the core + 36 t) '
                        '= %.0f t at WSI-1.1; the FORTRESS thread redesigned the topology to 705 t with the rails already used. Phase V adopts the '
                        'FORTRESS topology as the one interface (no second credit): %.0f t at this departure mass (Phase IV rule %.0f t).'
                        % (at_wsi_old, new['net_t'], old['net_t']),
                source=Q['fortress_topology']['source'])


# ---------------------------------------------------------------------------------------------------------------------------------
# 1. Blade-root alternatives
# ---------------------------------------------------------------------------------------------------------------------------------

def blade_hits(g, ref, R_sh, sweep, n=400_000):
    """Exposure plus the radial distribution of the blade hits (where on the blade root the heat lands)."""
    e = fda4.exposure4(g, ref, n=n, R_sh=R_sh, sweep=sweep)
    return e


def root_alternatives(base, fw, g, ref, sd, PA):
    sp = fda3.split(); rad_W = sp['radiated']*PA; target = sd['blade_share_target']
    blade_face = 30.5*172.3; hot_kg_m2 = sd['areal_kg_m2']['hot']
    crew, heat = sd['areal_kg_m2']['crew_grade'], sd['areal_kg_m2']['heat_grade']; rc = sd['r_core_m']
    scan = []
    for R in Q['root_scan']['R_out']:
        for sw in Q['root_scan']['sweep']:
            e = fda4.exposure4(g, ref, n=Q['root_scan']['n'], R_sh=R, sweep=sw, seed=11)
            shields = 4*(math.pi*rc**2*crew+math.pi*(R**2-rc**2)*heat)/1e3
            lost = 3*0.5*sw*30.5
            scan.append(dict(R_outer_m=R, sweep_m=sw, blade_share=e['groups']['hot_blades'], in_sight=e['groups']['in_sight'],
                             shields_t=shields, blade_area_lost_share=lost/(3*blade_face), blade_GW=e['groups']['hot_blades']*rad_W/1e9,
                             meets=e['groups']['hot_blades'] <= target))
    r1 = [r for r in scan if r['R_outer_m'] == 7.0 and r['sweep_m'] == 55.0][0]
    # preserved profile: no sweep; the shield grows to the engine envelope (r 11.0 inside 11.44) and what still reaches the blade roots is
    # taken by local guard tiles on the exposed strip (refractory, 3,000 K, both faces radiate)
    r2 = [r for r in scan if r['R_outer_m'] == 11.0 and r['sweep_m'] == 0.0][0]
    tile_W_m2 = 2*0.85*SIGMA*3000.0**4
    r2_guard = dict(residual_GW=r2['blade_GW'], target_GW=target*rad_W/1e9, tile_flux_MW_m2=tile_W_m2/1e6,
                    tile_area_needed_m2=r2['blade_GW']*1e9/tile_W_m2, blade_face_m2_each=blade_face)
    # reduced-sweep compromise: the smallest sweep that meets the blade target at a shield no larger than r 9 m (keeps the engine look)
    ok = [r for r in scan if r['meets'] and r['R_outer_m'] <= 9.0 and r['sweep_m'] < 55.0]
    r3 = min(ok, key=lambda r: (r['sweep_m'], r['R_outer_m'])) if ok else None
    alts = []
    for key, name, r, look, struct in (
            ('R1', 'Swept root (Phase IV)', r1, 'blade aft-outer corners cut 55 m: the stern silhouette visibly changes (triangular blades)',
             'blade aft edge re-terminated along a diagonal; the aft blade root fitting at the thrust ring is unchanged'),
            ('R2', 'Preserved profile + local radiation management', r2, 'blades keep the WSI-1.1 rectangle; engines carry 11 m shields '
             '(disc fills the whole Vertex envelope); guard tiles on the blade aft strip', 'guard-tile carriers on the blade aft edge; the shield '
             'discs need their own struts to the cradle'),
            ('R3', 'Reduced-sweep compromise', r3, 'small aft-outer chamfer on each blade; engines carry a 9 m shield disc inside the Vertex '
             'envelope', 'chamfered blade aft edge; shield discs on the existing collar')):
        if r is None:
            continue
        haf = 1-r['blade_area_lost_share']
        fda4.GEO.update(R_sh=r['R_outer_m'])
        sh = fda4.design_ship_with(base, fw, 0.5, fda4.drive_mass_D, haf)
        alts.append(dict(id=key, name=name, R_outer_m=r['R_outer_m'], sweep_m=r['sweep_m'], blade_share=r['blade_share'],
                         blade_deposition_GW=r['blade_GW'], blade_target_GW=target*rad_W/1e9, meets_blade_target=r['meets'],
                         in_sight=r['in_sight'], radiating_area_m2=2*3*blade_face*haf, radiating_area_share=haf,
                         shields_t=r['shields_t'], ship_0p5g_departure_t=sh['departure_t'], ship_dry_t=sh['dry_t'],
                         drive_t=sh['ledger_t']['drive_district'], hot_T_needed_K=sh['hot_T_needed_K'], appearance=look, structure=struct,
                         guard=r2_guard if key == 'R2' else None))
    fda4.GEO.update(R_sh=P4['shields']['chosen']['R_outer_m'])
    pref = 'R3' if any(a['id'] == 'R3' for a in alts) else 'R1'
    a1 = [a for a in alts if a['id'] == 'R1'][0]; a3 = [a for a in alts if a['id'] == pref][0]
    return dict(evidence='THEORY (geometry, exposure MC, T^4) + Phase III/IV shield rules', target_share=target, scan=scan, alternatives=alts,
                preferred=pref,
                verdict=('R2 cannot work: %.0f GW still reaches the blade roots with an 11 m shield (target %.1f GW), and guard tiles at 3,000 K '
                         'would need %.0f m2 per ship, %.1f x one blade face: shielding moves heat, it does not remove it. R3 (sweep %.0f m, shield r %.0f m) '
                         'keeps %.0f %% of the radiating area (R1 %.0f %%) for %+.0f t of ship at 0.5 g and %+.0f K of HOT temperature; it is selected '
                         'because it keeps the WSI-1.1 blade silhouette within the envelope.')
                % (r2_guard['residual_GW'], r2_guard['target_GW'], r2_guard['tile_area_needed_m2'], r2_guard['tile_area_needed_m2']/blade_face,
                   a3['sweep_m'], a3['R_outer_m'], 100*a3['radiating_area_share'], 100*a1['radiating_area_share'],
                   a3['ship_0p5g_departure_t']-a1['ship_0p5g_departure_t'], a3['hot_T_needed_K']-a1['hot_T_needed_K']))


# ---------------------------------------------------------------------------------------------------------------------------------
# 2. Radiation energy ledger
# ---------------------------------------------------------------------------------------------------------------------------------

def radiation_ledger(ex, g, P_fus, ldg):
    """Where the burn's radiation goes, as power, for one design point. Nothing disappears: every watt ends in open sky, back out of the
    ship (reflected), in the exhaust, or in machinery that must reject it as heat."""
    sp = fda3.split(); rad = sp['radiated']*P_fus; neu = sp['neutron']*P_fus
    budget = Q3['f_abs_canon']*P_fus; G = ex['groups']; ins = G['in_sight']; sky = 1-ins
    rim_area = 4*math.pi*(g['shield_radius_m']**2+g['crown_radius_m']**2); rim_W = rim_area*0.85*SIGMA*3000.0**4
    refl = Q['albedo_photon']*ins*rad
    intercepted_ph = ins*rad; intercepted_n = ins*neu
    to_machinery_ph = intercepted_ph-refl
    # what an FT-13 curtain must stop (and hand to the exhaust) so that machinery deposition equals the budget (photons and neutrons)
    need_stop = (to_machinery_ph+intercepted_n)-(budget-0.0)
    trans = budget/(to_machinery_ph+intercepted_n)
    tau = -math.log(trans)
    col_g_cm2 = tau/Q['mu_H_cm2_g']; col_kg_m2 = col_g_cm2*10
    tip = g['radii']['tip']; area = 4*2*math.pi*tip*g['plasma_length_m']
    inv_t = col_kg_m2*area/1e3; rho = col_kg_m2/Q['curtain_thickness_m']
    ve = 19.2e6; e_spec = 0.5*ve**2
    flow = need_stop/e_spec
    n_mfp = col_g_cm2*6.022e23*Q['sigma_n_b']*1e-24
    T_eV = 1.0; p_gas = rho/1.674e-27*1.602e-19*T_eV*2
    p_mag = ldg['plasma']['B_T']**2/(2*MU0)
    rows = [
        dict(item='radiated photons (bremsstrahlung + synchrotron)', TW=rad/1e12, share_of_fusion=sp['radiated'], evidence='THEORY (Phase I split)'),
        dict(item='neutrons (D-D side reactions)', TW=neu/1e12, share_of_fusion=sp['neutron'], evidence='THEORY (Phase I split)'),
        dict(item='open sky: leaves the ship geometrically, never deposited', TW=sky*(rad+neu)/1e12, share_of_radiated=sky, evidence='THEORY (exposure MC)'),
        dict(item='geometric interception (photons + neutrons in sight of hardware)', TW=(intercepted_ph+intercepted_n)/1e12, share_of_radiated=ins,
             evidence='THEORY (exposure MC)'),
        dict(item='reflected / back-scattered out of the ship from W and LiH faces', TW=refl/1e12, share_of_intercepted=Q['albedo_photon'],
             evidence='ESTIMATE'),
        dict(item='transmitted through shield and crown bodies', TW=0.0, evidence='THEORY: the crew-grade and heat-grade bodies are many attenuation '
             'lengths thick; transmission is absorbed further on (counted as deposition)'),
        dict(item='deposited in machinery as drawn (no curtain): rejected heat', TW=(to_machinery_ph+intercepted_n)/1e12,
             gap_factor=(to_machinery_ph+intercepted_n)/budget, evidence='THEORY'),
        dict(item='rim radiators at 3,000 K can reject', TW=rim_W/1e12, evidence='THEORY (T^4)'),
        dict(item='allowed machinery deposition (canon 4e-5 of fusion power)', TW=budget/1e12, evidence='CANON'),
        dict(item='must be stopped in the FT-13 curtain and leave with the exhaust', TW=need_stop/1e12, share_of_intercepted=need_stop/(intercepted_ph+intercepted_n),
             evidence='PROPOSED (fiction): energy conserved, it heats curtain hydrogen that leaves through the nozzle')]
    return dict(
        evidence='THEORY + ESTIMATE + LITERATURE (recalled attenuation data) + PROPOSED premise', P_fus_TW=P_fus/1e12, rows=rows,
        gap_phase4=P4['radiation']['gap_factor_after_rims'],
        gap_photons_and_neutrons=(to_machinery_ph+intercepted_n)/budget,
        curtain=dict(transmission_needed=trans, optical_depth=tau, column_g_cm2=col_g_cm2, column_kg_m2=col_kg_m2, area_m2=area, inventory_t=inv_t,
                     density_kg_m3_at_thickness=rho, thickness_m=Q['curtain_thickness_m'], flow_kg_s=flow, neutron_mean_free_paths=n_mfp,
                     gas_pressure_GPa_at_1eV=p_gas/1e9, magnetic_pressure_GPa=p_mag/1e9,
                     compton_scatters_to_deposit=math.log(1/0.05)/Q['compton_deposit']),
        findings=[
            'The 1,737x gap of Phase IV counted photons only; the neutrons in sight add %.0fx the budget on top (%.0fx together). Both are kept as findings.'
            % (intercepted_n/budget, (to_machinery_ph+intercepted_n)/budget),
            'Rim radiators at 3,000 K reject %.1f TW against %.0f TW deposited: radiators cannot close the gap; only not depositing it can.'
            % (rim_W/1e12, (to_machinery_ph+intercepted_n)/1e12),
            'Physics allows one honest route: stop the radiation in matter that then leaves the ship. Hydrogen injected as a curtain between the burn '
            'and the lattice absorbs photons by Compton scattering (about %.0f scatters to give up 95 %% of a 100 keV photon) and moderates neutrons '
            '(%.0f mean free paths), and the heated hydrogen leaves through the nozzle as reaction mass.' % (math.log(1/0.05)/Q['compton_deposit'], n_mfp),
            'The required curtain is the fictional premise: optical depth %.1f, %.0f g/cm2 of hydrogen held in place around each burn (%.0f t in the four '
            'engines, %.0f kg/m3 at %.1f m thick, about %.0f x liquid-hydrogen density), refreshed at %.2f kg/s. Its gas pressure at 1 eV (~%.0f GPa) '
            'exceeds the magnetic pressure of the 132 T field (%.1f GPa): no known confinement holds it.' % (
                tau, col_g_cm2, inv_t, rho, Q['curtain_thickness_m'], rho/71.0, flow, p_gas/1e9, p_mag/1e9)],
        premise='FT-P3-03 (distributed radiation management) = FT-13 curtain held as a dense, cold, magnetically structured hydrogen layer at '
                'optical depth >= %.1f around each burn, with its energy leaving in the exhaust; rims and shields carry the remaining 4e-5. '
                'Classed SPECULATIVE future engineering: the energy accounting is physical, the confinement of the layer is not.' % tau)


# ---------------------------------------------------------------------------------------------------------------------------------
# 3. Mass architecture: calculated, drawn, fictional target
# ---------------------------------------------------------------------------------------------------------------------------------

def cradle_t(m_t):
    c = Q['cradle']; F = 10*G0*m_t*1e3
    return c['factor']*F/c['stress_Pa']*c['length_m']*c['rho']/1e3


def ledger_calc(P, m):
    L = fda4.ledger_D(P, m); L['cradle_t'] = cradle_t(m); L['district_t'] = L['total_t']+L['cradle_t']
    return L


def split_shield(L):
    """The calculated forward shield split into its crew-grade core and heat-grade ring (Phase IV areal rule)."""
    G = fda4.GEO; ak = G['areal']; core = math.pi*G['R_core']**2*ak['crew_grade']/1e3
    each = dict(L['per_engine_t']); ring = each.pop('forward_shield')-core
    out = {}
    for k, v in each.items():
        out[k] = v
        if k == 'fusion_region_field_system':
            out['shield_core'] = core; out['shield_ring'] = ring
    return out


def ledger_fic(P, m, stretch=False, k=1.0):
    """Adopted fictional design mass: each calculated item divided by its improvement factor (the advance is named in Q['fic_factors']);
    k scales the whole district (used only to find the mass that closes a mission)."""
    L = ledger_calc(P, m); f = Q['fic_factors']; X = Q['fic_stretch_extra']
    each = {kk: k*v/f[kk][0]/(X[kk][0] if stretch and kk in X else 1.0) for kk, v in split_shield(L).items()}
    hub = k*L['hub_t']/f['hub'][0]; cr = k*L['cradle_t']/f['cradle'][0]
    return dict(per_engine_t=each, engine_t=sum(each.values()), hub_t=hub, cradle_t=cr, district_t=4*sum(each.values())+hub+cr)


def drive_calc(P, m):
    return ledger_calc(P, m)['district_t']


def drive_fic(P, m):
    return ledger_fic(P, m)['district_t']


def drive_fic_stretch(P, m):
    return ledger_fic(P, m, stretch=True)['district_t']


def mass_architecture(base, fw, haf, P_ref, m_ref, f301):
    keep = fda4.GEO['R_sh']; fda4.GEO.update(R_sh=P4['shields']['chosen']['R_outer_m'])
    calc_r1 = ledger_calc(P_ref, m_ref); fda4.GEO.update(R_sh=keep)
    calc = ledger_calc(P_ref, m_ref); fic = ledger_fic(P_ref, m_ref); fst = ledger_fic(P_ref, m_ref, stretch=True)
    items = []
    X = Q['fic_stretch_extra']
    for k, v in split_shield(calc).items():
        items.append(dict(item=k, scope='per engine', calculated_t=v, fictional_t=fic['per_engine_t'][k], stretch_t=fst['per_engine_t'][k],
                          factor=Q['fic_factors'][k][0], advance=Q['fic_factors'][k][1], stretch_advance=X[k][1] if k in X else None))
    items.append(dict(item='hub', scope='shared', calculated_t=calc['hub_t'], fictional_t=fic['hub_t'], stretch_t=fst['hub_t'], factor=Q['fic_factors']['hub'][0],
                      advance=Q['fic_factors']['hub'][1]))
    items.append(dict(item='cradle and thrust struts', scope='shared', calculated_t=calc['cradle_t'], fictional_t=fic['cradle_t'], stretch_t=fst['cradle_t'],
                      factor=Q['fic_factors']['cradle'][0], advance=Q['fic_factors']['cradle'][1]))
    s = fda4.Q['services_engine_t']; h = fda4.Q['hub_t']
    owners = [
        ('fusion-region field system, seed rings, lattice', 'engine (fusion_region_field_system)', 'not in the hub'),
        ('seed-field power, field control, ignition support, fuel feed, cryo and lithium loops', 'engine (local_services %.0f t)' % sum(s.values()),
         'the hub holds only the charging store and switchgear that feed four engines'),
        ('propellant manifold, isolation valves', 'hub (%.0f t)' % h['propellant_manifold_and_isolation'], 'engine holds only its injector ring'),
        ('thermal headers', 'hub (%.0f t)' % h['thermal_headers'], 'engine holds its own loops; HOT blades are the WSI thermal system'),
        ('engine cage, collar, trunnions', 'engine (thrust_structure)', 'cradle starts at the trunnion pins'),
        ('cradle and thrust struts', 'district (cradle)', 'thrust ring and braced core belong to FORTRESS (705 t topology)'),
        ('equipment mounts, burn stays, tank compartments', 'FORTRESS', 'not in the district'),
        ('HOT upgrade (FT-15)', 'thermal system (ship ledger)', 'not in the district'),
        ('surge injection storage (50 t)', 'ship ledger', 'the injector rings are in the engines')]
    m_design = P4['ships']['0.5g']['D']['departure_t']
    return dict(evidence='THEORY (calculated ledger) + DERIVED (drawn) + PROPOSED (fictional allocation)',
                columns=dict(calculated='installed mass by the physics ledger at equal assumptions: the ledger owns installed mass',
                             drawn='mass of the drawn representation (geometry x material density): a representation estimate, never adopted',
                             fictional='the adopted fictional design target: each item divided by a named improvement factor; a target, not a result'),
                reference_point=dict(P_fus_TW=P_ref/1e12, departure_t=m_ref, note='the Phase IV common comparison point (A\'s design power)'),
                calculated_district_t=calc['district_t'], calculated_phase4_t=P4['equal_power']['D']['total_t'], cradle_added_t=calc['cradle_t'],
                calculated_R1_with_cradle_t=calc_r1['district_t'],
                note_reference='Phase IV reference 3,112 t (swept root R1, no cradle) is kept: with the cradle now booked it is %.0f t; the selected '
                               'reduced-sweep root (9 m shields) raises the calculated district to %.0f t' % (calc_r1['district_t'], calc['district_t']),
                drawn_district_t=f301['drawn_cluster_t'], fictional_district_t=fic['district_t'], fictional_stretch_district_t=fst['district_t'],
                items=items, owners=owners,
                check='no item appears twice: services in the engines, shared machinery in the hub, the cradle once, FORTRESS and HOT in the ship ledger')


# ---------------------------------------------------------------------------------------------------------------------------------
# 4. Ships, missions and reserves on one basis
# ---------------------------------------------------------------------------------------------------------------------------------

def base_at_ve(base, ve):
    b = copy.deepcopy(base); b['ve_m_s'] = ve
    return b


def ships(base, fw, haf, ve_cases):
    out = {}
    keep = fda3.fortress_compact
    for label, fn, mat2 in (('calculated', drive_calc, False), ('fictional', drive_fic, False), ('fictional_stretch', drive_fic_stretch, False),
                            ('fictional_stretch_mat2', drive_fic_stretch, True)):
        fda3.fortress_compact = (lambda fw_, m: fortress_705(fw_, m, mat2=True)) if mat2 else fortress_705
        for vk, ve in ve_cases.items():
            for a in (0.5, 0.25):
                b = base_at_ve(base, ve)
                sh = fda4.design_ship_with(b, fw, a, fn, haf)
                out[f'{label}|{vk}|{a:g}g'] = sh
    fda3.fortress_compact = keep
    return out


def ship_row(sh):
    return dict(departure_t=sh['departure_t'], dry_t=sh['dry_t'], end_t=sh['end_t'], thrust_MN=sh['thrust_N']/1e6, fusion_TW=sh['fusion_W']/1e12,
                jet_TW=sh['jet_W']/1e12, hot_T_needed_K=sh['hot_T_needed_K'], drive_t=sh['ledger_t']['drive_district'], fortress_t=sh['fortress']['net_t'],
                four_burn_v_c=sh['four_burn_v_c'], a_end_g=sh['a_end_g'])


def operating_envelope(b, sh):
    """One common basis: constant directed jet power P (the drive's rating at the design point), thrust F = 2 eta_mix P / ve, eta_mix = 1 at or
    below the plain-drive acceleration and FT-P3-05's value above it; mass changes along the mission (departure and end)."""
    P = sh['jet_W']; ve0 = b['ve_m_s']; rows = []
    for name, a, dur, req in (('efficient cruise', None, None, 'mission-dependent'), ('ordinary 0.5 g', 0.5, None, 'target'),
                              ('lower-performance 0.25 g', 0.25, None, 'alternative'), ('high-performance 1.5 g', 1.5, 6*3600.0, 'target'),
                              ('surge 3 g', 3.0, 3600.0, 'target, ~1 h'), ('emergency 10 g', 10.0, 60.0, 'target, ~60 s')):
        for case, m in (('departure', sh['departure_t']*1e3), ('end', sh['end_t']*1e3)):
            F_plain = 2*P/ve0
            if a is None or a*G0*m <= F_plain*(1+1e-6):
                F = F_plain if a is None else a*G0*m; ve = ve0 if a is None else min(ve0, 2*P/F); eta = 1.0
                if a is not None and F < F_plain:
                    ve = ve0; note = 'throttled at canon ve (power %.0f %% of rating)' % (100*F/F_plain)
                else:
                    note = 'plain drive at full power'
            else:
                eta = Q3['eta_mix_10g']; F = a*G0*m; ve = 2*eta*P/F; note = 'FD-S1: hydrogen loaded into the jet, mixing loss %.0f %%' % (100*(1-eta))
            md = F/ve
            rows.append(dict(regime=name, requirement=req, mass_case=case, accel_g=F/m/G0, thrust_MN=F/1e6, thrust_per_engine_MN=F/4/1e6,
                             ve_km_s=ve/1e3, flow_kg_s=md, mixing_eff=eta, jet_power_lost_TW=(1-eta)*P/1e12, duration_s=dur,
                             propellant_t=md*dur/1e3 if dur else None, note=note))
    return dict(evidence='THEORY (F = 2 eta P / ve) + FICTION FD-S1 + PROPOSED FT-P3-05', jet_TW=P/1e12, rows=rows,
                note='Constant-power and variable-performance cases on one basis: the core and its absorbed heat stay at the rating; FD-S1 trades '
                     'exhaust velocity for thrust; the mixing loss (8 %) leaves as nozzle heat at the regen limit.')


def reserves_and_missions(b, sh):
    """Reserve options recomputed on the final fictional design ship, and mission profiles on the fixed WSI-1.1 tanks."""
    em = fda4.burn_profile(b, sh, 10.0, 60.0, Q4['onset_s'], Q4['onset_s'])
    su = fda4.burn_profile(b, sh, 3.0, 3600.0, 10.0, 10.0, shape='linear', dt=0.5)
    hp = fda4.burn_profile(b, sh, 1.5, 6*3600.0, 20.0, 20.0, shape='linear', dt=2.0)
    ve = b['ve_m_s']; U = b['propellant_usable_t']; res = b['residual_t']; dry = sh['dry_t']; v1 = 0.016*C
    reserves = dict(none=0.0, emergency_only=em['propellant_t'], emergency_and_surge=em['propellant_t']+su['propellant_t'],
                    high_performance=em['propellant_t']+su['propellant_t']+hp['propellant_t'])
    profiles = []
    for name, rk, plan in (('standard mission (emergency reserve held)', 'emergency_only', 'four_equal'),
                           ('maximum-velocity mission (0.016 c out and back, emergency reserve)', 'emergency_only', 'max_out'),
                           ('reference four-burn 0.016 c full return (no reserve)', 'none', 'four_equal'),
                           ('high-performance mission (emergency + surge + 6 h at 1.5 g held)', 'high_performance', 'four_equal'),
                           ('one-way 0.016 c with full emergency and surge reserves', 'emergency_and_surge', 'one_way')):
        R_ = reserves[rk]; m_end = dry+res+R_; m0 = m_end+(U-R_); dv = ve*math.log(m0/m_end)
        if plan == 'four_equal':
            v = [dv/4/C]*4
        elif plan == 'max_out':
            out = min(v1, dv/2); v = [out/C, out/C, max(0.0, (dv-2*out)/2/C), max(0.0, (dv-2*out)/2/C)]
        else:
            out = min(v1, dv/2); v = [out/C, out/C]
        profiles.append(dict(profile=name, reserve=rk, reserve_t=R_, mission_dv_Mm_s=dv/1e6, v_c=v,
                             reaches_reference=min(v) >= 0.016-1e-6 if plan != 'max_out' else v[2] >= 0.016-1e-6))
    return dict(evidence='THEORY (integrated burns at constant jet power; rocket equation on fixed tanks)', emergency=em, surge=su, high_performance=hp,
                reserves_t=reserves, profiles=profiles,
                rule='Reserves are chosen per mission (owner: not every mission carries every maximum-performance scenario). The emergency minute '
                     'is held on every crewed leg; surge and high-performance reserves only on missions that plan them. Nothing is removed silently: '
                     'each profile states what it holds.')


# ---------------------------------------------------------------------------------------------------------------------------------
# 5. Independent engine operation and the habitat stray field
# ---------------------------------------------------------------------------------------------------------------------------------

def dipole_field(m_vec, r_vec):
    r = math.sqrt(sum(c*c for c in r_vec)); rh = [c/r for c in r_vec]; md = sum(a*b for a, b in zip(m_vec, rh))
    return [1e-7*(3*md*rh[i]-m_vec[i])/r**3 for i in range(3)]


def stray_field(g, ldg, ref):
    """Each engine's confinement and nozzle field as an axial dipole m = B V / mu0 at its plasma centre (THEORY, long-solenoid moment), summed
    at the habitat rings for each operating set and polarity plan. Production polarity: quadrupole [+1,-1,-1,+1] (N1..N4). Proposed: the
    diagonal pairs anti-parallel (+1,+1,-1,-1), so every balanced set (four engines or either diagonal pair) has zero net dipole."""
    B = ldg['plasma']['B_T']; V = ldg['plasma']['volume_m3']
    m_core = B*V/MU0
    m_noz = Q3['nozzle_B_T']*math.pi*Q3['nozzle_r_m']**2*Q3['nozzle_L_m']/MU0
    m1 = m_core+m_noz
    xc = 0.5*sum(g['fusion_region_prod']); rings = ref['stations_prod']['rings_x'][0]
    E = g['engines']
    pts = {'ring axis (spin axis)': (rings, 0.0, 0.0), 'ring rim r 31.5 m': (rings, 31.5, 0.0), 'ring rim, 45 deg': (rings, 22.3, 22.3)}
    # engine order here is by azimuth 45/135/225/315; production names: N1 az 45, N2 az 135, N4 az 225, N3 az 315 (diagonals N1+N4, N2+N3).
    # production polarity [N1,N2,N3,N4] = [+1,-1,-1,+1] -> by azimuth [+1,-1,+1,-1]: each diagonal pair parallel
    plans = {'production quadrupole (N1..N4 = +,-,-,+)': [1, -1, 1, -1], 'diagonal pairs anti-parallel (N1+,N4-,N2+,N3-)': [1, 1, -1, -1]}
    sets = {'all four': [0, 1, 2, 3], 'diagonal pair N1+N4': [0, 2], 'diagonal pair N2+N3': [1, 3], 'three engines (N4 out)': [0, 1, 3],
            'single engine N1': [0]}
    rows = []
    for pn, pol in plans.items():
        for sn, idx in sets.items():
            best = 0.0
            for pname, p in pts.items():
                Bv = [0.0, 0.0, 0.0]
                for k in idx:
                    r = (p[0]-xc, p[1]-E[k]['y'], p[2]-E[k]['z'])
                    b = dipole_field((pol[k]*m1, 0.0, 0.0), r)
                    Bv = [Bv[i]+b[i] for i in range(3)]
                best = max(best, math.sqrt(sum(c*c for c in Bv)))
            net = sum(pol[k] for k in idx)
            rows.append(dict(polarity=pn, engines=sn, net_dipole_units=net, B_max_uT=best*1e6))
    Bq = {r['engines']: r['B_max_uT'] for r in rows if r['polarity'].startswith('production')}
    Bp = {r['engines']: r['B_max_uT'] for r in rows if r['polarity'].startswith('diagonal')}
    pair_d = 48.0
    return dict(evidence='THEORY (magnetic dipole far field; long-solenoid moment) + PROPOSED polarity plan', moment_each_Am2=m1,
                moment_core_Am2=m_core, moment_nozzle_Am2=m_noz, distance_m=rings-xc, rows=rows, limits_uT=Q['stray']['B_limit_uT'],
                adjacent_spacing_m=2*24.0*math.sin(math.radians(45)), adjacent_force_MN=3*1e-7*m1**2/(2*24.0*math.sin(math.radians(45)))**4/1e6,
                diagonal_force_MN=3*1e-7*m1**2/pair_d**4/1e6,
                verdict=('Four engines in the production quadrupole leave %.0f uT at the rings, but a diagonal pair of that set is two parallel dipoles: '
                         '%.0f uT (Earth field ~50 uT, sensitive instruments ~100 uT, implant guidance ~500 uT). Each engine\'s field is charged from zero '
                         'at every ignition, so polarity is an operating choice: four engines charge as the quadrupole, a planned diagonal pair charges '
                         'anti-parallel (%.0f uT). After an unplanned pair trip the remaining parallel pair gives ~%.0f uT until it is recharged '
                         'anti-parallel (about two hours): habitat instruments are rated for it. Three engines or one engine leave a dipole (%.0f uT) '
                         'and run only at trim thrust or for seconds. Neighbouring engines push or pull on each other with about %.0f MN at full field '
                         '(dipole estimate), a static cradle load in every plan.')
                        % (Bq['all four'], Bq['diagonal pair N1+N4'], Bp['diagonal pair N1+N4'], Bq['diagonal pair N1+N4'], Bq['three engines (N4 out)'],
                           3*1e-7*m1**2/(2*24.0*math.sin(math.radians(45)))**4/1e6))


def engine_operations(sh, ldg, stray):
    m = sh['departure_t']*1e3; F_e = sh['thrust_N']/4
    W1 = ldg['field_each_TJ']*1e12
    return [
        dict(function='individual ignition', requirement='seed field charged per engine from the hub store: %.1f h at 100 MW (%.2f TJ); lattice at '
             'field before fuel; one engine at a time to the store limit, lit only as a diagonal pair above trim thrust' % (W1/100e6/3600, W1/1e12)),
        dict(function='coordinated propulsion', requirement='master clock in the hub supervisor: thrust matched within 0.5 %% per engine; ripple phases '
             'spread by 90 deg; the same burn plan to all four'),
        dict(function='engine isolation', requirement='hub valves and breakers per engine (two independent halves by diagonal pair); local fuel gating '
             'and field dump independent of the hub; safe shutdown never depends on another engine'),
        dict(function='reduced-thrust operation', requirement='diagonal pair at full power: 50 %% thrust, balanced, half the absorbed heat'),
        dict(function='diagonal-pair operation', requirement='balanced, no vectoring; a planned pair is charged anti-parallel: zero net dipole, %.0f uT at the '
             'rings (an unplanned pair left by a trip: %.0f uT until recharged)' % (
                 [r for r in stray['rows'] if r['polarity'].startswith('diagonal') and r['engines'] == 'diagonal pair N1+N4'][0]['B_max_uT'],
                 [r for r in stray['rows'] if r['polarity'].startswith('production') and r['engines'] == 'diagonal pair N1+N4'][0]['B_max_uT'])),
        dict(function='differential thrust', requirement='1 %% pair differential gives %.1f MN m of trim torque; attitude trim without RCS during burns'
             % (2*0.01*F_e*24*math.cos(math.radians(45))/1e6)),
        dict(function='emergency shutdown', requirement='fuel gating closes, burn-down 0.10 s, thrust ramps out in 1.4 s (R8); a trip above 1.5 g trips the '
             'diagonal partner within 0.05 s over a direct engine-to-engine link (pair-trip interlock: FICTIONAL, a FORTRESS interface requirement; '
             'the engine sends the partner trip with its own gating command, so the lag is valve actuation, not detection; needs dynamic verification with flexible modes)'),
        dict(function='maintenance', requirement='an isolated, safed engine is serviced by the hub robots while the other pair may run at reduced cruise; '
             'no access inside a cage within 50 m of a running engine (PROTOTYPE stand-off)'),
        dict(function='vibration (requirement, not analysed)', requirement='four independent thrust sources: a flexible-body FE model of cradle, thrust '
             'ring and braced core must show no mode within 20 %% of the ripple frequencies and the pair-trip transient (Track R)')]


# ---------------------------------------------------------------------------------------------------------------------------------
# 6. Register, canon amendment
# ---------------------------------------------------------------------------------------------------------------------------------

def register(rl, ma, fcl, ships_out, roots):
    c = rl['curtain']
    return [
        dict(id='FT-P3-01', name='Splayed magnetic distribution', status_D='WITHDRAWN for Concept D (kept in the Concept A record)',
             klass='-', spec='D carries no plasma between components: each fusion region exhausts into its own nozzle.'),
        dict(id='FT-P3-02', name='Compact propulsion mass', status_D='PROPOSED (target, not a result)', klass='ADVANCED EXTRAPOLATION',
             spec='district %.0f t calculated (+%.0f t cradle now booked) -> %.0f t fictional design target (stretch %.0f t) at the reference point; '
                  'advances: field cage 24 MJ/kg working, 4.8 GPa structure, curtain-assisted shields, integrated equipment' % (
                      ma['calculated_district_t'], ma['cradle_added_t'], ma['fictional_district_t'], ma['fictional_stretch_district_t'])),
        dict(id='FT-P3-03', name='Distributed radiation management', status_D='PROPOSED (speculative premise)', klass='SPECULATIVE FUTURE ENGINEERING',
             spec='per engine: forward shield (crew dose), local shadow crown frame with 3,000 K rim tiles, and an FT-13 hydrogen curtain of optical depth '
                  '%.1f (%.0f g/cm2) whose energy leaves in the exhaust; machinery deposition held at 4e-5 of fusion power. Preferred blade root %s.'
                  % (c['optical_depth'], c['column_g_cm2'], roots['preferred'])),
        dict(id='FT-P3-04', name='Local high-beta confinement', status_D='PROPOSED', klass='SPECULATIVE FUTURE ENGINEERING',
             spec='four columns a 1.40 m at beta 0.9 and 132 T (1,000 K lattice); per-engine field 0.67 TJ; the mass gain comes from the 24 MJ/kg cage '
                  '(FT-P3-02), not from beta above 0.95'),
        dict(id='FT-P3-05', name='Surge mixing', status_D='PROPOSED, per engine', klass='ADVANCED EXTRAPOLATION',
             spec='eta_mix >= 0.92 from 0.5 g to 10 g at constant jet power; one injector ring with 12 nozzles per engine'),
        dict(id='FT-P3-06', name='Cruise exhaust-velocity improvement', status_D='PROPOSED', klass='ADVANCED EXTRAPOLATION',
             spec='95 %% recovery of unburnt D-He3 from the exhaust edge: ve %.2f Mm/s (ceiling 23.77, canon 19.20); the fictional design ship uses it'
                  % (23.62))]


CANON_AMENDMENT = """Proposed canon amendment (not applied; owner and Drive decision): Wayfarer propulsion topology

Current canon (LOCKED): one Fiji fusion core feeding four magnetic nozzles.
Proposed: four distributed Fiji fusion cores, each integrated with its own magnetic nozzle (the Distributed Fiji Crown), served by one
central propulsion hub.

1. Fusion: four individually controllable D-He3 fusion regions, one per engine, each confined by its own Fiji lattice and seed rings.
2. Exhaust: each fusion region exhausts directly into its own magnetic nozzle. No high-energy plasma is carried between components; there is
   no plasma manifold.
3. Services: one central hub provides propellant (two isolated halves by diagonal pair), seed-field charging, switchgear, synchronisation,
   thermal headers, isolation and robotic maintenance.
4. Operation: four engines, or either diagonal pair, are balanced operating sets. A trip above 1.5 g trips the diagonal partner.
5. Field polarity is set at each ignition: four engines charge as a quadrupole; a planned diagonal pair charges anti-parallel, so no
   balanced set carries a net magnetic dipole.
6. Positions: the four production Vertex positions (pitch 24 m, azimuth 45/135/225/315 deg, cant 2 deg) inside the 390 m ship.
7. Unchanged: fuel (D-He3), canon exhaust velocity, the propellant farm, three radiator blades, the habitat architecture and the Brow.
8. Track F register entries that this topology depends on: FT-12..15 (approved), FT-P3-02..06 (proposed). FT-P3-01 is not required.

Affected canon rows (to be routed by the IGNITION Table of Contents; no Drive edit in this phase): propulsion topology, drive component list,
engine count and naming, fault behaviour, maintenance concept.
"""


def closure_target(base, fw, haf, ve, a_g=0.5, mat2=False):
    """The fictional district mass that closes the reference mission (four 0.016 c burns, no reserve) at a_g with exhaust velocity ve: bisection
    on a scale k applied to the fictional ledger. Reported as a requirement, not as a design."""
    b = base_at_ve(base, ve)
    fc = (lambda fw_, m: fortress_705(fw_, m, mat2=True)) if mat2 else fortress_705
    keep = fda3.fortress_compact; fda3.fortress_compact = fc
    try:
        def v4(k):
            sh = fda4.design_ship_with(b, fw, a_g, lambda P, m: ledger_fic(P, m, k=k)['district_t'], haf)
            return sh
        lo, hi = 0.0, 1.5
        if v4(lo)['four_burn_v_c'] < 0.016:
            sh = v4(lo)
            return dict(a_g=a_g, ve_Mm_s=ve/1e6, mat2=mat2, closes=False, district_t=None, v4_with_no_drive=sh['four_burn_v_c'],
                        note='even a massless drive does not close: the rest of the dry ship is too heavy')
        for _ in range(30):
            mid = 0.5*(lo+hi)
            if v4(mid)['four_burn_v_c'] >= 0.016:
                lo = mid
            else:
                hi = mid
        sh = v4(lo)
        return dict(a_g=a_g, ve_Mm_s=ve/1e6, mat2=mat2, closes=True, k=lo, district_t=sh['ledger_t']['drive_district'], departure_t=sh['departure_t'],
                    dry_t=sh['dry_t'], fortress_t=sh['fortress']['net_t'], hot_T_needed_K=sh['hot_T_needed_K'])
    finally:
        fda3.fortress_compact = keep


def fortress_interfaces(g, sh, L_eng, fic_sh, L_fic):
    """Values the FORTRESS thread asked for (relay 2026-12-05 14:19Z): pickups, installed masses and positions, pair-trip transient, First
    Ignition under D."""
    lo = g['local']; f = g['front_x']; E = g['engines']
    x_tr = f+0.5*(lo['collar'][0]+lo['collar'][1])
    names = {45: 'N1', 135: 'N2', 225: 'N4', 315: 'N3'}
    out = {}
    for label, ship, L in (('calculated', sh, L_eng), ('fictional', fic_sh, L_fic)):
        m = ship['departure_t']*1e3; F10 = 10*G0*m/4; Fe = ship['thrust_N']/4
        # pair trip at 10 g: the tripped engine and its partner both decay over 1.4 s (R8); the partner starts PARTNER_LAG_S later
        dF = F10*PARTNER_LAG_S/1.4; M_pk = dF*24.0; M_no = F10*24.0
        I = m*390.0**2/12
        pe = L['per_engine_t']
        xs = dict(fusion_region_field_system=f+0.5*sum(lo['plasma']), shield_core=f+0.5*sum(lo['shield']), shield_ring=f+0.5*sum(lo['shield']),
                  forward_shield=f+0.5*sum(lo['shield']), local_shadow_crown=f+0.5*sum(lo['crown']),
                  nozzle_coils=f+sum(l['x'] for l in lo['loops'])/len(lo['loops']), thrust_structure=f+0.5*(lo['collar'][0]+lo['exit']),
                  reaction_mass_injection=f+lo['crown'][0], local_services=f+0.5*lo['cartridge'][1], hub_trunk_lines=f-4.0)
        mt = sum(pe.values()); xcg = sum(v*xs[k] for k, v in pe.items())/mt
        out[label] = dict(departure_t=ship['departure_t'], thrust_10g_per_engine_MN=F10/1e6, pickup_load_10g_MN=F10*1.02/1e6,
                          thrust_cruise_per_engine_MN=Fe/1e6, engine_installed_t=mt, engine_cg_x_prod=xcg, hub_t=L['hub_t'], cradle_t=L['cradle_t'],
                          pair_trip=dict(rule='trip above 1.5 g trips the diagonal partner within %.2f s over a direct hardwired engine-to-engine link (not through the hub); both decay over 1.4 s (R8). FORTRESS interface requirement FX-S8 (2026-12-05)' % PARTNER_LAG_S, lag_s=PARTNER_LAG_S,
                                         peak_thrust_difference_MN=dF/1e6, peak_moment_GNm=M_pk/1e9, moment_without_interlock_GNm=M_no/1e9,
                                         rotation_deg=math.degrees(0.5*M_pk/I*1.4**2*0.5),
                                         lateral_load_note='no designed side load: nozzles are not vectored during a trip; the moment is reacted '
                                                           'as differential axial pickup loads into the thrust ring and by the ship rotational inertia'))
    return dict(evidence='THEORY + PROTOTYPE stations', pickups=[dict(engine=names[int(round(e['azimuth_deg']))], azimuth_deg=e['azimuth_deg'],
                radius_from_ship_axis_m=g['pitch_m'], x_prod=x_tr, trunnions='four per engine on the collar (r %.1f m about the engine axis)' % lo['collar_r'],
                lands_on='kept Vertex cradle -> thrust struts -> WSI thrust ring at x -172.7 (the ring the FORTRESS core lands on); no separate frame')
                for e in E], hub=dict(x_prod=fda4.Q['hub_x_prod'], radius_m=fda4.Q['hub_radius_m'], note='carries services and its own struts, never engine thrust'),
                engine_x_prod=dict(front=f, aft=g['aft_x'], fusion_region=g['fusion_region_prod']), cases=out,
                first_ignition=[
                    'Each engine has its own lattice, heat path and field: a power runaway saturates each lattice on its own ((150/132)^4 = 1.67x per engine).',
                    'A single-engine runaway is asymmetric: it shows as a thrust and heat mismatch, the engine is tripped and the pair-trip interlock takes '
                    'its diagonal partner: the ship continues on the other pair. Survivable, not the First Ignition event.',
                    'A symmetric four-engine runaway needs a cause shared by all four: the hub (fuel composition from the shared manifold, the master '
                    'clock, the charging store or the supervisor command path).',
                    'Failed shutdown: Phase V requires fuel gating and field dump to be local and independent per engine (no command through the hub). A '
                    'common-cause failed shutdown across four then needs one upstream common mode (a supervisor or fuel fault) that also defeats four '
                    'local dumps. The Csat candidate keeps its physics per engine; its common-cause story moves to the hub and becomes less probable '
                    'than in the single-core canon.'])


def readiness(roots, rl, ma, sh_fic, stray):
    return [
        dict(item='Geometry inside the envelope', state='READY', note='engines inside r 11.44 m and the Vertex stations; hub inside the central bay; '
             'no length growth'),
        dict(item='Generator form', state='READY for integration as a variant', note='engine and hub are built from the production Vertex generator '
             '(phase4/engine4.py, phase5/engine5.py): a new component module and a cluster generator change, then the full pipeline gate'),
        dict(item='Blade-root change', state='NEEDS OWNER', note='%s changes the HOT blade outline (production geometry and thermal ledger)' % roots['preferred']),
        dict(item='Canon topology', state='NEEDS OWNER + DRIVE', note='one core -> four cores: proposed amendment only'),
        dict(item='Mass', state='TARGET', note='ledger %.0f t calculated; fictional targets %.0f t (closes at 0.25 g) and %.0f t (with MAT2, closes '
             'at 0.5 g): adopting either needs FT-P3-02 approved' % (ma['calculated_district_t'], ma['fictional_district_t'], ma['fictional_stretch_district_t'])),
        dict(item='Radiation', state='OPEN (finding)', note='gap %.0fx photons+neutrons; FT-P3-03 curtain premise' % rl['gap_photons_and_neutrons']),
        dict(item='Structure', state='OPEN (Track R)', note='FE model of cradle, ring, braced core with four sources and the pair-trip transient'),
        dict(item='Stray field', state='PROPOSED operating rule', note='polarity chosen at each charge: quadrupole for four, anti-parallel for a planned pair'),
        dict(item='Production regression gate', state='PASS required before integration', note='full pipeline on the integration branch, not run on '
             'this study (production files unchanged)')]


# ---------------------------------------------------------------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------------------------------------------------------------

def run():
    s, base, ref, fw, g, PA, L1, sd = state()
    fda3.fortress_compact = fortress_705                       # the shared FORTRESS interface for every Phase V ship
    try:
        roots = root_alternatives(base, fw, g, ref, sd, PA)
        pref = [a for a in roots['alternatives'] if a['id'] == roots['preferred']][0]
        fda4.GEO.update(R_sh=pref['R_outer_m'])
        haf = pref['radiating_area_share']
        g5 = fda4.engine_geometry(L1, ref, R_sh=pref['R_outer_m'], R_core=sd['r_core_m'], R_crown=sd['crown']['radius_m'], sweep=pref['sweep_m'])
        ex = fda4.exposure4(g5, ref, n=300_000, seed=12)
        mi_ceiling = 23.77010948879625e6; ve_rec = P4['ve_ledger']['rows'][1]['ve_Mm_s']*1e6
        ve_cases = dict(canon=base['ve_m_s'], recovered=ve_rec)
        sh = ships(base, fw, haf, ve_cases)
        calc5 = sh['calculated|canon|0.5g']; fic5 = sh['fictional_stretch_mat2|recovered|0.5g']     # the adopted fictional design ship
        ldg = ledger_calc(calc5['fusion_W'], calc5['departure_t'])
        rl = radiation_ledger(ex, g5, calc5['fusion_W'], ldg)
        ma = mass_architecture(base, fw, haf, PA, P4['equal_power']['departure_t'], P4['f3_01'])
        fort = fortress_reconciliation(fw, calc5['departure_t'])
        fort_fic = fortress_reconciliation(fw, fic5['departure_t'])
        b_rec = base_at_ve(base, ve_rec)
        env = operating_envelope(b_rec, fic5)
        res = reserves_and_missions(b_rec, fic5)
        env_calc = operating_envelope(base, calc5)
        res_calc = reserves_and_missions(base, calc5)
        st = stray_field(g5, ldg, ref)
        ops = engine_operations(fic5, ldg, st)
        reg = register(rl, ma, None, sh, roots)
        rd = readiness(roots, rl, ma, fic5, st)
        trans = rl['curtain']['transmission_needed']
        for a in roots['alternatives']:
            a['blade_GW_with_curtain'] = a['blade_deposition_GW']*trans
            a['blade_GW_curtain_lost'] = a['blade_deposition_GW']
        r7 = [x for x in roots['scan'] if x['R_outer_m'] == 7.0 and x['sweep_m'] == 0.0][0]
        roots['curtain_dependence'] = dict(
            preserved_profile_with_curtain_GW=r7['blade_GW']*trans, curtain_loss_GW=r7['blade_GW'], target_GW=roots['alternatives'][0]['blade_target_GW'],
            note='With the FT-13 curtain working, even the unswept blades at a 7 m shield see %.2f GW (target %.1f GW): the preserved profile works '
                 'only while the speculative premise holds. On curtain loss the same blades take %.0f GW until shutdown. R3 meets the blade target '
                 'by geometry alone, so curtain loss is a trip, not blade damage: R3 is the fail-safe choice.' % (r7['blade_GW']*trans,
                 roots['alternatives'][0]['blade_target_GW'], r7['blade_GW']))
        closures = [closure_target(base, fw, haf, ve_rec, 0.5), closure_target(base, fw, haf, ve_rec, 0.5, mat2=True),
                    closure_target(base, fw, haf, ve_rec, 0.25), closure_target(base, fw, haf, base['ve_m_s'], 0.25)]
        ldg_fic = ledger_fic(fic5['fusion_W'], fic5['departure_t'], stretch=True)
        ldg_calc_split = dict(ldg, per_engine_t=split_shield(ldg))
        fi = fortress_interfaces(g5, calc5, ldg_calc_split, fic5, ldg_fic)
    finally:
        fda3.fortress_compact = _FC_KEEP
    out = dict(study='FDA Phase V: Distributed Fiji Crown refinement', brief='owner brief 2026-12-05 14:14Z', version='CP1',
               selection='Concept D preferred (fictional propulsion architecture), D2 Open technological preferred treatment; A, B, C, Phase II kept as research',
               params=Q, root=roots, geometry=g5, exposure=ex, radiation_ledger=rl, mass=ma,
               ships={k: ship_row(v) for k, v in sh.items()}, fortress=fort, fortress_fictional=fort_fic,
               envelope_fictional=env, envelope_calculated=env_calc, missions_fictional=res, missions_calculated=res_calc,
               stray_field=st, operations=ops, register=reg, canon_amendment=CANON_AMENDMENT, readiness=rd,
               ledger_calculated_design=ldg, ledger_fictional_design=ldg_fic, closure=closures, fortress_interfaces=fi)
    OUT.mkdir(exist_ok=True)
    h = hashlib.sha256()
    for p in (TASK/'fda.py', TASK/'phase2/fda2.py', TASK/'phase3/fda3.py', TASK/'phase4/fda4.py', HERE/'fda5.py'):
        h.update(p.read_bytes())
    out['inputs_hash'] = h.hexdigest()[:16]
    (OUT/'fda5.json').write_text(json.dumps(out, indent=1, default=float))
    return out


def summary(o):
    L = []
    p = L.append
    r = o['root']
    p('ROOT scan (R_out, sweep, blade share, in-sight, meets):')
    for x in r['scan']:
        p('  %4.1f %4.0f %.2e %.3f %s' % (x['R_outer_m'], x['sweep_m'], x['blade_share'], x['in_sight'], x['meets']))
    for a in r['alternatives']:
        p('ALT %s %s R%.1f sw%.0f blade %.1f GW (target %.1f) area %.0f %% shields %.0f t ship %.0f t drive %.0f t HOT %.0f K' % (
            a['id'], a['name'], a['R_outer_m'], a['sweep_m'], a['blade_deposition_GW'], a['blade_target_GW'], 100*a['radiating_area_share'],
            a['shields_t'], a['ship_0p5g_departure_t'], a['drive_t'], a['hot_T_needed_K']))
    p('ROOT verdict: '+r['verdict'])
    for x in o['radiation_ledger']['rows']:
        p('  RAD %-75s %10.2f TW' % (x['item'], x['TW']))
    p('  curtain '+json.dumps({k: round(v, 3) for k, v in o['radiation_ledger']['curtain'].items()}))
    for f_ in o['radiation_ledger']['findings']:
        p('  * '+f_)
    m = o['mass']
    p('MASS calc %.0f (P4 %.0f, cradle +%.0f) drawn %.0f fictional %.0f stretch %.0f' % (m['calculated_district_t'], m['calculated_phase4_t'],
      m['cradle_added_t'], m['drawn_district_t'], m['fictional_district_t'], m['fictional_stretch_district_t']))
    for it in m['items']:
        p('   %-28s %-10s calc %7.1f fic %7.1f x%.2f' % (it['item'], it['scope'], it['calculated_t'], it['fictional_t'], it['factor']))
    for k, v in o['ships'].items():
        p('SHIP %-34s dep %8.0f dry %7.0f drive %6.0f fort %5.0f F %6.1f MN P %6.0f TW HOT %5.0f K v4 %.4f' % (
            k, v['departure_t'], v['dry_t'], v['drive_t'], v['fortress_t'], v['thrust_MN'], v['fusion_TW'], v['hot_T_needed_K'], v['four_burn_v_c']))
    p('FORTRESS '+o['fortress']['verdict'])
    for k in ('missions_calculated', 'missions_fictional'):
        mm = o[k]
        p(k+' reserves '+json.dumps({a: round(b, 1) for a, b in mm['reserves_t'].items()}))
        for pr in mm['profiles']:
            p('   %-70s %6.0f t  %s  ref %s' % (pr['profile'], pr['reserve_t'], ' / '.join('%.4f' % v for v in pr['v_c']), pr['reaches_reference']))
    for x in o['envelope_fictional']['rows']:
        p('  ENV %-26s %-9s a %5.2f F/eng %7.1f MN ve %7.0f km/s prop %s  %s' % (x['regime'], x['mass_case'], x['accel_g'], x['thrust_per_engine_MN'],
          x['ve_km_s'], ('%.0f t' % x['propellant_t']) if x['propellant_t'] else '-', x['note']))
    st = o['stray_field']
    p('STRAY m each %.2e A m2 at %.0f m' % (st['moment_each_Am2'], st['distance_m']))
    for x in st['rows']:
        p('   %-42s %-24s net %+d  %.2f uT' % (x['polarity'], x['engines'], x['net_dipole_units'], x['B_max_uT']))
    p('   adjacent force %.1f MN' % st['adjacent_force_MN'])
    for x in o['register']:
        p('REG %s %s: %s' % (x['id'], x['status_D'], x['spec']))
    for x in o['closure']:
        p('CLOSE '+json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in x.items()}))
    p('CURTAIN-DEP '+o['root']['curtain_dependence']['note'])
    fi = o['fortress_interfaces']
    p('PICKUPS '+json.dumps(fi['pickups'][0]))
    for k, v in fi['cases'].items():
        p('FI %s %s' % (k, json.dumps({a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items() if a != 'pair_trip'})))
        p('   trip '+json.dumps({a: (round(b, 3) if isinstance(b, float) else b) for a, b in v['pair_trip'].items()}))
    p('STRAY verdict '+o['stray_field']['verdict'])
    for x in o['readiness']:
        p('READY %-28s %-28s %s' % (x['item'], x['state'], x['note']))
    return '\n'.join(L)


if __name__ == '__main__':
    o = run()
    t = summary(o)
    (OUT/"summary_cp1.txt").write_text(t)
    print(t)
