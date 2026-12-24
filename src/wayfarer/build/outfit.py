"""Crew clothing for the generated humans (docs/CHARACTERS.md "Outfits"): the garment's form and its painted texture.

The bare body stays as built; `wear` returns a dressed copy with the same topology, weights and corrective deltas, moved out to a suit
with gloves, boots, a collar and a comm hood, and `paint` draws the suit's colours into one texture on the body's own UV layout, each
edge a line in metres on the rest pose, so it stays clean at any mesh resolution. Colours come from [crew_palette] of
data/characters.toml, which the EVA suit reads as well. PROTOTYPE depiction, not Fashion canon."""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

LIMBS = dict(arm=('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'), hand=('hand', 'thumb', 'index', 'middle', 'ring', 'pinky'),
             leg=('thigh', 'calf', 'foot', 'ball'), foot=('foot', 'ball'))
CLOTH_M = dict(torso=.007, arm=.005, leg=.006, hand=.0016)
SMOOTHING = dict(torso=30, arm=10, leg=14, hand=1)
BOOT_WALL_M, HOOD_WALL_M, EARCUP_M = .006, .005, .010
FACE_HALF_WIDTH, FACE_UP, FACE_DOWN = .72, .62, .98         # face opening: tangents of its half angles seen from the head's centre
EYE_UV_CENTRE, EYE_UV_RADIUS = (.86, .90), .045             # an empty corner of the body's UV layout
MOUTH_UV = (.75, .145)                                      # the mouth cavity's island: u above, v below
EDGE_M = .0011                                              # antialiased width of a painted edge


def smoothstep(a, b, x):
    t = np.clip((x-a)/(b-a), 0.0, 1.0); return t*t*(3-2*t)


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Frame:
    """Rest-pose measures of one body: bone points, regional weights per vertex, the eyes and the head's centre."""

    def __init__(self, body, rig, eyes):
        self.bones = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}
        names = {g.index: g.name for g in body.vertex_groups}; n = len(body.data.vertices)
        self.p = np.array([v.co[:] for v in body.data.vertices]); self.n = np.array([v.normal[:] for v in body.data.vertices])
        self.w = {k: np.zeros(n) for k in ('arm', 'hand', 'leg', 'foot', 'head', 'neck', 'lips', 'ears')}
        groups = {g: [k for k, stems in LIMBS.items() if g.rsplit('_', 1)[0].split('_0')[0] in stems] for g in names.values()}
        for v in body.data.vertices:
            for e in v.groups:
                g = names[e.group]
                for k in groups[g]:
                    self.w[k][v.index] += e.weight
                key = {'head': 'head', 'neck_01': 'neck', 'lips': 'lips', 'ears': 'ears'}.get(g)
                if key:
                    self.w[key][v.index] = max(self.w[key][v.index], e.weight)
        uv = body.data.uv_layers[0].data; mouth = np.zeros(n, bool)
        for loop in body.data.loops:
            mouth[loop.vertex_index] |= uv[loop.index].uv[0] > MOUTH_UV[0] and uv[loop.index].uv[1] < MOUTH_UV[1]
        self.w['mouth'] = mouth.astype(float)
        self.eyes = {s: eyes[s] for s in 'lr'}
        mid = (self.eyes['l'][0]+self.eyes['r'][0])/2
        self.head = mid+np.array((0.0, .085, -.012))
        self.top = self.p[:, 2].max()

    def z(self, bone):
        return self.bones[bone][0][2]

    def limb(self, p, upper, lower, side, face):
        """Coordinates along and round a two-bone limb: metres from the upper bone's head, metres from the joint (+ beyond it), and the arc
        from the line that faces `face`."""
        a, b, c = self.bones[f'{upper}_{side}'][0], self.bones[f'{lower}_{side}'][0], self.bones[f'{lower}_{side}'][1]
        u1, u2 = unit(b-a), unit(c-b); t1, t2 = (p-a)@u1, (p-b)@u2; lower_part = t2 > 0
        axis = np.where(lower_part[..., None], u2, u1); off = np.where(lower_part[..., None], p-b, p-a); r = off-axis*(off*axis).sum(-1, keepdims=True)
        f = np.asarray(face, float); f = unit(f-axis*(axis@f)[..., None]); g = np.cross(axis, f)
        radius = np.linalg.norm(r, axis=-1)
        return t1, np.where(lower_part, t2, t1-np.linalg.norm(b-a)), np.arctan2((r*g).sum(-1), (r*f).sum(-1))*radius

    def opening(self, p):
        """The face opening: below 1 inside it, seen from the head's centre."""
        d = p-self.head; ahead = np.maximum(-d[..., 1], 1e-4); x, z = d[..., 0]/ahead, d[..., 2]/ahead
        q = np.sqrt((x/FACE_HALF_WIDTH)**2+(z/np.where(z > 0, FACE_UP, FACE_DOWN))**2)
        return np.where(d[..., 1] < -.01, q, 9.0)


