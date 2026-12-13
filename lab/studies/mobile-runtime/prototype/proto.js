// Mobile runtime prototype (lab study #85, not the site): the browser-native comparison for the Godot Web walk and EVA view.
// One three.js 0.170.0 page that loads the same DOCKED package the Godot walk imports (wayfarer_docked.glb, recompressed by prep.py),
// starts on ring A's deck at the walk's own spawn (wf_sim_rig.json, stages.circuit.RING_A) and walks the same circuit by a touch stick,
// or orbits the ship from outside (the EVA comparison). Lighting copies the walk's rules: colour ambient 0.18, AgX, one point light per
// manifest emitter with only the nearest 16 within 14 m on (here: 16 fixed lights moved to the nearest emitters, so no shader recompiles),
// and the touch render density 1.25 CSS px with the walk's adaptive 3-D scale (0.35 .. 1.25/dpr of device pixels, 24-45 fps band).
// Presentation only: no physics, doors, characters or simulation. window.__proto reports what the benchmark reads.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const q = new URLSearchParams(location.search);
const MODE = q.get('mode') === 'exterior' ? 'exterior' : 'interior';
const ASSET = q.get('asset') || 'assets/docked-meshopt.glb';
const RENDER_DENSITY = 1.25, SCALE_MIN = 0.35, FPS_LOW = 24, FPS_HIGH = 45;
const VIS_RANGE = Number(q.get('vis') || 28);        // the walk's production-layer interior range (m), applied to small meshes only
const t0 = performance.now();
const P = window.__proto = { mode: MODE, asset: ASSET, ready: false, control_ms: null, load_ms: null, error: null, frames: [], scale: 1, info: null };
document.body.classList.add(MODE);
const hud = document.getElementById('hud');

const dpr = window.devicePixelRatio || 1;
const cap = Math.min(1, RENDER_DENSITY / dpr);
let scale = cap;
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(dpr * scale);
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.AgXToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.prepend(renderer.domElement);
const gl = renderer.getContext();
const dbg = gl.getExtension('WEBGL_debug_renderer_info');
P.gpu = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
P.webgpu = !!navigator.gpu;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x05080d);
scene.add(new THREE.AmbientLight(0xb6c8dc, 0.18 * Math.PI));   // Godot colour ambient energy 0.18 (three's legacy-free units)
const sun = new THREE.DirectionalLight(0xffffff, 0.35 * Math.PI);
sun.position.set(Math.sin(0.8), Math.sin(0.6), Math.cos(0.8));
scene.add(sun);
const camera = new THREE.PerspectiveCamera(MODE === 'interior' ? 75 : 50, innerWidth / innerHeight, 0.05, 4000);

// 16 fixed lamps, moved to the nearest emitters every 0.25 s (the walk's rule without recompiling shaders)
const LAMPS = [];
for (let i = 0; i < 16; i++) {
  const l = new THREE.PointLight(0xffffff, 0, 1, 2);
  scene.add(l);
  LAMPS.push(l);
}
let emitters = [];

function resize() {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
}
addEventListener('resize', resize);

async function json(url) { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); return r.json(); }

// ---- touch: a left-half stick walks the circuit, a right-half drag looks; exterior: OrbitControls (one finger orbit, pinch zoom)
const touch = { stick: null, look: null, move: 0, yaw: 0, pitch: -0.12 };
function bindInterior() {
  const el = renderer.domElement;
  el.addEventListener('pointerdown', (e) => {
    if (e.clientX < innerWidth / 2 && !touch.stick) touch.stick = { id: e.pointerId, y: e.clientY };
    else if (!touch.look) touch.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    if (P.control_ms === null && P.ready) P.control_ms = Math.round(performance.now() - t0);
  });
  el.addEventListener('pointermove', (e) => {
    if (touch.stick && e.pointerId === touch.stick.id) touch.move = Math.max(-1, Math.min(1, (touch.stick.y - e.clientY) / 60));
    if (touch.look && e.pointerId === touch.look.id) {
      touch.yaw -= (e.clientX - touch.look.x) * 0.005;
      touch.pitch = Math.max(-1.2, Math.min(1.2, touch.pitch - (e.clientY - touch.look.y) * 0.005));
      touch.look.x = e.clientX; touch.look.y = e.clientY;
    }
  });
  const end = (e) => {
    if (touch.stick && e.pointerId === touch.stick.id) { touch.stick = null; touch.move = 0; }
    if (touch.look && e.pointerId === touch.look.id) touch.look = null;
  };
  el.addEventListener('pointerup', end);
  el.addEventListener('pointercancel', end);
}

// ---- the circuit: rig points (Blender frame) -> glTF frame (x, z, -y), eye at the floor radius less 1.6 m, up toward the axis
let path = null, s = 0;
function gltf(v) { return new THREE.Vector3(v[0], v[2], -v[1]); }
function pose(sAt) {
  const pts = path.pts, L = path.len;
  let d = ((sAt % L) + L) % L, i = 0;
  while (i < pts.length - 2 && path.cum[i + 1] < d) i++;
  const a = pts[i], b = pts[i + 1], f = (d - path.cum[i]) / Math.max(1e-6, path.cum[i + 1] - path.cum[i]);
  const p = a.clone().lerp(b, f);
  const axis = new THREE.Vector3(p.x, 0, 0);
  const up = axis.clone().sub(p).normalize();
  const eye = p.clone().add(up.clone().multiplyScalar(path.eyeLift));
  const fwd = b.clone().sub(a).normalize();
  return { eye, up, fwd };
}
function placeInteriorCamera() {
  const { eye, up, fwd } = pose(s);
  const right = fwd.clone().cross(up).normalize();
  const look = fwd.clone().applyAxisAngle(up, touch.yaw);
  look.applyAxisAngle(right.clone().applyAxisAngle(up, touch.yaw), touch.pitch);
  camera.position.copy(eye);
  camera.up.copy(up);
  camera.lookAt(eye.clone().add(look));
}

