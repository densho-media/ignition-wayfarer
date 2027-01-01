// WEB-001 browser explorer: the exported COAST snapshot (model/wayfarer.glb), its pick labels (model/nodes.json)
// and its build identity (build.json). Runtime axes: metres, bow +X, dorsal +Y (Blender (x,y,z) -> (x,z,-y)).
// All paths are relative so the site works under any subpath. The viewer computes no spacecraft facts.
// WEB-002: build.json is fetched past the browser cache and names the content-addressed GLB; #view=<preset> or #cam=<x,y,z,tx,ty,tz>
// reopens a camera; ?diag shows frame time, draw calls and transfer sizes; ?depth=log draws every
// distance with the logarithmic depth, to compare it with the fitted one (depth.js); leaving the page releases the WebGL context.
// WEB-003: hologram styles over the same meshes, as presentation only: SUBSYSTEMS (the M5 subsystem hologram: unshaded, additive, rim
// and scan bands in each functional subsystem's overlay colour) and ENGINE (the Blender engine exposition hologram: one colour, rim glow,
// wire edges). Colours and classification come from build.json's holo_file (shots/m5_subsystems.toml, SH_ENGINE_HOLOGRAM).
// Fractal shielding: the Brow's ram faces take the hexagonal plate and Sierpinski pattern (shield.js) over their imported materials.
// WEB-004: style, per-target visibility states and focus are separate (appearance.js resolves every node from them); HYBRID focuses
// what is clicked; ghosts are non-additive and drawn once per pixel, holograms add at most HOLO_LAYERS layers (stencil), so dense
// radiator stacks cannot saturate. Imported materials stay on each mesh as userData.material and are put back by the resolver.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { applyHeroLook, HERO_SKY } from './hero-look.js';
import * as A from './appearance.js';
import { patchShield } from './shield.js';
import { loadSkin, patchSkins } from './skin.js';
import { createBatches, createEdges } from './batch.js';
import { createInsides, moveIn } from './bay-insides.js';
import { CARD_ORDER, dressCards, isCard, tintedCard } from './cards.js';
import { createDepth } from './depth.js';
import { volumePlume } from './plume.js';
import { createViewControls, showHelp } from './view-controls.js';
import { ENGINE_WORDS, leadingState } from './engine-words.js';
import { findRooms, roomAround, walkInto } from './rooms.js';
import { partName } from './part-names.js';
import { createMenus, icon } from './menus.js';
import { createPartsPanel } from './parts-panel.js';

const canvas = document.getElementById('view');
const status = document.getElementById('status');
const pickBox = document.getElementById('pick');
const list = document.getElementById('assemblies');
const panel = document.getElementById('panel');
const panelToggle = document.getElementById('panel-toggle');
const appearancePanel = document.getElementById('appearance');
const appearanceToggle = document.getElementById('appearance-toggle');
const drivePanel = document.getElementById('drive');
const driveToggle = document.getElementById('drive-toggle');
const enginePanel = document.getElementById('engine');
const engineToggle = document.getElementById('engine-toggle');
const fuelPanel = document.getElementById('fuel');
const fuelToggle = document.getElementById('fuel-toggle');
const fixturePanel = document.getElementById('fixture');
const bladePanel = document.getElementById('blade');
const bladeToggle = document.getElementById('blade-toggle');
const focusBar = document.getElementById('focusbar');
const sizeToggle = document.getElementById('size-toggle');
const sizeBox = document.getElementById('size');
const cutToggle = document.getElementById('cut-toggle');
const runningChip = document.getElementById('running');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const backToShip = document.getElementById('back-to-ship');
const lookGroup = document.getElementById('look');
const modeBar = document.getElementById('mode');
const DRAWERS = [[panel, panelToggle], [appearancePanel, appearanceToggle], [drivePanel, driveToggle], [enginePanel, engineToggle],
                 [fuelPanel, fuelToggle], [fixturePanel, null], [bladePanel, bladeToggle]];
const menus = createMenus(document.getElementById('viewer-tools'));
const captionHolder = document.getElementById('captions');

let renderer;
try {
  // stencil: the ghost and hologram layer limits (WEB-004)
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true, stencil: true });
} catch (err) {
  status.textContent = 'This browser could not start WebGL, which the 3D view needs. Enable hardware acceleration or try another browser.';
  status.classList.add('error');
  throw err;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
// Transparent order: by renderOrder (holograms, then ghosts, then outlines); ghosts and holograms nearest first, so the one ghost layer
// and the capped hologram layers a pixel keeps are the front ones; every other transparent surface back to front as three.js does.
renderer.setTransparentSort((a, b) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder
  || (a.material.userData.nearFirst && b.material.userData.nearFirst ? a.z - b.z : b.z - a.z) || a.id - b.id);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x000000);

const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 10000);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.12;
controls.zoomToCursor = true;
controls.minDistance = 0.5;
showHelp(document.getElementById('hint'), { pick: true });

// Resource contract (Cost-Efficient Design, docs/WEB_GRAPHICS.md §7 "Idle cost"): the ship is drawn while something changes and for
// active_ms after the last change; a still page draws one frame idle_ms after the end of the last draw, so a change nothing signalled
// still shows within idle_ms. A change is input on the page, the camera moving (damping included), the drive warming or cooling,
// flowing fuel dots, a resize, a finished fetch (the inspector and fuel data arrive after their click) or any call into window.wayfarer.
// ?diag draws every frame: it measures what a frame costs. The browser check (tools/web_check.py STILL_DRAWS) counts the frames a still
// page draws and the animation frames it skips against this declaration.
export const RENDER_BUDGET = { active_ms: 1500, idle_ms: 2000 };
const continuous = new URLSearchParams(location.search).has('diag');
let activeUntil = 0;
function wake(ms = RENDER_BUDGET.active_ms) { activeUntil = Math.max(activeUntil, performance.now() + ms); }
for (const type of ['pointerdown', 'pointerup', 'wheel', 'keydown', 'keyup', 'touchstart', 'touchmove', 'click', 'input', 'change'])
  window.addEventListener(type, () => wake(), { capture: true, passive: true });
window.addEventListener('pointermove', e => { if (e.buttons) wake(); }, { capture: true, passive: true });   // a hover changes nothing in the picture
const fetchOnce = window.fetch.bind(window);
window.fetch = (...a) => fetchOnce(...a).finally(() => wake());

let model = null, box = null, radius = 1;
const groups = new Map();            // assembly name -> THREE.Object3D
let labels = {};                     // node -> [component_id, kind, canon_status, geometry_status]
const records = [];                  // one per WF_ node: { node, id, assembly, group, sid, meshes, res }
const byId = new Map();              // node id -> record
const state = A.initialState();
let selected = null;                 // the selected record (picked part)
let scope = 'node';                  // what the pick box's actions apply to: node | group | assembly | subsystem
let cameraHash = 'view=threequarter';
let size = null, scaleModel = null;      // the size comparison while it is shown: { view, comparison }
let gltfLoader = null;
let cut = null, cutModel = null;         // the cut-away while it is open
const highlight = new THREE.MeshStandardMaterial({ color: 0x4fb3ff, emissive: 0x0d4a80, roughness: 0.5, metalness: 0.1 });
const BACKGROUND = { standard: 0x000000, subsystem: 0x020407, engine: 0x01060a, hybrid: 0x04070b };

// ---- materials ---------------------------------------------------------------------------------------------------------------------
// HOLOGRAM, subsystem tint: the Godot M5 shader (m5_holo.gd): tint * energy * (0.3 + 1.7 rim^2) * scan, additive, depth never written.
// HOLOGRAM, engine tint: the Blender REP_HOLOGRAM material (shot_tools.material): emission 1.6 x tint, alpha 0.12 + 0.55 facing.
// GHOST: low-opacity normal blending in one tint, with an optional rim (silhouette) term; one ghost layer per pixel.
// All three carry the logarithmic depth chunks the renderer uses, so they test depth against the solid meshes correctly.
const VERTEX = `
#include <common>
#include <batching_pars_vertex>
#include <logdepthbuf_pars_vertex>
uniform vec3 tint; uniform float energy;
varying vec3 vWorld; varying vec3 vNormal; varying vec3 vView; varying vec3 vTint;
void main() {
  vTint = tint * energy;
#ifdef USE_BATCHING_COLOR
  vTint = getBatchingColor(getIndirectIndex(gl_DrawID));
#endif
  vec4 w = modelMatrix * vec4(position, 1.0);
  vWorld = w.xyz;
  vNormal = normalize(mat3(modelMatrix) * normal);
  vView = cameraPosition - w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
  #include <logdepthbuf_vertex>
}`;
const HOLO_FRAGMENT = `
#include <logdepthbuf_pars_fragment>
uniform float engine;
varying vec3 vWorld; varying vec3 vNormal; varying vec3 vView; varying vec3 vTint;
void main() {
  #include <logdepthbuf_fragment>
  float facing = 1.0 - abs(dot(normalize(vNormal), normalize(vView)));
  if (engine > 0.5) {
    gl_FragColor = vec4(vTint * 1.6, clamp(0.12 + 0.55 * pow(facing, 1.5), 0.0, 1.0));
  } else {
    float scan = 0.88 + 0.12 * step(0.5, fract(vWorld.y * 1.5));
    gl_FragColor = vec4(vTint * (0.3 + 1.7 * facing * facing) * scan, 1.0);
  }
  #include <colorspace_fragment>
}`;
const GHOST_FRAGMENT = `
#include <logdepthbuf_pars_fragment>
uniform vec3 tint; uniform float strength; uniform float outlines;
varying vec3 vWorld; varying vec3 vNormal; varying vec3 vView;
void main() {
  #include <logdepthbuf_fragment>
  float facing = 1.0 - abs(dot(normalize(vNormal), normalize(vView)));
  float shape = outlines > 0.5 ? 0.35 + 2.6 * facing * facing * facing : 1.0;
  gl_FragColor = vec4(tint, clamp(strength * shape, 0.0, 0.6));
  #include <colorspace_fragment>
}`;
const GHOST_TINT = [0.55, 0.62, 0.70];   // m5_holo.gd's ghost tint
const HOLO_LAYERS = 2;                   // hologram layers a pixel may add (stencil count, low 7 bits; measured: 3 still flattens the radiator stack)
const GHOST_BIT = 0x80;                  // stencil bit: this pixel already has its ghost layer
const ENERGY = { overview: 0.16, subject: 0.55, picked: 0.9 };   // m5_holo.gd's overview and subject energies
let holo = null;                         // the holo_file: subsystems, node -> subsystem id or [id, colour], engine colour
let holoLoading = null;
const holoMaterials = new Map();         // "blend|r,g,b|role" -> ShaderMaterial
const ghostMaterials = new Map();        // "r,g,b" -> ShaderMaterial (strength and outlines uniforms shared through updateGhosts)
const edgeGeometry = new Map();          // mesh geometry -> its EdgesGeometry (engine wire edges and the selection outline; made once)
let edgeMaterial = null;
const outlineMaterial = new THREE.LineBasicMaterial({ color: 0xffc060, transparent: true, opacity: 0.9, depthWrite: false, toneMapped: false });
const outlineBehindMaterial = new THREE.LineBasicMaterial({ color: 0xffc060, transparent: true, opacity: 0.35, depthTest: false, depthWrite: false, toneMapped: false });
let outlineLines = [];

const srgb = rgb => new THREE.Color().setRGB(...rgb, THREE.SRGBColorSpace);

function holoMaterial(rgb, engine, role) {
  const key = `${engine ? 'e' : 's'}|${rgb.join(',')}|${role}`;
  if (!holoMaterials.has(key)) {
    const m = new THREE.ShaderMaterial({
      uniforms: { tint: { value: srgb(rgb) }, energy: { value: engine ? 1.0 : ENERGY[role] }, engine: { value: engine ? 1 : 0 } },
      vertexShader: VERTEX, fragmentShader: HOLO_FRAGMENT, side: THREE.DoubleSide, transparent: true, depthWrite: false,
      blending: engine ? THREE.NormalBlending : THREE.AdditiveBlending, toneMapped: false,
      stencilWrite: true, stencilRef: HOLO_LAYERS, stencilFunc: THREE.GreaterStencilFunc, stencilFuncMask: 0x7f,
      stencilWriteMask: 0x7f, stencilZPass: THREE.IncrementStencilOp,
    });
    m.userData = { nearFirst: true };
    holoMaterials.set(key, m);
  }
  return holoMaterials.get(key);
}