def hull(points):
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts); bm.normal_update(); tree = BVHTree.FromBMesh(bm); bm.free(); return tree


def cast(tree, centre, points, wall):
    """Each point carried along its ray from `centre` onto the hull, `wall` outside it."""
    out = np.array(points)
    for i, p in enumerate(points):
        d = Vector(p-centre)
        hit = tree.ray_cast(Vector(centre)+d.normalized()*1.0, -d.normalized())[0]
        if hit is not None:
            out[i] = np.array(hit)+np.array(d.normalized())*wall
    return out


def shaped(body, fr):
    """Vertex positions of the dressed body."""
    p, n, w = fr.p, fr.n, fr.w
    me = body.data; edges = np.array([e.vertices[:] for e in me.edges]); degree = np.bincount(edges.ravel(), minlength=len(p))[:, None]
    def mean(x):
        s = np.zeros_like(x); np.add.at(s, edges[:, 0], x[edges[:, 1]]); np.add.at(s, edges[:, 1], x[edges[:, 0]]); return s/degree
    for _ in range(4):
        n = unit(n+mean(n))
    torso = np.clip(1-w['arm']-w['leg'], 0, 1); hand = w['hand']; arm = w['arm']-hand
    blend = lambda d: torso*d['torso']+arm*d['arm']+hand*d['hand']+w['leg']*d['leg']
    offset, passes = blend(CLOTH_M), blend(SMOOTHING)
    face = np.maximum(1-smoothstep(1.0, 1.10, fr.opening(p)), w['mouth']); cloth = 1-face
    q = p+n*offset[:, None]
    for i in range(int(passes.max())):
        rate = (.5*np.clip(passes-i, 0, 1))[:, None]; q = q+(mean(q)-q)*rate
        short = .5*offset-((q-p)*n).sum(1); q = q+n*np.maximum(short, 0)[:, None]
    up = np.array((0.0, 0.0, 1.0)); radial = lambda c: unit((p-c)*(1-up))
    for s, sx in (('l', 1), ('r', -1)):
        inside = (w['leg'] > .5) & (p[:, 0]*sx > 0); ankle = fr.bones[f'foot_{s}'][0]
        low = inside & (p[:, 2] < ankle[2]+.05); centre = np.array((ankle[0]*.5+fr.bones[f'ball_{s}'][0][0]*.5, (ankle[1]+fr.bones[f'ball_{s}'][0][1])/2, ankle[2]*.55))
        boot = cast(hull(p[low]), centre, p[low], BOOT_WALL_M); k = (1-smoothstep(ankle[2]-.02, ankle[2]+.05, p[low][:, 2]))[:, None]
        q[low] = q[low]*(1-k)+boot*k
        t1, t2, arc = fr.limb(p, 'thigh', 'calf', s, (0, -1, 0))
        pad = inside*(1-smoothstep(.045, .062, np.abs(arc)))*(1-smoothstep(.070, .088, np.abs(t2-.005))); q += n*(pad*.006)[:, None]
        shaft = inside*(1-smoothstep(.004, .016, np.abs(p[:, 2]-(ankle[2]+.125)))); q += n*(shaft*.005)[:, None]
        arm_side = (w['arm'] > .5) & (p[:, 0]*sx > 0); length = np.linalg.norm(fr.bones[f'lowerarm_{s}'][1]-fr.bones[f'lowerarm_{s}'][0])
        t1, t2, arc = fr.limb(p, 'upperarm', 'lowerarm', s, (0, 1, 0))
        q += n*(arm_side*(1-smoothstep(.030, .044, np.abs(arc)))*(1-smoothstep(.050, .066, np.abs(t2)))*.005)[:, None]
        q += n*(arm_side*(1-smoothstep(.006, .018, np.abs(t2-(length-.045))))*.004)[:, None]
    q[:, 2] = np.where(w['foot'] > .5, np.maximum(q[:, 2], p[:, 2].min()), q[:, 2])
    skull = w['head'] > .5; ears = w['ears'] > .5; near = np.linalg.norm(p-fr.head, axis=1) < .26
    ear_zone = mean(mean(ears.astype(float)[:, None]))[:, 0]
    scalp = skull & ~(ear_zone > .02) & (p[:, 2] > fr.head[2]-.12) & (w['mouth'] < .5)
    cap = cast(hull(p[scalp]), fr.head, p, HOOD_WALL_M)
    k = (w['head']*smoothstep(fr.head[2]-.12, fr.head[2]-.07, p[:, 2])*near)[:, None]
    q = q*(1-k)+cap*k
    c = {s: p[ears & (p[:, 0]*sx > 0)].mean(0) for s, sx in (('l', 1), ('r', -1))}
    fr.ears = c
    for s, sx in (('l', 1), ('r', -1)):
        d = np.linalg.norm((p-c[s])[:, 1:], axis=1); cup = (skull & (p[:, 0]*sx > 0))*(1-smoothstep(.030, .040, d))
        q[:, 0] += sx*cup*EARCUP_M
    collar = collar_height(fr, p); ring = (1-w['arm'])*(1-smoothstep(.012, .024, np.abs(collar)))
    axis = fr.bones['neck_01'][0]
    q += unit((p-axis)*(1-up))*(ring*.011)[:, None]
    belt = torso*(1-smoothstep(.018, .026, np.abs(p[:, 2]-belt_z(fr)))); q += n*(belt*.004)[:, None]
    return p*face[:, None]+q*cloth[:, None]


