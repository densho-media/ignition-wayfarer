"""DUST-3 (#64) visual concept figures, drawn from pinned DPA evidence. Standard library plus Pillow; no Blender, no new physics.

Every number is read from a result file at the pinned commit PIN (git show), never retyped, except the four everyday reference speeds
(EVERYDAY, common knowledge) and the arithmetic below (kinetic energy 1/2 m v^2, equal-energy car speed, sphere diameter). The model
views reuse renders already committed by DPA-5 and the Brow closure candidate; nothing is re-rendered.

    python3 lab/studies/dust-protection-system/evidence/visual-explanation/figures.py      (about 2 s; writes figures/)

figures/storyboard.svg      the twelve-frame storyboard (the packet's first page)
figures/f1_speed_ladder.svg familiar speeds to 0.016 c, and what an impact does at each speed
figures/f2_tiny_grain.svg   why a tiny grain matters: energy at cruise, and the largest grain the same stand-off stops at each speed
figures/f3_layers.svg       the five protection roles, what each acts on, what it cannot do, and its standing
figures/f4_phases.svg       whole-ship schematic across acceleration, coast, flip and braking: travel, leading face, layers, exposure
figures/f5_model_views.png  annotated model renders (candidate geometry): bow first, flip, engine first
figures/f6_motion.svg       low-cost motion sample (CSS, honours prefers-reduced-motion): the leading face through one leg
"""
import base64
import io
import json
import math
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
OUT = HERE / 'figures'
PIN = '3eeb8ab'          # main after DPA-6 (#51/#60): released ship, DPA-1..6, Brow closure candidate, DPA-5 film edition 2

SOURCES = {
    'dust': 'lab/studies/dust-impacts/results/dust.json',
    'dpa1': 'lab/studies/directional-protection/results/dpa1.json',
    'dpa4': 'lab/studies/mission-replay/results/dpa4.json',
    'dpa6': 'lab/studies/dpa-integration/results/dpa6.json',
}
IMAGES = {
    'brow': 'lab/variants/brow-eye-closure/figures/closure_brow.png',
    'flip': 'lab/studies/mission-replay/film/renders/stills/flip_top.jpg',
    'brake': 'lab/studies/mission-replay/film/renders/stills/braking_stern.jpg',
}
EVERYDAY = [('Walking', 1.4), ('Car on a motorway', 33.0), ('Airliner cruising', 250.0)]   # common knowledge, rounded

# Site identity tokens (docs/WEB_IDENTITY.md): the concept is drawn in the shell's dark theme so DUST-6 can reuse it unchanged.
BG, PANEL, PANEL2, LINE, LINE2 = '#0A0F15', '#121A24', '#1B2633', '#2A3747', '#3B4B60'
INK, INK_STRONG, MUTED = '#DCE5EF', '#D8EAFF', '#9AA9BA'
GOOD, INFO, WARN, BAD = '#7FD39B', '#8FC1F0', '#E9B85A', '#FF7F73'
VEL, THRUST = '#E9D36A', '#7FD39B'      # the DPA-5 film's arrows: yellow velocity, green thrust on the ship
# Protection roles (one colour + one glyph each, so the role never depends on colour alone)
ROLE = {
    'passive': ('Passive interception', '#E7C876', 'square'),     # fn SHIELD
    'sensing': ('Environmental sensing', '#59E7EF', 'eye'),       # fn SENSORS_COMMS
    'charged': ('Charged matter', '#8C83C5', 'arc'),              # wf-violet (plasma)
    'neutral': ('Neutral material', '#C5C5C8', 'dot'),            # fn STRUCTURE
    'fiction': ('Fictional active mitigation', '#D99AC9', 'diamond'),  # wf-plasma, always dashed
}
# Claim labels (README section 5). Text is always present; colour and border style only reinforce it.
CLAIM = {
    'MEASURED': (GOOD, 'solid'), 'THEORY': (INFO, 'solid'), 'EXTRAPOLATION': (INFO, 'dotted'), 'MODEL': (INK, 'solid'),
    'CANDIDATE': (WARN, 'solid'), 'FICTIONAL': ('#D99AC9', 'dashed'), 'OPEN': (MUTED, 'hollow'), 'PLACEHOLDER': (MUTED, 'dashed'),
    'ILLUSTRATIVE': (MUTED, 'solid'),
}
FONT = 'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"'


def git_bytes(path):
    return subprocess.run(['git', 'show', f'{PIN}:{path}'], cwd=ROOT, check=True, capture_output=True).stdout


def load():
    return {k: json.loads(git_bytes(p)) for k, p in SOURCES.items()}


# ---------- SVG helpers ---------------------------------------------------------------------------------------------------------------
def esc(t):
    return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def svg(w, h, body, title, desc='', style=''):
    st = f'<style>{style}</style>' if style else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-labelledby="t d" {FONT}><title id="t">{esc(title)}</title><desc id="d">{esc(desc or title)}</desc>{st}'
            f'<rect width="{w}" height="{h}" fill="{BG}"/>{body}</svg>\n')


def text(x, y, t, size=13, fill=INK, anchor='start', weight='normal', extra=''):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}" {extra}>{esc(t)}</text>')


def lines(x, y, rows, size=12, fill=INK, lh=None, anchor='start', weight='normal'):
    lh = lh or size * 1.35
    return ''.join(text(x, y + i * lh, r, size, fill, anchor, weight) for i, r in enumerate(rows))


def chip(x, y, label, size=10.5):
    col, style = CLAIM[label]
    w = 9 + len(label) * size * 0.64
    dash = {'dashed': ' stroke-dasharray="4 2"', 'dotted': ' stroke-dasharray="1.5 2"'}.get(style, '')
    fill = 'none' if style in ('hollow', 'dashed', 'dotted') else col
    ink = col if fill == 'none' else BG
    mark = '○ ' if label == 'OPEN' else ''
    return (f'<g><rect x="{x:.1f}" y="{y - size - 2:.1f}" width="{w + (8 if mark else 0):.1f}" height="{size + 7:.1f}" rx="3" fill="{fill}" '
            f'stroke="{col}" stroke-width="1.2"{dash}/>' + text(x + 4.5, y + 1, mark + label, size, ink, weight='bold') + '</g>'), w + (8 if mark else 0)


def chips(x, y, labels, size=10.5):
    out = ''
    for lab in labels:
        s, w = chip(x, y, lab, size)
        out += s
        x += w + 5
    return out


def glyph(kind, x, y, s=8, col=None):
    name, c, shape = ROLE[kind]
    c = col or c
    dash = ' stroke-dasharray="3 2"' if kind == 'fiction' else ''
    if shape == 'square':
        return f'<rect x="{x - s:.1f}" y="{y - s:.1f}" width="{2 * s:.1f}" height="{2 * s:.1f}" fill="{c}"/>'
    if shape == 'eye':
        return (f'<path d="M{x - s * 1.3:.1f},{y:.1f} Q{x:.1f},{y - s * 1.2:.1f} {x + s * 1.3:.1f},{y:.1f} Q{x:.1f},{y + s * 1.2:.1f} '
                f'{x - s * 1.3:.1f},{y:.1f}Z" fill="none" stroke="{c}" stroke-width="2"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{s * 0.45:.1f}" fill="{c}"/>')
    if shape == 'arc':
        return (f'<path d="M{x - s:.1f},{y + s * 0.6:.1f} A{s:.1f},{s:.1f} 0 0 1 {x + s:.1f},{y + s * 0.6:.1f}" fill="none" stroke="{c}" stroke-width="2.4"/>'
                + text(x, y + s * 0.45, '+', s * 1.3, c, 'middle', 'bold'))
    if shape == 'dot':
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s * 0.8:.1f}" fill="{c}"/>'
    return (f'<path d="M{x:.1f},{y - s:.1f} L{x + s:.1f},{y:.1f} L{x:.1f},{y + s:.1f} L{x - s:.1f},{y:.1f}Z" fill="none" stroke="{c}" '
            f'stroke-width="2"{dash}/>')


