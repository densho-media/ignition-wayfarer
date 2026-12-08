"""FDA Phase VI: Distributed Fiji Crown production integration (owner brief 2026-12-05 15:36Z). The exploration ends here: Concept D,
treatment D2 and blade root R3 are adopted as the production candidate, and this script turns the Phase V numbers into the three
machine-readable configurations the production build reads (data/architecture/fiji_crown.json).

    python3 lab/studies/fiji-drive-architecture/phase6/fda6.py     # writes phase6/results/fda6.json and data/architecture/fiji_crown.json

What it does, reusing Phase V function by function (nothing here re-opens topology):
  1. FORTRESS at the FORTRESS-owned FX-S8 value (923 t at WSI-1.1, 0.05 s partner trip) instead of the FX-S6 705 t topology value; one
     shared interface, inertial scaling, no second credit.
  2. Three configurations on the WSI-1.1 base with R3 (25 m chamfer, 9 m shields):
       ENGINEERING_REFERENCE   calculated district (3,633 t at the Phase IV reference point) on the calculated ship, canon ve;
       FICTIONAL_PRODUCTION    1,100 t district allocation under FT-P3-02, component ledger, full-return design point 0.25 g;
       LIGHTWEIGHT_DEVELOPMENT 800 t + MAT2 FORTRESS core, conditional 0.5 g design point (never replaces the 1,100 t baseline).
  3. Missions per configuration: reference four-burn, standard with emergency reserve, high-performance, one-way, reduced-engine
     contingency (one diagonal pair).
  4. Operations specification: ignition, four-engine, diagonal pair, economy, ordinary, performance, surge, emergency, controlled shutdown,
     failed-engine isolation; startup energy, charging, stored field, local dump and its heat.
  5. Radiation: the 93.69 TW interception against the 0.51 kg/s curtain flow (inventory, replenishment, exhaust flow, energy transport).
  6. Technology requirements and register revisions (FT-P3-01 withdrawn for D; HOT temperature against FT-15).
Every value is labelled RESEARCH (calculated, Track R) or FICTIONAL (Track F target); nothing here is canon.
"""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(TASK/'phase5'))
import fda5   # noqa: E402  (imports fda4, fda3, fda)

fda4, fda3, fda = fda5.fda4, fda5.fda3, fda5.fda
G0, C = fda.G0, fda.C
P5 = json.loads((TASK/'phase5/results/fda5.json').read_text())
OUT = HERE/'results'
PINNED = ROOT/'data/architecture/fiji_crown.json'

FORTRESS = dict(total_wsi_t=923.0, departure_wsi_t=16355.93, partner_lag_s=fda5.PARTNER_LAG_S,
                source='FORTRESS thread FX-S8 (relay 2026-12-05): integrated slice qualified at 923 t on WSI-1.1 with the 0.05 s direct '
                       'engine-to-engine partner trip; FORTRESS owns this number, the district only carries the pickups')
ACCEL = dict(economy=0.25, ordinary=0.5, performance=1.5, surge=3.0, emergency=10.0)
DURATION_S = dict(surge=3600.0, emergency=60.0, performance=6*3600.0)
ALLOC = dict(FICTIONAL_PRODUCTION=1100.0, LIGHTWEIGHT_DEVELOPMENT=800.0)
VE_REC = P5['register'][-1]['spec']                        # FT-P3-06 text (value below)
VE_RECOVERED = 23.62292473313831e6                        # FT-P3-06: 95 % unburnt D-He3 recovery (Phase IV ve ledger)


def fortress_fxs8(fw, departure_t, mat2=False):
    """FORTRESS at FX-S8: the FX-S6 topology parts scaled so the total is 923 t at WSI-1.1, then inertially with departure mass."""
    ref = fda5.fortress_705(fw, fw['wsi_departure_t'])['net_t']
    r = fda5.fortress_705(fw, departure_t, mat2=mat2); k = FORTRESS['total_wsi_t']/ref
    parts = {n: v*k for n, v in r['parts_t'].items()}; m2 = r['mat2_credit_t']*k
    return dict(scale=r['scale'], parts_t=parts, integration_credit_t=0.0, mat2_credit_t=m2, net_t=sum(parts.values())-m2,
                reconciliation=f"{FORTRESS['total_wsi_t']:.0f} t at {fw['wsi_departure_t']:.0f} t (FX-S8) -> {sum(parts.values())-m2:.0f} t at "
                               f"{departure_t:.0f} t" + (' with a MAT2 core' if mat2 else ''))