def belt_z(fr):
    return fr.z('pelvis')+.085


def collar_height(fr, p):
    """Signed height above the collar's middle, tilted forward with the neck's root."""
    return p[..., 2]-(fr.z('neck_01')+.022)-.35*(p[..., 1]-fr.bones['neck_01'][0][1])


# ------------------------------------------------------------------------------------------------------------------------------ paint
class Canvas:
    def __init__(self, count, rgb, roughness):
        self.rgb = np.tile(np.array(rgb, float), (count, 1)); self.rough = np.full(count, float(roughness)); self.metal = np.zeros(count)

    def lay(self, mask, rgb, roughness, metallic=0.0):
        m = np.clip(mask, 0, 1); self.rgb += (np.array(rgb, float)-self.rgb)*m[:, None]
        self.rough += (roughness-self.rough)*m; self.metal += (metallic-self.metal)*m


def within(distance):
    """Coverage of a region given its signed distance in metres (positive inside)."""
    return np.clip(distance/EDGE_M+.5, 0, 1)


def line(distance, width):
    return within(width/2-np.abs(distance))


def rounded(a, b, half_a, half_b, r):
    """Signed distance inside a rounded rectangle in two surface coordinates."""
    x, y = np.abs(a)-half_a+r, np.abs(b)-half_b+r
    return r-np.hypot(np.maximum(x, 0), np.maximum(y, 0))-np.minimum(np.maximum(x, y), 0)


