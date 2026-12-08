"""Distributed Fiji Crown (FDA Phase VI, owner brief 2026-12-05 15:36Z). Pure, standard library only.

Four self-contained Fiji engines at the four production Vertex positions of WF_PROPULSION_CLUSTER, one shared hub, no plasma manifold.
The engine is the production Vertex generator (vertex_engine.parts) run on the [fiji_crown.engine] geometry overrides (engine_spec), minus
the pulse-only parts, plus the Fiji machinery: fusion-region lattice, hoop bands, seed rings (the former closure coils), local shadow crown
with rim radiators and fins, reaction-mass injector ring, field-dump ring and local fuel gating. The plasma column and the FT-13 curtain
are visual-effect objects (effects), never machinery; field displays stay hidden debug layers.

Masses never come from this geometry: data/architecture/fiji_crown.json (written by lab/studies/fiji-drive-architecture/phase6/fda6.py)
holds the three configurations and their component ledgers; configuration() reads the selected one.

`python3 src/wayfarer/fiji_crown.py` prints the fit screen (envelope, removal passage, part counts, configurations).
"""
import copy
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vertex_engine as ve

ROOT = Path(__file__).resolve().parents[2]
DFC = 'DISTRIBUTED_FIJI_CROWN'
ASSET = 'WF_FIJI_ENGINE'
# fda Phase V engine order is by azimuth; the production names follow the owner nozzle map (vertex_cluster.AZIMUTH)
PAIR = {1: 'N1N4', 4: 'N1N4', 2: 'N2N3', 3: 'N2N3'}
RENAMED = {'VTX_Target_Transfer': 'DFC_Fuel_Transfer', 'VTX_C1_': 'DFC_S1_', 'VTX_C2_': 'DFC_S2_', 'VTX_Pulse_Pod_': 'DFC_Seed_Power_',
           'VTX_Target_Magazine': 'DFC_Fuel_Buffer', 'VTX_Cartridge_Shell': 'DFC_Core_Cartridge_Shell', 'VTX_Shadow_Shield': 'DFC_Forward_Shield',
           'VTX_Shield_Burn_Face': 'DFC_Shield_Plasma_Face'}
NOTES = {'DFC_S1_': 'Seed ring S1 (was closure coil C1): lattice forward end field and start-up seed',
         'DFC_S2_': 'Seed ring S2 (was closure coil C2): lattice aft end, field into the nozzle throat',
         'DFC_Seed_Power_': 'Seed-field power conditioning pod (was a pulsed-power pod)',
         'DFC_Fuel_Buffer': 'D-He3 gas buffer and isotope metering (was the target magazine)',
         'DFC_Fuel_Transfer': 'D-He3 gas line from the panel to the fuel buffer (was the target transfer)',
         'DFC_Core_Cartridge_Shell': 'Core cartridge shell: fuel feed, reaction-mass plenum, field control, ignition support',
         'DFC_Forward_Shield': 'Forward shadow shield (R3, 9 m): crew-grade LiH/W core and heat-grade ring (covers the ship cone and the HOT blade roots)',
         'DFC_Shield_Plasma_Face': 'Plasma-facing W/B4C face of the forward shield (renewable tiles)'}


