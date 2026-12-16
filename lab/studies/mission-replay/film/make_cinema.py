"""Cinematic edition: build REVIEW_DPA5C.blend from the engineering edition's scene (REVIEW_DPA5.blend, make_scene.py) and give it the
cinematic look. Production geometry, data and the DPA-4 keyframes are untouched; the file opens on the establishing view (frame 1);
render_cinema.py renders the film from it.

EC-3 (#107), the current production ship: REVIEW_DPA5.blend is built on the production assets, which already carry the closed Bow Shield with
its stowed EYE turrets, the stern Lance, the Crown girder, the rerouted collar legs, the Dust Protection System and the LOW tab canopy. The
production turret parts (EYE_Facet/Aperture/Pylon/Arm/Lid) and Stern_Lance stages coincide with the DPA-3 ones at rest; they are hidden so
that only the DPA-3 copies move on the DPA-4 timeline (no duplicate optics).

  /snap/bin/blender -b --factory-startup --python lab/studies/mission-replay/film/make_cinema.py -- --dpa5 runs/ec3-film/REVIEW_DPA5.blend \
      --out runs/ec3-film/REVIEW_DPA5C.blend

#59, the earlier lab candidates on the released ship (the committed dpa5_cinema_film.mp4; reproduce at its source commit):

  /snap/bin/blender -b --factory-startup --python lab/studies/mission-replay/film/make_cinema.py -- --dpa5 runs/dpa5-film/REVIEW_DPA5.blend \
      --closure runs/brow-closure/FWD_CANDIDATE.blend --hcb runs/hcb/REVIEW_HCB.blend --out runs/dpa5-film/REVIEW_DPA5C.blend

#59 selected configuration (the candidate directions accepted on #51 and #57, still lab candidates, not production):
- Brow EYE closure (#51, B1): the four Brow wells, their telescopes and the outer-Eye truss are hidden; the forward generator's closure parts
  (lab/variants/brow-eye-closure, gen_closure.py) take their place. The optics live only in the DPA-3 turret heads: no duplicate optics.
- Habitat district (#57, H2): the twelve ring-side collar legs land on the x 55.51 body nodes. The LOW radiator tabs stay at their released
  station: their move is conditional on a thermal check and is not shown.
- Crown thrust transfer (#57, H1): the thrust girder, A-frames and flank struts at the released Crown station (dx 0), screened at the
  verified 21.77 MN only. The 2 m aft shift and the higher-thrust ratings (#74) are not shown.

Look (display only, no physics): Eevee, AgX, one sun, a dark star field; plumes drawn as a luminous white core fading along its length
(propulsion stream) and, in WIDE mode, a faint broad cyan envelope (the proposed FD-DPA-P spread, unverified, zero credit); fine illustrative
dust (VAR_DPA5C_DUST) that disappears at the hull and, while the wide envelope is lit, mostly fades at its boundary with a residual share
passing through (a SPECULATIVE visualization: effectiveness OPEN). The engineering overlays (velocity and thrust arrows, sight beams, labels)
are hidden: the film's 2-D attitude inset carries the directions.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import shots as S  # noqa: E402
import cinema as C  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument('--dpa5', type=Path, required=True); a.add_argument('--closure', type=Path); a.add_argument('--hcb', type=Path)
a.add_argument('--out', type=Path, required=True)
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
ON_PRODUCTION = a.closure is None and a.hcb is None

LAB = 'lab.mission-replay.cinema'
G = json.loads((ROOT / 'lab/variants/brow-eye-closure/results/closure_geometry.json').read_text())
D2 = json.loads((ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json').read_text())
ENGINES = ('N1', 'N2', 'N3', 'N4')

bpy.ops.wm.open_mainfile(filepath=str(a.dpa5))
scene = bpy.context.scene; vl = bpy.context.view_layer; OB = bpy.data.objects
scene.frame_set(1)
root = OB['VAR_DPA5_SHIP_ROOT']
inv = root.matrix_world.inverted()          # yaw 0 at frame 1: ship coordinates = world coordinates + nothing
top = bpy.data.collections.new('VAR_DPA5C'); scene.collection.children.link(top); top.color_tag = 'COLOR_07'
top['wf_owner'] = LAB; top['source'] = 'lab/studies/mission-replay/results/dpa4_film.json'; top['inputs_hash'] = S.FILM['inputs_hash']


def sub(name):
    c = bpy.data.collections.new(name); top.children.link(c); c.color_tag = 'COLOR_07'; return c


def hide(o):
    o.hide_render = True; o.hide_viewport = True


def show(o):
    o.hide_render = False; o.hide_viewport = False


def ride(o):
    o.parent = root; o.matrix_parent_inverse = inv


def strip_anim(o):
    o.animation_data_clear()


# ---------- the configuration -------------------------------------------------------------------------------------------------------
PRODUCTION_TWINS = tuple(f'EYE_{part}_{j:02}' for part in ('Facet', 'Aperture', 'Pylon', 'Arm', 'Lid') for j in range(1, 5))


def hide_production_twins():
    """The production turrets and Lance at rest coincide with the DPA-3 ones; only the DPA-3 copies move on the timeline."""
    twins = [o for o in OB if o.name in PRODUCTION_TWINS or o.name.startswith('Stern_Lance_')]
    assert len([o for o in twins if o.name.startswith('EYE_Pylon_')]) == 4, 'the production ship must carry the four EYE turrets'
    for o in twins:
        hide(o); o['ec3'] = 'production part at rest; its DPA-3 twin moves on the DPA-4 timeline (hidden, not deleted)'
    print('WF_PRODUCTION twins hidden', len(twins))


if ON_PRODUCTION:
    hide_production_twins()
else:
    GONE = set(G['removed_names']) | set(G['modified_names'])
    NEW = set(G['added_names']) | set(G['modified_names'])
    OPTICS = {f'EYE_Facet_{j:02}' for j in range(1, 5)} | {f'EYE_Aperture_{j:02}' for j in range(1, 5)}
    n_hidden = 0
    for o in OB:
        if o.name in GONE or o.name in OPTICS:
            hide(o); o['dpa59'] = 'replaced by the #51 Brow closure candidate (hidden, not deleted)'; n_hidden += 1
    cc = sub('VAR_DPA5C_BROW_CLOSURE')
    with bpy.data.libraries.load(str(a.closure)) as (src, dst):
        dst.objects = [n for n in src.objects if n in NEW]
    n_new = 0
    for o in dst.objects:
        if o is None:
            continue
        o.name = 'VAR_CLOSE_' + o.name.split('.')[0]; cc.objects.link(o); strip_anim(o); show(o); ride(o); n_new += 1
        o['wf_owner'] = LAB; o['dpa59'] = 'Brow closure part (forward generator without the EYE wells, #51); CANDIDATE'
    print('WF_CLOSURE hidden', n_hidden, 'added', n_new)

    hc = sub('VAR_DPA5C_HABITAT_CROWN')
    want = lambda n: (n == 'VAR_HD_Arch_collar_14_kept' or n.startswith(('VAR_HD_Collar_Leg_', 'VAR_HD_Leg_Foot_', 'VAR_CT_0_'))
                      or n == 'VAR_CT_Cluster_kept' or (n.startswith('VAR_CT_') and n.endswith('_0')) or n.startswith('VAR_CT_0_Node_'))
    with bpy.data.libraries.load(str(a.hcb)) as (src, dst):
        dst.objects = [n for n in src.objects if want(n)]
    mat_struct = OB['CL_STRUCTURE_structure'].active_material if 'CL_STRUCTURE_structure' in OB else None
    mat_collar = OB['Arch_collar_14'].active_material if 'Arch_collar_14' in OB else None
    n_hcb = 0
    for o in dst.objects:
        if o is None:
            continue
        hc.objects.link(o); strip_anim(o); show(o); ride(o); n_hcb += 1
        o['wf_owner'] = LAB; o['dpa59'] = '#57 candidate (collar-leg reroute or Crown girder at the released station); CANDIDATE'
        m = mat_collar if o.name.startswith('VAR_HD_') else mat_struct
        if m is not None and o.type == 'MESH':
            o.data.materials.clear(); o.data.materials.append(m)
    for n in ('Arch_collar_14', 'CL_STRUCTURE_structure'):
        if n in OB:
            hide(OB[n]); OB[n]['dpa59'] = 'replaced by its #57 candidate copy (hidden, not deleted)'
    print('WF_HCB added', n_hcb)
    for lib in list(bpy.data.libraries):
        for idt in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.node_groups, bpy.data.images):
            for idb in list(idt):
                if idb.library == lib:
                    idb.make_local()
        bpy.data.libraries.remove(lib)

# ---------- engineering overlays out (the film inset carries the directions) --------------------------------------------------------
for o in OB:
    if (o.name.startswith(('VAR_DPA3_VEC', 'VAR_DPA3_CAPTION', 'VAR_DPA2_GAUGE', 'VAR_DPA2_LABEL')) or '_BEAM' in o.name
            or o.name == 'VAR_DPA5_DUST' or o.type == 'FONT'):
        strip_anim(o); hide(o)
    if o.type == 'LIGHT':
        hide(o)


# ---------- materials --------------------------------------------------------------------------------------------------------------
def node(nt, kind, loc=(0, 0), **inputs):
    n = nt.nodes.new(kind); n.location = loc
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def frame_driver(sock, expr):
    d = sock.driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = expr


def glow_mat(name, rgb, strength, length, core_pow=2.2, fade_pow=1.4, noise=0.25, edge=0.0):
    """Additive glow along an object's local +Z (0..length): bright core facing the camera, fading with length, slow variation."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial', (900, 0))
    tc = node(nt, 'ShaderNodeTexCoord', (-900, 0))
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-700, 0)); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    t = node(nt, 'ShaderNodeMath', (-500, 100)); t.operation = 'DIVIDE'; t.inputs[1].default_value = length
    nt.links.new(sep.outputs['Z'], t.inputs[0])
    t1 = node(nt, 'ShaderNodeMath', (-350, 100)); t1.operation = 'SUBTRACT'; t1.inputs[0].default_value = 1.0; t1.use_clamp = True
    nt.links.new(t.outputs[0], t1.inputs[1])
    fade = node(nt, 'ShaderNodeMath', (-200, 100)); fade.operation = 'POWER'; fade.inputs[1].default_value = fade_pow
    nt.links.new(t1.outputs[0], fade.inputs[0])
    lw = node(nt, 'ShaderNodeLayerWeight', (-500, -150)); lw.inputs['Blend'].default_value = 0.5
    inv_f = node(nt, 'ShaderNodeMath', (-350, -150)); inv_f.operation = 'SUBTRACT'; inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv_f.inputs[1])
    core = node(nt, 'ShaderNodeMath', (-200, -150)); core.operation = 'POWER'; core.inputs[1].default_value = core_pow
    nt.links.new(inv_f.outputs[0], core.inputs[0])
    if edge:
        e = node(nt, 'ShaderNodeMath', (-200, -300)); e.operation = 'MULTIPLY'; e.inputs[1].default_value = edge
        nt.links.new(lw.outputs['Facing'], e.inputs[0])
        c2 = node(nt, 'ShaderNodeMath', (-60, -200)); c2.operation = 'ADD'; nt.links.new(core.outputs[0], c2.inputs[0]); nt.links.new(e.outputs[0], c2.inputs[1])
        core = c2
    nz = node(nt, 'ShaderNodeTexNoise', (-500, -450)); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 0.08
    nz.inputs['Detail'].default_value = 3.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    frame_driver(nz.inputs['W'], 'frame / 30.0')
    nr = node(nt, 'ShaderNodeMapRange', (-300, -450)); nr.inputs['To Min'].default_value = 1.0 - noise; nr.inputs['To Max'].default_value = 1.0 + noise
    nt.links.new(nz.outputs['Fac'], nr.inputs['Value'])
    m1 = node(nt, 'ShaderNodeMath', (0, 50)); m1.operation = 'MULTIPLY'; nt.links.new(fade.outputs[0], m1.inputs[0]); nt.links.new(core.outputs[0], m1.inputs[1])
    m2 = node(nt, 'ShaderNodeMath', (150, 50)); m2.operation = 'MULTIPLY'; nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(nr.outputs['Result'], m2.inputs[1])
    m3 = node(nt, 'ShaderNodeMath', (300, 50)); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = strength; nt.links.new(m2.outputs[0], m3.inputs[0])
    em = node(nt, 'ShaderNodeEmission', (500, 50)); em.inputs['Color'].default_value = (*rgb, 1); nt.links.new(m3.outputs[0], em.inputs['Strength'])
    tr = node(nt, 'ShaderNodeBsdfTransparent', (500, -100))
    add = node(nt, 'ShaderNodeAddShader', (700, 0)); nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(tr.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND'), ('use_backface_culling', False)):
        if hasattr(m, attr):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    m.diffuse_color = (*rgb, 0.3); m['wf_owner'] = LAB
    return m


PLUME_LEN = 140.0
M_CORE = glow_mat('VAR_DPA5C_STREAM_CORE', (1.0, 0.97, 0.92), 14.0, PLUME_LEN * 0.75, core_pow=3.0, fade_pow=1.6)
M_NARROW = glow_mat('VAR_DPA5C_STREAM_HALO', (0.80, 0.88, 1.0), 2.2, PLUME_LEN, core_pow=2.0, fade_pow=2.2)
M_WIDE = glow_mat('VAR_DPA5C_PROTECTION_ENVELOPE', (0.25, 0.85, 1.0), 0.10, PLUME_LEN, core_pow=1.0, fade_pow=1.4, noise=0.35, edge=0.25)
M_FIELD = glow_mat('VAR_DPA5C_LANCE_FIELD', (0.70, 0.45, 1.0), 0.6, 30.0, core_pow=1.0, fade_pow=0.6, noise=0.4)
pl = sub('VAR_DPA5C_STREAMS')
for e in ENGINES:
    n = OB[f'VAR_DPA3_{e}_PLUME_NARROW']; w = OB[f'VAR_DPA3_{e}_PLUME_WIDE']
    n.data.materials.clear(); n.data.materials.append(M_NARROW)
    w.data.materials.clear(); w.data.materials.append(M_WIDE)
    core = n.copy(); core.data = n.data.copy(); core.name = f'VAR_DPA5C_{e}_STREAM_CORE'; pl.objects.link(core)
    core.data.materials.clear(); core.data.materials.append(M_CORE); core.animation_data_clear()
    core.scale = (0.35, 0.35, 0.75)          # local axes of the envelope cone: radial x, y; +Z along the exhaust
    core['wf_owner'] = LAB; core['note'] = 'display: luminous core of the propulsion stream (white), not to scale'
    for r in S.ROWS:
        f = S.frame_of(r['display_s']); on = r['plumes'][e] != 'OFF'
        core.hide_render = not on; core.hide_viewport = not on
        core.keyframe_insert('hide_render', frame=f); core.keyframe_insert('hide_viewport', frame=f)
        nar = r['plumes'][e] == 'NARROW' or r['plumes'][e] == 'WIDE'   # the stream halo burns in both modes; WIDE adds the envelope
        n.hide_render = not nar; n.hide_viewport = not nar
        n.keyframe_insert('hide_render', frame=f); n.keyframe_insert('hide_viewport', frame=f)
fz = OB['VAR_DPA3_LANCE_FIELD_ZONE']; fz.data.materials.clear(); fz.data.materials.append(M_FIELD)
for o in [OB[f'VAR_DPA5C_{e}_STREAM_CORE'] for e in ENGINES] + [OB[f'VAR_DPA3_{e}_PLUME_NARROW'] for e in ENGINES]:
    ad = o.animation_data
    if ad and ad.action:
        for layer in getattr(ad.action, 'layers', []):
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points:
                            kp.interpolation = 'CONSTANT'
        for fc in getattr(ad.action, 'fcurves', []):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'

# ---------- fine illustrative dust ----------------------------------------------------------------------------------------------------
dc = sub('VAR_DPA5C_DUST')
seed = 590021


def rnd():
    global seed
    seed = (seed * 1103515245 + 12345) % 2147483648
    return seed / 2147483648.0


T = S.DUST_TILE_M
vs, fs, rands, along, tails = [], [], [], [], []
for i in range(4500):
    x = rnd() * 2 * T; y = (rnd() * 2 - 1) * 330.0; z = (rnd() * 2 - 1) * 330.0
    rr = rnd(); w = 0.04 + 0.16 * rnd() ** 2; ln = 0.4 + 0.6 * rnd()
    b = len(vs)
    for dx in (0.0, 1.0):                     # two crossed ribbons along +X; the tail end stretches with speed (shape key)
        vs += [(x + dx, y - w, z), (x + dx, y + w, z), (x + dx, y, z - w), (x + dx, y, z + w)]
        rands += [rr] * 4; along += [dx] * 4; tails += [(dx > 0, ln)] * 4
    fs += [(b, b + 1, b + 5, b + 4), (b + 2, b + 3, b + 7, b + 6)]
me = bpy.data.meshes.new('VAR_DPA5C_DUST'); me.from_pydata(vs, [], fs); me.update()
for name, vals in (('rand', rands), ('along', along)):
    at = me.attributes.new(name, 'FLOAT', 'POINT'); at.data.foreach_set('value', vals)
dust = bpy.data.objects.new('VAR_DPA5C_DUST', me); dc.objects.link(dust); dust.visible_shadow = False
dust['wf_owner'] = LAB
dust['note'] = ('ILLUSTRATIVE dust in the departure frame (flowing -X). Grain size, density and flux are not to scale; speed and streak length '
                'scale with ship speed for display. The fade at the wide envelope is a SPECULATIVE visualization (FD-DPA-P OPEN, zero credit).')
dust.shape_key_add(name='BASIS'); sk = dust.shape_key_add(name='STREAK', from_mix=False)
for i, (tl, ln) in enumerate(tails):
    if tl:
        sk.data[i].co.x += S.DUST_STREAK_M * 0.55 * ln - 1.0

m = bpy.data.materials.new('VAR_DPA5C_DUST'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
out = node(nt, 'ShaderNodeOutputMaterial', (1400, 0))
rnd_a = node(nt, 'ShaderNodeAttribute', (-1200, 300)); rnd_a.attribute_name = 'rand'
alg = node(nt, 'ShaderNodeAttribute', (-1200, 150)); alg.attribute_name = 'along'
tc = node(nt, 'ShaderNodeTexCoord', (-1400, -200)); tc.object = root          # ship coordinates (turn with the ship)
sep = node(nt, 'ShaderNodeSeparateXYZ', (-1200, -200)); nt.links.new(tc.outputs['Object'], sep.inputs[0])
# ship coordinates relative to the pivot: x_ship = Xobj + pivot.x
xs = node(nt, 'ShaderNodeMath', (-1000, -150)); xs.operation = 'ADD'; xs.inputs[1].default_value = root.location.x
nt.links.new(sep.outputs['X'], xs.inputs[0])
yz = node(nt, 'ShaderNodeCombineXYZ', (-1000, -300)); nt.links.new(sep.outputs['Y'], yz.inputs['Y']); nt.links.new(sep.outputs['Z'], yz.inputs['Z'])
rad = node(nt, 'ShaderNodeVectorMath', (-850, -300)); rad.operation = 'LENGTH'; nt.links.new(yz.outputs[0], rad.inputs[0])


def mth(op, a_, b_=None, loc=(0, 0), clamp=False):
    n = node(nt, 'ShaderNodeMath', loc); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a_, b_)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


# hull mask: nothing drawn inside the ship's bounding capsule (x -215..186, r < 62 m; the ring bay to r 95 m)
inside_x = mth('MULTIPLY', mth('GREATER_THAN', xs.outputs[0], -215.0), mth('LESS_THAN', xs.outputs[0], 186.0), (-700, -100))
ring_r = mth('ADD', 62.0, mth('MULTIPLY', 33.0, mth('MULTIPLY', mth('GREATER_THAN', xs.outputs[0], 40.0), mth('LESS_THAN', xs.outputs[0], 100.0))), (-700, -250))
inside_r = mth('LESS_THAN', rad.outputs[0], ring_r, (-550, -250))
hull = mth('MULTIPLY', inside_x, inside_r, (-400, -150))
# wide envelope (braking, engine first): ship x < -190 and r < 20 + (-190 - x) * tan(theta_wide); 'envelope' is keyed 0/1 from the rows
th_w = math.radians(D2['poses']['WIDE']['theta_deg'])
envv = node(nt, 'ShaderNodeValue', (-900, -500)); envv.label = 'envelope'; envv.name = 'envelope'
dx_ = mth('SUBTRACT', -190.0, xs.outputs[0], (-850, -450))
cone_r = mth('ADD', 20.0, mth('MULTIPLY', mth('MAXIMUM', dx_, 0.0), math.tan(th_w)), (-700, -450))
in_cone = mth('MULTIPLY', mth('LESS_THAN', rad.outputs[0], cone_r), mth('MULTIPLY', mth('GREATER_THAN', dx_, 0.0), mth('LESS_THAN', dx_, 150.0)), (-550, -450))
deflect = mth('MULTIPLY', mth('MULTIPLY', in_cone, envv.outputs[0]), mth('GREATER_THAN', rnd_a.outputs['Fac'], 0.25), (-400, -450))  # 25 % residual
gone = mth('MAXIMUM', hull, deflect, (-250, -300))
keep = mth('SUBTRACT', 1.0, gone, (-100, -300))
# boundary glint: the deflected share flashes faintly in the outer 6 m of the envelope (conceptual)
shell = mth('MULTIPLY', mth('GREATER_THAN', rad.outputs[0], mth('SUBTRACT', cone_r, 6.0)), deflect, (-250, -600))
# brightness: random per grain, fading toward the tail
tailf = mth('SUBTRACT', 1.0, mth('MULTIPLY', alg.outputs['Fac'], 0.9), (-900, 150))
br = mth('MULTIPLY', mth('ADD', 0.25, mth('MULTIPLY', rnd_a.outputs['Fac'], 0.75)), tailf, (-700, 200))
lum = mth('MULTIPLY', mth('MULTIPLY', br, keep), 0.55, (100, 100))
glint = mth('MULTIPLY', mth('MULTIPLY', shell, tailf), 5.0, (100, -500))
em = node(nt, 'ShaderNodeEmission', (500, 100)); em.inputs['Color'].default_value = (0.92, 0.86, 0.74, 1)
nt.links.new(lum, em.inputs['Strength'])
em2 = node(nt, 'ShaderNodeEmission', (500, -150)); em2.inputs['Color'].default_value = (0.55, 0.95, 1.0, 1)
nt.links.new(glint, em2.inputs['Strength'])
add1 = node(nt, 'ShaderNodeAddShader', (750, 0)); nt.links.new(em.outputs[0], add1.inputs[0]); nt.links.new(em2.outputs[0], add1.inputs[1])
tr = node(nt, 'ShaderNodeBsdfTransparent', (750, -200))
add2 = node(nt, 'ShaderNodeAddShader', (1000, 0)); nt.links.new(add1.outputs[0], add2.inputs[0]); nt.links.new(tr.outputs[0], add2.inputs[1])
nt.links.new(add2.outputs[0], out.inputs['Surface'])
for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND'), ('use_backface_culling', False)):
    if hasattr(m, attr):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
me.materials.append(m)
for r in S.ROWS:
    envv.outputs[0].default_value = 1.0 if any(v == 'WIDE' for v in r['plumes'].values()) else 0.0
    envv.outputs[0].keyframe_insert('default_value', frame=S.frame_of(r['display_s']))
for fc in (m.node_tree.animation_data.action.fcurves if hasattr(m.node_tree.animation_data.action, 'fcurves') else
           [fc for L in m.node_tree.animation_data.action.layers for st in L.strips for cb in st.channelbags for fc in cb.fcurves]):
    for kp in fc.keyframe_points:
        kp.interpolation = 'CONSTANT'
dust.location = (-760.0, 0.0, 0.0)

# ---------- world, sun, camera, render settings ------------------------------------------------------------------------------------
w = bpy.data.worlds.new('VAR_DPA5C_WORLD'); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
wo = node(nt, 'ShaderNodeOutputWorld', (800, 0))
tcw = node(nt, 'ShaderNodeTexCoord', (-800, 0))
vor = node(nt, 'ShaderNodeTexVoronoi', (-600, 0)); vor.inputs['Scale'].default_value = 260.0
nt.links.new(tcw.outputs['Generated'], vor.inputs['Vector'])
st = node(nt, 'ShaderNodeMapRange', (-400, 0)); st.inputs['From Min'].default_value = 0.0; st.inputs['From Max'].default_value = 0.05
st.inputs['To Min'].default_value = 1.0; st.inputs['To Max'].default_value = 0.0; st.clamp = True
nt.links.new(vor.outputs['Distance'], st.inputs['Value'])
gate = node(nt, 'ShaderNodeMapRange', (-400, -200)); gate.inputs['From Min'].default_value = 0.72; gate.inputs['From Max'].default_value = 1.0
gate.clamp = True; nt.links.new(vor.outputs['Color'], gate.inputs['Value'])
s1 = mth.__wrapped__ if hasattr(mth, '__wrapped__') else None
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.location = (-200, 0)
nt.links.new(st.outputs[0], mul.inputs[0]); nt.links.new(gate.outputs[0], mul.inputs[1])
mul2 = nt.nodes.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.location = (0, 0); mul2.inputs[1].default_value = 12.0
nt.links.new(mul.outputs[0], mul2.inputs[0])
bg = node(nt, 'ShaderNodeBackground', (200, 0)); bg.inputs['Color'].default_value = (1.0, 0.97, 0.92, 1)
nt.links.new(mul2.outputs[0], bg.inputs['Strength'])
amb = node(nt, 'ShaderNodeBackground', (200, -200)); amb.inputs['Color'].default_value = (0.030, 0.036, 0.052, 1); amb.inputs['Strength'].default_value = 1.0
lp = node(nt, 'ShaderNodeLightPath', (200, 250))
mixs = node(nt, 'ShaderNodeMixShader', (450, 0)); nt.links.new(lp.outputs['Is Camera Ray'], mixs.inputs['Fac'])
nt.links.new(amb.outputs[0], mixs.inputs[1])
blk = node(nt, 'ShaderNodeBackground', (200, -400)); blk.inputs['Color'].default_value = (0.0016, 0.0019, 0.0028, 1)
addw = node(nt, 'ShaderNodeAddShader', (450, -150)); nt.links.new(blk.outputs[0], addw.inputs[0]); nt.links.new(bg.outputs[0], addw.inputs[1])
nt.links.new(addw.outputs[0], mixs.inputs[2]); nt.links.new(mixs.outputs[0], wo.inputs['Surface'])

lc = sub('VAR_DPA5C_LIGHT')
sun = bpy.data.lights.new('VAR_DPA5C_SUN', 'SUN'); sun.energy = 9.0; sun.color = (1.0, 0.96, 0.90); sun.angle = math.radians(0.6)
so = bpy.data.objects.new('VAR_DPA5C_SUN', sun); lc.objects.link(so)
so.rotation_euler = (math.radians(58), math.radians(0), math.radians(-128))   # from ahead-left and above in the departure frame
fill = bpy.data.lights.new('VAR_DPA5C_FILL', 'SUN'); fill.energy = 0.8; fill.color = (0.55, 0.65, 1.0)
fo = bpy.data.objects.new('VAR_DPA5C_FILL', fill); lc.objects.link(fo); fo.rotation_euler = (math.radians(-120), 0, math.radians(60))

camd = bpy.data.cameras.new('CAM_DPA5C'); camd.clip_start = 1.0; camd.clip_end = 9000.0; camd.sensor_width = 36.0
cam = bpy.data.objects.new('CAM_DPA5C', camd); lc.objects.link(cam); scene.camera = cam
for mk in list(scene.timeline_markers):
    scene.timeline_markers.remove(mk)
k0 = C.SHOTS[0]['cam'][0]
cam.location = k0[1]; cam.rotation_euler = (Vector(k0[2]) - Vector(k0[1])).to_track_quat('-Z', 'Y').to_euler(); camd.lens = k0[3]

r = scene.render; r.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
for attr, val in (('use_shadows', True), ('use_raytracing', False), ('use_gtao', True), ('shadow_ray_count', 1), ('shadow_step_count', 4)):
    if hasattr(scene.eevee, attr):
        try:
            setattr(scene.eevee, attr, val)
        except Exception:
            pass
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
scene.view_settings.exposure = 0.3
r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
r.film_transparent = False

top['review'] = (('Cinematic edition of the DPA-4 reference leg on the current production ship (EC-3, issue #107): DPA-2/DPA-3 candidate '
                  'mechanisms on the pinned DPA-4 timeline. ') if ON_PRODUCTION else
                 ('Cinematic edition of the DPA-4 reference leg (issue #59). Selected candidates: #51 Brow closure, #57 collar-leg reroute and '
                  'Crown girder at the released station (tabs not moved). ')) + (
                 'Dust and plume looks are illustrative; the envelope fade is speculative. render_cinema.py renders the film; the DPA-4 keyframes '
                 'are unchanged.')
scene.frame_set(1)
try:
    bpy.ops.file.pack_all()
except Exception as ex:
    print('pack_all:', ex)
bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True, relative_remap=False)
print('WF_SAVED', a.out)
