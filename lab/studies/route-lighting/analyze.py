"""#148: before and after route views into references/evidence/gfx_route_lighting_148.json and side-by-side sheets.

python3 lab/studies/route-lighting/analyze.py <captures>   where <captures> holds before/{high,low} and after/{high,low} from route_views.gd
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[3]
STUDY = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'references/evidence/gfx_route_lighting_148.json'
SHEET_WIDTH_PX = 960


def luminance_spread(png):
    grey = Image.open(png).convert('L')
    stat = ImageStat.Stat(grey)
    return {'mean': round(stat.mean[0], 1), 'stddev': round(stat.stddev[0], 1)}


def run(captures, state, setting):
    folder = captures / state / setting
    record = json.loads((folder / 'route_views.json').read_text())
    for view in record['views']:
        view['luma'] = luminance_spread(folder / f"{view['view']}.png")
    return record


def sheet(captures, view, out):
    pair = [Image.open(captures / state / 'high' / f'{view}.png') for state in ('before', 'after')]
    width, height = pair[0].size
    both = Image.new('RGB', (width * 2, height))
    for i, image in enumerate(pair):
        both.paste(image, (i * width, 0))
    both.resize((SHEET_WIDTH_PX * 2, SHEET_WIDTH_PX * height // width)).convert('RGB').save(out, quality=82, optimize=True)


def main(captures):
    runs = {state: {setting: run(captures, state, setting) for setting in ('high', 'low')} for state in ('before', 'after')}
    rows = []
    for i, view in enumerate(runs['before']['high']['views']):
        name = view['view']
        row = {'view': name}
        for state in ('before', 'after'):
            for setting in ('high', 'low'):
                v = runs[state][setting]['views'][i]
                assert v['view'] == name and v['camera'] == view['camera'], f'{state}/{setting} {name} is not the matched view'
                row[f'{state}_{setting}'] = {k: v[k] for k in ('frame_ms_p50', 'frame_ms_p95', 'draw_calls', 'primitives', 'video_mem_mb', 'lamps_on', 'luma')}
        rows.append(row)
        sheet(captures, name, STUDY / 'results' / f'{name}_before_after.jpg')
    EVIDENCE.write_text(json.dumps({
        'task': '#148 worker route lighting',
        'class_note': 'SW: native Godot 4.7.2 Compatibility on Mesa llvmpipe under Xvfb, 4 cores, 1280x720; relative only, never device performance',
        'route': 'ring A deck to the trunk work station (#90), stops reached by the walk inputs with --fixed-fps 60',
        'fails': {f'{s}_{g}': runs[s][g]['fails'] for s in runs for g in runs[s]},
        'views': rows,
    }, indent=1) + '\n')
    (STUDY / 'results' / 'route_views.json').write_text(json.dumps(runs, indent=1) + '\n')
    print(EVIDENCE.relative_to(ROOT))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
