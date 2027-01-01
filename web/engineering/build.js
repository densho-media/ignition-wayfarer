// Engineering · How Wayfarer is built (tools/story.py writes engineering/build/ and its sequence.json from the assembly-sequence study).
// The Explore Ship model (../../viewer/build.json names the GLB, its nodes file and its hologram file) shown step by step: parts of
// earlier steps in their own materials, the selected step's parts highlighted, later steps a ghost or hidden.
// Each part's step comes from the study's selectors, with the rules of lab/studies/assembly-sequence/sequence.py classify(): the first
// step (file order) whose `select` matches wins, else the first whose `fallback` does. Presentation only: it computes no spacecraft facts.
// WF-8 (#92): each step names where its hardware comes from (local yard production, imported modules, mixed), and one part (seq.trace)
// can be followed from lunar freight through Luna Harbor and Luna Yard to its installation and its inspection in service, on the
// same exported geometry. The visit to Luna Yard (#180) draws a staged yard around that ship: build-yard.js, loaded only when asked for.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { createBatches } from '../viewer/batch.js';
import { moveIn } from '../viewer/bay-insides.js';
import { dressCards } from '../viewer/cards.js';
import { createDepth } from '../viewer/depth.js';
import { createViewControls } from '../viewer/view-controls.js';

const VIEWER = '../../viewer/';
const RADIATOR_GLOW = 'WF.THERMAL.GLOW.';   // the ship being built is cold, so its radiators do not glow
const DATA = 'sequence.json';        // written by tools/story.py next to the page (engineering/build/), not beside this script
const $ = id => document.getElementById(id);
const stage = $('stage'), canvas = $('build-view'), gate = $('gate'), cstatus = $('cstatus');
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtT = t => t >= 10 ? `${Math.round(t).toLocaleString('en')} t` : `${t.toFixed(1)} t`;