def fixed_district(total_t, stretch):
    """A drive function that books a fixed district allocation, split over the components in the proportions of the fictional ledger at the
    actual design power (one mass owner per component; the allocation is the owner's target, not a calculation)."""
    def fn(P, m):
        return total_t
    def split(P, m):
        L = fda5.ledger_fic(P, m, stretch=stretch); k = total_t/L['district_t']
        return dict(per_engine_t={n: v*k for n, v in L['per_engine_t'].items()}, engine_t=L['engine_t']*k, hub_t=L['hub_t']*k,
                    cradle_t=L['cradle_t']*k, district_t=total_t, scale_from_fictional_ledger=k)
    return fn, split


def design(base, fw, a_g, drive_fn, haf, mat2=False):
    keep = fda3.fortress_compact
    fda3.fortress_compact = (lambda fw_, m: fortress_fxs8(fw_, m, mat2=True)) if mat2 else fortress_fxs8
    try:
        return fda4.design_ship_with(base, fw, a_g, drive_fn, haf)
    finally:
        fda3.fortress_compact = keep


def closure(base, fw, haf, a_g, mat2, stretch):
    """The district allocation that just closes the reference mission (four 0.016 c burns, no reserve) at a_g: bisection on the allocation."""
    def v4(t):
        return design(base, fw, a_g, lambda P, m: t, haf, mat2)['four_burn_v_c']
    if v4(0.0) < 0.016:
        return dict(closes=False, allowance_t=None, v4_massless_c=v4(0.0))
    lo, hi = 0.0, 4000.0
    for _ in range(40):
        mid = 0.5*(lo+hi)
        lo, hi = (mid, hi) if v4(mid) >= 0.016 else (lo, mid)
    return dict(closes=True, allowance_t=lo)


def needed_ve(base, fw, haf, a_g, drive_fn, mat2):
    """The exhaust velocity at which this configuration closes the reference mission (fixed district, fixed tanks): the advance that would
    close it instead of growing the ship."""
    def v4(ve):
        return design(fda5.base_at_ve(base, ve), fw, a_g, drive_fn, haf, mat2)['four_burn_v_c']
    lo, hi = base['ve_m_s'], 40e6
    if v4(lo) >= 0.016:
        return lo
    for _ in range(40):
        mid = 0.5*(lo+hi)
        lo, hi = (lo, mid) if v4(mid) >= 0.016 else (mid, hi)
    return hi


def needed_fortress(base, fw, haf, a_g, drive_fn, mat2):
    """The FORTRESS total at WSI-1.1 (FX-S8 basis 923 t) at which this configuration closes: the structural advance that would close it."""
    keep = FORTRESS['total_wsi_t']
    def v4(t):
        FORTRESS['total_wsi_t'] = t
        try:
            return design(base, fw, a_g, drive_fn, haf, mat2)['four_burn_v_c']
        finally:
            FORTRESS['total_wsi_t'] = keep
    if v4(0.0) < 0.016:
        return None
    lo, hi = 0.0, keep*2
    for _ in range(40):
        mid = 0.5*(lo+hi)
        lo, hi = (mid, hi) if v4(mid) >= 0.016 else (lo, mid)
    return lo


def burn_days(sh, ve, n_eng=4):
    """Four equal burns at constant thrust (the rating at departure, F = a m g) on n engines: days per burn and total."""
    F = sh['thrust_N']*n_eng/4; m0 = sh['departure_t']*1e3; me = sh['end_t']*1e3; R = (m0/me)**0.25
    ms = [m0/R**i for i in range(5)]
    days = [(a-b)*ve/F/86400 for a, b in zip(ms, ms[1:])]
    return dict(engines=n_eng, thrust_MN=F/1e6, days=days, total_days=sum(days), a_start_g=F/m0/G0, a_end_g=F/me/G0)


def missions(base, sh, label):
    m = fda5.reserves_and_missions(base, sh)
    four, two = burn_days(sh, base['ve_m_s']), burn_days(sh, base['ve_m_s'], 2)
    m['reduced_engine'] = dict(
        rule='one engine tripped -> its diagonal partner trips (0.05 s); the ship continues on the other diagonal pair at half thrust and half '
             'jet power, same exhaust velocity: the mission delta-v is unchanged, every burn takes twice as long, the reserve is unchanged',
        four_engines=four, diagonal_pair=two,
        reaches_reference=[p for p in m['profiles'] if p['profile'].startswith('reference')][0]['reaches_reference'],
        note='a three-engine set is not a balanced operating set (asymmetric thrust and a net dipole); it exists only for the 0.05 s of a trip')
    m['configuration'] = label
    return m