let controls = null;
let culled = [];
function cull() {
  // the walk's production-layer visibility range, simplified: meshes smaller than 2 m are hidden beyond VIS_RANGE
  const e = camera.position;
  for (const m of culled) m.visible = m.userData.c.distanceTo(e) < VIS_RANGE + m.userData.r;
}

let lampT = 0;
function updateLamps() {
  const e = camera.position;
  const near = [];
  for (const em of emitters) { const d = em.p.distanceTo(e); if (d < 14) near.push([d, em]); }
  near.sort((a, b) => a[0] - b[0]);
  for (let i = 0; i < 16; i++) {
    const l = LAMPS[i], em = near[i] && near[i][1];
    if (!em) { l.intensity = 0; continue; }
    l.position.copy(em.p); l.color.setRGB(em.c[0], em.c[1], em.c[2]); l.distance = em.range; l.intensity = em.energy;
  }
}

let fpsT = 0, fpsN = 0, last = performance.now();
function frame(now) {
  const dt = Math.min(0.1, (now - last) / 1000);
  P.frames.push(now - last);
  if (P.frames.length > 2000) P.frames.shift();
  last = now;
  if (MODE === 'interior' && path) {
    s += touch.move * 1.4 * dt;                 // walking pace 1.4 m/s at full stick
    P.s = s;
    placeInteriorCamera();
    cull();
  } else if (controls) controls.update();
  lampT += dt;
  if (lampT > 0.25) { lampT = 0; updateLamps(); }
  // the walk's adaptive 3-D scale
  fpsT += dt; fpsN++;
  if (fpsT >= 2) {
    const fps = fpsN / fpsT; fpsT = 0; fpsN = 0;
    const before = scale;
    if (fps < FPS_LOW && scale > SCALE_MIN + 1e-3) scale = Math.max(SCALE_MIN, scale * 0.85);
    else if (fps > FPS_HIGH && scale < cap - 1e-3) scale = Math.min(cap, scale / 0.9);
    if (scale !== before) { renderer.setPixelRatio(dpr * scale); renderer.setSize(innerWidth, innerHeight); }
    P.scale = scale; P.fps = fps;
  }
  renderer.render(scene, camera);
  const i = renderer.info.render;
  P.info = { calls: i.calls, triangles: i.triangles, geometries: renderer.info.memory.geometries, textures: renderer.info.memory.textures, programs: renderer.info.programs.length };
  hud.textContent = `${MODE} · ${P.info.calls} calls · ${(P.info.triangles / 1000).toFixed(0)} k tris · scale ${scale.toFixed(2)} · ${(P.fps || 0).toFixed(1)} fps`;
  requestAnimationFrame(frame);
}

async function main() {
  const [rig, lights] = await Promise.all([json('assets/path.json'), json('assets/lights.json')]);
  const draco = new DRACOLoader().setDecoderPath('./vendor/three/addons/libs/draco/gltf/');
  const loader = new GLTFLoader().setDRACOLoader(draco).setMeshoptDecoder(MeshoptDecoder);
  const glb = await loader.loadAsync(ASSET);
  P.load_ms = Math.round(performance.now() - t0);
  scene.add(glb.scene);
  glb.scene.updateMatrixWorld(true);
  const box = new THREE.Box3(), sph = new THREE.Sphere();
  glb.scene.traverse((o) => {
    if (!o.isMesh) return;
    box.setFromObject(o).getBoundingSphere(sph);
    if (sph.radius < 2) { o.userData.c = sph.center.clone(); o.userData.r = sph.radius; culled.push(o); }
  });
  emitters = lights.map((l) => ({ p: new THREE.Vector3(...l.p), c: l.c, range: l.range, energy: l.energy }));
  path = { pts: rig.circuit.map(gltf), eyeLift: rig.eye_lift_m };
  path.cum = [0];
  for (let i = 1; i < path.pts.length; i++) path.cum.push(path.cum[i - 1] + path.pts[i].distanceTo(path.pts[i - 1]));
  path.len = path.cum[path.cum.length - 1];
  s = rig.spawn_s;
  if (MODE === 'interior') {
    bindInterior();
    placeInteriorCamera();
  } else {
    const b = new THREE.Box3().setFromObject(glb.scene), c = b.getCenter(new THREE.Vector3()), r = b.getSize(new THREE.Vector3()).length() / 2;
    camera.position.copy(c).add(new THREE.Vector3(r * 0.9, r * 0.45, r * 0.9));
    controls = new OrbitControls(camera, renderer.domElement);
    controls.target.copy(c);
    controls.enableDamping = true;
    renderer.domElement.addEventListener('pointerdown', () => { if (P.control_ms === null && P.ready) P.control_ms = Math.round(performance.now() - t0); });
    culled = [];                                  // the EVA view keeps every mesh (exterior tiers are not modelled here)
  }
  renderer.compile(scene, camera);
  P.ready = true;
  P.ready_ms = Math.round(performance.now() - t0);
  requestAnimationFrame((n) => { last = n; frame(n); });
}
main().catch((e) => { P.error = String(e && e.stack || e); hud.textContent = 'error: ' + P.error; });