// The parts that look the same are drawn together (batch.js); a mesh keeps the material it is shown with, for the pick box and the checks.
let batches = [];                         // the ship's, and one more for the insides of the ring bays once they are here
const moving = new Set();                // the meshes whose transform changes (the drive's effects)
const batchedHolo = new Map();           // engine or subsystem blending -> the material whose tint and energy come from each part
function batchedHoloMaterial(engine) {
  if (!batchedHolo.has(engine)) {
    const m = holoMaterial([1, 1, 1], engine, 'picked').clone();
    m.userData = { nearFirst: true };
    batchedHolo.set(engine, m);
  }
  return batchedHolo.get(engine);
}
let together = new Set(), alone = [];    // the ship's meshes the batches draw, and those the renderer still visits one by one
// The fitted depth is for the ship by itself: a tool that cuts it open, adds to it or runs its engines keeps the logarithmic one.
const keepsLogarithmicDepth = new URLSearchParams(location.search).get('depth') === 'log';
let depth = null;
const stillParts = [];
const IN_THE_SHIP = new Set(['parts_batch', 'holo_edges', HERO_SKY]);
const shipAlone = () => !cut && !inspector?.active() && ![...moving].some(m => m.visible)
  && scene.children.every(o => !o.visible || o === model || o.isLight || IN_THE_SHIP.has(o.name));
function draw() {
  if (!batches.length) { renderer.render(scene, camera); return; }
  const everything = scene.children;
  const drawnParts = shipAlone() ? stillParts : null;
  const outlines = outlineLines.filter(l => together.has(l.parent));       // an outline belongs to its mesh, which is not visited here
  scene.children = [...everything.filter(o => o !== model), ...alone, ...outlines];    // the thousands of batched parts are not walked in every frame
  if (!keepsLogarithmicDepth) depth ??= createDepth({ renderer, scene, camera, sky: scene.getObjectByName(HERO_SKY) });
  try { depth ? depth.render(drawnParts) : renderer.render(scene, camera); } finally { scene.children = everything; }
}
function drawTogether() {
  if (!batches.length) return;
  const tints = new Set(records.filter(r => r.res.state === 'HOLOGRAM').map(r => r.res.tint));
  // Layers count nearest first, so two blendings, or a running engine's effect among the rest, need each part drawn on its own.
  const effects = new Set([...moving].filter(m => m.visible).map(m => m.renderOrder));
  const oneBlending = tints.size < 2;
  const color = new Map();
  const tintOf = m => { if (!color.has(m)) color.set(m, m.uniforms.tint.value.clone().multiplyScalar(m.uniforms.energy.value)); return color.get(m); };
  const lookOf = mesh => {
    const { material, renderOrder } = mesh;
    if (material.isMeshStandardMaterial) return material.transparent ? null : { material, renderOrder };
    if (effects.has(renderOrder)) return null;
    if (renderOrder === 2) return { material, renderOrder, nearestFirst: true };
    if (renderOrder !== 1 || !oneBlending) return null;
    return { material: batchedHoloMaterial(material.uniforms.engine.value > 0.5), renderOrder, nearestFirst: true, color: tintOf(material) };
  };
  together = new Set(batches.flatMap(own => [...own.assign(lookOf)]));
  alone = records.flatMap(r => r.meshes).filter(m => m.visible && !together.has(m));
}

function ghostMaterial(rgb) {
  const key = rgb.join(',');
  if (!ghostMaterials.has(key)) {
    const m = new THREE.ShaderMaterial({
      uniforms: { tint: { value: srgb(rgb) }, strength: { value: state.ghost }, outlines: { value: state.outlines ? 1 : 0 } },
      vertexShader: VERTEX, fragmentShader: GHOST_FRAGMENT, side: THREE.DoubleSide, transparent: true, depthWrite: false,
      toneMapped: false, stencilWrite: true, stencilRef: GHOST_BIT, stencilFunc: THREE.NotEqualStencilFunc, stencilFuncMask: GHOST_BIT,
      stencilWriteMask: GHOST_BIT, stencilZPass: THREE.ReplaceStencilOp,
    });
    m.userData = { nearFirst: true };
    ghostMaterials.set(key, m);
  }
  return ghostMaterials.get(key);
}

function updateGhosts() {
  for (const m of ghostMaterials.values()) { m.uniforms.strength.value = state.ghost; m.uniforms.outlines.value = state.outlines ? 1 : 0; }
}

function classOf(node) {
  const c = holo?.nodes[node] ?? 'CTX';
  const sid = Array.isArray(c) ? c[0] : c;
  const sub = holo?.subsystems.find(s => s.id === sid);
  return { sid, sub, rgb: Array.isArray(c) ? c[1] : sub ? sub.color : [0.3, 0.31, 0.33] };
}

// The material of one mesh for its node's resolved state.
function materialFor(r, res, mesh) {
  const picked = selected === r && !state.focus;      // a plain selection (no focus): the WEB-001/003 highlight
  if (res.state === 'SOLID') return picked && state.style !== 'hybrid' ? highlight : cut ? cut.material(r, mesh.userData.material) : blade ? blade.material(r, mesh.userData.material) : mesh.userData.material;
  if (res.state === 'GHOST') return ghostMaterial(state.style === 'engine' ? holo.engine_color : GHOST_TINT);
  const role = picked ? 'picked' : state.focus || res.why.endsWith('override') ? 'subject' : 'overview';
  if (res.tint === 'engine') return holoMaterial(picked ? [0.85, 0.95, 1.0] : holo.engine_color, true, role);
  return holoMaterial(picked ? [1, 1, 1] : classOf(r.id).rgb, false, role);
}

// Engine wire edges: only on meshes drawn as an engine-tint hologram, made the first time a mesh needs them. One line draw holds every
// part that stands still; a drive effect that moves carries its own.
let wire = null;
const edgesOf = mesh => {
  if (!edgeGeometry.has(mesh.geometry)) edgeGeometry.set(mesh.geometry, new THREE.EdgesGeometry(mesh.geometry, 30));
  return edgeGeometry.get(mesh.geometry);
};
function setMovingEdges(mesh, on) {
  if (!on && !mesh.userData.edges) return;
  if (!mesh.userData.edges) {
    const line = new THREE.LineSegments(edgesOf(mesh), edgeMaterial);
    line.name = 'holo_edges';
    line.raycast = () => {};       // picking stays on the meshes
    mesh.add(line);
    mesh.userData.edges = line;
  }
  mesh.userData.edges.visible = on;
}
function drawEdges(meshes) {
  if (!meshes.length && !wire) return;
  edgeMaterial ??= new THREE.LineBasicMaterial({ color: srgb(holo.engine_color), transparent: true, opacity: 0.35, depthWrite: false,
                                                  blending: THREE.AdditiveBlending, toneMapped: false });
  wire ??= createEdges({ scene, material: edgeMaterial });
  const edged = new Set(meshes);
  for (const mesh of moving) setMovingEdges(mesh, edged.has(mesh));
  wire.show(meshes.filter(m => m.visible && !moving.has(m)), edgesOf);
}

// The selection outline: the selected part's feature edges, drawn over whatever state it has.
function setOutline() {
  for (const l of outlineLines) l.removeFromParent();
  outlineLines = [];
  if (!selected) return;
  for (const mesh of selected.meshes) if (!isCard(mesh.userData.material)) for (const material of [outlineBehindMaterial, outlineMaterial]) {
    const line = new THREE.LineSegments(edgesOf(mesh), material);
    line.name = 'selection_outline';
    line.renderOrder = 3;
    line.raycast = () => {};
    mesh.add(line);
    outlineLines.push(line);
  }
}

// ---- the resolver applied to the scene ---------------------------------------------------------------------------------------------
let appliedStyle = 'standard';         // the style the scene shows now (state.style changes before the colours arrive)
const isDisplayOnly = (r) => !!buildInfo?.hero?.display_kinds.includes(labels[r.id]?.[1]) && selected !== r;
function cutAwayLook(r, res) {
  if (!cut || res.why !== 'style') return res;
  if (cut.isReplaced(r)) return { state: 'HIDDEN', why: 'cut-away' };
  return cut.isInFront(r) ? { state: 'GHOST', tint: 'ghost', why: 'cut-away' } : res;
}
function applyAppearance() {
  if (!model) return;
  appliedStyle = state.style;
  const edged = [];
  for (const r of records) {
    const res = r.res = cutAwayLook(r, A.resolve(state, r, A.inFocus(state, r)));
    const hidden = res.state === 'HIDDEN';
    for (const mesh of r.meshes) {
      mesh.visible = mesh.userData.visible && !hidden && !(state.style === 'standard' && !state.focus && isDisplayOnly(r));
      if (hidden) continue;
      const painted = isCard(mesh.userData.material), card = painted && res.state === 'SOLID';
      if (painted) mesh.visible &&= card;
      mesh.material = !card ? materialFor(r, res, mesh) : selected === r && !state.focus && state.style !== 'hybrid' ? tintedCard(mesh.userData.material, highlight) : mesh.userData.material;
      mesh.renderOrder = card ? CARD_ORDER : res.state === 'GHOST' ? 2 : res.state === 'HOLOGRAM' ? 1 : 0;
      if (res.state === 'HOLOGRAM' && res.tint === 'engine') edged.push(mesh);
    }
  }
  drawEdges(edged);
  drawTogether();
  updateGhosts();
  setOutline();
  scene.background.set(BACKGROUND[state.style]);
  const sky = scene.getObjectByName(HERO_SKY);
  if (sky) sky.visible = state.style === 'standard';
  syncControls();
  writeHash();
}

function needsHolo() {
  return state.style !== 'standard' || state.focus || state.overrides.size > 0;
}

const classify = parts => { for (const r of parts) { r.sid = classOf(r.id).sid; r.group = holo.groups?.[r.id] || ''; } };
async function ensureHolo({ quiet = false } = {}) {
  if (holo) return true;
  holoLoading ??= (async () => {
    if (!quiet) { status.hidden = false; status.textContent = 'Loading the colours…'; }
    const data = await fetch(buildInfo?.holo_file || 'model/holo.json').then(r => r.ok ? r.json() : null).catch(() => null);
    if (!quiet) status.hidden = true;
    if (!data) {
      holoLoading = null;
      if (!quiet) { status.hidden = false; status.textContent = 'The colours could not be loaded.'; status.classList.add('error'); }
      return false;
    }
    holo = data;
    classify(records);
    return true;
  })();
  return holoLoading;
}

// Every change goes through here: mutate the state, fetch the colours if the new state draws a hologram or ghost, resolve, render.
async function update(mutate) {
  mutate(state);
  if (needsHolo() && !(await ensureHolo())) {
    Object.assign(state, A.initialState());
  }
  if (needsHolo() && !insides.here()) await lookInside();
  if (holo) pruneMissing();
  applyAppearance();
}

// A bookmarked group or subsystem that this build no longer has (a later model) is dropped instead of focusing nothing.
function pruneMissing() {
  if (state.focus?.kind === 'system') state.focus.parts = holo.systems?.find(system => system.id === state.focus.id)?.parts;
  if (state.focus?.kind === 'system' && !state.focus.parts) state.focus = null;
  const has = (kind, id) => records.some(r => (kind === 'group' ? r.group : r.sid) === id);
  if (state.focus && ['group', 'subsystem'].includes(state.focus.kind) && !has(state.focus.kind, state.focus.id)) state.focus = null;
  for (const k of [...state.overrides.keys()]) {
    if ((k.startsWith('g:') && !has('group', k.slice(2))) || (k.startsWith('s:') && !has('subsystem', k.slice(2)))) state.overrides.delete(k);
  }
}

// ---- controls ----------------------------------------------------------------------------------------------------------------------
// Blender suffixes the export groups (.001); the loader drops the dot.
const pretty = name => name.replace(/^Assembly_/, '').replace(/[._]?\d{3}$/, '').split('_')
  .map((w, i) => i ? w.toLowerCase() : w[0] + w.slice(1).toLowerCase()).join(' ');

