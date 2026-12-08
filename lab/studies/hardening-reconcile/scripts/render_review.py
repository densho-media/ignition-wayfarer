"""Review renders for issue #22 (Workbench, from the built pipeline asset). STUDY.
    /snap/bin/blender -b assets/wayfarer/subsystems/WF_STRUCTURE.blend --python lab/studies/hardening-reconcile/scripts/render_review.py
Pink: collar:18-20 (SH-03 farm-collar fix, radius x 1.5); orange: the other re-sized groups and the SH-03 rings; grey: the rest."""
import bpy, math
from mathutils import Vector
from pathlib import Path
OUT = Path(bpy.path.abspath('//')).parents[2]/'lab/studies/hardening-reconcile/figures'
PINK, ORANGE, GREY = (0.95, 0.25, 0.65, 1), (0.95, 0.55, 0.1, 1), (0.55, 0.57, 0.6, 1)
def col(o):
    n = o.name
    if any(k in n for k in ('Arch_collar_18', 'Arch_collar_19', 'Arch_collar_20')): return PINK
    if any(k in n for k in ('Arch_deck_15_b4', 'Arch_frame_16', 'Arch_diag_16', 'Arch_keel_17', 'Arch_hard_SH_03')): return ORANGE
    return GREY
sc = bpy.context.scene
for o in sc.objects:
    if o.type == 'MESH':
        o.color = col(o); o.hide_render = False
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.color_type = 'OBJECT'; sh.light = 'STUDIO'; sh.show_cavity = True
sc.world = sc.world or bpy.data.worlds.new('W'); sc.render.film_transparent = False
sh.background_type = 'VIEWPORT' if hasattr(sh, 'background_type') else None
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 85
pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == 'MESH' and col(o) == PINK for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); mid = (lo+hi)/2
cam = bpy.data.objects.new('CAM22', bpy.data.cameras.new('CAM22')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 40; cam.data.clip_end = 5000
def shot(name, loc, target):
    cam.location = loc; d = Vector(target)-Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(OUT/name); bpy.ops.render.render(write_still=True)
shot('hr22_whole.jpg', (mid.x-60, -260, 140), (mid.x-60, 0, 0))
shot('hr22_collar.jpg', (mid.x+70, -55, 75), (mid.x, 0, 25))
print('collar bounds', tuple(round(v, 2) for v in lo), tuple(round(v, 2) for v in hi))
