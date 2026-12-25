"""Detail pack ra2_work (docs/MODULES.md): RA2.WRK, the S8b Z2 cultural pass of ring A sector 2 (WORK_MEDICAL_OPS).

Built in the sector frame (+X axial, +Y radially outward = down in spin, +Z tangential; deck at y 0) into WF_DETAIL_RA2_WRK.blend, which
WF_HABITAT links at the sector instance (1, 2). The whitebox blocks stay as they are; this pack dresses them below the overhead band (the
trays of ra2_equip keep the band): one ops screen per chair on the display wall with its station number, showing the ship from the side, the
ring and its sectors and the system bars (illustrative, no live value), and a keyboard on the desk; an examination lamp on an arm over the
medical couch; a lamp under the shelf of both benches and parts bins on it;
restraint straps over the medical mattress; a drawer-front pattern, the red-cross mark and a MEDICAL label on the medical stowage; and on
both tool walls a shadow board of pale tool silhouettes with each tool held in front of its own by a tether; on the workbench a
contained fabrication cell with its filter box (S05). Owned with
data/detail/ra2_work.toml.
"""
from functools import partial
import math

import production_detail as pd

lettering = partial(pd.lettering, curve_steps=3)

PACK = 'ra2_work'
ASM = 'RA2.WRK'
FUNCTION = 'WORK_MEDICAL_OPS'
X, DOWN, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
FACING_AISLE = (-1.0, 0.0, 0.0)


def parts(s):
    import habitat_interior as hi
    import sector_whitebox as sw
    return {f"{b['name']}.{p['part']}" if p['part'] else b['name']: p for b in hi.zones(s, FUNCTION) for p in sw.shapes(s, b)}


def slab(name, family, material, cls, fn, lo, hi, bevel=0.0):
    c = tuple((lo[k]+hi[k])/2 for k in range(3)); size = tuple(hi[k]-lo[k] for k in range(3))
    vs, fs = pd.box(c, (X, DOWN, Z), size)
    return pd.element(ASM, family, name, material, cls, fn, vs, fs, bevel=bevel)


def tool_solids(kind, xc, y0, y1, z, d):
    """A tool's silhouette as closed prisms d deep, hanging head up between heights y0 and y1 at xc, its back on the plane z."""
    h = y1-y0
    bar = lambda xa, ya, xb, yb, w: pd.box(((xa+xb)/2, (ya+yb)/2, z+d/2), _along(xb-xa, yb-ya), (math.hypot(xb-xa, yb-ya), w, d))
    disc = lambda x, y, r, n: pd.rod((x, y, z), (x, y, z+d), r, n)
    if kind == 'wrench':
        return [bar(xc, y0+.04, xc, y1-.03, .018), disc(xc, y1-.022, .022, 12), bar(xc-.018, y0, xc-.018, y0+.045, .012), bar(xc+.018, y0, xc+.018, y0+.045, .012),
                bar(xc-.024, y0+.045, xc+.024, y0+.045, .016)]
    if kind == 'driver':
        return [bar(xc, y0, xc, y1-h*.42, .008), bar(xc, y1-h*.42, xc, y1, .026)]
    if kind == 'pliers':
        return [bar(xc-.004, y0, xc+.026, y1, .014), bar(xc+.004, y0, xc-.026, y1, .014), disc(xc, y0+h*.28, .017, 10)]
    if kind == 'hammer':
        return [bar(xc, y0+.03, xc, y1, .022), bar(xc-.045, y0+.02, xc+.045, y0+.02, .034)]
    return [bar(xc, y0+.03, xc, y1-h*.35, .014), bar(xc, y1-h*.35, xc, y1, .026), bar(xc-.02, y0+.018, xc+.02, y0+.018, .036)]


def _along(dx, dy):
    n = math.hypot(dx, dy); u = (dx/n, dy/n, 0.0)
    return u, (-u[1], u[0], 0.0), Z


