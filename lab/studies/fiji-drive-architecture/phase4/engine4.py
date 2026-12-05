"""Concept D engine and hub as part lists (pure Python): the production Vertex generator (src/wayfarer/vertex_engine.parts) run on an
adapted copy of its parameters, minus the parts a steady Fiji core no longer needs, plus the Fiji fusion region, local shadow crown,
reaction-mass injection and the hub machinery. make_review4.py draws these lists; fda4.py owns the numbers (results/fda4.json).

Vertex evolution, part by part (D_ROLE in fda4.py has the mass owners):
- kept: cartridge shell and nose (now the core cartridge), thrust collar, trunnions, service panel, cage longerons, hoops and seats, nozzle
  loops L1-L4 with their segments, joints and armour shoes, lithium and cryogen loops, coil leads, exchange rails, handling posts;
- adapted: the shadow shield (2.66 m crew-grade LiH/W, conical r 5.0 -> R_outer), the loop stations (L4 fixed, L1-L3 aft of the crown),
  closure coils C1/C2 -> seed rings S1/S2 at the lattice ends, pulse pods -> seed-field power conditioning, target magazine -> D-He3 feed;
- removed: target launcher, bore, sabot catcher, driver final stage, driver ports and optics, burn-point marker (no targets, no driver);
- added: plasma column, Fiji lattice (vanes, root longerons, hoop bands, end plug), local shadow crown with its rim radiator and struts,
  reaction-mass injector ring, and in D1 a segmented service jacket round the fusion region.
Everything is PROTOTYPE Track F representation; the engine frame is the production one (origin at the forward face, +X forward).
"""
import copy
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import spec            # noqa: E402
import vertex_engine as ve   # noqa: E402

REMOVED = ('VTX_Target_Launcher', 'VTX_Target_Bore', 'VTX_Sabot_Catcher', 'VTX_Driver_Final_Stage', 'VTX_Driver_Port_', 'VTX_Driver_Optic_',
           'VTX_Burn_Chamber_Marker', 'VTX_Launcher_', 'VTX_Bore_Shutter')
# re-functioned target transfer: the D-He3 gas line from the panel to the fuel buffer
RENAMED = {'VTX_Target_Transfer': 'D_Fuel_Transfer', 'VTX_C1_': 'D_S1_', 'VTX_C2_': 'D_S2_', 'VTX_Pulse_Pod_': 'D_Seed_Power_', 'VTX_Target_Magazine': 'D_Fuel_Buffer',
           'VTX_Cartridge_Shell': 'D_Core_Cartridge_Shell', 'VTX_Shadow_Shield': 'D_Forward_Shield', 'VTX_Shield_Burn_Face': 'D_Shield_Plasma_Face'}
NOTES = {'D_S1_': 'Seed ring S1 (was closure coil C1): lattice forward end field and start-up seed', 'D_S2_': 'Seed ring S2 (was closure coil C2): lattice aft end, '
         'field into the nozzle throat', 'D_Seed_Power_': 'Seed-field power conditioning pod (was a pulsed-power pod)',
         'D_Fuel_Buffer': 'D-He3 gas buffer and isotope metering (was the target magazine)',
         'D_Core_Cartridge_Shell': 'Core cartridge shell: fuel feed, reaction-mass plenum, field control, ignition support',
         'D_Forward_Shield': 'Forward shadow shield: crew-grade LiH/W core and heat-grade ring (covers the ship cone and the HOT blade roots)',
         'D_Shield_Plasma_Face': 'Plasma-facing W/B4C face of the forward shield (renewable tiles)'}


def d_spec(g):
    """A deep copy of the production parameters with the Vertex geometry adapted to Concept D (fda4 geometry `g`)."""
    s = copy.deepcopy(spec.load()[0]); vg = s['vertex_engine']['geometry']; lo = g['local']
    sh_a, sh_f = lo['shield']; pa, pf = lo['plasma']
    vg['shield_thickness_m'] = sh_f-sh_a
    vg['shield_forward_radius_m'] = 5.0
    vg['shield_aft_radius_m'] = g['shield_radius_m']
    burn = 0.5*(pa+pf)
    vg['standoff_m'] = sh_a-burn
    for c, sr in zip(vg['closure_coils'], lo['seed_rings']):
        c['dx_from_shield_m'] = sr['x']-sh_a; c['r_m'] = sr['r']
    for l, dl in zip(vg['loops'], lo['loops']):
        l['dx_from_burn_m'] = dl['x']-burn
    return s


