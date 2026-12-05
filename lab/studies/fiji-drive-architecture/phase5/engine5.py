"""FDA Phase V part lists (pure Python): the refined D2 engine and the developed central service hub of the Distributed Fiji Crown.
make_review5.py draws these lists; fda5.py owns the numbers (results/fda5.json). Everything is PROTOTYPE Track F representation.

Engine (engine frame, origin at the forward face, +X forward), on top of the Phase IV D2 engine (phase4/engine4.py, itself the production
Vertex generator on adapted parameters):
- forward shield at the R3 outer radius (9 m, root alternative R3) instead of 7 m;
- the FT-13 hydrogen curtain (FT-P3-03 premise): a 0.30 m layer between the burn and the lattice tips, fed by two curtain rings and four
  axial feed lines; it is the part that stops 92 % of the intercepted radiation and hands it to the exhaust (fda5 radiation ledger);
- segmented rim fins on the crown and shield rim radiators (3,000 K, replaceable segments);
- the field-dump resistor ring behind the seed ring S1 and its leads (the engine dumps its own field, no hub path needed);
- the local fuel-gating block on the D-He3 line (the engine stops its own burn: 0.10 s burn-down);
- four FORTRESS pickup pads on the trunnions (525 MN each at 10 g) and the curtain-hydrogen tap on the injector ring.

Hub (ship frame), on top of the Phase IV hub: machinery decks, charging-store banks, expansion loops on the trunks, thermal header branches
to the three blade roots, a ring rail with spurs to each collar, a slewing handling boom, a spares rack and the robot garage. The MRU rail
extension along the hull is placed in Blender by ray cast (make_review5.py), because it follows the built hull surface.
"""
import copy
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'phase4'))
import engine4                 # noqa: E402
import vertex_engine as ve     # noqa: E402  (engine4 put src/wayfarer on the path)

_p = engine4._p
# fda4/fda5 order engines by azimuth; the production names are N1 45, N2 135, N4 225, N3 315 (diagonal pairs N1+N4, N2+N3)
PROD_NAME = {45: 'N1', 135: 'N2', 225: 'N4', 315: 'N3'}
ENVELOPE_R = 11.44
PAIR = {'N1': 'N1N4', 'N4': 'N1N4', 'N2': 'N2N3', 'N3': 'N2N3'}


def with_shield(g, R):
    """A copy of the fda geometry with another forward-shield outer radius (root alternatives R1 7 m, R2 11 m, R3 9 m)."""
    h = copy.deepcopy(g); h['shield_radius_m'] = R
    return h