# Explore Ship engine drawer text for the Fiji engine (merged over the Vertex anatomy; vertex_inspect.categories). Track F wording.
ANATOMY = {
    'STRUCTURE': dict(title='Primary structure and mounting', purpose='Carries thrust and field loads from the nozzle loops, crown and seed rings to the cradle.',
                      how='Loops sit in seats on four cage hoops; eight longerons pass outside the 9 m forward shield to the thrust collar; four trunnions pin the collar to the cradle; FORTRESS pickup pads on the cradle take the load into the thrust ring.',
                      physics='Load paths follow the coil and crown forces; members are drawn, not sized (Track R item: flexible-body model with four thrust sources).',
                      speculative='4.8 GPa class structure in the fictional configurations (FT-14B in structure).', open='Member sizes, the pair-trip transient and fatigue.'),
    'FUSION_REACTION': dict(title='Fusion region', purpose='A steady D-He3 fusion column in each engine, confined by its own Fiji lattice: no plasma travels between components.',
                            how='The column (1.4 m radius, beta 0.9, 132 T) sits between the seed rings inside the lattice; the FT-13 hydrogen curtain wraps it; the exhaust leaves aft through the crown bore into the nozzle.',
                            physics='Steady high-beta confinement with a field-shaping lattice (Fiji canon, distributed).',
                            speculative='Local high-beta confinement (FT-P3-04) and the FT-13 curtain (FT-P3-03); the radiation gap is 1,843x.', open='Confinement of a dense hydrogen layer beyond magnetic pressure; energy transfer into the exhaust.'),
    'FUEL': dict(title='Fuel and reaction mass', purpose='D-He3 gas fuel, curtain hydrogen and surge hydrogen for each engine.',
                 how='Fuel enters at the service panel to the fuel buffer and the local gating block; hydrogen feeds the curtain rings and the injector ring at the throat (FD-S1 surge mixing).',
                 physics='Gas fuel metering; hydrogen loaded into the jet trades exhaust velocity for thrust at constant power.',
                 speculative='Surge mixing efficiency 0.92 (FT-P3-05).', open='Injector and curtain feed design.'),
    'MAGNETIC_COILS': dict(title='Fiji lattice, hoop bands and seed rings', purpose='Shape and hold the field round the fusion column.',
                           how='Twenty-four lattice vanes held by three hoop bands, closed by an end plug forward and an open aft ring; seed rings S1 and S2 (the former closure coils) seed the field at start-up and close it at the lattice ends.',
                           physics='Fiji lattice field shaping (canon); hoop bands as the field cage.', speculative='Field cage at 24 MJ/kg working (FT-P3-02, FT-14B x4).', open='Lattice survival under the shadowed flux (FT-12).'),
    'MAGNETIC_NOZZLE': dict(title='Magnetic nozzle', purpose='Turns each engine\'s exhaust into a directed jet.', how='Four superconducting loops L1-L4 aft of the local shadow crown; L4 collimates the plume.',
                            physics='Magnetic-nozzle momentum transfer.', speculative='Detachment at the canon exhaust velocity; cruise ve 23.6 Mm/s needs FT-P3-06.', open='Nozzle efficiency and detachment.'),
    'SHIELDING': dict(title='Forward shield and local shadow crown', purpose='Keeps radiation off the crew, the ship and the blades; puts the nozzle loops in a shadow.',
                      how='A 9 m forward shield (crew-grade core, heat-grade ring, R3) ahead of the fusion region; a local shadow crown with a W/B4C plasma face aft of it.',
                      physics='Shadow-shield geometry; R3 keeps the blade irradiation within target even with the curtain lost.',
                      speculative='The curtain carries most of the interception (FT-P3-03); R3 is not globally fail-safe.', open='Transient rating of crown and shield on curtain loss.'),
    'HOT_THERMAL': dict(title='Hot thermal circuit and rim radiators', purpose='Removes the machinery heat: lithium loops to the ship HOT blades, 3,000 K rims on crown and shield.',
                        how='Lithium runs along the cage to the panel and the hub headers; segmented rim fins on the crown and shield radiate directly.',
                        physics='Liquid-metal cooling; refractory radiators.', speculative='HOT temperature above FT-15 (2,400 K) at 0.5 g sustained.', open='Rim tile life and the HOT temperature revision.'),
    'ELECTRICAL': dict(title='Seed field and protection', purpose='Charges each engine\'s seed field from its hub bank and protects it locally.',
                       how='Seed-power pods on the cartridge; a segmented quench-dump ring behind S1; the field ramps back into the hub bank on a controlled shutdown.',
                       physics='0.67 TJ field per engine: a full fast dump into the drawn ring would overheat it (FT-P6-D recovery).', speculative='Field energy recovery at the engine (FT-P6-D).', open='Quench propagation in a lattice segment.'),
}


def config(s):
    return s['fiji_crown']


def active(s):
    return s.get('propulsion_representation', {}).get('active') == DFC


_SPEC = {}


def engine_spec(s):
    """A copy of the parameters whose vertex_engine section is the Fiji engine: the Vertex geometry with the [fiji_crown.engine] overrides and
    the Fiji identity. vertex_engine.stations/parts/interfaces/envelope on it give the Fiji engine; the Vertex engine itself is untouched."""
    key = id(s)
    hit = _SPEC.get(key)
    if hit and hit[0] is s:
        return hit[1]
    f = config(s); e = copy.deepcopy(s['vertex_engine']); g = e['geometry']; o = f['engine']
    for k in ('shield_thickness_m', 'shield_forward_radius_m', 'shield_aft_radius_m', 'standoff_m', 'cage_shield_rim_radius_m'):
        g[k] = o[k]
    g['closure_coils'] = [dict(c) for c in o['closure_coils']]
    g['loops'] = [dict(l, dx_from_burn_m=dx) for l, dx in zip(g['loops'], o['loop_dx_from_burn_m'])]
    g['driver_ports'] = 0
    g['max_radius_m'] = f['core']['envelope_radius_m']
    e.update(id=f['id'], version=f['version'], name=f['name'], asset=f['asset'], status=f['status'], derived_from=f"{s['vertex_engine']['id']} {s['vertex_engine']['version']}")
    out = dict(s); out['vertex_engine'] = e
    _SPEC[key] = (s, out)
    return out


def stations(s):
    """Fiji stations (engine frame) on top of the Vertex stations of engine_spec."""
    es = engine_spec(s); st = ve.stations(es); c = config(s)['core']
    pa, pf = c['plasma_x_m']; cr_a, cr_f = c['crown_x_m']
    return dict(st, plasma_aft=pa, plasma_fwd=pf, plasma_centre=0.5*(pa+pf), crown_aft=cr_a, crown_fwd=cr_f)


def _p(name, category, shape, material, note, **geo):
    return ve.part(name, category, shape, material, evidence='ENGINEERING_PROTOTYPE', note=note, **geo)