// Stable identifiers keep their short prefixes; the pick box names the part by its current name too (issues #77, #106).
const PART_NAMES = [[/^brow_/, 'Bow Shield'], [/^SB_/, 'Stern Shield'], [/^RC_Turret_/, 'Turret Guard'], [/^RC_/, 'Rim Back Cover'], [/^EA_/, 'Engine Armour'], [/^SN_/, 'Strike Net'],
                    [/^Stern_Lance/, 'stern Lance'], [/^EYE_(Facet|Aperture|Pylon|Arm|Lid)_/, 'EYE telescope turret']];
const shieldName = id => { const hit = PART_NAMES.find(([re]) => re.test(id || '')); return hit ? `${id} (${hit[1]})` : id; };

function targetName(kind, id) {
  if (kind === 'assembly') return pretty(id);
  if (kind === 'group') {             // WF.RADIATOR.01 -> Radiator 01, WF.DRIVE.NODE.DRIVE_NOZZLE_1 -> Drive nozzle 1
    const parts = id.replace(/^WF\./, '').split('.');
    const tail = parts.pop();
    return /^\d+$/.test(tail) && parts.length ? `${pretty(parts.pop())} ${tail}` : pretty(tail);
  }
  if (kind === 'subsystem') { const s = holo?.subsystems.find(x => x.id === id); return s ? s.plain || s.name : id; }
  if (kind === 'system') return holo?.systems?.find(system => system.id === id)?.name ?? id;
  if (kind === 'set') return id;
  return plainName(byId.get(id)) || shieldName(labels[id]?.[0] || id);
}
const plainName = r => r && (partName(labels[r.id]?.[0]) || (holo && classOf(r.id).sub?.plain) || pretty(r.assembly));

// The target the pick box's actions apply to: the selected part, its assembly or its subsystem.
function scopeTarget() {
  if (!selected) return null;
  if (scope === 'group' && selected.group) return { kind: 'group', id: selected.group, key: 'g:' + selected.group };
  if (scope === 'assembly' && selected.assembly) return { kind: 'assembly', id: selected.assembly, key: 'a:' + selected.assembly };
  if (scope === 'subsystem' && holo) return { kind: 'subsystem', id: selected.sid, key: 's:' + selected.sid };
  return { kind: 'node', id: selected.id, key: 'n:' + selected.id };
}

const STYLE_NOTES = {
  standard: 'The ship in its materials.',
  subsystem: 'One colour for each system. Parts names them.',
  engine: 'The whole ship as a one-colour hologram, edges drawn.',
  hybrid: 'Click a part: it stays solid, the rest turns see-through.',
};

const CUT_NOTE = 'Ring A, opened. Press a room to look inside.';

function lightStyle(name) {
  for (const b of document.querySelectorAll('[data-style]')) b.setAttribute('aria-pressed', String(b.dataset.style === name && !cut));
  cutToggle.setAttribute('aria-pressed', String(!!cut));
}

function syncControls({ refit = false } = {}) {
  lightStyle(state.style);
  document.getElementById('style-note').textContent = cut ? '' : STYLE_NOTES[state.style] || '';
  const look = A.effectiveLook(state);
  for (const b of document.querySelectorAll('[data-look]')) b.setAttribute('aria-pressed', String(b.dataset.look === look));
  for (const b of document.querySelectorAll('[data-ctx]')) b.setAttribute('aria-pressed', String(b.dataset.ctx === state.contextLook));
  const slider = document.getElementById('ghost');
  slider.value = Math.round(state.ghost * 100);
  document.getElementById('ghost-value').textContent = `${slider.value} %`;
  document.getElementById('outlines').checked = state.outlines;
  for (const sel of list.querySelectorAll('select')) sel.value = state.overrides.get('a:' + sel.dataset.assembly) || '';
  if (state.focus) document.getElementById('focus-name').textContent = targetName(state.focus.kind, state.focus.id);
  showOnlyWhatWorks();
  if (!panel.hidden) partsPanel.render(state.focus);
  showPick({ refit });
  focusBar.hidden = !state.focus || !pickBox.hidden || !!openDrawerPanel() || !!size;
  const waitsForPick = state.style === 'hybrid' && !selected && !state.focus && !openDrawerPanel();
  modeBar.hidden = !!size || !(cut || waitsForPick);
  document.getElementById('mode-note').textContent = cut ? CUT_NOTE : STYLE_NOTES.hybrid;
}

// A control is on screen only while it can change something: a tool that draws its own subject keeps the looks to itself, and
// the fading settings and the two ways back appear once there is something to fade or to take back.
function showOnlyWhatWorks() {
  const toolOwnsLook = !!blade?.active() || state.focus?.kind === 'set';
  const faded = records.some(r => r.res?.state === 'GHOST');
  lookGroup.hidden = toolOwnsLook;
  menus.closeUnusable();
  appearanceToggle.hidden = toolOwnsLook || !(state.focus || faded);
  document.getElementById('reset-appearance').hidden = !A.encode(state) && !cut;
  document.getElementById('show-all').hidden = ![...state.overrides.values()].includes('HIDDEN');
  for (const row of appearancePanel.querySelectorAll('.only-focus')) row.hidden = !state.focus;
  for (const row of appearancePanel.querySelectorAll('.only-ghosts')) row.hidden = !faded;
  if (appearanceToggle.hidden && !appearancePanel.hidden) {
    appearancePanel.hidden = true;
    appearanceToggle.setAttribute('aria-expanded', 'false');
  }
}

let recordOpen = false;
let toolsOpen = false;
const pickBody = pickBox.querySelector('.pick-body');
const SINGLE_OUT = { node: 'Single out', group: 'Single out the group', assembly: 'Single out the assembly', subsystem: 'Single out the subsystem' };
function shownState(target) {
  const states = new Set(records.filter(r => A.inFocus({ focus: target }, r)).map(r => r.res?.state));
  return states.size === 1 ? [...states][0] : null;
}
function showPick({ refit = false } = {}) {
  pickBox.hidden = !selected || !!openDrawerPanel();
  if (!pickBox.hidden) drawPick();
  makeRoom({ refit });
}
function drawPick() {
  const r = selected;
  const [component, kind, canon, geometry] = labels[r.id] || [r.id, '', '', ''];
  const sub = holo ? classOf(r.id).sub : null;
  const system = sub && partsPanel.systemOf(sub.id);
  const title = document.createElement('h2');
  title.textContent = plainName(r) || shieldName(component);
  const line = document.createElement('p');
  line.className = 'pick-line';
  line.textContent = sub?.line || '';
  const belongs = system ? button(`${system.name} › ${sub.plain}`, () => openParts({ kind: 'subsystem', id: sub.id }), { data: { act: 'system' }, title: 'Show the subsystem this part belongs to' }) : '';
  if (belongs) { belongs.className = 'parts-back'; belongs.prepend(icon(system.icon)); }
  const record = document.createElement('details');
  record.className = 'pick-record';
  record.open = recordOpen;
  record.addEventListener('toggle', () => { recordOpen = record.open; });
  const modelName = document.createElement('summary');
  modelName.textContent = `Model part: ${shieldName(component)}`;
  const info = document.createElement('span');
  record.append(modelName, info);
  info.textContent = [pretty(r.assembly), r.group && targetName('group', r.group), shieldName(kind), canon && `canon ${canon}`, geometry && `geometry ${geometry}`,
                      sub && `${sub.id} ${sub.name}`, r.res && `shown ${r.res.state.toLowerCase()} (${r.res.why})`]
    .filter(Boolean).join(' · ');
  const scopes = document.createElement('div');
  scopes.className = 'chips';
  scopes.setAttribute('role', 'group');
  scopes.setAttribute('aria-label', 'Apply to');
  scopes.append(chipLabel('Apply to'));
  for (const [k, label] of [['node', 'This part'], ['group', 'Group'], ['assembly', 'Assembly'], ['subsystem', 'Subsystem']]) {
    if ((k === 'subsystem' && !holo) || (k === 'group' && !r.group)) continue;
    scopes.append(button(label, () => { scope = k; showPick(); }, { pressed: scope === k, data: { scope: k } }));
  }
  const t = scopeTarget();
  const current = state.overrides.get(t.key);
  const actions = document.createElement('div');
  actions.className = 'chips actions';
  const looks = document.createElement('div');
  looks.className = 'chips actions';
  looks.setAttribute('role', 'group');
  looks.setAttribute('aria-label', 'Show as');
  const focused = state.focus && state.focus.kind === t.kind && state.focus.id === t.id;
  if (kind === FIXTURE_KIND) actions.append(button('Its history', () => openFixture({ component }), { data: { act: 'history' }, primary: true }));
  if (BLADE_PART.test(component) && buildInfo?.blade_file) actions.append(button('How it works', () => openBlade(selected), { data: { act: 'blade' }, primary: true }));
  actions.append(
    button(focused ? 'Show all again' : SINGLE_OUT[t.kind], () => update(s => { s.focus = focused ? null : { kind: t.kind, id: t.id }; }), { data: { act: 'focus' } }),
    button('Zoom to it', () => glide(frameSelection), { data: { act: 'frame' }, title: 'Zoom to the selection (F)' }));
  const shown = shownState(t);
  looks.append(chipLabel('Show as'),
    ...['SOLID', 'HOLOGRAM', 'GHOST', 'HIDDEN'].map(st => button({ SOLID: 'Solid', HOLOGRAM: 'Hologram', GHOST: 'Faint', HIDDEN: 'Hidden' }[st],
      () => update(s => { s.overrides.set(t.key, st); if (st === 'HIDDEN' && t.kind === 'node') selected = null; }),
      { pressed: shown === st, data: { act: st.toLowerCase() } })));
  if (current) looks.append(button('Undo', () => update(s => { s.overrides.delete(t.key); }), { data: { act: 'restore' } }));
  const tools = document.createElement('details');
  tools.className = 'pick-tools';
  tools.open = toolsOpen;
  tools.addEventListener('toggle', () => { toolsOpen = tools.open; });
  const toolsName = document.createElement('summary');
  toolsName.textContent = 'Change its look';
  tools.append(toolsName, scopes, looks);
  pickBody.replaceChildren(belongs, title, line, waysOn(r, sub), actions, tools, record);
}

let roomPlaces = null;
function waysOn(record, sub) {
  roomPlaces ??= findRooms({ records, labels }).places;
  const room = roomAround(roomPlaces, record);
  const pages = (sub?.pages || []).filter(({ href }) => !(room && href === 'interior/')).map(({ label, href }) => [label, `../${href}`]);
  const ways = Object.assign(document.createElement('p'), { className: 'pick-ways', hidden: !room && !pages.length });
  for (const [label, href] of [...(room ? [[`Walk into this room: ${room.text}`, walkInto(room.sector)]] : []), ...pages])
    ways.append(Object.assign(document.createElement('a'), { href, textContent: label }));
  return ways;
}

function chipLabel(text) {
  const label = document.createElement('span');
  label.className = 'chip-label';
  label.textContent = text;
  return label;
}

function button(text, onClick, { pressed, data = {}, title, primary = false } = {}) {
  const b = document.createElement('button');
  b.textContent = text;
  if (pressed !== undefined) b.setAttribute('aria-pressed', String(pressed));
  for (const [k, v] of Object.entries(data)) b.dataset[k] = v;
  if (title) b.title = title;
  if (primary) b.className = 'primary';
  b.addEventListener('click', onClick);
  return b;
}

// ---- the Parts panel: main systems, then the subsystems inside each (parts-panel.js) ------------------------------------------------
const PART_TOOLS = {
  S10: [{ name: 'Engines on/off', iconName: 'flame', toggle: driveToggle }, { name: 'Engine parts', iconName: 'propulsion', toggle: engineToggle }],
  S09: [{ name: 'How a blade works', iconName: 'thermal', toggle: bladeToggle }],
  S03: [{ name: 'Open rings', iconName: 'habitat', toggle: cutToggle }],
  S04: [{ name: 'Open rings', iconName: 'habitat', toggle: cutToggle }],
  ...Object.fromEntries(['S05', 'S06', 'S07'].map(id => [id, [{ name: 'Fuel flow', iconName: 'flow', toggle: fuelToggle }]])),
};
const partsPanel = createPartsPanel({
  body: panel.querySelector('.parts-body'), catalogue: () => holo, choose: singleOut, zoom: () => glide(frameSelection),
  toolsFor: id => (PART_TOOLS[id] || []).filter(({ toggle }) => !toggle.hidden).map(tool => ({ ...tool, open: () => tool.toggle.click() })),
});
const isInCatalogue = focus => ['system', 'subsystem'].includes(focus?.kind);
async function singleOut(focus) {
  viewBeforeTool = null;
  selected = null;
  hideSize();
  closeCut();
  await update(s => { s.focus = focus; });
  if (state.focus) glide(frameSelection); else wholeShip();
}
async function openParts(focus = null) {
  selected = null;
  if (panel.hidden) openDrawer(panel);
  await ensureHolo({ quiet: true });
  if (focus) await singleOut(focus);
  else await update(s => { if (!isInCatalogue(s.focus)) s.focus = null; });
}

