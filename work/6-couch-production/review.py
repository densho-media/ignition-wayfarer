"""Issue #6 review file: the habitation interior with the production couch (stowed, COAST) and, in WORK_6_COUCH_BURN (pink), the burn pose
of Burn_Couch_1 for comparison; a framed camera. Writes work/6-couch-production/REVIEW_6_COUCH.blend and two renders.
    /snap/bin/blender -b --factory-startup --python work/6-couch-production/review.py -- <render dir>"""
import sys, math
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT/'src/wayfarer'))
import spec, habitat_interior as hi, acceleration_couch as ac
out = Path(sys.argv[sys.argv.index('--')+1]); out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'assets/wayfarer/components/WF_INTERIOR_HABITATION.blend'))
s = spec.load()[0]; b = next(q for q in hi.zones(s, 'HABITATION') if q['name'] == 'Burn_Couch_1')
col = bpy.data.collections.new('WORK_6_COUCH_BURN'); bpy.context.scene.collection.children.link(col); col.color_tag = 'COLOR_06'
mat = bpy.data.materials.new('WORK_6_Burn_Pose'); mat.diffuse_color = (1.0, .35, .7, .55)
F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
V, Fa = [], []
for name, m, q in ac.place(s, b, 'burn'):
    n = len(V); V += q; Fa += [tuple(n+i for i in f) for f in F]
me = bpy.data.meshes.new('WORK_6_Burn_Couch_1_Burn_Pose'); me.from_pydata(V, [], Fa); me.materials.append(mat)
ob = bpy.data.objects.new(me.name, me); col.objects.link(ob)
# The component is in the sector frame (+X fore, -Y up); frame the couch from the passage side, eye height, and from above the aisle.
c = Vector(((b['min'][0]+b['max'][0])/2, -1.0, (b['min'][2]+b['max'][2])/2))
cams = bpy.data.collections.new('WORK_6_CAMERAS'); bpy.context.scene.collection.children.link(cams)
def cam(name, at):
    d = bpy.data.cameras.new(name); d.lens = 14; o = bpy.data.objects.new(name, d); cams.objects.link(o); o.location = at
    f = (c-o.location).normalized(); r = f.cross(Vector((0, -1, 0))).normalized(); u = r.cross(f)    # the sector frame has -Y up
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix((r, u, -f)).transposed().to_quaternion(); return o
# Both cameras stand in the CIRC-001 passage (x -1.15 to -0.40), one toward couch 2, one beside the lockers of couch 1.
views = {'passage': cam('CAM_6_Passage', Vector((-.42, -1.6, -.2))), 'side': cam('CAM_6_Side', Vector((-.45, -1.5, 2.35)))}
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.show_xray = False
sc.display.shading.light = 'STUDIO'; sc.render.resolution_x, sc.render.resolution_y = 1400, 1000; sc.render.film_transparent = False
for k, o in views.items():
    for pose, hide in (('coast', True), ('burn', False)):
        ob.hide_render = hide
        sc.camera = o; sc.render.filepath = str(out/f'couch6_{k}_{pose}.png'); bpy.ops.render.render(write_still=True)
ob.hide_render = False
sc.camera = views['passage']
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work/6-couch-production/REVIEW_6_COUCH.blend'), compress=True)