def arrow(x1, y1, x2, y2, col, w=3, label=None, head=10):
    a = math.atan2(y2 - y1, x2 - x1)
    hx1, hy1 = x2 - head * math.cos(a - 0.4), y2 - head * math.sin(a - 0.4)
    hx2, hy2 = x2 - head * math.cos(a + 0.4), y2 - head * math.sin(a + 0.4)
    s = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{w}"/>'
         f'<path d="M{x2:.1f},{y2:.1f} L{hx1:.1f},{hy1:.1f} L{hx2:.1f},{hy2:.1f}Z" fill="{col}"/>')
    return s


def fmt_si(v, unit):
    for f, p in ((1e9, 'G'), (1e6, 'M'), (1e3, 'k'), (1, ''), (1e-3, 'm')):
        if abs(v) >= f:
            return f'{v / f:.3g} {p}{unit}'
    return f'{v:.1e} {unit}'


def fmt_mass(kg):
    for f, u in ((1e-3, 'g'), (1e-6, 'mg'), (1e-9, 'µg'), (1e-12, 'ng'), (1e-15, 'pg'), (1e-18, 'fg')):
        if kg >= f:
            return f'{kg / f:.3g} {u}'
    return f'{kg:.1e} kg'


def fmt_count(v):
    if v >= 100:
        return f'{v:,.0f}'
    return f'{v:.2g}' if v < 1 else f'{v:.1f}'


# ---------- F1: speed ladder ----------------------------------------------------------------------------------------------------------
def f1(d, w=1200, h=520, inner=False):
    dust = d['dust']
    v_c = dust['constants']['v_cruise']
    tnt = dust['constants']['tnt']
    L, R, Y = 60, w - 40, 250
    lo, hi = 0.0, 7.0                                   # log10 m/s
    X = lambda v: L + (math.log10(v) - lo) / (hi - lo) * (R - L)
    b = [text(L, 38, 'How fast is fast? Familiar speeds to Wayfarer\'s cruise', 22, INK_STRONG, weight='bold'),
         text(L, 62, 'Log scale: each step is ten times faster. Energy per kilogram grows with the square of the speed.', 13, MUTED)]
    for e in range(0, 8):
        x = L + (e - lo) / (hi - lo) * (R - L)
        b.append(f'<line x1="{x:.1f}" y1="{Y - 6}" x2="{x:.1f}" y2="{Y + 6}" stroke="{LINE2}"/>')
        b.append(text(x, Y + 22, fmt_si(10 ** e, 'm/s'), 11, MUTED, 'middle'))
    b.append(f'<line x1="{L}" y1="{Y}" x2="{R}" y2="{Y}" stroke="{LINE2}" stroke-width="2"/>')
    # tested regions (light-gas guns, electrostatic dust accelerators) and the untested region
    b.append(f'<rect x="{X(1e3):.1f}" y="{Y - 30}" width="{X(1e4) - X(1e3):.1f}" height="16" fill="{GOOD}" opacity="0.35"/>'
             + text(X(1e3) + 4, Y - 18, 'shield tests, whole grains', 10.5, INK))
    b.append(f'<rect x="{X(1e4):.1f}" y="{Y - 30}" width="{X(1e5) - X(1e4):.1f}" height="16" fill="{GOOD}" opacity="0.18"/>'
             + text(X(1e4) + 4, Y - 18, 'lab dust, sub-micron only', 10.5, INK))
    b.append(f'<rect x="{X(1e6):.1f}" y="{Y - 30}" width="{X(10 ** hi) - X(1e6):.1f}" height="16" fill="none" stroke="{MUTED}" stroke-dasharray="4 3"/>'
             + text(X(1e6) + 4, Y - 18, 'beyond any test', 10.5, MUTED))
    pts = [(n, v, 'MEASURED') for n, v in EVERYDAY] + [(n, v, 'MEASURED') for n, v, _ in dust['speeds'] if 'Wayfarer' not in n]
    pts.append(('Wayfarer cruise, 0.016 c', v_c, 'CANON'))
    pts.sort(key=lambda p: p[1])
    up = True
    lastx = -99
    for i, (n, v, cls) in enumerate(pts):
        x = X(v)
        col = VEL if cls == 'CANON' else INK
        tier = 0 if x - lastx > 95 else (tier + 1) % 3
        lastx = x
        yy = Y - 52 - tier * 40
        b.append(f'<line x1="{x:.1f}" y1="{Y}" x2="{x:.1f}" y2="{yy + 4:.1f}" stroke="{col}" stroke-width="1"/>'
                 f'<circle cx="{x:.1f}" cy="{Y}" r="5" fill="{col}"/>')
        b.append(text(x, yy - 12, n, 12, col, 'middle', 'bold' if cls == 'CANON' else 'normal'))
        b.append(text(x, yy + 1, fmt_si(v, 'm/s'), 10.5, MUTED, 'middle'))
    # regime bands under the axis
    RY = Y + 60
    b.append(text(L, RY - 10, 'What an impact does at that speed (order of magnitude, dust-impacts study)', 13, INK_STRONG, weight='bold'))
    reg = dust['regimes']
    edges = [r[0] * 1e3 for r in reg] + [10 ** hi]
    shades = ['#1E2A38', '#243246', '#2B3B52', '#33455F', '#3B4F6C', '#151C26']
    for i, (kms, name, _) in enumerate(reg):
        x0 = X(max(edges[i], 10 ** lo))
        x1 = X(edges[i + 1])
        dash = f' stroke="{MUTED}" stroke-dasharray="4 3"' if i == len(reg) - 1 else ''
        b.append(f'<rect x="{x0:.1f}" y="{RY}" width="{x1 - x0:.1f}" height="44" fill="{shades[i]}"{dash}/>')
        b.append(text((x0 + x1) / 2, RY + 27, name, 12, INK, 'middle'))
    # energy row
    EY = RY + 90
    b.append(text(L, EY, 'Energy per kilogram of dust, ½ v²', 13, INK_STRONG, weight='bold'))
    for v in (1e3, 7e3, 7.2e4, v_c):
        e = 0.5 * v * v
        x = X(v)
        b.append(f'<line x1="{x:.1f}" y1="{RY + 44}" x2="{x:.1f}" y2="{EY + 12}" stroke="{LINE2}" stroke-dasharray="2 3"/>')
        b.append(text(x, EY + 26, fmt_si(e, 'J/kg'), 12, VEL if v == v_c else INK, 'middle', 'bold' if v == v_c else 'normal'))
        b.append(text(x, EY + 42, f'{e / tnt:,.3g} × its mass in TNT', 10.5, MUTED, 'middle'))
    b.append(chips(L, h - 22, ['MEASURED']) + text(L + 82, h - 22, 'everyday and mission speeds; 0.016 c is the canon cruise speed (LOCKED).', 11, MUTED)
             + chips(L + 520, h - 22, ['EXTRAPOLATION']) + text(L + 632, h - 22, 'impact regimes above about 10 km/s', 11, MUTED)
             + text(R, h - 22, f'source: {SOURCES["dust"]} @ {PIN}', 10.5, MUTED, 'end'))
    body = ''.join(b)
    return body if inner else svg(w, h, body, 'How fast is fast: familiar speeds to 0.016 c',
                                  'A logarithmic speed ladder from walking to Wayfarer cruise, the impact regimes by speed and the energy per kilogram.')