let seq = null, cur = 0, loaded = false, starting = false;
let visit = null, opening = null;                    // the visit to Luna Yard while it is open; the promise of its modules
let told = null;                                        // while the page's steps run: { from, to }, the first and last step drawn as new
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
const visitHash = id => '#visit-' + id;
// Kept with the history entry, so Back and Forward return to the same place, with the 3D view if it was on.
function remember(hash) {
  if (told || $('q')?.dataset.mode === 'steps') return;
  history.replaceState({ ...history.state, live: loaded, visit: visit?.where() ?? null }, '', hash);
}
// Coming from the visit the picture cuts, as between the visit's own places: a flight would begin with the ship filling the screen.
function select(i, push) {
  const fromVisit = visitWanted;
  leaveVisit();
  if (tracing >= 0) leaveTrace();
  cur = Math.max(0, Math.min(seq.steps.length - 1, i));
  caption();
  marks();
  if (push) remember('#' + seq.steps[cur].id);
  if (loaded) show(!fromVisit);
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
function traceMarks(visited = -1) {
  const at = tracing >= 0 ? tracing : visited;
  for (const li of document.querySelectorAll('#tstages .tstage')) {
    const i = stages().findIndex(s => s.id === li.dataset.stage);
    li.classList.toggle('done', i < at);
    li.classList.toggle('current', i === at);
    li.querySelector('button').setAttribute('aria-current', i === at ? 'step' : 'false');
  }
  $('texit').hidden = tracing < 0;
  $('tnext').textContent = tracing < 0 ? 'Follow ▶' : '▶';
  $('tnext').setAttribute('aria-label', tracing < 0 ? 'Follow the part from the first stage' : 'Next stage');
  $('tnext').disabled = tracing >= stages().length - 1;
  $('tprev').disabled = tracing <= 0;
  if (tracing >= 0) $('step-label').innerHTML = `<b>${tracing + 1}</b> ${esc(stages()[tracing].name)} · ${esc(seq.trace.name)}`;
}
function trace(i, push) {
  const fromVisit = visitWanted;
  leaveVisit();
  play(false);
  tracing = Math.max(0, Math.min(stages().length - 1, i));
  const sg = stages()[tracing];
  // The overview follows the part: before installation nothing of the ship exists yet, from installation on the ship is built up to
  // the part's step, and once it leaves the yard it is complete.
  cur = sg.view === 'install' ? seq.steps.findIndex(s => s.id === seq.trace.step) : sg.view === 'ship' ? seq.steps.length - 1 : 0;
  marks();
  traceCaption();
  traceMarks();
  if (push) remember('#trace-' + sg.id);
  if (loaded) show(!fromVisit);
  if (loaded && matchMedia('(max-width: 760px)').matches) stage.scrollIntoView({ block: 'nearest' });
}
function leaveTrace() {
  tracing = -1;
  traceMarks();
}

// ---- the visit to Luna Yard (#180) ----------------------------------------------------------------------------------------------------
const yardModule = () => (opening ??= import('./build-yard.js').catch(err => { opening = null; throw err; }));
const FIRST_SHIFT = '#first-shift';
let visitWanted = false, playOnArrival = false;
function showMode() {
  $('seqview').hidden = visitWanted;
  $('visit').hidden = !visitWanted;
  $('load').hidden = visitWanted;
  stage.classList.toggle('visiting', visitWanted);
  document.body.classList.toggle('on-visit', visitWanted);
  placeViewRow();
  canvas.setAttribute('aria-label', visitWanted ? 'The visit to Luna Yard' : 'The ship as built up to the selected step');
  if (renderer) layout();
  for (const b of document.querySelectorAll('.modes button')) b.setAttribute('aria-pressed', String((b.dataset.mode === 'visit') === visitWanted));
}
async function openVisit(at, push) {
  if (visitWanted) { if (at?.stop) visit?.to(at.stop); return; }
  play(false);
  leaveTrace();
  visitWanted = true;
  if (push) history.pushState({ live: loaded, entered: true }, '', visitHash('surface'));
  showMode();
  let yard;
  try { yard = await yardModule(); }
  catch (err) { if (visitWanted) { $('vcaption').textContent = 'The visit could not load. Check the connection and try again.'; failed('The visit could not load.', true); } return; }
  if (!visitWanted || visit) return;
  visit = yard.createVisit({ trace: seq.trace, onStage: id => traceMarks(stages().findIndex(s => s.id === id)), onChange: () => { if (visit) { remember(visitHash(visit.where().stop)); wake(); } } });
  visit.open(at);
  if (loaded) lendShip();
  wake();
}
function lendShip() {
  tween = null;
  freeTheZoom();
  drawApart();
  for (const m of meshes) { m.o.material = m.material; m.o.visible = m.visible; m.o.renderOrder = 0; }
  try {
    visit.lend({ scene, ship, renderer, camera, controls, canvas, lights, idOf: o => componentOf.get(o.name), component: seq.trace.component,
      meshes: meshes.map(m => m.o), followed: traceMeshes.map(m => m.o) });
  } catch (err) { failed(`The yard could not be drawn (${err.message || err}).`, true); return; }
  if (playOnArrival && !matchMedia('(prefers-reduced-motion: reduce)').matches) visit.play(true);
  playOnArrival = false;
  wake();
}
function freeTheZoom() {
  viewControls.cancelFlight();
  viewControls.setNearest(0);
  controls.maxDistance = Infinity;
}
function leaveVisit() {
  if (!visitWanted) return;
  visitWanted = false;
  visit?.close();
  freePartBuffers();
  visit = null;
  showMode();
  traceMarks();
}
function endVisit() {
  if (history.state?.entered) history.back();
  else select(cur, true);
}

// ---- 3D -----------------------------------------------------------------------------------------------------------------------------
let renderer, scene, camera, controls, viewControls, viewRow, ship;
const lights = [], componentOf = new Map();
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
  const [packed, holo, drive] = await Promise.all([build.nodes_file, build.holo_file, build.drive_file].map(f => f ? fetch(VIEWER + f).then(r => r.ok ? r.json() : null).catch(() => null) : null));
  if (!packed) throw new Error('the part labels could not be loaded');
  // nodes.json keeps kinds and statuses as indices into one table (web_export.py), as viewer.js unpacks it: node -> [component, kind, ...]
  const nodes = packed.table ? Object.fromEntries(Object.entries(packed.nodes).map(([k, [c, ...i]]) => [k, [c, ...i.map(j => packed.table[j])]])) : packed;
  const draco = new DRACOLoader().setDecoderPath(VIEWER + 'vendor/three/draco/');
  const total = build.glb?.bytes;
  const loader = new GLTFLoader().setDRACOLoader(draco);
  const [gltf, insides] = await Promise.all([loader.loadAsync(VIEWER + build.glb_file, e => {
    if (reloadToRetry) return;
    cstatus.textContent = total ? `Loading the ship… ${Math.min(100, Math.round(100 * e.loaded / total))} %` : `Loading the ship… ${(e.loaded / 1e6).toFixed(1)} MB`;
  }), build.insides && loader.loadAsync(VIEWER + build.insides.file)]);
  draco.dispose();
  ship = gltf.scene;
  if (insides) moveIn(insides.scene, ship);
  const stepOf = new Map(), effects = new Set(Object.values(drive?.nodes ?? {}).flat());   // plumes and glow of a running engine
  ship.traverse(o => {
    if (effects.has(o.name)) o.visible = false;
    if (!o.name.startsWith('WF_') || stepOf.has(o.name)) return;
    const n = nodes[o.name];
    if (!n) return;
    const sub = holo?.nodes?.[o.name] ?? 'CTX';
    const i = classify({ id: n[0], kind: n[1], sub: Array.isArray(sub) ? sub[0] : sub, group: holo?.groups?.[o.name] ?? '' });
    stepOf.set(o.name, i);
    componentOf.set(o.name, n[0]);
    if (i >= 0) counts[seq.steps[i].id] = (counts[seq.steps[i].id] || 0) + 1;
  });
  for (const st of seq.steps) counts[st.id] = counts[st.id] || 0;
  dressCards(ship, THREE);
  let unplaced = 0;
  ship.traverse(o => {
    if (!o.isMesh) return;
    let n = o;
    while (n && !stepOf.has(n.name)) n = n.parent;
    let i = n ? stepOf.get(n.name) : -1;
    if (i < 0) { unplaced++; i = seq.steps.length - 1; }      // never silently dropped: shown with the finished ship
    for (const m of [].concat(o.material)) m.side = THREE.DoubleSide;
    const rec = { o, step: i, material: o.material, visible: o.visible && !(n && componentOf.get(n.name).startsWith(RADIATOR_GLOW)), part: !!(n && seq.trace && nodes[n.name][0] === seq.trace.component) };
    meshes.push(rec);
    if (rec.part) traceMeshes.push(rec);
  });
  return unplaced;
}