def parts(s):
    """Every drawn machinery part of one Fiji engine (engine frame). No plasma, curtain or field part: those are effects."""
    es = engine_spec(s); c = config(s)['core']; st = stations(s)
    out = []
    for p in ve.parts(es):
        if p['name'].startswith(tuple(c['removed'])):
            continue
        p = dict(p)
        for a, b in RENAMED.items():
            if p['name'].startswith(a):
                p['name'] = b+p['name'][len(a):]
                for k, v in NOTES.items():
                    if p['name'].startswith(k):
                        p['note'] = v
        out.append(p)
    R = c['radii']; pa, pf = c['plasma_x_m']; Lp = pf-pa; cr_a, cr_f = c['crown_x_m']; Rc = c['crown_radius_m']; rin = c['crown_inner_radius_m']
    g = es['vertex_engine']['geometry']; Rs = g['shield_aft_radius_m']; sh_a = st['shield_aft']
    add = out.append
    nv = c['lattice_vanes']
    for k in range(nv):
        az = (k+0.5)*360/nv
        add(_p(f'DFC_Lattice_Vane_{k+1:02}', 'MAGNETIC_COILS', 'box', 'lattice', 'Fiji lattice vane (field-shaping lattice, FT-12 shadowed)',
               center=ve.pol(0.5*(pa+pf), 0.5*(R['lattice'][0]+R['lattice'][1]), az), size=(Lp+1.2, R['lattice'][1]-R['lattice'][0], 0.16), az=az, family='DFC_Lattice_Vanes'))
    for k in range(c['lattice_root_longerons']):
        az = k*360/c['lattice_root_longerons']
        add(_p(f'DFC_Lattice_Root_Longeron_{k+1}', 'STRUCTURE', 'tube', 'structure', 'Lattice root longeron (lattice to seed rings and shield)',
               points=[ve.pol(pa-0.9, R['root']+0.15, az), ve.pol(pf+0.9, R['root']+0.15, az)], radius=0.14, n=8))
    for i, xb in enumerate(c['bands_x_m']):
        add(_p(f'DFC_Hoop_Band_{i+1}', 'MAGNETIC_COILS', 'revolve', 'hoop', 'Hoop band: the field cage that holds the lattice (FT-14B)',
               profile=[(xb-0.35, R['band'][0]), (xb-0.35, R['band'][1]), (xb+0.35, R['band'][1]), (xb+0.35, R['band'][0])], closed=True, n=48, family='DFC_Hoop_Bands'))
    add(_p('DFC_Lattice_End_Plug', 'MAGNETIC_COILS', 'revolve', 'lattice', 'Lattice forward end plug (closes the field ahead of the fusion region)',
           profile=[(pf+0.45, 0.0), (pf+0.45, R['root']), (pf+0.95, R['root']), (pf+0.95, 0.0)], closed=True, n=40, family='DFC_Lattice_Ends'))
    add(_p('DFC_Lattice_Aft_Ring', 'MAGNETIC_COILS', 'revolve', 'lattice', 'Lattice aft ring (open: the exhaust leaves along the field)',
           profile=[(pa-0.95, R['tip']), (pa-0.95, R['root']), (pa-0.45, R['root']), (pa-0.45, R['tip'])], closed=True, n=40, family='DFC_Lattice_Ends'))
    add(_p('DFC_Shadow_Crown', 'SHIELDING', 'revolve', 'shield', 'Local shadow crown: heat-grade frame that puts the nozzle loops in its umbra; '
           'the exhaust leaves through its bore', profile=[(cr_a, rin), (cr_a, Rc), (cr_f, Rc), (cr_f, rin)], closed=True, n=48))
    add(_p('DFC_Crown_Plasma_Face', 'SHIELDING', 'revolve', 'armour', 'Crown plasma face (W/B4C tiles)',
           profile=[(cr_f+0.02, rin+0.05), (cr_f+0.02, Rc-0.05), (cr_f-0.10, Rc-0.15), (cr_f-0.10, rin+0.05)], closed=True, n=48))
    add(_p('DFC_Crown_Rim_Radiator', 'HOT_THERMAL', 'revolve', 'rim', 'Crown rim radiator, 3,000 K',
           profile=[(cr_a-0.1, Rc), (cr_a-0.1, Rc+0.7), (cr_f+0.1, Rc+0.7), (cr_f+0.1, Rc)], closed=True, n=48))
    add(_p('DFC_Shield_Rim_Radiator', 'HOT_THERMAL', 'revolve', 'rim', 'Shield rim radiator, 3,000 K',
           profile=[(sh_a, Rs-0.05), (sh_a, Rs+0.3), (sh_a+1.2, Rs+0.3), (sh_a+1.2, Rs-0.05)], closed=True, n=48))
    for k in range(c['crown_struts']):
        az = 22.5+k*360/c['crown_struts']
        add(_p(f'DFC_Crown_Strut_{k+1}', 'STRUCTURE', 'tube', 'structure', 'Crown strut to the cage longeron',
               points=[ve.pol(0.5*(cr_a+cr_f), Rc+0.6, az), ve.pol(0.5*(cr_a+cr_f)+1.2, Rc+1.15, az)], radius=0.16, n=8))
    add(_p('DFC_Injector_Ring', 'FUEL', 'torus', 'fuel', 'Reaction-mass injector ring at the throat (FD-S1: hydrogen into the exhaust; FT-P3-05)',
           x=cr_a-0.35, R=rin+0.55, a=0.24, nu=48, nv=8))
    for k in range(c['injector_nozzles']):
        az = k*360/c['injector_nozzles']
        add(_p(f'DFC_Injector_Nozzle_{k+1:02}', 'FUEL', 'tube', 'fuel', 'Hydrogen injector', points=[ve.pol(cr_a-0.35, rin+0.55, az),
               ve.pol(cr_a-0.9, rin+0.15, az)], radius=0.08, n=6))
        add(_p(f'DFC_Injector_Feed_{k+1:02}', 'FUEL', 'tube', 'fuel', 'Injector feed from the crown',
               points=[ve.pol(cr_a-0.35, rin+0.79, az), ve.pol(cr_a, rin+1.2, az)], radius=0.06, n=6))
    # FT-13 curtain hardware (the curtain layer itself is an effect): two feed rings, four axial feeds between the lattice tips, the tap
    r1 = c['plasma_radius_m']+0.04+c['curtain_thickness_m']
    for i, xr in enumerate((pf+0.28, pa-0.32)):
        add(_p(f'DFC_Curtain_Ring_{i+1}', 'FUEL', 'torus', 'fuel', 'Curtain feed ring (hydrogen into the FT-13 layer, ~0.13 kg/s per engine)',
               x=xr, R=r1-0.05, a=0.09, nu=40, nv=6))
    rf = 0.5*(R['tip']+R['lattice'][0])
    for k in range(4):
        az = 22.5+k*90.0
        add(_p(f'DFC_Curtain_Feed_{k+1}', 'FUEL', 'tube', 'fuel', 'Curtain feed line between the lattice tips (from the cartridge plenum)',
               points=[ve.pol(sh_a-0.1, 3.0, az), ve.pol(pf+0.6, rf, az), ve.pol(pa-0.4, rf, az)], radius=0.06, n=6))
    add(_p('DFC_Curtain_Tap', 'FUEL', 'tube', 'fuel', 'Curtain tap from the injector ring',
           points=[ve.pol(cr_a-0.35, rin+0.79, 202.5), ve.pol(cr_f+0.4, rin+1.6, 202.5), ve.pol(pa-0.4, rf, 202.5)], radius=0.06, n=6))
    for k in range(c['crown_rim_fins']):
        az = (k+0.5)*360/c['crown_rim_fins']
        add(_p(f'DFC_Crown_Rim_Fin_{k+1:02}', 'HOT_THERMAL', 'box', 'rim', 'Crown rim fin segment, 3,000 K (replaceable)',
               center=ve.pol(0.5*(cr_a+cr_f), Rc+1.05, az), size=(cr_f-cr_a+0.1, 0.7, 0.07), az=az))
    fl = max(0.1, min(0.7, c['envelope_radius_m']-(Rs+0.3)))
    for k in range(c['shield_rim_fins']):
        az = (k+0.5)*360/c['shield_rim_fins']
        add(_p(f'DFC_Shield_Rim_Fin_{k+1:02}', 'HOT_THERMAL', 'box', 'rim', 'Shield rim fin segment, 3,000 K (replaceable)',
               center=ve.pol(sh_a+0.6, Rs+0.3+fl/2, az), size=(1.1, fl, 0.07), az=az))
    d = c['dump_ring']; xs = st['coils'][0]['x']; xd = xs+d['dx_from_seed_m']
    add(_p('DFC_Field_Dump_Ring', 'ELECTRICAL', 'torus', 'power', 'Segmented quench-dump resistor ring: protects one lattice segment at a time; the '
           'whole field ramps back into the hub bank (FT-P6-D: a full fast dump would overheat it)', x=xd, R=d['R_m'], a=d['minor_m'], nu=48, nv=8))
    for k in range(d['leads']):
        az = k*360/d['leads']
        add(_p(f'DFC_Field_Dump_Lead_{k+1}', 'ELECTRICAL', 'tube', 'power', 'Dump lead (seed ring to resistor segment)',
               points=[ve.pol(xs, 4.25, az), ve.pol(xd, d['R_m'], az)], radius=0.07, n=6))
    add(_p('DFC_Fuel_Gating_Block', 'FUEL', 'box', 'service', 'Local fuel-gating block on the D-He3 line: closes on the engine\'s own trip logic '
           '(independent absolute protection reference), burn-down 0.10 s', center=ve.pol(st['collar_aft']+0.6, 3.9, 180.0), size=(1.0, 0.8, 1.2), az=180.0))
    return out