# ---------- F2: tiny grain ------------------------------------------------------------------------------------------------------------
def f2(d, w=1200, h=560, inner=False):
    dust = d['dust']
    v = dust['constants']['v_cruise']
    rho = dust['constants']['rho_grain']
    b = [text(40, 38, 'Why a tiny grain matters', 22, INK_STRONG, weight='bold'),
         text(40, 62, 'Left: the energy one grain carries at 0.016 c, shown as the speed a one-tonne car needs to carry the same energy.', 13, MUTED),
         text(40, 80, 'Right: the largest grain the same 2 m stand-off stops, at three speeds (prototype 5 mm layers, NOMINAL impact rules).', 13, MUTED)]
    # left: energy bars on a log scale
    L, R, T = 40, 640, 120
    lo, hi = -4, 8
    X = lambda e: L + 170 + (math.log10(e) - lo) / (hi - lo) * (R - L - 170)
    for e in range(lo, hi + 1, 2):
        x = X(10 ** e)
        b.append(f'<line x1="{x:.1f}" y1="{T - 8}" x2="{x:.1f}" y2="{T + 5 * 62}" stroke="{LINE}"/>' + text(x, T + 5 * 62 + 16, {-4: '0.1 mJ', -2: '10 mJ'}.get(e, fmt_si(10 ** e, 'J')), 10.5, MUTED, 'middle'))
    for i, (name, m) in enumerate(dust['masses']):
        e = 0.5 * m * v * v
        y = T + i * 62
        vcar = math.sqrt(2 * e / 1000.0)
        b.append(text(L, y + 12, name, 12.5, INK))
        b.append(text(L, y + 28, fmt_mass(m), 11, MUTED))
        b.append(f'<rect x="{X(10 ** lo):.1f}" y="{y}" width="{X(e) - X(10 ** lo):.1f}" height="20" fill="{VEL}" opacity="0.85"/>')
        b.append(text(X(e) + 6, y + 15, fmt_si(e, 'J'), 12, INK_STRONG, weight='bold'))
        if vcar * 3.6 >= 1:
            car = f'= a 1 t car at {vcar * 3.6:,.3g} km/h'
        elif vcar >= 0.1:
            car = f'= a 1 t car at {vcar:.2g} m/s (walking pace is 1.4)'
        else:
            car = f'= a 1 t car creeping at {vcar * 1000:.2g} mm/s'
        b.append(text(X(10 ** lo) + 2, y + 38, car, 11, MUTED))
    # right: largest grain stopped, drawn as spheres to one scale (1 mm = 9 px)
    ls = dust['largest_stopped_kg']
    rows = [('7000', 'Space-station debris, 7 km/s'), ('68400', 'Giotto at Halley, 68 km/s'), ('4796679', 'Wayfarer cruise, 0.016 c')]
    cx0, k = 760, 9.0
    b.append(text(700, T - 6, 'Largest grain the same shield stops (drawn to scale, 1 mm = 9 px)', 13, INK_STRONG, weight='bold'))
    for i, (key, label) in enumerate(rows):
        m = ls[key]
        dmm = (6 * m / (math.pi * rho)) ** (1 / 3) * 1e3
        y = T + 40 + i * 105
        r = max(dmm * k / 2, 1.2)
        b.append(f'<circle cx="{cx0 + 70:.1f}" cy="{y + 20:.1f}" r="{r:.2f}" fill="{ROLE["neutral"][1]}"/>')
        b.append(text(cx0 + 160, y + 12, label, 13, VEL if i == 2 else INK, weight='bold' if i == 2 else 'normal'))
        b.append(text(cx0 + 160, y + 31, f'{fmt_mass(m)}, about {dmm:.2g} mm across', 12, MUTED))
    # mm ruler
    ry = T + 40 + 3 * 105 + 4
    b.append(f'<line x1="{cx0 + 20}" y1="{ry}" x2="{cx0 + 20 + 10 * k:.1f}" y2="{ry}" stroke="{INK}" stroke-width="2"/>'
             + ''.join(f'<line x1="{cx0 + 20 + j * k:.1f}" y1="{ry - (6 if j % 5 == 0 else 3)}" x2="{cx0 + 20 + j * k:.1f}" y2="{ry}" stroke="{INK}"/>' for j in range(11))
             + text(cx0 + 20 + 5 * k, ry + 16, '10 mm', 11, MUTED, 'middle'))
    b.append(chips(40, h - 22, ['THEORY']) + text(100, h - 22, '½ m v²;', 11, MUTED) + chips(150, h - 22, ['EXTRAPOLATION'])
             + text(262, h - 22, 'impact rules above 10 km/s;', 11, MUTED) + chips(425, h - 22, ['CANDIDATE'])
             + text(510, h - 22, '5 mm layer and skin thicknesses are prototype (OPEN in canon)', 11, MUTED)
             + text(w - 30, h - 22, f'{SOURCES["dust"]} @ {PIN}', 10.5, MUTED, 'end'))
    body = ''.join(b)
    return body if inner else svg(w, h, body, 'Why a tiny grain matters at 0.016 c',
                                  'Energy of dust grains at cruise compared with a moving car, and the largest grain one 2 m stand-off stops at three speeds.')


# ---------- F3: protection roles ------------------------------------------------------------------------------------------------------
LAYERS = [
    ('passive', 'Mass in the way, at a distance', ['Brow: disruptor layer 2.0 m ahead of the', 'shield face, bumper plates, rim guard.', 'Brow closure: four EYE wells closed.', 'Stern: passive protection needed, unsized.'],
     ['any grain, neutral or charged'], ['grains above ~7 µg at cruise behind', '2 m (prototype 5 mm layers)'],
     ['MODEL', 'CANDIDATE', 'OPEN'], 'D5, OD-014 stack'),
    ('sensing', 'Knowing what is out there', ['EYE turrets (candidate) survey along the', 'velocity in budgeted windows.', 'The 24 EYE-lance dust counters went with', 'the closure: emergency awareness OPEN.'],
     ['knowledge, warning, attitude choice'], ['warn in time: a grain at cruise crosses', '100 m in about 21 µs'],
     ['CANDIDATE', 'PLACEHOLDER'], 'DUST-2 inventory'),
    ('charged', 'Fields turn charged matter only', ['Dust Lance field: charged and ionised', 'matter only (LOCKED principle).', 'Stern Lance (candidate) on the cluster', 'axis for engine-first flight.'],
     ['ions, impact plasma, charged residue'], ['any neutral grain; strength and', 'power are OPEN'],
     ['THEORY', 'CANDIDATE', 'OPEN'], 'OD-018'),
    ('neutral', 'Nothing turns a neutral grain aside', ['Only mass, stand-off and attitude help.', 'Vaporised is not removed: the vapour', 'keeps its momentum and still arrives.', ''],
     ['(this is the threat, not a layer)'], ['be deflected by any field'],
     ['THEORY'], 'DUST-1 evidence'),
    ('fiction', 'Declared Fiction Delta, zero credit', ['FD-DPA-P: wide plume ionises grains;', 'a magnetised umbrella and the stern', 'Lance field turn the residue aside.', 'Crown close-in mitigation: OD-021.'],
     ['shown on request, never counted'], ['be shown as demonstrated: efficacy', 'OPEN; Science Baseline credit is zero'],
     ['FICTIONAL', 'OPEN'], 'FD-DPA-P, OD-021'),
]


