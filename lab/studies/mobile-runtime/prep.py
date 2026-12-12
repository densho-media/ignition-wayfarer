"""Mobile runtime study (#85): stage the browser-native prototype beside a built site, from the same DOCKED package the Godot walk
imports. Lab code: nothing in the build reads it.

    python3 lab/studies/mobile-runtime/prep.py --site <built site> --docked <dir with wayfarer_docked.glb, manifest_docked.json,
        wf_sim_rig.json> --three <unpacked three-0.170.0 npm package> --out <bench dir>

Writes <out>/proto/ (the prototype page, three.js vendor copy, assets/: the GLB raw, meshopt- and Draco-compressed by gltf-transform,
path.json from the rig, lights.json from the manifest) and <out>/prep.json (sizes, hashes, the pinned inputs, the step times).
"""
import argparse
import hashlib
import json
import math
import shutil
import struct
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLTF_TRANSFORM = '@gltf-transform/cli@4.2.1'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def glb_json(path):
    data = Path(path).read_bytes()
    n = struct.unpack_from('<I', data, 12)[0]
    return json.loads(data[20:20 + n])


def mat(node):
    if 'matrix' in node:
        m = node['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = node.get('translation', [0, 0, 0])
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    s = node.get('scale', [1, 1, 1])
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[i][0] * s[0], r[i][1] * s[1], r[i][2] * s[2], t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def world_by_name(doc):
    out = {}

    def walk(i, parent):
        n = doc['nodes'][i]
        w = mul(parent, mat(n))
        if 'name' in n:
            out[n['name']] = w
        for c in n.get('children', []):
            walk(c, w)
    ident = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
    for sc in doc.get('scenes', []):
        for i in sc['nodes']:
            walk(i, ident)
    return out


def lights(manifest, doc):
    """The walk's lamps (excursion.gd _environment): one per manifest emitter, energy x0.65, its range, at the emitter centre.
    Godot energy -> three.js point intensity: PROTOTYPE calibration (x4), judged by eye against the Godot stills."""
    world = world_by_name(doc)
    rows = []
    for r in manifest['nodes']:
        q = r.get('light')
        w = world.get(r['node'])
        if not q or w is None:
            continue
        c = q['centre_local_runtime_m']
        p = [sum(w[i][k] * v for k, v in enumerate(c + [1])) for i in range(3)]
        rows.append({'p': [round(v, 3) for v in p], 'c': q['color'], 'range': float(q['range_m']), 'energy': float(q['energy']) * 0.65 * 4})
    return rows


def path(rig):
    c = rig['dynamics']['stages']['circuit']['RING_A']
    pts = c['circuit_m']
    r_pt = math.hypot(pts[0][1], pts[0][2])
    eye_r = float(c['floor_radius_m']) - 1.6
    mouth = c['landing_m'][1]
    cum, best = [0.0], (1e9, 0.0)
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.dist(pts[i], pts[i - 1]))
    for i, p in enumerate(pts):
        d = math.dist(p, mouth)
        if d < best[0]:
            best = (d, cum[i])
    return {'circuit': pts, 'eye_lift_m': round(r_pt - eye_r, 3), 'spawn_s': best[1], 'length_m': cum[-1],
            'source': 'wf_sim_rig.json dynamics.stages.circuit.RING_A (the walk spawn: landing_m[1], excursion.gd _ring_start)'}


def run(cmd, log):
    t = time.monotonic()
    with open(log, 'a') as f:
        subprocess.run(cmd, check=True, stdout=f, stderr=subprocess.STDOUT)
    return round(time.monotonic() - t, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True)
    ap.add_argument('--docked', required=True)
    ap.add_argument('--three', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    site, docked, out = Path(a.site), Path(a.docked), Path(a.out)
    proto = out / 'proto'
    if proto.exists():
        shutil.rmtree(proto)
    (proto / 'assets').mkdir(parents=True)
    for f in ('index.html', 'proto.js'):
        shutil.copy2(HERE / 'prototype' / f, proto / f)
    shutil.copytree(site / 'viewer/vendor/three', proto / 'vendor/three')
    (proto / 'vendor/three/addons/libs/draco/gltf').mkdir(parents=True)
    for f in ('draco_decoder.wasm', 'draco_wasm_wrapper.js'):
        shutil.copy2(site / 'viewer/vendor/three/draco' / f, proto / 'vendor/three/addons/libs/draco/gltf' / f)
    shutil.copy2(Path(a.three) / 'examples/jsm/libs/meshopt_decoder.module.js', proto / 'vendor/three/addons/libs/meshopt_decoder.module.js')
    raw = proto / 'assets/docked-raw.glb'
    shutil.copy2(docked / 'wayfarer_docked.glb', raw)
    manifest = json.loads((docked / 'manifest_docked.json').read_text())
    rig = json.loads((docked / 'wf_sim_rig.json').read_text())
    lamp_rows = lights(manifest, glb_json(raw))
    (proto / 'assets/lights.json').write_text(json.dumps(lamp_rows, separators=(',', ':')))
    (proto / 'assets/path.json').write_text(json.dumps(path(rig), separators=(',', ':')))
    log = out / 'prep.log'
    times = {
        'meshopt_s': run(['npx', '-y', GLTF_TRANSFORM, 'meshopt', str(raw), str(proto / 'assets/docked-meshopt.glb')], log),
        'draco_s': run(['npx', '-y', GLTF_TRANSFORM, 'draco', str(raw), str(proto / 'assets/docked-draco.glb')], log),
    }
    files = {p.relative_to(proto).as_posix(): p.stat().st_size for p in sorted(proto.rglob('*')) if p.is_file()}
    rec = {'inputs': {'wayfarer_docked.glb': sha(docked / 'wayfarer_docked.glb'), 'manifest_docked.json': sha(docked / 'manifest_docked.json'),
                      'wf_sim_rig.json': sha(docked / 'wf_sim_rig.json'), 'manifest_git_revision': manifest.get('git_revision'),
                      'manifest_triangles': manifest.get('triangles')},
           'lamps': len(lamp_rows), 'tool': GLTF_TRANSFORM, 'times': times, 'files': files}
    (out / 'prep.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps({k: rec[k] for k in ('lamps', 'times')}))


if __name__ == '__main__':
    main()
