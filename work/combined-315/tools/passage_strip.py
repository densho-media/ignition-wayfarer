import sys
from PIL import Image, ImageDraw
out, cols, *files = sys.argv[1:]
cols = int(cols); w, h = 422, 195
sheet = Image.new('RGB', (cols * w, -(-len(files) // cols) * (h + 14)))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    x, y = i % cols * w, i // cols * (h + 14)
    sheet.paste(Image.open(f).resize((w, h)), (x, y + 14)); d.text((x + 3, y + 1), '/'.join(f.split('/')[-2:]), fill='white')
sheet.save(out)
