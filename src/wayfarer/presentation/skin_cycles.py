"""The ship skin (ship_skin.py) in Cycles: the shared pattern text godot/shaders/ship_skin.gdshaderinc rewritten to OSL, one script node per
family, on the finished exterior materials. Cycles on the CPU only; it changes materials in memory and saves nothing."""
import re

import bpy

import ship_skin

HEADER = """float fract(float x) { return x - floor(x); }
vector grain(float u, float v, float footprint) {
    color c = texture("%s", fract(u), fract(1.0 - v));
    return 2.0 * vector(c[0], c[1], c[2]) - vector(1.0, 1.0, 1.0);
}
#define SK_GRAIN(u, v, footprint) grain(u, v, footprint)
"""
SURFACE = """
shader ship_skin(color Finish = 0.5, float Rough = 0.5, output color Color = 0, output float Roughness = 0.5, output normal Bent = N) {
    vector tint = 0; vector lean = 0; float rougher = 0;
    vector place = vector(P[0], P[2], -P[1]);
    vector facing = vector(N[0], N[2], -N[1]);
    float footprint = max(max(length(Dx(P)), length(Dy(P))), 0.00001);
    sk_skin(place, facing, footprint, tint, rougher, lean);
    Color = Finish * color(tint[0], tint[1], tint[2]);
    Roughness = clamp(Rough + rougher, 0.05, 1.0);
    Bent = normalize(N + vector(lean[0], -lean[2], lean[1]));
}
"""


def osl_text(pattern, skin, grain_path):
    body = re.sub(r'\bout vec3\b', 'output vector', pattern)
    body = re.sub(r'\bout float\b', 'output float', body)
    body = re.sub(r'\bvec3\b', 'vector', body).replace('atan(', 'atan2(')
    numbers = ''.join(f'#define sk_{name} ({value:.6f})\n' for name, value in skin.items())
    return HEADER % grain_path + numbers + body + SURFACE


def skin_group(family, text):
    """The family's script inside a node group of this file: a script node compiles only in data that is not linked from a library."""
    group = bpy.data.node_groups.new(f'ship_skin_{family}', 'ShaderNodeTree')
    for name, direction, kind in (('Finish', 'INPUT', 'Color'), ('Rough', 'INPUT', 'Float'), ('Color', 'OUTPUT', 'Color'),
                                  ('Roughness', 'OUTPUT', 'Float'), ('Bent', 'OUTPUT', 'Vector')):
        group.interface.new_socket(name, in_out=direction, socket_type=f'NodeSocket{kind}')
    script = bpy.data.texts.new(f'ship_skin_{family}.osl'); script.write(text)
    source, node, sink = (group.nodes.new(kind) for kind in ('NodeGroupInput', 'ShaderNodeScript', 'NodeGroupOutput'))
    node.script = script
    if 'Color' not in node.outputs:
        raise RuntimeError(f'The ship skin of {family} does not compile as OSL')
    for name in ('Finish', 'Rough'):
        group.links.new(source.outputs[name], node.inputs[name])
    for name in ('Color', 'Roughness', 'Bent'):
        group.links.new(node.outputs[name], sink.inputs[name])
    return group


def apply(s, scene, root):
    """Puts the skins on every finished exterior material; returns {material name: family}."""
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.shading_system = True
    pattern, done, groups = (root/ship_skin.PATTERN).read_text(), {}, {}
    skins = ship_skin.families(s, root)
    for m in bpy.data.materials:
        name = m.name.removeprefix('WF_MAT_').split('.')[0]
        family = ship_skin.family_of(s, name) if m.name.startswith('WF_MAT_') and m.use_nodes else None
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if family in skins else None
        if bsdf is None or bsdf.inputs['Base Color'].links or bsdf.inputs['Normal'].links:
            continue
        if family not in groups:
            groups[family] = skin_group(family, osl_text(pattern, skins[family], root/ship_skin.GRAIN))
        node = m.node_tree.nodes.new('ShaderNodeGroup'); node.node_tree = groups[family]
        node.inputs['Finish'].default_value = bsdf.inputs['Base Color'].default_value
        node.inputs['Rough'].default_value = bsdf.inputs['Roughness'].default_value
        for output, socket in (('Color', 'Base Color'), ('Roughness', 'Roughness'), ('Bent', 'Normal')):
            m.node_tree.links.new(node.outputs[output], bsdf.inputs[socket])
        done[name] = family
    return done