def rasterize(body, size):
    """Texels covered by the body's UV layout: flat pixel index, the three vertices and their barycentric weights."""
    me = body.data; me.calc_loop_triangles(); uv = np.array([l.uv[:] for l in me.uv_layers[0].data])*size-.5
    pix, tri, bar = [], [], []
    for t in me.loop_triangles:
        a, b, c = uv[list(t.loops)]; lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        x, y = np.meshgrid(np.arange(lo[0], hi[0]+1), np.arange(lo[1], hi[1]+1)); x, y = x.ravel(), y.ravel()
        det = (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(det) < 1e-9:
            continue
        v = ((x-a[0])*(c[1]-a[1])-(c[0]-a[0])*(y-a[1]))/det; w = ((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/det; u = 1-v-w
        ok = (u > -1e-6) & (v > -1e-6) & (w > -1e-6)
        pix.append(y[ok]*size+x[ok]); tri.append(np.tile(np.array(t.vertices), (ok.sum(), 1))); bar.append(np.stack((u, v, w), 1)[ok])
    return np.concatenate(pix), np.concatenate(tri), np.concatenate(bar)


def colours(fr, p, w, palette, outfit):
    """The outfit's surfaces at rest positions `p` with interpolated weights `w`."""
    C = Canvas(len(p), palette['fabric'], .78); x, y, z = p.T; ax = np.abs(x); front = y < fr.bones['spine_02'][0][1]
    torso = (np.maximum(w['arm'], w['leg']) <= .5)*(w['head'] < .5); chest = fr.z('clavicle_l'); belt = belt_z(fr)
    blue, dark, orange, white, metal = (palette[k] for k in ('panel', 'joint', 'accent', 'trim', 'metal'))
    vest = outfit['vest']
    side = .098+.030*smoothstep(belt, chest-.10, z)
    C.lay(torso*within(ax-side)*within(chest-.09-z)*within(z-belt), blue, .72)
    yoke = z-(chest-.105)-.30*(.15-np.minimum(ax, .15))
    if vest:
        C.lay(torso*within(z-belt), blue, .72)
    C.lay(torso*within(yoke), blue, .72); C.lay(torso*line(yoke, .007), orange, .60)
    C.lay(torso*line(ax-side, .0025)*within(chest-.105-z)*within(z-belt), dark, .8)
    C.lay(torso*front*line(x, .006)*within(z-belt)*within(-collar_height(fr, p)), dark, .45)
    patch = rounded(x-.070, z-(chest-.150), .034, .012, .003)
    C.lay(torso*front*within(patch), white, .6); C.lay(torso*front*within(rounded(x-.050, z-(chest-.150), .008, .007, .002)), orange, .6)
    C.lay(torso*front*line(z-(chest-.146), .003)*within(.018-np.abs(x-.082)), dark, .6); C.lay(torso*front*line(z-(chest-.154), .003)*within(.014-np.abs(x-.078)), dark, .6)
    for level in (-.165, -.185):
        C.lay(torso*(~front)*within(rounded(x, z-(chest+level), .080, .006, .002)), white, .5)
    for s, sx in (('l', 1), ('r', -1)):
        arm = (w['arm'] > .5)*(x*sx > 0); length = np.linalg.norm(fr.bones[f'lowerarm_{s}'][1]-fr.bones[f'lowerarm_{s}'][0])
        t1, t2, arc = fr.limb(p, 'upperarm', 'lowerarm', s, (sx*.6, 0, 1))
        C.lay(arm*within(.030-.010*smoothstep(-.1, .22, t2)-np.abs(arc)), blue, .72)
        C.lay(arm*within(.075-t1), blue, .72); C.lay(arm*line(t1-.075, .007), orange, .60)
        _, _, behind = fr.limb(p, 'upperarm', 'lowerarm', s, (0, 1, 0)); pad = rounded(behind, t2, .036, .058, .014)
        C.lay(arm*within(pad), dark, .85)
        for k in range(-2, 3):
            C.lay(arm*within(pad-.006)*line(t2-k*.018, .003), palette['joint_light'], .85)
        if s == 'l' and outfit.get('band'):
            C.lay(arm*line(t1-.150, .034), palette[outfit['band']], .6); C.lay(arm*(line(t1-.1305, .004)+line(t1-.1695, .004)), orange, .6)
        cuff = t2-(length-.045)
        C.lay(arm*within(cuff), dark, .70); C.lay(arm*line(cuff, .011), blue, .55); C.lay(arm*line(cuff-.010, .003), orange, .6)
        if s == 'l' and outfit['wrist_unit']:
            C.lay(arm*within(rounded(arc, cuff+.055, .026, .034, .005)), dark, .35); C.lay(arm*within(rounded(arc, cuff+.055, .020, .026, .003)), (.015, .035, .045), .12)
        palm = fr.bones[f'index_01_{s}'][0]-fr.bones[f'hand_{s}'][0]; across = fr.bones[f'pinky_01_{s}'][0]-fr.bones[f'index_01_{s}'][0]
        toward = unit(np.cross(palm, across))*(1 if s == 'r' else -1); hand_mid = (fr.bones[f'hand_{s}'][0]+fr.bones[f'middle_01_{s}'][0])/2
        C.lay(arm*within((w['hand']-.6)*.05)*within((p-hand_mid)@toward-.004), palette['joint_light'], .9)
        leg = (w['leg'] > .5)*(x*sx > 0); ankle = fr.z(f'foot_{s}')
        t1, t2, arc = fr.limb(p, 'thigh', 'calf', s, (sx, 0, 0)); C.lay((w['arm'] <= .5)*(x*sx > .02)*within(belt-z)*within(.034-.012*smoothstep(-.1, .3, t2)-np.abs(arc)), blue, .72)
        _, _, ahead = fr.limb(p, 'thigh', 'calf', s, (0, -1, 0)); pad = rounded(ahead, t2-.005, .052, .080, .018)
        C.lay(leg*within(pad), dark, .85)
        for k in range(-3, 4):
            C.lay(leg*within(pad-.007)*line(t2-.005-k*.019, .003), palette['joint_light'], .85)
        shaft = ankle+.125
        C.lay(leg*within(shaft-z), dark, .62); C.lay(leg*line(z-shaft, .013), blue, .55); C.lay(leg*line(z-shaft+.011, .003), orange, .6)
        C.lay(leg*line(z-(ankle+.035), .016), palette['joint_light'], .7); C.lay(leg*within(.016-z), palette['joint_light'], .9)
    hips = w['arm'] <= .5
    C.lay(hips*line(z-belt, .036), dark, .55); C.lay(hips*(y < 0)*within(rounded(x, z-belt, .024, .014, .003)), metal, .35, .85)
    head = np.maximum(within((np.maximum(w['head'], w['neck'])-.5)*.05), within(collar_height(fr, p)))*(w['arm'] < .3)
    C.lay(head*within(collar_height(fr, p)), palette['hood'], .80)
    C.lay(head*line(x, .030)*within(z-fr.head[2])*within(collar_height(fr, p)), white, .75)
    for s, sx in (('l', 1), ('r', -1)):
        d = np.linalg.norm((p-fr.ears[s])[:, 1:], axis=1); here = head*(x*sx > 0)
        C.lay(here*within(.031-d), dark, .5); C.lay(here*line(d-.024, .003), palette['joint_light'], .5)
    collar = collar_height(fr, p); C.lay((w['arm'] < .3)*line(collar, .034), dark, .55); C.lay((w['arm'] < .3)*line(collar+.017, .004), orange, .6)
    face(C, fr, p, w, palette)
    return C


def face(C, fr, p, w, palette):
    q = fr.opening(p); scale = np.linalg.norm(p-fr.head, axis=1)*.55; inside = within((1-q)*scale); skin = np.array(palette['skin'])
    x, _, z = p.T; C.lay(inside, skin, .52)
    for s, sx in (('l', 1), ('r', -1)):
        eye, radius = fr.eyes[s]; dx, dz = (x-eye[0])*sx, z-eye[2]; gap = np.linalg.norm(p-eye, axis=1)-radius
        C.lay(inside*np.exp(-((dx-.004)/.026)**2-((dz+.036)/.017)**2)*.35, skin*np.array((1.12, .78, .74)), .5)
        C.lay(inside*np.exp(-(dx/.020)**2-((dz-.004)/.012)**2)*.35, skin*.62, .5)
        C.lay(inside*(1-smoothstep(.0008, .0030, gap))*(np.abs(dz) < .014), skin*.22, .5)
        arch = .0205+.0045*np.sin(np.clip((dx+.020)/.050, 0, 1)*math.pi*.62); half = .0034*(1-smoothstep(.004, .031, dx)*.6)
        C.lay(inside*within(half-np.abs(dz-arch))*within(.025-np.abs(dx-.005))*.85, palette['hair'], .8)
    C.lay(inside*smoothstep(.25, .75, w['lips']), skin*np.array((.80, .60, .60)), .5)
    C.lay(line((1-q)*scale, .005), palette['joint'], .5); C.lay(w['mouth'], skin*.12, .6)


def eye_texels(size, palette):
    """Flat pixel indices and colours of the eye patch: sclera, iris and pupil seen from the front."""
    c, r = np.array(EYE_UV_CENTRE)*size, EYE_UV_RADIUS*size; y, x = np.mgrid[int(c[1]-r*1.2):int(c[1]+r*1.2), int(c[0]-r*1.2):int(c[0]+r*1.2)]
    d = np.hypot(x-c[0], y-c[1]).ravel()/r; C = Canvas(d.size, (.62, .60, .57), .12); soft = lambda edge: np.clip((edge-d)*r+.5, 0, 1)
    C.lay(soft(.50), np.array(palette['iris'])*.35, .08); C.lay(soft(.45), palette['iris'], .08); C.lay(soft(.20), (.004, .004, .005), .05)
    return (y*size+x).ravel(), C


def spread(filled, *channels, steps=6):
    """Carry the painted texels a few pixels past the UV borders so filtering never picks up the background."""
    for _ in range(steps):
        total = np.zeros(filled.shape); sums = [np.zeros(c.shape) for c in channels]
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            f = np.roll(filled, d, ax).astype(float); total += f
            for s, c in zip(sums, channels):
                s += np.roll(c, d, ax)*(f if c.ndim == 2 else f[..., None])
        grow = ~filled & (total > 0)
        for s, c in zip(sums, channels):
            c[grow] = s[grow]/(total[grow] if c.ndim == 2 else total[grow][:, None])
        filled = filled | grow
    return filled


def image(name, rgb, size, colour_space):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    im = bpy.data.images.new(name, size, size, alpha=False); im.colorspace_settings.name = colour_space
    im.pixels.foreach_set(np.concatenate((rgb, np.ones((size, size, 1))), 2).astype(np.float32).ravel()); im.update(); im.pack(); return im


def srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055)


def material(name, base, surface):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); nt = m.node_tree
    for n in [n for n in nt.nodes if n.type in ('TEX_IMAGE', 'SEPARATE_COLOR')]:
        nt.nodes.remove(n)
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = base; nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = surface; sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bs.inputs['Metallic'])
    m['geometry_status'] = 'PROTOTYPE'; return m