// Assembly visibility: each assembly's state (Auto follows style and focus), stable across selection and camera changes.
function buildPanel() {
  list.innerHTML = '';
  for (const [name] of [...groups].sort((a, b) => pretty(a[0]).localeCompare(pretty(b[0])))) {
    const count = records.filter(r => r.assembly === name).length;
    const li = document.createElement('li');
    const label = document.createElement('label');
    const text = document.createElement('span');
    text.textContent = pretty(name);
    const n = document.createElement('span');
    n.className = 'count'; n.textContent = count;
    const sel = document.createElement('select');
    sel.dataset.assembly = name;
    sel.setAttribute('aria-label', `${pretty(name)} appearance`);
    for (const [v, t] of [['', 'Auto'], ['SOLID', 'Solid'], ['HOLOGRAM', 'Hologram'], ['GHOST', 'Ghost'], ['HIDDEN', 'Hidden']]) {
      const o = document.createElement('option'); o.value = v; o.textContent = t; sel.append(o);
    }
    sel.addEventListener('change', () => update(s => {
      if (sel.value) s.overrides.set('a:' + name, sel.value); else s.overrides.delete('a:' + name);
      if (sel.value === 'HIDDEN' && selected?.assembly === name) selected = null;
    }));
    label.append(text, n, sel); li.append(label); list.append(li);
  }
}

// Show all: every HIDDEN override is lifted; other states stay. Reset appearance: the initial state (Standard, no focus, no override,
// default ghost settings), no selection, every mesh back on its imported material and visibility; the camera stays where it is.
function showAll() {
  update(s => { for (const [k, v] of [...s.overrides]) if (v === 'HIDDEN') s.overrides.delete(k); });
}
function resetAppearance() {
  closeCut();
  selected = null;
  scope = 'node';
  Object.assign(state, A.initialState());
  applyAppearance();
  for (const r of records) for (const mesh of r.meshes) {
    if (mesh.userData.edges) { mesh.userData.edges.removeFromParent(); delete mesh.userData.edges; }
  }
  wire?.dispose();
  for (const g of edgeGeometry.values()) g.dispose();
  edgeGeometry.clear();
}

// ---- camera ------------------------------------------------------------------------------------------------------------------------
// Camera views: direction from the target to the camera and the screen-up vector, in runtime axes.
const VIEWS = {
  threequarter: { dir: [0.75, 0.45, 0.85], up: [0, 1, 0] },
  side:         { dir: [0, 0, 1],          up: [0, 1, 0] },
  top:          { dir: [0, 1, 0.0001],     up: [0, 1, 0] },
  front:        { dir: [1, 0, 0],          up: [0, 1, 0] },
  aft:          { dir: [-1, 0, 0],         up: [0, 1, 0] },
};

const openDrawerPanel = () => DRAWERS.map(([drawer]) => drawer).find(drawer => !drawer.hidden) || null;

// The part of the canvas no panel covers: a side panel takes a strip on its side, a phone's sheet takes the bottom.
let covered = { left: 0, right: 0, top: 0, bottom: 0 };
const handheldSideways = matchMedia('(max-height: 480px) and (min-width: 641px)');
function measureCovered() {
  const c = canvas.getBoundingClientRect(), found = { left: 0, right: 0, top: 0, bottom: 0 };
  for (const p of [openDrawerPanel(), pickBox, sizeBox, handheldSideways.matches && document.getElementById('viewer-tools')]) {
    const r = p && !p.hidden && p.getBoundingClientRect();
    if (!r || !r.width) continue;
    if (r.width > 0.6 * c.width || r.width > 3 * r.height) {
      if (r.top + r.bottom < c.top + c.bottom) found.top = Math.max(found.top, r.bottom - c.top);
      else found.bottom = Math.max(found.bottom, c.bottom - r.top);
    }
    else if (r.left + r.right < c.left + c.right) found.left = Math.max(found.left, r.right - c.left);
    else found.right = Math.max(found.right, c.right - r.left);
  }
  const limit = (a, b, size) => { const k = Math.min(1, 0.65 * size / Math.max(1, found[a] + found[b])); found[a] *= k; found[b] *= k; };
  limit('left', 'right', c.width); limit('top', 'bottom', c.height);
  return found;
}
const freeArea = () => ({ width: 1 - (covered.left + covered.right) / Math.max(1, canvas.clientWidth),
                          height: 1 - (covered.top + covered.bottom) / Math.max(1, canvas.clientHeight) });

// How far the image is shifted, in pixels, and where that shift is going.
const slide = new THREE.Vector2(), slideTo = new THREE.Vector2();
const SLIDE_S = 0.12;
function applySlide() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (slide.x || slide.y) camera.setViewOffset(w, h, slide.x, slide.y, w, h); else if (camera.view) camera.clearViewOffset();
}
function slideOn(dt) {
  if (slide.equals(slideTo)) return false;
  slide.lerp(slideTo, 1 - Math.exp(-dt / SLIDE_S));
  if (slide.distanceTo(slideTo) < 0.5) slide.copy(slideTo);
  applySlide();
  return true;
}

// The image shifts so that its centre is the centre of the free area; a preset view is fitted again into that area.
function makeRoom({ refit = true } = {}) {
  const next = measureCovered();
  const changed = Object.keys(next).some(k => Math.abs(next[k] - covered[k]) > 1);
  covered = next;
  slideTo.set((next.right - next.left) / 2, (next.bottom - next.top) / 2);
  if (!model || reducedMotion.matches) slide.copy(slideTo);
  applySlide();
  if (changed && refit && !flight && cameraHash.startsWith('view=')) glide(() => frame(cameraHash.slice(5)));
  wake();
}

// A camera move the visitor can follow: `move` places the camera at once, then the view travels there from where it was. Touching the ship stops it.
const GLIDE_MS = 650, SIZE_GLIDE_MS = 3200;
let flight = null;
const WORLD_UP = new THREE.Vector3(0, 1, 0);
const orbitAxis = WORLD_UP.clone();
function orbitAbout(axis) {
  orbitAxis.copy(axis);
  controls._quat.setFromUnitVectors(axis, WORLD_UP);
  controls._quatInverse.copy(controls._quat).invert();
}
const poseNow = () => ({ axis: orbitAxis.clone(), position: camera.position.clone(), target: controls.target.clone(), up: camera.up.clone(), near: camera.near, far: camera.far });
function setPose(p) {
  orbitAbout(p.axis);
  camera.position.copy(p.position); controls.target.copy(p.target); camera.up.copy(p.up);
  camera.near = p.near; camera.far = p.far;
  camera.updateProjectionMatrix();
  controls.update();
}
function glide(move, duration_ms = GLIDE_MS) {
  const from = poseNow();
  move();
  const to = poseNow();
  if (reducedMotion.matches || from.position.distanceTo(to.position) < 0.01) return;
  setPose({ ...from, near: Math.min(from.near, to.near), far: Math.max(from.far, to.far) });
  flight = { from, to, start: performance.now(), duration_ms };
}
function flyOn(now) {
  if (!flight) return false;
  const { from, to, start, duration_ms } = flight, t = Math.min(1, (now - start) / duration_ms), k = t * t * (3 - 2 * t);
  if (t >= 1) { flight = null; setPose(to); return true; }
  const a = from.position.clone().sub(from.target), b = to.position.clone().sub(to.target);
  const distance = Math.exp(THREE.MathUtils.lerp(Math.log(a.length()), Math.log(b.length()), k));
  const direction = a.normalize().lerp(b.normalize(), k);
  if (direction.lengthSq() < 1e-4) direction.set(0, 1, 0.01);
  controls.target.lerpVectors(from.target, to.target, k);
  camera.up.lerpVectors(from.up, to.up, k).normalize();
  camera.position.copy(controls.target).addScaledVector(direction.normalize(), distance);
  return true;
}

// A tool brings its part of the ship into view; closing it returns the view, unless the visitor has moved since.
let viewBeforeTool = null;
function visit(target, direction, up = WORLD_UP) {
  if (target.isEmpty()) return;
  const before = viewBeforeTool || { pose: poseNow(), hash: cameraHash };
  glide(() => { fitBox(target, new THREE.Vector3(...direction).normalize(), up, up); bookmark(); });
  viewBeforeTool = before;
}
function returnView() {
  const before = viewBeforeTool;
  viewBeforeTool = null;
  if (!before) return;
  if (before.hash.startsWith('view=')) glide(() => frame(before.hash.slice(5)));
  else { glide(() => setPose(before.pose)); cameraHash = before.hash; writeHash(); }
}
const boxOf = chosen => {
  const b = new THREE.Box3();
  for (const r of records) if (chosen(r)) for (const mesh of r.meshes) b.expandByObject(mesh);
  return b;
};

// Drops the damping's leftover motion, so that a view lands exactly.
function stopDrifting() {
  const damping = controls.enableDamping;
  controls.enableDamping = false;
  controls.update();
  controls.enableDamping = damping;
}

// How far away the whole ship fits the view from any side; the farthest view is three times that.
const FARTHEST_WHOLE_SHIPS = 3;
function farthest() {
  const halfVertical = THREE.MathUtils.degToRad(camera.fov) / 2;
  const halfHorizontal = Math.atan(Math.tan(halfVertical) * camera.aspect);
  return FARTHEST_WHOLE_SHIPS * 1.08 * radius / Math.sin(Math.min(halfVertical, halfHorizontal));
}
function reach(distance = 0) {
  controls.maxDistance = Math.max(farthest(), distance);
  camera.far = controls.maxDistance + radius * 4;
  camera.updateProjectionMatrix();
}

// Fit a box along a view direction: its projection on the camera's right and up axes fills the view.
function fitBox(target, dir, up, axis = WORLD_UP) {
  flight = null;
  orbitAbout(axis);
  const damping = controls.enableDamping;
  stopDrifting();
  controls.enableDamping = false;
  const centre = target.getCenter(new THREE.Vector3());
  const right = new THREE.Vector3().crossVectors(up, dir).normalize();
  const trueUp = new THREE.Vector3().crossVectors(dir, right).normalize();
  let w = 0, h = 0, d = 0;
  for (let i = 0; i < 8; i++) {
    const c = new THREE.Vector3(i & 1 ? target.max.x : target.min.x, i & 2 ? target.max.y : target.min.y, i & 4 ? target.max.z : target.min.z).sub(centre);
    w = Math.max(w, Math.abs(c.dot(right))); h = Math.max(h, Math.abs(c.dot(trueUp))); d = Math.max(d, c.dot(dir));
  }
  const vfov = THREE.MathUtils.degToRad(camera.fov) / 2;
  const hfov = Math.atan(Math.tan(vfov) * camera.aspect);
  const free = freeArea();
  const dist = 1.08 * Math.max(h / (Math.tan(vfov) * free.height), w / (Math.tan(hfov) * free.width)) + d;
  camera.up.copy(up);
  camera.position.copy(centre).addScaledVector(dir, dist);
  controls.target.copy(centre);
  camera.near = Math.max(0.05, Math.min(radius / 2000, dist / 200));
  reach(dist);
  controls.update();
  controls.enableDamping = damping;
}

function frame(viewName = 'threequarter') {
  if (!box) return;
  const view = VIEWS[viewName] || VIEWS.threequarter;
  fitBox(box, new THREE.Vector3(...view.dir).normalize(), new THREE.Vector3(...view.up));
  for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', String(b.dataset.view === viewName));
  cameraHash = `view=${viewName}`;
  writeHash();
}

