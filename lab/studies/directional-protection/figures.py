"""Figures for DPA-1, drawn from results/dpa1.json and the production part list (no Blender). SVG, white surface.

engine_end_section.svg   one Fiji engine, meridional half section from the drawn parts; the L4 assembly, its stroke, both plume cones
ship_modes.svg           the whole ship, upper half: Brow, EYE, Lance, blades, rings, engines, plumes, candidate turrets and stern Lance,
                         dust direction per attitude and the observation exclusion cone
braking_exposure.svg     expected breaching grains on the braking leading faces, LOW to HIGH, against the 0.1 design rule
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))

INK, INK2, GRID, STRUCT, SURF = '#191919', '#666666', '#e5e5e5', '#9a9a9a', '#ffffff'
NARROW, WIDE = '#257de0', '#f47230'          # categorical slots 1 and 2 (dataviz reference palette)
FONT = 'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"'


def esc(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(title)}" {FONT}>'
            f'<title>{esc(title)}</title><rect width="{w}" height="{h}" fill="{SURF}"/>{body}</svg>\n')


def text(x, y, t, size=12, fill=INK, anchor='start', weight='normal'):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{esc(t)}</text>'


# ---------- engine end ----------------------------------------------------------------------------------------------------------------
def engine_end(out):
    import fiji_crown as fc
    import spec as spec_mod
    import vertex_engine as ve
    s = spec_mod.load()[0]
    parts = fc.parts(s)
    W, H = 900, 520
    x0, x1, r1 = -45.0, -8.0, 16.0                     # engine frame window (x aft to the left)
    L, T, PW, PH = 60, 60, 800, 400
    X = lambda x: L + (x - x0) / (x1 - x0) * PW
    Y = lambda r: T + PH - r / r1 * PH
    k = PW / (x1 - x0)
    b = []
    for gx in range(-45, -7, 5):
        b.append(f'<line x1="{X(gx):.1f}" y1="{T}" x2="{X(gx):.1f}" y2="{T + PH}" stroke="{GRID}"/>' + text(X(gx), T + PH + 16, f'{gx}', 10, INK2, 'middle'))
    for gr in range(0, 17, 4):
        b.append(f'<line x1="{L}" y1="{Y(gr):.1f}" x2="{L + PW}" y2="{Y(gr):.1f}" stroke="{GRID}"/>' + text(L - 6, Y(gr) + 4, f'{gr}', 10, INK2, 'end'))
    b.append(text(L + PW / 2, T + PH + 34, 'engine axis x (m, engine frame; exhaust leaves to the left)', 11, INK2, 'middle'))
    b.append(text(18, T + PH / 2, 'r (m)', 11, INK2, 'middle'))
    l4 = out['engine']['l4']
    stroke = out['stroke']['forward_stroke_coil_m']
    # plumes from the L4 plane, both modes, to the window edge
    xe, r0 = l4['x_aft'], out['assumptions']['plume_r0_m']['value']
    for th, col, lab in ((out['assumptions']['theta_wide_deg']['value'], WIDE, 'wide'), (out['assumptions']['theta_narrow_deg']['value'], NARROW, 'narrow')):
        r_end = r0 + (xe - x0) * math.tan(math.radians(th))
        b.append(f'<polygon points="{X(xe):.1f},{Y(0):.1f} {X(xe):.1f},{Y(r0):.1f} {X(x0):.1f},{Y(min(r_end, r1)):.1f} {X(x0):.1f},{Y(0):.1f}" '
                 f'fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-width="2"/>')
    for p in parts:
        mov = p['name'].startswith(('VTX_L4_', 'VTX_Loop_Seat_L4'))
        col = WIDE if mov else STRUCT
        sw = 2 if mov else 1
        sh = p['shape']
        if sh in ('torus', 'torus_section'):
            b.append(f'<circle cx="{X(p["x"]):.1f}" cy="{Y(p["R"]):.1f}" r="{max(p["a"] * k, 1.2):.1f}" fill="{col if mov else "none"}" '
                     f'fill-opacity="{0.35 if mov else 0}" stroke="{col}" stroke-width="{sw}"/>')
        elif sh == 'revolve':
            pts = ' '.join(f'{X(x):.1f},{Y(r):.1f}' for x, r in p['profile'])
            b.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}"/>')
        elif sh == 'tube':
            pts = ' '.join(f'{X(q[0]):.1f},{Y(math.hypot(q[1], q[2])):.1f}' for q in p['points'])
            b.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-opacity="{1 if mov else 0.6}"/>')
        elif sh == 'box':
            c, sz = p['center'], p['size']
            rr = math.hypot(c[1], c[2])
            b.append(f'<rect x="{X(c[0] - sz[0] / 2):.1f}" y="{Y(rr + sz[1] / 2):.1f}" width="{sz[0] * k:.1f}" height="{sz[1] * k:.1f}" fill="none" '
                     f'stroke="{col}" stroke-width="{sw}"/>')
    # stroke arrow
    ya = Y(l4['r_out'] + 1.4)
    b.append(f'<line x1="{X(l4["x_aft"] + 0.3):.1f}" y1="{ya:.1f}" x2="{X(l4["x_aft"] + 0.3 + stroke):.1f}" y2="{ya:.1f}" stroke="{INK}" stroke-width="2" '
             'marker-end="url(#a)"/>')
    b.append(text(X(l4['x_aft']) - 4, ya - 8, f'X1 retract toward L3: up to {stroke:.2f} m (0.10 m clearance)', 11, INK, 'start'))
    b.append(text(X(l4['x_aft']) - 6, Y(l4['r_out'] + 2.6), f'L4 assembly, {l4["parts"]} parts (moving)', 11, INK, 'end', 'bold'))
    st = out['engine']['loops']
    for lp in st[:3]:
        b.append(text(X(lp['x']), Y(lp['r']) - 14, lp['name'], 10, INK2, 'middle'))
    b.append(text(X(x0) + 6, Y(7.6), 'wide plume, 30 deg (CANDIDATE)', 11, INK, 'start'))
    b.append(text(X(x0) + 6, Y(r0 + (xe - x0) * math.tan(math.radians(10))) - 6, 'narrow plume, 10 deg (CANDIDATE)', 11, INK, 'start'))
    b.append(text(X(-9.2), Y(14.5), f'aft envelope left: {out["stroke"]["aft_stroke_within_envelope_m"]:.2f} m (390 m)', 10, INK2, 'end'))
    defs = (f'<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="{INK}"/></marker></defs>')
    head = text(L, 26, 'Fiji engine aft end: the L4 collimating-loop assembly and the two plume modes', 15, INK, 'start', 'bold')
    head += text(L, 44, 'Drawn from fiji_crown.parts (main). Grey: fixed parts. Orange outline: the parts that would translate. Plume angles are '
                 'screening values, not a field solve.', 11, INK2)
    return svg(W, H, defs + head + ''.join(b), 'Fiji engine aft end with the L4 assembly and plume modes')


# ---------- whole ship -------------------------------------------------------------------------------------------------------------------
def ship(out):
    g = out['ship']
    W, H = 1100, 560
    x0, x1, r1 = -320.0, 205.0, 72.0
    L, T, PW, PH = 50, 70, 1010, 420
    X = lambda x: L + (x - x0) / (x1 - x0) * PW
    Y = lambda r: T + PH - r / r1 * PH
    b = []
    for gx in range(-300, 201, 50):
        b.append(f'<line x1="{X(gx):.1f}" y1="{T}" x2="{X(gx):.1f}" y2="{T + PH}" stroke="{GRID}"/>' + text(X(gx), T + PH + 16, f'{gx}', 10, INK2, 'middle'))
    for gr in (0, 20, 40, 60):
        b.append(f'<line x1="{L}" y1="{Y(gr):.1f}" x2="{L + PW}" y2="{Y(gr):.1f}" stroke="{GRID}"/>' + text(L - 6, Y(gr) + 4, f'{gr}', 10, INK2, 'end'))
    b.append(text(L + PW / 2, T + PH + 34, 'ship x (m, +X bow); r (m) from the ship axis, upper half; engines and turrets drawn at their 45 deg azimuth', 11, INK2, 'middle'))
    line = lambda a, c, col=STRUCT, w=1.5, dash='': (f'<line x1="{X(a[0]):.1f}" y1="{Y(a[1]):.1f}" x2="{X(c[0]):.1f}" y2="{Y(c[1]):.1f}" stroke="{col}" '
                                                     f'stroke-width="{w}"{" stroke-dasharray=" + chr(34) + dash + chr(34) if dash else ""}/>')
    bl = g['blades']; br = g['brow']
    # body, blades (with the R3 chamfer), rings, Brow, Lance
    b.append(f'<rect x="{X(-168):.1f}" y="{Y(6.5):.1f}" width="{X(br["rim_aft_x"]) - X(-168):.1f}" height="{Y(0) - Y(6.5):.1f}" fill="#f2f2f2" stroke="{STRUCT}"/>')
    hx = bl['hot_aft_x']; ch = bl['chamfer_m']
    pts = [(hx, bl['r_root']), (hx + ch, bl['r_outer']), (106.45, bl['r_outer']), (106.45, bl['r_root'])]
    b.append('<polygon points="' + ' '.join(f'{X(a):.1f},{Y(r):.1f}' for a, r in pts) + f'" fill="#f7f7f7" stroke="{STRUCT}"/>')
    b.append(text(X(-60), Y(22), 'radiator blades (r 6.5-37 m, R3 chamfer)', 10, INK2, 'middle'))
    for rx in g['rings']['x']:
        b.append(f'<rect x="{X(rx - 2):.1f}" y="{Y(30):.1f}" width="{X(rx + 2) - X(rx - 2):.1f}" height="{Y(28) - Y(30):.1f}" fill="{STRUCT}"/>')
    b.append(text(X(67), Y(31.5), 'rings r 30', 10, INK2, 'middle'))
    b.append(f'<polygon points="{X(br["rim_aft_x"]):.1f},{Y(45):.1f} {X(br["face_x"]):.1f},{Y(7.4):.1f} {X(br["face_x"]):.1f},{Y(0):.1f} '
             f'{X(br["rim_aft_x"] - 0.5):.1f},{Y(0):.1f}" fill="#e9e9e9" stroke="{INK2}"/>')
    b.append(line((g['lance']['root_x'], 0.6), (g['lance']['tip_x'], 0.2), INK2, 3))
    b.append(text(X(br['face_x']) + 4, Y(47), 'Brow r 45', 10, INK2))
    # EYE wells, released (filled) and candidate turrets (orange)
    e = g['eye']
    b.append(f'<circle cx="{X(e["x"]):.1f}" cy="{Y(e["r"]):.1f}" r="4" fill="{NARROW}"/>')
    b.append(text(X(e['x']) - 8, Y(e['r']) + 4, 'EYE wells (released)', 10, INK, 'end'))
    a = out['assumptions']
    sx = br['rim_aft_x'] - a['eye_stow_dx_m']['value']
    b.append(f'<circle cx="{X(sx):.1f}" cy="{Y(a["eye_stow_r_m"]["value"]):.1f}" r="4" fill="none" stroke="{WIDE}" stroke-width="2"/>')
    b.append(f'<circle cx="{X(sx):.1f}" cy="{Y(a["eye_deploy_r_m"]["value"]):.1f}" r="4" fill="{WIDE}"/>')
    b.append(line((sx, a['eye_stow_r_m']['value']), (sx, a['eye_deploy_r_m']['value']), WIDE, 1.5, '3 3'))
    b.append(text(X(sx) - 8, Y(a['eye_deploy_r_m']['value']) - 8, 'E1 turret deployed r 47.5 / stowed r 39', 10, INK, 'end'))
    # engines (N1 at 45 deg, axis canted 2 deg outward), L4 and plumes
    en = g['engines'][0]
    front = (-167.84, 24.0); ex = (en['exit'][0], en['exit_r'])
    re_ = g['engine_envelope_r']
    b.append(f'<polygon points="{X(front[0]):.1f},{Y(front[1] + re_ * 0.5):.1f} {X(ex[0]):.1f},{Y(ex[1] + re_):.1f} {X(ex[0]):.1f},{Y(ex[1] - re_):.1f} '
             f'{X(front[0]):.1f},{Y(front[1] - re_ * 0.5):.1f}" fill="#eeeeee" stroke="{INK2}"/>')
    b.append(f'<rect x="{X(en["l4_aft_x"]):.1f}" y="{Y(ex[1] + 10.6):.1f}" width="{X(ex[0] + 1.3) - X(en["l4_aft_x"]):.1f}" height="{Y(ex[1] + 9.2) - Y(ex[1] + 10.6):.1f}" fill="{WIDE}"/>')
    b.append(text(X(ex[0]) + 2, Y(ex[1] + 13.5), 'L4', 10, INK, 'start', 'bold'))
    r0 = a['plume_r0_m']['value']; cant = math.radians(g['cant_deg'])
    xa = en['l4_aft_x']
    for th, col in ((a['theta_wide_deg']['value'], WIDE), (a['theta_narrow_deg']['value'], NARROW)):
        t = math.tan(math.radians(th)); dz = xa - x0
        up = min(ex[1] + r0 + dz * (t + math.tan(cant)), r1); lo = max(ex[1] - r0 - dz * (t - math.tan(cant)), 0)
        b.append(f'<polygon points="{X(xa):.1f},{Y(ex[1] + r0):.1f} {X(x0):.1f},{Y(up):.1f} {X(x0):.1f},{Y(lo):.1f} {X(xa):.1f},{Y(ex[1] - r0):.1f}" '
                 f'fill="{col}" fill-opacity="0.12" stroke="{col}" stroke-width="2"/>')
    b.append(text(X(-300), Y(64), 'wide 30 deg', 11, INK, 'start'))
    b.append(text(X(-300), Y(36), 'narrow 10 deg', 11, INK, 'start'))
    # stern lance
    lt = xa - a['stern_lance_beyond_exit_m']['value']
    b.append(line((-179.2, 0.5), (lt, 0.5), WIDE, 4))
    b.append(text(X(lt) - 4, Y(3.2), 'L1 stern Lance (deployed)', 10, INK, 'end'))
    # aft line of sight of the stowed turret along the velocity (braking): enters the nearest plume downstream
    z_in = out['observation']['modes']['NARROW']['aft_line_enters_plume_m']
    b.append(line((sx, a['eye_stow_r_m']['value']), (xa - z_in, a['eye_stow_r_m']['value']), INK2, 1, '2 4'))
    b.append(text(X(-20), Y(a['eye_stow_r_m']['value']) - 5, 'E1 aft line of sight (braking): clears blades and engines, enters the plumes downstream', 10, INK2, 'middle'))
    # dust direction arrows
    b.append(f'<defs><marker id="d" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M0,0 L9,4.5 L0,9 z" fill="{INK}"/></marker></defs>')
    b.append(f'<line x1="{X(203):.1f}" y1="{Y(56):.1f}" x2="{X(150):.1f}" y2="{Y(56):.1f}" stroke="{INK}" stroke-width="2" marker-end="url(#d)"/>')
    b.append(text(X(203), Y(60), 'bow first (accelerate, coast): dust from +X', 11, INK, 'end'))
    b.append(f'<line x1="{X(-318):.1f}" y1="{Y(70):.1f}" x2="{X(-268):.1f}" y2="{Y(70):.1f}" stroke="{INK}" stroke-width="2" marker-end="url(#d)"/>')
    b.append(text(X(-262), Y(69), 'engine first (braking): dust and velocity from -X; exhaust also leaves to -X', 11, INK, 'start'))
    head = text(L, 26, 'Directional protection candidate on the released ship: what leads in each attitude', 15, INK, 'start', 'bold')
    head += text(L, 44, 'Geometry from the production modules and baseline fingerprint. Blue: released. Orange: DPA-1 candidates (X1 wide plume, E1 '
                 'turrets, L1 stern Lance). Not production geometry.', 11, INK2)
    return svg(W, H, head + ''.join(b), 'Ship elevation with directional protection candidates')


# ---------- braking exposure chart ------------------------------------------------------------------------------------------------------
def exposure(out):
    rows = []
    legs = [('outbound', 'nominal'), ('outbound, wide plume', 'wide_braking'), ('outbound, engine out', 'engine_out_pair'),
            ('inbound to 1 AU', 'inbound'), ('inbound, wide plume', 'inbound_wide_braking'), ('inbound, engine out', 'inbound_engine_out_pair')]
    for lab, key in legs:
        for face, fl in (('engine fronts', 'engine_fronts'), ('stern disc', 'stern_disc')):
            v = {c: out['dust'][c]['legs'][key][fl]['events'] for c in ('LOW', 'NOMINAL', 'HIGH')}
            rows.append((f'{lab}: {face}', v))
    W, H = 760, 110 + 26 * len(rows) + 60
    L, T, PW = 250, 100, 470
    lo, hi = -2, 7
    X = lambda v: L + (math.log10(max(v, 10 ** lo)) - lo) / (hi - lo) * PW
    b = []
    for e in range(lo, hi + 1):
        b.append(f'<line x1="{X(10 ** e):.1f}" y1="{T - 6}" x2="{X(10 ** e):.1f}" y2="{T + 26 * len(rows)}" stroke="{GRID}"/>')
        lab = {-2: '0.01', -1: '0.1', 0: '1', 1: '10', 2: '100', 3: '1k', 4: '10k', 5: '100k', 6: '1M', 7: '10M'}[e]
        b.append(text(X(10 ** e), T + 26 * len(rows) + 16, lab, 10, INK2, 'middle'))
    tgt = out['dust']['NOMINAL']['target_events']
    b.append(f'<line x1="{X(tgt):.1f}" y1="{T - 10}" x2="{X(tgt):.1f}" y2="{T + 26 * len(rows)}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="4 3"/>')
    b.append(text(X(tgt) + 4, T - 12, 'design rule 0.1', 10, INK))
    for i, (lab, v) in enumerate(rows):
        y = T + 26 * i + 13
        b.append(text(L - 10, y + 4, lab, 11, INK, 'end'))
        b.append(f'<line x1="{X(v["LOW"]):.1f}" y1="{y:.1f}" x2="{X(v["HIGH"]):.1f}" y2="{y:.1f}" stroke="{NARROW}" stroke-width="2" stroke-linecap="round"/>')
        b.append(f'<circle cx="{X(v["NOMINAL"]):.1f}" cy="{y:.1f}" r="5" fill="{NARROW}" stroke="{SURF}" stroke-width="2"><title>{esc(lab)}: '
                 f'LOW {v["LOW"]:.3g}, NOMINAL {v["NOMINAL"]:.3g}, HIGH {v["HIGH"]:.3g}</title></circle>')
        b.append(text(X(v['HIGH']) + 6, y + 4, f'{v["NOMINAL"]:.3g}', 10, INK2))
    b.append(text(L + PW / 2, T + 26 * len(rows) + 34, 'expected grains above the 5 mm failure energy in one braking burn (log scale)', 11, INK2, 'middle'))
    head = text(20, 26, 'Braking engine first: expected breaching grains, no plume or field credit', 15, INK, 'start', 'bold')
    head += text(20, 44, 'Dot: NOMINAL environment; line: LOW to HIGH (literature envelopes, not probabilities). Single 0.016 c leg on the Fiji rating; '
                 'dust-impacts rules.', 11, INK2)
    head += text(20, 60, 'Bare 5 mm faces (PROTOTYPE thickness). Outbound ends at 324 AU, inbound at 1 AU through the Kuiper belt.', 11, INK2)
    return svg(W, H, head + ''.join(b), 'Braking exposure of the engine fronts and stern disc')


def write_all(out, folder):
    folder = Path(folder); folder.mkdir(exist_ok=True)
    (folder / 'engine_end_section.svg').write_text(engine_end(out))
    (folder / 'ship_modes.svg').write_text(ship(out))
    (folder / 'braking_exposure.svg').write_text(exposure(out))
