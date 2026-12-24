"""Detail pack ra2_equip (docs/MODULES.md): equipment, stowage, restraints and service points of ring A sector 2 (WORK_MEDICAL_OPS).

Built in the sector frame (+X axial, +Y radially outward = down in spin, +Z tangential; deck at y 0, the overhead at -2.90 m); WF_HABITAT
links each assembly's asset at the sector instance (1, 2). Owned with data/detail/ra2_equip.toml.

RA2.EQP, the overhead cable trays: in each bay of the route fit-out's overhead frame grid a transverse tray runs along +Z at the bay
centre, broken round every item that reaches the overhead (route_fitout and human_entry fixtures of the sector and its landing), the hatch
opening and the landing well's column, each widened by margin_m; a junction box closes each run. Everything stays in the overhead band.
RA2.STO, the aft lockers: flush labelled doors on the through-passage and soft bags lashed on top.
RA2.SVC, below desk height: drawers and a foot rail on the laboratory bench, units under the couch and the consoles, lap belts, the waste
door's fittings and the deck's access panels.
RA2.FWB, the forward bulkhead: service sockets, an access cover, grab rails, the duty board, the couch's monitor and outlets, wall pockets.
"""
import math
import production_detail as pd

PACK = 'ra2_equip'
ASM = 'RA2.EQP'
STO, SVC, FWB = 'RA2.STO', 'RA2.SVC', 'RA2.FWB'
FUNCTION = 'WORK_MEDICAL_OPS'
X, DOWN, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


def overhead_items(s):
    """(name, min, max) of the sector's fit-out and landing items that reach the overhead zone."""
    import human_entry as he
    import route_fitout as rf
    q = pd.params(s, PACK)
    els = rf.sector_elements(s, FUNCTION)+rf.sector_sign(s, FUNCTION)+rf.seraph_elements(s, FUNCTION)[0]+rf.landing_elements(s)+he.landing_fixtures(s)
    out = []
    for e in els:
        pts = [e['min'], e['max']] if e['shape'] in ('box', 'wbox') and 'min' in e else pd.fixture_points(e)
        if pts and min(p[1] for p in pts) < q['item_floor_y_m']:
            lo = [min(p[k] for p in pts) for k in range(3)]; hi = [max(p[k] for p in pts) for k in range(3)]
            if e['shape'] == 'tube':
                r = e.get('r1', .9); c = e['a']; lo, hi = [c[0]-r, lo[1], c[2]-r], [c[0]+r, hi[1], c[2]+r]
            out.append((e['name'], lo, hi))
    return out


