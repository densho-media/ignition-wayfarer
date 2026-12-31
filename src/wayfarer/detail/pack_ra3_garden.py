"""Detail pack ra3_garden (docs/MODULES.md): RA3.GDN, the S8b Z1 cultural pass of ring A sector 3 (LIFE_SUPPORT_GARDEN_COMMON).

Built in the sector frame (+X axial, +Y radially outward = down in spin, +Z tangential; deck at y 0, the overhead at -2.90 m) into
WF_DETAIL_RA3_GDN.blend, which WF_HABITAT links at the sector instance (1, 3). The whitebox blocks stay as they are; this pack dresses them:
four tiers of crops in rows on their trays (crop_rows), cushions on the mess benches, a planked long table with a herb trough and a place setting
per seat inside its fiddle rail, twelve equal cups on a rail and twelve equal cubbies on the outer wall above the far bench, daylight
panels over the table between the overhead frames, pink-white grow-light bars under the Garden rack's lid and trays, and on the ECLSS bay's face (in
its service recess) a labelled WATER / O2 / CO2 resource board and the five removable unit fronts of the bay's ECLSS string (CO2 removal,
O2 generation, water processing, Sabatier CO2 reduction, trace contaminant control; eclss_string() sizes them) with a maintenance tag.
Owned with data/detail/ra3_garden.toml.
"""
from functools import partial
import math
import random

import production_detail as pd

lettering = partial(pd.lettering, curve_steps=3)

PACK = 'ra3_garden'
ASM = 'RA3.GDN'
FUNCTION = 'LIFE_SUPPORT_GARDEN_COMMON'
X, DOWN, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
# Illustrative stock levels on the resource board (share of each gauge filled); the live values are UJ-004's learning-station hook.
GAUGES = (('WATER', 'ra3_water', .78), ('O2', 'ra3_oxygen', .66), ('CO2', 'ra3_co2', .22))


def blocks(s):
    import habitat_interior as hi
    return {b['name']: b for b in hi.zones(s, FUNCTION)}


def wall(s, y):
    """The outer (+Z) wall's face at height y (it leans inward toward the overhead)."""
    import ring_circulation as rc
    return rc.sector_wall_half(s, y)


def slab(name, family, material, cls, fn, lo, hi, bevel=0.0):
    c = tuple((lo[k]+hi[k])/2 for k in range(3)); size = tuple(hi[k]-lo[k] for k in range(3))
    vs, fs = pd.box(c, (X, DOWN, Z), size)
    return pd.element(ASM, family, name, material, cls, fn, vs, fs, bevel=bevel)


def leaf(root, heading_rad, length, width, rise, droop=0.0, cup=.16):
    """A closed six-face leaf from its root: it climbs rise (per length) to its widest point, then its tip drops by droop (per length)."""
    u = (math.cos(heading_rad), math.sin(heading_rad)); v = (-u[1], u[0]); run = length*math.sqrt(max(1-rise*rise, .05))
    at = lambda a, b, up: (root[0]+u[0]*a+v[0]*b, root[1]-up, root[2]+u[1]*a+v[1]*b)
    vs = [root, at(run*.55, width/2, length*rise*.75), at(run*.55, -width/2, length*rise*.75), at(run, 0.0, length*(rise-droop)),
          at(run*.55, 0.0, length*rise*.75-width*cup)]
    return vs, [(0, 1, 3), (0, 3, 2), (0, 4, 1), (1, 4, 3), (3, 4, 2), (2, 4, 0)]


def rosette(root, size, rng, rings, width, droop):
    """Leaves round a root in rings of (leaves, rise, length share), the outer ring flattest."""
    out = []; turn = rng.uniform(0, math.tau)
    for k, (n, rise, share) in enumerate(rings):
        for j in range(n):
            out.append(leaf(root, turn+k*.5+math.tau*j/n+rng.uniform(-.15, .15), size*share*rng.uniform(.88, 1.08), size*width*share, rise, droop))
    return out