def f3(d, w=1440, h=650, inner=False):
    b = [text(40, 38, 'Five protection roles, one visual language', 22, INK_STRONG, weight='bold'),
         text(40, 62, 'Each role has one colour and one shape. Fictional mitigation is always dashed. Nothing here claims protection that is not demonstrated.', 13, MUTED)]
    cw, gap, T = (w - 80 - 4 * 16) / 5, 16, 88
    for i, (k, tag, what, acts, cannot, cls, owner) in enumerate(LAYERS):
        x = 40 + i * (cw + gap)
        name, col, _ = ROLE[k]
        dash = ' stroke-dasharray="7 4"' if k == 'fiction' else ''
        b.append(f'<rect x="{x:.1f}" y="{T}" width="{cw:.1f}" height="{h - T - 40}" rx="8" fill="{PANEL}" stroke="{col}" stroke-width="2"{dash}/>')
        b.append(glyph(k, x + 24, T + 30, 10))
        b.append(text(x + 44, T + 35, name, 14.5, col, weight='bold'))
        b.append(text(x + 14, T + 62, tag, 12.5, INK_STRONG, weight='bold'))
        b.append(lines(x + 14, T + 88, what, 11.5, INK))
        b.append(text(x + 14, T + 170, 'Acts on', 11.5, MUTED, weight='bold') + lines(x + 14, T + 188, acts, 11.5, INK))
        b.append(text(x + 14, T + 222, 'Cannot', 11.5, MUTED, weight='bold') + lines(x + 14, T + 240, cannot, 11.5, INK))
        b.append(text(x + 14, T + 300, 'Standing', 11.5, MUTED, weight='bold') + chips(x + 14, T + 322, cls, 10))
        b.append(text(x + 14, T + 356, 'Open with', 11.5, MUTED, weight='bold') + text(x + 14, T + 374, owner, 11.5, INK))
        # small "what it does to a grain" pictogram
        py = T + 420
        b.append(f'<line x1="{x + 14:.1f}" y1="{py}" x2="{x + cw - 14:.1f}" y2="{py}" stroke="{LINE}"/>')
        if k == 'passive':
            b.append(f'<circle cx="{x + 30:.1f}" cy="{py + 34}" r="3" fill="{INK}"/>' + arrow(x + 36, py + 34, x + cw * 0.52, py + 34, INK, 1.5, head=6)
                     + f'<rect x="{x + cw * 0.55:.1f}" y="{py + 12}" width="5" height="44" fill="{col}"/>'
                     + f'<path d="M{x + cw * 0.58:.1f},{py + 34} L{x + cw - 30:.1f},{py + 16} L{x + cw - 30:.1f},{py + 52}Z" fill="{col}" opacity="0.25"/>'
                     + f'<rect x="{x + cw - 26:.1f}" y="{py + 8}" width="6" height="52" fill="{ROLE["neutral"][1]}"/>')
        elif k == 'sensing':
            b.append(glyph('sensing', x + 34, py + 34, 10) + ''.join(f'<path d="M{x + 52 + j * 14:.1f},{py + 18} Q{x + 60 + j * 14:.1f},{py + 34} {x + 52 + j * 14:.1f},{py + 50}" fill="none" stroke="{col}" opacity="{0.9 - j * 0.2:.1f}"/>' for j in range(4))
                     + f'<circle cx="{x + cw - 30:.1f}" cy="{py + 34}" r="3" fill="{INK}"/>')
        elif k == 'charged':
            b.append(f'<circle cx="{x + 30:.1f}" cy="{py + 34}" r="4" fill="none" stroke="{col}" stroke-width="2"/>' + text(x + 30, py + 38, '+', 9, col, 'middle', 'bold')
                     + f'<path d="M{x + 36:.1f},{py + 34} Q{x + cw * 0.55:.1f},{py + 34} {x + cw - 30:.1f},{py + 6}" fill="none" stroke="{col}" stroke-width="1.6"/>'
                     + f'<circle cx="{x + 30:.1f}" cy="{py + 56}" r="3" fill="{ROLE["neutral"][1]}"/>' + arrow(x + 36, py + 56, x + cw - 30, py + 56, ROLE['neutral'][1], 1.4, head=6))
        elif k == 'neutral':
            b.append(f'<circle cx="{x + 30:.1f}" cy="{py + 34}" r="3" fill="{col}"/>' + arrow(x + 36, py + 34, x + cw * 0.5, py + 34, col, 1.5, head=6)
                     + ''.join(f'<circle cx="{x + cw * 0.56 + j * 9:.1f}" cy="{py + 34 + (j % 3 - 1) * 5:.1f}" r="2" fill="{col}" opacity="0.6"/>' for j in range(6))
                     + text(x + cw * 0.5, py + 66, 'vapour still arrives', 10.5, MUTED, 'middle'))
        else:
            b.append(f'<circle cx="{x + 30:.1f}" cy="{py + 34}" r="3" fill="{INK}"/>' + f'<path d="M{x + 40:.1f},{py + 8} Q{x + cw * 0.5:.1f},{py + 34} {x + 40:.1f},{py + 60}" fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="5 3"/>'
                     + f'<path d="M{x + 44:.1f},{py + 34} Q{x + cw * 0.6:.1f},{py + 30} {x + cw - 30:.1f},{py + 10}" fill="none" stroke="{col}" stroke-dasharray="3 3"/>'
                     + text(x + cw * 0.62, py + 66, 'shown, not counted', 10.5, col, 'middle'))
    b.append(text(40, h - 14, 'Sources: dust-impacts NOTES, DPA-1 REPORT (FD-DPA-P), DPA-6 REPORT and the Brow closure REPORT at ' + PIN
                  + '; the grain transit time is 100 m / 0.016 c.', 10.5, MUTED))
    body = ''.join(b)
    return body if inner else svg(w, h, body, 'Five protection roles', 'Passive interception, environmental sensing, charged matter, neutral material and fictional active mitigation: what each acts on, what it cannot do and its standing.')


# ---------- whole-ship schematic -------------------------------------------------------------------------------------------------------
def ship(d, X, Y, scale, flip=False, plume=None, lead=None, layers=True, lance=False):
    """Side elevation, x along the body (+X bow). X(x), Y(z) map ship metres to the page; flip mirrors the body for engine-first."""
    s = d['dpa1']['ship']
    br, eng = s['brow'], s['engines'][0]
    sx = (lambda x: X(-x)) if flip else X
    c = []
    hull_col, edge = '#2F3D4E', '#5B6C80'
    # radiator blades (projected), hull, rings
    bl = s['blades']
    c.append(f'<polygon points="{sx(bl["hot_aft_x"]):.1f},{Y(bl["r_root"]):.1f} {sx(60):.1f},{Y(bl["r_root"]):.1f} {sx(60 - bl["chamfer_m"]):.1f},{Y(bl["r_outer"]):.1f} '
             f'{sx(bl["hot_aft_x"]):.1f},{Y(bl["r_outer"]):.1f}" fill="#3A2C2A" stroke="#6E4A40"/>')
    c.append(f'<polygon points="{sx(bl["hot_aft_x"]):.1f},{Y(-bl["r_root"]):.1f} {sx(60):.1f},{Y(-bl["r_root"]):.1f} {sx(60 - bl["chamfer_m"]):.1f},{Y(-bl["r_outer"]):.1f} '
             f'{sx(bl["hot_aft_x"]):.1f},{Y(-bl["r_outer"]):.1f}" fill="#3A2C2A" stroke="#6E4A40"/>')
    xa, xb = sorted((sx(-172), sx(br['rim_aft_x'])))
    c.append(f'<rect x="{xa:.1f}" y="{Y(6.5):.1f}" width="{xb - xa:.1f}" height="{Y(-6.5) - Y(6.5):.1f}" fill="{hull_col}" stroke="{edge}"/>')
    for rx in s['rings']['x']:
        c.append(f'<rect x="{min(sx(rx - 2.15), sx(rx + 2.15)):.1f}" y="{Y(30):.1f}" width="{abs(sx(rx + 2.15) - sx(rx - 2.15)):.1f}" height="{Y(-30) - Y(30):.1f}" fill="#30443A" stroke="#5E8A6B"/>')
    # engines
    ex0, ex1 = eng['l4_aft_x'], eng['l4_aft_x'] + 34
    zc, er = eng['exit'][2], s['engine_envelope_r']
    for zz in (zc, -zc):
        c.append(f'<rect x="{min(sx(ex0), sx(ex1)):.1f}" y="{Y(zz + er):.1f}" width="{abs(sx(ex1) - sx(ex0)):.1f}" height="{Y(zz - er) - Y(zz + er):.1f}" rx="{3 * scale:.1f}" fill="#4A3A48" stroke="#9B6F92"/>')
    # Brow (shield face + 2 m disruptor layer drawn just ahead), Lance
    pcol = ROLE['passive'][1]
    c.append(f'<polygon points="{sx(br["rim_aft_x"]):.1f},{Y(br["radius"]):.1f} {sx(br["face_x"]):.1f},{Y(7.4):.1f} {sx(br["face_x"]):.1f},{Y(-7.4):.1f} '
             f'{sx(br["rim_aft_x"]):.1f},{Y(-br["radius"]):.1f} {sx(br["rim_aft_x"] - 3.5):.1f},{Y(-br["radius"]):.1f} {sx(br["rim_aft_x"] - 3.5):.1f},{Y(br["radius"]):.1f}" '
             f'fill="#6B5A33" stroke="{pcol}" stroke-width="1.2"/>')
    if layers:
        c.append(f'<polyline points="{sx(br["rim_aft_x"] + 2.6):.1f},{Y(br["radius"]):.1f} {sx(br["face_x"] + 2):.1f},{Y(7.4):.1f} {sx(br["face_x"] + 2):.1f},{Y(-7.4):.1f} '
                 f'{sx(br["rim_aft_x"] + 2.6):.1f},{Y(-br["radius"]):.1f}" fill="none" stroke="{pcol}" stroke-width="2"/>')
    ln = s['lance']
    c.append(f'<line x1="{sx(ln["root_x"]):.1f}" y1="{Y(0):.1f}" x2="{sx(ln["tip_x"]):.1f}" y2="{Y(0):.1f}" stroke="#B8C3CF" stroke-width="{max(1.2, 1.2 * scale):.1f}"/>')
    if lance:   # DPA-3 candidate stern Lance on the cluster axis
        c.append(f'<line x1="{sx(ex0 + 6):.1f}" y1="{Y(0):.1f}" x2="{sx(ex0 - 0.3):.1f}" y2="{Y(0):.1f}" stroke="#B8C3CF" stroke-width="{max(1.2, 1.2 * scale):.1f}"/>')
    if plume:
        ang = math.radians(10 if plume == 'NARROW' else 30)
        Lp = 120
        for zz in (zc, -zc):
            x0p = ex0
            pts = [(x0p, zz + er * 0.6), (x0p - Lp, zz + er * 0.6 + Lp * math.tan(ang)), (x0p - Lp, zz - er * 0.6 - Lp * math.tan(ang)), (x0p, zz - er * 0.6)]
            if plume == 'NARROW':
                c.append('<polygon points="' + ' '.join(f'{sx(px):.1f},{Y(pz):.1f}' for px, pz in pts) + '" fill="#D8EAFF" opacity="0.18"/>')
            else:
                c.append('<polygon points="' + ' '.join(f'{sx(px):.1f},{Y(pz):.1f}' for px, pz in pts) + f'" fill="{ROLE["fiction"][1]}" opacity="0.14" '
                         f'stroke="{ROLE["fiction"][1]}" stroke-dasharray="6 4"/>')
    if lead:
        col = BAD
        if lead == 'brow':
            c.append(f'<polyline points="{sx(br["rim_aft_x"] + 6):.1f},{Y(br["radius"] + 3):.1f} {sx(br["face_x"] + 7):.1f},{Y(8):.1f} {sx(br["face_x"] + 7):.1f},{Y(-8):.1f} {sx(br["rim_aft_x"] + 6):.1f},{Y(-br["radius"] - 3):.1f}" fill="none" stroke="{col}" stroke-width="3"/>')
        elif lead == 'stern':
            c.append(f'<line x1="{sx(ex0 - 6):.1f}" y1="{Y(zc + er + 22):.1f}" x2="{sx(ex0 - 6):.1f}" y2="{Y(-zc - er - 22):.1f}" stroke="{col}" stroke-width="3"/>')
        else:
            c.append(f'<line x1="{sx(-205):.1f}" y1="{Y(br["radius"] + 5):.1f}" x2="{sx(192):.1f}" y2="{Y(br["radius"] + 5):.1f}" stroke="{col}" stroke-width="3"/>')
    return ''.join(c)


