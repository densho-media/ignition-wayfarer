"""Runtime parity study (#115): stage the three.js parity slice beside a built site, from the inputs the Godot walk imports.
Lab code: nothing in the build, CI or the site reads it.

    python3 lab/studies/runtime-parity/prep.py --site <built site> --generated <godot/generated of the web run>
        --three <unpacked three-0.170.0 npm package> --out <bench dir>

Writes <out>/slice/: the page, a three.js vendor copy, assets/ (the DOCKED GLB meshopt-compressed by gltf-transform, the newcomer
character GLB as exported for Godot, lights.json from the manifest emitters, ring.json from the rig's RING_A circuit stage) and
<out>/slice_prep.json (sizes, hashes, the pinned inputs).
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLTF_TRANSFORM = '@gltf-transform/cli@4.2.1'


def mobile_runtime_prep():
    spec = importlib.util.spec_from_file_location('mobile_runtime_prep', HERE.parent / 'mobile-runtime' / 'prep.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ring_stage(rig, manifest, ring='RING_A'):
    circuit = rig['dynamics']['stages']['circuit'][ring]
    leaf_by_source = {r.get('source_name'): r['node'] for r in manifest['nodes'] if r.get('kind') == 'circulation_door'}
    doors = [dict(d, leaf_node=leaf_by_source.get(d['name'])) for d in circuit['doors']]
    body = rig['dynamics']['profiles']['human_iva']
    keep = ('centre_x_m', 'phase_rad', 'floor_radius_m', 'clear_height_m', 'landing_m', 'circuit_m', 'boxes', 'segments')
    return dict({k: circuit[k] for k in keep}, doors=doors, body_radius_m=body['radius_m'], body_height_m=body['height_m'],
                source=f'wf_sim_rig.json dynamics.stages.circuit.{ring} and dynamics.profiles.human_iva')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True)
    ap.add_argument('--generated', required=True)
    ap.add_argument('--three', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    site, generated, out = Path(a.site), Path(a.generated), Path(a.out)
    slice_dir = out / 'slice'
    if slice_dir.exists():
        shutil.rmtree(slice_dir)
    (slice_dir / 'assets').mkdir(parents=True)
    for f in ('index.html', 'slice.js'):
        shutil.copy2(HERE / 'slice' / f, slice_dir / f)
    shutil.copytree(site / 'viewer/vendor/three', slice_dir / 'vendor/three')
    (slice_dir / 'vendor/three/addons/libs').mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(a.three) / 'examples/jsm/libs/meshopt_decoder.module.js', slice_dir / 'vendor/three/addons/libs/meshopt_decoder.module.js')

    docked = generated / 'wayfarer_docked.glb'
    manifest = json.loads((generated / 'manifest_docked.json').read_text())
    rig = json.loads((generated / 'wf_sim_rig.json').read_text())
    character = json.loads((generated / 'characters/characters.json').read_text())
    lamp_rows = mobile_runtime_prep().lights(manifest, mobile_runtime_prep().glb_json(docked))
    (slice_dir / 'assets/lights.json').write_text(json.dumps(lamp_rows, separators=(',', ':')))
    (slice_dir / 'assets/ring.json').write_text(json.dumps(dict(ring_stage(rig, manifest), locomotion=character['locomotion']), separators=(',', ':')))
    shutil.copy2(generated / 'characters/newcomer.glb', slice_dir / 'assets/newcomer.glb')
    log = out / 'slice_prep.log'
    with open(log, 'w') as f:
        subprocess.run(['npx', '-y', GLTF_TRANSFORM, 'meshopt', str(docked), str(slice_dir / 'assets/docked-meshopt.glb')],
                       check=True, stdout=f, stderr=subprocess.STDOUT)
    files = {p.relative_to(slice_dir).as_posix(): p.stat().st_size for p in sorted(slice_dir.rglob('*')) if p.is_file()}
    rec = {'inputs': {'wayfarer_docked.glb': sha(docked), 'manifest_docked.json': sha(generated / 'manifest_docked.json'),
                      'wf_sim_rig.json': sha(generated / 'wf_sim_rig.json'), 'newcomer.glb': sha(generated / 'characters/newcomer.glb'),
                      'manifest_git_revision': manifest.get('git_revision'), 'manifest_triangles': manifest.get('triangles')},
           'lamps': len(lamp_rows), 'doors': sum(1 for d in rig['dynamics']['stages']['circuit']['RING_A']['doors']), 'tool': GLTF_TRANSFORM,
           'files': files}
    (out / 'slice_prep.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps({k: rec[k] for k in ('lamps', 'doors')}))


if __name__ == '__main__':
    main()
