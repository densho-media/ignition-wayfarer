"""Detail pack ra1_berths (docs/MODULES.md): RA1.BRT, the S8b Z3 cultural pass of ring A sector 1 (HABITATION).

Built in the sector frame (+X axial, +Y radially outward = down in spin, +Z tangential; deck at y 0) into WF_DETAIL_RA1_BRT.blend, which
WF_HABITAT links at the sector instance (1, 1). The whitebox berths stay as they are; this pack dresses them: a mattress, a pillow at the
head (fore) end and a sleep-restraint strap on every platform, a privacy curtain on a rail across every berth mouth (the aisle side for
berths 1-3, the aft end above the footboard for berths 4-6) drawn back to the foot in pleats, a mended blanket folded over the foot half
with a towel on it, a pocket strip and a pressed garden leaf on the berth's outer wall, two hand loops by the mouth, a stencilled berth
number and a free/taken slide on each platform edge, and the hygiene cubicle's door skin with its label. The six berths are equal and
none names or colours an owner. Owned with
data/detail/ra1_berths.toml.
"""
from functools import partial
import production_detail as pd

lettering = partial(pd.lettering, curve_steps=3)

PACK = 'ra1_berths'
ASM = 'RA1.BRT'
FUNCTION = 'HABITATION'
X, DOWN, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
BUNKS = 6


def parts(s):
    import habitat_interior as hi
    import sector_whitebox as sw
    return {f"{b['name']}.{p['part']}" if p['part'] else b['name']: p for b in hi.zones(s, FUNCTION) for p in sw.shapes(s, b)}


def spaces(s):
    import sector_whitebox as sw
    return {c['name']: c for c in sw.clear_volumes(s, FUNCTION)}


def slab(name, family, material, cls, fn, lo, hi, bevel=0.0):
    c = tuple((lo[k]+hi[k])/2 for k in range(3)); size = tuple(hi[k]-lo[k] for k in range(3))
    vs, fs = pd.box(c, (X, DOWN, Z), size)
    return pd.element(ASM, family, name, material, cls, fn, vs, fs, bevel=bevel)


def pleated(run, a0, a1, across, top, bottom, thickness, depth, pitch):
    """A curtain hanging from top to bottom along axis run (0 or 2) between a0 and a1, folded depth deep about across; closed solid."""
    n = max(2*round(abs(a1-a0)/pitch), 4); vs, fs = [], []
    for k in range(n+1):
        a = a0+(a1-a0)*k/n; c = across+(depth if k % 2 else -depth)
        for y in (top, bottom):
            for d in (-thickness/2, thickness/2):
                p = [0.0, y, 0.0]; p[run] = a; p[2-run] = c+d; vs.append(tuple(p))
    for k in range(n):
        i, j = 4*k, 4*k+4
        fs += [(i, i+2, j+2, j), (i+1, j+1, j+3, i+3), (i, j, j+1, i+1), (i+2, i+3, j+3, j+2)]
    fs += [(0, 1, 3, 2), (4*n, 4*n+2, 4*n+3, 4*n+1)]
    return vs, (fs if (a1 > a0) == (run == 0) else [f[::-1] for f in fs])


def pressed_leaf(centre, length, width, thickness):
    """A pointed leaf lying along +X on the wall plane at centre, thickness toward -Z; closed solid."""
    x, y, z = centre
    rim = [(-length/2, 0.0), (-length*.22, -width*.42), (length*.08, -width/2), (length/2, 0.0), (length*.08, width/2), (-length*.22, width*.42)]
    n = len(rim); vs = [(x+a, y+b, z) for a, b in rim]+[(x+a, y+b, z-thickness) for a, b in rim]
    return vs, [tuple(range(n)), tuple(reversed(range(n, 2*n)))]+[(k, k+n, (k+1) % n+n, (k+1) % n) for k in range(n)]