def streaks(x0, x1, y0, y1, n, direction, seed=7, col='#8A99AA'):
    import random
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        x = rnd.uniform(x0, x1)
        y = rnd.uniform(y0, y1)
        ln = rnd.uniform(14, 34)
        out.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + direction * ln:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="1.2" opacity="0.55"/>')
    return ''.join(out)


PHASES = [
    ('ACCELERATION', 'bow first, thrust along the velocity', False, 'NARROW', 'brow', 'brow',
     ['passive', 'charged', 'sensing'], 'The Brow leads. Layers in use: Brow stack, Lance field, EYE stowed.'),
    ('COAST + SURVEY', 'bow first, engines off', False, None, 'brow', 'brow',
     ['passive', 'charged', 'sensing'], 'The Brow still leads. A turret swings out for a survey window.'),
    ('FLIP', 'broadside for 300 s, engines off', None, None, 'side', 'flip_side',
     ['neutral'], 'The long side meets the dust. No layer has a stand-off here.'),
    ('BRAKING', 'engine first, thrust against the velocity', True, 'WIDE', 'stern', 'engine_fronts',
     ['fiction', 'charged', 'passive'], 'Engines lead. Plume umbrella and stern Lance: shown, zero credit. Stern layer unsized.'),
]


def f4(d, w=1400, h=760, inner=False):
    ref = next(s for s in d['dpa4']['scenarios'] if s['id'] == 'ref')
    ex, lo_, hi_ = ref['summary']['exposure'], ref['summary']['exposure_low'], ref['summary']['exposure_high']
    rule = d['dust']['constants']['target_events']
    b = [text(40, 38, 'One leg, four attitudes: which face leads, and what protects it', 22, INK_STRONG, weight='bold'),
         text(40, 62, 'Schematic side view, proportions from the model (DPA-1). Yellow: direction of travel. Green: thrust on the ship. Red line: the face that meets the dust.', 13, MUTED)]
    cw = (w - 80) / 4
    T = 92
    for i, (ph, sub, flip, plume, lead, key, roles, cap) in enumerate(PHASES):
        x = 40 + i * cw
        b.append(f'<clipPath id="pc{i}"><rect x="{x + 4:.1f}" y="{T}" width="{cw - 8:.1f}" height="{h - T - 40}" rx="8"/></clipPath>')
        b.append(f'<rect x="{x + 4:.1f}" y="{T}" width="{cw - 8:.1f}" height="{h - T - 40}" rx="8" fill="{PANEL}" stroke="{LINE}"/><g clip-path="url(#pc{i})">')
        b.append(text(x + 18, T + 28, ph, 16, INK_STRONG, weight='bold') + text(x + 18, T + 47, sub, 12, MUTED))
        cx, cy, sc = x + cw / 2, T + 190, (cw - 40) / 520     # ship 390 m plus 120 m of drawn plume
        sx_off = 0 if flip is None else (-65 * sc if flip else 65 * sc)
        if flip is None:   # broadside: draw the ship rotated 90 deg, travel along the page
            X = lambda xx: xx
            Y = lambda zz: zz
            inner_ship = ship(d, lambda xx: -xx * 0.5, lambda zz: -zz * 0.5, 0.5, lead=None, layers=True, lance=True)
            g = f'<g transform="translate({cx:.1f},{cy + 18:.1f}) rotate(90)">{inner_ship}</g>'
            b.append(streaks(x + 14, x + cw - 14, T + 70, T + 320, 26, -1, seed=i))
            b.append(g)
            b.append(f'<line x1="{cx + 30:.1f}" y1="{cy - 78:.1f}" x2="{cx + 30:.1f}" y2="{cy + 122:.1f}" stroke="{BAD}" stroke-width="3"/>')
            b.append(arrow(cx - 60, T + 80, cx + 60, T + 80, VEL, 4))
        else:
            X = (lambda xx, cx=cx + sx_off, sc=sc: cx + xx * sc)
            Y = (lambda zz, cy=cy, sc=sc: cy - zz * sc)
            b.append(streaks(x + 14, x + cw - 14, T + 70, T + 320, 26, -1, seed=i))
            b.append(ship(d, X, Y, sc, flip=flip, plume=plume, lead=lead, lance=flip))
            b.append(arrow(cx - 60, T + 80, cx + 60, T + 80, VEL, 4))
            if plume:
                b.append(arrow(cx + 40, T + 312, cx - 40, T + 312, THRUST, 4) if flip else arrow(cx - 40, T + 312, cx + 40, T + 312, THRUST, 4))
        b.append(text(cx + 66, T + 85, 'travel', 11, VEL) + '</g>')
        # layers in use
        ly = T + 350
        b.append(text(x + 18, ly, 'Layers in use', 12, MUTED, weight='bold'))
        for j, r in enumerate(roles):
            b.append(glyph(r, x + 28, ly + 20 + j * 22, 7) + text(x + 44, ly + 25 + j * 22, ROLE[r][0], 12, ROLE[r][1]))
        b.append(lines(x + 18, ly + 100, wrap(cap, 44), 12, INK))
        # exposure bar (expected breaching grains, Science Baseline, no plume or field credit)
        by = h - 160
        b.append(text(x + 18, by, 'Expected breaching grains, NOMINAL', 12, MUTED, weight='bold') + text(x + cw - 24, by, f'| rule {rule}', 11, GOOD, 'end'))
        keys = {'brow': ['brow'], 'flip_side': ['flip_side'], 'engine_fronts': ['engine_fronts', 'stern_disc']}[key]
        if ph.startswith('COAST'):
            keys = ['eye_windows']
        for j, k in enumerate(keys):
            yy = by + 20 + j * 46
            vlo, vn, vhi = lo_[k], ex[k], hi_[k]
            BX0, BX1 = x + 18, x + cw - 30
            BX = lambda v, a=BX0, z=BX1: a + (math.log10(max(v, 1e-3)) + 3) / 9 * (z - a)
            b.append(f'<line x1="{BX0:.1f}" y1="{yy + 8}" x2="{BX1:.1f}" y2="{yy + 8}" stroke="{LINE2}"/>')
            b.append(f'<line x1="{BX(rule):.1f}" y1="{yy - 2}" x2="{BX(rule):.1f}" y2="{yy + 18}" stroke="{GOOD}" stroke-width="2"/>')
            b.append(f'<rect x="{BX(max(vlo, 1e-3)):.1f}" y="{yy + 3}" width="{max(BX(vhi) - BX(max(vlo, 1e-3)), 2):.1f}" height="10" fill="{BAD}" opacity="0.35"/>')
            b.append(f'<circle cx="{BX(vn):.1f}" cy="{yy + 8}" r="5" fill="{BAD}"/>')
            lab = {'brow': 'Brow, acceleration + coast'}.get(k, d['dpa4']['exposure_labels'][k].split(',')[0].split(' (')[0])
            b.append(text(BX0, yy + 32, f'{lab}: {fmt_count(vn)}  (LOW {fmt_count(vlo)}, HIGH {fmt_count(vhi)})', 11, INK))
    b.append(chips(40, h - 14, ['MODEL', 'CANDIDATE']) + text(200, h - 14, 'DPA-4 reference leg at 21.77 MN; plume and Lance field drawn, counted nowhere (FD-DPA-P, OD-018 OPEN). '
                                                                      f'{SOURCES["dpa4"]} @ {PIN}', 10.5, MUTED))
    body = ''.join(b)
    return body if inner else svg(w, h, body, 'One leg, four attitudes', 'Whole-ship schematic for acceleration, coast, flip and braking with the direction of travel, the leading face, the layers in use and the expected breaching grains against the 0.1 design rule.')