def stemmed(root, height, rng, pairs, length, width):
    """Leaf pairs up a stem, each pair turned a quarter from the one below, closed by a top pair."""
    out = []; turn = rng.uniform(0, math.pi)
    for k in range(pairs):
        up = height*(k+1)/pairs
        for side in (0, math.pi):
            out.append(leaf((root[0], root[1]-up*.92, root[2]), turn+k*math.pi/2+side, length*(1.1-.5*k/pairs), width*(1.1-.4*k/pairs), .35, .25))
    return out


def merged(solids):
    vs, fs = [], []
    for v, f in solids:
        n = len(vs); vs += v; fs += [tuple(n+i for i in q) for q in f]
    return vs, fs


def berry(centre, r):
    x, y, z = centre
    return ([(x, y-r, z), (x+r, y, z), (x, y, z+r), (x-r, y, z), (x, y, z-r), (x, y+r, z)],
            [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)])


def plant(kind, root, size, rng):
    """{material: solids} of one plant standing on root."""
    x, y, z = root
    if kind in ('lettuce', 'red_lettuce'):
        return {'ra3_leaf_red' if kind == 'red_lettuce' else 'ra3_leaf_light': rosette(root, size, rng, ((6, .45, 1.0), (4, .80, .85)), .62, .10)}
    if kind == 'chard':
        leaves, stems = [], []; turn = rng.uniform(0, math.tau)
        for j in range(5):
            a = turn+math.tau*j/5; h = size*rng.uniform(.38, .5); tip = (x+math.cos(a)*size*.16, y-h, z+math.sin(a)*size*.16)
            stems.append(pd.rod(root, tip, size*.022, 3)); leaves.append(leaf(tip, a, size*.62, size*.34, .72, .18))
        return {'ra3_leaf': leaves, 'ra3_stem_red': stems}
    if kind == 'herb':
        return {'ra3_leaf_light': stemmed(root, size, rng, 4, size*.42, size*.26)}
    leaves = stemmed(root, size, rng, 5, size*.46, size*.24); a = rng.uniform(0, math.tau)
    fruit = [berry((x+math.cos(a+k*2.2)*size*.20, y-size*(.32+.17*k), z+math.sin(a+k*2.2)*size*.20), size*.062) for k in range(3)]
    return {'ra3_leaf': leaves, 'ra3_fruit': fruit, 'ra3_stem': [pd.rod(root, (x, y-size*.95, z), size*.02, 3)]}


def crop_rows(name, family, kinds, lo, hi, ground, rows, count, size, seed, edge=0.0):
    """rows x count plants between the corners lo and hi (x, z), the kinds taking turns along each row; one element per material. Leaves
    fold at edge outside the corners (the rack's panels and front)."""
    held = lambda v, k: min(max(v, lo[k]-edge), hi[k]+edge)
    rng = random.Random(seed); by = {}
    for r in range(rows):
        for j in range(count):
            root = (lo[0]+(hi[0]-lo[0])*(j+.5+(.25 if r % 2 else -.25)*(rows > 1))/count, ground, lo[1]+(hi[1]-lo[1])*(r+.5)/rows)
            for material, solids in plant(kinds[(j+r) % len(kinds)], root, size*rng.uniform(.9, 1.05), rng).items():
                by.setdefault(material, []).extend(solids)
    return [pd.element(ASM, family, f'{name}_{material[4:].title()}', material, 'ARTISTIC', 'garden crop, plants in rows (illustrative)', [(held(x, 0), y, held(z, 1)) for x, y, z in vs], fs)
            for material, (vs, fs) in ((m, merged(solids)) for m, solids in by.items())]