def effects(s):
    """The shared effect definition of the Fiji engine (engine frame): the plasma column and the FT-13 curtain replace the Vertex burn core
    and plasma shell; no driver beams; hot armour, hot shield face and ready markers as the Vertex engine. Display only."""
    es = engine_spec(s); c = config(s)['core']; st = stations(s); pa, pf = c['plasma_x_m']; a = c['plasma_radius_m']
    r0, r1 = a+0.04, a+0.04+c['curtain_thickness_m']
    out = []
    for e in ve.effects(es):
        n = e['name']
        if n == 'FX_DRIVER_BEAMS':
            continue
        if n == 'FX_BURN_CORE':
            e = dict(name='FX_BURN_CORE', layer='plasma', channel='burn', shape='revolve', profile=[(pa, 0.0), (pa, a), (pf, a), (pf, 0.0)], closed=True,
                     n=40, color=ve.EFFECT_COLORS['burn'], strength=12.0, note='D-He3 fusion region (beta 0.9, 132 T): plasma emission display, one per engine')
        elif n == 'FX_PLASMA_SHELL':
            e = dict(name='FX_CURTAIN', layer='plasma', channel='burn', shape='revolve', profile=[(pa-0.2, r0), (pa-0.2, r1), (pf+0.2, r1), (pf+0.2, r0)],
                     closed=True, n=48, color=ve.EFFECT_COLORS['curtain'], strength=1.2, alpha=0.22,
                     note='FT-13 hydrogen curtain (FT-P3-03 premise, SPECULATIVE): display of the layer between the fusion region and the lattice tips')
        elif n == 'FX_IGNITION_FLASH':
            e = dict(e, center=(st['plasma_centre'], 0, 0))
        out.append(e)
    return out