def operations(base, sh, ldg):
    """Operating specification of one configuration (FICTIONAL Track F; research items listed, no certification)."""
    P = sh['jet_W']; F_rate = 2*P/base['ve_m_s']; m0 = sh['departure_t']*1e3; me = sh['end_t']*1e3
    W1 = ldg['field_each_TJ']*1e12; store = 0.71e12; charge_W = 100e6
    env = fda5.operating_envelope(base, sh)
    def row(name, a, dur, rules):
        out = dict(mode=name, accel_g=a, duration_s=dur, rules=rules)
        if a is not None:
            for case, m in (('departure', m0), ('end', me)):
                F = a*G0*m; eta = 1.0 if F <= F_rate*(1+1e-9) else fda3.Q['eta_mix_10g']
                ve = base['ve_m_s'] if F <= F_rate*(1+1e-9) else 2*eta*P/F
                out[case] = dict(thrust_MN=F/1e6, per_engine_MN=F/4/1e6, ve_km_s=ve/1e3, flow_kg_s=F/ve,
                                 power_share=min(1.0, F/F_rate) if eta == 1.0 else 1.0, fd_s1=eta < 1.0,
                                 propellant_t=F/ve*dur/1e3 if dur else None)
        return out
    modes = [
        row('ignition', None, None, ['seed field charged per engine from its own hub bank (%.2f TJ field, %.2f TJ bank, %.1f h at 100 MW)' % (W1/1e12, store/1e12, store/charge_W/3600),
                                     'lattice at field and curtain established before fuel; one engine charges at a time; lit as a diagonal pair, then the second pair',
                                     'polarity set at each charge: quadrupole for four, anti-parallel for a planned pair']),
        row('four-engine', None, None, ['the normal set: thrust matched within 0.5 % per engine, ripple phases 90 deg apart, one burn plan from the hub clock']),
        row('diagonal pair', None, None, ['N1+N4 or N2+N3 at full power: 50 % thrust, balanced, no vectoring; the other pair isolated, safed or in service']),
        row('economy', ACCEL['economy'], None, ['the full-return design point of the fictional production configuration']),
        row('ordinary', ACCEL['ordinary'], None, ['the owner ordinary acceleration; above the rating it is reached by FD-S1 (hydrogen loaded into the jet, lower ve)']),
        row('performance', ACCEL['performance'], DURATION_S['performance'], ['up to 6 h per event; crew on couches']),
        row('surge', ACCEL['surge'], DURATION_S['surge'], ['about 1 h, excluding ramps; nozzle and crown soak 10 min after; inspection before the next surge']),
        row('emergency', ACCEL['emergency'], DURATION_S['emergency'], ['about 60 s, excluding ramps (smoothstep 20 s up and down, FORTRESS DLF 1.02)',
                                                                       'crew in the Burn Stack (FORTRESS); full inspection before any further surge']),
        row('controlled shutdown', None, None, ['fuel gating closes (burn-down 0.10 s), thrust ramps out over 1.4 s (R8)',
                                                'field held, then ramped down into the hub bank over %.1f h at 100 MW (energy recovered, no dump)' % (W1/charge_W/3600)]),
        row('failed-engine isolation', None, None, ['local trip: own fuel gating and own field protection, independent of the hub',
                                                    'trip above 1.5 g: the diagonal partner trips within %.2f s over a direct hardwired engine-to-engine link (FORTRESS FX-S8)' % fda5.PARTNER_LAG_S,
                                                    'hub isolation valves and breakers close the engine\'s half of the manifold; the other pair continues',
                                                    'each engine carries an independent absolute protection reference (FX-E12 lesson): a drift of the hub clock or set-point cannot blind every local trip'])]
    # stored energy and the local dump: what the drawn dump ring can take, and what a fast dump would need
    ring_V = 2*math.pi**2*4.6*0.28**2; ring_m = ring_V*8900*0.6; dT_ring = W1/(ring_m*420)
    graphite_m = W1/(1700*2000)
    energy = dict(field_each_TJ=W1/1e12, bank_each_TJ=store/1e12, charge_h_each=store/charge_W/3600, charge_h_all_sequential=4*store/charge_W/3600,
                  ramp_down_h=W1/charge_W/3600,
                  dump=dict(drawn_ring_mass_t=ring_m/1e3, drawn_ring_temperature_rise_K=dT_ring,
                            graphite_needed_t_at_2000K=graphite_m/1e3,
                            verdict='a fast dump of the whole field into the drawn ring is not thermally credible (rise %.0f K); the ring is a fast '
                                    'protection dump for a fraction of the field (a quench segment, 1/%d of the energy at 1,000 K rise), the rest '
                                    'is recovered into the hub bank or, on a hub loss, ramped down through the rim radiators over minutes. '
                                    'FICTIONAL requirement FT-P6-D: field energy recovery at the engine' % (dT_ring, max(1, int(round(dT_ring/1000))))),
                  heat=dict(rim_radiators='3,000 K crown and shield rims carry the 4e-5 machinery deposition and the slow ramp-down'))
    research = ['flexible-body dynamics of cradle, thrust ring and braced core with four thrust sources and the pair-trip transient',
                'transients: ignition sequencing, charge and ramp-down, quench propagation in a lattice segment',
                'stray field at the habitat in every balanced and unbalanced set (planned anti-parallel pair 37 uT, unplanned pair 251 uT)',
                'physiology of the surge and emergency envelopes (FORTRESS Burn Stack; human-acceleration studies)']
    return dict(evidence='FICTIONAL operating specification (Track F) on THEORY (F = 2 eta P / ve); not certified, not analysed dynamically',
                rating=dict(jet_TW=P/1e12, plain_thrust_MN=F_rate/1e6, plain_accel_departure_g=F_rate/m0/G0, plain_accel_end_g=F_rate/me/G0),
                modes=modes, envelope=env['rows'], energy=energy, research_items=research,
                interactive_note='prepared for a later interactive experience: each mode names its thrust, flow, duration and rules; no state machine is implemented')