// Frame selection: the focus subject, else the selected part (or its scope), from the current viewing direction.
const boxOfTarget = t => boxOf(r => A.inFocus({ focus: t }, r) && r.res?.state !== 'HIDDEN' && r.meshes.some(m => m.userData.visible));
const viewDirection = () => camera.position.clone().sub(controls.target).normalize();
function frameSelection() {
  const t = state.focus || scopeTarget();
  const target = t && boxOfTarget(t);
  if (!target || target.isEmpty()) return;
  fitBox(target, viewDirection(), camera.up.clone(), orbitAxis);
  bookmark();
}

// The view turns around a part from now on: it slides over at the same distance and from the same side, outside the part itself.
function turnAround(part, spot = part.getCenter(new THREE.Vector3()), distance = camera.position.distanceTo(controls.target)) {
  if (part.isEmpty()) return;
  const size = part.getSize(new THREE.Vector3()).length() / 2;
  glide(() => {
    stopDrifting();
    const direction = viewDirection();
    controls.target.copy(spot);
    camera.position.copy(spot).addScaledVector(direction, Math.max(distance, 1.2 * size, controls.minDistance));
    controls.update();
    bookmark();
  });
  view.setNearest(Math.max(NEAREST_M, Math.min(size, distance)));
  controls.zoomToCursor = false;
}
function turnAroundShip() {
  view.setNearest(NEAREST_M);
  controls.zoomToCursor = true;
}
function wholeShip() {
  const direction = viewDirection();
  const preset = Object.keys(VIEWS).find(name => new THREE.Vector3(...VIEWS[name].dir).normalize().dot(direction) > 0.99999);
  glide(() => {
    if (preset) { frame(preset); return; }
    fitBox(box, direction, new THREE.Vector3(0, 1, 0));
    bookmark();
  });
}
function goToSpot(ray) {
  const hit = hitAlong(ray);
  if (!hit) return;
  if (blade?.active()) { turnAround(new THREE.Box3().setFromCenterAndSize(hit.point, BLADE_SPOT), hit.point, camera.position.distanceTo(hit.point) / 2); return; }
  if (hit.record !== selected) select(hit.record, { move: false });
  const part = boxOfTarget(scopeTarget());
  const size = part.getSize(new THREE.Vector3()).length() / 2;
  turnAround(part, hit.point, Math.min(camera.position.distanceTo(hit.point), 1.2 * size / Math.sin(THREE.MathUtils.degToRad(camera.fov) / 2)));
}
const NEAREST_M = controls.minDistance;
const BLADE_SPOT = new THREE.Vector3(1, 1, 1);
const shipBounds = () => size ? size.comparison.shots[size.view].box.clone().union(box) : box;
const view = createViewControls({
  THREE, camera, controls, canvas, keysOn: window, bounds: shipBounds, whole: () => chooseView('threequarter'), letGo, goTo: goToSpot,
  surfaceAt: (x, y) => pickHit(x, y)?.point ?? null, changed: () => wake(),
});
document.getElementById('viewer-tools').append(view.modeButtons());

// The ship can still leave the picture between its parts: then one button brings it back.
const partBounds = [];
const sightline = new THREE.Frustum();
function shipInView() {
  camera.updateMatrixWorld();
  sightline.setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  return partBounds.some(part => sightline.intersectsBox(part.box) && sightline.intersectsSphere(part.sphere));
}
backToShip.addEventListener('click', () => chooseView('threequarter'));

// The bookmark: the camera part first (view= or cam=, as WEB-002/003 links have it), then the appearance state without defaults.
function writeHash() {
  const rest = [A.encode(state), cut && 'cut=1', size && `size=${size.view}`, driveHash(), inspector?.hash(), fuel?.hash(), fixture?.hash(), blade?.hash()].filter(Boolean).join('&');
  history.replaceState(null, '', `#${cameraHash}${rest ? '&' + rest : ''}`);
}

// Camera bookmarks: the preset name, or the exact camera position and target (metres, runtime axes) written after each drag.
function bookmark() {
  const r = v => v.toArray().map(x => +x.toFixed(2)).join(',');
  viewBeforeTool = null;
  cameraHash = `cam=${r(camera.position)},${r(controls.target)}`;
  writeHash();
  for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', 'false');
}
const namesAnInside = hash => (hash.match(/WF_[0-9a-f]{16}/g) || []).some(id => labels[id] && !byId.has(id));
function openBookmark(hash = location.hash) {
  const view = /view=(\w+)/.exec(hash);
  const cam = /cam=([-\d.,e]+)/.exec(hash);
  const v = cam && cam[1].split(',').map(Number);
  // A focus or state whose target is not in this build is dropped (groups and subsystems are checked once the colours are in).
  const asked = A.decode(hash, (kind, id) => kind === 'node' ? byId.has(id) : kind === 'assembly' ? groups.has(id) : true);
  if (v && v.length === 6 && v.every(Number.isFinite)) {
    frame('threequarter');
    camera.position.set(v[0], v[1], v[2]);
    controls.target.set(v[3], v[4], v[5]);
    const damping = controls.enableDamping;
    controls.enableDamping = false; controls.update(); controls.enableDamping = damping;
    cameraHash = `cam=${cam[1]}`;
    for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', 'false');
  } else {
    frame(view && VIEWS[view[1]] ? view[1] : 'threequarter');
  }
  return asked;
}
let poseAtStart = null;
const poseText = () => [camera.position, controls.target].flatMap(v => v.toArray()).map(x => x.toFixed(3)).join();
controls.addEventListener('start', () => { poseAtStart = flight ? '' : poseText(); flight = null; });
controls.addEventListener('end', () => { if (poseText() !== poseAtStart) bookmark(); });

// WOS: the canvas fills its workspace cell under the ship line, so sizes and picks come from the canvas, not the window.
function resize() {
  const r = canvas.getBoundingClientRect(), w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  reach();
  makeRoom();
  wake();
}

function nodeOf(object) {
  for (let o = object; o; o = o.parent) if (o.name.startsWith('WF_')) return o;
  return null;
}
function assemblyOf(object) {
  for (let o = object; o; o = o.parent) if (o.name.startsWith('Assembly_')) return o.name;
  return '';
}

// ---- picking -----------------------------------------------------------------------------------------------------------------------
// Picking policy: hidden meshes are never hit. With a focus, the nearest SOLID or HOLOGRAM hit wins over ghosts in front of it, so the
// faint context never steals the click from the visible subject; a ghost is picked only where the ray meets nothing but ghosts.
// In Hybrid a pick also focuses the target in the current scope; elsewhere it only selects. A click on empty space clears the selection.
const raycaster = new THREE.Raycaster();
const visibleChain = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
function pickHit(x, y) {
  const r = canvas.getBoundingClientRect();
  const ndc = new THREE.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1);
  raycaster.setFromCamera(ndc, camera);
  return hitAlong(raycaster.ray);
}
function hitAlong(ray) {
  if (!model) return null;
  raycaster.ray.copy(ray);
  const hits = raycaster.intersectObject(model, true).filter(h => h.object.isMesh && visibleChain(h.object));
  const recordOf = h => byId.get(nodeOf(h.object)?.name);
  const opened = cut || blade;
  const drawn = opened ? hits.filter(h => !opened.cutsAway(recordOf(h), h.point)) : hits;
  const hit = drawn.find(h => recordOf(h)?.res?.state !== 'GHOST') || drawn[0];
  return hit ? { record: recordOf(hit), distance: hit.distance, point: hit.point } : null;
}
function pickAt(x, y) { return pickHit(x, y)?.record ?? null; }
// With the Engine drawer open, an engine part wins when its proxy is no more than 25 cm behind the nearest drawn surface (the render mesh
// it stands for sits on it); anything clearly in front of it (the cluster frame, another engine) keeps the ordinary pick.
function pickPart(x, y) {
  if (!inspector?.active()) return null;
  const hit = pickHit(x, y);
  const part = inspector.pick(raycaster);
  return part && (!hit || part.distance <= hit.distance + 0.25) ? part : null;
}
function select(r, { move = true } = {}) {
  const before = selected;
  selected = r || null;
  if (!selected) {                                  // the highlight and outline go with the selection
    applyAppearance();
    turnAroundShip();
    if (before && move) wholeShip();
    return;
  }
  if (state.style === 'hybrid') {
    const t = scopeTarget();
    update(s => { s.focus = { kind: t.kind, id: t.id }; });
  } else {
    applyAppearance();
    if (!holo) ensureHolo({ quiet: true }).then(loaded => { if (loaded) { showPick(); wake(); } });
  }
  if (move) turnAround(boxOfTarget(scopeTarget()));
}
// A tool starts with nothing selected, so an earlier part's box does not cover what the tool shows.
function clearSelection() {
  if (!selected) return;
  if (state.style === 'hybrid') state.focus = null;
  select(null, { move: false });
}
function letGo() {
  if (menus.close({ refocus: true })) return;
  if (blade?.active()) openDrawer(null);
  else if (inspector?.hasPart()) { inspector.selectPart(inspector.state().engine, null); turnAroundShip(); }
  else if (selected) select(null);
  else if (state.focus?.kind === 'set') openDrawer(null);
  else if (state.focus) singleOut(null);
  else if (openDrawerPanel()) openDrawer(null);
  else if (size) leaveSize();
}
// What the visitor clicks on the ship takes the panel's place, and what was singled out before steps back when the click leaves it.
function chooseOnShip(record) {
  if (record && openDrawerPanel()) { viewBeforeTool = null; openDrawer(null); }
  if (record && state.style !== 'hybrid' && state.focus && !A.inFocus(state, record)) state.focus = null;
  select(record);
}
let down = null;
// A click is a press and release less than 6 px and 500 ms apart, timed by the events' own timestamps (when the input happened),
// so a slow frame between the two (software WebGL, a busy phone) does not turn a quick click into a long press.
canvas.addEventListener('pointerdown', e => { menus.close(); down = { x: e.clientX, y: e.clientY, t: e.timeStamp }; });
canvas.addEventListener('pointerup', e => {
  if (!down || !model) return;
  const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
  const quick = e.timeStamp - down.t < 500;
  down = null;
  if (moved > 6 || !quick || view.wasDoubleTap()) return;
  if (blade?.active()) { const hit = pickHit(e.clientX, e.clientY); blade.pick(hit?.record, hit?.point); return; }
  const part = pickPart(e.clientX, e.clientY);
  if (part) { inspector.selectPart(part.engine, part.name); turnAround(inspector.partBox(part.name)); return; }
  if (inspector?.active() && inspector.hasPart()) inspector.selectPart(inspector.state().engine, null);
  chooseOnShip(pickAt(e.clientX, e.clientY));
});

function chooseStyle(name) {
  closeCut();
  lightStyle(name);
  return painted().then(() => update(s => { s.style = name; }));
}
// The pressed button shows before the first frame of a new look, which can take a second on a slow machine.
const painted = () => document.hidden ? Promise.resolve() : new Promise(done => requestAnimationFrame(() => setTimeout(done, 0)));

