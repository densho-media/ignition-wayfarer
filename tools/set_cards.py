"""The Sets page's cards (web/sets/, issue 60): every film set of [look.film_sets] with its picture, size, state and cameras, and the
spaces that are not built. Pictures are the walk's own Set view stills:

  python3 tools/set_cards.py <stills dir>      # wayfarer-<set>-<camera>-day.png of set_view.gd --set-stills -> web/sets/<set>-<camera>.webp
"""
import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PICTURES = ROOT / 'web/sets'
WIDTH_PX = 720
sys.path[:0] = [str(ROOT / 'src/wayfarer'), str(ROOT / 'tools')]
import room_files  # noqa: E402


def _size(q):
    d = q['size_m']
    if not d:
        return ''
    parts = [f'{d[k]:g} m {word}' for k, word in (('length', 'long'), ('width', 'wide'), ('height', 'high')) if k in d]
    return ', '.join(parts)


def _picture(q, camera):
    name = f'{q["id"]}-{camera["id"]}.webp'
    if not (PICTURES / name).exists():
        return ''
    alt = html.escape(f'{q["name"]}, {camera["name"].lower()}')
    return f'<img src="{name}" width="{WIDTH_PX}" height="{WIDTH_PX * 9 // 16}" alt="{alt}" loading="lazy" decoding="async">'


def _card(q):
    first, *others = q['cameras']
    more = ''.join(f'<figure>{p}<figcaption>{html.escape(c["name"])}</figcaption></figure>' for c in others if (p := _picture(q, c)))
    views = f'<details><summary>{len(q["cameras"])} cameras</summary><div class="set-views">{more}</div></details>' if more else \
        f'<p class="meta">{len(q["cameras"])} cameras</p>'
    return (f'<li class="panel set" id="{q["id"]}">{_picture(q, first)}<h2>{html.escape(q["name"])}</h2>'
            f'<p class="set-size">{_size(q)}</p><p>{html.escape(q["state"])}.</p>'
            f'<p><button type="button" class="secondary" data-start-hash="#interior-sets-{q["id"]}" disabled>Open this set</button></p>{_room_file(q)}{views}</li>')


def _room_file(q):
    if q['id'] not in room_files.ROOMS:
        return ''
    return (f'<p data-room-file><a href="{room_files.file_name(q["id"])}" download>3D file of this room</a> '
            '<span class="meta">GLB, walls and ceiling as separate parts</span></p>')


def cards():
    import film_sets
    import spec
    s = spec.load(ROOT)[0]
    built = ''.join(_card(q) for q in film_sets.resolved(s))
    missing = ''.join(f'<li class="panel set set-missing"><h2>{html.escape(q["name"])}</h2><p class="set-size">Not built</p>'
                      f'<p>{html.escape(q["state"])}.</p></li>' for q in film_sets.cfg(s)['missing'])
    return f'<ul class="sets">{built}{missing}</ul>'


def pack(stills):
    from PIL import Image
    for png in sorted(Path(stills).glob('wayfarer-*-day.png')):
        _, set_id, camera_id, _ = png.stem.split('-')
        out = PICTURES / f'{set_id}-{camera_id}.webp'
        Image.open(png).convert('RGB').resize((WIDTH_PX, WIDTH_PX * 9 // 16), Image.LANCZOS).save(out, quality=78, method=6)
        print(out.relative_to(ROOT), out.stat().st_size)


if __name__ == '__main__':
    pack(sys.argv[1])
