"""DPA-3 figures (SVG, standard library only) from results/dpa3.json.

    python3 lab/variants/eye-lance-modes/figures.py     writes figures/sky_*.svg, figures/turret_section.svg, figures/lance_section.svg

- sky_<observer>.svg: the ray-cast line-of-sight map of one observer (analyze.py), polar angle from +X across, azimuth about +X (0 =
  outboard) down, for the plume cases OFF, NARROW, WIDE and WIDE pair. Clear sky white, ship grey by system group, plume cyan.
- turret_section.svg: the turret's azimuth plane (x along the ship, r radial): Brow rim and aft face, Crown housing, tanks and collar,
  the stowed cradle, the arm sweep and the deployed head with its forward and aft lines of sight.
- lance_section.svg: the stern in side view: hub, engine envelopes, L4 planes (narrow, wide), the 390 m envelope line, the stowed and
  deployed Lance, the DPA-1 8 m alternative and the plume display edges.
"""
import base64
import json
import math
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / 'results' / 'dpa3.json').read_text())
OUT = HERE / 'figures'
FONT = 'font-family="DejaVu Sans, Arial, sans-serif"'
COL = {'.': '#ffffff', 'P': '#4fd3ff', '1': '#8a6a4a', '2': '#b0483c', '3': '#d08a3a', '4': '#5a9a5a', '5': '#4a72b0', '6': '#c8b040', 'S': '#7a7a7a'}
NAMES = {'.': 'clear', 'P': 'plume envelope', '1': 'structure', '2': 'drive', '3': 'thermal', '4': 'habitat', '5': 'forward', '6': 'service'}


def png(rows, cw, ch):
    """Rows of colour hex strings -> PNG bytes (RGB, nearest-neighbour scaled); standard library only."""
    h = len(rows[0]); w = len(rows)
    raw = bytearray()
    for j in range(h):
        line = bytearray([0])
        for i in range(w):
            c = rows[i][j]; line += bytes((int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16))) * cw
        raw += bytes(line) * ch
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w * cw, h * ch, 8, 2, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