def bays(s):
    """x intervals between the overhead frames (the fit-out's frame grid)."""
    xs = sorted({(round(lo[0], 4), round(hi[0], 4)) for name, lo, hi in overhead_items(s) if '_Frame_' in name})
    edges = [x for c in xs for x in c]
    return [(edges[2*i+1], edges[2*i+2]) for i in range(len(edges)//2-1) if edges[2*i+2]-edges[2*i+1] > .2]


def keepouts(s, x0, x1):
    """z intervals a run between x0 and x1 must leave: overhead items deep enough to meet it, the hatch opening and the landing well."""
    import habitat_interior as hi
    import human_entry as he
    q = pd.params(s, PACK); m = q['margin_m']; low = q['overhead_y_m']+max(q['tray_depth_m'], q['box_depth_m']); out = []
    for name, lo, hi_ in overhead_items(s):
        if lo[1] > low+.02:
            continue                          # hangs at least 2 cm clear below the trays and boxes
        if lo[0]-m < x1 and x0 < hi_[0]+m:
            out.append((lo[2]-m, hi_[2]+m))
    hx, hz, hr = hi.hatch_opening(s); hr += q['hatch_margin_m']
    dx = 0.0 if x0 <= hx <= x1 else min(abs(x0-hx), abs(x1-hx))
    if dx < hr:
        half = math.sqrt(hr*hr-dx*dx); out.append((hz-half, hz+half))
    L = he.landing(s)
    if L['well_x'][0]-m < x1 and x0 < L['well_x'][1]+m:
        out.append((L['well_z'][0]-m, L['well_z'][1]+m))
    return out


@pd.builder(ASM)
def equipment_elements(s):
    q = pd.params(s, PACK); Y = q['overhead_y_m']; w, d, lip = q['tray_width_m'], q['tray_depth_m'], q['tray_lip_m']; out = []
    for b, (bx0, bx1) in enumerate(bays(s), 1):
        xc = (bx0+bx1)/2; x0, x1 = xc-w/2, xc+w/2
        runs = [r for r in pd.windows_free(keepouts(s, x0, x1), -q['span_z_m'], q['span_z_m'], 0.0) if r[1]-r[0] >= q['min_run_m']]
        for k, (z0, z1) in enumerate(runs, 1):
            zc, L = (z0+z1)/2, z1-z0
            vs, fs = pd.box((xc, Y+d/4, zc), (X, DOWN, Z), (w, d/2, L))
            out.append(pd.element(ASM, 'Trays', f'RA2_B{b}_R{k}_Tray', 'ra2_tray', 'ENGINEERING_FLEXIBLE', 'overhead cable tray (base)', vs, fs, bevel=q['bevel_m']))
            for side, x in enumerate((x0+lip/2, x1-lip/2), 1):
                vs, fs = pd.box((x, Y+d/2, zc), (X, DOWN, Z), (lip, d, L))
                out.append(pd.element(ASM, 'Trays', f'RA2_B{b}_R{k}_Lip_{side}', 'ra2_tray', 'ENGINEERING_FLEXIBLE', 'overhead cable tray (side lip)', vs, fs))
            for end, z in enumerate((z0+q['box_inset_m'], z1-q['box_inset_m']), 1):
                vs, fs = pd.box((xc, Y+q['box_depth_m']/2, z), (X, DOWN, Z), (q['box_size_m'], q['box_depth_m'], q['box_size_m']))
                out.append(pd.element(ASM, 'Boxes', f'RA2_B{b}_R{k}_Box_{end}', 'ra2_box', 'ENGINEERING_FLEXIBLE', 'junction box (removable cover)', vs, fs, bevel=q['bevel_m']))
    return out


def equipment_check(s, els):
    """Every element in the overhead band, off the hatch opening and the landing well's column, and off every overhead item it could meet."""
    import habitat_interior as hi
    import human_entry as he
    q = pd.params(s, PACK); hx, hz, hr = hi.hatch_opening(s); L = he.landing(s); fails = []
    low = q['overhead_y_m']+max(q['tray_depth_m'], q['box_depth_m'])
    items = [(n, lo, h) for n, lo, h in overhead_items(s) if lo[1] <= low+.02]
    for e in els:
        lo = [min(p[k] for p in e['vs']) for k in range(3)]; hi_ = [max(p[k] for p in e['vs']) for k in range(3)]
        if hi_[1] > -2.85+1e-9 or lo[1] < q['overhead_y_m']-1e-9:
            fails.append(f"{e['name']}: leaves the overhead band"); continue
        if any(math.hypot(p[0]-hx, p[2]-hz) < hr-1e-6 for p in e['vs']) or (lo[0] < L['well_x'][1] and hi_[0] > L['well_x'][0] and lo[2] < L['well_z'][1] and hi_[2] > L['well_z'][0]):
            fails.append(f"{e['name']}: over the hatch opening or the landing well"); continue
        hit = [n for n, a, b in items if lo[0] < b[0]-1e-9 and hi_[0] > a[0]+1e-9 and lo[2] < b[2]-1e-9 and hi_[2] > a[2]+1e-9]
        if hit:
            fails.append(f"{e['name']}: meets {hit[:2]}")
    return fails


pd.CHECKS[ASM] = equipment_check


FRONTS, FITTINGS = 'Fronts', 'Fittings'    # chamfered parts and the rest: one mesh each, so a room's detail stays a few draw calls


class Face:
    """Builds an assembly's parts on a flat face: u to the reader's right, h up from the deck, d out of the face."""

    def __init__(self, asm, origin, normal, params):
        self.asm, self.origin, self.normal, self.q, self.out = asm, origin, normal, params, []
        self.right = pd.cross((0.0, -1.0, 0.0), normal)

    def at(self, u, h, d):
        return tuple(self.origin[k]+u*self.right[k]+d*self.normal[k]-(h if k == 1 else 0.0) for k in range(3))

    def u_of(self, point):
        return sum((point[k]-self.origin[k])*self.right[k] for k in (0, 2))

    def add(self, name, material, function, solid, bevel=0.0, art=False):
        self.out.append(pd.element(self.asm, FRONTS if bevel else FITTINGS, f'RA2_{name}', material, 'ARTISTIC' if art else 'ENGINEERING_FLEXIBLE', function, *solid, bevel=bevel))

    def slab(self, name, material, function, u, h, d, bevel=0.0, art=False):
        centre = self.at(sum(u)/2, sum(h)/2, sum(d)/2)
        self.add(name, material, function, pd.box(centre, (self.right, (0.0, -1.0, 0.0), self.normal), (u[1]-u[0], h[1]-h[0], d[1]-d[0])), bevel, art)

    def rod(self, name, material, function, a, b, r, n=8):
        self.add(name, material, function, pd.rod(self.at(*a), self.at(*b), r, n))

    def text(self, name, text, u, h, d, height, material='xf_mark'):
        self.out.append(pd.lettering(self.asm, FITTINGS, f'RA2_{name}', material, 'label', text, self.at(u, h, d), self.right, (0.0, -1.0, 0.0), height, curve_steps=1))

    def label(self, name, text, u, h, d, code=None, size=1.0):
        q = self.q; cap = q['label_h_m']*size; half = max(.04, len(text)*cap*.36+.008); card = q['label_card_h_m']*size/2; t = q['decal_m']/2
        self.slab(f'{name}_Card', 'ra2_card', 'label card', (u-half, u+half), (h-card, h+card), (d, d+t), art=True)
        if code:
            self.slab(f'{name}_Code', code, 'stowage colour code', (u-half-.014*size, u-half), (h-card, h+card), (d, d+t), art=True)
        self.text(f'{name}_Label', text, u, h, d+t, cap)

    def pull(self, name, u, h, d, upright=False):
        length, stand, r = self.q['pull_m']; along = (0.0, length/2) if upright else (length/2, 0.0)
        ends = [(u-along[0], h-along[1]), (u+along[0], h+along[1])]
        self.rod(f'{name}_Pull', 'ra2_pull', 'bar pull', (*ends[0], d+stand), (*ends[1], d+stand), r, 6)
        for k, (pu, ph) in enumerate(ends, 1):
            self.rod(f'{name}_Pull_Post_{k}', 'ra2_pull', 'bar pull post', (pu, ph, d), (pu, ph, d+stand), r, 6)

    def turn_lock(self, name, u, h, d, r=.010):
        self.rod(f'{name}_Lock', 'ra2_pull', 'quarter-turn fastener', (u, h, d), (u, h, d+.004), r, 10)
        self.slab(f'{name}_Lock_Slot', 'ra2_seam', 'quarter-turn fastener slot', (u-r*.7, u+r*.7), (h-.0015, h+.0015), (d+.004, d+.0046))

    def rail(self, name, function, a, b, stand):
        r = self.q['rail_r_m']; (ua, ha), (ub, hb) = a, b
        self.rod(f'{name}_Rail', 'ra2_rail', function, (ua, ha, stand), (ub, hb, stand), r, 10)
        for k, f in enumerate((.06, .94), 1):
            p = (ua+(ub-ua)*f, ha+(hb-ha)*f)
            self.rod(f'{name}_Rail_Post_{k}', 'ra2_pull', 'rail post', (*p, 0.0), (*p, stand), r*.8, 8)


def grouped(name, parts):
    """One element per material of a fitting: the walk makes a collision box of every element, so a socket plate is a few boxes, not fifty.
    The single parts stay with it for the clearance screen."""
    out, by = [], {}
    for e in parts:
        if 'text' in e:
            out.append(e)
        else:
            by.setdefault((e['family'], e['material'], e['surface_class'], e['bevel']), []).append(e)
    for (family, material, cls, bevel), same in by.items():
        vs, fs = [], []
        for e in same:
            fs += [tuple(len(vs)+i for i in f) for f in e['fs']]; vs += e['vs']
        q = pd.element(same[0]['assembly'], family, f"RA2_{name}_{material.removeprefix('ra2_')}_{family}", material, cls,
                       '; '.join(dict.fromkeys(e['function'] for e in same)), vs, fs, bevel)
        q['parts'] = [(e['name'], e['vs']) for e in same]; out.append(q)
    return out


def furniture(s):
    import pack_ra2_work as ra2_work
    return ra2_work.parts(s)


def soft_box(lo, hi, n=6, power=5.0):
    """A stuffed bag: a cube's surface grid drawn onto a superellipsoid that fills lo..hi."""
    index, vs, fs = {}, [], []

    def vertex(p):
        if p not in index:
            c = [2*v/n-1 for v in p]; k = sum(abs(v)**power for v in c)**(-1/power); index[p] = len(vs)
            vs.append(tuple((lo[i]+hi[i])/2+(hi[i]-lo[i])/2*c[i]*k for i in range(3)))
        return index[p]
    for axis in range(3):
        a, b = (axis+1) % 3, (axis+2) % 3
        for side in (0, n):
            for i in range(n):
                for j in range(n):
                    ring = []
                    for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = [0, 0, 0]; p[axis], p[a], p[b] = side, i+da, j+db; ring.append(vertex(tuple(p)))
                    fs.append(tuple(ring if side else reversed(ring)))
    return vs, fs


def locker_doors(face, name, u0, u1, doors):
    q = face.q; rows = q['locker_rows_h_m']; t = q['decal_m']; line = q['gap_m']/2; mid = (u0+u1)/2
    for k, h in enumerate(rows):
        face.slab(f'{name}_Joint_H{k}', 'ra2_seam', 'door joint', (u0+.03, u1-.03), (h-line, h+line), (0, t))
    for k, u in enumerate((u0+.03, mid, u1-.03)):
        face.slab(f'{name}_Joint_V{k}', 'ra2_seam', 'door joint', (u-line, u+line), (rows[0], rows[-1]), (0, t))
    for i, (text, code) in enumerate(doors):
        row, col = divmod(i, 2); h0, h1 = rows[row], rows[row+1]; a, b = ((u0+.03, mid), (mid, u1-.03))[col]; door = f'{name}_Door_{i+1}'
        latch = b-.09 if col == 0 else a+.09; hm = (h0+h1)/2
        face.slab(f'{door}_Cup', 'ra2_seam', 'flush pull cup: nothing stands into the passage', (latch-.025, latch+.025), (hm-.07, hm+.07), (0, t))
        face.slab(f'{door}_Cup_Lip', 'ra2_pull', 'pull cup lip', (latch-.018, latch+.018), (hm+.035, hm+.058), (t, t*1.3))
        face.label(door, text, (a+b)/2, h1-.08, 0.0, code, q['locker_label_scale'])
        for j in range(4):
            face.slab(f'{door}_Vent_{j+1}', 'ra2_seam', 'door vent', ((a+b)/2-.09, (a+b)/2+.09), (h0+.05+.018*j, h0+.056+.018*j), (0, t))


def burn_card(s, k, b):
    """On the locker's side beside each burn couch: the strap-in card, read lying in the couch."""
    q = pd.params(s, PACK); side = 1.0 if b['min'][2] > 0 else -1.0; plane = b['min'][2] if side > 0 else b['max'][2]
    f = Face(STO, (0.0, 0.0, plane), (0.0, 0.0, -side), q); u = f.u_of((q['burn_card_x_m'], 0, 0)); h0, h1 = q['burn_card_h_m']; w = .13; t = q['decal_m']
    f.slab(f'Burn_Card_{k}', 'ra2_card', 'burn couch card', (u-w, u+w), (h0, h1), (0, t), art=True)
    f.slab(f'Burn_Card_{k}_Head', 'ra2_strap_lashing', 'burn couch card heading', (u-w, u+w), (h1-.055, h1), (t, t*1.4), art=True)
    f.text(f'Burn_Card_{k}_Title', 'BEFORE A BURN', u, h1-.028, t*1.4, .024, 'ra2_card')
    for j, step in enumerate(q['burn_card_steps']):
        f.text(f'Burn_Card_{k}_Step_{j+1}', step, u, h1-.095-.042*j, t, .021)
    return f.out


@pd.builder(STO)
def stowage_elements(s):
    q = pd.params(s, PACK); P = furniture(s); out = []; t = q['decal_m']
    for k in (1, 2):
        b = P[f'Couch_Lockers_{k}']; f = Face(STO, (b['max'][0], 0.0, 0.0), X, q); u0, u1 = sorted((f.u_of(b['min']), f.u_of(b['max'])))
        locker_doors(f, f'Lockers_{k}', u0, u1, q[f'lockers_{k}'])
        out += grouped(f'Lockers_{k}', f.out)+grouped(f'Burn_Card_{k}', burn_card(s, k, b))
    b = P['Couch_Lockers_1']; f = Face(STO, (b['max'][0], 0.0, 0.0), X, q); top = -b['min'][1]; u0, u1 = b['min'][2], b['max'][2]
    u = u0+.06; w = q['bag_strap_w_m']; back, front = -.42, -.05
    for k, (material, width, height) in enumerate(q['bags'], 1):
        a, c = f.at(u, top, back), f.at(u+width, top+height, front)
        lo, hi = [min(a[i], c[i]) for i in range(3)], [max(a[i], c[i]) for i in range(3)]
        f.add(f'Bag_{k}', material, 'soft stowage bag', soft_box(lo, hi))
        for j, us in enumerate((u+width*.25, u+width*.75), 1):
            f.slab(f'Bag_{k}_Strap_{j}_Front', 'ra2_strap_lashing', 'lashing strap: holds the bag in a burn', (us-w/2, us+w/2), (top, top+height+.004), (front-.001, front+.003))
            f.slab(f'Bag_{k}_Strap_{j}_Top', 'ra2_strap_lashing', 'lashing strap', (us-w/2, us+w/2), (top+height-.001, top+height+.003), (back, front+.003))
            f.slab(f'Bag_{k}_Buckle_{j}', 'ra2_pull', 'strap buckle', (us-w*.7, us+w*.7), (top+height*.62, top+height*.62+.04), (front+.003, front+.009))
        f.slab(f'Bag_{k}_Tag', 'ra2_card', 'bag tag', (u+width/2-.045, u+width/2+.045), (top+height*.32, top+height*.32+.05), (front-.001, front+.002), art=True)
        u += width+.03
    f.rod('Bag_Fence', 'ra2_rail', 'fence rail in front of the bags', (u0+.03, top+.10, -.02), (u1-.03, top+.10, -.02), q['rail_r_m'], 10)
    for k, post in enumerate((u0+.05, (u0+u1)/2, u1-.05), 1):
        f.rod(f'Bag_Fence_Post_{k}', 'ra2_pull', 'fence post', (post, top, -.02), (post, top+.10, -.02), .008, 8)
    return out+grouped('Bags', f.out)


def drawer_column(f, name, u0, u1, h0, h1, labels, material, lock_bar=True):
    """Drawer fronts with pulls and labels over a dark carcass, held shut by one bar down the column's side."""
    q = f.q; n = len(labels); step = (h1-h0)/n; g = q['gap_m']/2; d = q['front_m']; bar = q['lock_bar_w_m'] if lock_bar else 0.0
    for i, text in enumerate(labels):
        a, b = h0+step*i+g, h0+step*(i+1)-g; mid = (u0+u1+bar)/2; one = f'{name}_{i+1}'
        f.slab(f'{one}_Front', material, 'drawer front', (u0+bar+g, u1-g), (a, b), (0, d), q['bevel_m'])
        f.label(one, text, mid, b-.030, d)
        f.pull(one, mid, max(a+.022, b-.085), d)
    if lock_bar:
        f.slab(f'{name}_Lock_Bar', 'ra2_pull', 'drawer lock bar: one turn holds the column shut', (u0+g, u0+bar-.002), (h0+g, h1-g), (0, d+.008), q['bevel_m'])
        f.slab(f'{name}_Lock_Bar_Grip', 'ra2_strap_lashing', 'lock bar grip', (u0+g, u0+bar-.002), (h1-.09, h1-.03), (d+.008, d+.016))


def louvres(f, name, u, h, d, n, pitch=.022):
    for j in range(n):
        f.slab(f'{name}_Slot_{j+1}', 'ra2_seam', 'air slot', u, (h+pitch*j, h+pitch*j+.008), (d, d+.0008))


def lab_bench(s, q, P):
    cab = P['Lab_Bench.Cabinet']; f = Face(SVC, (0.0, 0.0, cab['max'][2]), Z, q); top = q['bench_top_h_m']; base = .17
    u0, u1 = sorted((f.u_of(cab['min']), f.u_of(cab['max']))); u0 += .02; u1 -= .02; step = (u1-u0)/len(q['bench_columns'])
    f.slab('Bench_Carcass', 'ra2_seam', 'cabinet carcass behind the fronts', (u0, u1), (base, top), (0, .002))
    f.slab('Bench_Kick', 'ra2_seam', 'toe recess', (u0, u1), (.0, .06), (0, .002))
    for k, labels in enumerate(q['bench_columns']):
        a, b = u0+step*k, u0+step*(k+1)
        if len(labels) > 1:
            drawer_column(f, f'Bench_{k+1}', a, b, base, top, labels, 'ra2_panel_front')
            continue
        g, d = q['gap_m']/2, q['front_m']
        f.slab(f'Bench_{k+1}_Door', 'ra2_panel_front', 'cabinet door', (a+g, b-g), (base+g, top-g), (0, d), q['bevel_m'])
        f.label(f'Bench_{k+1}', labels[0], (a+b)/2, top-.06, d, 'ra2_code_blue')
        f.pull(f'Bench_{k+1}', a+.05, (base+top)/2+.05, d, upright=True)
        louvres(f, f'Bench_{k+1}', (a+.09, b-.05), base+.04, d, 6)
        for j, h in enumerate((base+.08, top-.08), 1):
            f.rod(f'Bench_{k+1}_Hinge_{j}', 'ra2_pull', 'hinge', (b-.004, h-.03, d), (b-.004, h+.03, d), .007, 8)
    f.rail('Bench_Foot', 'foot rail: a foot hooks under it to push or pull at the bench', (u0+.04, .105), (u1-.04, .105), .055)
    return f.out


def waste_door(s, q, P):
    import route_fitout as rf
    door = next(e for e in rf.sector_elements(s, FUNCTION) if e['name'] == 'Survival_Waste_Station_Door')
    pts = pd.fixture_points(door); lo, hi = [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
    f = Face(SVC, (0.0, 0.0, hi[2]), Z, q); u0, u1 = sorted((f.u_of(lo), f.u_of(hi)))
    f.slab('Waste_Seal', 'ra2_seam', 'door seal line', (u0+.025, u1-.025), (-hi[1]+.025, -hi[1]+.031), (0, q['decal_m']))
    for k, u in enumerate((u0+.025, u1-.031), 1):
        f.slab(f'Waste_Seal_{k}', 'ra2_seam', 'door seal line', (u, u+.006), (-hi[1]+.025, .69), (0, q['decal_m']))
    f.pull('Waste', u0+.10, .48, 0.0, upright=True)
    for k, h in enumerate((.16, .62), 1):
        f.turn_lock(f'Waste_{k}', u0+.10, h, 0.0, .016)
        f.rod(f'Waste_Hinge_{k}', 'ra2_pull', 'hinge', (u1-.006, h-.04, .008), (u1-.006, h+.04, .008), .009, 8)
    f.label('Waste', 'SEALED WASTE', (u0+u1)/2+.02, .56, 0.0, size=1.7)
    f.rod('Waste_Filter', 'ra2_panel_front', 'offgas filter cap', (u1-.17, .24, 0.0), (u1-.17, .24, .022), .062, 20)
    f.slab('Waste_Filter_Grip', 'ra2_pull', 'filter cap grip', (u1-.21, u1-.13), (.232, .248), (.022, .036), q['bevel_m'])
    f.label('Waste_Filter', 'FILTER', (u0+u1)/2-.02, .24, 0.0, size=1.4)
    return f.out


def couch_equipment(s, q, P):
    (x0, x1), (z0, z1) = q['couch_unit_x_m'], q['couch_unit_z_m']; aft = (0.0, 0.0, -1.0); base, top = .05, .66
    f = Face(SVC, (0.0, 0.0, z0), aft, q)
    f.slab('Couch_Unit', 'ra2_panel_medical', 'medical supply unit under the couch', (x0, x1), (base, top), (z0-z1, 0.0), q['bevel_m'])
    f.slab('Couch_Unit_Foot', 'ra2_seam', 'unit foot', (x0+.03, x1-.03), (0.0, base), (z0-z1+.03, -.03))
    drawer_column(f, 'Couch', x0+.01, x1-.01, base+.01, top-.01, q['couch_drawers'], 'ra2_panel_medical')
    a, b, c, d, h = q['medic_pack']
    f.add('Medic_Pack', 'ra2_pocket_red', 'medic pack, ready to carry', soft_box([a, -h, c], [b, 0.0, d]))
    front = z0-c
    for k, u in enumerate((a+(b-a)*.25, a+(b-a)*.75), 1):
        f.slab(f'Medic_Pack_Strap_{k}', 'ra2_strap_lashing', 'quick-release strap', (u-.018, u+.018), (0.0, h+.004), (front-.001, front+.003))
        f.slab(f'Medic_Pack_Strap_Top_{k}', 'ra2_strap_lashing', 'quick-release strap', (u-.018, u+.018), (h, h+.004), (z0-d, front+.003))
    mid = (a+b)/2
    f.slab('Medic_Pack_Cross_H', 'ra2_card', 'first-aid mark', (mid-.045, mid+.045), (h*.5-.015, h*.5+.015), (front-.002, front+.002), art=True)
    f.slab('Medic_Pack_Cross_V', 'ra2_card', 'first-aid mark', (mid-.015, mid+.015), (h*.5-.045, h*.5+.045), (front-.002, front+.0025), art=True)
    ped = P['Medical_Couch.Pedestal']; p = Face(SVC, (0.0, 0.0, ped['min'][2]), aft, q); u0, u1 = ped['min'][0]+.14, ped['max'][0]-.14
    p.slab('Couch_Service_Cover', 'ra2_panel_medical', 'pedestal service cover', (u0, u1), (.12, .64), (0, .012), q['bevel_m'])
    for k, (u, h) in enumerate(((u0+.03, .15), (u1-.03, .15), (u0+.03, .61), (u1-.03, .61)), 1):
        p.turn_lock(f'Couch_Service_{k}', u, h, .012, .009)
    p.label('Couch_Service', 'COUCH LIFT', (u0+u1)/2, .57, .012)
    louvres(p, 'Couch_Service', (u0+.10, u1-.10), .20, .012, 8)
    return f.out+p.out


def consoles(s, q, P):
    cab = P['Ops_Stations.Cabinet']; f = Face(SVC, (0.0, 0.0, cab['min'][2]), (0.0, 0.0, -1.0), q)
    u0, u1 = cab['min'][0]+.02, cab['max'][0]-.02; step = (u1-u0)/len(q['ops_units']); d = q['front_m']; base, top = .16, .68
    for k, text in enumerate(q['ops_units']):
        a, b = u0+step*k+.004, u0+step*(k+1)-.004; name = f'Unit_{k+1}'
        f.slab(f'{name}_Front', 'ra2_panel_unit', 'removable console unit', (a, b), (base, top), (0, d), q['bevel_m'])
        louvres(f, name, (a+.10, b-.10), base+.07, d, 7)
        for j, u in enumerate((a+.045, b-.045), 1):
            f.pull(f'{name}_{j}', u, (base+top)/2, d, upright=True)
            for m, h in enumerate((base+.025, top-.025), 1):
                f.turn_lock(f'{name}_{j}{m}', u, h, d, .008)
        f.label(name, text, (a+b)/2, top-.07, d)
    f.rail('Console_Foot', 'foot rail under the consoles', (u0+.05, q['foot_rail_h_m']-.04), (u1-.05, q['foot_rail_h_m']-.04), .14)
    return f.out


def lap_belts(s, q, P):
    robot = s['route_fitout'].get('seraph_station', 0); w = q['belt_w_m']; t = .004; out = []
    for k in (k for k in (1, 2, 3) if k != robot):
        c = P[f'Ops_Stations.Chair_{k}']; (x0, y0, z0), (x1, _, z1) = c['min'], c['max']; h = -y0
        f = Face(SVC, (0.0, 0.0, z0+(z1-z0)*.36), (0.0, 0.0, -1.0), q)
        f.slab(f'Chair_{k}_Belt', 'ra2_strap_lashing', 'lap belt, laid across the seat', (x0-t, x1+t), (h, h+t), (-w/2, w/2))
        for j, side in enumerate(((x0-t, x0), (x1, x1+t)), 1):
            f.slab(f'Chair_{k}_Belt_Side_{j}', 'ra2_strap_lashing', 'lap belt side', side, (h-.22, h+t), (-w/2, w/2))
        f.slab(f'Chair_{k}_Buckle', 'ra2_pull', 'lap belt buckle', ((x0+x1)/2-.03, (x0+x1)/2+.03), (h+t, h+t+.010), (-w*.62, w*.62), q['bevel_m'])
        out += f.out
    return out


def deck_panels(q):
    """Flush access panels over the subfloor services, in pairs beside the aisle's centre line: joints, four fasteners and a lift slot."""
    out = []; (w, d), t, g = q['deck_panel_m'], q['decal_m'], q['gap_m']/2
    for k, (x, z) in enumerate(((x, side*q['deck_panel_z_m']) for x in q['deck_panels_x_m'] for side in (-1, 1)), 1):
        def flat(name, material, x0, x1, z0, z1, top=t, bottom=0.0):
            out.append(pd.element(SVC, FITTINGS, f'RA2_Deck_{k}_{name}', material, 'ENGINEERING_FLEXIBLE', 'subfloor access panel (flush)',
                                  *pd.box(((x0+x1)/2, -(top+bottom)/2, (z0+z1)/2), (X, DOWN, Z), (x1-x0, top-bottom, z1-z0))))
        for side in (-1, 1):
            flat(f'Joint_X{side}', 'ra2_seam', x+side*w/2-g, x+side*w/2+g, z-d/2, z+d/2)
            flat(f'Joint_Z{side}', 'ra2_seam', x-w/2, x+w/2, z+side*d/2-g, z+side*d/2+g)
            for end in (-1, 1):
                fx, fz = x+side*(w/2-.045), z+end*(d/2-.045)
                out.append(pd.element(SVC, FITTINGS, f'RA2_Deck_{k}_Fastener{side}{end}', 'ra2_pull', 'ENGINEERING_FLEXIBLE', 'flush quarter-turn',
                                      *pd.rod((fx, 0.0, fz), (fx, -t, fz), .012, 10)))
        flat('Lift_Slot', 'ra2_seam', x-.05, x+.05, z-.01, z+.01)
    return out


@pd.builder(SVC)
def service_elements(s):
    q = pd.params(s, PACK); P = furniture(s)
    return (grouped('Bench', lab_bench(s, q, P))+grouped('Waste', waste_door(s, q, P))+grouped('Couch', couch_equipment(s, q, P))
            + grouped('Consoles', consoles(s, q, P))+grouped('Belts', lap_belts(s, q, P))+grouped('Deck', deck_panels(q)))


def socket(f, name, u, h, d, r, code, function):
    f.rod(f'{name}_Collar', 'ra2_pull', function, (u, h, d), (u, h, d+.012), r, 14)
    f.rod(f'{name}_Bore', 'ra2_seam', function, (u, h, d+.012), (u, h, d+.0125), r*.62, 12)
    f.slab(f'{name}_Code', code, 'service colour code', (u-r, u+r), (h-r-.014, h-r-.006), (d, d+.001), art=True)


def hose(f, name, material, points, r):
    for k, (a, b) in enumerate(zip(points, points[1:]), 1):
        f.rod(f'{name}_{k}', material, 'flexible line', a, b, r, 6)


def service_wall(q, wall):
    """Service sockets at hand height with an access cover below them, between two grab rails."""
    f = Face(FWB, wall, (-1.0, 0.0, 0.0), q); u0, u1, h0, h1 = q['interface_m']; d = .018
    f.slab('Service_Plate', 'ra2_panel_front', 'service socket plate', (u0, u1), (h0, h1), (0, d), q['bevel_m'])
    f.slab('Service_Divider', 'ra2_seam', 'plate joint', (u0+.02, u1-.02), ((h0+h1)/2+.022, (h0+h1)/2+.025), (d, d+.0008))
    step = (u1-u0)/4
    for k in range(4):
        socket(f, f'Power_{k+1}', u0+step*(k+.5), h1-.115, d, .030, 'ra2_code_ochre', 'power socket')
    for k, (text, code) in enumerate((('DATA', 'ra2_code_blue'), ('DATA', 'ra2_code_blue'), ('AIR', 'ra2_code_green'), ('VACUUM', 'ra2_seam'))):
        socket(f, f'Line_{k+1}', u0+step*(k+.5), h0+.075, d, .026 if k < 2 else .034, code, 'data socket' if k < 2 else 'quick-disconnect')
    f.label('Power', 'POWER', (u0+u1)/2, h1-.038, d, size=1.5)
    for k, text in ((.25, 'DATA'), (.625, 'AIR'), (.875, 'VAC')):
        f.label(f'Line_{text}', text, u0+(u1-u0)*k, h0+.160, d, size=1.5)
    c0, c1, a0, a1 = q['access_cover_m']
    f.slab('Access_Cover', 'ra2_panel_front', 'service access cover', (c0, c1), (a0, a1), (0, .016), q['bevel_m'])
    for k, (u, h) in enumerate([(u, h) for u in (c0+.035, (c0+c1)/2, c1-.035) for h in (a0+.035, a1-.035)], 1):
        f.turn_lock(f'Access_{k}', u, h, .016, .011)
    for k, u in enumerate((c0+.09, c1-.09), 1):
        f.pull(f'Access_{k}', u, (a0+a1)/2, .016, upright=True)
    louvres(f, 'Access', (c0+.15, c1-.15), a0+.10, .016, 9)
    f.label('Access', 'CABLE AND DUCT ACCESS', (c0+c1)/2, a1-.10, .016, size=1.4)
    for k, u in enumerate(q['grab_rail_z_m'], 1):
        f.rail(f'Grab_{k}', 'grab rail beside the service point', (-u, q['grab_rail_h_m'][0]), (-u, q['grab_rail_h_m'][1]), .055)
    return f.out


def duty_board(q, wall):
    """The crew's own board: the day's sheets under an elastic, a photograph, spare magnets."""
    f = Face(FWB, wall, (-1.0, 0.0, 0.0), q); u0, u1, h0, h1 = q['duty_board_m']; d = .012
    f.slab('Board', 'ra2_pocket_blue', 'duty board (felt)', (u0, u1), (h0, h1), (0, d), q['bevel_m'])
    f.text('Board_Title', 'TODAY', (u0+u1)/2, h1-.040, d+.0005, .046, 'ra2_card')
    sheets = ((-.225, -.02, .15, .28, 7, 'ra2_code_blue'), (-.045, .012, .13, .25, 5, 'ra2_code_ochre'), (.12, -.008, .13, .28, 8, 'ra2_code_green'))
    for k, (u, lift, w, h, lines, code) in enumerate(sheets, 1):
        hm = (h0+h1)/2-.03+lift
        f.slab(f'Board_Sheet_{k}', 'ra2_card', 'duty sheet', (u-w/2, u+w/2), (hm-h/2, hm+h/2), (d, d+.0012), art=True)
        f.slab(f'Board_Sheet_{k}_Head', code, 'sheet heading', (u-w/2+.012, u+w/2-.03), (hm+h/2-.032, hm+h/2-.018), (d+.0012, d+.0018), art=True)
        for j in range(lines):
            y = hm+h/2-.055-j*.024
            f.slab(f'Board_Sheet_{k}_Line_{j+1}', 'ra2_seam', 'handwritten line', (u-w/2+.028, u+w/2-.014-.022*((j*k) % 3)), (y-.0022, y+.0022), (d+.0012, d+.0018), art=True)
            f.slab(f'Board_Sheet_{k}_Box_{j+1}', code if j < lines-3 else 'ra2_seam', 'tick box', (u-w/2+.012, u-w/2+.020), (y-.004, y+.004), (d+.0012, d+.0018), art=True)
    f.slab('Board_Photo', 'ra2_card', 'photograph', (.215, .325), (h0+.20, h0+.32), (d, d+.0012), art=True)
    f.slab('Board_Photo_Sky', 'ra2_code_blue', 'photograph: a shoreline', (.223, .317), (h0+.262, h0+.312), (d+.0012, d+.0018), art=True)
    f.slab('Board_Photo_Shore', 'ra2_code_ochre', 'photograph: a shoreline', (.223, .317), (h0+.222, h0+.262), (d+.0012, d+.0018), art=True)
    f.slab('Board_Elastic', 'ra2_strap_lashing', 'elastic that keeps the sheets on the board', (u0+.004, u1-.004), (h0+.115, h0+.127), (d+.0018, d+.0040))
    for k, (u, code) in enumerate(((.225, 'ra2_code_ochre'), (.265, 'ra2_code_green'), (.305, 'ra2_card')), 1):
        f.rod(f'Board_Magnet_{k}', code, 'spare magnet', (u, h0+.06, d), (u, h0+.06, d+.008), .012, 10)
    return f.out


def bedside(q, wall):
    """Beside the couch's head: a monitor, outlets and a coiled line."""
    f = Face(FWB, wall, (-1.0, 0.0, 0.0), q); z0, z1, h0, h1 = q['vitals_m']; u0, u1 = -z1, -z0
    f.rod('Vitals_Arm', 'ra2_pull', 'monitor arm', ((u0+u1)/2, (h0+h1)/2, 0.0), ((u0+u1)/2, (h0+h1)/2, .05), .022, 12)
    f.slab('Vitals_Body', 'ra2_panel_unit', 'patient monitor', (u0, u1), (h0, h1), (.05, .078), q['bevel_m'])
    f.slab('Vitals_Screen', 'ra2_seam', 'monitor screen (no live value)', (u0+.014, u1-.014), (h0+.034, h1-.014), (.078, .079))
    a, b = u0+.03, u1-.03; beat = ((0, 0), (.28, 0), (.33, .3), (.38, -.5), (.44, 1), (.50, -.3), (.56, 0), (1, 0))
    for row, (code, h) in enumerate((('ra2_data_green', h1-.075), ('ra2_data', h1-.150)), 1):
        for j, ((x0, y0), (x1, y1)) in enumerate(zip(beat, beat[1:]), 1):
            f.rod(f'Vitals_Trace_{row}_{j}', code, 'monitor picture (illustrative)', (a+(b-a)*x0, h+.026*y0, .0792), (a+(b-a)*x1, h+.026*y1, .0792), .0013, 4)
    for k in range(4):
        f.rod(f'Vitals_Key_{k+1}', 'ra2_pull', 'monitor key', (u0+.05+.05*k, h0+.017, .078), (u0+.05+.05*k, h0+.017, .082), .008, 8)
    z0, z1, h0, h1 = q['outlets_m']; u0, u1 = -z1, -z0; step = (u1-u0)/4
    f.slab('Outlets_Plate', 'ra2_panel_medical', 'bedside outlet plate', (u0, u1), (h0, h1), (0, .018), q['bevel_m'])
    for k, code in enumerate(('ra2_code_ochre', 'ra2_code_blue', 'ra2_code_green', 'ra2_seam')):
        socket(f, f'Outlet_{k+1}', u0+step*(k+.5), (h0+h1)/2+.008, .018, .028, code, 'bedside outlet')
    centre, r = (u0+step*.5, h0-.20), .075
    for turn in range(2):
        ring = [(centre[0]+(r-.012*turn)*math.cos(a), centre[1]+(r-.012*turn)*math.sin(a), .030+.014*turn) for a in (2*math.pi*j/14 for j in range(15))]
        hose(f, f'Line_Coil_{turn+1}', 'ra2_pocket_bag', ring, .006)
    f.rod('Line_Hook', 'ra2_pull', 'line hook', (centre[0], centre[1]+r-.022, 0.0), (centre[0], centre[1]+r-.022, .062), .007, 8)
    hose(f, 'Line_Tail', 'ra2_pocket_bag', [(centre[0]+r, centre[1], .030), (centre[0]+r+.02, centre[1]+.10, .040), (u0+step*1.5, h0+.03, .055), (u0+step*1.5, (h0+h1)/2+.008, .031)], .006)
    return f.out


def wall_pockets(q, wall):
    """Between the benches: a fabric organiser with what the hands need, and a hand vacuum in its clips."""
    f = Face(FWB, wall, (-1.0, 0.0, 0.0), q); z0, z1, h0, h1 = q['pockets_m']; u0, u1 = -z1, -z0
    f.slab('Pockets_Back', 'ra2_pocket_blue', 'fabric organiser', (u0, u1), (h0, h1), (0, .006))
    for k, u in enumerate((u0+.03, u1-.03), 1):
        f.rod(f'Pockets_Stud_{k}', 'ra2_pull', 'organiser stud', (u, h1-.025, .006), (u, h1-.025, .014), .012, 10)
    step, row_h = (u1-u0-.02)/3, (h1-h0-.09)/3
    held = {(0, 0): 'cloth', (0, 1): 'tablet', (1, 0): 'torch', (1, 2): 'tablet', (2, 1): 'cloth', (2, 2): 'torch'}
    for r in range(3):
        for c in range(3):
            a, b = u0+.01+step*c+.008, u0+.01+step*(c+1)-.008; low = h0+.015+row_h*r; high = low+row_h*.66; name = f'Pocket_{r+1}{c+1}'
            f.slab(name, 'ra2_pocket_bag', 'pocket', (a, b), (low, high), (.006, .036), q['bevel_m'])
            f.slab(f'{name}_Hem', 'ra2_strap_lashing', 'pocket hem', (a-.001, b+.001), (high-.016, high-.008), (.006, .0375))
            mid = (a+b)/2; thing = held.get((r, c))
            if thing == 'tablet':
                f.slab(f'{name}_Tablet', 'ra2_panel_unit', 'tablet', (mid-.045, mid+.045), (high-.06, high+.055), (.012, .022), q['bevel_m'])
            elif thing == 'torch':
                f.rod(f'{name}_Torch', 'ra2_code_ochre', 'hand torch', (mid, high-.05, .021), (mid, high+.030, .021), .012, 10)
                f.rod(f'{name}_Torch_Head', 'ra2_pull', 'hand torch', (mid, high+.030, .021), (mid, high+.055, .021), .017, 12)
            elif thing == 'cloth':
                f.slab(f'{name}_Cloth', 'ra2_card', 'folded cloth', (mid-.04, mid+.04), (high-.05, high+.030), (.010, .030), q['bevel_m'])
    u, (v0, v1) = -q['vacuum_z_m'], q['vacuum_h_m']; d = .052; r = .042
    f.rod('Vacuum_Body', 'ra2_panel_front', 'hand vacuum', (u, v0+.12, d), (u, v1-.05, d), r, 16)
    f.rod('Vacuum_Cap', 'ra2_code_ochre', 'hand vacuum filter cap', (u, v1-.05, d), (u, v1, d), r*.86, 16)
    f.rod('Vacuum_Nozzle', 'ra2_panel_unit', 'hand vacuum nozzle', (u, v0, d), (u, v0+.12, d), r*.45, 10)
    for k, h in enumerate((v0+.17, v1-.10), 1):
        f.rod(f'Vacuum_Clip_{k}', 'ra2_strap_lashing', 'vacuum clip strap', (u, h-.012, d), (u, h+.012, d), r+.003, 16)
        f.slab(f'Vacuum_Clip_Foot_{k}', 'ra2_pull', 'vacuum clip', (u-.03, u+.03), (h-.012, h+.012), (0, .014))
    f.pull('Vacuum', u+.12, (v0+v1)/2, 0.0, upright=True)
    return f.out


@pd.builder(FWB)
def bulkhead_elements(s):
    q = pd.params(s, PACK); wall = (q['wall_x_m'], 0.0, 0.0)
    return (grouped('Service', service_wall(q, wall))+grouped('Board', duty_board(q, wall))+grouped('Bedside', bedside(q, wall))
            + grouped('Pockets', wall_pockets(q, wall)))


def fit_check(s, els):
    """Every part outside the clear volumes (a flush front may stand a decal proud into one) and outside the furniture and the fit-out."""
    import route_fitout as rf
    import sector_whitebox as sw
    q = pd.params(s, PACK); flush = q['decal_m']*1.4+1e-6; fails = []
    solids = {n: (p['min'], p['max']) for n, p in furniture(s).items() if n != 'Ops_Stations.Mat'}
    for e in rf.sector_elements(s, FUNCTION)+rf.seraph_elements(s, FUNCTION)[0]+rf.landing_elements(s):
        pts = pd.fixture_points(e) if e['shape'] != 'box' else [e['min'], e['max']]
        if pts:
            solids[e['name']] = tuple([f(p[k] for p in pts) for k in range(3)] for f in (min, max))
    clear = {c['name']: (c['min'], c['max']) for c in sw.clear_volumes(s, FUNCTION)}
    depth = lambda lo, hi, box: min(min(hi[k], box[1][k])-max(lo[k], box[0][k]) for k in range(3))
    for name, vs in (part for e in els for part in e.get('parts', ())):
        lo, hi = ([f(p[k] for p in vs) for k in range(3)] for f in (min, max))
        fails += [f"{name}: {depth(lo, hi, b)*1000:.1f} mm into clear volume {n}" for n, b in clear.items() if depth(lo, hi, b) > flush]
        fails += [f"{name}: {depth(lo, hi, b)*1000:.1f} mm into {n}" for n, b in solids.items() if depth(lo, hi, b) > 2e-3]
    return fails


for _assembly in (STO, SVC, FWB):
    pd.CHECKS[_assembly] = fit_check