def _cage_points(g):
    """The cage path of Concept D: collar, then outside the larger forward shield's aft rim, then outside each loop's cryostat."""
    def f(s, scale=1.0):
        vg = ve.config(s)['geometry']; st = ve.stations(s, scale); c = vg['cage_clearance_m']
        pts = [(st['collar_aft'], vg['collar_outer_radius_m']*scale-0.3), (st['shield_aft']-0.2, g['shield_radius_m']+0.45)]
        pts += [(ve.hoop_x(l, scale), l['r']+l['cryostat_minor_m']*scale+c) for l in st['loops']]
        return pts
    return f


def _p(name, category, shape, material, note, **geo):
    return dict(name=name, category=category, shape=shape, material=material, evidence='PROTOTYPE', note=note, **geo)


def d_parts(g, treatment='D2'):
    """Every drawn part of one Concept D engine (engine frame). treatment 'D1' (compact mechanical: the fusion region behind a segmented
    service jacket, crown and nozzle read as closed machinery) or 'D2' (open technological: lattice, hoop bands and seed rings exposed)."""
    s = d_spec(g)
    keep = ve.cage_points
    ve.cage_points = _cage_points(g)
    try:
        base = ve.parts(s)
    finally:
        ve.cage_points = keep
    out = []
    for p in base:
        if p['name'].startswith(REMOVED):
            continue
        p = dict(p)
        for a, b in RENAMED.items():
            if p['name'].startswith(a):
                p['name'] = b+p['name'][len(a):]
                for k, v in NOTES.items():
                    if p['name'].startswith(k):
                        p['note'] = v
        p['d_origin'] = 'Vertex generator part, adapted parameters'
        out.append(p)
    lo = g['local']; R = g['radii']; a = g['plasma_radius_m']; pa, pf = lo['plasma']; Lp = pf-pa
    cr_a, cr_f = lo['crown']; Rc = g['crown_radius_m']; rin = g['crown_inner_m']
    add = []
    add.append(_p('D_Plasma_Column', 'FUSION_REACTION', 'revolve', 'plasma', 'D-He3 fusion region (beta 0.9, %.0f T): one per engine' % g['B_T'],
                  profile=[(pa, 0.0), (pa, a), (pf, a), (pf, 0.0)], closed=True, n=40))
    nv = 24
    for k in range(nv):
        az = (k+0.5)*360/nv
        add.append(_p(f'D_Lattice_Vane_{k+1:02}', 'MAGNETIC_COILS', 'box', 'lattice', 'Fiji lattice vane (field-shaping lattice, FT-12 shadowed)',
                      center=ve.pol(0.5*(pa+pf), 0.5*(R['lattice'][0]+R['lattice'][1]), az), size=(Lp+1.2, R['lattice'][1]-R['lattice'][0], 0.16), az=az))
    for k in range(8):
        az = k*45.0
        add.append(_p(f'D_Lattice_Root_Longeron_{k+1}', 'STRUCTURE', 'tube', 'structure', 'Lattice root longeron (lattice to seed rings and shield)',
                      points=[ve.pol(pa-0.9, R['root']+0.15, az), ve.pol(pf+0.9, R['root']+0.15, az)], radius=0.14, n=8))
    for i, xb in enumerate(lo['bands']):
        add.append(_p(f'D_Hoop_Band_{i+1}', 'MAGNETIC_COILS', 'revolve', 'hoop', 'Hoop band: the field cage that holds the lattice (FT-14B)',
                      profile=[(xb-0.35, R['band'][0]), (xb-0.35, R['band'][1]), (xb+0.35, R['band'][1]), (xb+0.35, R['band'][0])], closed=True, n=48))
    add.append(_p('D_Lattice_End_Plug', 'MAGNETIC_COILS', 'revolve', 'lattice', 'Lattice forward end plug (closes the field ahead of the plasma)',
                  profile=[(pf+0.45, 0.0), (pf+0.45, R['root']), (pf+0.95, R['root']), (pf+0.95, 0.0)], closed=True, n=40))
    add.append(_p('D_Lattice_Aft_Ring', 'MAGNETIC_COILS', 'revolve', 'lattice', 'Lattice aft ring (open: the exhaust leaves along the field)',
                  profile=[(pa-0.95, R['tip']), (pa-0.95, R['root']), (pa-0.45, R['root']), (pa-0.45, R['tip'])], closed=True, n=40))
    add.append(_p('D_Shadow_Crown', 'SHIELDING', 'revolve', 'shield', 'Local shadow crown: heat-grade LiH/W annulus that puts the nozzle loops '
                  'in its umbra; the exhaust leaves through its bore',
                  profile=[(cr_a, rin), (cr_a, Rc), (cr_f, Rc), (cr_f, rin)], closed=True, n=48))
    add.append(_p('D_Crown_Plasma_Face', 'SHIELDING', 'revolve', 'armour', 'Crown plasma face (W/B4C tiles)',
                  profile=[(cr_f+0.02, rin+0.05), (cr_f+0.02, Rc-0.05), (cr_f-0.10, Rc-0.15), (cr_f-0.10, rin+0.05)], closed=True, n=48))
    add.append(_p('D_Crown_Rim_Radiator', 'HOT_THERMAL', 'revolve', 'rim', 'Crown rim radiator, 3,000 K',
                  profile=[(cr_a-0.1, Rc), (cr_a-0.1, Rc+0.7), (cr_f+0.1, Rc+0.7), (cr_f+0.1, Rc)], closed=True, n=48))
    add.append(_p('D_Shield_Rim_Radiator', 'HOT_THERMAL', 'revolve', 'rim', 'Shield rim radiator, 3,000 K',
                  profile=[(lo['shield'][0], g['shield_radius_m']-0.05), (lo['shield'][0], g['shield_radius_m']+0.3),
                           (lo['shield'][0]+1.2, g['shield_radius_m']+0.3), (lo['shield'][0]+1.2, g['shield_radius_m']-0.05)], closed=True, n=48))
    for k in range(8):
        az = 22.5+k*45.0
        add.append(_p(f'D_Crown_Strut_{k+1}', 'STRUCTURE', 'tube', 'structure', 'Crown strut to the cage longeron',
                      points=[ve.pol(0.5*(cr_a+cr_f), Rc+0.6, az), ve.pol(0.5*(cr_a+cr_f)+1.2, Rc+1.15, az)], radius=0.16, n=8))
    add.append(_p('D_Injector_Ring', 'FUEL', 'torus', 'fuel', 'Reaction-mass injector ring at the throat (FD-S1: hydrogen into the exhaust)',
                  x=cr_a-0.35, R=rin+0.55, a=0.24, nu=48, nv=8))
    for k in range(12):
        az = k*30.0
        add.append(_p(f'D_Injector_Nozzle_{k+1:02}', 'FUEL', 'tube', 'fuel', 'Hydrogen injector', points=[ve.pol(cr_a-0.35, rin+0.55, az),
                      ve.pol(cr_a-0.9, rin+0.15, az)], radius=0.08, n=6))
        add.append(_p(f'D_Injector_Feed_{k+1:02}', 'FUEL', 'tube', 'fuel', 'Injector feed from the crown',
                      points=[ve.pol(cr_a-0.35, rin+0.79, az), ve.pol(cr_a, rin+1.2, az)], radius=0.06, n=6))
    if treatment == 'D1':
        rj = R['seed']+0.85; x0, x1 = lo['shield'][0]-0.15, cr_f+0.15
        for k in range(8):
            a0 = k*45.0+1.5; a1 = a0+42.0
            add.append(_p(f'D1_Jacket_Panel_{k+1}', 'SERVICE', 'revolve_arc', 'jacket', 'Service jacket panel (removable; the fusion region behind it)',
                          profile=[(x0, rj), (x0, rj+0.12), (x1, rj+0.12), (x1, rj)], closed=True, n=48, arc=(a0, a1)))
        for k in range(8):
            az = k*45.0
            add.append(_p(f'D1_Jacket_Rib_{k+1}', 'STRUCTURE', 'tube', 'structure', 'Jacket rib', points=[ve.pol(x0, rj+0.2, az), ve.pol(x1, rj+0.2, az)],
                          radius=0.12, n=8))
        for k in range(4):
            az = 45+k*90.0
            add.append(_p(f'D1_Service_Housing_{k+1}', 'SERVICE', 'box', 'service', 'Field-control and monitoring housing on the jacket',
                          center=ve.pol(0.5*(x0+x1), rj+0.55, az), size=(2.2, 0.7, 1.2), az=az))
    return out+add