def paint(body, fr, ident, palette, outfit):
    size = palette['texture_px']; pix, tri, bar = rasterize(body, size); order = np.unique(pix, return_index=True)[1]; pix, tri, bar = pix[order], tri[order], bar[order]
    p = (fr.p[tri]*bar[..., None]).sum(1); w = {k: (v[tri]*bar).sum(1) for k, v in fr.w.items()}; C = colours(fr, p, w, palette, outfit)
    rgb = np.zeros((size*size, 3)); rough = np.full(size*size, .7); metal = np.zeros(size*size); filled = np.zeros(size*size, bool)
    for where, c in ((pix, C), eye_texels(size, palette)):
        rgb[where], rough[where], metal[where], filled[where] = c.rgb, c.rough, c.metal, True
    sq = lambda a: a.reshape(size, size, *a.shape[1:]); rgb, rough, metal, filled = sq(rgb), sq(rough), sq(metal), sq(filled)
    spread(filled, rgb, rough, metal); half = size//2
    surface = np.stack((np.ones((half, half)), *(a.reshape(half, 2, half, 2).mean((1, 3)) for a in (rough, metal))), 2)
    return material(f'WF_MAT_{ident}_Outfit', image(f'{ident}_colour', srgb(rgb), size, 'sRGB'), image(f'{ident}_surface', surface, half, 'Non-Color'))