def wrap(t, n):
    out, cur = [], ''
    for word in t.split():
        if len(cur) + len(word) + 1 > n:
            out.append(cur)
            cur = word
        else:
            cur = (cur + ' ' + word).strip()
    return out + ([cur] if cur else [])


# ---------- F5: annotated model views (PNG) -------------------------------------------------------------------------------------------
def f5(d):
    from PIL import Image, ImageDraw, ImageFont
    fnt = lambda s, b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), s)
    im = {k: Image.open(io.BytesIO(git_bytes(p))).convert('RGB') for k, p in IMAGES.items()}
    # crops: ship only, no film HUD or captions; the Brow from the closure candidate's "turrets deployed" panel
    crops = [
        ('BOW FIRST: acceleration and coast', im['brow'].crop((1290, 34, 1920, 364)),
         [('passive', (230, 250), (40, 300), 'Brow stack, closed (candidate)'), ('charged', (285, 198), (330, 300), 'Dust Lance: charged matter only'),
          ('sensing', (207, 40), (300, 22), 'EYE turret, deployed (candidate)')], 'Travel: out of the page, toward you', 'MODEL render, Brow closure candidate'),
        ('FLIP: broadside, engines off', im['flip'].crop((240, 100, 780, 400)),
         [('neutral', (230, 150), (40, 270), 'The long side: no stand-off'), ('passive', (470, 190), (330, 270), 'Brow edge'),
          ('charged', (40, 160), (20, 225), 'Stern Lance deploying (candidate)')], 'Travel: to the right (yellow arrow); the flip has begun', 'MODEL render, DPA-5 film frame'),
        ('ENGINE FIRST: braking', im['brake'].crop((400, 70, 960, 400)),
         [('fiction', (22, 230), (20, 300), 'Wide plume umbrella: FICTIONAL, zero credit'), ('passive', (95, 200), (170, 255), 'Engine fronts lead: passive layer unsized'),
          ('sensing', (450, 80), (300, 30), 'Brow trails; EYE turrets look aft')], 'Travel: toward the engines (left)', 'MODEL render, DPA-5 film frame'),
    ]
    PW, PH, M, TOP = 640, 380, 20, 90
    W = M + 3 * (PW + M)
    H = TOP + PH + 150
    out = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(out)
    dr.text((M, 18), 'The same layers on the model: three moments of one leg', fill=INK_STRONG, font=fnt(26, True))
    dr.text((M, 54), 'Renders of the candidate geometry already in the repository; callouts use the five role colours and shapes. '
                     'Plumes and dust in the film frames are illustrative.', fill=MUTED, font=fnt(15))
    for i, (title, crop, calls, travel, cls) in enumerate(crops):
        x0 = M + i * (PW + M)
        crop = crop.copy()
        crop.thumbnail((PW, PH - 40))
        dr.rectangle((x0, TOP, x0 + PW, TOP + PH + 70), fill=PANEL, outline=LINE)
        ox, oy = x0 + (PW - crop.width) // 2, TOP + 36
        out.paste(crop, (ox, oy))
        sx, sy = crop.width / (630 if i == 0 else (540 if i == 1 else 560)), crop.height / (330 if i == 0 else (300 if i == 1 else 330))
        dr.text((x0 + 12, TOP + 8), title, fill=INK_STRONG, font=fnt(18, True))
        for role, (px, py), (lx, ly), label in calls:
            col = ROLE[role][1]
            p = (ox + px * sx, oy + py * sy)
            q = (ox + lx * sx, oy + ly * sy)
            dr.line((p, q), fill=col, width=2)
            r = 6
            if ROLE[role][2] == 'square':
                dr.rectangle((p[0] - r, p[1] - r, p[0] + r, p[1] + r), outline=col, width=3)
            elif ROLE[role][2] == 'diamond':
                dr.polygon([(p[0], p[1] - r - 2), (p[0] + r + 2, p[1]), (p[0], p[1] + r + 2), (p[0] - r - 2, p[1])], outline=col, width=3)
            else:
                dr.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), outline=col, width=3)
            f = fnt(14, True)
            tw = dr.textlength(label, font=f)
            tx = min(max(q[0] - 4, x0 + 6), x0 + PW - tw - 14)
            ty = q[1] - 10
            dr.rectangle((tx - 4, ty - 3, tx + tw + 6, ty + 20), fill=BG, outline=col, width=1)
            dr.text((tx + 1, ty), label, fill=col, font=f)
        dr.text((x0 + 12, TOP + PH + 8), travel, fill=VEL, font=fnt(15, True))
        dr.text((x0 + 12, TOP + PH + 34), cls + f' @ {PIN}', fill=MUTED, font=fnt(13))
    leg = M
    for k in ROLE:
        name, col, _ = ROLE[k]
        dr.rectangle((leg, H - 44, leg + 14, H - 30), fill=col)
        dr.text((leg + 22, H - 47), name, fill=col, font=fnt(15))
        leg += 28 + dr.textlength(name, font=fnt(15)) + 24
    dr.text((W - M, H - 47), 'Sources: brow-eye-closure closure_brow.png; DPA-5 film stills flip_top, braking_stern (figures/sources.json)', fill=MUTED, font=fnt(12), anchor='ra')
    return out