def hub_parts(g, cl_hub_fwd=-176.24, ring_x=-168.49):
    """Central service hub machinery (ship frame) between the production magnetic reaction hub and the thrust ring: hydrogen manifold
    (two halves by diagonal pair), isolation valve blocks, switchgear, ignition charging store, supervisory and sync module, thermal
    headers, robot garage, and one service trunk per engine."""
    out = []; x0, x1 = cl_hub_fwd, ring_x-0.3; r = g['hub']['radius_m']-0.4
    out.append(_p('HUB_Drum', 'STRUCTURE', 'revolve', 'structure', 'Hub drum: carries the machinery decks; thrust passes through the cluster struts',
                  profile=[(x0, r), (x1, r)], closed=False, n=48))
    for i, xd in enumerate((x0+0.4, 0.5*(x0+x1), x1-0.4)):
        out.append(_p(f'HUB_Deck_Frame_{i+1}', 'STRUCTURE', 'torus', 'structure', 'Deck frame', x=xd, R=r, a=0.22, nu=48, nv=6))
    for half, (a0, a1) in (('N1N4', (0.0, 175.0)), ('N2N3', (180.0, 355.0))):
        out.append(_p(f'HUB_H2_Manifold_{half}', 'FUEL', 'torus', 'fuel', f'Hydrogen manifold half {half} (diagonal pair), normally closed cross-tie',
                      x=x0+1.6, R=r+0.55, a=0.32, arc=(a0, a1), nu=48, nv=8))
    out.append(_p('HUB_Thermal_Header_Supply', 'HOT_THERMAL', 'torus', 'hot', 'HOT supply header (split per blade)', x=x0+3.2, R=r+0.5, a=0.24, nu=48, nv=8))
    out.append(_p('HUB_Thermal_Header_Return', 'HOT_THERMAL', 'torus', 'hot', 'HOT return header', x=x0+3.9, R=r+0.5, a=0.24, nu=48, nv=8))
    for j, e in enumerate(g['engines']):
        az = e['azimuth_deg']
        out.append(_p(f'HUB_Isolation_Block_{e["name"]}', 'SERVICE', 'box', 'service', f'{e["name"]} isolation valve block (hydrogen, fuel, lithium)',
                      center=ve.pol(x0+2.4, r+0.9, az), size=(1.6, 1.0, 1.6), az=az))
        out.append(_p(f'HUB_Switchgear_{e["name"]}', 'ELECTRICAL', 'box', 'power', f'{e["name"]} feeder switchgear (two feeders)',
                      center=ve.pol(x0+5.2, r+0.7, az+20), size=(1.8, 0.8, 1.4), az=az+20))
        out.append(_p(f'HUB_Ignition_Store_{e["name"]}', 'ELECTRICAL', 'tube', 'power', 'Seed-field charging store (one engine at a time)',
                      points=[ve.pol(x0+4.6, r+0.75, az-25), ve.pol(x0+6.4, r+0.75, az-25)], radius=0.45, n=16))
        # service trunk: hub to the engine collar service panel (the panel faces the ship axis)
        out.append(_p(f'HUB_Trunk_{e["name"]}', 'FUEL', 'tube', 'fuel', f'Service trunk to {e["name"]}: hydrogen, D-He3, lithium, cryogen, power, data (no plasma)',
                      points=[ve.pol(x0+2.4, r+1.3, az), ve.pol(x0+2.4, 12.0, az), ve.pol(x0+0.3, 17.5, az)], radius=0.35, n=12))
    out.append(_p('HUB_Supervisor_Module', 'INSTRUMENTATION', 'box', 'sensor', 'Drive supervisor and master burn clock (engines hold their own '
                  'schedule and shut down without it)', center=ve.pol(x0+6.8, r+0.6, 0.0), size=(1.2, 0.7, 2.2), az=0.0))
    out.append(_p('HUB_Robot_Garage', 'SERVICE', 'box', 'service', 'Inspection robot garage and spares rack (rail exits to each engine)',
                  center=ve.pol(x0+6.6, r+0.8, 180.0), size=(2.4, 1.0, 3.0), az=180.0))
    return out