let batches = null, alone = [], depth = null, partsDrawn = [];
function gatherParts() {
  if (batches) return;
  ship.updateMatrixWorld(true);
  batches = createBatches({ scene, meshes: meshes.filter(m => m.visible && !m.part).map(m => m.o), moves: () => false });
}
function extentOf(mesh) {
  const box = new THREE.Box3().setFromObject(mesh);
  return { box, sphere: box.getBoundingSphere(new THREE.Sphere()) };
}
function drawTogether() {
  const together = batches.assign(({ material, renderOrder }) => material === ghost || !material.transparent ? { material, renderOrder } : null);
  alone = meshes.map(m => m.o).filter(o => o.visible && !together.has(o));
  partsDrawn = meshes.filter(m => m.o.visible).map(m => (m.extent ??= extentOf(m.o)));
}
function freePartBuffers() {
  for (const { o } of meshes) o.geometry.dispose();
}
function drawApart() {
  depth?.letGo();
  batches?.dispose();
  batches = null;
}
function draw() {
  if (!batches) { renderer.render(scene, camera); return true; }
  const everything = scene.children;
  scene.children = [...everything.filter(o => o !== ship), ...alone];
  depth ??= createDepth({ renderer, scene, camera });
  try { return depth.render(partsDrawn); } finally { scene.children = everything; }
}