def interfaces(s):
    """Engine-frame interfaces: the Vertex mounts, panel services, thrust and removal, with the burn point on the fusion-region centre."""
    es = engine_spec(s); st = stations(s)
    out = []
    for i in ve.interfaces(es):
        i = dict(i)
        if i['name'] == 'IF_VTX_BURN_POINT':
            i.update(name='IF_DFC_FUSION_REGION', at=(st['plasma_centre'], 0, 0), kind='reaction', note='Fusion-region centre (steady D-He3 column)')
        elif i['name'] == 'IF_VTX_TARGET_FEED':
            i['note'] = 'D-He3 fuel at the quick-disconnect panel (the FPS target-feed slot carries gas fuel in the Fiji engine)'
        out.append(i)
    out.append(dict(name='IF_DFC_CURTAIN_FEED', at=ve.pol(st['shield_aft']-0.1, 3.0, 22.5), kind='service', note='Curtain hydrogen into the cartridge plenum'))
    out.append(dict(name='IF_DFC_FIELD_DUMP', at=ve.pol(st['coils'][0]['x']+config(s)['core']['dump_ring']['dx_from_seed_m'], config(s)['core']['dump_ring']['R_m'], 0.0),
                    kind='service', note='Local field protection: segmented quench dump (FT-P6-D recovery into the hub bank)'))
    return out


def inspection(s):
    """Engineering block and per-part records for the Explore Ship drawer: the Fiji engine is not sized (PROTOTYPE Track F); every record says
    so, and the block names the mass owner instead of a drawn-volume estimate."""
    sm = summary(s)
    eng = dict(version=config(s)['version'], design_case='not analysed', cases=[],
               disclaimer='Distributed Fiji Crown (candidate, Track F): geometry PROTOTYPE, members not sized. Installed masses come from the '
                          f"{sm['selected'].replace('_', ' ').lower()} configuration ledger ({sm['district_t']:,.0f} t district, {sm['engine_t']:,.1f} t per engine), never from the drawn volume.",
               statuses=[dict(id='PROTOTYPE', label='Prototype, not sized', color=[0.62, 0.55, 0.85])], notes={'dfc': 'Track F prototype part; sizing is a Track R item (no stress drawn).'},
               groups={}, load_cases=[], mass=dict(configuration=sm['selected'], engine_t=round(sm['engine_t'], 1), district_t=round(sm['district_t'], 1)),
               record='[status, note key, utilisation NOMINAL, utilisation CONSERVATIVE, member group]')
    return eng, [['PROTOTYPE', 'dfc', None, None, None] for _ in parts(s)]


def envelope(s):
    es = engine_spec(s); vs = [v for p in parts(s) for v in ve.mesh_of(p)[0]]
    return dict(max_radius=max(math.hypot(v[1], v[2]) for v in vs), x0=min(v[0] for v in vs), x1=max(v[0] for v in vs),
                length=max(v[0] for v in vs)-min(v[0] for v in vs), limit=config(s)['core']['envelope_radius_m'])


# ---------- shared hub, pickups and maintenance (ship frame, through vertex_cluster) ----------------------------------------------------