// ---- page controls -----------------------------------------------------------------------------------------------------------------
// One drawer at a time, so a phone keeps the ship in view.
function openDrawer(which) {
  for (const [p, t] of DRAWERS) {
    const open = p === which && p.hidden;
    p.hidden = !open;
    t?.setAttribute('aria-expanded', String(open));
  }
  if (openDrawerPanel()) { menus.close(); hideSize(); }
  if (enginePanel.hidden) inspector?.close();
  if (fuelPanel.hidden) fuel?.close(); else fuel?.show(true);
  if (fixturePanel.hidden) fixture?.close();
  if (bladePanel.hidden) blade?.close();
  if (!openDrawerPanel()) returnView();
  syncRunning();
  syncControls({ refit: true });
  writeHash();
}
function closePanel() {
  if (openDrawerPanel()) openDrawer(null); else select(null);
}
async function openTool(open, target, direction) {
  clearSelection();
  if (cut) await setCut(false);
  if (state.focus && state.focus.kind !== 'set') await update(s => { s.focus = null; });
  await open();
  if (openDrawerPanel()) visit(target(), direction);
}
const enginesBox = () => boxOf(r => { const kind = labels[r.id]?.[1] || ''; return kind.startsWith('vtx_') && kind !== 'vtx_visual_effects'; });
const feedBox = () => boxOf(r => fuel?.feeds(r.id));
const openDriveTool = () => openTool(() => openDrawer(drivePanel), enginesBox, [-0.8, 0.3, 0.6]);
const openEngineTool = () => openTool(openEngine, enginesBox, [-0.55, 0.3, 0.8]);
const openFuelTool = () => openTool(openFuel, feedBox, [-0.35, 0.35, 0.9]);
panelToggle.addEventListener('click', () => panel.hidden ? openParts() : openDrawer(null));
for (const b of document.querySelectorAll('[data-close]')) b.addEventListener('click', closePanel);
appearanceToggle.addEventListener('click', () => openDrawer(appearancePanel));
driveToggle.addEventListener('click', openDriveTool);
engineToggle.addEventListener('click', openEngineTool);
fuelToggle.addEventListener('click', openFuelTool);
runningChip.addEventListener('click', () => { schedule = []; setDrive('OFF', Object.keys(driveState.engines)); });
sizeToggle.addEventListener('click', () => size ? leaveSize() : showSize('ship', { play: true }));
document.getElementById('size-close').addEventListener('click', leaveSize);
document.getElementById('size-play').addEventListener('click', () => showSize('ship', { play: true }));
for (const b of document.querySelectorAll('[data-size]')) b.addEventListener('click', () => showSize(b.dataset.size));
cutToggle.addEventListener('click', () => setCut(!cut));
document.getElementById('show-all').addEventListener('click', showAll);
document.getElementById('reset-appearance').addEventListener('click', resetAppearance);
document.getElementById('whole-ship').addEventListener('click', () => singleOut(null));
document.getElementById('mode-close').addEventListener('click', () => cut ? setCut(false) : chooseStyle('standard'));
document.getElementById('focus-frame').addEventListener('click', () => glide(frameSelection));
for (const b of document.querySelectorAll('[data-style]')) b.addEventListener('click', () => chooseStyle(b.dataset.style));
for (const b of document.querySelectorAll('[data-look]')) b.addEventListener('click', () => update(s => { s.focusLook = b.dataset.look; }));
for (const b of document.querySelectorAll('[data-ctx]')) b.addEventListener('click', () => update(s => { s.contextLook = b.dataset.ctx; }));
document.getElementById('ghost').addEventListener('input', e => {
  state.ghost = Math.min(A.GHOST_MAX, Number(e.target.value) / 100);
  updateGhosts();
  document.getElementById('ghost-value').textContent = `${e.target.value} %`;
  writeHash();
});
document.getElementById('outlines').addEventListener('change', e => { state.outlines = e.target.checked; updateGhosts(); writeHash(); });
for (const b of document.querySelectorAll('[data-view]')) {
  b.addEventListener('click', () => chooseView(b.dataset.view));
}
window.addEventListener('keydown', e => {
  if (e.target.closest('input, select') || e.ctrlKey || e.metaKey || e.altKey) return;
  const keys = { '1': 'side', '2': 'top', '3': 'threequarter', '4': 'front', '5': 'aft' };
  if (keys[e.key]) chooseView(keys[e.key]);
  const styles = { s: 'standard', h: 'subsystem', e: 'engine', x: 'hybrid' };
  const k = e.key.toLowerCase();
  if (styles[k]) chooseStyle(styles[k]);
  if (k === 'f') glide(frameSelection);
  if (k === 'd' && drive) openDriveTool();
  if (k === 'i' && buildInfo?.engine_file) openEngineTool();
  if (k === 'p' && buildInfo?.fuel_file) openFuelTool();
  if (k === 'z') size ? leaveSize() : showSize('ship', { play: true });
  if (k === 'c') setCut(!cut);
});
window.addEventListener('resize', () => { resize(); });

// ---- size comparison and cut-away (scale.js, cutaway.js: loaded when someone asks for them) -----------------------------------------------
function chooseView(name) {
  viewBeforeTool = null;
  hideSize();
  if (!selected) turnAroundShip();
  glide(() => frame(name));
}
const SIZE_STEPS = ['ship', 'airliner', 'person'];
const SIZE_HOLD_MS = 2600, SWAY = { period_ms: 36000, angle: THREE.MathUtils.degToRad(14) };
async function showSize(view, { play = false } = {}) {
  const shipFacts = () => fetch('../wos.json').then(r => r.json()).then(ship => ship.items).catch(() => ({}));
  scaleModel ??= Promise.all([import('./scale.js'), shipFacts()]).then(([m, facts]) =>
    m.createScale({ scene, shipBox: boxOf(r => labels[r.id]?.[1] !== 'vtx_visual_effects'), body: facts.length, crew: facts.crew_rated, holder: captionHolder }));
  const comparison = await scaleModel;
  if (openDrawerPanel()) openDrawer(null);
  menus.close();
  clearSelection();
  if (cut) await setCut(false);
  viewBeforeTool = null;
  const entering = !size;
  const next = play && !reducedMotion.matches ? SIZE_STEPS[SIZE_STEPS.indexOf(view) + 1] ?? null : null;
  size = { view, comparison, next, arrivedAt: null, swayed: 0, sways: !reducedMotion.matches };
  comparison.show(view);
  sizeBox.hidden = false;
  sizeToggle.setAttribute('aria-pressed', 'true');
  document.getElementById('size-note').textContent = comparison.notes[view];
  document.getElementById('size-play').hidden = !!next || reducedMotion.matches;
  for (const b of document.querySelectorAll('[data-size]')) b.setAttribute('aria-pressed', String(b.dataset.size === view));
  syncControls();
  const { box: subject, direction } = comparison.shots[view];
  glide(() => { fitBox(subject, direction, WORLD_UP); bookmark(); }, entering ? GLIDE_MS : SIZE_GLIDE_MS);
}
// Once a step has arrived, the view swings slowly round its subject, so that the ship turns behind it; a tour then moves on to the next step.
function tickSize(now) {
  if (!size || flight || !size.sways && !size.next) return false;
  size.arrivedAt ??= now;
  const since = now - size.arrivedAt;
  if (size.next && since > SIZE_HOLD_MS) { showSize(size.next, { play: true }); size.next = null; return true; }
  if (since > SWAY.period_ms) { size.sways = false; return false; }
  const swing = SWAY.angle * (1 - Math.cos(2 * Math.PI * since / SWAY.period_ms)) / 2;
  camera.position.sub(controls.target).applyAxisAngle(WORLD_UP, swing - size.swayed).add(controls.target);
  size.swayed = swing;
  return true;
}
function holdSize() {
  if (!size) return;
  size.sways = false;
  size.next = null;
  document.getElementById('size-play').hidden = reducedMotion.matches;
}
for (const type of ['pointerdown', 'wheel']) canvas.addEventListener(type, holdSize, { capture: true, passive: true });
canvas.addEventListener('keydown', holdSize);
function hideSize() {
  if (!size) return;
  size.comparison.show(null);
  size = null;
  sizeBox.hidden = true;
  sizeToggle.setAttribute('aria-pressed', 'false');
  makeRoom({ refit: false });
  syncControls();
  writeHash();
}
// The cut-away is one of the looks: it shows the ship's own materials, and any other look closes it.
async function setCut(on, { move = true } = {}) {
  if (on === !!cut) return;
  if (!on) {
    closeCut();
    applyAppearance();
    if (!openDrawerPanel()) returnView();
    return;
  }
  await lookInside();
  cutModel ??= import('./cutaway.js').then(m => m.createCutaway({ renderer, scene, loader: gltfLoader, records, labels, holder: captionHolder, visit, changed: wake }));
  const opened = await cutModel;
  if (openDrawerPanel()) openDrawer(null);
  hideSize();
  menus.close();
  cut = opened;
  cut.show(true);
  await update(s => { s.style = 'standard'; s.focus = null; });
  if (move) visit(cut.box, cut.direction);
}
function closeCut() {
  cut?.show(false);
  cut = null;
}
function leaveSize() {
  hideSize();
  glide(() => frame('threequarter'));
}
if (window.ResizeObserver) new ResizeObserver(() => resize()).observe(canvas);