def sky(name, maps, title):
    cases = ['OFF', 'NARROW', 'WIDE', 'WIDE_PAIR']
    cw, ch = 3, 3           # px per 2 deg polar / 4 deg azimuth cell
    W = 91 * cw; H = 90 * ch
    pad = 50; gap = 26
    tw = pad + 2 * (W + gap) + 10; th = 70 + 2 * (H + 46) + 40
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{tw}" height="{th}" viewBox="0 0 {tw} {th}" {FONT} font-size="11">',
         f'<rect width="{tw}" height="{th}" fill="#f4f5f7"/>', f'<text x="{pad}" y="22" font-size="14" font-weight="bold">{title}</text>',
         f'<text x="{pad}" y="40" fill="#444">Ray-cast field of regard on the built ship. Across: angle from +X (bow, left) to -X (stern, right). '
         'Down: azimuth about +X from the observer\'s own outboard side.</text>']
    for k, case in enumerate(cases):
        ox = pad + (k % 2) * (W + gap); oy = 70 + (k // 2) * (H + 46)
        s.append(f'<text x="{ox}" y="{oy - 6}" font-weight="bold">{case.replace("_", " ")} plumes</text>')
        rows = [[COL.get(c, COL['S']) for c in row] for row in maps[case]]
        data = base64.b64encode(png(rows, cw, ch)).decode()
        s.append(f'<image x="{ox}" y="{oy}" width="{W}" height="{H}" href="data:image/png;base64,{data}"/>')
        s.append(f'<rect x="{ox}" y="{oy}" width="{W}" height="{H}" fill="none" stroke="#333"/>')
        for deg in (0, 45, 90, 135, 180):
            x = ox + deg / 2 * cw
            s.append(f'<line x1="{x}" y1="{oy + H}" x2="{x}" y2="{oy + H + 4}" stroke="#333"/><text x="{x}" y="{oy + H + 15}" text-anchor="middle">{deg}</text>')
        for deg in (0, 90, 180, 270):
            y = oy + deg / 4 * ch
            s.append(f'<text x="{ox - 4}" y="{y + 4}" text-anchor="end">{deg}</text>')
    ly = th - 22; lx = pad
    for key in ('.', 'P', '1', '2', '3', '4', '5', '6'):
        s.append(f'<rect x="{lx}" y="{ly - 9}" width="11" height="11" fill="{COL[key]}" stroke="#555"/><text x="{lx + 15}" y="{ly}">{NAMES[key]}</text>')
        lx += 20 + 7 * len(NAMES[key])
    s.append('</svg>')
    (OUT / f'sky_{name}.svg').write_text('\n'.join(s))


def turret_section():
    t = R['turret']; b = t['base']; br = R['ship']['brow']; A = {k: v['value'] for k, v in R['assumptions'].items()}
    x0, x1, r0, r1 = 150.0, 182.0, 22.0, 56.0
    W, H = 760, 620; sx = W / (x1 - x0); sy = H / (r1 - r0)
    X = lambda x: 40 + (x - x0) * sx * 0.9
    Y = lambda r: H - 20 - (r - r0) * sy * 0.9
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + 40}" height="{H + 30}" {FONT} font-size="12">', f'<rect width="{W + 40}" height="{H + 30}" fill="#f4f5f7"/>',
         '<text x="40" y="22" font-size="14" font-weight="bold">EYE turret, section in its azimuth plane (45 deg): x along the ship (bow right), r radial</text>']
    # Brow: from rim aft face to face x, r up to 45
    s.append(f'<rect x="{X(br["rim_aft_x"])}" y="{Y(45)}" width="{X(br["face_x"]) - X(br["rim_aft_x"])}" height="{Y(r0) - Y(45)}" fill="#c9ccd2" stroke="#555"/>')
    s.append(f'<text x="{X(br["face_x"]) + 4}" y="{Y(44)}">Brow (r 45 m)</text>')
    s.append(f'<rect x="{X(br["crown_x"][0])}" y="{Y(br["crown_r"][1])}" width="{X(br["crown_x"][1]) - X(br["crown_x"][0])}" height="{Y(br["crown_r"][0]) - Y(br["crown_r"][1])}" fill="#b8a07a" stroke="#555"/>')
    s.append(f'<text x="{X(br["crown_x"][1]) + 4}" y="{Y(42.5)}">Crown housing</text>')
    s.append(f'<rect x="{X(155.8)}" y="{Y(36.3)}" width="{X(171.1) - X(155.8)}" height="{Y(33.6) - Y(36.3)}" fill="#a3a7ad" stroke="#555"/><text x="{X(156)}" y="{Y(36.6)}">collar chords (r 33.6-36.3)</text>')
    s.append(f'<rect x="{X(150)}" y="{Y(33.6)}" width="{X(171.1) - X(150)}" height="{Y(r0) - Y(33.6)}" fill="#d9c27a" opacity="0.6" stroke="#555"/><text x="{X(151)}" y="{Y(30)}">propellant tanks</text>')
    s.append(f'<rect x="{X(br["eye"]["x"] if "eye" in br else 174.1)}" y="{Y(32.4)}" width="0" height="0"/>')
    # sweep arc of the head centre
    pts = [(b['hinge_x'] - A['arm_len_m'] * math.sin(math.radians(k)), b['hinge_r'] - A['arm_len_m'] * math.cos(math.radians(k))) for k in range(0, 181, 5)]
    s.append('<polyline fill="none" stroke="#7a5" stroke-dasharray="5,4" stroke-width="2" points="' + ' '.join(f'{X(x)},{Y(r)}' for x, r in pts) + '"/>')
    s.append(f'<circle cx="{X(b["hinge_x"])}" cy="{Y(b["hinge_r"])}" r="5" fill="#333"/><text x="{X(b["hinge_x"]) + 8}" y="{Y(b["hinge_r"]) + 4}">hinge</text>')
    s.append(f'<line x1="{X(br["rim_aft_x"])}" y1="{Y(b["hinge_r"])}" x2="{X(b["hinge_x"])}" y2="{Y(b["hinge_r"])}" stroke="#555" stroke-width="7"/>')
    hr, hl = A['head_radius_m'], A['head_len_m']
    for tag, st, col in (('stowed', t['stowed'], '#8c7f6a'), ('deployed', t['deployed'], '#e2d8b8')):
        x, r = st['x'], st['r']
        s.append(f'<rect x="{X(x - hl / 2)}" y="{Y(r + hr)}" width="{X(x + hl / 2) - X(x - hl / 2)}" height="{Y(r - hr) - Y(r + hr)}" fill="{col}" stroke="#333"/>')
        s.append(f'<line x1="{X(b["hinge_x"])}" y1="{Y(b["hinge_r"])}" x2="{X(x)}" y2="{Y(r)}" stroke="#444" stroke-width="5"/>')
        s.append(f'<text x="{X(x - hl / 2) - 4}" y="{Y(r) + 4}" text-anchor="end">{tag}, r {r:.1f} m</text>')
    st = t['stowed']
    s.append(f'<path d="M {X(st["x"] - hl / 2 - 0.3)} {Y(st["r"] + hr + 0.25)} L {X(st["x"] + hl / 2 + 0.2)} {Y(st["r"] + hr + 0.25)}" stroke="#a33" stroke-width="4"/>')
    s.append(f'<line x1="{X(st["x"] - hl / 2 - 0.3)}" y1="{Y(st["r"] + hr + 0.25)}" x2="{X(st["x"] - hl / 2 - 0.3)}" y2="{Y(st["r"] - hr)}" stroke="#a33" stroke-width="4"/>')
    s.append(f'<text x="{X(st["x"] - hl / 2 - 0.5)}" y="{Y(st["r"] - hr - 0.9)}" fill="#a33" text-anchor="middle">cowl</text>')
    d = t['deployed']
    s.append(f'<line x1="{X(d["x"] + hl / 2)}" y1="{Y(d["window_inner_edge_r"])}" x2="{X(x1)}" y2="{Y(d["window_inner_edge_r"])}" stroke="#2a7" stroke-width="2"/>')
    s.append(f'<text x="{X(176)}" y="{Y(d["window_inner_edge_r"]) - 6}" fill="#2a7">forward view clears the rim by {d["rim_clear_m"]:.2f} m</text>')
    s.append(f'<line x1="{X(d["x"] - hl / 2)}" y1="{Y(d["r"])}" x2="{X(x0)}" y2="{Y(d["r"])}" stroke="#2a7" stroke-width="2" stroke-dasharray="6,4"/>')
    s.append(f'<text x="{X(151)}" y="{Y(d["r"]) - 6}" fill="#2a7">aft view (into the plumes while they burn)</text>')
    for r in (30, 35, 40, 45, 50, 55):
        s.append(f'<text x="34" y="{Y(r) + 4}" text-anchor="end">r {r}</text><line x1="38" y1="{Y(r)}" x2="{W + 30}" y2="{Y(r)}" stroke="#ccc" stroke-width="0.5"/>')
    for x in range(150, 183, 5):
        s.append(f'<text x="{X(x)}" y="{H + 20}" text-anchor="middle">x {x}</text>')
    s.append('</svg>')
    (OUT / 'turret_section.svg').write_text('\n'.join(s))


