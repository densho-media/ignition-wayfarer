"""Build lab/studies/fiji-drive-architecture/REVIEW_FDA6_FIJI_CROWN.blend: FDA Phase VI, the Distributed Fiji Crown candidate as the
production generators build it (the built WF_WAYFARER_001 appended once, made local and packed; opens showing it, nothing to run), and with
--render its stills. Work helper; nothing in src/ reads it.

  /snap/bin/blender -b --factory-startup --python lab/studies/fiji-drive-architecture/phase6/make_review6.py -- [--render DIR] [--samples N]

Scenes
- FDA6_PRODUCTION (opens first): the candidate ship from the pipeline (four WF_FIJI_ENGINE, hub, cradles, MRU extension, R3 blades).
  WORK_FDA6_R3_REMOVED (pink, translucent) shows the HOT area the R3 chamfer cut away; it is a review marker, not geometry.
- FDA6_ENGINE: one WF_FIJI_ENGINE at human scale; FDA6_ENGINE_CUTAWAY: the same, the near half clipped at the axis plane by the camera.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
import mathutils

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT/'src'/'wayfarer'))
import spec                         # noqa: E402
import thermal_geometry as tg       # noqa: E402
import fiji_crown as fc             # noqa: E402

A = argparse.ArgumentParser(); A.add_argument('--out', type=Path, default=TASK/'REVIEW_FDA6_FIJI_CROWN.blend')
A.add_argument('--render', type=Path); A.add_argument('--samples', type=int, default=16); A.add_argument('--size', type=int, nargs=2, default=(1600, 900))
A = A.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
S = spec.load(ROOT)[0]
SHIP_BLEND = ROOT/'assets/wayfarer/WF_WAYFARER_001.blend'
STATUS = 'FDA Phase VI production candidate (PROTOTYPE geometry, Track F); awaiting owner approval'


def coll(name, parent, color=None):
    c = bpy.data.collections.new(name)
    if parent is not None:
        parent.children.link(c)
    if color:
        c.color_tag = color
    return c


def material(name, rgb, alpha=1.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*rgb, alpha)
    return m


def camera(name, c, loc, target, lens=35, ortho=None, clip=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 8000; cd.clip_start = 0.3
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    if clip:
        cd.clip_start, cd.clip_end = clip
    o = bpy.data.objects.new(name, cd); c.objects.link(o); o.location = loc
    o.rotation_euler = (mathutils.Vector(target)-mathutils.Vector(loc)).to_track_quat('-Z', 'Z').to_euler()
    return o


def setup(scene, lights):
    scene.render.engine = 'CYCLES'; scene.cycles.samples = A.samples; scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = A.size
    items = [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = 'AgX' if 'AgX' in items else 'Filmic'
    w = bpy.data.worlds.new(f'{scene.name}_WORLD'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.014, 0.02, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.3
    scene.world = w
    for l in lights:
        scene.collection.objects.link(l)


def layer_hide(scene, c, hide=True):
    def walk(lc):
        if lc is None:
            return False
        if lc.collection == c:
            lc.exclude = hide
            return True
        return any(walk(ch) for ch in lc.children)
    for vl in scene.view_layers:
        vl.update(); walk(vl.layer_collection)


def make_all_local():
    for _ in range(6):
        n = 0
        for attr in ('collections', 'objects', 'meshes', 'curves', 'materials', 'node_groups', 'actions', 'images', 'texts', 'lights', 'cameras', 'fonts'):
            for idb in list(getattr(bpy.data, attr)):
                if idb.library is not None:
                    try:
                        idb.make_local(); n += 1
                    except Exception:
                        pass
        if n == 0:
            break
    for lib in list(bpy.data.libraries):
        try:
            bpy.data.libraries.remove(lib)
        except Exception:
            pass


def r3_markers(c):
    """Pink translucent triangle per HOT blade: the corner the R3 chamfer removed (ship frame)."""
    ch = tg.chamfer(S); d = tg.blade_of(S); m = material('WORK_FDA6_R3_REMOVED', (1.0, 0.45, 0.75), 0.35, 0.4)
    x0 = d['aft_x_m']; r0, r1 = d['root_radius_m'], d['outer_radius_m']
    for j in range(S['radiators']['count']):
        a = math.radians(S['prototype']['radiator_phase_deg']+j*S['radiators']['separation_deg'])
        P = lambda x, r: (x, r*math.cos(a), r*math.sin(a))
        vs = [P(x0, r0), P(x0, r1), P(x0+ch['a'], r1)]
        me = bpy.data.meshes.new(f'WORK_FDA6_R3_Removed_{j+1}'); me.from_pydata(vs, [], [(0, 1, 2)]); me.materials.append(m)
        o = bpy.data.objects.new(me.name, me); c.objects.link(o); o['wf_status'] = 'review marker: HOT area removed by R3 (not geometry)'


def human(c, at):
    import vertex_engine as ve
    vs, fs = ve.tube_mesh([at, (at[0], at[1], at[2]+1.8)], 0.25, 12)
    me = bpy.data.meshes.new('HUMAN_SCALE_1_8M'); me.from_pydata(vs, [], fs); me.materials.append(material('HUMAN', (0.95, 0.75, 0.2), 1.0, 0.4))
    o = bpy.data.objects.new(me.name, me); c.objects.link(o)


def main():
    for s in list(bpy.data.scenes)[1:]:
        bpy.data.scenes.remove(s)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    first = bpy.data.scenes[0]; first.name = 'FDA6_PRODUCTION'
    with bpy.data.libraries.load(str(SHIP_BLEND), link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == 'GEN_WF_WAYFARER_001']
    gen = dst.collections[0]; make_all_local()
    cams = coll('WORK_FDA6_CAMERAS', None); cams.use_fake_user = True
    sun_d = bpy.data.lights.new('FDA6_SUN', 'SUN'); sun_d.energy = 4.0
    sun = bpy.data.objects.new('FDA6_SUN', sun_d); sun.rotation_euler = (math.radians(55), math.radians(-30), math.radians(40))
    fill_d = bpy.data.lights.new('FDA6_FILL', 'SUN'); fill_d.energy = 0.8
    fill = bpy.data.objects.new('FDA6_FILL', fill_d); fill.rotation_euler = (math.radians(-60), math.radians(150), math.radians(-20))
    L = (sun, fill); renders = []
    setup(first, L); first.collection.children.link(gen)
    for c in gen.children_recursive:
        if c.name.split('.')[0] in ('40_SIM_RIG', '30_CAMERAS'):
            layer_hide(first, c)
    r3 = coll('WORK_FDA6_R3_REMOVED', first.collection, 'COLOR_06'); r3_markers(r3)
    import vertex_cluster as vc
    env = fc.envelope(S); aft = vc.stations(S)['engine_aft']; hx0 = tg.blade_of(S)['aft_x_m']; xc = 0.5*(aft-168.0)
    views = dict(aft3q=((aft-95, -120, 70), (xc+6, 0, -4), 35, None), side=((-25, -900, 0), (-25, 0, 0), 35, 480),
                 rear=((aft-260, -40, 30), (aft+20, 0, 0), 40, None), district=((xc-38, -62, 34), (xc+2, 0, 0), 30, None),
                 r3_root=((hx0-70, -95, 80), (hx0+12, 0, 8), 30, None), maintenance=((-150, -30, 34), (-170, 0, 6), 28, None))
    for v, (loc, tgt, lens, ortho) in views.items():
        c = camera(f'CAM_FDA6_{v.upper()}', cams, loc, tgt, lens=lens, ortho=ortho); renders.append((first, c, f'fda6_{v}'))
    first.camera = renders[0][1]
    eng = bpy.data.collections.get('WF_FIJI_ENGINE')
    if eng is not None:
        mid = env['x0']/2
        for name, cut in (('FDA6_ENGINE', None), ('FDA6_ENGINE_CUTAWAY', (40.0, 400.0))):
            se = bpy.data.scenes.new(name); setup(se, L); hold = coll(f'{name}_SET', se.collection)
            e = bpy.data.objects.new(f'{name}_INSTANCE', None); e.instance_type = 'COLLECTION'; e.instance_collection = eng; hold.objects.link(e)
            human(hold, (mid+4, -7.0, -1.0))
            loc = (mid+30, -34, 18) if cut is None else (mid, -40, 0)
            ce = camera(f'CAM_{name}', cams, loc, (mid, 0, 0), 35 if cut is None else 30, clip=cut); se.camera = ce
            renders.append((se, ce, name.lower()))
    for s in bpy.data.scenes:
        s.collection.children.link(cams); layer_hide(s, cams)
    note = bpy.data.texts.new('README_FDA6'); note.write(__doc__+'\nStatus: '+STATUS+'\nValues: phase6/REPORT_P6.md, data/architecture/fiji_crown.json\n')
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = first
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(A.out), compress=True)
    print('SAVED', A.out, flush=True)
    if A.render:
        A.render.mkdir(parents=True, exist_ok=True)
        for s, cam, name in renders:
            s.camera = cam; s.render.filepath = str(A.render/f'{name}.png')
            bpy.ops.render.render(write_still=True, scene=s.name)
            print('RENDERED', name, flush=True)


main()
