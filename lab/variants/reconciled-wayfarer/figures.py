"""DUST-8 figures from the review stills (render_review.py). Variant, not canon. Standard library + Pillow.

    python3 lab/variants/reconciled-wayfarer/figures.py runs/rwc/stills

rwc_whole_ship.png   side and three-quarter aft, production (frame 1) against the reconciled candidate (frame 2)
rwc_closeups.png     Engine Armour, collar legs and the Bow Shield with F1 latched forward, before / after / pending
rwc_states.png       the eight protection states of the reconciled candidate (frames 10-80), with what changed against #66
rwc_states.gif       the same as a short loop
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / 'figures'
RWC = json.loads((HERE / 'results' / 'reconciled.json').read_text())
BG, INK, MUTED, PINK, AMBER = (10, 15, 21), (220, 229, 239), (154, 169, 186), (217, 154, 201), (250, 216, 51)


def font(n, bold=False):
    for f in (('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            continue
    return ImageFont.load_default()


def tile(img, w):
    h = int(img.height * w / img.width)
    return img.resize((w, h), Image.LANCZOS)


def grid(rows, cols, cells, title, sub, w=640, out=None, foot=None):
    """cells: list of (path, label, tint) row-major; a missing still leaves a labelled gap"""
    pad, head, lab = 16, 74, 30
    ims = []
    for p, label, tint in cells:
        ims.append((tile(Image.open(p).convert('RGB'), w) if p and Path(p).exists() else None, label, tint))
    ch = next((im.height for im, _, _ in ims if im), int(w * 9 / 16))
    H = head + rows * (ch + lab + pad) + (40 if foot else 0) + pad
    W = pad + cols * (w + pad)
    can = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(can)
    d.text((pad, 14), title, fill=INK, font=font(24, True)); d.text((pad, 46), sub, fill=MUTED, font=font(15))
    for k, (im, label, tint) in enumerate(ims):
        r_, c_ = divmod(k, cols); x = pad + c_ * (w + pad); y = head + r_ * (ch + lab + pad)
        d.text((x, y + 4), label, fill=tint or INK, font=font(16, True))
        if im:
            can.paste(im, (x, y + lab))
        else:
            d.rectangle((x, y + lab, x + w, y + lab + ch), outline=MUTED)
    if foot:
        d.text((pad, H - 40), foot, fill=MUTED, font=font(14))
    can.convert('P', palette=Image.ADAPTIVE, colors=256).save(out, optimize=True)
    return can


def main(stills):
    S = Path(stills); OUT.mkdir(exist_ok=True)
    m = RWC['mass']
    grid(2, 2, [(S / 'side_before.png', 'Production (released ship)', None), (S / 'side_after.png', 'Reconciled candidate', PINK),
                (S / '3q_aft_before.png', 'Production, three-quarter aft', None), (S / '3q_aft_after.png', 'Reconciled candidate, three-quarter aft', PINK)],
         'G.U. WAYFARER 001: reconciled candidate (DUST-8, #79)',
         'Bow Shield closure and turrets (#51) | Crown girder, collar legs (#57, #74) | Dust Protection System (#66, #78) | lab only', out=OUT / 'rwc_whole_ship.png',
         foot=f'+{m["applied_low_t"]:.0f} to +{m["applied_high_t"]:.0f} t against the production ledger ({m["mission_nominal"]["departure_share"] * 100:.1f} % '
              'of departure), mostly the #74 Crown frame. Workbench, software render.')
    grid(3, 3, [(S / 'engine_before.png', 'Engine end: production', None), (S / 'engine_after.png', 'Engine Armour from r 5.0 m (A6)', PINK),
                (S / 'engine_pending.png', '+ pending foil shield, injector guard', AMBER),
                (S / 'collar_before.png', 'Collar legs: production', None), (S / 'collar_after.png', 'Legs on the x 55.51 nodes (A3)', PINK),
                (S / 'collar_pending.png', '+ pending LOW tab move (ghost)', AMBER),
                (S / 'bow_before.png', 'Bow Shield: production (wells)', None), (S / 'bow_after.png', 'Closed Bow Shield, turrets stowed', PINK),
                (S / 'bow_f1_acceleration.png', 'Acceleration: F1 latched forward (A9)', PINK)],
         'Close-ups: what the reconciliation changes', 'pink = applied candidate change | amber = owner-gated, drawn only in frame 3 of the review file',
         w=520, out=OUT / 'rwc_closeups.png')
    st = RWC['states']
    cells = []
    for i, s in enumerate(st):
        note = s['turret_change'] or ''
        cells.append((S / f'state_{i + 1}_{s["id"].lower()}.png', f'{i + 1} {s["id"].replace("_", " ").title()}' + (' *' if note else ''), PINK if note else None))
    can = grid(2, 4, cells, 'Eight protection states, reconciled', '* turret table changed against #66 (B3): F1 latched forward in acceleration and coast; '
               'power loss ends stowed | velocity +X in the world, the ship turns | fiction overlay off (zero credit)', w=420, out=OUT / 'rwc_states.png')
    frames = []
    for (p, label, _) in cells:
        if Path(p).exists():
            im = tile(Image.open(p).convert('RGB'), 640); d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 640, 30), fill=BG); d.text((10, 6), label + '  (reconciled candidate, lab)', fill=INK, font=font(15, True))
            frames.append(im.convert('P', palette=Image.ADAPTIVE, colors=128))
    if frames:
        frames[0].save(OUT / 'rwc_states.gif', save_all=True, append_images=frames[1:], duration=1400, loop=0, optimize=True)
    print('WF_FIG', sorted(p.name for p in OUT.iterdir()), can.size)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'runs/rwc/stills')
