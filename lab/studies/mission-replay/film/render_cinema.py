"""Render the cinematic edition (issue #59) from REVIEW_DPA5C.blend (make_cinema.py). Saves nothing into the file.

  /snap/bin/blender -b runs/dpa5-film/REVIEW_DPA5C.blend --python lab/studies/mission-replay/film/render_cinema.py -- --out DIR
        [--frames F0 F1] [--step K] [--stills ID:U ...] [--size W H] [--samples N] [--engine EEVEE|WORKBENCH]

Film frames (cinema.frames(): frame 1 = first frame after the title card) go to DIR/frames/c%04d.png; stills ('flip:0.5' = shot flip at half
its length) to DIR/stills/. Per frame: the DPA-4 display second of the shot sets the scene (subframe), the camera follows the shot's keys,
and the illustrative dust advances by film time at a speed proportional to the ship's speed. Software rendering: frame times are SW, relative.
"""
import argparse
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shots as S  # noqa: E402
import cinema as C  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, required=True); a.add_argument('--frames', type=int, nargs=2); a.add_argument('--step', type=int, default=1)
a.add_argument('--stills', nargs='*'); a.add_argument('--size', type=int, nargs=2, default=(1280, 720))
a.add_argument('--samples', type=int, default=16); a.add_argument('--shadow-scale', type=float, default=1.0); a.add_argument('--engine', default='EEVEE')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

scene = bpy.context.scene; r = scene.render
r.resolution_x, r.resolution_y = a.size; r.resolution_percentage = 100; r.image_settings.file_format = 'PNG'
if a.engine.upper() == 'WORKBENCH':
    r.engine = 'BLENDER_WORKBENCH'
else:
    r.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = a.samples
    if hasattr(scene.eevee, 'shadow_resolution_scale'):
        scene.eevee.shadow_resolution_scale = a.shadow_scale
    if hasattr(scene.eevee, 'shadow_pool_size'):
        scene.eevee.shadow_pool_size = '1024'
OB = bpy.data.objects
cam = OB['CAM_DPA5C']; scene.camera = cam
for mk in list(scene.timeline_markers):
    scene.timeline_markers.remove(mk)
root = OB['VAR_DPA5_SHIP_ROOT']; dust = OB['VAR_DPA5C_DUST']
streak = dust.data.shape_keys.key_blocks['STREAK']
X0 = -760.0


def smooth(u):
    return u * u * u * (u * (6 * u - 15) + 10)


def cam_at(shot, u):
    """Location, target, lens along the shot's keys: Catmull-Rom through the keys on an eased parameter."""
    keys = shot['cam']; e = smooth(u)
    if len(keys) == 1:
        k = keys[0]; return Vector(k[1]), Vector(k[2]), k[3]
    for i in range(len(keys) - 1):
        if keys[i][0] <= e <= keys[i + 1][0] or i == len(keys) - 2:
            break
    k0, k1 = keys[i], keys[i + 1]; t = 0.0 if k1[0] == k0[0] else (e - k0[0]) / (k1[0] - k0[0])
    km, k2 = keys[max(i - 1, 0)], keys[min(i + 2, len(keys) - 1)]

    def cr(p0, p1, p2, p3):
        p0, p1, p2, p3 = map(Vector, (p0, p1, p2, p3))
        return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
    return cr(km[1], k0[1], k1[1], k2[1]), cr(km[2], k0[2], k1[2], k2[2]), k0[3] + (k1[3] - k0[3]) * t


FR = C.frames()
DUST = C.dust_track()


# The DPA-4 keyframes live on the display clock; the film plays it non-linearly (holds, replays). Every animation curve is unhooked from
# its owner and evaluated by hand at the shot's display frame, so the render engine stays alive across frames (animation render).
CURVES = []


def _bags(ad):
    act = ad.action
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    out = []                                    # Blender 5 slotted actions: only this owner's slot
    for L in act.layers:
        for st in L.strips:
            cb = st.channelbag(ad.action_slot) if ad.action_slot else None
            if cb:
                out += list(cb.fcurves)
    return out


owners = list(OB) + [k for k in bpy.data.shape_keys] + [m.node_tree for m in bpy.data.materials if m.node_tree]
for ow in owners:
    ad = getattr(ow, 'animation_data', None)
    if not (ad and ad.action) or ow is cam:
        continue
    for fc in _bags(ad):
        path = fc.data_path
        if '.' in path and not path.startswith('['):
            head, attr = path.rsplit('.', 1); cont = ow.path_resolve(head)
        else:
            cont, attr = ow, path
        arr = hasattr(getattr(cont, attr), '__len__') and not isinstance(getattr(cont, attr), str)
        CURVES.append((cont, attr, fc.array_index if arr else None, fc, isinstance(getattr(cont, attr), bool)))
    ad.action = None
print('WF_CURVES', len(CURVES))


def set_frame(i):
    f, si, u, d = FR[i]; shot = C.SHOTS[si]
    fd = d * S.FPS + 1.0
    for cont, attr, idx, fc, isbool in CURVES:
        v = fc.evaluate(fd)
        if isbool:
            v = v > 0.5
        if idx is None:
            setattr(cont, attr, v)
        else:
            getattr(cont, attr)[idx] = v
    bpy.context.view_layer.update()
    loc, tgt, lens = cam_at(shot, u)
    if shot.get('ride'):
        M = root.matrix_world; pv = Vector(C.PIVOT); loc, tgt = M @ (loc - pv), M @ (tgt - pv)   # ship coordinates -> world
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    off, stretch = DUST[i]
    dust.location = (X0 + off, 0.0, 0.0); streak.value = stretch; dust.hide_render = stretch < 0.002


def on_frame(sc, *args):
    i = sc.frame_current - 1
    if 0 <= i < len(FR):
        set_frame(i)


def render(i, path):
    scene.frame_set(i + 1); set_frame(i); r.filepath = str(path); bpy.ops.render.render(write_still=True)


if a.stills:
    d = a.out / 'stills'; d.mkdir(parents=True, exist_ok=True)
    for spec in a.stills:
        sid, u = spec.split(':'); u = float(u)
        si = next(k for k, s in enumerate(C.SHOTS) if s['id'] == sid)
        cand = [k for k, (f, s_, uu, dd) in enumerate(FR) if s_ == si]
        i = min(cand, key=lambda k: abs(FR[k][2] - u))
        t0 = time.time(); render(i, d / f'{sid}_{u:.2f}.png'); print('WF_STILL', spec, round(time.time() - t0, 2), 's')
else:
    d = a.out / 'frames'; d.mkdir(parents=True, exist_ok=True)
    f0, f1 = a.frames or (1, len(FR))
    todo = [k for k in range(f0, f1 + 1, a.step) if not (d / f'c{k:04d}.png').exists()]
    if todo:
        scene.frame_start, scene.frame_end, scene.frame_step = todo[0], f1, a.step
        r.filepath = str(d / 'c####'); r.use_overwrite = False; r.use_placeholder = True
        bpy.app.handlers.frame_change_pre.append(on_frame)
        t0 = time.time(); bpy.ops.render.render(animation=True)
        print('WF_FRAMES', len(todo), 'rendered', round(time.time() - t0, 1), 's')