def screen_marks(k, xc, yc, w, h, z, d):
    """(name, material, solid) of screen k's picture: 1 the ship from the side, 2 the ring with its three sectors, 3 the system bars."""
    flat = lambda xa, ya, xb, yb: pd.box(((xa+xb)/2, (ya+yb)/2, z-d/2), (X, DOWN, Z), (abs(xb-xa), abs(yb-ya), d))
    line = lambda xa, ya, xb, yb, t: pd.box(((xa+xb)/2, (ya+yb)/2, z-d/2), _along(xb-xa, yb-ya), (math.hypot(xb-xa, yb-ya), t, d))
    at = lambda u, v: (xc+u*w/2, yc+v*h/2)
    box = lambda u0, v0, u1, v1: flat(*at(u0, v0), *at(u1, v1))
    if k == 1:
        ship = [box(-.86, -.03, .80, .03), box(.80, -.30, .86, .30), box(.56, -.12, .74, .12), box(-.22, -.26, .02, .26), box(-.86, -.10, -.74, .10), box(-.95, -.18, -.86, .18)]
        blades = [box(-.66, -.62, -.32, -.10), box(-.66, .10, -.32, .62)]
        rings = [box(.20, -.52, .25, .52), box(.36, -.52, .41, .52)]
        return [('Ship', 'ra2_data', ship), ('Radiators', 'ra2_data_warm', blades), ('Rings', 'ra2_data_green', rings), ('Rule', 'ra2_data_dim', [box(-.95, .80, .86, .82)])]
    if k == 2:
        out = []; r = h*.36; x0, y0 = at(-.35, 0)
        for j, mat in enumerate(('ra2_data_warm', 'ra2_data', 'ra2_data_green')):
            a = [math.radians(-90+120*j+8+(104/7)*i) for i in range(8)]
            out.append((f'Sector_{j+1}', mat, [line(x0+r*math.cos(p), y0+r*math.sin(p), x0+r*math.cos(q), y0+r*math.sin(q), .012) for p, q in zip(a, a[1:])]))
        out.append(('Spokes', 'ra2_data_dim', [line(x0, y0, x0+r*.92*math.cos(math.radians(-30+120*j)), y0+r*.92*math.sin(math.radians(-30+120*j)), .004) for j in range(3)]))
        out.append(('Rows', 'ra2_data_dim', [box(.30, -.62+.30*j, .30+(.60, .42, .52, .36, .56)[j], -.54+.30*j) for j in range(5)]))
        return out
    level = (.78, .62, .70, .44, .56, .83); trend = (.55, .50, .58, .42, .46, .30, .36, .24, .28)
    bars = [box(-.88+.15*j, .62-1.05*v, -.79+.15*j, .62) for j, v in enumerate(level)]
    pts = [at(.12+.76*i/(len(trend)-1), v) for i, v in enumerate(trend)]
    return [('Bars', 'ra2_data_green', bars), ('Trend', 'ra2_data', [line(*a, *b, .005) for a, b in zip(pts, pts[1:])]),
            ('Grid', 'ra2_data_dim', [box(.12, v, .88, v+.012) for v in (-.5, 0.0, .62)]+[box(-.88, .64, -.04, .66)])]


def joined(solids):
    vs, fs = [], []
    for v, f in solids:
        n = len(vs); vs += v; fs += [tuple(n+i for i in q) for q in f]
    return vs, fs