@pd.builder(ASM)
def berth_elements(s):
    q = pd.params(s, PACK); P = parts(s); V = spaces(s); out = []; F = 'ENGINEERING_FLEXIBLE'; ART = 'ARTISTIC'
    d = q['decal_m']
    for k in range(1, BUNKS+1):
        sp = V[f'Bunk_{k}_Space']; (x0, y0, z0), (x1, y1, z1) = sp['min'], sp['max']; fam = f'Berth_{k}'
        top = P[f'Bunk_{k}.Platform']['min'][1]; m = q['mattress_inset_m']; mt = q['mattress_m']
        out.append(slab(f'RA1_Mattress_{k}', fam, 'ra1_mattress', ART, 'berth mattress', (x0+m, top-mt, z0+m), (x1-m, top, z1-m), .01))
        pl, ph, pw = q['pillow_m']; zc = (z0+z1)/2
        out.append(slab(f'RA1_Pillow_{k}', fam, 'ra1_linen', ART, 'pillow', (x1-m-pl, top-mt-ph, zc-pw/2), (x1-m-.02, top-mt, zc+pw/2), .015))
        xs = x1-m-q['strap_x_m']; sw_, st = q['strap_w_m'], q['strap_t_m']
        out.append(slab(f'RA1_Sleep_Strap_{k}', fam, 'ra1_strap', F, 'sleep-restraint strap (burn and spin transients)', (xs-sw_/2, top-mt-st, z0+m), (xs+sw_/2, top-mt, z1-m)))
        lid = P[f'Bunk_{k}.Lid']['max'][1]; yr = lid+q['rail_drop_m']; ct, r = q['curtain_t_m'], q['rail_r_m']
        foot = P.get(f'Bunk_{k}.Footboard')
        if foot is None:                         # berths 1-3: the mouth faces the aisle (-Z), between the end panels
            zm = (P[f'Bunk_{k}.Lid']['min'][2]+z0)/2
            a, b = (x0, yr, zm), (x1, yr, zm)
            out.append(pd.element(ASM, fam, f'RA1_Curtain_Rail_{k}', 'ra1_rail', F, 'curtain rail across the berth mouth', *pd.rod(a, b, r)))
            out.append(pd.element(ASM, fam, f'RA1_Curtain_{k}', 'ra1_curtain', ART, 'privacy curtain, drawn to the foot',
                                  *pleated(0, x0, x0+(x1-x0)*q['curtain_open'][k-1], zm, yr+r, top-.01, ct, q['pleat_m'][0], q['pleat_m'][1])))
            plat = P[f'Bunk_{k}.Platform']; tw, th = q['slide_m']; ze = plat['min'][2]; ys = plat['min'][1]+.025
            out.append(slab(f'RA1_Slide_Taken_{k}', fam, 'ra1_strap', F, 'free/taken slide: the open half of the slot', (x1-.05-tw, ys, ze-d), (x1-.05-tw/2, ys+th, ze)))
            out.append(slab(f'RA1_Slide_Free_{k}', fam, 'ra1_linen', F, 'free/taken slide: the slider, standing at free', (x1-.05-tw/2, ys, ze-d), (x1-.05, ys+th, ze)))
            out.append(lettering(ASM, 'Berth_Numbers', f'RA1_Berth_Number_{k}', 'xf_mark', 'berth number', f'A1-{k}', (x0+.20, (plat['min'][1]+plat['max'][1])/2, ze-d),
                                    X, (0.0, -1.0, 0.0), q['number_h_m']))
        else:                                    # berths 4-6: the mouth is the aft end above the footboard
            xm = (foot['min'][0]+x0)/2; zo = P[f'Bunk_{k}.Panel_Outer']['min'][2]
            a, b = (xm, yr, z0), (xm, yr, zo)
            out.append(pd.element(ASM, fam, f'RA1_Curtain_Rail_{k}', 'ra1_rail', F, 'curtain rail across the berth mouth', *pd.rod(a, b, r)))
            out.append(pd.element(ASM, fam, f'RA1_Curtain_{k}', 'ra1_curtain', ART, 'privacy curtain, drawn to the outer wall',
                                  *pleated(2, zo-(zo-z0)*q['curtain_open'][k-1], zo, xm, yr+r, foot['min'][1]-.01, ct, q['pleat_m'][0], q['pleat_m'][1])))
            tw, th = q['slide_m']; xf = foot['min'][0]; ys = foot['min'][1]+.03
            out.append(slab(f'RA1_Slide_Taken_{k}', fam, 'ra1_strap', F, 'free/taken slide: the open half of the slot', (xf-d, ys, zo-.06-tw), (xf, ys+th, zo-.06-tw/2)))
            out.append(slab(f'RA1_Slide_Free_{k}', fam, 'ra1_linen', F, 'free/taken slide: the slider, standing at free', (xf-d, ys, zo-.06-tw/2), (xf, ys+th, zo-.06)))
            out.append(lettering(ASM, 'Berth_Numbers', f'RA1_Berth_Number_{k}', 'xf_mark', 'berth number', f'A1-{k}', (xf-d, (foot['min'][1]+foot['max'][1])/2+.03, z0+.25),
                                    (0.0, 0.0, -1.0), (0.0, -1.0, 0.0), q['number_h_m']))
        pw_, ph_ = q['leaf_card_m']; zw = z1; yc = (y0+y1)/2
        bt = q['blanket_m']; xb = x0+m+(x1-x0)*q['blanket_share']
        out.append(slab(f'RA1_Blanket_{k}', fam, 'ra1_blanket', ART, 'blanket over the foot half', (x0+m+.01, top-mt-bt, z0+m+.01), (xb, top-mt, z1-m-.01), .008))
        out.append(slab(f'RA1_Blanket_Fold_{k}', fam, 'ra1_hem', ART, 'woven blanket hem', (xb-.14, top-mt-2*bt, z0+m+.01), (xb, top-mt-bt, z1-m-.01), .008))
        pa, pb = q['patch_m']; xq = xb-.14-.10-pa; zq = zc+.12
        out.append(slab(f'RA1_Blanket_Patch_{k}', fam, 'ra1_hem', ART, 'mended place on the blanket', (xq, top-mt-bt-d, zq), (xq+pa, top-mt-bt, zq+pb)))
        ta, th_, tc = q['towel_m']; xt = x0+m+.05
        out.append(slab(f'RA1_Towel_{k}', fam, 'ra1_linen', ART, 'folded towel, laid ready for whoever comes', (xt, top-mt-bt-th_, zc-tc/2), (xt+ta, top-mt-bt, zc+tc/2), .012))
        px, py, pz = q['pocket_m']; xp = x1-q['pocket_x_m']
        out.append(slab(f'RA1_Pocket_Back_{k}', fam, 'ra1_strap', F, 'pocket strip on the berth wall', (xp-3*px-.03, yc-py/2-.03, zw-.004), (xp+.03, yc+py/2+.02, zw)))
        for j in range(3):
            xa = xp-(j+1)*px
            out.append(slab(f'RA1_Pocket_{k}_{j+1}', fam, 'ra1_pocket', F, 'pocket', (xa+.008, yc-py/2, zw-pz), (xa+px-.008, yc+py/2, zw-.004), .006))
        out.append(slab(f'RA1_Book_{k}', fam, 'ra1_hem', ART, 'shared book in the pocket', (xp-px+.03, yc-py/2-.07, zw-pz+.012), (xp-.03, yc-py/2, zw-.012)))
        out.append(slab(f'RA1_Tablet_{k}', fam, 'ra1_tablet', ART, 'tablet in the pocket', (xp-3*px+.03, yc-py/2-.05, zw-.026), (xp-2*px-.02, yc-py/2, zw-.014)))
        for j, xh in enumerate(q['loop_x_m'], 1):
            out.append(slab(f'RA1_Hand_Loop_{k}_{j}', fam, 'ra1_loop', F, 'hand loop on the berth wall', (x0+xh, yc-.09, zw-.022), (x0+xh+.03, yc+.09, zw-.016)))
            for e, yh in enumerate((yc-.09, yc+.07)):
                out.append(slab(f'RA1_Hand_Loop_{k}_{j}_End_{e+1}', fam, 'ra1_loop', F, 'hand loop anchor', (x0+xh, yh, zw-.016), (x0+xh+.03, yh+.02, zw)))
        out.append(slab(f'RA1_Leaf_Card_{k}', fam, 'ra1_paper', ART, 'card on the berth wall', (x1-.45-pw_, yc-ph_/2, zw-d), (x1-.45, yc+ph_/2, zw)))
        out.append(pd.element(ASM, fam, f'RA1_Pressed_Leaf_{k}', 'ra1_pressed_leaf', ART, 'pressed leaf from the garden', *pressed_leaf((x1-.45-pw_/2, yc, zw-d), *q['leaf_m'], d/2)))
    # Hygiene cubicle: a door skin on its aisle face with a recessed pull and its label.
    h = P['Hygiene']; zf = h['max'][2]; i = q['door_inset_m']; x0, x1 = h['min'][0]+i, h['max'][0]-i
    out.append(slab('RA1_Hygiene_Door', 'Hygiene', 'ra1_door', F, 'hygiene cubicle door skin', (x0, h['min'][1]+i, zf), (x1, -.02, zf+d), .001))
    out.append(slab('RA1_Hygiene_Pull', 'Hygiene', 'ra1_rail', F, 'recessed door pull', (x0+.04, -1.15, zf+d), (x0+.06, -.95, zf+2*d*.66)))
    out.append(lettering(ASM, 'Hygiene', 'RA1_Hygiene_Label', 'xf_mark', 'cubicle label', 'HYGIENE', ((x0+x1)/2, -1.75, zf+2*d), (-1.0, 0.0, 0.0),
                            (0.0, -1.0, 0.0), q['door_label_h_m']))
    return out