def radiation(rl, sh_fic, base):
    """93.69 TW intercepted against 0.51 kg/s: inventory, replenishment, exhaust flow and energy transport, kept separate."""
    c = rl['curtain']; row = [r for r in rl['rows'] if 'curtain' in json.dumps(r).lower()]
    P_int = 93.69e12
    for r in rl['rows']:
        for k, v in r.items():
            if isinstance(v, (int, float)) and 90 < v < 97 and 'TW' in k:
                P_int = v*1e12
    e_kg = P_int/c['flow_kg_s']; ve_eq = math.sqrt(2*e_kg)
    m_dot_jet = sh_fic['thrust_N']/base['ve_m_s']
    kT_J = 1.602e-19; e_1eV = 3*kT_J/1.6726e-27            # ions + electrons at 1 eV, per kg of hydrogen
    hold_s = c['inventory_t']*1e3*e_1eV/P_int
    return dict(evidence='THEORY (energy and mass bookkeeping) on the Phase V ledger; the curtain itself stays SPECULATIVE (FT-13, FT-P3-03)',
                intercepted_TW=P_int/1e12, inventory_t=c['inventory_t'], replenishment_kg_s=c['flow_kg_s'],
                energy_per_kg_J=e_kg, equivalent_velocity_Mm_s=ve_eq/1e6, canon_ve_Mm_s=base['ve_m_s']/1e6,
                residence_h=c['inventory_t']*1e3/c['flow_kg_s']/3600, energy_turnover_s_at_1eV=hold_s,
                ship_exhaust_flow_kg_s=m_dot_jet, curtain_share_of_exhaust_flow=c['flow_kg_s']/m_dot_jet,
                gas_pressure_GPa_at_1eV=c['gas_pressure_GPa_at_1eV'], magnetic_pressure_GPa=c['magnetic_pressure_GPa'],
                reconciliation=[
                    'The 0.51 kg/s is defined so that the curtain hydrogen that leaves carries the intercepted 93.69 TW as exhaust kinetic energy: '
                    '%.2e J/kg is (%.1f Mm/s)^2/2, the canon exhaust velocity. It is part of the exhaust flow (%.0f %% of the ship\'s %.2f kg/s at '
                    'the design point), not an extra flow, and its energy is part of the jet power: no double counting.' % (e_kg, ve_eq/1e6, 100*c['flow_kg_s']/m_dot_jet, m_dot_jet),
                    'The 64 t is the standing inventory (optical depth 7.5 over %.0f m2). At 0.51 kg/s it is replaced once every %.0f h, but at 1 eV it '
                    'holds only %.2f s of the intercepted power: the energy must leave the layer about %.0e times faster than its mass does. Energy '
                    'transport out of the layer into the outflowing hydrogen and on into the nozzle is therefore a separate requirement, not a '
                    'consequence of the flow.' % (c['area_m2'], c['inventory_t']*1e3/c['flow_kg_s']/3600, hold_s, c['inventory_t']*1e3/c['flow_kg_s']/hold_s),
                    'The curtain temperature is not assumed to hold: at 1 eV its gas pressure (%.0f GPa) is already %.0f times the magnetic pressure '
                    '(%.1f GPa). If transfer to the exhaust stops, the layer reaches 1 eV content in %.2f s and the machinery sees the uncurtained '
                    'flux: R3 keeps the blades inside their target by geometry, the engine trips (1.4 s).' % (c['gas_pressure_GPa_at_1eV'],
                     c['gas_pressure_GPa_at_1eV']/c['magnetic_pressure_GPa'], c['magnetic_pressure_GPa'], hold_s)],
                requirements=[
                    dict(id='RAD-1', name='confinement beyond magnetic pressure', need='hold a dense hydrogen layer at %.0f GPa against %.1f GPa of field pressure' % (c['gas_pressure_GPa_at_1eV'], c['magnetic_pressure_GPa'])),
                    dict(id='RAD-2', name='absorption and transport', need='optical depth >= %.1f (%.0f g/cm2) for ~100 keV photons; %.0f neutron mean free paths' % (c['optical_depth'], c['column_g_cm2'], c['neutron_mean_free_paths'])),
                    dict(id='RAD-3', name='transfer into the exhaust', need='move %.1f TW from the standing layer into the leaving hydrogen and the nozzle flow, turnover %.2f s' % (P_int/1e12, hold_s)),
                    dict(id='RAD-4', name='thermodynamic state control', need='keep the layer cold and dense while it absorbs (no assumed temperature)'),
                    dict(id='RAD-5', name='neutron and gamma interactions', need='n-p moderation in the layer; capture gammas and activation counted in the machinery ledger'),
                    dict(id='RAD-6', name='machinery protection', need='lattice, seed rings, loops and blades at <= 4e-5 of fusion power with the curtain; R3 meets the blade target without it'),
                    dict(id='RAD-7', name='controlled failure', need='curtain loss -> local trip, 1.4 s ramp-out, partner trip at 0.05 s; no blade damage (R3), crown and shield rated for the transient')],
                gap=dict(photons_and_neutrons=rl['gap_photons_and_neutrons'], photons_phase4=rl['gap_phase4']),
                register=['FT-12', 'FT-13', 'FT-P3-03'])


