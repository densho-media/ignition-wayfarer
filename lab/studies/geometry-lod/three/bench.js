// #126: the compressed alternative in its own renderer. Loads one GLB (?glb=<file>, meshopt or plain), times fetch and decode, then
// holds the camera at the bench views of views.json and records rAF frame times, draw calls and triangles; window.WF_BENCH holds the
// result. Same camera (vertical FOV 70, near 0.05 m), clear colour and light directions as the Godot bench (godot/bench.gd).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const q = new URLSearchParams(location.search);
const FRAMES = Number(q.get('frames') || 40), WARM = Number(q.get('warm') || 10);
const views = await (await fetch('views.json')).json();
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(1);
renderer.setSize(innerWidth, innerHeight);
renderer.setClearColor(new THREE.Color().setRGB(0.025, 0.035, 0.05, THREE.SRGBColorSpace));
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.add(new THREE.AmbientLight(new THREE.Color(0.32, 0.34, 0.38), 1.0));
const sun = new THREE.DirectionalLight(0xffffff, 1.1);
sun.position.setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - 38), THREE.MathUtils.degToRad(32));
scene.add(sun);
const camera = new THREE.PerspectiveCamera(views.fov_deg, innerWidth / innerHeight, 0.05, 4000);
const lamp = new THREE.PointLight(0xffffff, 0.35, 9);
camera.add(lamp);
scene.add(camera);

const t0 = performance.now();
const buf = await (await fetch(q.get('glb'))).arrayBuffer();
const t1 = performance.now();
await MeshoptDecoder.ready;
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const gltf = await loader.parseAsync(buf, '');
const t2 = performance.now();
scene.add(gltf.scene);
let tris0 = 0, meshes = 0;
gltf.scene.traverse((o) => { if (o.isMesh) { meshes++; tris0 += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; } });
renderer.compile(scene, camera);
const t3 = performance.now();
const result = { glb: q.get('glb'), bytes: buf.byteLength, fetch_ms: t1 - t0, decode_ms: t2 - t1, compile_ms: t3 - t2, meshes, lod0_triangles: tris0, views: {} };

const frame = () => new Promise((r) => requestAnimationFrame(r));
for (const v of views.views) {
  camera.position.fromArray(v.eye);
  camera.up.set(0, 1, 0);
  camera.lookAt(new THREE.Vector3().fromArray(v.target));
  lamp.visible = !!v.lamp;
  const ms = [];
  let last = performance.now(), calls = 0, triangles = 0;
  for (let i = 0; i < WARM + FRAMES; i++) {
    renderer.render(scene, camera);
    calls = renderer.info.render.calls; triangles = renderer.info.render.triangles;
    await frame();
    const now = performance.now();
    if (i >= WARM) ms.push(now - last);
    last = now;
  }
  ms.sort((a, b) => a - b);
  result.views[v.id] = { frames: ms.length, frame_ms_median: ms[ms.length >> 1], frame_ms_p95: ms[Math.floor(ms.length * 0.95)], draw_calls: calls, primitives: triangles };
  window.WF_STILL = v.id;
  await new Promise((r) => { window.WF_ACK = r; });
}
result.renderer = renderer.getContext().getParameter(renderer.getContext().RENDERER);
result.geometries = renderer.info.memory.geometries;
window.WF_BENCH = result;