@pd.builder(ASM)
def garden_elements(s):
    import sector_whitebox as sw
    q = pd.params(s, PACK); B = blocks(s); out = []; F = 'ENGINEERING_FLEXIBLE'; ART = 'ARTISTIC'
    # Mess: seat and back cushions on both benches, a fiddle rail round the table.
    mess = B['Mess']; parts = {p['part']: p for p in sw.shapes(s, mess)}; i = q['cushion_inset_m']
    for k, side in ((1, 1), (2, -1)):
        seat, back = parts[f'Seat_{k}'], parts[f'Back_{k}']
        z_back = back['max'][2] if side > 0 else back['min'][2]; z_front = seat['max'][2] if side > 0 else seat['min'][2]
        x0, x1 = seat['min'][0]+i, seat['max'][0]-i; top = seat['min'][1]
        out.append(slab(f'RA3_Seat_Cushion_{k}', 'Mess', 'ra3_cushion', ART, 'bench seat cushion', (x0, top-q['cushion_m'], min(z_back, z_front-side*i)),
                        (x1, top, max(z_back, z_front-side*i)), q['bevel_m']*3))
        yb0, yb1 = q['back_cushion_y_m']; zc = z_back+side*q['back_cushion_m']
        out.append(slab(f'RA3_Back_Cushion_{k}', 'Mess', 'ra3_cushion', ART, 'bench back cushion', (x0, yb0, min(z_back, zc)), (x1, yb1, max(z_back, zc)),
                        q['bevel_m']*3))
    t = parts['Table']; r, d = q['rail_r_m'], q['rail_inset_m']; y = t['min'][1]-q['rail_h_m']+r
    xa, xb, za, zb = t['min'][0]+d, t['max'][0]-d, t['min'][2]+d, t['max'][2]-d
    for k, (a, b) in enumerate((((xa, y, za), (xb, y, za)), ((xb, y, za), (xb, y, zb)), ((xb, y, zb), (xa, y, zb)), ((xa, y, zb), (xa, y, za))), 1):
        vs, fs = pd.rod(a, b, r)
        out.append(pd.element(ASM, 'Mess', f'RA3_Table_Rail_{k}', 'ra3_table_rail', F, 'table fiddle rail (spill lip for Coriolis and burn transients)', vs, fs))
    # The long table: planks along it, a herb trough down the middle and a place setting per seat.
    top, plank = t['min'][1], q['plank_m']; n = q['planks']; pitch = (t['max'][2]-t['min'][2])/n; gap = q['plank_gap_m']
    for j in range(n):
        out.append(slab(f'RA3_Table_Plank_{j+1}', 'Mess', 'ra3_wood', ART, 'long table plank', (t['min'][0]+.004, top-plank, t['min'][2]+j*pitch+gap/2),
                        (t['max'][0]-.004, top, t['min'][2]+(j+1)*pitch-gap/2)))
    top -= plank; (hx0, hx1), hw, hh = q['trough_x_m'], q['trough_w_m'], q['trough_h_m']; zc = (t['min'][2]+t['max'][2])/2
    out.append(slab('RA3_Trough', 'Mess', 'ra3_trough', ART, 'herb trough held to the table', (hx0, top-hh, zc-hw/2), (hx1, top, zc+hw/2), q['bevel_m']))
    out.append(slab('RA3_Trough_Soil', 'Mess', 'ra3_substrate', ART, 'growing medium', (hx0+.012, top-hh-.004, zc-hw/2+.012), (hx1-.012, top-hh, zc+hw/2-.012)))
    out += crop_rows('RA3_Herbs', 'Mess', ('herb',), (hx0+.02, zc-.01), (hx1-.02, zc+.01), top-hh-.004, 1, q['herbs'], q['herb_m'], 7, edge=.10)
    side_seats = q['seats']//2
    for j in range(q['seats']):
        side = 1 if j < side_seats else -1; xs = t['min'][0]+(t['max'][0]-t['min'][0])*(j % side_seats+.5)/side_seats; zs = zc+side*q['place_z_m']
        out.append(slab(f'RA3_Place_Mat_{j+1}', 'Mess', 'ra3_mat', ART, 'grip mat', (xs-.17, top-.003, zs-.10), (xs+.17, top, zs+.10)))
        vs, fs = pd.rod((xs-.03, top-.003, zs), (xs-.03, top-.053, zs), .068, 14)
        out.append(pd.element(ASM, 'Mess', f'RA3_Bowl_{j+1}', 'ra3_stoneware', ART, 'bowl', vs, fs))
        vs, fs = pd.rod((xs-.03, top-.053, zs), (xs-.03, top-.054, zs), .058, 14)
        out.append(pd.element(ASM, 'Mess', f'RA3_Bowl_Well_{j+1}', 'ra3_bowl_well', ART, 'bowl inside', vs, fs))
    # Outer wall above the far bench: a mug rail and a cubby shelf, one mug and one cubby per place aboard.
    g = q['wall_gap_m']; n = q['places']; yr = q['mug_rail_y_m']; zr = wall(s, yr)-g-q['mug_r_m']
    x0, x1 = mess['min'][0]+.10, mess['max'][0]-.10
    vs, fs = pd.rod((x0, yr, zr), (x1, yr, zr), q['mug_rail_r_m'])
    out.append(pd.element(ASM, 'Mess', 'RA3_Mug_Rail', 'ra3_table_rail', F, 'mug rail on the outer wall', vs, fs))
    for j in range(n):
        xm = x0+(j+.5)*(x1-x0)/n; ytop = yr+q['mug_rail_r_m']; zm = min(zr, wall(s, ytop)-g-q['mug_r_m'])
        vs, fs = pd.rod((xm, ytop, zm), (xm, ytop+q['mug_h_m'], zm), q['mug_r_m'], 12)
        out.append(pd.element(ASM, 'Mess', f'RA3_Mug_{j+1}', 'ra3_stoneware', ART, 'cup, the same for every place', vs, fs))
    (sx0, sx1), h, dp = q['shelf_x_m'], q['shelf_h_m'], q['shelf_depth_m']; rows = q['cubby_rows']; cols = n//rows; pitch = (sx1-sx0)/cols
    for row in range(rows):
        yf = q['shelf_y_m']-row*h; yt = yf-h; zw = wall(s, yt)-g
        out.append(slab(f'RA3_Cubby_Floor_{row+1}', 'Mess', 'ra3_shelf', F, 'cubby shelf', (sx0, yf-.02, zw-dp), (sx1, yf, zw)))
        if row == rows-1:
            out.append(slab('RA3_Cubby_Top', 'Mess', 'ra3_shelf', F, 'cubby shelf top', (sx0, yt, zw-dp), (sx1, yt+.02, zw)))
        for j in range(cols+1):
            xd = min(max(sx0+j*pitch, sx0+.01), sx1-.01)
            out.append(slab(f'RA3_Cubby_Divider_{row+1}_{j}', 'Mess', 'ra3_shelf', F, 'cubby divider', (xd-.01, yt+(.02 if row == rows-1 else 0.0), zw-dp), (xd+.01, yf-.02, zw)))
        for j in range(cols):
            place = row*cols+j+1; xm = sx0+(j+.5)*pitch; r = q['cloth_r_m']
            out.append(slab(f'RA3_Cubby_Tab_{place}', 'Mess', 'ra3_cloth', ART, 'blank cubby tab', (xm-.03, yf-.02, zw-dp-.004), (xm+.03, yf, zw-dp)))
            vs, fs = pd.rod((xm-pitch*.32, yf-.02-r, zw-dp*.45), (xm+pitch*.32, yf-.02-r, zw-dp*.45), r, 8)
            out.append(pd.element(ASM, 'Mess', f'RA3_Cubby_Cloth_{place}', 'ra3_cloth', ART, 'rolled table cloth, washed and put back', vs, fs))
    # Daylight panels over the table, in the overhead frame bays clear of the supply diffuser.
    za, zb = q['daylight_z_m']; yo = -2.87
    for k, (a, b) in enumerate(((mess['min'][0]+.05, -.10), (.10, .55)), 1):
        out.append(slab(f'RA3_Daylight_{k}', 'Lights', 'ra3_daylight', F, 'daylight panel over the table', (a, yo, za), (b, yo+q['daylight_m'], zb), q['bevel_m']))
    # Garden rack: grow-light bars under the lid and under every tray.
    rack = B['Garden_Rack_1']; rp = {p['part']: p for p in sw.shapes(s, rack)}; w, dy = q['light_bar_m']
    ceilings = [('Lid', rp['Lid']['max'][1])]+[(k, p['max'][1]) for k, p in rp.items() if k.startswith('Tray_')]
    lo_x, hi_x = rack['min'][0]+.10, rack['max'][0]-.10; ceilings.sort(key=lambda c: c[1])
    for tier, (name, yc) in enumerate(ceilings):
        for j in range(q['light_bars']):
            zc = rack['min'][2]+(rack['max'][2]-rack['min'][2])*(j+1)/(q['light_bars']+1)
            out.append(slab(f'RA3_Growlight_{name}_{j+1}', 'Growlights_Upper' if tier < 2 else 'Growlights_Lower', 'ra3_growlight', F, 'grow-light bar', (lo_x, yc, zc-w/2), (hi_x, yc+dy, zc+w/2)))
    # The crop: one kind of planting per tray, bottom tray first, in rows along the rack.
    for k, row in enumerate(q['trays']):
        bed = rp[f'Crop_{k}']; m = q['crop_inset_m']
        out += crop_rows(f'RA3_Crop_{k}', 'Crop', row['kinds'], (bed['min'][0]+m, bed['min'][2]+m), (bed['max'][0]-m, bed['max'][2]-m), bed['min'][1],
                         row['rows'], row['count'], row['size_m'], k, edge=.02)
    # ECLSS bay face, in its service recess: resource board, access panel and a maintenance tag.
    fx = q['eclss_face_x_m']+0.06; pt = q['panel_t_m']
    (bz0, bz1), (by0, by1) = q['board_z_m'], q['board_y_m']
    out.append(slab('RA3_Resource_Board', 'ECLSS', 'panel_service', F, 'GU resource board: water, oxygen and CO2 stock', (fx-pt, by0, bz0), (fx, by1, bz1), q['bevel_m']))
    cols = len(GAUGES); pitch = (bz1-bz0)/cols; gy0, gy1 = by0+.10, by1-.04
    for j, (label, mat, share) in enumerate(GAUGES):
        zc = bz1-(j+.5)*pitch                                   # read left to right facing +X: +Z is on the reader's left
        out.append(slab(f'RA3_Gauge_Slot_{label}', 'ECLSS', 'ra3_gauge_slot', F, f'{label} gauge slot', (fx-pt-.004, gy0, zc-.04), (fx-pt, gy1, zc+.04)))
        out.append(slab(f'RA3_Gauge_Fill_{label}', 'ECLSS', mat, F, f'{label} stock level (illustrative)', (fx-pt-.007, gy1-(gy1-gy0)*share, zc-.03), (fx-pt-.004, gy1, zc+.03)))
        out.append(lettering(ASM, 'ECLSS', f'RA3_Gauge_Label_{label}', 'xf_mark', f'{label} label', label, (fx-pt-.002, by0+.05, zc), (0.0, 0.0, -1.0),
                                (0.0, -1.0, 0.0), .035))
    out.append(lettering(ASM, 'ECLSS', 'RA3_Board_Title', 'xf_mark', 'board title', 'LIFE SUPPORT', (fx-pt-.002, by0-.0, (bz0+bz1)/2), (0.0, 0.0, -1.0),
                            (0.0, -1.0, 0.0), .03))
    # The ECLSS string: one removable front per unit (fasteners at the corners, a pull handle clear of the service lines, a coloured function
    # strip and a label); the unit itself is the envelope behind the drawn block face (eclss_string()).
    import route_fitout as rf
    x0p, x1p = q['eclss_plate_x_m']
    ends = [e['points'][0] for e in rf.sector_elements(s, FUNCTION) if e['name'].startswith('Sector_Fit_Service_Line')]
    lines = [p[2] for p in ends if p[1] > -1.0]            # lines still running down past the unit fronts (none when they end on the units)
    for k, (lx, ly, lz) in enumerate(ends, 1):             # each line ends on a unit top: a stub through the front's top band and a flange
        if ly > -1.0:
            continue
        vs, fs = pd.rod((lx, ly, lz), (x0p, ly, lz), .014)
        out.append(pd.element(ASM, 'ECLSS', f'RA3_ECLSS_Line_Stub_{k}', 'bracket', F,
                              'service line into the unit (bulkhead fitting)', vs, fs))
        vs, fs = pd.rod((x0p-.008, ly, lz), (x0p, ly, lz), .026)
        out.append(pd.element(ASM, 'ECLSS', f'RA3_ECLSS_Line_Flange_{k}', 'fastener', F, 'bulkhead flange', vs, fs))
    for u in q['eclss_units']:
        (z0, z1), (y0, y1) = u['z'], u['y']; n = f"RA3_ECLSS_{u['id']}"
        out.append(slab(f'{n}_Front', 'ECLSS', 'panel_service', F, f"{u['function']} (removable front)", (x0p, y0, z0), (x1p, y1, z1), q['bevel_m']))
        out.append(slab(f'{n}_Strip', 'ECLSS', u['material'], F, 'function colour strip', (x0p-.003, y0+.03, z0+.03), (x0p, y0+.06, z1-.03)))
        out.append(lettering(ASM, 'ECLSS', f'{n}_Label', 'xf_mark', f"{u['label']} label", u['label'], (x0p-.004, y0+.11, (z0+z1)/2), (0.0, 0.0, -1.0),
                                (0.0, -1.0, 0.0), .03))
        for k, (yy, zz) in enumerate(((y0+.04, z0+.04), (y0+.04, z1-.04), (y1-.04, z0+.04), (y1-.04, z1-.04)), 1):
            vs, fs = pd.rod((x0p, yy, zz), (x0p-.006, yy, zz), .010)
            out.append(pd.element(ASM, 'ECLSS', f'{n}_Fastener_{k}', 'fastener', F, 'quarter-turn fastener', vs, fs))
        cand = [z0+.06+k*.01 for k in range(int((z1-z0-.12)/.01)+1)]
        zh = max(cand, key=lambda z: min([abs(z-l) for l in lines]+[9.0]))
        if min([abs(zh-l) for l in lines]+[9.0]) > .035:
            ym = (y0+y1)/2; hl = min(.12, (y1-y0)/2-.10)
            for k, yy in enumerate((ym-hl, ym+hl), 1):
                vs, fs = pd.rod((x0p, yy, zh), (x0p-.035, yy, zh), .008)
                out.append(pd.element(ASM, 'ECLSS', f'{n}_Handle_Post_{k}', 'fastener', F, 'pull handle post', vs, fs))
            vs, fs = pd.rod((x0p-.035, ym-hl, zh), (x0p-.035, ym+hl, zh), .009)
            out.append(pd.element(ASM, 'ECLSS', f'{n}_Handle', 'fastener', F, 'pull handle (unit removal)', vs, fs))
    h2o = {u['id']: u for u in q['eclss_units']}['H2O']; (tz0, tz1), (ty0, ty1) = h2o['z'], h2o['y']
    out.append(slab('RA3_Maint_Tag', 'ECLSS', 'safety_orange', ART, 'Bolt-Sworn maintenance tag (last service card)', (x0p-.004, ty1-.40, tz0+.10),
                    (x0p, ty1-.28, tz0+.18)))
    return out