// ---- Drive states (owner brief 2026-11-14; per-engine control, Vertex Engine 1.1) ------------------------------------------------
// One shared effect definition (build.drive_file: each named state's opacity and plume length per effect object, and the GLB nodes that carry
// it); every engine holds its own state. The chosen engines take the state buttons; Sequential start runs one fixed timeline (deterministic:
// the same steps at the same offsets every time); Shut down sends the chosen engines to Shutdown. Fields stay invisible. Hot hardware follows
// a first-order display temperature toward its state's level (heats with TAU_HEAT, cools with TAU_COOL) and shifts from a dull red to its
// display colour as it warms; every other layer follows its state at once. The drive clock advances with the frames, or by driveTick in checks.
let drive = null;
const ENGINES = ['N1', 'N2', 'N3', 'N4'];
const driveState = { engines: Object.fromEntries(ENGINES.map(e => [e, 'OFF'])), chosen: new Set(ENGINES) };
const TAU_HEAT = 4, TAU_COOL = 12;                   // s, PROTOTYPE display time constants (not a thermal simulation)
const SEQUENCE = { stagger: 3, steps: [['PRE_IGNITION', 0], ['IGNITION_PULSE', 2], ['SUSTAINED', 3]] };   // s after each engine's slot
const COLD = [0.55, 0.06, 0.02];                     // the dull red of barely glowing hardware
let driveClock = 0, schedule = [];                   // [{t, engine, state}], sorted
const hotLevel = new Map();                          // effect object -> its display temperature level, 0..1
const hot = o => o.includes('FX_HOT_');
async function loadDrive(build) {
  drive = build?.drive_file ? await fetch(build.drive_file).then(r => r.ok ? r.json() : null).catch(() => null) : null;
  if (!drive) return;
  const peak = { FX_PLASMA_SHELL: 0.35, FX_DRIVER_BEAMS: 0.6 };    // additive: soft volumes stay below a solid white
  for (const [obj, nodes] of Object.entries(drive.nodes)) {
    const fx = obj.replace(/^N\d+_/, '');
    for (const id of nodes) {
      const r = byId.get(id); if (!r) continue;
      if (r.node) r.node.userData.baseScale ??= r.node.scale.x;
      for (const m of r.meshes) {          // each engine's effect gets its own unlit, additive material in the First Ignition palette
        const c = drive.colors?.[fx] || [1, 1, 1];
        if (fx === 'FX_PLUME') {
          m.material = m.userData.material = volumePlume(m, c);
          m.material.userData.base = { opacity: 1, emissive: 1, color: c };
          continue;
        }
        m.material = new THREE.MeshBasicMaterial({ color: new THREE.Color(...c), transparent: true, opacity: 0, depthWrite: false,
                                                   blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false });
        m.material.userData.base = { opacity: peak[fx] ?? 0.9, emissive: 1, color: c };
        m.userData.material = m.material;
      }
    }
  }
  for (const e of Object.keys(drive.engines)) if (!(e in driveState.engines)) driveState.engines[e] = 'OFF';
  const asked = /(?:^|[#&])drive=([\w.,]+)/.exec(location.hash);
  if (asked) {                                       // drive=SUSTAINED (every engine) or drive=N1.SUSTAINED,N2.OFF,...
    for (const item of asked[1].split(',')) {
      const [e, s] = item.includes('.') ? item.split('.') : [null, item];
      if (!drive.states[s]) continue;
      for (const n of e ? [e] : Object.keys(drive.engines)) if (n in drive.engines) driveState.engines[n] = s;
    }
  }
  const row = drivePanel.querySelector('.drive-states');
  for (const name of Object.keys(drive.states)) {
    const b = document.createElement('button'); b.textContent = ENGINE_WORDS[name] || name; b.dataset.drive = name;
    b.title = `${drive.states[name].description} (the chosen engines)`; b.addEventListener('click', () => setDrive(name)); row.append(b);
  }
  const eng = drivePanel.querySelector('.drive-engines');
  for (const e of Object.keys(drive.engines)) {
    const b = document.createElement('button'); b.dataset.engine = e; b.title = `Choose engine ${e} for the state buttons`;
    b.addEventListener('click', () => { driveState.chosen.has(e) ? driveState.chosen.delete(e) : driveState.chosen.add(e); syncDrive(); });
    eng.append(b);
  }
  for (const b of drivePanel.querySelectorAll('[data-sequence]')) b.addEventListener('click', () => sequence(b.dataset.sequence));
  settleDrive();
  driveToggle.hidden = false;
}
// A command: the chosen engines (or `engines`) take `name` now; a running sequence step for them is dropped.
function setDrive(name, engines = [...driveState.chosen]) {
  if (!drive?.states[name]) return;
  schedule = schedule.filter(s => !engines.includes(s.engine));
  for (const e of engines) driveState.engines[e] = name;
  applyDrive();
}
function sequence(kind) {
  if (!drive) return;
  const all = Object.keys(drive.engines);
  if (kind === 'cluster') { driveState.chosen = new Set(all); setDrive('SUSTAINED', all); return; }
  if (kind === 'shutdown') { setDrive('SHUTDOWN'); return; }
  schedule = [];
  for (const e of all) driveState.engines[e] = 'OFF';
  all.forEach((e, k) => { for (const [st, dt] of SEQUENCE.steps) schedule.push({ t: driveClock + k * SEQUENCE.stagger + dt, engine: e, state: st }); });
  schedule.sort((a, b) => a.t - b.t || a.engine.localeCompare(b.engine));
  driveTick(0);                                      // the steps due now (N1's pre-ignition) apply at once
  applyDrive();
}
function driveHash() {
  if (!drive) return '';
  const v = Object.values(driveState.engines);
  if (v.every(s => s === 'OFF')) return '';
  return v.every(s => s === v[0]) ? `drive=${v[0]}` : `drive=${Object.entries(driveState.engines).map(([e, s]) => `${e}.${s}`).join(',')}`;
}
// Every hot layer straight at its state's level (a bookmark opens settled, without a warm-up).
function settleDrive() {
  for (const [engine, objects] of Object.entries(drive.engines)) {
    const st = drive.states[driveState.engines[engine]];
    for (const o of objects) if (hot(o)) hotLevel.set(o, st.opacity[o] ?? 0);
  }
  applyDrive();
}
// Advance the drive clock by dt seconds: due sequence steps, then the display temperatures. Returns true while anything still changes.
function driveTick(dt) {
  if (!drive) return false;
  driveClock += dt;
  let stepped = false;
  while (schedule.length && schedule[0].t <= driveClock + 1e-9) {
    const s = schedule.shift(); driveState.engines[s.engine] = s.state; stepped = true;
  }
  let moving = false, crossed = false;
  for (const [engine, objects] of Object.entries(drive.engines)) {
    const st = drive.states[driveState.engines[engine]];
    for (const o of objects) {
      if (!hot(o)) continue;
      const target = st.opacity[o] ?? 0, h = hotLevel.get(o) ?? 0;
      if (Math.abs(target - h) < 1e-3) { if (h !== target) { hotLevel.set(o, target); crossed ||= (h > 0) !== (target > 0); } continue; }
      const next = target + (h - target) * Math.exp(-dt / (target > h ? TAU_HEAT : TAU_COOL));
      crossed ||= (h > 1e-3) !== (next > 1e-3);
      hotLevel.set(o, next); moving = true;
    }
  }
  if (stepped || crossed) applyDrive(); else if (moving) paintDrive();
  return moving || stepped || schedule.length > 0;
}
// The effect materials for the current states and display temperatures (opacity, plume length, hot colour); no appearance pass.
function paintDrive() {
  let visibility = false;
  for (const [engine, objects] of Object.entries(drive.engines)) {
    const st = drive.states[driveState.engines[engine]];
    for (const o of objects) {
      const a = hot(o) ? (hotLevel.get(o) ?? 0) : (st.opacity[o] ?? 0);
      for (const id of drive.nodes[o] || []) {
        const r = byId.get(id); if (!r) continue;
        if (r.node && st.scale_x[o] !== undefined) {
          r.node.scale.x = r.node.userData.baseScale * Math.max(st.scale_x[o], 1e-3);
          r.node.updateWorldMatrix(true, true);
        }
        for (const m of r.meshes) {
          const vis = a > 1e-3;
          if (m.userData.visible !== vis) { m.userData.visible = vis; visibility = true; }
          // the FX material (userData.material); a style may show another material on the mesh meanwhile
          for (const mat of [].concat(m.userData.material)) {
            if (!mat?.userData.base) continue;
            mat.opacity = mat.userData.base.opacity * a;
            if (mat.uniforms?.level) mat.uniforms.level.value = a;
            if (hot(o)) { const c = mat.userData.base.color; mat.color.setRGB(...COLD.map((v, i) => v + (c[i] - v) * Math.min(1, a))); }
          }
        }
      }
    }
  }
  return visibility;
}
function syncDrive() {
  for (const b of drivePanel.querySelectorAll('[data-drive]')) {
    const chosen = [...driveState.chosen].map(e => driveState.engines[e]);
    b.setAttribute('aria-pressed', String(chosen.length > 0 && chosen.every(s => s === b.dataset.drive)));
  }
  const anyChosen = driveState.chosen.size > 0;
  drivePanel.querySelector('.drive-states').hidden = !anyChosen;
  drivePanel.querySelector('.drive-none').hidden = anyChosen;
  drivePanel.querySelector('[data-sequence="cluster"]').hidden = Object.values(driveState.engines).every(state => state === 'SUSTAINED');
  for (const b of drivePanel.querySelectorAll('[data-engine]')) {
    const e = b.dataset.engine;
    b.setAttribute('aria-pressed', String(driveState.chosen.has(e)));
    b.innerHTML = '';
    const st = document.createElement('span'); st.className = 'st'; st.textContent = ENGINE_WORDS[driveState.engines[e]] || driveState.engines[e];
    b.append(e, st);
  }
  const next = schedule[0];
  drivePanel.querySelector('.drive-readout').textContent = next
    ? `Starting one by one: ${next.engine} to ${ENGINE_WORDS[next.state]} in ${Math.max(0, next.t - driveClock).toFixed(1)} s`
    : Object.entries(driveState.engines).map(([e, s]) => `${e} ${ENGINE_WORDS[s] || s}`).join(' · ');
}
const running = () => schedule.length > 0 || Object.values(driveState.engines).some(s => ['PRE_IGNITION', 'IGNITION_PULSE', 'SUSTAINED'].includes(s));
function syncRunning() { runningChip.hidden = !drivePanel.hidden || !running(); }
function applyDrive() {
  if (!drive) return;
  syncRunning();
  paintDrive();
  syncDrive();
  fuel?.follow(leadingState(driveState.engines));
  update(() => {});
}

// ---- Vertex Engine 1.1 part inspection (inspect.js) ----------------------------------------------------------------------------------
// inspect.js and the part records load only when someone opens the Engine drawer (or a link names a part): not part of the first view.
let inspector = null, inspectorLoading = null;
function ensureInspector() {
  if (!buildInfo?.engine_file) return Promise.resolve(null);
  inspectorLoading ??= import('./inspect.js').then(m => makeInspector(m.createInspector)).catch(err => { console.error(err); return null; });
  return inspectorLoading;
}
async function openEngine() {
  if (!(await ensureInspector())) return;
  if (enginePanel.hidden) openDrawer(enginePanel);
  else { openDrawer(enginePanel); writeHash(); return; }
  if (!(await inspector.load(buildInfo))) {
    enginePanel.querySelector('.inspect-body').textContent = 'The engine part records could not be loaded.';
  }
  writeHash();
}
function makeInspector(createInspector) {
  inspector = createInspector({
    scene, byId, records, labels, panel: enginePanel, camera, controls, fitBox, glide,
    changed: writeHash, bookmark,
    isHidden: r => r.res?.state === 'HIDDEN' || !r.meshes.some(m => visibleChain(m)),
    isGhost: r => r.res?.state === 'GHOST',
    focusNode: id => update(s => { s.focus = id ? { kind: 'node', id } : null; }).then(() => inspector.render()),
    focusedNode: () => state.focus?.kind === 'node' ? state.focus.id : null,
    clearPick: () => { if (selected) { selected = null; applyAppearance(); } },
    openDrawer: () => { if (enginePanel.hidden) openDrawer(enginePanel); },
  });
  return inspector;
}

// ---- Fuel & Propellant System (fuel.js, owner brief 2026-11-18) ----------------------------------------------------------------------
// fuel.js and its data load only when someone opens the Fuel drawer (or a link names a fuel state).
let fuel = null, fuelLoading = null;
function ensureFuel() {
  if (!buildInfo?.fuel_file) return Promise.resolve(null);
  fuelLoading ??= import('./fuel.js').then(m => {
    fuel = m.createFuel({ THREE, scene, byId, records, panel: fuelPanel, update, changed: writeHash,
                          engines: () => leadingState(driveState.engines),
                          pick: id => { const r = byId.get(id); if (r) select(r, { move: false }); },
                          drive: name => { if (drive?.states[name]) { driveState.chosen = new Set(Object.keys(drive.engines)); setDrive(name, Object.keys(drive.engines)); } },
                          frameIds: ids => {
                            const b = new THREE.Box3();
                            for (const r of records) if (ids.has(r.id)) for (const mesh of r.meshes) b.expandByObject(mesh);
                            if (!b.isEmpty()) glide(() => { fitBox(b, viewDirection(), camera.up.clone(), orbitAxis); bookmark(); });
                          } });
    return fuel;
  }).catch(err => { console.error(err); return null; });
  return fuelLoading;
}
async function openFuel() {
  if (!(await ensureFuel())) return;
  openDrawer(fuelPanel);
  if (!(await fuel.load(buildInfo))) fuelPanel.querySelector('.fuel-body').textContent = 'The fuel system data could not be loaded.';
  writeHash();
}

// ---- one shield fixture in service (fixture.js, #246) ----------------------------------------------------------------------------------
// Loaded only when a link names a fixture or a visitor asks for the history of a picked one.
const FIXTURE_KIND = 'brow_panel_fixture';
let fixture = null, fixtureLoading = null;
function ensureFixture() {
  fixtureLoading ??= import('./fixture.js').then(m => {
    fixture = m.createFixture({ scene, records, labels, panel: fixturePanel, holder: captionHolder, visit, wake, changed: () => { makeRoom(); writeHash(); },
                                showOnly: subject => update(s => { s.focus = subject && { kind: 'set', id: subject.name, ids: subject.ids }; }) });
    return fixture;
  }).catch(err => { console.error(err); fixtureLoading = null; return null; });
  return fixtureLoading;
}
async function openFixture(which) {
  if (!(await ensureFixture())) return;
  if (cut) await setCut(false);
  hideSize();
  selected = null;
  applyAppearance();
  if (fixturePanel.hidden) openDrawer(fixturePanel);
  await (typeof which === 'string' ? fixture.openFrom(which) : fixture.open(which));
}
document.getElementById('fixture-close').addEventListener('click', () => { if (!fixturePanel.hidden) openDrawer(null); writeHash(); });

// ---- one radiator blade as a working part (blade.js, #247) -----------------------------------------------------------------------------
const BLADE_PART = /^(Blade_|Arch_H6a_|Arch_H6A_|Arch_Hot_Fin_|RAD\.FRAME|Coolant_(Trunk|Return|Feed))/;
let blade = null, bladeLoading = null;
function ensureBlade() {
  bladeLoading ??= import('./blade.js').then(async m => {
    if (!(await ensureHolo())) throw new Error('no system colours');
    const made = m.createBlade({ renderer, scene, records, labels, panel: bladePanel, holder: captionHolder, visit, wake, reducedMotion, changed: () => { makeRoom(); writeHash(); },
      setFocus: subject => update(s => { s.focus = subject && { kind: 'set', id: subject.name, ids: subject.ids }; s.contextLook = subject?.alone ? 'hidden' : 'ghost'; }) });
    await made.load(buildInfo.blade_file);
    return blade = made;
  }).catch(err => { console.error(err); bladeLoading = null; return null; });
  return bladeLoading;
}
async function openBlade(which = {}) {
  if (!buildInfo?.blade_file || !(await ensureBlade())) return;
  if (cut) await setCut(false);
  hideSize();
  clearSelection();
  if (bladePanel.hidden) openDrawer(bladePanel);
  await (typeof which === 'string' ? blade.openFrom(which) : which.meshes ? blade.openPart(which) : blade.open(which));
}
bladeToggle.addEventListener('click', () => bladePanel.hidden ? openBlade() : openDrawer(null));
document.getElementById('blade-close').addEventListener('click', () => { if (!bladePanel.hidden) openDrawer(null); writeHash(); });

// Only the drive's effects move: every other transform is computed once instead of every frame, and those parts can share draws.
function keepStill() {
  const moves = new Set();
  for (const ids of Object.values(drive?.nodes || {})) for (const id of ids) byId.get(id)?.node?.traverse(o => moves.add(o));
  model.updateMatrixWorld(true);
  model.traverse(o => { o.matrixAutoUpdate = moves.has(o); if (moves.has(o) && o.isMesh) moving.add(o); });
  drawTheseTogether(records);
}
function drawTheseTogether(parts) {
  const tightSpheres = new Map();   // the loader's own spheres enclose the box, so a disc's sphere reaches far past its rim
  const tightSphere = geometry => {
    if (!tightSpheres.has(geometry)) { geometry.computeBoundingSphere(); tightSpheres.set(geometry, geometry.boundingSphere); }
    return tightSpheres.get(geometry);
  };
  for (const r of parts) for (const mesh of r.meshes) {
    mesh.geometry.boundingBox ?? mesh.geometry.computeBoundingBox();
    const part = { box: mesh.geometry.boundingBox.clone().applyMatrix4(mesh.matrixWorld), sphere: tightSphere(mesh.geometry).clone().applyMatrix4(mesh.matrixWorld) };
    partBounds.push(part);
    if (!moving.has(mesh)) stillParts.push(part);
  }
  batches.push(createBatches({ scene, meshes: parts.flatMap(r => r.meshes), moves: mesh => moving.has(mesh) }));
}

// The meshes under `root` as records, dressed as the ship is; the records made here come back.
function takeRecords(root) {
  const made = [];
  root.traverse(o => {
    if (o.name.startsWith('Assembly_') && !groups.has(o.name)) groups.set(o.name, o);
    if (!o.isMesh) return;
    for (const m of [].concat(o.material)) m.side = THREE.DoubleSide;   // the export turns back-face culling off
    o.userData.material = o.material;
    o.userData.visible = o.visible;
    const node = nodeOf(o);
    const id = node ? node.name : o.name;
    if (!byId.has(id)) {
      const r = { node, id, assembly: assemblyOf(o), group: '', sid: 'CTX', meshes: [], res: null };
      byId.set(id, r);
      records.push(r);
      made.push(r);
    }
    byId.get(id).meshes.push(o);
  });
  return made;
}

// The insides of the ring bays (bay-insides.js): fetched when the camera comes near a ring, and for every look that sees through the hull.
let insides = createInsides({ insides: null }), skinPattern = null;
const loadModel = async (file, onProgress) => {
  const draco = new DRACOLoader().setDecoderPath('vendor/three/draco/');
  try { return await new GLTFLoader().setDRACOLoader(draco).loadAsync(file, onProgress); } finally { draco.dispose(); }
};
async function lookInside() {
  if (insides.here()) return;
  status.hidden = false;
  status.textContent = 'Loading the rooms of the rings…';
  await insides.ask();
  status.hidden = true;
}
function takeInsides(gltf) {
  const made = takeRecords(gltf.scene);
  patchSkins(gltf.scene, skinPattern);
  dressCards(gltf.scene, THREE);
  moveIn(gltf.scene, model);
  model.updateMatrixWorld(true);
  for (const r of made) for (const mesh of r.meshes) mesh.matrixAutoUpdate = false;
  if (holo) classify(made);
  drawTheseTogether(made);
  buildPanel();
  applyAppearance();
  wake();
}

let buildInfo = null;
async function load() {
  const openedHash = location.hash;     // the bookmark as opened (the first appearance pass rewrites the hash)
  const build = buildInfo = await fetch('build.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null);
  if (build?.hero) applyHeroLook(THREE, renderer, scene, build.hero);
  const packed = await fetch(build?.nodes_file || 'model/nodes.json').then(r => r.ok ? r.json() : {}).catch(() => ({}));
  // nodes.json keeps kinds and statuses as indices into one table (web_export.py): expand to node -> [component, kind, canon, geometry].
  const nodes = packed.table ? Object.fromEntries(Object.entries(packed.nodes).map(([k, [c, ...i]]) => [k, [c, ...i.map(j => packed.table[j])]])) : packed;
  labels = nodes;
  gltfLoader = new GLTFLoader();
  // Pages serves the GLB gzip-compressed: e.total is the compressed size, e.loaded counts unpacked bytes.
  const total = build?.glb?.bytes;
  const gltf = await loadModel(build?.glb_file || 'model/wayfarer.glb', e => {
    const downloadMb = ((e.lengthComputable && e.total) || total || e.loaded) / 1e6;
    status.textContent = total && e.loaded >= total ? 'Building the ship from its parts…'
      : `Loading the ship, about ${Math.round(downloadMb)} MB${total ? `… ${Math.round(100 * e.loaded / total)} %` : '…'}`;
  });
  model = gltf.scene;
  takeRecords(model);
  // The fractal shielding on the Brow's ram faces (shield.js); a missing pattern file leaves the exported finishes.
  const glsl = build?.shield_file ? await fetch(build.shield_file).then(r => r.ok ? r.text() : null).catch(() => null) : null;
  stats.shield_materials = patchShield(model, build?.shield, glsl);
  skinPattern = await loadSkin(THREE, build?.skin);
  stats.skin_materials = patchSkins(model, skinPattern);
  dressCards(model, THREE);
  scene.add(model);
  box = new THREE.Box3().setFromObject(model);
  radius = box.getSize(new THREE.Vector3()).length() / 2;
  buildPanel();
  await loadDrive(build);
  keepStill();
  insides = createInsides({ insides: build?.insides, fetchModel: loadModel, take: takeInsides });
  engineToggle.hidden = !build?.engine_file;
  fuelToggle.hidden = !build?.fuel_file;
  bladeToggle.hidden = !build?.blade_file;
  if (namesAnInside(openedHash)) await insides.ask();
  const asked = openBookmark(openedHash);
  status.hidden = true;
  document.getElementById('still').remove();
  await update(s => Object.assign(s, asked));
  applyDrive();
  if (/(?:^|[#&])cut=1/.test(openedHash)) await setCut(true, { move: !/(?:^|[#&])cam=/.test(openedHash) });
  const sized = /(?:^|[#&])size=(ship|airliner|person)/.exec(openedHash);
  if (sized) await showSize(sized[1]);
  if (/(?:^|[#&])(?:eng|part)=/.test(openedHash) && await ensureInspector()) await inspector.openFrom(openedHash, build);
  if (/(?:^|[#&])fuel=/.test(openedHash) && await ensureFuel() && await fuel.openFrom(openedHash, build)) openDrawer(fuelPanel);
  if (/(?:^|[#&])fixture=/.test(openedHash)) await openFixture(openedHash);
  if (/(?:^|[#&])blade=/.test(openedHash)) await openBlade(openedHash);
  if (isInCatalogue(state.focus) && !openDrawerPanel()) openDrawer(panel);
  stats.ready_ms = Math.round(performance.now());
  window.wayfarer = { model, groups, camera, controls, frame, showSize, setCut, build, box, renderer, stats, records, byId, state,   // for inspection and the checks
                      style: () => appliedStyle, select: node => select(node ? byId.get(node.name || node) : null, { move: false }), update, pickAt,
                      setStyle: chooseStyle, lookInside, insidesAreHere: () => insides.here(), resetAppearance, showAll, frameSelection,
                      setScope: k => { scope = k; showPick(); }, holo: () => holo, selected: () => selected,
                      recordOf: o => byId.get(nodeOf(o)?.name), srgb, THREE, setDrive, sequence, driveTick, settleDrive, pickPart,
                      drive: () => ({ engines: { ...driveState.engines }, chosen: [...driveState.chosen], schedule: schedule.length,
                                      hot: Object.fromEntries(hotLevel), clock: driveClock }),
                      chooseEngines: list => { driveState.chosen = new Set(list); syncDrive(); },
                      inspect: () => inspector, openEngine, openFuel, fuel: () => fuel, openFixture, fixture: () => fixture, openBlade, blade: () => blade, moving: () => !!flight || !slide.equals(slideTo), shipInView, draw, depth: () => depth, wake, budget: RENDER_BUDGET };
  // Any call into the page from outside (the checks, the console) is a change: draw now, and again when an asynchronous call settles.
  for (const [k, f] of Object.entries(window.wayfarer)) {
    if (typeof f !== 'function' || k === 'wake' || k === 'draw' || k === 'moving') continue;
    window.wayfarer[k] = (...a) => { wake(); const r = f(...a); if (r && typeof r.then === 'function') r.then(() => wake(), () => wake()); return r; };
  }
  wake();
}

// Diagnostics (always measured, shown with ?diag): frame time over the last 120 frames, draw calls, GPU objects and transfer sizes.
const stats = { ready_ms: null, frame_ms: [], calls: 0, triangles: 0, renders: 0, skipped: 0 };   // frames drawn and skipped (RENDER_BUDGET)
const diag = document.getElementById('diag');
if (new URLSearchParams(location.search).has('diag')) diag.hidden = false;
let last = performance.now(), shown = 0;
function measure(paused) {
  const now = performance.now();
  if (!paused) stats.frame_ms.push(now - last);         // a pause between draws (RENDER_BUDGET) is not a frame time
  last = now;
  if (stats.frame_ms.length > 120) stats.frame_ms.shift();
  stats.calls = renderer.info.render.calls; stats.triangles = renderer.info.render.triangles;
  if (diag.hidden || now - shown < 500) return;
  shown = now;
  const f = [...stats.frame_ms].sort((a, b) => a - b);
  const mean = f.reduce((a, b) => a + b, 0) / f.length;
  const transfer = performance.getEntriesByType('resource').reduce((a, e) => a + (e.transferSize || 0), 0)
    + (performance.getEntriesByType('navigation')[0]?.transferSize || 0);
  const heap = performance.memory ? `${(performance.memory.usedJSHeapSize / 1e6).toFixed(0)} MB JS heap\n` : '';
  diag.textContent = `${(1000 / mean).toFixed(0)} fps · ${mean.toFixed(1)} ms mean · ${f[Math.floor(f.length * 0.95)].toFixed(1)} ms p95\n`
    + `${stats.calls} draw calls · ${(stats.triangles / 1e6).toFixed(2)} M tris · ${depth?.state().fitted ? 'fitted' : 'logarithmic'} depth\n`
    + `${renderer.info.memory.geometries} geometries · ${renderer.info.memory.textures} textures · ${renderer.info.programs.length} programs\n`
    + heap + `${(transfer / 1e6).toFixed(1)} MB transferred · ready ${stats.ready_ms ?? '–'} ms`;
}

// Leaving releases the GPU context at once instead of waiting for garbage collection; a page restored from the back-forward cache reloads.
window.addEventListener('pagehide', () => { renderer.setAnimationLoop(null); for (const own of batches) own.dispose(); wire?.dispose(); renderer.dispose(); renderer.forceContextLoss(); });
window.addEventListener('pageshow', e => { if (e.persisted) location.reload(); });

resize();
let lastFrame = performance.now(), readoutAt = 0;
let drawnAt = -Infinity, paused = false;
renderer.setAnimationLoop(() => {
  const now = performance.now(), dt = Math.min(0.25, (now - lastFrame) / 1000); lastFrame = now;
  if (drive && !window.wayfarer?.frozenDrive && driveTick(dt)) { wake(); if (now - readoutAt > 200) { readoutAt = now; syncDrive(); } }
  if (fuel && !window.wayfarer?.frozenFuel && fuel.tick(dt)) wake();
  if (blade?.tick(dt)) wake();
  if (flyOn(now)) wake();
  if (tickSize(now)) wake();
  if (slideOn(dt)) wake();
  if (controls.update()) wake();
  insides.near(camera.position);
  (size?.comparison || cut)?.captions.place(camera, canvas.clientWidth, canvas.clientHeight);
  fixture?.place(camera, canvas.clientWidth, canvas.clientHeight);
  blade?.place(camera, canvas.clientWidth, canvas.clientHeight);
  if (!continuous && now >= activeUntil && now - drawnAt < RENDER_BUDGET.idle_ms) { paused = true; stats.skipped++; return; }   // still: nothing to draw
  if (model) backToShip.hidden = shipInView();
  stats.renders++;
  draw(); measure(paused); paused = false;
  drawnAt = performance.now();                     // the idle pause counts from the end of a draw (a software frame can take a second)
});
load().catch(err => {
  console.error(err);
  status.textContent = `The model could not be loaded: ${err.message || err}`;
  status.classList.add('error');
});