def tech_requirements(cfgs, rad, base):
    fp = cfgs['FICTIONAL_PRODUCTION']; ref = cfgs['ENGINEERING_REFERENCE']; lw = cfgs['LIGHTWEIGHT_DEVELOPMENT']
    sp = lambda c: c['district_t']/c['ship']['jet_TW']
    return [
        dict(id='TR-1', name='compact drive specific mass', research=f"{sp(ref):.2f} t/TW jet (calculated district {ref['district_t']:,.0f} t)",
             fictional=f"{sp(fp):.2f} t/TW (1,100 t), {sp(lw):.2f} t/TW (800 t)", register='FT-P3-02 (PROPOSED)'),
        dict(id='TR-2', name='field-cage materials', research='FT-14B 6 MJ/kg working', fictional='24 MJ/kg working (x4), stretch 30 MJ/kg', register='FT-14B, FT-P3-02'),
        dict(id='TR-3', name='local high-beta confinement', research='beta <= 0.5 demonstrated class', fictional='beta 0.9 at 132 T, 1.40 m column, 1,000 K lattice', register='FT-P3-04'),
        dict(id='TR-4', name='radiation management', research=f"gap {rad['gap']['photons_and_neutrons']:,.0f}x (photons + neutrons)", fictional='FT-13 curtain, RAD-1..7', register='FT-12, FT-13, FT-P3-03'),
        dict(id='TR-5', name='surge mixing', research='not demonstrated', fictional=f"eta_mix >= {fda3.Q['eta_mix_10g']:.2f} from the rating to 10 g", register='FT-P3-05'),
        dict(id='TR-6', name='cruise exhaust velocity', research=f"canon {base['ve_m_s']/1e6:.2f} Mm/s", fictional=f"{VE_RECOVERED/1e6:.2f} Mm/s (95 % unburnt recovery)", register='FT-P3-06'),
        dict(id='TR-7', name='refractory HOT radiator', research=f"WSI-1.1 HOT 1,800 K; FT-15 2,400 K",
             fictional=f"{fp['ship']['hot_T_needed_K']:,.0f} K (1,100 t at 0.25 g), {lw['ship']['hot_T_needed_K']:,.0f} K (800 t at 0.5 g), {ref['ship']['hot_T_needed_K']:,.0f} K (reference)",
             register='FT-15 revision proposed'),
        dict(id='TR-8', name='structural load paths', research='FORTRESS 923 t at WSI-1.1 (FX-S8), cradle at 1.6 GPa', fictional='cradle and core at 4.8 GPa class (x3); MAT2 core only in the lightweight configuration',
             register='FT-14B in structure, MAT2 (research candidate)'),
        dict(id='TR-9', name='field energy recovery at the engine', research='a 0.67 TJ field cannot be dumped into a drawn ring', fictional='local recovery and segmented quench dump (FT-P6-D)', register='FT-P6-D (new, PROPOSED)')]


