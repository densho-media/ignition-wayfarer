"""EC-H (#111): before/after stills of the habitat ring bay on a built vehicle file. Workbench, form and fit.

The built ship carries the CANOPY tabs. `--tabs RELEASED` redraws only the six tab meshes at their released station from
reconciled.low_tab_panels (the same pure layout the generator draws), so the before and after stills differ in nothing else.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python lab/studies/production-integration/ech_views.py -- \
        --out runs/ech/after
    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python lab/studies/production-integration/ech_views.py -- \
        --out runs/ech/before --tabs RELEASED
"""
import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/components')]
import owner_views  # noqa: E402
import reconciled  # noqa: E402
import spec  # noqa: E402

HABITAT_VIEWS = {
    'habitat_overhead': ((48.0, -38.0, 92.0), (72.0, 0.0, 18.0)),
    'habitat_bay_side': ((70.0, -118.0, 46.0), (70.0, 0.0, 14.0)),
    'habitat_forward_quarter': ((150.0, -95.0, 70.0), (72.0, 0.0, 10.0)),
    'habitat_tab_broadside': ((58.0, 12.0, 84.0), (72.0, -24.0, 14.0)),
}


def redraw_tabs(layout):
    from architecture_parts import LOW_TAB_THICKNESS_M, _slab
    s = spec.load()[0]
    for p in reconciled.low_tab_panels(s, layout):
        o = bpy.data.objects[p['name']]
        vs, fs = _slab(p['corners'], p['normal'], LOW_TAB_THICKNESS_M)
        me = bpy.data.meshes.new(p['name']+'_'+layout); me.from_pydata(vs, [], fs); me.update()
        me.materials.append(o.data.materials[0] if o.data.materials else None)
        o.data = me; o.matrix_world = o.matrix_world.Identity(4)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--out', type=Path, required=True)
    a.add_argument('--tabs', choices=('RELEASED', 'CANOPY'))
    a.add_argument('--size', type=int, nargs=2, default=(1600, 900))
    a = a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    scene = bpy.context.scene; r = scene.render
    r.resolution_x, r.resolution_y = a.size; r.resolution_percentage = 100; r.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.background_type = 'VIEWPORT'
    sh.background_color = (0.02, 0.025, 0.035); sh.show_shadows = True; sh.show_cavity = True; sh.cavity_type = 'WORLD'
    r.image_settings.file_format = 'PNG'
    for o in bpy.data.objects:
        if '_FX_' in o.name or o.name.startswith('Field_Zone'):
            o.hide_render = True
    if a.tabs:
        redraw_tabs(a.tabs)
    a.out.mkdir(parents=True, exist_ok=True)
    cams = {k: v for k, v in owner_views.views().items() if k.startswith('owner_habitat')}
    cams.update({k: (Vector(v[0]), Vector(v[1]), 35.0) for k, v in HABITAT_VIEWS.items()})
    for name, (loc, tgt, lens) in cams.items():
        owner_views.render(owner_views.camera(f'CAM_ECH_{name}', loc, tgt, lens), a.out/f'{name}.png')


if __name__ == '__main__':
    main()