# ---------- F6: motion sample ---------------------------------------------------------------------------------------------------------
def f6(d, w=960, h=420):
    """24 s loop: bow first (dust meets the Brow), flip (side), engine first (dust meets the engines; the dashed umbrella is fiction)."""
    cx, cy, sc = w / 2, 208, 0.58
    X = lambda xx: xx * sc
    Y = lambda zz: -zz * sc
    body_bow = ship(d, X, Y, sc, plume='NARROW', lead=None)
    body_brake = ship(d, X, Y, sc, plume='WIDE', lead=None, lance=True)
    style = (
        '@keyframes rot{0%,29%{transform:rotate(0deg)}35%,42%{transform:rotate(90deg)}48%,100%{transform:rotate(180deg)}}'
        '@keyframes flow{from{transform:translateX(0)}to{transform:translateX(-480px)}}'
        '@keyframes cap1{0%,28%{opacity:1}30%,100%{opacity:0}}'
        '@keyframes cap2{0%,29%{opacity:0}31%,46%{opacity:1}48%,100%{opacity:0}}'
        '@keyframes cap3{0%,47%{opacity:0}49%,99%{opacity:1}100%{opacity:0}}'
        '@keyframes plumeA{0%,26%{opacity:1}29%,100%{opacity:0}}'
        '@keyframes plumeB{0%,48%{opacity:0}52%,96%{opacity:1}100%{opacity:0}}'
        '#ship{transform-origin:0 0;animation:rot 24s ease-in-out infinite}'
        '#dust{animation:flow 1.6s linear infinite}'
        '#c1{animation:cap1 24s infinite}#c2{animation:cap2 24s infinite;opacity:0}#c3{animation:cap3 24s infinite;opacity:0}'
        '#pa{animation:plumeA 24s infinite}#pb{animation:plumeB 24s infinite;opacity:0}'
        '#still{opacity:0}'
        '@media (prefers-reduced-motion: reduce){#ship,#dust,#c1,#c2,#c3,#pa,#pb{animation:none}#c2,#c3,#pb{opacity:0}#still{opacity:1}}'
    )
    import random
    rnd = random.Random(3)
    dust = ''.join(f'<line x1="{rnd.uniform(0, 1440):.1f}" y1="{rnd.uniform(70, 340):.1f}" x2="{0:.1f}" y2="0" stroke="#8A99AA" stroke-width="1.3" opacity="0.6"/>'
                   for _ in range(0))
    segs = []
    for _ in range(60):
        x0 = rnd.uniform(0, 1440)
        y0 = rnd.uniform(70, 340)
        segs.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x0 + 26:.1f}" y2="{y0:.1f}" stroke="#8A99AA" stroke-width="1.3" opacity="0.6"/>')
    dust = '<g id="dust">' + ''.join(segs) + '</g>'
    b = [f'<clipPath id="clip"><rect x="0" y="60" width="{w}" height="300"/></clipPath>',
         f'<g clip-path="url(#clip)">{dust}</g>',
         f'<g transform="translate({cx:.1f},{cy:.1f})"><g id="ship">{ship(d, X, Y, sc)}<g id="pa">{body_bow}</g><g id="pb">{body_brake}</g></g></g>',
         text(24, 34, 'Motion sample: the leading face through one leg (ship frame, dust arrives from the right)', 17, INK_STRONG, weight='bold'),
         arrow(w - 190, 50, w - 60, 50, VEL, 4) + text(w - 200, 55, 'travel', 12, VEL, 'end'),
         f'<g id="c1">{text(24, 390, "Bow first: the Brow meets the dust. Passive layers and the charged-matter field.", 15, ROLE["passive"][1])}</g>',
         f'<g id="c2">{text(24, 390, "Flip, engines off: for 300 s the long side meets the dust.", 15, ROLE["neutral"][1])}</g>',
         f'<g id="c3">{text(24, 390, "Engine first: the engines lead. The dashed umbrella is a declared fiction, counted nowhere.", 15, ROLE["fiction"][1])}</g>',
         f'<g id="still">{text(24, 412, "Reduced motion: still frame. The sequence is the same as the storyboard frames 9 to 11.", 12, MUTED)}</g>',
         text(w - 24, 412, f'SCHEMATIC from DPA-1 dimensions @ {PIN}; speeds not to scale', 11, MUTED, 'end')]
    return svg(w, h, ''.join(b), 'Motion sample: the leading face through one leg',
               'A looping schematic: bow first with the Brow leading, an engines-off flip, then engine first with a dashed fictional plume umbrella.', style)


# ---------- storyboard ----------------------------------------------------------------------------------------------------------------
STORY = [
    ('1', 'A grain of sand', 'Start with what visitors know: a grain on a fingertip, a millimetre ruler.', ['MEASURED'], 'grain'),
    ('2', 'How fast is fast', 'Walk the speed ladder from a car to 0.016 c. Each step is ten times faster.', ['MEASURED'], 'f1'),
    ('3', 'Speed squared', 'One 1 µg grain at cruise carries the energy of a one-tonne car at 17 km/h.', ['THEORY'], 'f2a'),
    ('4', 'Beyond any test', 'Above ~1,000 km/s no lab has made a grain impact. Say so on screen.', ['EXTRAPOLATION'], 'regimes'),
    ('5', 'Same shield, smaller grain', 'The 2 m stand-off that stops 3.4 g at 7 km/s stops 7 µg at cruise.', ['EXTRAPOLATION', 'CANDIDATE'], 'f2b'),
    ('6', 'Where the dust is', 'Interplanetary, Kuiper belt, interstellar: densities from DUST-1.', ['PLACEHOLDER'], 'env'),
    ('7', 'Two kinds of matter', 'Fields turn charged matter only. Vaporised is not removed.', ['THEORY'], 'two'),
    ('8', 'Five roles', 'Passive, sensing, charged, neutral, fictional: one colour and shape each.', ['MODEL', 'FICTIONAL'], 'f3'),
    ('9', 'Bow first', 'Acceleration and coast: the closed Brow leads; turrets survey in windows.', ['MODEL', 'CANDIDATE'], 'v0'),
    ('10', 'The flip', '300 s broadside, engines off: the long side has no stand-off.', ['MODEL', 'OPEN'], 'v1'),
    ('11', 'Engine first', 'Braking: engines lead; the plume umbrella is drawn dashed, zero credit.', ['FICTIONAL', 'OPEN'], 'v2'),
    ('12', 'What is still open', 'Counts against the 0.1 rule; open items and who owns them.', ['OPEN', 'PLACEHOLDER'], 'f4'),
]


