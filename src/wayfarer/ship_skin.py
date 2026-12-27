"""The surface of the ship's exterior materials (data/materials/ship_skins.toml, docs/MATERIALS.md): quilted blankets, creased foil, brushed
plates, sewn cloth and heat colours over the finish of each exterior family. One pattern text, godot/shaders/ship_skin.gdshaderinc, draws it
in Godot (ship_skin.gd), on the web pages (web/viewer/skin.js) and in Cycles (presentation/hero_look.py). Presentation only.

  python3 src/wayfarer/ship_skin.py      prints the families and how many rules lead to each"""
from pathlib import Path
import re
import tomllib

import look
import production_detail
import vertex_cluster

ROOT = Path(__file__).resolve().parents[2]
RECORD = 'data/materials/ship_skins.toml'
PATTERN = 'godot/shaders/ship_skin.gdshaderinc'
GRAIN = 'godot/textures/ship_grain.png'
MAPS = {'BOX': 0.0, 'TUBE': 1.0, 'AXIS': 2.0}


def engine_offset_m(s, x):
    """Distance of each engine's axis from the ship's centre planes at the station x."""
    if not vertex_cluster.cluster_active(s):
        return 0.0
    first = vertex_cluster.placements(s)[0]
    along = (x-first['origin'][0])/first['axes'][0][0]
    return abs(first['origin'][1]+along*first['axes'][0][1])


def families(s, root=ROOT):
    """{family: {uniform name without sk_: number}} for every family with a skin."""
    record = tomllib.loads((Path(root)/RECORD).read_text())
    known, defaults, out = s['production']['exterior']['families'], record['defaults'], {}
    for family, given in record['skins'].items():
        if family not in known:
            raise ValueError(f'{RECORD}: {family} is no exterior family')
        if set(given)-set(defaults):
            raise ValueError(f'{RECORD}: {family} has unknown fields {sorted(set(given)-set(defaults))}')
        skin = {**defaults, **given}
        out[family] = {**{k: float(v) for k, v in skin.items() if k != 'map'}, 'map': MAPS[skin['map']],
                       'engine_m': round(engine_offset_m(s, skin['heat_to']), 3) if skin['heat_reach'] else 0.0}
    return out


def family_of(s, material_name):
    """The exterior family of a generated material (WF_MAT_<name>), detail packs' own materials included; None where it keeps its finish."""
    pack = re.fullmatch(r'Prod_(xf_\w+)', material_name)
    if pack:
        return pack[1]
    return production_detail.ship_family(s, material_name) if look.hero_finish(s, material_name) else None


def runtime(s, material_names):
    skins = families(s)
    worn = {name: family_of(s, name) for name in material_names}
    return dict(status='PROTOTYPE', families=skins, materials={n: f for n, f in sorted(worn.items()) if f in skins})


if __name__ == '__main__':
    from spec import load
    s, *_ = load()
    rules = [r['family'] for r in s['production']['exterior']['ship_families']]
    for family in families(s):
        print(f'{family:16s} {rules.count(family)} rules')