def d5_parts(g, curtain_thickness=0.30):
    """Every drawn part of the refined D2 engine (engine frame)."""
    out = engine4.d_parts(g, 'D2')
    lo = g['local']; R = g['radii']; a = g['plasma_radius_m']; pa, pf = lo['plasma']
    cr_a, cr_f = lo['crown']; Rc = g['crown_radius_m']; rin = g['crown_inner_m']; Rs = g['shield_radius_m']; sh_a, sh_f = lo['shield']
    add = []
    r0, r1 = a+0.04, a+0.04+curtain_thickness
    add.append(_p('D5_Curtain_Layer', 'SHIELDING', 'revolve', 'curtain', 'FT-13 hydrogen curtain (FT-P3-03 premise): a dense, cold, magnetically '
                  'structured hydrogen layer between the burn and the lattice tips; it stops the radiation the machinery cannot take and leaves '
                  'with the exhaust. SPECULATIVE', profile=[(pa-0.2, r0), (pa-0.2, r1), (pf+0.2, r1), (pf+0.2, r0)], closed=True, n=48))
    for i, xr in enumerate((pf+0.28, pa-0.32)):
        add.append(_p(f'D5_Curtain_Ring_{i+1}', 'FUEL', 'torus', 'fuel', 'Curtain feed ring (hydrogen into the layer, about 0.13 kg/s per engine)',
                      x=xr, R=r1-0.05, a=0.09, nu=40, nv=6))
    for k in range(4):
        az = 22.5+k*90.0; rf = 0.5*(R['tip']+R['lattice'][0])
        add.append(_p(f'D5_Curtain_Feed_{k+1}', 'FUEL', 'tube', 'fuel', 'Curtain feed line between the lattice tips (from the cartridge plenum)',
                      points=[ve.pol(sh_a-0.1, 3.0, az), ve.pol(pf+0.6, rf, az), ve.pol(pa-0.4, rf, az)], radius=0.06, n=6))
    nf = 32
    for k in range(nf):
        az = (k+0.5)*360/nf
        add.append(_p(f'D5_Crown_Rim_Fin_{k+1:02}', 'HOT_THERMAL', 'box', 'rim', 'Crown rim fin segment, 3,000 K (replaceable)',
                      center=ve.pol(0.5*(cr_a+cr_f), Rc+1.05, az), size=(cr_f-cr_a+0.1, 0.7, 0.07), az=az))
    fl = max(0.1, min(0.7, ENVELOPE_R-(Rs+0.3)))          # fins stay inside the Vertex envelope radius
    for k in range(40):
        az = (k+0.5)*360/40
        add.append(_p(f'D5_Shield_Rim_Fin_{k+1:02}', 'HOT_THERMAL', 'box', 'rim', 'Shield rim fin segment, 3,000 K (replaceable)',
                      center=ve.pol(sh_a+0.6, Rs+0.3+fl/2, az), size=(1.1, fl, 0.07), az=az))
    xd = lo['seed_rings'][0]['x']-0.75
    add.append(_p('D5_Field_Dump_Ring', 'ELECTRICAL', 'torus', 'power', 'Field-dump resistor ring: the engine dumps its own 0.67 TJ seed field '
                  '(no hub path needed for a safe shutdown)', x=xd, R=4.6, a=0.28, nu=48, nv=8))
    for k in range(8):
        az = k*45.0
        add.append(_p(f'D5_Field_Dump_Lead_{k+1}', 'ELECTRICAL', 'tube', 'power', 'Dump lead (seed ring to resistor)',
                      points=[ve.pol(lo['seed_rings'][0]['x'], 4.25, az), ve.pol(xd, 4.6, az)], radius=0.07, n=6))
    add.append(_p('D5_Fuel_Gating_Block', 'FUEL', 'box', 'service', 'Local fuel-gating block on the D-He3 line: closes on the engine\'s own '
                  'trip logic, burn-down 0.10 s', center=ve.pol(lo['collar'][0]+0.6, 3.9, 180.0), size=(1.0, 0.8, 1.2), az=180.0))
    for k in range(4):
        az = 45.0+k*90.0; xt = 0.5*sum(lo['collar'])
        add.append(_p(f'D5_Pickup_Pad_{k+1}', 'STRUCTURE', 'box', 'pickup', 'FORTRESS pickup pad on the trunnion: 525 MN at 10 g through the '
                      'cradle into the thrust ring (fortress_interfaces)', center=ve.pol(xt, lo['collar_r']+0.75, az), size=(1.4, 0.45, 1.4), az=az))
    add.append(_p('D5_Curtain_Tap', 'FUEL', 'tube', 'fuel', 'Curtain tap from the injector ring',
                  points=[ve.pol(cr_a-0.35, rin+0.79, 202.5), ve.pol(cr_f+0.4, rin+1.6, 202.5), ve.pol(pa-0.4, 0.5*(R['tip']+R['lattice'][0]), 202.5)],
                  radius=0.06, n=6))
    return out+add