# ------------------------------------------------------------------------------------------------------------------------------- wear
def eyeballs(body, rig, ident):
    """The base mesh's own eye helpers as a mesh named `ident` on the head bone, and their centres and radii. Call before the helpers are removed."""
    groups = {body.vertex_groups[f'helper-{s}-eye'].index: s for s in 'lr'}; dg = bpy.context.evaluated_depsgraph_get()
    shown = [(m, m.show_viewport) for m in body.modifiers]
    for m, _ in shown:
        m.show_viewport = False
    bpy.context.view_layer.update(); src = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); side = {}
    for v in body.data.vertices:
        for e in v.groups:
            if e.group in groups:
                side[v.index] = groups[e.group]
    keep = sorted(side); index = {v: i for i, v in enumerate(keep)}; co = np.array([src.vertices[v].co[:] for v in keep])
    faces = [[index[v] for v in p.vertices] for p in body.data.polygons if all(v in index for v in p.vertices)]
    for m, show in shown:
        m.show_viewport = show
    me = bpy.data.meshes.new(ident); me.from_pydata([tuple(c) for c in co], [], faces)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=1.0); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); o.parent = rig
    measures = {}
    for s, sx in (('l', 1), ('r', -1)):
        c = co[[i for i, v in enumerate(keep) if side[v] == s]]; centre = (c.max(0)+c.min(0))/2; measures[s] = (centre, float(np.ptp(c[:, 0])/2))
    layer = me.uv_layers.new(name='UVMap')
    for loop in me.loops:
        v = np.array(me.vertices[loop.vertex_index].co); centre, radius = measures['l' if v[0] > 0 else 'r']; d = (v-centre)/radius
        f = d[[0, 2]] if d[1] < 0 else d[[0, 2]]/max(np.hypot(d[0], d[2]), 1e-6)
        layer.data[loop.index].uv = np.array(EYE_UV_CENTRE)+f*EYE_UV_RADIUS*(1, 1)
    for poly in me.polygons:
        poly.use_smooth = True
    g = o.vertex_groups.new(name='head'); g.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
    mod = o.modifiers.new('Armature', 'ARMATURE'); mod.object = rig
    return o, measures


def wear(body, rig, eyes, measures, ident, palette, outfit):
    """The dressed copy of `body` (named <ident>_Body) over the bare one, which stays, hidden, as <ident>_Anatomy for the EVA suit."""
    fr = Frame(body, rig, measures); q = shaped(body, fr); mat = paint(body, fr, ident, palette, outfit)
    me = body.data.copy(); dressed = body.copy(); dressed.data = me; body.users_collection[0].objects.link(dressed); body.name = me.name = f'{ident}_Anatomy'
    body.data.name = f'{ident}_Anatomy'; dressed.name = me.name = f'{ident}_Body'; delta = (q-fr.p).ravel()
    for block in ([k.data for k in me.shape_keys.key_blocks] if me.shape_keys else []) + [me.vertices]:
        co = np.empty(len(q)*3); block.foreach_get('co', co); block.foreach_set('co', co+delta)
    me.update()
    for target in (me, eyes.data):
        target.materials.clear(); target.materials.append(mat)
        for poly in target.polygons:
            poly.material_index = 0; poly.use_smooth = True
    body.hide_render = True; body.hide_viewport = True; body['wf_covered'] = True
    return dressed
