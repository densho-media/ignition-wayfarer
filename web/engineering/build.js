// Engineering · How Wayfarer is built (tools/story.py writes engineering/build/ and its sequence.json from the assembly-sequence study).
// The Explore Ship model (../../viewer/build.json names the GLB, its nodes file and its hologram file) shown step by step: parts of
// earlier steps in their own materials, the selected step's parts highlighted, later steps a ghost or hidden.
// Each part's step comes from the study's selectors, with the rules of lab/studies/assembly-sequence/sequence.py classify(): the first
// step (file order) whose `select` matches wins, else the first whose `fallback` does. Presentation only: it computes no spacecraft facts.
// WF-8 (#92): each step names where its hardware comes from (local yard production, imported modules, mixed), and one part (seq.trace)
// can be followed from lunar freight through Luna Harbor and Luna Yard to its installation and its inspection in service, on the
// same exported geometry (no yard or freighter is modelled; canon gives no positions for them).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const VIEWER = '../../viewer/';
const DATA = 'sequence.json';        // written by tools/story.py next to the page (engineering/build/), not beside this script
const $ = id => document.getElementById(id);
const stage = $('stage'), canvas = $('build-view'), gate = $('gate'), cstatus = $('cstatus');
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtT = t => t >= 10 ? `${Math.round(t).toLocaleString('en')} t` : `${t.toFixed(1)} t`;

let seq = null, cur = 0, loaded = false;
let tracing = -1;                                    // the followed part's stage (seq.trace.stage index), -1 for the overview
const counts = {};                                   // step id -> parts in the model (after loading)