@pd.builder(ASM)
def work_elements(s):
    q = pd.params(s, PACK); P = parts(s); out = []; F = 'ENGINEERING_FLEXIBLE'; ART = 'ARTISTIC'; d = q['decal_m']
    # Ops: one family (one exported node) per station, so each can carry its own learning point (learning_stations.py).
    # A screen per chair on the display wall (its face toward the chairs at -Z), a keyboard on the desk.
    disp = P['Ops_Stations.Display']; zf = disp['min'][2]; desk = P['Ops_Stations.Desk']; sw_, sh = q['screen_m']; yc = q['screen_y_m']
    for k in (1, 2, 3):
        ch = P[f'Ops_Stations.Chair_{k}']; xc = (ch['min'][0]+ch['max'][0])/2
        out.append(slab(f'RA2_Ops_Screen_Rim_{k}', f'Ops_{k}', 'ra2_screen_rim', F, f'ops screen {k} bezel', (xc-sw_/2-.02, yc-sh/2-.02, zf-d), (xc+sw_/2+.02, yc+sh/2+.02, zf)))
        out.append(slab(f'RA2_Ops_Screen_{k}', f'Ops_{k}', 'ra2_screen', F, f'ops screen {k}', (xc-sw_/2, yc-sh/2, zf-2*d*.66), (xc+sw_/2, yc+sh/2, zf-d)))
        for name, material, solids in screen_marks(k, xc, yc, sw_, sh, zf-2*d*.66, q['mark_m']):
            out.append(pd.element(ASM, f'Ops_{k}', f'RA2_Ops_Screen_{k}_{name}', material, ART, f'ops screen {k} picture (illustrative)', *joined(solids)))
        out.append(lettering(ASM, f'Ops_{k}', f'RA2_Ops_Title_{k}', 'ra2_data', f'ops screen {k} title', q['screen_titles'][k-1],
                                (xc, yc-sh/2+.03, zf-2*d*.66-.001), X, (0.0, -1.0, 0.0), .024))
        out.append(lettering(ASM, f'Ops_{k}', f'RA2_Ops_Number_{k}', 'xf_mark', f'ops station {k} number', f'OPS {k}', (xc, yc+sh/2+.06, zf-d), X, (0.0, -1.0, 0.0), q['label_h_m']))
        kw, kh, kd = q['keyboard_m']; top = desk['min'][1]
        out.append(slab(f'RA2_Keyboard_{k}', f'Ops_{k}', 'ra2_keyboard', F, f'ops keyboard {k}', (xc-kw/2, top-kh, q['keyboard_z_m']-kd/2), (xc+kw/2, top, q['keyboard_z_m']+kd/2), .002))
    # Medical couch: restraint straps over the mattress.
    mat = P['Medical_Couch.Mattress']; top = mat['min'][1]
    for k, xs in enumerate(q['strap_x_m'], 1):
        x = mat['min'][0]+xs
        out.append(slab(f'RA2_Med_Strap_{k}', 'Medical', 'ra2_strap', F, 'patient restraint strap', (x-q['strap_w_m']/2, top-q['strap_t_m'], mat['min'][2]), (x+q['strap_w_m']/2, top, mat['max'][2])))
    # Examination lamp: an arm from the medical stowage front to a head over the couch.
    lx, ly, lz = q['exam_lamp_at_m']; zs = P['Medical_Stowage']['min'][2]; r = q['exam_lamp_r_m']
    out.append(slab('RA2_Lamp_Mount', 'Exam_Lamp', 'ra2_lamp_body', F, 'lamp arm mount', (lx+.34, ly-.17, zs-.04), (lx+.46, ly-.05, zs)))
    for j, (a, b) in enumerate((((lx+.40, ly-.11, zs-.03), (lx+.22, ly-.11, (zs+lz)/2)), ((lx+.22, ly-.11, (zs+lz)/2), (lx, ly-.11, lz)), ((lx, ly-.12, lz), (lx, ly-.03, lz))), 1):
        out.append(pd.element(ASM, 'Exam_Lamp', f'RA2_Lamp_Arm_{j}', 'ra2_lamp_body', F, 'lamp arm', *pd.rod(a, b, .014)))
    out.append(pd.element(ASM, 'Exam_Lamp', 'RA2_Lamp_Head', 'ra2_lamp_body', F, 'examination lamp', *pd.rod((lx, ly-.035, lz), (lx, ly, lz), r, 24)))
    out.append(pd.element(ASM, 'Exam_Lamp', 'RA2_Lamp_Face', 'ra2_tasklight', F, 'examination lamp face', *pd.rod((lx, ly, lz), (lx, ly+.004, lz), r-.02, 24)))
    # Medical stowage front (its face toward the aisle at -Z): drawer lines, the red-cross mark and the label.
    st = P['Medical_Stowage']; zf = st['min'][2]; (x0, y0, _), (x1, y1, _) = st['min'], st['max']; g = q['drawer_gap_m']
    nr, nc = q['drawer_rows'], q['drawer_cols']
    for i in range(1, nr):
        y = y0+(y1-y0)*i/nr
        out.append(slab(f'RA2_Drawer_Row_{i}', 'Medical', 'ra2_drawer_line', F, 'drawer joint', (x0+.02, y-g/2, zf-d), (x1-.02, y+g/2, zf)))
    for j in range(1, nc):
        x = x0+(x1-x0)*j/nc
        out.append(slab(f'RA2_Drawer_Col_{j}', 'Medical', 'ra2_drawer_line', F, 'drawer joint', (x-g/2, y0+.02, zf-d), (x+g/2, y1-.02, zf)))
    L, W = q['cross_m']; xc, ycr = x0+(x1-x0)/(2*nc), (y0+y1)/2
    out.append(slab('RA2_Cross_Field', 'Medical', 'ra2_cross_field', ART, 'medical mark field', (xc-L/2-.03, ycr-L/2-.03, zf-d), (xc+L/2+.03, ycr+L/2+.03, zf)))
    out.append(slab('RA2_Cross_H', 'Medical', 'ra2_cross', ART, 'red cross (medical stowage)', (xc-L/2, ycr-W/2, zf-2*d*.66), (xc+L/2, ycr+W/2, zf-d)))
    out.append(slab('RA2_Cross_V', 'Medical', 'ra2_cross', ART, 'red cross (medical stowage)', (xc-W/2, ycr-L/2, zf-2*d*.66), (xc+W/2, ycr-W/2, zf-d)))
    out.append(slab('RA2_Cross_V2', 'Medical', 'ra2_cross', ART, 'red cross (medical stowage)', (xc-W/2, ycr+W/2, zf-2*d*.66), (xc+W/2, ycr+L/2, zf-d)))
    out.append(lettering(ASM, 'Medical', 'RA2_Medical_Label', 'xf_mark', 'stowage label', 'MEDICAL', ((x0+x1)/2+.25, y1-.08, zf-d), X, (0.0, -1.0, 0.0), q['label_h_m']))
    # Tool walls (Lab_Bench, Workbench): the wall face toward the bench at +Z; a shadow board per tool and the tool on a tether.
    for bench in ('Lab_Bench', 'Workbench'):
        wall = P[f'{bench}.Tool_Wall']; zw = wall['max'][2]; shelf = P[f'{bench}.Shelf']
        out.append(slab(f'RA2_{bench}_Shadow_Board', f'Tools_{bench}', 'ra2_board', F, 'shadow board', (wall['min'][0]+.03, shelf['max'][1]+.03, zw),
                        (wall['max'][0]-.03, P[f'{bench}.Top']['min'][1]-.03, zw+d)))
        sx0, sx1, sz1, sy = shelf['min'][0], shelf['max'][0], shelf['max'][2], shelf['max'][1]; (lw, lh), nb = q['bench_lamp_m'], q['bins']
        out.append(slab(f'RA2_{bench}_Lamp_Body', f'Lamp_{bench}', 'ra2_lamp_body', F, 'bench lamp under the shelf', (sx0+.05, sy, sz1-lw-.02), (sx1-.05, sy+lh, sz1-.02)))
        out.append(slab(f'RA2_{bench}_Lamp', f'Lamp_{bench}', 'ra2_tasklight', F, 'bench lamp face', (sx0+.07, sy+lh, sz1-lw-.01), (sx1-.07, sy+lh+.003, sz1-.03)))
        by = shelf['min'][1]; bp = (sx1-sx0-.10)/nb; (_, bh, bd) = q['bin_m']
        for j in range(nb):
            xa = sx0+.05+j*bp
            out.append(slab(f'RA2_{bench}_Bin_{j+1}', f'Tools_{bench}', ('ra2_bin', 'ra2_bin_blue')[j % 2], F, 'parts bin', (xa+.006, by-bh, sz1-bd-.02), (xa+bp-.006, by, sz1-.02), .006))
            out.append(slab(f'RA2_{bench}_Bin_Tab_{j+1}', f'Tools_{bench}', 'ra2_cross_field', ART, 'parts bin label', (xa+bp/2-.03, by-bh*.45, sz1-.02), (xa+bp/2+.03, by-bh*.2, sz1-.02+d)))
        xs0, xs1 = wall['min'][0]+.08, wall['max'][0]-.08; n = len(q['tools']); y = q['tool_y_m']
        for j, (tool, w, h) in enumerate(q['tools']):
            xc = xs0+(xs1-xs0)*(j+.5)/n; lo_y, hi_y = y-h/2, y+h/2
            if hi_y > shelf['min'][1]-.01 and lo_y < shelf['max'][1]+.01:
                lo_y, hi_y = shelf['max'][1]+.02, shelf['max'][1]+.02+h
            td = q['tool_d_m']
            out.append(pd.element(ASM, f'Tools_{bench}', f'RA2_{bench}_Shadow_{tool}', 'ra2_shadow', ART, f'{tool} silhouette on the shadow board',
                                  *joined(tool_solids(tool, xc, lo_y, hi_y, zw+d, d*.6))))
            out.append(pd.element(ASM, f'Tools_{bench}', f'RA2_{bench}_Tool_{tool}', 'ra2_tool', F, f'{tool} (held on its silhouette)',
                                  *joined(tool_solids(tool, xc+.010, lo_y-.008, hi_y-.008, zw+td, .016))))
            a, b = (xc, lo_y-.005, zw+d), (xc, lo_y-.005, zw+td+.01)
            out.append(pd.element(ASM, f'Tools_{bench}', f'RA2_{bench}_Tether_{tool}', 'ra2_tether', F, 'tool tether', *pd.rod(a, b, q['tether_r_m'], 6)))
        out.append(slab(f'RA2_{bench}_Maint_Tag', f'Tools_{bench}', 'safety_orange', ART, 'Bolt-Sworn maintenance tag (last calibration card)', (xs1-.10, -1.95, zw), (xs1-.02, -1.84, zw+d)))
    # S05 workshop and fabrication (2026-10-31): a contained fabrication cell on the workbench (sealed cabinet, window and glove ports facing
    # the aisle) recirculating through a HEPA / carbon filter box beside it; spares are made here, never an open process in the cabin.
    top = P['Workbench.Top']; yb = top['min'][1]; (x0, x1), (z0, z1), h = q['fab_x_m'], q['fab_z_m'], q['fab_h_m']; wt = q['fab_wall_m']
    out.append(slab('RA2_Fab_Cell', 'Fab', 'ra2_fab_body', F, 'contained fabrication cell (sealed cabinet: printer / mill, PROTOTYPE)', (x0, yb-h, z0), (x1, yb, z1), .01))
    out.append(slab('RA2_Fab_Window', 'Fab', 'ra2_fab_window', F, 'cell window', (x0+.06, yb-h+.05, z1), (x1-.06, yb-h*.45, z1+d)))
    for k, xg in enumerate((x0+(x1-x0)*.3, x0+(x1-x0)*.7)):
        a, b = (xg, yb-h*.25, z1), (xg, yb-h*.25, z1+.02)
        out.append(pd.element(ASM, 'Fab', f'RA2_Fab_Glove_Port_{k+1}', 'ra2_fab_glove', F, 'glove port', *pd.rod(a, b, q['fab_glove_r_m'], 16)))
    (f0, f1), fh = q['filter_x_m'], q['filter_h_m']
    out.append(slab('RA2_Fab_Filter', 'Fab', 'ra2_fab_body', F, 'HEPA / carbon filter box: the cell recirculates through it', (f0, yb-fh, z0+.05), (f1, yb, z1-.05), .01))
    out.append(slab('RA2_Fab_Filter_Band', 'Fab', 'service_ochre', F, 'filter cartridge access cover', (f0+.03, yb-fh+.04, z1-.05), (f1-.03, yb-.04, z1-.05+d)))
    duct_y = yb-h*.6
    out.append(pd.element(ASM, 'Fab', 'RA2_Fab_Duct', 'ra2_fab_glove', F, 'cell to filter duct', *pd.rod((x0, duct_y, (z0+z1)/2), (f1, duct_y, (z0+z1)/2), wt, 12)))
    out.append(lettering(ASM, 'Fab', 'RA2_Fab_Label', 'xf_mark', 'cell label', 'FAB CELL - CONTAINED', ((x0+x1)/2, yb-h+.025, z1+d), FACING_AISLE, (0.0, -1.0, 0.0), q['label_h_m']*.8))
    out.append(lettering(ASM, 'Fab', 'RA2_Fab_Filter_Label', 'xf_mark', 'filter label', 'HEPA / C', ((f0+f1)/2, yb-fh+.02, z1-.05+d), FACING_AISLE, (0.0, -1.0, 0.0), q['label_h_m']*.7))
    return out