HHV_O2_J_KG = 285.83e3*2/0.031998       # water's higher heating value per kg of O2 released (2 H2O -> 2 H2 + O2)
M = {'H2': 2.016, 'O2': 31.998, 'H2O': 18.015, 'CO2': 44.009, 'CH4': 16.043}


def eclss_string(s):
    """One life-support string's daily budget (kg/day, kW) from the owner's 41 study rates (data/life_support.toml) at string_crew, and its
    peak O2 capacity in people. PROTOTYPE sizing: electrolysis (2 H2O -> 2 H2 + O2) at electrolysis_efficiency of the higher heating value,
    Sabatier (CO2 + 4 H2 -> CH4 + 2 H2O) limited by the electrolysis hydrogen."""
    import life_support as ls
    q = pd.params(s, PACK); reg = ls.load(); r = ls.rates(reg); n = q['string_crew']
    o2 = n*r['O2']; co2 = n*r['CO2_REMOVED']; feed = o2*2*M['H2O']/M['O2']; h2 = o2*2*M['H2']/M['O2']
    mol_co2 = h2/M['H2']/4*1000; co2_red = min(co2, mol_co2*M['CO2']/1000); back = co2_red/M['CO2']*2*M['H2O']
    return dict(crew=n, o2_kg_d=o2, co2_kg_d=co2, water_turnover_kg_d=n*r['WATER_TURNOVER'], electrolysis_feed_kg_d=feed, h2_kg_d=h2,
                co2_reduced_kg_d=co2_red, co2_left_kg_d=co2-co2_red, ch4_vented_kg_d=co2_red/M['CO2']*M['CH4'], sabatier_water_kg_d=back,
                o2_water_makeup_kg_d=feed-back, electrolysis_kw=o2*HHV_O2_J_KG/q['electrolysis_efficiency']/86400/1000,
                peak_o2_kg_d=o2*q['string_peak'], peak_people=o2*q['string_peak']/r['O2'], stress=reg['consumers']['stress'])