def berth_check(s, els):
    """Every element off the aisle, access strips, through-passage and landing well (decals may stand decal_m proud of a face into them),
    not inside a whitebox part, and inside a berth's own volume only within space_margin_m of its walls or platform."""
    q = pd.params(s, PACK); fails = []; P = parts(s); V = spaces(s)
    over = lambda lo, hi, a, b, tol: all(lo[k] < b[k]-tol and hi[k] > a[k]+tol for k in range(3))
    for e in els:
        if 'text' in e:
            continue
        lo = [min(p[k] for p in e['vs']) for k in range(3)]; hi = [max(p[k] for p in e['vs']) for k in range(3)]
        thin = min(hi[k]-lo[k] for k in range(3)) <= q['decal_m']*1.4+1e-6
        for n, v in V.items():
            if not over(lo, hi, v['min'], v['max'], (q['decal_m']*1.4 if thin else 0)+1e-6):
                continue
            if n.startswith('Bunk_') and n.endswith('_Space') and e['family'] == f"Berth_{n.split('_')[1]}":
                # inside its own berth: must hug a boundary (platform below, walls) within the margin
                gap = min(min(hi[k]-v['min'][k], v['max'][k]-lo[k]) for k in range(3))
                if gap > q['space_margin_m']+1e-9:
                    fails.append(f"{e['name']}: {gap:.3f} m into {n}")
                continue
            fails.append(f"{e['name']}: in clear volume {n}")
        hit = [n for n, p in P.items() if over(lo, hi, p['min'], p['max'], 2e-3)]
        if hit:
            fails.append(f"{e['name']}: inside {hit[:2]}")
    return fails


pd.CHECKS[ASM] = berth_check