function show(animate) {
  gatherParts();
  if (told) return showTold(animate);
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
  drawTogether();
  // Frame the step's parts with enough of the ship around them to see where they sit; the last step (no new parts) frames everything.
  const whole = new THREE.Box3().setFromObject(ship);
  let focus = box.isEmpty() ? (built.isEmpty() ? whole : built) : box;
  const size = focus.getSize(new THREE.Vector3()).length();
  const minR = whole.getSize(new THREE.Vector3()).length() * 0.18;
  frame(focus.getCenter(new THREE.Vector3()), Math.max(size / 2, minR), animate);
  wake();
}

// The ship as far as it is built, always seen whole, with the parts of steps `from` to `to` highlighted. Nothing is highlighted when it is done.
function showTold(animate) {
  const done = told.to === seq.steps.length - 1;
  for (const { o, step, material, visible } of meshes) {
    const built = step <= told.to;
    o.material = !built ? ghost : done || step < told.from ? material : hot;
    o.visible = visible;
    o.renderOrder = built ? 0 : 1;
  }
  drawTogether();
  showWholeShip(animate);
}
const CLOSE_LOOK = 0.45, TOLD_FILL = 0.56, TOLD_FILL_TALL = 0.76;
function showWholeShip(animate, share = 1) {
  const whole = new THREE.Box3().setFromObject(ship), size = whole.getSize(new THREE.Vector3()).length();
  frame(whole.getCenter(new THREE.Vector3()), size / 2 * (camera.aspect < 1.2 ? TOLD_FILL_TALL : TOLD_FILL) * share, animate, 'threequarter');
  wake();
}
function tell(phases) {
  const steps = seq.steps.flatMap((step, i) => phases.includes(step.phase) ? [i] : []);
  play(false);
  leaveVisit();
  told = { from: steps[0], to: steps.at(-1) };
  show(false);
}
function tellFreely() {
  if (!told) return;
  told = null;
  select(cur, false);
}
let nameParts = null;
const centres = new Map();
function placeNames() {
  if (!told) return nameParts([]);
  const at = Object.entries(NAMED_PHASES).filter(([phase]) => seq.steps.findIndex(s => s.phase === phase) <= told.to);
  nameParts(at.map(([phase, name]) => {
    if (!centres.has(phase)) {
      const box = new THREE.Box3();
      for (const m of meshes) if (m.visible && seq.steps[m.step].phase === phase) box.expandByObject(m.o);
      centres.set(phase, box.getCenter(new THREE.Vector3()));
    }
    const p = centres.get(phase).clone().project(camera);
    return { name, x: (p.x + 1) / 2 * stage.clientWidth, y: (1 - p.y) / 2 * stage.clientHeight };
  }));
}
const NAMED_PHASES = { P1: 'Frame', P2: 'Engines', P4: 'Radiators', P6: 'Crew rings', P7: 'Tanks', P8: 'Shield' };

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
  drawTogether();
  if (box.isEmpty()) box.setFromObject(ship);
  const r = box.getSize(new THREE.Vector3()).length() / 2;
  frame(box.getCenter(new THREE.Vector3()), Math.max(r * (sg.view === 'part' ? 0.9 : 1.15), 2), animate, 'aft');
  wake();
}

function placeViewRow() {
  if (!viewRow) return;
  if (visitWanted) document.querySelector('.vhint').after(viewRow);
  else document.querySelector('.btools').append(viewRow);
}

const NEAREST_OF_FRAMING = 0.04, FARTHEST_OF_SHIP = 4;
let shipBounds = null;
function limitTheZoom(framedFrom) {
  shipBounds ??= new THREE.Box3().setFromObject(ship);
  viewControls.setNearest(framedFrom * NEAREST_OF_FRAMING);
  controls.maxDistance = Math.max(framedFrom, FARTHEST_OF_SHIP * shipBounds.getSize(new THREE.Vector3()).length());
}
const solidParts = () => meshes.map(m => m.o).filter(o => o.visible && o.material !== ghost);