def register_revisions(cfgs):
    fp = cfgs['FICTIONAL_PRODUCTION']; lw = cfgs['LIGHTWEIGHT_DEVELOPMENT']
    return [
        dict(id='FT-P3-01', action='WITHDRAW for Concept D', keep='historical record of Concept A (Phase III/IV)', reason='D carries no plasma between components'),
        dict(id='FT-P3-02', action='REVISE (proposed)', text=f"compact propulsion mass: fictional production district {fp['district_t']:,.0f} t (component "
                                                             f"ledger, 0.25 g sizing); lightweight development {lw['district_t']:,.0f} t with MAT2, conditional "
                                                             f"and never the baseline; research value {cfgs['ENGINEERING_REFERENCE']['district_t']:,.0f} t "
                                                             f"calculated (Phase V point 3,633 t kept as history)"),
        dict(id='FT-P3-03', action='KEEP PROPOSED', text='distributed radiation management with the FT-13 curtain; requirements RAD-1..7; the 1,843x gap, '
                                                         'curtain confinement and energy transport stay open; R3 is not globally fail-safe'),
        dict(id='FT-15', action='KEEP 2,400 K; record requirements (proposed)',
             text=f"refractory HOT: the 2,400 K baseline stays. It covers the 1,100 t economy point ({fp['ship']['hot_T_needed_K']:,.0f} K) only; the "
                  f"research reference needs {cfgs['ENGINEERING_REFERENCE']['ship']['hot_T_needed_K']:,.0f} K and the 800 t 0.5 g point "
                  f"{lw['ship']['hot_T_needed_K']:,.0f} K before margin, so a 2,600 K ceiling would not be sufficient. Sustained operation above "
                  f"the rating stays limited to FD-S1 (constant jet power, unchanged heat)"),
        dict(id='FT-P6-D', action='ADD (proposed)', text='magnetic field-energy recovery at the engine: a 0.67 TJ seed field ramps back into the hub bank; '
                                                         'a segmented quench dump protects one lattice segment at a time; an independent emergency '
                                                         'protection path in each engine does not depend on the hub')]