def hub5_parts(g, x0=-176.24, x1=-168.79, hot_x0=-166.49, blade_phi=(30.0, 150.0, 270.0)):
    """The developed central service hub (ship frame), Phase IV hub plus the Phase V machinery."""
    out = [p for p in engine4.hub_parts(g) if not p['name'].startswith('HUB_Trunk_')]
    r = g['hub']['radius_m']-0.4
    for i, (xa, xb) in enumerate(((x0+0.6, x0+0.6), (0.5*(x0+x1), 0.5*(x0+x1)), (x1-0.6, x1-0.6))):
        out.append(_p(f'HUB5_Deck_{i+1}', 'STRUCTURE', 'revolve', 'deck', 'Machinery deck (grating), thrust passes through the cluster struts',
                      profile=[(xa-0.06, 1.2), (xa-0.06, r), (xa+0.06, r), (xa+0.06, 1.2)], closed=True, n=48))
    out.append(_p('HUB5_Access_Shaft', 'SERVICE', 'revolve', 'structure', 'Central access shaft (crew and robot passage deck to deck)',
                  profile=[(x0, 1.1), (x1, 1.1)], closed=False, n=24))
    for e in g['engines']:
        az = e['azimuth_deg']; n = PROD_NAME[int(round(az))]
        for j in range(3):
            add_az = az-32+j*5.5
            out.append(_p(f'HUB5_Charge_Bank_{n}_{j+1}', 'ELECTRICAL', 'tube', 'power', f'{n} seed-field charging bank (store 0.71 TJ, 2.0 h at 100 MW)',
                          points=[ve.pol(x0+1.0, r-0.9, add_az), ve.pol(x0+3.4, r-0.9, add_az)], radius=0.32, n=14))
        # service trunk with an expansion loop between hub and collar (thermal growth of the hot lines and engine breathing)
        pts = [ve.pol(x0+2.4, r+1.3, az), ve.pol(x0+2.4, 8.5, az), ve.pol(x0+3.8, 9.3, az), ve.pol(x0+3.8, 11.2, az), ve.pol(x0+2.4, 12.0, az),
               ve.pol(x0+0.3, 17.5, az)]
        out.append(_p(f'HUB5_Trunk_{n}', 'FUEL', 'tube', 'fuel', f'Service trunk to {n} ({PAIR[n]} manifold half): hydrogen, curtain hydrogen, '
                      'D-He3, lithium, cryogen, power, data; expansion loop; no plasma', points=pts, radius=0.35, n=12))
        out.append(_p(f'HUB5_Trunk_Breakaway_{n}', 'SERVICE', 'torus', 'service', f'{n} trunk breakaway coupling (engine exchange)',
                      x=x0+0.3, R=0.55, a=0.12, nu=16, nv=6, center_offset=ve.pol(0, 17.5, az)))
        # ring-rail spur to the collar along the trunk
        out.append(_p(f'HUB5_Rail_Spur_{n}', 'SERVICE', 'tube', 'rail', f'Rail spur hub ring rail to the {n} collar exchange rails',
                      points=[ve.pol(x1-0.8, 7.4, az+9), ve.pol(x1-0.8, 14.0, az+6), ve.pol(x0+0.6, 17.8, az+5)], radius=0.11, n=8))
    out = [p for p in out if not p['name'].startswith('HUB5_Trunk_Breakaway')]   # torus has no offset: drawn as a short tube instead
    for e in g['engines']:
        az = e['azimuth_deg']; n = PROD_NAME[int(round(az))]
        out.append(_p(f'HUB5_Trunk_Breakaway_{n}', 'SERVICE', 'tube', 'service', f'{n} trunk breakaway coupling (engine exchange)',
                      points=[ve.pol(x0+0.75, 16.3, az), ve.pol(x0+0.15, 17.9, az)], radius=0.55, n=14))
    out.append(_p('HUB5_Ring_Rail', 'SERVICE', 'torus', 'rail', 'Hub ring rail (robots and the handling boom go round the hub)',
                  x=x1-0.8, R=7.4, a=0.11, nu=64, nv=6))
    for k in range(12):
        az = k*30.0
        out.append(_p(f'HUB5_Ring_Rail_Stand_{k+1:02}', 'STRUCTURE', 'tube', 'structure', 'Rail stand', points=[ve.pol(x1-0.8, r+0.2, az),
                      ve.pol(x1-0.8, 7.3, az)], radius=0.07, n=6))
    for b, ph in enumerate(blade_phi):
        out.append(_p(f'HUB5_Header_Branch_B{b+1}_Supply', 'HOT_THERMAL', 'tube', 'hot', f'HOT supply branch to blade {b+1} root',
                      points=[ve.pol(x0+3.2, r+0.5, ph-4), ve.pol(x0+3.2, 6.6, ph-4), ve.pol(hot_x0+0.4, 6.9, ph-4)], radius=0.2, n=10))
        out.append(_p(f'HUB5_Header_Branch_B{b+1}_Return', 'HOT_THERMAL', 'tube', 'hot', f'HOT return branch from blade {b+1} root',
                      points=[ve.pol(x0+3.9, r+0.5, ph+4), ve.pol(x0+3.9, 6.6, ph+4), ve.pol(hot_x0+0.4, 6.9, ph+4)], radius=0.2, n=10))
        out.append(_p(f'HUB5_Header_Expansion_B{b+1}', 'HOT_THERMAL', 'tube', 'hot', 'Header expansion bellows', points=[ve.pol(hot_x0-1.5, 6.9, ph-4),
                      ve.pol(hot_x0-0.6, 6.9, ph-4)], radius=0.3, n=12))
    # slewing handling boom on the ring rail, parked toward N1 (az 45): mast, jib, hoist
    azb = 60.0
    out.append(_p('HUB5_Boom_Carriage', 'SERVICE', 'box', 'service', 'Handling boom carriage on the ring rail', center=ve.pol(x1-0.8, 7.6, azb),
                  size=(1.4, 0.6, 1.2), az=azb))
    out.append(_p('HUB5_Boom_Mast', 'SERVICE', 'tube', 'rail', 'Slewing boom mast', points=[ve.pol(x1-0.8, 7.8, azb), ve.pol(x1-0.8, 10.6, azb)],
                  radius=0.22, n=10))
    out.append(_p('HUB5_Boom_Jib', 'SERVICE', 'tube', 'rail', 'Boom jib (reaches a collar: seed-ring segments, loop armour shoes, rim fins)',
                  points=[ve.pol(x1-0.8, 10.6, azb), ve.pol(x0-3.5, 15.6, 48.0)], radius=0.16, n=10))
    out.append(_p('HUB5_Boom_Hoist', 'SERVICE', 'box', 'service', 'Boom hoist and end effector', center=ve.pol(x0-3.5, 15.2, 48.0), size=(0.8, 0.8, 0.8),
                  az=48.0))
    for k in range(4):
        out.append(_p(f'HUB5_Spares_Rack_{k+1}', 'SERVICE', 'box', 'service', 'Spares rack: rim fin segments, injector nozzles, armour shoes, valve '
                      'cartridges', center=ve.pol(x0+5.4+k*0.0, r+0.55, 196.0+k*14.0), size=(2.2, 0.6, 1.0), az=196.0+k*14.0))
    out.append(_p('HUB5_Garage_Door', 'SERVICE', 'box', 'service', 'Robot garage door to the MRU rail', center=ve.pol(x1-0.2, 6.2, 90.0),
                  size=(0.3, 1.0, 2.2), az=90.0))
    out.append(_p('HUB5_Garage_Bay', 'SERVICE', 'box', 'service', 'Robot garage bay: two inspection crawlers, one heavy MRU, charging and decon',
                  center=ve.pol(x1-1.8, 6.0, 90.0), size=(2.6, 1.3, 3.0), az=90.0))
    for k in range(2):
        out.append(_p(f'HUB5_Crawler_{k+1}', 'SERVICE', 'box', 'robot', 'Inspection crawler (parked)', center=ve.pol(x1-1.2-k*1.3, 6.8, 84.0+k*12),
                      size=(0.9, 0.45, 0.6), az=84.0+k*12))
    return out