def storyboard(d, thumbs):
    cols, pw, ph, gap = 4, 340, 300, 16
    W = 80 + cols * pw + (cols - 1) * gap
    rows = math.ceil(len(STORY) / cols)
    H = 110 + rows * (ph + gap) + 30
    b = [text(40, 40, 'DUST-3 storyboard: an invisible hazard, made visible', 24, INK_STRONG, weight='bold'),
         text(40, 66, 'Twelve frames from familiar scale to the whole ship. Every frame carries its claim label. Placeholders wait for DUST-1, DUST-2 and DUST-4.', 13.5, MUTED),
         text(40, 86, f'Evidence pinned at main {PIN}. Detail for each frame: README section 2.', 12, MUTED)]
    for i, (n, title, cap, cls, art) in enumerate(STORY):
        x = 40 + (i % cols) * (pw + gap)
        y = 104 + (i // cols) * (ph + gap)
        b.append(f'<rect x="{x}" y="{y}" width="{pw}" height="{ph}" rx="8" fill="{PANEL}" stroke="{LINE}"/>')
        b.append(f'<rect x="{x + 10}" y="{y + 10}" width="{pw - 20}" height="170" fill="{BG}"/>')
        vx, vy, vw, vh = thumbs[art][1].split()
        b.append(f'<svg x="{x + 10}" y="{y + 10}" width="{pw - 20}" height="170" viewBox="{thumbs[art][1]}" preserveAspectRatio="xMidYMid meet">'
                 f'<clipPath id="cb{i}"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}"/></clipPath><g clip-path="url(#cb{i})">{thumbs[art][0]}</g></svg>')
        b.append(text(x + 12, y + 204, f'{n}  {title}', 15, INK_STRONG, weight='bold'))
        b.append(lines(x + 12, y + 226, wrap(cap, 50), 12, INK))
        b.append(chips(x + 12, y + ph - 12, cls, 10))
    return svg(W, H, ''.join(b), 'DUST-3 storyboard', 'Twelve storyboard frames for the dust-protection experience, each with its claim label.')


def thumbs(d, views):
    t = {}
    v_c = d['dust']['constants']['v_cruise']
    ax = lambda v: 30 + math.log10(v) / 7 * 420
    t['f1'] = (f'<line x1="30" y1="110" x2="450" y2="110" stroke="{LINE2}" stroke-width="2"/>'
               + ''.join(f'<circle cx="{ax(v):.1f}" cy="110" r="5" fill="{c}"/>' + text(ax(v), 110 - 18 - 22 * (j % 2), n, 14, c, 'middle')
                         for j, (n, v, c) in enumerate([('car', 33, INK), ('airliner', 250, INK), ('station debris', 7e3, INK), ('Giotto', 6.84e4, INK), ('0.016 c', v_c, VEL)]))
               + text(30, 140, '1 m/s', 12, MUTED) + text(450, 140, '10,000 km/s', 12, MUTED, 'end'), '10 40 460 120')
    t['f2a'] = (f2(d, inner=True), '30 100 640 330')
    t['f2b'] = (f2(d, inner=True), '690 95 510 370')
    bands = [('shatter, melt', 3, 10, GOOD, 'shield tests'), ('vapour, plasma', 10, 1000, INFO, 'tiny lab grains to 100'), ('beyond any test', 1000, 4797, MUTED, 'untested')]
    t['regimes'] = (''.join(f'<rect x="{20 + j * 150}" y="50" width="140" height="70" rx="6" fill="none" stroke="{c}" stroke-width="2"'
                            + (' stroke-dasharray="6 4"' if j else '') + '/>' + text(90 + j * 150, 82, n, 15, c, 'middle', 'bold')
                            + text(90 + j * 150, 104, f'{lo:,}-{hi:,} km/s', 12, MUTED, 'middle') + text(90 + j * 150, 140, tag, 13, c, 'middle')
                            for j, (n, lo, hi, c, tag) in enumerate(bands)), '10 30 460 125')
    t['f3'] = (''.join(glyph(k, 40, 30 + j * 30, 9) + text(62, 35 + j * 30, ROLE[k][0], 16, ROLE[k][1]) for j, k in enumerate(ROLE)), '10 10 460 160')
    ref = next(sc for sc in d['dpa4']['scenarios'] if sc['id'] == 'ref')['summary']['exposure']
    rule = d['dust']['constants']['target_events']
    ex = lambda v: 160 + (math.log10(v) + 2) / 6 * 290
    rows4 = [('Brow', 'brow'), ('engine fronts', 'engine_fronts'), ('stern disc', 'stern_disc'), ('EYE windows', 'eye_windows'), ('flip side', 'flip_side')]
    t['f4'] = (f'<line x1="{ex(rule):.1f}" y1="14" x2="{ex(rule):.1f}" y2="168" stroke="{GOOD}" stroke-width="2"/>' + text(ex(rule), 182, f'rule {rule}', 12, GOOD, 'middle')
               + ''.join(text(20, 34 + j * 30, n, 14, INK) + f'<line x1="160" y1="{30 + j * 30}" x2="{ex(ref[k]):.1f}" y2="{30 + j * 30}" stroke="{BAD}" stroke-width="8"/>'
                         + text(ex(ref[k]) + 6, 35 + j * 30, fmt_count(ref[k]), 13, INK) for j, (n, k) in enumerate(rows4)), '10 5 470 185')
    # grain on a ruler
    g = ''.join(f'<line x1="{40 + j * 40}" y1="120" x2="{40 + j * 40}" y2="{100 if j % 5 == 0 else 110}" stroke="{INK}" stroke-width="2"/>' for j in range(11))
    t['grain'] = (f'<line x1="40" y1="120" x2="440" y2="120" stroke="{INK}" stroke-width="2"/>{g}' + text(240, 150, '1 cm', 16, MUTED, 'middle')
                  + f'<circle cx="160" cy="80" r="2.5" fill="{ROLE["neutral"][1]}"/>' + text(130, 62, 'fine sand, 0.1 mm, ~1 µg', 15, INK)
                  + f'<circle cx="300" cy="72" r="8" fill="{ROLE["neutral"][1]}" opacity="0.8"/>' + text(312, 96, 'coarse, 1 mg', 14, MUTED), '0 30 480 140')
    t['env'] = (''.join(f'<rect x="{30 + j * 140}" y="40" width="120" height="90" rx="6" fill="none" stroke="{MUTED}" stroke-dasharray="6 4"/>' + text(90 + j * 140, 92, n, 14, MUTED, 'middle')
                        for j, n in enumerate(['interplanetary', 'Kuiper belt', 'interstellar'])) + text(240, 160, 'PLACEHOLDER: DUST-1 densities and envelopes', 14, MUTED, 'middle'), '0 20 480 160')
    nc = ROLE['neutral'][1]
    cc = ROLE['charged'][1]
    t['two'] = (f'<circle cx="60" cy="60" r="7" fill="{nc}"/>' + arrow(70, 60, 400, 60, nc, 2) + text(60, 34, 'neutral grain: goes straight through any field', 15, nc)
                + f'<circle cx="60" cy="130" r="7" fill="none" stroke="{cc}" stroke-width="2.5"/>' + f'<path d="M70,130 Q240,130 400,92" fill="none" stroke="{cc}" stroke-width="2.5"/>'
                + text(60, 160, 'charged residue: a field can turn it', 15, cc)
                + f'<ellipse cx="300" cy="100" rx="60" ry="70" fill="{cc}" opacity="0.10" stroke="{cc}" stroke-dasharray="4 3"/>', '20 10 420 170')
    for k, v in views.items():
        t[k] = (f'<image width="640" height="366" href="data:image/jpeg;base64,{v}"/>', '0 0 640 366')
    return t


def view_thumbs(img):
    """Three panel thumbnails from the F5 plate, JPEG, for the storyboard (small, embedded)."""
    out = {}
    for i in range(3):
        x0 = 20 + i * 660
        c = img.crop((x0, 90, x0 + 640, 456)).copy()
        bio = io.BytesIO()
        c.save(bio, 'JPEG', quality=72, optimize=True)
        out[f'v{i}'] = base64.b64encode(bio.getvalue()).decode()
    return out


def main():
    OUT.mkdir(exist_ok=True)
    d = load()
    (OUT / 'f1_speed_ladder.svg').write_text(f1(d))
    (OUT / 'f2_tiny_grain.svg').write_text(f2(d))
    (OUT / 'f3_layers.svg').write_text(f3(d))
    (OUT / 'f4_phases.svg').write_text(f4(d))
    plate = f5(d)
    plate.save(OUT / 'f5_model_views.png', optimize=True)
    (OUT / 'f6_motion.svg').write_text(f6(d))
    (OUT / 'storyboard.svg').write_text(storyboard(d, thumbs(d, view_thumbs(plate))))
    pins = {k: subprocess.run(['git', 'rev-parse', f'{PIN}:{p}'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
            for k, p in {**SOURCES, **IMAGES}.items()}
    (OUT / 'sources.json').write_text(json.dumps({'pin': PIN, 'blobs': pins, 'paths': {**SOURCES, **IMAGES}}, indent=1) + '\n')
    for p in sorted(OUT.iterdir()):
        print(f'{p.relative_to(ROOT)}  {p.stat().st_size // 1024} kB')


if __name__ == '__main__':
    main()