def run():
    s, base, ref, fw, g, PA, L1, sd = fda5.state()
    roots = P5['root']; pref = [a for a in roots['alternatives'] if a['id'] == 'R3'][0]
    haf = pref['radiating_area_share']
    fda4.GEO.update(R_sh=pref['R_outer_m'])
    b_can = fda5.base_at_ve(base, base['ve_m_s']); b_rec = fda5.base_at_ve(base, VE_RECOVERED)
    cfg = {}
    # ENGINEERING_REFERENCE: the calculated district on the calculated ship (canon ve, ordinary 0.5 g)
    sh = design(b_can, fw, ACCEL['ordinary'], fda5.drive_calc, haf)
    ldg = fda5.ledger_calc(sh['fusion_W'], sh['departure_t'])
    ref_pt = fda5.ledger_calc(PA, P5['mass']['reference_point']['departure_t'])
    cfg['ENGINEERING_REFERENCE'] = dict(
        track='RESEARCH', label='Engineering reference', ve_m_s=base['ve_m_s'], design_accel_g=ACCEL['ordinary'], fortress_mat2=False,
        district_t=sh['ledger_t']['drive_district'], district_reference_point_t=ref_pt['district_t'],
        ledger=dict(per_engine_t=fda5.split_shield(ldg), engine_t=sum(fda5.split_shield(ldg).values()), hub_t=ldg['hub_t'], cradle_t=ldg['cradle_t'], district_t=ldg['district_t']),
        ship=fda5.ship_row(sh), ship_ledger_t=sh['ledger_t'], fortress=sh['fortress'],
        closure=closure(b_can, fw, haf, ACCEL['ordinary'], False, False), _sh=sh, _b=b_can, _ldg=ldg,
        needed=dict(ve_Mm_s=needed_ve(b_can, fw, haf, ACCEL['ordinary'], fda5.drive_calc, False)/1e6, fortress_at_wsi_t=None,
                    note='the calculated district does not close at canon ve even with a massless FORTRESS; the reference is a research value'))
    for name, a_g, mat2, stretch in (('FICTIONAL_PRODUCTION', ACCEL['economy'], False, False), ('LIGHTWEIGHT_DEVELOPMENT', ACCEL['ordinary'], True, True)):
        fn, split = fixed_district(ALLOC[name], stretch)
        sh = design(b_rec, fw, a_g, fn, haf, mat2)
        L = split(sh['fusion_W'], sh['departure_t'])
        cfg[name] = dict(track='FICTIONAL', label=dict(FICTIONAL_PRODUCTION='Fictional production', LIGHTWEIGHT_DEVELOPMENT='Lightweight development')[name],
                         ve_m_s=VE_RECOVERED, design_accel_g=a_g, fortress_mat2=mat2, district_t=ALLOC[name], ledger=L,
                         ship=fda5.ship_row(sh), ship_ledger_t=sh['ledger_t'], fortress=sh['fortress'],
                         closure=closure(b_rec, fw, haf, a_g, mat2, stretch), _sh=sh, _b=b_rec,
                         needed=dict(ve_Mm_s=needed_ve(b_rec, fw, haf, a_g, fn, mat2)/1e6, fortress_at_wsi_t=needed_fortress(b_rec, fw, haf, a_g, fn, mat2),
                                     note='either advance alone closes the reference mission at the fixed tanks; neither is adopted (owner)'),
                         _ldg=fda5.ledger_calc(sh['fusion_W'], sh['departure_t']))
    cfg['FICTIONAL_PRODUCTION']['register'] = 'FT-P3-02 (1,100 t), FT-P3-06 (ve), FT-15 (HOT)'
    cfg['LIGHTWEIGHT_DEVELOPMENT']['register'] = 'FT-P3-02 stretch (800 t), MAT2 core (research candidate), FT-P3-06, FT-15 revision'
    cfg['LIGHTWEIGHT_DEVELOPMENT']['rule'] = 'development target only: never replaces the 1,100 t baseline; MAT2 is not adopted automatically'
    cfg['ENGINEERING_REFERENCE']['register'] = 'none (calculated, Track R)'
    for name, c in cfg.items():
        c['missions'] = missions(c['_b'], c['_sh'], name)
        c['operations'] = operations(c['_b'], c['_sh'], c['_ldg'])
        sh = c['_sh']
        c['wsi_substitution'] = dict(wsi_departure_t=base['departure_t'], wsi_dry_t=base['dry_t'], minus_drive_package_t=-base['drive_package_t'],
                                     plus_district_t=sh['ledger_t']['drive_district'], plus_fortress_t=sh['fortress']['net_t'],
                                     plus_hot_upgrade_t=sh['ledger_t']['hot_upgrade_ft15'], plus_surge_injection_t=sh['ledger_t']['surge_injection_system'],
                                     propellant_loaded_t=base['propellant_loaded_t'], departure_t=sh['departure_t'],
                                     rule='WSI-1.1 dry - the lumped 250 t drive package (HISTORICAL row, superseded) + district + FORTRESS (FX-S8) + '
                                          'HOT upgrade + surge injection; tanks and propellant fixed (no growth to force closure)')
        c['verdicts'] = dict(four_burn_v_c=sh['four_burn_v_c'], closes_reference=sh['four_burn_v_c'] >= 0.016,
                             allowance_t=c['closure'].get('allowance_t'), margin_t=(c['closure']['allowance_t']-c['district_t']) if c['closure'].get('allowance_t') else None)
    rad = radiation(P5['radiation_ledger'], cfg['FICTIONAL_PRODUCTION']['_sh'], b_rec)
    tr = tech_requirements(cfg, rad, base)
    rev = register_revisions(cfg)
    for c in cfg.values():
        for k in ('_sh', '_b', '_ldg'):
            c.pop(k)
    geo = P5['geometry']
    out = dict(study='FDA Phase VI: Distributed Fiji Crown production integration', brief='owner brief 2026-12-05 15:36Z', version='1.0.0',
               id='WF-DFC', status='CANDIDATE (production integration branch; awaiting owner approval; not canon)',
               decisions=dict(concept='D (Distributed Fiji Crown)', treatment='D2 open technological', blade_root='R3 (25 m chamfer, 9 m shields)',
                              topology='four independent local Fiji cores, one shared hub, no plasma manifold', envelope_m=390,
                              accelerations_g=ACCEL, durations_s=DURATION_S, max_velocity_c=0.016,
                              history='Concepts A, B, C and the Phase II ship kept as research (lab/studies/fiji-drive-architecture)'),
               selected='FICTIONAL_PRODUCTION', fortress=FORTRESS,
               root=dict(id='R3', shield_outer_radius_m=pref['R_outer_m'], chamfer_m=pref['sweep_m'], hot_area_share=haf,
                         blade_deposition_GW=pref['blade_deposition_GW'], blade_target_GW=pref['blade_target_GW'],
                         scope='R3 meets the blade-irradiation requirement by geometry alone (curtain lost); it is not a globally fail-safe propulsion '
                               'configuration: curtain loss still trips the engine and the crown and shield take the transient'),
               configurations=cfg, radiation=rad, technology_requirements=tr, register_revisions=rev,
               geometry=dict(pitch_m=geo['pitch_m'], cant_deg=geo['cant_deg'], max_radius_m=geo['max_radius_m'], overall_length_m=geo['overall_length_m'],
                             engine_frame=geo['local'], plasma_radius_m=geo['plasma_radius_m'], B_T=geo['B_T'], beta=geo['beta']))
    h = hashlib.sha256()
    for p in (TASK/'fda.py', TASK/'phase2/fda2.py', TASK/'phase3/fda3.py', TASK/'phase4/fda4.py', TASK/'phase5/fda5.py', HERE/'fda6.py'):
        h.update(p.read_bytes())
    out['inputs_hash'] = h.hexdigest()[:16]
    OUT.mkdir(exist_ok=True)
    (OUT/'fda6.json').write_text(json.dumps(out, indent=1, default=float))
    pinned = dict(out); pinned['provenance'] = dict(generator='lab/studies/fiji-drive-architecture/phase6/fda6.py', inputs_hash=out['inputs_hash'],
                                                    rule='pinned snapshot: production reads it, never runs the study (AGENTS.md lab rule)')
    PINNED.write_text(json.dumps(pinned, indent=1, default=float, sort_keys=False)+'\n')
    return out


