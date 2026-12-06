"""Issue #18 review file: the habitation interior with aft down (thrust), the Thrust_Hygiene station built in, and in WORK_18_BURN_CARE (pink)
the loaded litter at its sill crossing out of the sector hatch: on the stowed hatch-side couch, bridging the gap to the overhead wall, head
end on the hatch sill (burn_care.sector_exit). Cameras stand on the aft bulkhead (the floor under thrust) with +X up.
Writes work/18-burn-habitability/REVIEW_18_BURN_CARE.blend and renders.
    /snap/bin/blender -b --factory-startup --python work/18-burn-habitability/review.py -- <render dir>"""
import sys
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT/'src/wayfarer'))
import spec, habitat_interior as hi, burn_care as bc
out = Path(sys.argv[sys.argv.index('--')+1]); out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/wayfarer/components/WF_INTERIOR_HABITATION.blend'))
s = spec.load()[0]; ex = bc.sector_exit(s, 'HABITATION'); L = s['burn_care']['litter']
couch = next(b for b in hi.zones(s, 'HABITATION') if b['name'] == ex['couch'])
ths = next(b for b in hi.zones(s, 'HABITATION') if b['zone'] == 'thrust_hygiene')
col = bpy.data.collections.new('WORK_18_BURN_CARE'); bpy.context.scene.collection.children.link(col); col.color_tag = 'COLOR_06'
mat = bpy.data.materials.new('WORK_18_Litter'); mat.diffuse_color = (1.0, .35, .7, 1.0)
F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
# the litter's underside runs from the couch-top bearing along the couch, then up the bridge to the sill; thickness toward +X (up under thrust)
px, hy = couch['max'][0], couch['min'][1]; sx, wy = px+ex['rise_to_sill_m'], hy-ex['gap_m']
z0, z1 = ex['band_z_m']; t = L['depth_m']; bridge = ex['bridge_m']
dx, dy = (sx-px)/bridge, (wy-hy)/bridge; nx, ny = -dy, dx    # normal of the bridge toward +X
if nx < 0: nx, ny = -nx, -ny
def box(name, a, b, n):
    V = [(p[0]+k*n[0]*t, p[1]+k*n[1]*t, z) for p in (a, b) for k in (0, 1) for z in (z0, z1)]
    V = [V[i] for i in (0, 1, 2, 3, 4, 5, 6, 7)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])
    me.materials.append(mat); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
box('WORK_18_Litter_On_Couch', (px, hy+ex['bearing_on_couch_m']), (px, hy), (1, 0))
box('WORK_18_Litter_Bridge', (px, hy), (sx, wy), (nx, ny))
c = Vector(((px+sx)/2, (hy+wy)/2, (z0+z1)/2))
cams = bpy.data.collections.new('WORK_18_CAMERAS'); bpy.context.scene.collection.children.link(cams)
def cam(name, at, look, lens=14):
    d = bpy.data.cameras.new(name); d.lens = lens; o = bpy.data.objects.new(name, d); cams.objects.link(o); o.location = at
    f = (look-o.location).normalized(); r = f.cross(Vector((1, 0, 0))).normalized(); u = r.cross(f)    # under thrust +X is up
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix((r, u, -f)).transposed().to_quaternion(); return o
ths_c = Vector(((ths['min'][0]+ths['max'][0])/2, (ths['min'][1]+ths['max'][1])/2, (ths['min'][2]+ths['max'][2])/2))
views = {'exit': cam('CAM_18_Hatch_Exit', Vector((-.05, -.55, .45)), c),
         'hygiene': cam('CAM_18_Hygiene', Vector((-.35, -1.55, -.05)), ths_c, 16),
         'overview': cam('CAM_18_Overview', Vector((.45, -.35, .35)), Vector((-1.3, -2.1, -1.2)), 12)}
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.show_xray = False
sc.display.shading.light = 'STUDIO'; sc.render.resolution_x, sc.render.resolution_y = 1400, 1000; sc.render.film_transparent = False
litter = [o for o in col.objects]
for k, o in views.items():
    for q in litter: q.hide_render = (k == 'hygiene')    # the hygiene view shows the station unobstructed
    sc.camera = o; sc.render.filepath = str(out/f'burn18_{k}.png'); bpy.ops.render.render(write_still=True)
for q in litter: q.hide_render = False
sc.camera = views['exit']
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work/18-burn-habitability/REVIEW_18_BURN_CARE.blend'), compress=True)