let tween = null;
function frame(center, r, animate, fixed) {
  const name = view === 'auto' ? (fixed || seq.steps[cur].view) : view;
  const fov = camera.fov * Math.PI / 180, aspect = Math.min(camera.aspect, 1.6);
  const d = r / Math.sin(fov / 2) / Math.max(Math.min(aspect, 1), 0.55) * 1.05;
  const to = { target: center.clone(), pos: center.clone().add(new THREE.Vector3(...VIEWS[name]).normalize().multiplyScalar(d)) };
  viewControls.cancelFlight();
  limitTheZoom(d);
  camera.near = Math.max(0.1, d / 3000);
  camera.far = d * 30;
  camera.updateProjectionMatrix();
  if (!animate || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    controls.target.copy(to.target); camera.position.copy(to.pos); controls.update(); tween = null; return;
  }
  tween = { t0: performance.now(), dur: 900, from: { target: controls.target.clone(), pos: camera.position.clone() }, to };
}

let dirty = true, raf = 0, last = 0, inView = true;
const drawing = () => loaded && inView && !document.hidden;
function wake() {
  dirty = true;
  if (raf || document.hidden || !(drawing() || (visit?.playing() && !loaded))) return;
  last = performance.now();
  raf = requestAnimationFrame(render);
}
function render(now) {
  raf = 0;
  if (!(drawing() || (visit?.playing() && !loaded))) return;
  if (dirty || (visit ? visit.lively() : tween)) raf = requestAnimationFrame(render);     // damping goes on through the controls' change event
  const seconds = Math.max(0, now - last) / 1000;
  last = now;
  if (visit) {
    const changed = visit.frame(seconds);
    if (!loaded || !(changed || dirty)) return;
    dirty = false;
    draw();
    return;
  }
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
  if (!draw()) wake();
  if (nameParts) placeNames();
}
function layout() {
  renderer.setSize(stage.clientWidth, stage.clientHeight, false);
  camera.aspect = stage.clientWidth / stage.clientHeight;
  camera.updateProjectionMatrix();
  dirty = true;
}
let reloadToRetry = false;
function failed(message, needsReload = false) {
  starting = false;
  reloadToRetry = needsReload;
  cstatus.hidden = false;
  cstatus.textContent = `${message} The text and controls below work without it.`;
  cstatus.classList.add('error');
  $('vload').textContent = 'Try again';
  $('load').textContent = 'Try again';
  $('vload').hidden = !visitWanted;
  gate.hidden = false;
}
function retryOrStart() {
  if (reloadToRetry) { history.replaceState({ ...history.state, live: true }, ''); location.reload(); return; }
  start();
}

function prepareRenderer() {
  if (renderer) return;
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.setClearColor(0x07090c);
  scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.35;
  lights.push(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9));
  const sun = new THREE.DirectionalLight(0xfff4e6, 2.2);
  sun.position.set(0.6, 0.8, 0.5);
  lights.push(sun);
  const fill = new THREE.DirectionalLight(0x8aa4c0, 0.5);
  fill.position.set(-0.7, -0.3, -0.6);
  lights.push(fill);
  scene.add(...lights);
  camera = new THREE.PerspectiveCamera(35, 1, 0.1, 100000);
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.12;
  controls.addEventListener('start', () => { tween = null; });
  controls.addEventListener('change', wake);
  viewControls = createViewControls({ THREE, camera, controls, canvas, bounds: () => visit ? null : shipBounds, whole: () => visit ? visit.backToRoute() : loaded && show(true),
    meshes: () => visit ? visit.inThePicture() : solidParts(), changed: wake });
  viewRow = viewControls.controlRow();
  placeViewRow();
  canvas.addEventListener('webglcontextlost', e => {
    e.preventDefault();
    loaded = false;
    stage.classList.remove('live');
    failed('The browser stopped the 3D view.', true);
  });
  new IntersectionObserver(seen => { inView = seen.at(-1).isIntersecting; wake(); }).observe(stage);
}