def hub_parts(s):
    """The central service hub machinery (ship frame) between the reaction hub's forward face and the thrust ring: decks, access shaft, manifold
    halves by diagonal pair, isolation blocks, switchgear, charging banks (three per engine), supervisor, thermal headers with a branch and
    bellows per blade, ring rail with stands, slewing boom, spares racks, garage and crawlers, breakaway couplings and rail spurs per engine.
    The six service lines per engine are the cluster distribution (vertex_cluster.distribution): no second trunk is drawn."""
    import vertex_cluster as vc
    h = config(s)['hub']; st = vc.stations(s); x0 = st['hub_fwd']; x1 = vc.ring_nodes(s)[0][0]-0.3; r = h['deck_radius_m']
    hot_x0 = _hot_root_x(s); out = []; P = lambda *a, **k: out.append(_p(*a, **k))
    pls = vc.placements(s)
    P('HUB_Drum', 'STRUCTURE', 'revolve', 'structure', 'Hub drum: carries the machinery decks; thrust passes through the cluster struts',
      profile=[(x0, r), (x1, r)], closed=False, n=48)
    for i, xd in enumerate((x0+0.4, 0.5*(x0+x1), x1-0.4)):
        P(f'HUB_Deck_Frame_{i+1}', 'STRUCTURE', 'torus', 'structure', 'Deck frame', x=xd, R=r, a=0.22, nu=48, nv=6)
        P(f'HUB_Deck_{i+1}', 'STRUCTURE', 'revolve', 'deck', 'Machinery deck (grating)', profile=[(xd-0.06, 1.2), (xd-0.06, r), (xd+0.06, r), (xd+0.06, 1.2)], closed=True, n=48)
    P('HUB_Access_Shaft', 'SERVICE', 'revolve', 'structure', 'Central access shaft (crew and robot passage deck to deck)', profile=[(x0, 1.1), (x1, 1.1)], closed=False, n=24)
    for half, arc in (('N1N4', (-45.0-80.0, -45.0+90.0)), ('N2N3', (135.0-90.0, 135.0+85.0))):
        P(f'HUB_H2_Manifold_{half}', 'FUEL', 'torus', 'fuel', f'Hydrogen manifold half {half} (diagonal pair), normally closed cross-tie',
          x=x0+1.6, R=r+0.55, a=0.32, arc=(arc[0] % 360, arc[0] % 360+(arc[1]-arc[0])), nu=48, nv=8)
    P('HUB_Thermal_Header_Supply', 'HOT_THERMAL', 'torus', 'hot', 'HOT supply header (split per blade)', x=x0+3.2, R=r+0.5, a=0.24, nu=48, nv=8)
    P('HUB_Thermal_Header_Return', 'HOT_THERMAL', 'torus', 'hot', 'HOT return header', x=x0+3.9, R=r+0.5, a=0.24, nu=48, nv=8)
    b = h['bank']
    for pl in pls:
        j = pl['n']; az = pl['azimuth_deg']
        P(f'HUB_Isolation_Block_N{j}', 'SERVICE', 'box', 'service', f'N{j} isolation valve block (hydrogen, curtain hydrogen, fuel, lithium; {PAIR[j]} half)',
          center=ve.pol(x0+2.4, r+0.9, az), size=(1.6, 1.0, 1.6), az=az)
        P(f'HUB_Switchgear_N{j}', 'ELECTRICAL', 'box', 'power', f'N{j} feeder switchgear (two feeders)', center=ve.pol(x0+5.2, r+0.7, az+20), size=(1.8, 0.8, 1.4), az=az+20)
        for k in range(h['charge_banks_per_engine']):
            a_ = az-32+k*5.5
            P(f'HUB_Charge_Bank_N{j}_{k+1}', 'ELECTRICAL', 'tube', 'power', f'N{j} seed-field charging bank ({b["store_TJ"]} TJ per engine, {b["store_TJ"]*1e6/b["charge_MW"]/3600:.1f} h at {b["charge_MW"]:.0f} MW); the field ramps back here on a controlled shutdown',
              points=[ve.pol(x0+1.0, r-0.9, a_), ve.pol(x0+1.0+b['length_m'], r-0.9, a_)], radius=b['radius_m'], n=14)
        P(f'HUB_Trunk_Breakaway_N{j}', 'SERVICE', 'tube', 'service', f'N{j} breakaway coupling on the service lines (engine exchange)',
          points=[ve.pol(x0+0.75, 16.3, az), ve.pol(x0+0.15, 17.9, az)], radius=0.55, n=14)
        P(f'HUB_Rail_Spur_N{j}', 'SERVICE', 'tube', 'rail', f'Rail spur from the hub ring rail to the N{j} collar exchange rails',
          points=[ve.pol(x1-0.8, h['ring_rail_radius_m'], az+9), ve.pol(x1-0.8, 14.0, az+6), ve.pol(x0+0.6, 17.8, az+5)], radius=0.11, n=8)
    P('HUB_Supervisor_Module', 'INSTRUMENTATION', 'box', 'sensor', 'Drive supervisor and master burn clock (each engine keeps its own absolute '
      'protection reference and shuts down without it)', center=ve.pol(x0+6.8, r+0.6, 0.0), size=(1.2, 0.7, 2.2), az=0.0)
    P('HUB_Ring_Rail', 'SERVICE', 'torus', 'rail', 'Hub ring rail (robots and the handling boom go round the hub)', x=x1-0.8, R=h['ring_rail_radius_m'], a=0.11, nu=64, nv=6)
    for k in range(h['ring_rail_stands']):
        az = k*360/h['ring_rail_stands']
        P(f'HUB_Ring_Rail_Stand_{k+1:02}', 'STRUCTURE', 'tube', 'structure', 'Rail stand', points=[ve.pol(x1-0.8, r+0.2, az), ve.pol(x1-0.8, h['ring_rail_radius_m']-0.1, az)],
          radius=0.07, n=6)
    for bi, ph in enumerate(_blade_phases(s)):
        P(f'HUB_Header_Branch_B{bi+1}_Supply', 'HOT_THERMAL', 'tube', 'hot', f'HOT supply branch to blade {bi+1} root',
          points=[ve.pol(x0+3.2, r+0.5, ph-4), ve.pol(x0+3.2, 6.6, ph-4), ve.pol(hot_x0+0.4, 6.9, ph-4)], radius=0.2, n=10)
        P(f'HUB_Header_Branch_B{bi+1}_Return', 'HOT_THERMAL', 'tube', 'hot', f'HOT return branch from blade {bi+1} root',
          points=[ve.pol(x0+3.9, r+0.5, ph+4), ve.pol(x0+3.9, 6.6, ph+4), ve.pol(hot_x0+0.4, 6.9, ph+4)], radius=0.2, n=10)
        P(f'HUB_Header_Expansion_B{bi+1}', 'HOT_THERMAL', 'tube', 'hot', 'Header expansion bellows', points=[ve.pol(hot_x0-1.5, 6.9, ph-4), ve.pol(hot_x0-0.6, 6.9, ph-4)],
          radius=0.3, n=12)
    azb = h['boom_azimuth_deg']
    P('HUB_Boom_Carriage', 'SERVICE', 'box', 'service', 'Handling boom carriage on the ring rail', center=ve.pol(x1-0.8, 7.6, azb), size=(1.4, 0.6, 1.2), az=azb)
    P('HUB_Boom_Mast', 'SERVICE', 'tube', 'rail', 'Slewing boom mast', points=[ve.pol(x1-0.8, 7.8, azb), ve.pol(x1-0.8, 10.6, azb)], radius=0.22, n=10)
    P('HUB_Boom_Jib', 'SERVICE', 'tube', 'rail', 'Boom jib (reaches a collar: seed-ring segments, loop armour shoes, rim fins)',
      points=[ve.pol(x1-0.8, 10.6, azb), ve.pol(x0-3.5, 15.6, 48.0)], radius=0.16, n=10)
    P('HUB_Boom_Hoist', 'SERVICE', 'box', 'service', 'Boom hoist and end effector', center=ve.pol(x0-3.5, 15.2, 48.0), size=(0.8, 0.8, 0.8), az=48.0)
    for k in range(h['spares_racks']):
        P(f'HUB_Spares_Rack_{k+1}', 'SERVICE', 'box', 'service', 'Spares rack: rim fin segments, injector nozzles, armour shoes, valve cartridges',
          center=ve.pol(x0+5.4, r+0.55, 196.0+k*14.0), size=(2.2, 0.6, 1.0), az=196.0+k*14.0)
    azg = h['garage_azimuth_deg']
    P('HUB_Garage_Door', 'SERVICE', 'box', 'service', 'Robot garage door to the MRU rail', center=ve.pol(x1-0.2, 6.2, azg), size=(0.3, 1.0, 2.2), az=azg)
    P('HUB_Garage_Bay', 'SERVICE', 'box', 'service', 'Robot garage bay: two inspection crawlers, one heavy MRU, charging and decontamination',
      center=ve.pol(x1-1.8, 6.0, azg), size=(2.6, 1.3, 3.0), az=azg)
    for k in range(h['crawlers']):
        P(f'HUB_Crawler_{k+1}', 'SERVICE', 'box', 'robot', 'Inspection crawler (parked in the garage bay)', center=ve.pol(x1-1.2-k*1.3, 6.0, azg-6+k*12), size=(0.9, 0.45, 0.6), az=azg-6+k*12)
    return out


