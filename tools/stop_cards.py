"""The start page of the spacewalk shows the ten stops of the flight round the ship (web/exterior/): the title and line of each stop from the
spacewalk's data, its picture from the visitor's camera there, without the astronaut and the drone.

  python3 tools/stop_cards.py <package>      # a DOCKED export with characters/ -> web/exterior/stops/<stop>.webp
"""
import html
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PICTURES = ROOT / 'web/exterior/stops'
DRAWN = (1280, 720)
WIDTH_PX = 640


def stops():
    return json.loads((ROOT / 'data/simulations/wf_eva_ops.json').read_text())['tour']['stops']


def cards():
    rows = []
    for stop in stops():
        picture = PICTURES / f'{stop["id"].lower()}.webp'
        if picture.exists():
            rows.append(f'<li><img src="stops/{picture.name}" width="{WIDTH_PX}" height="{WIDTH_PX * 9 // 16}" alt="" loading="lazy" decoding="async">'
                        f'<b>{html.escape(stop["title"])}</b><span>{html.escape(stop["caption"])}</span></li>')
    return f'<ol class="stops">{"".join(rows)}</ol>' if rows else ''


def render(package):
    from PIL import Image
    import godot_frames
    PICTURES.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        stills = Path(work) / 'stills'
        godot_frames.draw(godot_frames.project(work, package), DRAWN, ['res://scenes/eva_ops.tscn'], [f'--stop-stills={stills}'])
        for png in sorted(stills.glob('stop_*.png')):
            out = PICTURES / f'{png.stem.split("_", 2)[2]}.webp'
            Image.open(png).convert('RGB').resize((WIDTH_PX, WIDTH_PX * 9 // 16), Image.LANCZOS).save(out, quality=78, method=6)
            print(out.relative_to(ROOT), out.stat().st_size)


if __name__ == '__main__':
    render(Path(sys.argv[1]))