def garden_check(s, els):
    """Every element inside the envelope's blocks or wall strip: off the clear volumes (aisle, access strips, through-passage, landing well)
    unless it is in the overhead band, off the outer wall, and not inside any whitebox part or fit-out item."""
    import route_fitout as rf
    import sector_whitebox as sw
    q = pd.params(s, PACK); fails = []
    clear = [(c['name'], c['min'], c['max']) for c in sw.clear_volumes(s, FUNCTION)]
    solid = [(p['name'], list(p['min']), list(p['max'])) for b in blocks(s).values() for p in sw.shapes(s, b)]
    rec = rf.service_recess(s, FUNCTION)
    if rec:                                   # the service block is drawn only behind its recessed face
        name, k, plane, out_max = rec
        for n, a, b in solid:
            if n == name:
                (b if out_max else a)[k] = plane
    for e in rf.sector_elements(s, FUNCTION)+rf.garden_elements(s, FUNCTION):
        pts = [e['min'], e['max']] if 'min' in e else pd.fixture_points(e)
        if pts:
            solid.append((e['name'], [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]))
    over = lambda lo, hi, a, b, tol: all(lo[k] < b[k]-tol and hi[k] > a[k]+tol for k in range(3))
    for e in els:
        if 'text' in e:
            continue
        lo = [min(p[k] for p in e['vs']) for k in range(3)]; hi = [max(p[k] for p in e['vs']) for k in range(3)]
        if hi[1] > q['band_y_m']+1e-9 or lo[1] < q['overhead_y_m']-1e-9:
            hit = [n for n, a, b in clear if over(lo, hi, a, b, 1e-6)]
            if hit:
                fails.append(f"{e['name']}: in clear volume {hit[:2]}")
        if any(p[2] > wall(s, p[1])-1e-4 for p in e['vs']):
            fails.append(f"{e['name']}: through the outer wall")
        hit = [n for n, a, b in solid if over(lo, hi, a, b, 2e-3) and not (e['family'] == 'Crop' and '_Crop_' in n)]
        if hit:
            fails.append(f"{e['name']}: inside {hit[:2]}")
    # The ECLSS units: inside the bay behind its drawn face, apart from each other, served from the face; the strings carry the crew.
    b = blocks(s)['ECLSS_Bay']; face = rec[2] if rec else b['min'][0]; units = q['eclss_units']
    for u in units:
        if not (b['min'][2] <= u['z'][0] < u['z'][1] <= b['max'][2] and b['min'][1] <= u['y'][0] < u['y'][1] <= b['max'][1]):
            fails.append(f"ECLSS {u['id']}: front outside the bay face")
        if face+u['depth_m'] > b['max'][0]+1e-9:
            fails.append(f"ECLSS {u['id']}: {u['depth_m']} m deep, past the bay's back")
    for i, a in enumerate(units):
        for c in units[i+1:]:
            if a['z'][0] < c['z'][1] and c['z'][0] < a['z'][1] and a['y'][0] < c['y'][1] and c['y'][0] < a['y'][1]:
                fails.append(f"ECLSS {a['id']} and {c['id']} overlap")
    e = eclss_string(s)
    if e['peak_people'] < e['stress']/2 or e['crew'] < s['detail_packs'][PACK]['params']['seats']:
        fails.append(f"ECLSS string carries {e['peak_people']:.1f} people at peak: below half the 41 stress case or the booth crew")
    return fails


pd.CHECKS[ASM] = garden_check
