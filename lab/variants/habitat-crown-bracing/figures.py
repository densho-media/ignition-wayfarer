"""Side-by-side before/after figures from the render_review.py stills (Pillow). Variant, not canon.

    python3 lab/variants/habitat-crown-bracing/figures.py runs/hcb/stills
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]); out = HERE / 'figures'; out.mkdir(exist_ok=True)
SHIFT = json.loads((HERE / 'results' / 'hcb.json').read_text())['review']['shift_m']
VIEWS = {'side': 'Whole ship, side (orthographic)', '3q': 'Whole ship, three-quarter', 'bay': 'Habitat ring bay, close',
         'aft': 'Aft Crown support, close'}
TAGS = [('before', 'BEFORE: released ship'), ('after', 'AFTER (candidate): released Crown station'),
        ('after_shift', f'AFTER (candidate): Crown {SHIFT:g} m aft')]
try:
    font = ImageFont.truetype('DejaVuSans.ttf', 18)
except OSError:
    font = ImageFont.load_default()
for v, title in VIEWS.items():
    ims = [Image.open(src / f'{v}_{t}.png').convert('RGB') for t, _ in TAGS]
    w, h = 640, 360; bar = 34
    o = Image.new('RGB', (3 * w, h + bar), (12, 14, 20)); d = ImageDraw.Draw(o)
    for i, (im, (_, cap)) in enumerate(zip(ims, TAGS)):
        o.paste(im.resize((w, h), Image.LANCZOS), (i * w, bar))
        d.text((i * w + 10, 8), cap, fill=(235, 235, 240) if i == 0 else (255, 160, 220), font=font)
    d.text((3 * w - 10 - d.textlength(title, font=font), h + bar - 28), title, fill=(200, 200, 205), font=font)
    o.quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(out / f'hcb_{v}.png', optimize=True)
    print('figure', out / f'hcb_{v}.png')