def work_check(s, els):
    """Every element off the aisle, access strips, through-passage and landing well (decals may stand decal_m proud of a face into them)
    and not inside a whitebox part."""
    import sector_whitebox as sw
    q = pd.params(s, PACK); fails = []; P = parts(s); V = {c['name']: c for c in sw.clear_volumes(s, FUNCTION)}
    over = lambda lo, hi, a, b, tol: all(lo[k] < b[k]-tol and hi[k] > a[k]+tol for k in range(3))
    for e in els:
        if 'text' in e:
            continue
        lo = [min(p[k] for p in e['vs']) for k in range(3)]; hi = [max(p[k] for p in e['vs']) for k in range(3)]
        thin = min(hi[k]-lo[k] for k in range(3)) <= q['decal_m']*1.4+1e-6
        hit = [n for n, v in V.items() if over(lo, hi, v['min'], v['max'], (q['decal_m']*1.4 if thin else 0)+1e-6)]
        if hit:
            fails.append(f"{e['name']}: in clear volume {hit[:2]}")
        hit = [n for n, p in P.items() if over(lo, hi, p['min'], p['max'], 2e-3)]
        if hit:
            fails.append(f"{e['name']}: inside {hit[:2]}")
    return fails


pd.CHECKS[ASM] = work_check