def lance_section():
    l = R['lance']; x0, x1 = -215.0, -165.0; W, H = 820, 480
    X = lambda x: 30 + (x - x0) / (x1 - x0) * (W - 60)
    Y = lambda z: H / 2 - z * 7.0
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H + 20}" {FONT} font-size="12">', f'<rect width="{W}" height="{H + 20}" fill="#f4f5f7"/>',
         '<text x="30" y="22" font-size="14" font-weight="bold">Stern Dust Lance, side view along the cluster axis (bow right; engines at r 25 m drawn by their envelopes)</text>']
    for zc in (17.7, -17.7):
        s.append(f'<rect x="{X(-199.7)}" y="{Y(zc + 11.4)}" width="{X(-134.6) - X(-199.7)}" height="{Y(zc - 11.4) - Y(zc + 11.4)}" fill="#d6c3c0" stroke="#844"/>')
    s.append(f'<text x="{X(-196)}" y="{Y(29.5)}">engine envelopes (pitch r 24 m, 2 deg cant)</text>')
    s.append(f'<rect x="{X(-179.24)}" y="{Y(5.6)}" width="{X(-176.24) - X(-179.24)}" height="{Y(-5.6) - Y(5.6)}" fill="#b0b4ba" stroke="#555"/><text x="{X(-177.7)}" y="{Y(6.4)}" text-anchor="middle">hub</text>')
    for x, lab_, col in ((l['l4_aft_x_narrow'], 'L4 aft, NARROW', '#844'), (l['l4_aft_x_wide'], 'L4 aft, WIDE', '#2aa'), (l['envelope_aft_x'], '390 m envelope', '#a33')):
        s.append(f'<line x1="{X(x)}" y1="{Y(33)}" x2="{X(x)}" y2="{Y(-33)}" stroke="{col}" stroke-dasharray="5,4"/><text x="{X(x)}" y="{Y(-34.5)}" text-anchor="middle" fill="{col}">{lab_}</text>')
    for tag, frac, yoff, col in (('stowed', 0.0, 3.0, '#555'), ('deployed (in envelope)', 1.0, 0.0, '#333')):
        for st in l['stages']:
            xa = st['aft_stowed'] + (st['aft_deployed'] - st['aft_stowed']) * frac
            s.append(f'<rect x="{X(xa)}" y="{Y(st["r"] + yoff)}" width="{X(xa + st["len"]) - X(xa)}" height="{Y(-st["r"] + yoff) - Y(st["r"] + yoff)}" fill="none" stroke="{col}"/>')
        last = l['stages'][-1]; xt = last['aft_stowed'] + (last['aft_deployed'] - last['aft_stowed']) * frac
        s.append(f'<rect x="{X(xt - 1.5)}" y="{Y(0.25 + yoff)}" width="{X(xt) - X(xt - 1.5)}" height="{Y(-0.25 + yoff) - Y(0.25 + yoff)}" fill="#d98c26"/>')
        s.append(f'<text x="{X(xt - 1.8)}" y="{Y(yoff) + 4}" text-anchor="end">{tag}</text>')
    alt = l['dpa1_alternative']
    s.append(f'<line x1="{X(l["root_x"])}" y1="{Y(-3)}" x2="{X(alt["tip_x"])}" y2="{Y(-3)}" stroke="#999" stroke-width="3" stroke-dasharray="3,3"/>'
             f'<text x="{X(alt["tip_x"]) - 3}" y="{Y(-3) + 4}" text-anchor="end" fill="#777">DPA-1 8 m (+{alt["beyond_envelope_m"]:.1f} m past the envelope)</text>')
    th = math.radians(30); tc = math.tan(math.radians(2))
    for zc in (17.7, -17.7):
        sg = 1 if zc > 0 else -1
        for zz in (zc - sg * 3.0, ):
            xe = x0; z_end = zz - sg * (abs(l['l4_aft_x_wide'] - xe)) * (math.tan(th) - tc)
            s.append(f'<line x1="{X(l["l4_aft_x_wide"])}" y1="{Y(zz)}" x2="{X(xe)}" y2="{Y(z_end)}" stroke="#2bc" stroke-width="2"/>')
    s.append(f'<text x="{X(-213)}" y="{Y(8.5)}" fill="#2bc">wide plume inner edges (30 deg display)</text>')
    s.append(f'<text x="30" y="{H + 12}" fill="#444">Deployed tip x {l["deployed_tip_x"]:.2f} m; stand-off ahead of the L4 faces {l["standoff_narrow_m"]:.2f} m (NARROW) / '
             f'{l["standoff_wide_m"]:.2f} m (WIDE). Stages r 0.70-0.34 m, {l["stage_overlap_m"]:.2f} m overlap.</text>')
    s.append('</svg>')
    (OUT / 'lance_section.svg').write_text('\n'.join(s))


def main():
    OUT.mkdir(exist_ok=True)
    maps = R['geometry']['sky_grid']['maps']
    for k, v in maps.items():
        nm = 'turret_deployed' if k.startswith('TURRET_DEPLOYED') else ('turret_stowed' if k.startswith('TURRET_STOWED') else 'brow_well')
        title = {'turret_deployed': 'EYE turret F1 deployed (r 48.5 m, 2.5 m aft of the rim)', 'turret_stowed': 'EYE turret F1 at the stowed '
                 'station (r 38.5 m; cowl and lid not drawn: geometric view only)', 'brow_well': 'Released Brow well (E0), 0.5 m in front of the aperture'}[nm]
        sky(nm, v, title)
    turret_section(); lance_section()
    print('figures', sorted(p.name for p in OUT.glob('*.svg')))


if __name__ == '__main__':
    main()
