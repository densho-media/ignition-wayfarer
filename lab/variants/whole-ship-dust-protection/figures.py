"""DUST-5 figures. Variant, not canon.

    python3 lab/variants/whole-ship-dust-protection/figures.py [runs/dws/stills]

Always (from results/, standard library + Pillow): dws_stern_plan.png (what every part of the stern disc protects, the segments, ports, cowls,
bores and Strike Net tiles), dws_options.svg (installed mass of the four options). With a stills folder (render_review.py): before/after pairs,
the section, the eight-state contact sheets with and without the fiction overlay and dws_states.gif (the concise state demonstration).
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / 'figures'
RES = json.loads((HERE / 'results' / 'dws.json').read_text())
ST = json.loads((HERE / 'results' / 'states.json').read_text())['states']
SMAP = json.loads((HERE / 'results' / 'stern_map.json').read_text())
BG, INK, MUTED = (10, 15, 21), (220, 229, 239), (154, 169, 186)
ROLE = dict(PASSIVE=(231, 200, 118), SENSING=(89, 231, 239), FICTION=(217, 154, 201), NEUTRAL=(197, 197, 200), GAP=(224, 108, 108),
            VEL=(231, 200, 118), THR=(143, 209, 139))


def font(n, bold=False):
    for f in (('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def stern_plan():
    sys.path.insert(0, str(HERE))
    import variant as V
    d1 = json.loads(V.DPA1.read_text()); eng = V.engine_axes(d1)
    segs = V.segments_layout(eng, 11.44)
    W = 1640; S = 7.4; cx, cy = 560, 560
    im = Image.new('RGB', (W, 1120), BG); d = ImageDraw.Draw(im)
    zc = dict(CROWN=(200, 120, 220), BULKHEAD=(80, 150, 230), BROW_AFT=(110, 200, 120), ENGINE=(150, 150, 160), NONE=BG, OTHER=(90, 90, 90))
    g = SMAP['grid_m']; cowl = RES['geometry']['cowl']
    for y, z, n, x in SMAP['rows']:
        zone = V.zone_of(n, x)
        re_, _ = V.r_engine(eng, y, z, -199.0)
        if re_ <= 11.44:
            col = ROLE['GAP'] if re_ < cowl['r_in'] and not (n or '').startswith('DFC_SHIELDING') else (
                (120, 120, 130) if re_ >= cowl['r_in'] else (95, 95, 110))
        else:
            col = zc.get(zone, (90, 90, 90))
        # view from aft, looking forward: +Y to the left (body frame seen from behind)
        px, py = cx - y * S, cy - z * S
        d.rectangle([px - g * S / 2, py - g * S / 2, px + g * S / 2, py + g * S / 2], fill=col)
    # segment outlines
    for sg in segs:
        r0, r1 = sg['r']; a0, a1 = sg['az']
        cells = set((round(c[0], 3), round(c[2], 3)) for c in sg['cells'])
        for (ra, rb, aa, ab) in sg['cells']:
            for (p, q) in (((ra, aa), (ra, ab)), ((rb, aa), (rb, ab)), ((ra, aa), (rb, aa)), ((ra, ab), (rb, ab))):
                pass
        # outline: ring arcs at r0, r1 and radial edges at a0, a1 (only where the segment has cells)
        for rr in (r0, r1):
            pts = []
            for k in range(41):
                a = math.radians(a0 + (a1 - a0) * k / 40); yy, zz = rr * math.cos(a), rr * math.sin(a)
                if V.r_engine(eng, yy, zz, RES['geometry']['stern_x'])[0] >= RES['geometry']['port_r'] and rr >= 1.0:
                    pts.append((cx - yy * S, cy - zz * S))
                elif len(pts) > 1:
                    d.line(pts, fill=(25, 25, 30), width=2); pts = []
                else:
                    pts = []
            if len(pts) > 1:
                d.line(pts, fill=(25, 25, 30), width=2)
        for aa in (a0, a1):
            pts = []
            for k in range(41):
                rr = r0 + (r1 - r0) * k / 40; a = math.radians(aa); yy, zz = rr * math.cos(a), rr * math.sin(a)
                if V.r_engine(eng, yy, zz, RES['geometry']['stern_x'])[0] >= RES['geometry']['port_r']:
                    pts.append((cx - yy * S, cy - zz * S))
                elif len(pts) > 1:
                    d.line(pts, fill=(25, 25, 30), width=2); pts = []
                else:
                    pts = []
            if len(pts) > 1:
                d.line(pts, fill=(25, 25, 30), width=2)
    for e in eng:                                                     # ports and cowl rings
        yy, zz = V.axis_at(e, RES['geometry']['stern_x'])
        for rr, col, w in ((RES['geometry']['port_r'], INK, 2), (cowl['r_in'], ROLE['GAP'], 2)):
            d.ellipse([cx - yy * S - rr * S, cy - zz * S - rr * S, cx - yy * S + rr * S, cy - zz * S + rr * S], outline=col, width=w)
        d.text((cx - yy * S, cy - zz * S), e['engine'], fill=INK, font=font(16, True), anchor='mm')
    rl = RES['geometry']['lance_port_r']
    d.ellipse([cx - rl * S, cy - rl * S, cx + rl * S, cy + rl * S], outline=INK, width=2)
    for t in RES['geometry']['strike_net']:
        if t['p'][0] < 0:
            yy, zz = t['p'][1], t['p'][2]; px, py = cx - yy * S, cy - zz * S
            d.rectangle([px - 3, py - 3, px + 3, py + 3], fill=ROLE['SENSING'])
    for k in range(4):                                                # spokes
        a = math.radians(90 * k)
        d.line([(cx - 6.5 * math.cos(a) * S, cy - 6.5 * math.sin(a) * S), (cx - 37 * math.cos(a) * S, cy - 37 * math.sin(a) * S)],
               fill=(235, 220, 180), width=3)
    for rr in RES['geometry']['skirt']['r']:                         # the Brow skirt band (at x 155, seen through the open rim)
        for k in range(0, 120, 2):
            d.arc([cx - rr * S, cy - rr * S, cx + rr * S, cy + rr * S], 3 * k, 3 * k + 3, fill=(255, 160, 220), width=3)
    x0 = 1060; y0 = 60
    d.text((x0, y0 - 40), 'Stern Brow + skirt, from aft (engine first)', fill=INK, font=font(22, True))
    zones = RES['map']['zones']; eng_parts = RES['map']['engine_parts']
    rows = [(zc['CROWN'], f'shadows the Crown frame, #57 girder, HGA, blade edges ({zones.get("CROWN", 0):.0f} m2, 6.8-21 m behind)'),
            (zc['BULKHEAD'], f'shadows the V-groove bulkhead ({zones.get("BULKHEAD", 0):.0f} m2, about 190 m forward)'),
            (zc['BROW_AFT'], f'shadows the Brow aft face and stowed turrets ({zones.get("BROW_AFT", 0):.0f} m2, 357 m forward)'),
            ((120, 120, 130), f'engine cowl armour, fixed ring ({eng_parts["COWL"]:.0f} m2)'),
            ((95, 95, 110), f'Crown aft-face armour inside the cowl ({eng_parts.get("CROWN_FACE", 0):.0f} m2)'),
            (ROLE['GAP'], f'exhaust bores: uncovered, the jet path ({eng_parts.get("BORE", 0):.0f} m2)'),
            (ROLE['SENSING'], f'Strike Net tile (one per segment, four per cowl)'),
            ((235, 220, 180), 'support spokes (the only lanes between the ports)'),
            ((255, 160, 220), 'Brow skirt band r 36-45 m (dashed): hung at x 155 from the Brow rim, shadows the Brow aft face')]
    for i, (col, txt) in enumerate(rows):
        yy = y0 + 20 + 52 * i
        d.rectangle([x0, yy, x0 + 26, yy + 26], fill=col)
        words, line, ly = txt.split(), '', yy
        for w in words:
            if d.textlength(line + ' ' + w, font=font(16)) > 470:
                d.text((x0 + 38, ly), line.strip(), fill=INK, font=font(16)); line, ly = w, ly + 20
            else:
                line += ' ' + w
        d.text((x0 + 38, ly), line.strip(), fill=INK, font=font(16))
    g_ = RES['geometry']
    foot = [f'{g_["n_segments"]} Stern Brow segments ({g_["families"]["HUB"]} hub, {g_["families"]["WEB"]} web) at x {g_["stern_x"]:.1f} m,',
            f'{g_["segment_area_range_m2"][0]:.0f}-{g_["segment_area_range_m2"][1]:.0f} m2 each; {g_["families"]["SKIRT"]} skirt segments at x {g_["skirt"]["x"]:.0f} m',
            f'ports: engines r {g_["port_r"]:.2f} m (aft removal path kept), Lance r {g_["lance_port_r"]:.1f} m',
            'Map: first part a grain meets engine first on the built ship',
            '(0.4 m cells, survey.py). CANDIDATE, not canon.']
    for i, t in enumerate(foot):
        d.text((x0, 600 + 24 * i), t, fill=MUTED, font=font(15))
    im.save(OUT / 'dws_stern_plan.png', optimize=True)


def options_svg():
    o = RES['options']; keys = ['U', 'C45', 'C37K', 'D']
    parts = [('armour_t', 'engine armour', '#8A8F99'), ('cowl_frame_t', 'cowl ring', '#6B7380'), ('panels_t', 'panels', '#E7C876'),
             ('supports_t', 'supports', '#C9A44E'), ('hinges_t', 'hinges', '#D99AC9'), ('net_t', 'Strike Net', '#59E7EF')]
    W, H = 980, 330; x0 = 330; sc = (W - x0 - 60) / max(o[k]['installed_t'] for k in keys)
    b = [f'<rect width="{W}" height="{H}" fill="#0A0F15"/>',
         f'<text x="24" y="34" fill="#DCE5EF" font-size="17" font-weight="600">Installed passive stern mass, four options (t, NOMINAL reference leg)</text>']
    for i, k in enumerate(keys):
        y = 64 + 52 * i; x = x0
        b.append(f'<text x="24" y="{y + 22}" fill="#DCE5EF" font-size="14">{k}: {o[k]["name"].split(" (")[0][:44]}</text>')
        for key, _, col in parts:
            w = o[k][key] * sc
            if w > 0.2:
                b.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="32" fill="{col}"/>')
            x += w
        b.append(f'<text x="{x + 8:.1f}" y="{y + 22}" fill="#DCE5EF" font-size="14">{o[k]["installed_t"]:.1f} t</text>')
    lx = 24
    for key, lab, col in parts:
        b.append(f'<rect x="{lx}" y="{H - 40}" width="14" height="14" fill="{col}"/><text x="{lx + 20}" y="{H - 28}" fill="#9AA9BA" font-size="13">{lab}</text>')
        lx += 135
    b.append(f'<text x="24" y="{H - 8}" fill="#9AA9BA" font-size="12">ESTIMATE on extrapolated rules; supports are a stiffness and braking-load screen; '
             f'no efficacy is claimed.</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif" '
           f'role="img" aria-label="Installed mass of the four stern options"><title>Installed passive stern mass</title>' + ''.join(b) + '</svg>\n')
    (OUT / 'dws_options.svg').write_text(svg)


def caption_bar(im, title, sub, colour=INK):
    w, h = im.size; bar = 64
    o = Image.new('RGB', (w, h + bar), BG); o.paste(im, (0, bar)); d = ImageDraw.Draw(o)
    d.text((14, 8), title, fill=colour, font=font(22, True)); d.text((14, 38), sub, fill=MUTED, font=font(15))
    return o


def pair(src, tag, title):
    a, b = Image.open(src / f'{tag}_before.png').convert('RGB'), Image.open(src / f'{tag}_after.png').convert('RGB')
    w, h = 800, 450; bar = 36
    o = Image.new('RGB', (2 * w, h + bar), BG); d = ImageDraw.Draw(o)
    for i, (im, cap) in enumerate(((a, 'BEFORE: released ship'), (b, 'AFTER (candidate): #57 girder, Brow closure + skirt, Stern Brow, cowl armour, Strike Net'))):
        o.paste(im.resize((w, h), Image.LANCZOS), (i * w, bar))
        d.text((i * w + 10, 8), cap, fill=INK if i == 0 else (255, 160, 220), font=font(17))
    d.text((2 * w - 10, h + bar - 26), title, fill=MUTED, font=font(16), anchor='ra')
    o.quantize(colors=160, method=Image.Quantize.MEDIANCUT).save(OUT / f'dws_{tag}.png', optimize=True)


def state_sheet(src, prefix, name, fiction):
    tiles = []
    for i, s in enumerate(ST):
        im = Image.open(src / f'{prefix}_{i + 1}_{s["id"].lower()}.png').convert('RGB').resize((640, 360), Image.LANCZOS)
        unc = '; '.join(f'{u["zone"]} {u["events_leg"]:g}' for u in s['uncovered']) or 'none'
        sub = f'leads: {s["leads"]} | uncovered (grains per leg): {unc}'
        tiles.append(caption_bar(im, f'{i + 1}. {s["id"].replace("_", " ").title()}', sub[:92]))
    w, h = tiles[0].size
    o = Image.new('RGB', (4 * w, 2 * h + 50), BG); d = ImageDraw.Draw(o)
    for i, t in enumerate(tiles):
        o.paste(t, ((i % 4) * w, 50 + (i // 4) * h))
    head = ('The coordinated states with the fiction overlay: dashed pink is declared fiction, zero protection credit' if fiction else
            'The coordinated states: velocity yellow, thrust green, neutral grains grey, uncovered zones red; mechanisms from the DPA-4 replay')
    d.text((14, 12), head, fill=ROLE['FICTION'] if fiction else INK, font=font(22, True))
    o.quantize(colors=200, method=Image.Quantize.MEDIANCUT).save(OUT / name, optimize=True)
    return tiles


def gif(src):
    frames = []
    for prefix, fic in (('state', False), ('fiction', True)):
        for i, s in enumerate(ST):
            if fic and s['id'] not in ('ACCELERATION', 'BRAKING', 'POWER_LOSS'):
                continue
            im = Image.open(src / f'{prefix}_{i + 1}_{s["id"].lower()}.png').convert('RGB').resize((800, 450), Image.LANCZOS)
            title = f'{s["id"].replace("_", " ").title()}' + ('  +  fiction overlay (zero credit)' if fic else '')
            frames.append(caption_bar(im, title, s['caption'][:100], ROLE['FICTION'] if fic else INK))
    frames = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT) for f in frames]
    frames[0].save(OUT / 'dws_states.gif', save_all=True, append_images=frames[1:], duration=2200, loop=0, optimize=True)


def main():
    OUT.mkdir(exist_ok=True)
    stern_plan(); options_svg()
    if len(sys.argv) > 1:
        src = Path(sys.argv[1])
        for tag, title in (('side', 'Whole ship, side (orthographic)'), ('3q_aft', 'Whole ship, three-quarter from aft'),
                           ('stern', 'Stern, close'), ('section', 'Stern cutaway (section on the ship axis, ortho)'), ('brow', 'Brow, aft side')):
            pair(src, tag, title)
        state_sheet(src, 'state', 'dws_states.png', False)
        state_sheet(src, 'fiction', 'dws_states_fiction.png', True)
        gif(src)
    for p in sorted(OUT.iterdir()):
        print('figure', p.name, p.stat().st_size)


if __name__ == '__main__':
    main()