// ---- the sequence without 3D: captions, the step list, the mass bar ----------------------------------------------------------------
const glob = p => new RegExp('^' + p.replace(/[.+^${}()|\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.').replace(/\[!/g, '[^') + '$');
function rules(field) {
  const out = [];
  seq.steps.forEach((st, i) => { for (const s of st[field] || []) { const k = s.indexOf(':'); out.push([i, s.slice(0, k), glob(s.slice(k + 1))]); } });
  return out;
}
let SELECT = [], FALLBACK = [];
function classify(item) {
  for (const list of [SELECT, FALLBACK]) for (const [i, f, re] of list) if (re.test(String(item[f] ?? ''))) return i;
  return -1;
}

function caption() {
  const st = seq.steps[cur], ph = seq.phases.find(p => p.id === st.phase), m = st.mass;
  const after = st.after.map(a => { const s = seq.steps.find(x => x.id === a); return `<a href="#${a}">${s.n} ${esc(s.title)}</a>`; }).join(', ');
  const list = (xs, cls = 'plain') => xs.length ? `<ul class="${cls}">${xs.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
  const parts = m.parts.length ? `<details><summary>${m.parts.length === 1 ? 'The part' : `The ${m.parts.length} parts`} behind this mass</summary><ul class="plain mass">${m.parts.map(([n, t]) => `<li><code>${esc(n)}</code> ${fmtT(t)}</li>`).join('')}</ul></details>` : '';
  const n = counts[st.id];
  $('caption').innerHTML = `<p class="eyebrow">Step ${st.n} of ${seq.steps.length} · phase ${ph.id.slice(1)} ${esc(ph.name)}</p>
    <h3>${esc(st.title)}</h3>
    <p>${esc(st.why)}</p>
    <dl><dt>Rests on</dt><dd>${esc(st.rests_on)}</dd>
      ${after ? `<dt>After</dt><dd>${after}</dd>` : ''}
      ${st.supply ? `<dt>Origin</dt><dd><span class="og og-${esc(st.supply[0])}">${esc(st.supply[0])}</span> ${esc(st.supply[1])}</dd>` : ''}
      ${st.detail.length ? `<dt>Sub-steps</dt><dd>${list(st.detail, 'detail')}</dd>` : ''}
      ${st.open.length ? `<dt>Open</dt><dd>${list(st.open)}</dd>` : ''}
      <dt>Mass</dt><dd>${m.added_t >= 0.05 ? `+${fmtT(m.added_t)} booked here, ` : 'none booked here, '}${fmtT(m.cumulative_t)} in place${parts}</dd>
      ${n != null ? `<dt>Parts</dt><dd>${n ? `${n.toLocaleString('en')} model parts` : 'no new hardware'}</dd>` : ''}</dl>`;
}
function massbar() {
  const total = seq.ledger.total_t;
  $('massbar').innerHTML = seq.steps.map((st, i) => st.mass.added_t > 0
    ? `<i data-i="${i}" style="flex:${st.mass.added_t / total}" title="${st.n} ${esc(st.title)}: +${fmtT(st.mass.added_t)}"></i>` : '').join('')
    + `<span id="masstext"></span>`;
}
function marks() {
  const none = tracing >= 0 && seq.trace.stage[tracing].view === 'part';   // the part is still freight: no step of the ship is built
  for (const li of document.querySelectorAll('#steps .step')) {
    const i = seq.steps.findIndex(s => s.id === li.dataset.step);
    li.classList.toggle('done', !none && i < cur);
    li.classList.toggle('current', !none && i === cur);
    li.querySelector('button').setAttribute('aria-current', !none && i === cur ? 'step' : 'false');
  }
  for (const b of document.querySelectorAll('#massbar i')) b.classList.toggle('on', !none && +b.dataset.i <= cur);
  const st = seq.steps[cur];
  $('masstext').textContent = none ? `Nothing built yet: the part is still freight` : `${fmtT(st.mass.cumulative_t)} of ${fmtT(seq.ledger.total_t)} when complete`;
  $('scrub').value = String(cur + 1);
  $('step-label').innerHTML = `<b>${st.n}</b> ${esc(st.title)}`;
}
function select(i, push) {
  if (tracing >= 0) leaveTrace();
  cur = Math.max(0, Math.min(seq.steps.length - 1, i));
  caption();
  marks();
  if (push) history.replaceState(null, '', '#' + seq.steps[cur].id);
  if (loaded) show(true);
}

// ---- the followed part (WF-8) -------------------------------------------------------------------------------------------------------
const stages = () => seq.trace?.stage || [];
function traceCaption() {
  const tr = seq.trace, sg = stages()[tracing], st = seq.steps.find(s => s.id === tr.step);
  const open = (sg.open || []).map(o => `<li>${esc(o)}</li>`).join('');
  const n = traceMeshes.length;
  $('caption').innerHTML = `<p class="eyebrow">Following ${esc(tr.name)} · stage ${tracing + 1} of ${stages().length}</p>
    <h3>${esc(sg.name)}</h3>
    <p>${esc(sg.part)}${sg.id === 'install' ? ` <a href="#${st.id}">Step ${st.n}, ${esc(st.title)}</a>.` : ''}${sg.link ? ` <a href="${esc(sg.link[0])}">${esc(sg.link[1])}</a>.` : ''}</p>
    <dl><dt>Chain</dt><dd>${esc(sg.chain)}</dd>
      <dt>Source</dt><dd><span class="st st-${esc(sg.status)}">${esc(sg.status)}</span> ${esc(sg.ref)}</dd>
      <dt>Origin</dt><dd><span class="og og-${esc(sg.origin)}">${esc(sg.origin)}</span></dd>
      ${open ? `<dt>Open</dt><dd><ul class="plain">${open}</ul></dd>` : ''}
      <dt>Part</dt><dd><code>${esc(tr.component)}</code>${loaded ? `, ${n ? `${n.toLocaleString('en')} mesh${n === 1 ? '' : 'es'}` : 'not in this model'}` : ''}</dd></dl>`;
}
function traceMarks() {
  for (const li of document.querySelectorAll('#tstages .tstage')) {
    const i = stages().findIndex(s => s.id === li.dataset.stage);
    li.classList.toggle('done', tracing >= 0 && i < tracing);
    li.classList.toggle('current', i === tracing);
    li.querySelector('button').setAttribute('aria-current', i === tracing ? 'step' : 'false');
  }
  $('texit').hidden = tracing < 0;
  $('tnext').textContent = tracing < 0 ? 'Follow ▶' : '▶';
  $('tnext').setAttribute('aria-label', tracing < 0 ? 'Follow the part from the first stage' : 'Next stage');
  $('tnext').disabled = tracing >= stages().length - 1;
  $('tprev').disabled = tracing <= 0;
  if (tracing >= 0) $('step-label').innerHTML = `<b>${tracing + 1}</b> ${esc(stages()[tracing].name)} · ${esc(seq.trace.name)}`;
}
function trace(i, push) {
  play(false);
  tracing = Math.max(0, Math.min(stages().length - 1, i));
  const sg = stages()[tracing];
  // The overview follows the part: before installation nothing of the ship exists yet, from installation on the ship is built up to
  // the part's step, and once it leaves the yard it is complete.
  cur = sg.view === 'install' ? seq.steps.findIndex(s => s.id === seq.trace.step) : sg.view === 'ship' ? seq.steps.length - 1 : 0;
  marks();
  traceCaption();
  traceMarks();
  if (push) history.replaceState(null, '', '#trace-' + sg.id);
  if (loaded) show(true);
  if (loaded && matchMedia('(max-width: 760px)').matches) stage.scrollIntoView({ block: 'nearest' });
}
function leaveTrace() {
  tracing = -1;
  traceMarks();
}

// ---- 3D -----------------------------------------------------------------------------------------------------------------------------
let renderer, scene, camera, controls, ship;
const meshes = [];                                       // {o, step}
const traceMeshes = [];                                  // the followed part's meshes (seq.trace.component)
const ghost = new THREE.MeshBasicMaterial({ color: 0x8a9aa8, transparent: true, opacity: 0.035, depthWrite: false, side: THREE.DoubleSide });
const hot = new THREE.MeshStandardMaterial({ color: 0xD99AC9, emissive: 0x6b2d5c, emissiveIntensity: 0.6, roughness: 0.5, metalness: 0.1,
                                             side: THREE.DoubleSide });   // the step's new parts: plasma pink, the site's selected colour
const partMat = new THREE.MeshStandardMaterial({ color: 0xE9B85A, emissive: 0x6a4410, emissiveIntensity: 0.7, roughness: 0.45, metalness: 0.3,
                                                 side: THREE.DoubleSide });   // the followed part: amber, distinct from the step's pink
// On the ship the part is small and sits behind the tank farm from most views: it is drawn through what stands in front of it.
partMat.depthTest = false;
const VIEWS = { threequarter: [-0.5, 0.62, 0.6], side: [0, 0.05, 1], top: [0, 1, 0.0001], front: [0.85, 0.3, 0.45], aft: [-1, 0.25, 0.35] };
let view = 'auto';

async function loadShip() {
  const build = await fetch(VIEWER + 'build.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null);
  if (!build?.glb_file) throw new Error('the Explore Ship model is not part of this build');
  const [packed, holo] = await Promise.all([build.nodes_file, build.holo_file].map(f => f ? fetch(VIEWER + f).then(r => r.ok ? r.json() : null).catch(() => null) : null));
  if (!packed) throw new Error('the part labels could not be loaded');
  // nodes.json keeps kinds and statuses as indices into one table (web_export.py), as viewer.js unpacks it: node -> [component, kind, ...]
  const nodes = packed.table ? Object.fromEntries(Object.entries(packed.nodes).map(([k, [c, ...i]]) => [k, [c, ...i.map(j => packed.table[j])]])) : packed;
  const draco = new DRACOLoader().setDecoderPath(VIEWER + 'vendor/three/draco/');
  const total = build.glb?.bytes;
  const gltf = await new GLTFLoader().setDRACOLoader(draco).loadAsync(VIEWER + build.glb_file, e => {
    cstatus.textContent = total ? `Loading the ship… ${Math.min(100, Math.round(100 * e.loaded / total))} %` : `Loading the ship… ${(e.loaded / 1e6).toFixed(1)} MB`;
  });
  draco.dispose();
  ship = gltf.scene;
  const stepOf = new Map();
  ship.traverse(o => {
    if (!o.name.startsWith('WF_') || stepOf.has(o.name)) return;
    const n = nodes[o.name];
    if (!n) return;
    const sub = holo?.nodes?.[o.name] ?? 'CTX';
    const i = classify({ id: n[0], kind: n[1], sub: Array.isArray(sub) ? sub[0] : sub, group: holo?.groups?.[o.name] ?? '' });
    stepOf.set(o.name, i);
    if (i >= 0) counts[seq.steps[i].id] = (counts[seq.steps[i].id] || 0) + 1;
  });
  for (const st of seq.steps) counts[st.id] = counts[st.id] || 0;
  let unplaced = 0;
  ship.traverse(o => {
    if (!o.isMesh) return;
    let n = o;
    while (n && !stepOf.has(n.name)) n = n.parent;
    let i = n ? stepOf.get(n.name) : -1;
    if (i < 0) { unplaced++; i = seq.steps.length - 1; }      // never silently dropped: shown with the finished ship
    for (const m of [].concat(o.material)) m.side = THREE.DoubleSide;
    const rec = { o, step: i, material: o.material, visible: o.visible, part: !!(n && seq.trace && nodes[n.name][0] === seq.trace.component) };
    meshes.push(rec);
    if (rec.part) traceMeshes.push(rec);
  });
  return unplaced;
}

function show(animate) {
  if (tracing >= 0) return showTrace(animate);
  const ghosted = $('ghost').checked;
  const box = new THREE.Box3(), built = new THREE.Box3();
  for (const m of meshes) {
    const o = m.o;
    if (!m.visible) { o.visible = false; continue; }
    if (m.step < cur) { o.material = m.material; o.visible = true; o.renderOrder = 0; built.expandByObject(o); }
    else if (m.step === cur) { o.material = hot; o.visible = true; o.renderOrder = 0; box.expandByObject(o); }
    else { o.material = ghost; o.visible = ghosted; o.renderOrder = 1; }
  }
  // Frame the step's parts with enough of the ship around them to see where they sit; the last step (no new parts) frames everything.
  const whole = new THREE.Box3().setFromObject(ship);
  let focus = box.isEmpty() ? (built.isEmpty() ? whole : built) : box;
  const size = focus.getSize(new THREE.Vector3()).length();
  const minR = whole.getSize(new THREE.Vector3()).length() * 0.18;
  frame(focus.getCenter(new THREE.Vector3()), Math.max(size / 2, minR), animate);
  dirty = true;
}

function showTrace(animate) {
  // The part alone while it is stock, a bracket and an inspected set; then on the ship built up to its step; then on the finished ship.
  const sg = stages()[tracing], ghosted = $('ghost').checked, box = new THREE.Box3();
  for (const m of meshes) {
    const o = m.o;
    if (!m.visible) { o.visible = false; continue; }
    if (m.part) { o.material = partMat; o.visible = true; o.renderOrder = 10; box.expandByObject(o); continue; }
    if (sg.view === 'part') { o.visible = false; continue; }
    if (m.step < cur || sg.view === 'ship') { o.material = m.material; o.visible = true; o.renderOrder = 0; }
    else if (m.step === cur) { o.material = hot; o.visible = true; o.renderOrder = 0; }
    else { o.material = ghost; o.visible = ghosted; o.renderOrder = 1; }
  }
  if (box.isEmpty()) box.setFromObject(ship);
  const r = box.getSize(new THREE.Vector3()).length() / 2;
  frame(box.getCenter(new THREE.Vector3()), Math.max(r * (sg.view === 'part' ? 0.9 : 1.15), 2), animate, 'aft');
  dirty = true;
}

let tween = null;
function frame(center, r, animate, fixed) {
  const name = view === 'auto' ? (fixed || seq.steps[cur].view) : view;
  const fov = camera.fov * Math.PI / 180, aspect = Math.min(camera.aspect, 1.6);
  const d = r / Math.sin(fov / 2) / Math.max(Math.min(aspect, 1), 0.55) * 1.05;
  const to = { target: center.clone(), pos: center.clone().add(new THREE.Vector3(...VIEWS[name]).normalize().multiplyScalar(d)) };
  camera.near = Math.max(0.1, d / 3000);
  camera.far = d * 30;
  camera.updateProjectionMatrix();
  if (!animate || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    controls.target.copy(to.target); camera.position.copy(to.pos); controls.update(); tween = null; return;
  }
  tween = { t0: performance.now(), dur: 900, from: { target: controls.target.clone(), pos: camera.position.clone() }, to };
}

let dirty = true, raf = 0;
function render(now) {
  raf = requestAnimationFrame(render);
  if (tween) {
    const k = Math.min(1, (now - tween.t0) / tween.dur), e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
    controls.target.lerpVectors(tween.from.target, tween.to.target, e);
    camera.position.lerpVectors(tween.from.pos, tween.to.pos, e);
    if (k >= 1) tween = null;
    dirty = true;
  }
  if (controls.update()) dirty = true;
  if (!dirty) return;
  dirty = false;
  renderer.render(scene, camera);
}
function layout() {
  renderer.setSize(stage.clientWidth, stage.clientHeight, false);
  camera.aspect = stage.clientWidth / stage.clientHeight;
  camera.updateProjectionMatrix();
  dirty = true;
}

async function start() {
  gate.hidden = true;
  cstatus.hidden = false;
  cstatus.textContent = 'Starting…';
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
  } catch (err) {
    cstatus.textContent = 'This browser could not start WebGL, which the 3D build sequence needs. The steps below read without it.';
    cstatus.classList.add('error');
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.setClearColor(0x07090c);
  scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.35;
  scene.add(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9));
  const sun = new THREE.DirectionalLight(0xfff4e6, 2.2);
  sun.position.set(0.6, 0.8, 0.5);
  scene.add(sun);
  const fill = new THREE.DirectionalLight(0x8aa4c0, 0.5);
  fill.position.set(-0.7, -0.3, -0.6);
  scene.add(fill);
  camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100000);
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.12;
  controls.screenSpacePanning = true;
  controls.addEventListener('start', () => { tween = null; });
  controls.addEventListener('change', () => { dirty = true; });
  layout();
  stage.classList.add('live');
  let unplaced = 0;
  try {
    unplaced = await loadShip();
  } catch (err) {
    cstatus.textContent = `The ship could not load (${err.message || err}). The steps below read without it.`;
    cstatus.classList.add('error');
    return;
  }
  scene.add(ship);
  loaded = true;
  cstatus.hidden = !unplaced;
  if (unplaced) cstatus.textContent = `${unplaced} parts match no step yet; they appear with the finished ship.`;
  if (tracing >= 0) traceCaption(); else caption();
  show(false);
  render(performance.now());
  window.buildSeq = { ready: true, step: () => seq.steps[cur].id, select: id => select(seq.steps.findIndex(s => s.id === id), true), counts, unplaced,
                      trace: id => trace(stages().findIndex(s => s.id === id), true), stage: () => (tracing >= 0 ? stages()[tracing].id : null),
                      traceParts: () => traceMeshes.length, visibleParts: () => traceMeshes.filter(m => m.o.visible).length,
                      stats: () => ({ meshes: meshes.length, calls: renderer.info.render.calls }) };
}

// ---- controls -----------------------------------------------------------------------------------------------------------------------
let timer = 0;
function play(on) {
  clearInterval(timer);
  timer = 0;
  $('play').textContent = on ? '❚❚ Pause' : '▶ Play';
  $('play').setAttribute('aria-pressed', String(!!on));
  if (!on) return;
  if (cur >= seq.steps.length - 1) select(0, true);
  timer = setInterval(() => { if (cur >= seq.steps.length - 1) play(false); else select(cur + 1, true); }, 3200);
}

async function init() {
  seq = await fetch(DATA).then(r => r.json());
  SELECT = rules('select');
  FALLBACK = rules('fallback');
  massbar();
  const fromHash = () => { const i = seq.steps.findIndex(s => s.id === location.hash.slice(1)); return i < 0 ? 0 : i; };
  const stageHash = () => stages().findIndex(s => 'trace-' + s.id === location.hash.slice(1));
  select(fromHash(), false);
  if (stageHash() >= 0) trace(stageHash(), false);
  traceMarks();
  for (const li of document.querySelectorAll('#tstages .tstage')) li.querySelector('button').addEventListener('click', () =>
    trace(stages().findIndex(s => s.id === li.dataset.stage), true));
  $('tnext').addEventListener('click', () => trace(tracing + 1, true));
  $('tprev').addEventListener('click', () => trace(tracing - 1, true));
  $('texit').addEventListener('click', () => select(cur, true));
  for (const li of document.querySelectorAll('#steps .step')) li.querySelector('button').addEventListener('click', () => {
    play(false); select(seq.steps.findIndex(s => s.id === li.dataset.step), true);
    if (!loaded && matchMedia('(max-width: 760px)').matches) $('caption').scrollIntoView({ block: 'nearest' });
  });
  $('prev').addEventListener('click', () => { play(false); select(cur - 1, true); });
  $('next').addEventListener('click', () => { play(false); select(cur + 1, true); });
  $('play').addEventListener('click', () => { play(!timer); if (timer && !loaded && !renderer) start(); });
  $('scrub').addEventListener('input', e => { play(false); select(+e.target.value - 1, true); });
  $('ghost').addEventListener('change', () => { if (loaded) show(false); });
  for (const b of document.querySelectorAll('.views button')) b.addEventListener('click', () => {
    view = b.dataset.view;
    for (const x of document.querySelectorAll('.views button')) x.setAttribute('aria-pressed', String(x === b));
    if (loaded) show(true);
  });
  window.addEventListener('keydown', e => {
    if (e.target.closest('input, textarea')) return;
    if (e.key === 'ArrowRight') { play(false); select(cur + 1, true); }
    if (e.key === 'ArrowLeft') { play(false); select(cur - 1, true); }
  });
  $('load').addEventListener('click', start);
  window.addEventListener('resize', () => { if (renderer) { layout(); if (loaded) show(false); } });
  window.addEventListener('hashchange', () => { if (stageHash() >= 0) trace(stageHash(), false); else if (!location.hash.startsWith('#trace')) select(fromHash(), false); });
  window.addEventListener('pagehide', () => { cancelAnimationFrame(raf); renderer?.dispose(); renderer?.forceContextLoss(); });
  window.buildSeq = { ready: false, start };
}
init().catch(err => { $('caption').textContent = `The build sequence could not load: ${err.message || err}`; });