def pickup_parts(s):
    """FORTRESS pickup pads on each cradle, outboard of the four trunnion pins (cradle frame: they stay with the cluster, so nothing outside the
    engine's removal passage travels with the engine)."""
    import vertex_cluster as vc
    h = config(s)['hub']['pickup_pad']; k = vc.config(s); out = []
    est = ve.stations(engine_spec(s)); x = 0.5*(est['collar_fwd']+est['collar_aft'])
    for pl in vc.placements(s):
        for i, az in enumerate(s['vertex_engine']['geometry']['trunnion_azimuths_deg'], 1):
            out.append(dict(_p(f'CL_N{pl["n"]}_Pickup_Pad_{i}', 'STRUCTURE', 'box', 'pickup', f'FORTRESS pickup pad on the N{pl["n"]} cradle at trunnion {i}: '
                               f'{h["load_MN_10g"]:.0f} MN at 10 g into the thrust struts and the thrust ring',
                               center=ve.pol(x, k['cradle_radius_m']+k['member_radius_m']+h['size_m'][1]/2, az), size=tuple(h['size_m']), az=az), placement=pl['n']))
    return out


def mru_parts(s, hull_radius):
    """MRU rail extension along the hull at the garage azimuth, from the WSI MRU rail end to the hub ring rail (ship frame). `hull_radius`
    is the hull's outer radius along the run (the generator measures it on the built hull; the pure screen passes the body radius)."""
    import vertex_cluster as vc
    m = config(s)['hub']['mru_extension']; az = m['azimuth_deg']; phi = math.radians(az)
    st = vc.stations(s); x_to = st['hub_fwd']+7.5; x_from = x_to+42.3
    r_run = hull_radius+m['standoff_m']; out = []
    for side in (-1, 1):
        off = (0.0, -math.sin(phi)*side*m['rail_offset_m'], math.cos(phi)*side*m['rail_offset_m'])
        path = [ve.pol(x_from, r_run, az), ve.pol(x_to, r_run, az), ve.pol(vc.ring_nodes(s)[0][0]-1.1, config(s)['hub']['ring_rail_radius_m'], az)]
        out.append(_p(f'MRU_Rail_Extension_{"LR"[side > 0]}', 'SERVICE', 'tube', 'rail', 'MRU rail extension along the hull to the hub garage (robotic maintenance)',
                      points=[tuple(p[i]+off[i] for i in range(3)) for p in path], radius=0.12, n=8))
    x = x_from; k = 0
    while x > x_to:
        out.append(_p(f'MRU_Rail_Stand_{k:02}', 'STRUCTURE', 'tube', 'structure', 'MRU rail stand', points=[ve.pol(x, r_run-m['standoff_m'], az), ve.pol(x, r_run, az)],
                      radius=0.08, n=6))
        x -= m['stand_pitch_m']; k += 1
    out.append(_p('MRU_Heavy_Parked', 'SERVICE', 'box', 'robot', 'Heavy MRU parked on the extension', center=ve.pol(x_to+20.0, r_run+0.7, az), size=(3.2, 1.2, 1.8), az=az))
    return out


def _blade_phases(s):
    n = s['radiators']['count']; ph = s['prototype']['radiator_phase_deg']
    return [(ph+360.0*k/n) % 360.0 for k in range(n)]