async function start() {
  if (starting || loaded) return;
  starting = true;
  gate.hidden = true;
  cstatus.hidden = false;
  cstatus.classList.remove('error');
  cstatus.textContent = 'Starting…';
  try {
    prepareRenderer();
  } catch {
    failed('This browser could not start WebGL, which the 3D view needs.');
    return;
  }
  layout();
  let unplaced = 0;
  try {
    unplaced = await loadShip();
  } catch (err) {
    failed(`The ship could not load (${err.message || err}).`);
    return;
  }
  stage.classList.add('live');
  scene.add(ship);
  loaded = true;
  starting = false;
  if (!reloadToRetry) cstatus.hidden = !unplaced;
  if (unplaced && !visitWanted) cstatus.textContent = `${unplaced} parts match no step yet; they appear with the finished ship.`;
  if (visit) lendShip();
  else if (!visitWanted) { if (tracing >= 0) traceCaption(); else caption(); show(false); }
  remember(location.hash);
  wake();
  window.buildSeq = { ready: true, tell, tellFreely, ledger: seq.ledger, look: { whole: () => showWholeShip(true), close: () => showWholeShip(true, CLOSE_LOOK), drag: viewControls.modeButtons,
                        named: place => { nameParts = place; wake(); } }, step: () => seq.steps[cur].id, select: id => select(seq.steps.findIndex(s => s.id === id), true), counts, unplaced,
                      trace: id => trace(stages().findIndex(s => s.id === id), true), stage: () => (tracing >= 0 ? stages()[tracing].id : null),
                      traceParts: () => traceMeshes.length, visibleParts: () => traceMeshes.filter(m => m.o.visible).length,
                      stats: () => ({ meshes: meshes.length, calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, ...renderer.info.memory }),
                      visit: () => visit?.report() ?? null };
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
  const visitStop = () => /^#visit-(\w+)$/.exec(location.hash)?.[1];
  const visitAt = () => ({ stop: visitStop(), ...(history.state?.visit?.stop === visitStop() ? history.state.visit : {}) });
  select(fromHash(), false);
  if (stageHash() >= 0) trace(stageHash(), false);
  traceMarks();
  const startShift = () => { openVisit({ joinsShift: true }, false); retryOrStart(); };
  if (visitStop()) openVisit(visitAt(), false);
  for (const b of document.querySelectorAll('.modes button')) b.addEventListener('click', () => {
    if (b.dataset.mode === 'visit') { openVisit({}, true); retryOrStart(); } else if (visitWanted) endVisit();
  });
  $('vload').addEventListener('click', () => { playOnArrival = true; openVisit({}, true); retryOrStart(); });
  $('vleave').addEventListener('click', endVisit);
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
    if (told || $('q')?.dataset.mode === 'steps') return;
    if (e.defaultPrevented || e.target.closest?.('input, textarea') || e.altKey || e.ctrlKey || e.metaKey) return;
    if (visitWanted) {
      if (!visit) return;
      if (e.key === 'ArrowRight') visit.step(1);
      if (e.key === 'ArrowLeft') visit.step(-1);
      if (e.key === ' ' && !e.target.closest?.('button, a, summary')) { e.preventDefault(); visit.play(!visit.playing()); }
      return;
    }
    if (e.key === 'ArrowRight') { play(false); select(cur + 1, true); }
    if (e.key === 'ArrowLeft') { play(false); select(cur - 1, true); }
  });
  $('load').addEventListener('click', retryOrStart);
  window.addEventListener('resize', () => { if (!renderer) return; layout(); if (visit) visit.refresh(); else if (loaded && !visitWanted) show(false); wake(); });
  document.addEventListener('visibilitychange', wake);
  window.addEventListener('hashchange', () => { if (location.hash === FIRST_SHIFT) startShift(); else if (visitStop()) openVisit(visitAt(), false); else if (stageHash() >= 0) trace(stageHash(), false); else if (!location.hash.startsWith('#trace')) select(fromHash(), false); });
  window.addEventListener('pagehide', () => {
    if (loaded) remember(location.hash);
    loaded = false;
    cancelAnimationFrame(raf);
    renderer?.dispose();
    renderer?.forceContextLoss();
  });
  window.addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
  window.buildSeq = { ready: false, listed: true, start, visit: () => visit?.report() ?? null };
  const returned = ['back_forward', 'reload'].includes(performance.getEntriesByType('navigation')[0]?.type);
  if (location.hash === FIRST_SHIFT) startShift();
  else if (returned && history.state?.live) start();
}
init().catch(err => { $('caption').textContent = `The build sequence could not load: ${err.message || err}`; });
