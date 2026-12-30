"""sheet.py RUN_DIR [width]: every picture of a run on one contact sheet, in the order they were taken."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

run = Path(sys.argv[1])
shots = sorted((p for p in run.glob('*.png') if p.name != 'sheet.png'), key=lambda p: p.stat().st_mtime)
if not shots:
    sys.exit('no pictures')
first = Image.open(shots[0])
upright = first.height > first.width
wide = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else (330 if upright else 620)
columns = min(len(shots), 5 if upright else 3)
tall = round(wide * first.height / first.width)
rows = -(-len(shots) // columns)
sheet = Image.new('RGB', (columns * (wide + 8), rows * (tall + 24)), (30, 30, 34))
pen = ImageDraw.Draw(sheet)
for i, path in enumerate(shots):
    x, y = (i % columns) * (wide + 8), (i // columns) * (tall + 24)
    sheet.paste(Image.open(path).convert('RGB').resize((wide, tall), Image.LANCZOS), (x, y + 18))
    pen.text((x + 4, y + 3), path.stem, fill=(255, 210, 120))
sheet.save(run / 'sheet.png')
print('sheet', run / 'sheet.png', len(shots), 'pictures')