def _hot_root_x(s):
    """Ship x of the HOT blades' aft edge (production frame), from the WSI radiator layout."""
    import architecture
    return architecture.x(s, architecture.config(s)['radiators']['layout']['hot_x'][0])


# ---------- R3 blade root (shared by the radiator generator, the health overlays and the HOT manifolds) ----------------------------------

def chamfer(s):
    """R3 chamfer in blade-local coordinates: (u_aft, w, a): the cut runs from the aft edge at the root (u_aft, v 0) to the outer edge a metres
    forward (u_aft + a, v w). None when the representation is not active."""
    if not active(s):
        return None
    return config(s)['root']['chamfer_axial_m']


def keep_side(u, v, u_aft, w, a):
    """Signed distance-like value: >= 0 forward of the cut line (kept), < 0 in the removed aft-outer corner."""
    return (u-u_aft)*w-a*v


def clip_polygon(pts, u_aft, w, a):
    """Sutherland-Hodgman clip of a planar polygon [(u, v, z), ...] to the kept side of the R3 cut."""
    out = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i+1) % n]
        fp, fq = keep_side(p[0], p[1], u_aft, w, a), keep_side(q[0], q[1], u_aft, w, a)
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp/(fp-fq)
            out.append(tuple(p[k]+t*(q[k]-p[k]) for k in range(len(p))))
    return out


def clip_segment(p, q, u_aft, w, a):
    """The kept part of a segment (None if nothing remains)."""
    fp, fq = keep_side(p[0], p[1], u_aft, w, a), keep_side(q[0], q[1], u_aft, w, a)
    if fp >= 0 and fq >= 0:
        return p, q
    if fp < 0 and fq < 0:
        return None
    t = fp/(fp-fq); m = tuple(p[k]+t*(q[k]-p[k]) for k in range(len(p)))
    return (p, m) if fp >= 0 else (m, q)


def polygon_area(pts):
    return 0.5*abs(sum(pts[i][0]*pts[(i+1) % len(pts)][1]-pts[(i+1) % len(pts)][0]*pts[i][1] for i in range(len(pts))))


# ---------- configurations (mass owner: data/architecture/fiji_crown.json) -------------------------------------------------------------

def configurations(s=None):
    rel = (s or {}).get('fiji_crown', {}).get('configurations', 'data/architecture/fiji_crown.json')
    return json.loads((ROOT/rel).read_text())


def configuration(s, name=None):
    d = configurations(s)
    return d['configurations'][name or config(s)['selected_configuration']]


def summary(s):
    """Shell and stamp values of the selected configuration (FICTIONAL/RESEARCH labelled)."""
    d = configurations(s); c = d['configurations'][config(s)['selected_configuration']]
    return dict(id=d['id'], version=d['version'], status=d['status'], selected=config(s)['selected_configuration'], track=c['track'],
                district_t=c['district_t'], engine_t=c['ledger']['engine_t'], hub_t=c['ledger']['hub_t'], cradle_t=c['ledger']['cradle_t'],
                departure_t=c['ship']['departure_t'], dry_t=c['ship']['dry_t'], fortress_t=c['ship']['fortress_t'], design_accel_g=c['design_accel_g'],
                four_burn_v_c=c['verdicts']['four_burn_v_c'], closes_reference=c['verdicts']['closes_reference'], hot_T_needed_K=c['ship']['hot_T_needed_K'],
                inputs_hash=d['inputs_hash'])


def check(s):
    """Fit screen of the engine and the hub (no Blender)."""
    import vertex_cluster as vc
    out = []
    env = envelope(s)
    out.append(('envelope radius', env['max_radius'] <= env['limit']+1e-6, f"{env['max_radius']:.3f} m <= {env['limit']} m"))
    rs = vc.removal_sweep(s)
    out.append(('removal passage', not rs['blocked'] and not rs['outside_passage'], f"min clearance {rs['min_clearance']:.3f} m; outside {rs['outside_passage'][:3]}"))
    names = [p['name'] for p in parts(s)]
    out.append(('no pulse-only Vertex parts', not [n for n in names if n.startswith(tuple(config(s)['core']['removed']))], 'launcher, bore, driver, sabot removed'))
    out.append(('no plasma or curtain machinery', not [p for p in parts(s) if p['material'] in ('plasma', 'curtain')], 'plasma column and curtain are effects'))
    out.append(('unique part names', len(names) == len(set(names)), f'{len(names)} parts'))
    hn = [p['name'] for p in hub_parts(s)]
    out.append(('unique hub names', len(hn) == len(set(hn)), f'{len(hn)} hub parts'))
    d = configurations(s)['configurations']
    out.append(('three configurations', set(d) == {'ENGINEERING_REFERENCE', 'FICTIONAL_PRODUCTION', 'LIGHTWEIGHT_DEVELOPMENT'}, ', '.join(d)))
    return out


if __name__ == '__main__':
    import spec
    s = spec.load()[0]
    for name, ok, note in check(s):
        print(f"{'PASS' if ok else 'FAIL'} {name:32s} {note}")
    for n, c in configurations(s)['configurations'].items():
        print(f"{n:24s} {c['track']:9s} district {c['district_t']:7,.0f} t departure {c['ship']['departure_t']:8,.0f} t v4 {c['verdicts']['four_burn_v_c']:.4f} c")
