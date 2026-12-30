"""One linear EXR per light source of the home picture, at unit emission: the sun, each blade station, the 3,000 K engine rims, the loop
armour. The camera never moves, so every moment of the ignition is a weighted sum of these (home_ignition.py).

    /snap/bin/blender -b --python src/wayfarer/presentation/home_light_passes.py -- --out runs/ignite/home --view home [--samples 64] [--scale 1] [--only sun]
"""
from pathlib import Path
import argparse
import json
import sys
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src/wayfarer/build'), str(ROOT/'src/wayfarer/presentation')]
import bpy
import home_picture
from spec import load

BLADE_STATIONS = 8
RIM, ARMOUR = 'VTX_RIM', 'VTX_ARMOUR'
PASSES = ['depth', 'sun', *(f'blade_{k}' for k in range(BLADE_STATIONS)), 'rim', 'armour']


def principled(material):
    return next((n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if material.use_nodes else None


def materials_named(names):
    return [m for m in bpy.data.materials if m.name.startswith('WF_MAT_') and m.name[7:].split('.')[0] in names and principled(m)]


def white_emission(material, strength):
    node = principled(material)
    node.inputs['Emission Color'].default_value = (1, 1, 1, 1); node.inputs['Emission Strength'].default_value = strength
    return node


def add_station_weight(material, first_x_m, pitch_m, face_ior, lot_spread):
    """Emission = the hat function of station `Station` along the ship's axis (1 at the station, 0 at its neighbours), with the ceramic
    skin's directional emissivity and the coating-lot spread of hero_set.hot_face."""
    tree = material.node_tree; node = white_emission(material, 0.0)

    def math_node(operation, a, b):
        n = tree.nodes.new('ShaderNodeMath'); n.operation = operation
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                tree.links.new(v, n.inputs[i])
        return n.outputs[0]
    position = tree.nodes.new('ShaderNodeNewGeometry'); axis = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(position.outputs['Position'], axis.inputs[0])
    station = tree.nodes.new('ShaderNodeValue'); station.name = 'Station'
    along = math_node('DIVIDE', math_node('SUBTRACT', axis.outputs['X'], first_x_m), pitch_m)
    hat = math_node('MAXIMUM', math_node('SUBTRACT', 1.0, math_node('ABSOLUTE', math_node('SUBTRACT', along, station.outputs[0]), 0.0)), 0.0)
    r0 = ((face_ior-1)/(face_ior+1))**2; fresnel = tree.nodes.new('ShaderNodeFresnel'); fresnel.inputs['IOR'].default_value = face_ior
    directional = math_node('DIVIDE', math_node('SUBTRACT', 1.0, fresnel.outputs[0]), 1-r0)
    placed = tree.nodes.new('ShaderNodeObjectInfo')
    lot = math_node('FRACT', math_node('ADD', position.outputs['Random Per Island'], placed.outputs['Random']), 0.0)
    coating = math_node('ADD', 1-lot_spread, math_node('MULTIPLY', lot, 2*lot_spread))
    tree.links.new(math_node('MULTIPLY', hat, math_node('MULTIPLY', directional, coating)), node.inputs['Emission Strength'])
    return station


def main(out, view, samples, scale, only):
    s = load(ROOT)[0]; out.mkdir(parents=True, exist_ok=True)
    scene = home_picture.stage(s, view, samples, scale)
    first, last = -163.4, 5.8
    editorial = s['look']['hero_cameras']['cinematic']; spread = editorial['emissivity_spread']/s['radiators']['emissivity']['value']
    blades = [add_station_weight(m, first, (last-first)/(BLADE_STATIONS-1), editorial['hot_face_ior'], spread) for m in materials_named(s['look']['exterior']['hot_face'])]
    rims, armour = materials_named([RIM]), materials_named([ARMOUR])
    lamps = [m for m in materials_named(['VTX_LAMP'])]
    for m in lamps:
        white_emission(m, 0.0)
    sun = bpy.data.objects['Home_Sun']; stars = bpy.data.objects['Home_Stars']
    camera = scene.camera
    (out/'camera.json').write_text(json.dumps(dict(
        matrix=[list(r) for r in camera.matrix_world], lens=camera.data.lens, sensor=camera.data.sensor_width,
        shift=[camera.data.shift_x, camera.data.shift_y], size=[scene.render.resolution_x, scene.render.resolution_y])))
    for name in only or PASSES:
        sun.hide_render = stars.hide_render = name != 'sun'
        for station in blades:
            station.outputs[0].default_value = float(name[6:]) if name.startswith('blade_') else -10.0
        for group, owner in ((rims, 'rim'), (armour, 'armour')):
            for m in group:
                white_emission(m, float(name == owner))
        depth_only = name == 'depth'; scene.view_layers[0].use_pass_z = depth_only; scene.cycles.samples = 1 if depth_only else samples
        scene.render.image_settings.media_type = 'MULTI_LAYER_IMAGE' if depth_only else 'IMAGE'
        scene.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER' if depth_only else 'OPEN_EXR'
        scene.render.image_settings.color_depth = '32' if depth_only else '16'
        scene.render.filepath = str(out/f'{name}.exr'); bpy.ops.render.render(write_still=True)
        print('WF_LIGHT_PASS', view, name, flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--view', default='home')
    ap.add_argument('--samples', type=int, default=64); ap.add_argument('--scale', type=float, default=1.0); ap.add_argument('--only', nargs='+', choices=PASSES)
    a = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    main(a.out if a.out.is_absolute() else ROOT/a.out, a.view, a.samples, a.scale, a.only)