def summary(o):
    L = []
    for n, c in o['configurations'].items():
        sh = c['ship']; v = c['verdicts']
        L.append(f"{n:24s} {c['track']:9s} district {c['district_t']:7,.0f} t  departure {sh['departure_t']:8,.0f} t  dry {sh['dry_t']:7,.0f} t  "
                 f"FORTRESS {sh['fortress_t']:5,.0f} t  a {c['design_accel_g']:.2f} g  thrust {sh['thrust_MN']:6.1f} MN  v4 {v['four_burn_v_c']:.4f} c  "
                 f"closes {v['closes_reference']}  allowance {v['allowance_t'] if v['allowance_t'] is None else round(v['allowance_t'])}  HOT {sh['hot_T_needed_K']:,.0f} K")
        for p in c['missions']['profiles']:
            L.append(f"    {p['profile'][:70]:70s} reserve {p['reserve_t']:6.0f} t  v {', '.join(f'{x:.4f}' for x in p['v_c'])}  ok {p['reaches_reference']}")
        r = c['missions']['reduced_engine']
        L.append(f"    needed to close: ve {c['needed']['ve_Mm_s']:.2f} Mm/s or FORTRESS {c['needed']['fortress_at_wsi_t']} t at WSI-1.1")
        L.append(f"    reduced engine: 4 engines {r['four_engines']['total_days']:.0f} d of burns, diagonal pair {r['diagonal_pair']['total_days']:.0f} d")
        e = c['operations']['energy']
        L.append(f"    dump: drawn ring rise {e['dump']['drawn_ring_temperature_rise_K']:,.0f} K; charge {e['charge_h_each']:.1f} h each")
    r = o['radiation']
    L.append(f"radiation: {r['intercepted_TW']:.2f} TW, {r['replenishment_kg_s']:.3f} kg/s -> {r['energy_per_kg_J']:.3e} J/kg = ({r['equivalent_velocity_Mm_s']:.2f} Mm/s)^2/2;"
             f" residence {r['residence_h']:.0f} h; energy turnover {r['energy_turnover_s_at_1eV']:.3f} s; share of exhaust flow {r['curtain_share_of_exhaust_flow']:.2f}")
    return '\n'.join(L)


if __name__ == '__main__':
    o = run()
    txt = summary(o)
    (OUT/'summary.txt').write_text(txt+'\n')
    print(txt)
