"""WSI-1.0 production hardening (owner brief 2026-12-03): writes the hardening results into data/architecture/wsi_1_0.json.
Each step is idempotent (it records itself under provenance.hardening and recomputes from the pre-hardening values kept there).

    python3 work/wayfarer-systems-integration/wsi/harden.py p21        # aft HOT sheet S0 (needs p21_aft_section.py first)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CF = ROOT/'data/architecture/wsi_1_0.json'
RES = ROOT/'work/wayfarer-systems-integration/results/hardening'


def load():
    return json.loads(CF.read_text())


def save(C):
    CF.write_text(json.dumps(C, indent=1))


def base(C, key, value):
    """The pre-hardening value of a field, kept once under provenance.hardening.base."""
    B = C['provenance'].setdefault('hardening', {}).setdefault('base', {})
    return B.setdefault(key, value)


def p21(C):
    R = json.loads((RES/'p21_aft_section.json').read_text())
    rad = C['radiators']; lay = rad['layout']; hr = rad['hot_reserve']; tl = C['thermal_ledger']
    b = base(C, 'radiators.hot_reserve', {k: hr[k] for k in ('nominal_after_W', 'reactive_after_W', 'items', 'note')})
    lay['manifold_x'] = [R['first_manifold_x'], lay['manifold_x'][1]]
    lay['manifolds_per_blade'] = R['manifolds_per_blade_total']
    lay.pop('inactive_hot_x', None)
    rad['h6a']['aft_section'] = dict(
        id='S0', status=R['status'], x=R['aft_sheet_x'], stations=R['stations'], s1_shift_m=R['s1_shift_m'], expansion=R['expansion'],
        hydraulics=R['hydraulics'], capacity_W=R['capacity_W'], reserve_credit_W=R['reserve_credit_W'], mass_t=R['mass_total_t'],
        per_blade=R['per_blade'], open=R['open'], source='work/wayfarer-systems-integration/wsi/p21_aft_section.py')
    item = ['Aft HOT sheet connected as H6a section S0 (WSI-P21; capacity / 1.2, conditional on WSI-P21b)', R['reserve_credit_W']]
    hr['items'] = b['items']+[item]
    hr['nominal_after_W'] = b['nominal_after_W']+R['reserve_credit_W']; hr['reactive_after_W'] = b['reactive_after_W']+R['reserve_credit_W']
    hr['without_aft_section'] = dict(nominal_W=b['nominal_after_W'], reactive_W=b['reactive_after_W'],
                                     note='owner Q1 2026-12-03 provisional working result (aft sheet unfed, not credited)')
    hr['note'] = ('the L2/WARM expansion joint (0.5 m, non-emitting) is taken from the HOT front; the H6a column shades the active root. '
                  'Hardening 2026-12-03 (WSI-P21): the aft sheet from the blade aft edge to -111.6 is fed as section S0 from the aft manifold '
                  'and credited at the ISSA 20 % margin; the credit is conditional on its view to the drive bay (WSI-P21b). Without S0 the '
                  'reactive reserve is the owner-approved 76.34 MW.')
    tl['hot_reserve_nominal_W'] = hr['nominal_after_W']; tl['hot_reserve_reactive_W'] = hr['reactive_after_W']; tl['hot_reserve_items'] = hr['items']
    for e in C['equipment']:
        if e['id'].startswith('RAD-HOT-MAN-'):
            e['mass_t'] = base(C, f"equipment.{e['id']}.mass_t", e['mass_t'])      # mass changes go through the 'mass' step
            e['envelope']['x'] = [R['aft_sheet_x'][0], e['envelope']['x'][1]]
            e['envelope']['count'] = R['manifolds_per_blade_total']
    q = C['owner_decisions']['Q1_hot_reserve']
    q['hardening_P21'] = dict(reactive_with_S0_W=hr['reactive_after_W'], reactive_without_S0_W=b['reactive_after_W'],
                              rule='credited only with the S0 connection modelled (valves, bellows, branches, manifolds); conditional on WSI-P21b')
    C['provenance']['hardening'].setdefault('steps', {})['p21'] = 'aft HOT sheet S0 connected and credited'


# first-order linear densities of the hub services (kg/m, PROTOTYPE): cable or duct contents plus tray, supports and insulation
HUB_KG_M = {'Tray_T077': 32.0, 'Tray_T197': 32.0, 'Tray_T317': 28.0, 'Tray_T343': 12.0, 'Tray_T103': 18.0, 'Tray_T223': 18.0,
            'Riser_R': 35.0, 'Riser_F': 8.0, 'Riser_W': 30.0, 'Bundle': 45.0, 'Jog': 30.0, 'Rail': 20.0}
SHELTER_BULKHEAD_T = 6.4     # SH-03 shear path: the storm-shelter end bulkheads reinforced to carry the deck-15 inner load into the spine
FACTOR_NOTE = 'coupled departure = dry change x (1 + propellant + tankage) from mass_model.coupled_mission (rocket equation, 4 burns)'


def mass(C):
    """Hardening mass step: every added part as a ledger row, propagated through the coupled mission; nothing removed is credited."""
    sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src')]
    import spec, architecture, mass_model
    s = spec.load()[0]
    D = json.loads((RES/'mass_inputs.json').read_text())
    _, rep = architecture.hardened_members(s)
    P21 = json.loads((RES/'p21_aft_section.json').read_text()); P18 = json.loads((RES/'p18_p19.json').read_text())
    hub = 0.0
    for n, v in D['hub_services'].items():
        L = max(v['hi'][i]-v['lo'][i] for i in range(3)); k = next((kg for key, kg in HUB_KG_M.items() if key in n), None)
        hub += 150.0 if 'Manifold' in n else (k or 20.0)*L
    L = C['ledger']; b = base(C, 'ledger', {k: L[k] for k in ('departure_t', 'dry_t', 'end_of_mission_t', 'propellant_loaded_t', 'propellant_usable_t',
                                                         'tankage_t', 'acceleration_g', 'burns', 'rows_total_t', 'ledger_total_t')})
    rows = [
        ('PSA R1 robust target (P4_WSI10_robust 1,412.1 t vs FE 1,337.6 t)', 1412.1-1337.6, 'STRUCTURE', 'PSA Phase IV c089494'),
        ('PSA R3 explicit fittings (lower bound of +110-147 t)', 110.0, 'STRUCTURE', 'PSA Phase IV c089494'),
        ('Hardening members SH-01..08 (frames, rings, portal cages)', sum(v['added_kg'] for v in rep.values())/1e3, 'STRUCTURE',
         'structure_hardening.toml; removed lengths not credited'),
        ('Storm-shelter end bulkheads, deck-15 shear path (SH-03)', SHELTER_BULKHEAD_T, 'STRUCTURE', 'WSI hardening first-order'),
        ('Casing penetration sleeves (WSI-P23)', sum(v['kg'] for v in D['sleeves'].values())/1e3, 'STRUCTURE', 'casing_penetrations.toml'),
        ('Hub services: risers, manifolds, trays, ECLSS bundles (WSI-P25)', hub/1e3, 'SERVICES', 'hub_services.toml, first-order kg/m'),
        ('H6a section S0 on the aft HOT sheet (WSI-P21)', P21['mass_total_t'], 'THERMAL', 'p21_aft_section.py'),
        ('Skirt struts re-sized to r 0.135 m (WSI-P18)', (P18['skirts']['selected']['mass_kg']-P18['skirts']['base']['mass_kg'])/1e3, 'TANKAGE',
         'p18_p19.py'),
    ]
    d_dry = sum(r[1] for r in rows)
    a = mass_model.coupled_mission(s, 0.0); z = mass_model.coupled_mission(s, 100e3)
    f_dep = (z['departure_mass_kg']-a['departure_mass_kg'])/100e3; f_prop = (z['propellant_kg']-a['propellant_kg'])/100e3
    f_tank = (z['added_tank_kg']-a['added_tank_kg'])/100e3
    dep = b['departure_t']+f_dep*d_dry; prop = b['propellant_loaded_t']+f_prop*d_dry; dry = dep-prop
    thrust = C['owner_decisions']['Q2_propulsion']['thrust_N']
    g0 = 9.80665; ratio = b['departure_t']/b['end_of_mission_t']; end = dep/ratio
    L['hardening_rows'] = [dict(item=r[0], t=round(r[1], 3), cat=r[2], source=r[3]) for r in rows]
    L['hardening_mass'] = dict(dry_change_t=d_dry, factor_departure=f_dep, factor_propellant=f_prop, factor_tankage=f_tank, note=FACTOR_NOTE,
                               before=b, departure_t=dep, dry_t=dry, propellant_loaded_t=prop, end_of_mission_t=end,
                               acceleration_g=dict(departure=thrust/(dep*1e3*g0), end=thrust/(end*1e3*g0)), thrust_N=thrust,
                               status='first-order coupled update (WSI hardening 2026-12-03); PSA R4 and SC-06R bypass mass OPEN, not included')
    # the hardened ledger is the authoritative one (brief section 17): rows added, propellant and tankage re-solved, burns recomputed
    keep = [r for r in L['rows'] if r.get('owner') != 'WSI hardening 2026-12-03']
    add = [dict(item=f'HARDENING: {r[0]}', t=r[1], owner='WSI hardening 2026-12-03', cat=r[2], source=r[3]) for r in rows]
    add += [dict(item='HARDENING: propellant re-solved for the added dry mass', t=f_prop*d_dry, owner='WSI hardening 2026-12-03', cat='PROPELLANT',
                 source=FACTOR_NOTE),
            dict(item='HARDENING: tankage re-solved for the added propellant', t=f_tank*d_dry, owner='WSI hardening 2026-12-03', cat='TANKAGE',
                 source=FACTOR_NOTE)]
    L['rows'] = keep+add; L['rows_total_t'] = L['ledger_total_t'] = sum(r['t'] for r in L['rows'])
    L['departure_t'] = b['departure_t']+sum(r['t'] for r in add)
    R = (b['departure_t']/b['end_of_mission_t'])**0.25
    L['end_of_mission_t'] = L['departure_t']/R**4; L['tankage_t'] = b['tankage_t']+f_tank*d_dry
    L['propellant_loaded_t'] = b['propellant_loaded_t']+f_prop*d_dry
    L['propellant_usable_t'] = b['propellant_usable_t']*L['propellant_loaded_t']/b['propellant_loaded_t']
    L['dry_t'] = L['departure_t']-L['propellant_loaded_t']
    ms = [L['departure_t']/R**i for i in range(5)]
    L['burns'] = [dict(bb, m_start_t=ms[i], m_end_t=ms[i+1], a_start_g=thrust/(ms[i]*1e3*g0), a_end_g=thrust/(ms[i+1]*1e3*g0),
                       days=bb['days']*ms[i]/b['burns'][i]['m_start_t']) for i, bb in enumerate(b['burns'])]
    L['acceleration_g'] = dict(departure=thrust/(L['departure_t']*1e3*g0), end=thrust/(L['end_of_mission_t']*1e3*g0))
    L['check'] = f"ledger total {L['ledger_total_t']:,.1f} t vs coupled departure {L['departure_t']:,.1f} t (hardened)"
    C['provenance']['hardening'].setdefault('steps', {})['mass'] = f'hardening rows +{d_dry:.1f} t dry, departure {dep:,.0f} t'
    print(json.dumps(L['hardening_mass'], indent=1, default=float)[:1500])


def ledgers(C):
    """Thermal and electrical consequences of the hardening (brief section 17): the re-sized skirts conduct more heat into the cryogenic
    store; the hub-service re-route and the inter-ring switchboard move equipment and cables but change no electrical load."""
    sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src')]
    import copy, spec, fuel_loads
    s = spec.load()[0]; h1 = fuel_loads.heat(s); t = copy.deepcopy(s)
    t['fuel_storage']['farm']['skirt']['radius_m'] = json.loads((RES/'p18_p19.json').read_text())['skirts']['base']['radius_m']; h0 = fuel_loads.heat(t)
    sp = [k for k in h1 if isinstance(h1[k], dict) and 'skirt_W' in h1[k]]
    d_sk = sum(h1[k]['skirt_W']-h0[k]['skirt_W'] for k in sp); tot0 = sum(h0[k]['total_W'] for k in sp)
    tl = C['thermal_ledger']; b = base(C, 'thermal_ledger.cryo', dict(cryo_input_W=tl['cryo_input_W'], cryo_reject_W=tl['cryo_reject_W']))
    f = 1+d_sk/tot0
    tl['cryo_input_W'] = b['cryo_input_W']*f; tl['cryo_reject_W'] = b['cryo_reject_W']*f
    tl['hardening'] = dict(skirt_conduction_W=dict(before=sum(h0[k]['skirt_W'] for k in sp), after=sum(h1[k]['skirt_W'] for k in sp)),
                           store_heat_W=dict(before=tot0, after=tot0+d_sk), cryo_input_W=dict(before=b['cryo_input_W'], after=tl['cryo_input_W']),
                           cryo_reject_W=dict(before=b['cryo_reject_W'], after=tl['cryo_reject_W']),
                           note='WSI-P18 skirts r 0.11 -> 0.135 m: conduction scales with the section; cryocooler input and LOW rejection scale with '
                                'the store heat (first order). Inside the LOW section margin.')
    C['ledger']['electrical_hardening'] = dict(load_change_W=0.0, note='WSI-P24/P25 relocations (RL-04..12) and the hub services re-route '
        'HVDC buses 1-3, data A/B and the refuge bus through risers, a manifold and spine trays, and move the hub breakers and load centres '
        'into the inter-ring switchboard (x 73.5-75.5); routes lengthen by about 20 m per bus (copper mass in the hub-services row), loads unchanged.')
    C['provenance']['hardening'].setdefault('steps', {})['ledgers'] = f'skirt conduction +{d_sk:.2f} W, cryo input x{f:.5f}; electrical loads unchanged'


if __name__ == '__main__':
    C = load()
    for step in sys.argv[1:]:
        globals()[step](C)
    save(C)
    print('WSI hardening applied:', sys.argv[1:])
