// The visit to Luna Yard inside the Build page (#180, program #172): the page's clock, controls, captions and camera for yard-scene.js.
// build.js loads this module and the yard's own modules only when a visitor asks for the visit, and lends its renderer, camera and ship.
// Without 3D the same scene runs around an unseen stand-in ship, so captions, stops, the scan and its gate work the same.
import * as THREE from 'three';
import { createYardScene } from './yard-scene.js';
import { loadYardWorker } from './yard-worker.js';
import { createBatches } from '../viewer/batch.js';
import { createVisitRoute } from '../play/trainee-route.js';
import { inServiceLink } from './fixture-identity.js';

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const SCRUB_STEPS = 1000;
const CUT_SECONDS = 1;                      // a stop opens behind a short fade; stepping lands just after it
const STILL_SECONDS = 8;                    // reduced motion: Play shows one still picture per stop for this long
const LONGEST_FRAME_SECONDS = 0.2;
const STAGE_INSETS = { top: 0.1, right: 0.03, bottom: 0.14, left: 0.03 };   // the captions stand below the picture, only the stop's name in it
const FOLLOW = { share: 0.34, narrowest_deg: 2.5, smallest_m: 1.6, onShip_m: 5 };
const LOOK = { farthest_m: 2000, fallback_m: 40 };
const PLACES = { surface: 'the Moon', lift: 'Luna Lift', harbor: 'Luna Harbor', yard: 'Luna Yard' };
const BASIS = {
  CANON: ['CANON', 'The place and the process are part of the setting. Layout, sizes and timing here are staged.'],
  INFERRED: ['INFERRED', 'Worked out from the setting’s supply chain. Layout and timing are staged.'],
  STAGED: ['SIMULATION', 'Staged for this visit. The setting gives no layout, route or timing.'],
};
const SCANS = [['pass', 'A sound set'], ['hold', 'A set with a crack'], ['unchecked', 'No scan at all']];
const HOLDERS = { courier: 'on the tray courier, on the way to the scanner', pallet: 'in the inspection station', setters: 'with the setting machines', ship: 'on the ship' };

const cameByLink = () => scrollY === 0 && !history.state?.entered && location.hash.startsWith('#visit-')
  && performance.getEntriesByType('navigation')[0]?.type === 'navigate';
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

function standInShip() {
  const ship = new THREE.Group(), material = new THREE.MeshBasicMaterial();
  const add = (name, geometry, x, y = 0, z = 0) => { const mesh = new THREE.Mesh(geometry, material); mesh.name = name; mesh.position.set(x, y, z); ship.add(mesh); return mesh; };
  add('Hull', new THREE.BoxGeometry(370, 28, 28), -15);
  add('Brow_Plate', new THREE.BoxGeometry(1.5, 90, 90), 177);
  add('port', new THREE.BoxGeometry(2, 2, 0.8), 98, -3.7, 13.9);
  const positions = [], index = [];
  for (const angle of [-0.52, -0.7, -0.87]) for (let k = 0; k < 6; k++) {
    const one = new THREE.BoxGeometry(0.3, 0.3, 0.3).translate(176, (36 - 4.4 * k) * Math.cos(angle), (36 - 4.4 * k) * Math.sin(angle));
    index.push(...[...one.index.array].map(i => i + positions.length / 3));
    positions.push(...one.attributes.position.array);
  }
  const fixtures = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  fixtures.setIndex(index);
  fixtures.computeVertexNormals();
  add('followed', fixtures, 0);
  return { ship, idOf: o => o.name, component: 'followed', port: 'port' };
}

export function createVisit({ trace, onStage, onChange }) {
  let yard = createYardScene(THREE, standInShip());
  let view = null;                          // the page's 3D view while it is lent to the visit
  let progress = 0, scenario = 'pass', playing = false, following = false, looking = false, state = null, still_s = 0, shown = {}, comeBackTo = null;
  const stops = yard.stops;

  // ---- the clock ------------------------------------------------------------------------------------------------------------------------
  const stopOf = id => stops.findIndex(s => s.id === id);
  const stopAt = id => stopOf(id) >= 0 ? stopOf(id) : stops.findIndex(s => s.stage === id);     // a stop's own ID or a trace stage's
  const entry = i => reducedMotion.matches ? stops[i].end - 1e-6 : i ? yard.advance(stops[i].start, CUT_SECONDS, scenario) : 0;
  const inspection = stops[stopOf('inspection')];
  const passes = () => scenario === 'pass' || scenario === 'repair';
  const stoppedAtGate = () => !passes() && progress >= inspection.end - 2e-6;

  function seek(next) {
    progress = Math.min(1, Math.max(0, next));
    state = yard.seek(progress, { scenario, aspect: view?.camera.aspect, reducedMotion: reducedMotion.matches, insets: STAGE_INSETS });
    if (view) pose();
    present();
  }
  function play(on) {
    playing = on;
    still_s = 0;
    if (on) { looking = false; if (progress >= 1) seek(entry(0)); if (stoppedAtGate()) playing = false; }
    present();
    onChange();
  }
  function go(next) { looking = false; comeBackTo = null; still_s = 0; seek(next); onChange(); }
  function step(by) {
    const i = state.index, here = entry(i);
    if (by > 0) {
      if (i === stops.length - 1 && progress >= here) return;
      if (state.stop === 'inspection' && !passes() && progress >= here) { playing = false; go(inspection.end - 1e-6); return; }
      go(progress < here - 1e-6 ? here : entry(i + 1));
    } else go(progress > yard.advance(here, 2, scenario) || !i ? here : entry(i - 1));
  }
  function choose(next) {
    const was = scenario;
    const at = reducedMotion.matches ? inspection.end - 1e-6 : yard.changeScenario(progress, was, next);
    scenario = next;
    go(at);
  }
  function repair(next) { choose(next); play(!reducedMotion.matches); }
  function reset() { playing = following = false; scenario = 'pass'; go(entry(0)); }

  function tick(seconds) {
    if (!playing) return;
    if (reducedMotion.matches) {
      still_s += seconds;
      if (still_s < STILL_SECONDS) return;
      if (progress >= stops.at(-1).end - 2e-6 || stoppedAtGate()) play(false); else step(1);
      return;
    }
    let next = yard.advance(progress, Math.min(seconds, LONGEST_FRAME_SECONDS), scenario);
    const gate = inspection.end - 1e-6, halts = !passes() && progress <= gate && next >= gate;
    if (halts) next = gate;
    seek(next);
    if (halts || next >= 1) play(false);
  }

  // ---- captions and controls --------------------------------------------------------------------------------------------------------------
  const write = (id, html) => { if (shown[id] === html) return; shown[id] = html; $(id).innerHTML = html; };
  // Without 3D there is no ship to check the number against, so the words follow the page's data; with it, the piece found on this ship.
  const numberOfPiece = () => view ? state.set.number : trace?.fixtures?.followed ?? null;
  const pieceName = () => numberOfPiece() === null ? 'One fixture' : `Fixture ${numberOfPiece()}`;
  function partLine() {
    if (state.index < stopOf('fabrication')) return 'Bar stock for the fixtures, on its way as lunar freight.';
    const { holder, placed, count } = state.set;
    if (state.installed) return `All ${count} fixtures are on the ship${numberOfPiece() === null ? '' : `, number ${numberOfPiece()} among them`}.`;
    if (holder === 'setters') return `${count} fixtures, ${HOLDERS.setters}: ${placed} of ${count} fitted.`;
    if (state.index < stopOf('inspection') && !state.travelling) return `${count} fixtures in one tray, waiting at the workshop.`;
    return `${count} fixtures in one tray, ${HOLDERS[holder] ?? 'carried to the ship'}.`;
  }
  function caption() {
    const { number, of, title, text, basis } = state.caption, scan = state.inspection, [mark, meaning] = BASIS[basis];
    write('vcaption', `<p class="eyebrow">Stop ${number} of ${of} · ${esc(PLACES[state.place])}</p><h3>${esc(title)}</h3><p>${esc(text)}</p>
      ${scan.active ? `<p class="now"><b>${esc(scan.title)}.</b> ${esc(scan.text)}</p>` : ''}
      <p class="part"><b>The part you follow:</b> ${esc(partLine())}</p>
      <details class="basis"><summary>What is known here</summary><p><span class="st st-${mark}">${mark}</span> ${esc(meaning)}</p></details>`);
  }
  function scanPanel() {
    const atScan = state.stop === 'inspection' && !state.travelling, refused = !passes() && (state.held || (atScan && ['held', 'refused'].includes(state.inspection.phase)));
    const records = state.inspection.records.map(r => `<li>${esc(r.process)}: ${esc(r.outcome)}</li>`).join('');
    const record = records ? `<details><summary>The set’s record</summary><ol>${records}</ol></details>` : '';
    if (refused) {
      const [next, label, why] = scenario === 'hold' ? ['repair', 'Repair it and scan again', `${pieceName()} has a crack, so the whole set stays in quarantine and the ship’s bay stays empty.`]
        : ['pass', 'Send it through the scan', 'Nobody has looked at this set, so the gate to the ship stays shut.'];
      write('vscan', `<p>${why}</p><button type="button" class="primary" data-repair="${next}">${label}</button>${record}`);
    } else if (atScan) {
      const picked = scenario === 'repair' ? 'hold' : scenario;
      write('vscan', `<p id="vscan-h">What arrives at the scanner? The fault is simulated.</p><div class="scans" role="group" aria-labelledby="vscan-h">${SCANS.map(([id, label]) =>
        `<button type="button" data-scan="${id}" aria-pressed="${id === picked}">${label}</button>`).join('')}</div>${record}`);
    } else if (state.stop === stops.at(-1).id && !state.travelling && state.installed) {
      const link = trace?.stage.find(s => s.id === 'service')?.link;
      const number = numberOfPiece();
      write('vscan', `<p>${number === null ? 'The fixtures you followed are' : scenario === 'repair' ? `Fixture ${number}, repaired at the Yard, is` : `Fixture ${number}, sound from the first scan, is`} in service on this ship.</p>${link ? `<a class="button" href="${esc(link[0])}">${esc(link[1])}</a>` : ''}
        ${number === null ? '<a href="#trace-service">See them on the finished ship</a>' : `<a href="../../viewer/${inServiceLink(number, scenario)}">Look closely at fixture ${number} in Ship 3D</a>`}`);
    } else write('vscan', '');
    $('vscan').hidden = !shown.vscan;
  }
  function present() {
    caption();
    scanPanel();
    $('vplay').innerHTML = playing ? '❚❚ Pause' : '▶ Play';
    $('vplay').setAttribute('aria-pressed', String(playing));
    $('vprev').disabled = progress <= 0;
    $('vnext').disabled = state.index === stops.length - 1 && progress >= entry(state.index) || state.stop === 'inspection' && stoppedAtGate();
    $('vfollow').setAttribute('aria-pressed', String(following));
    $('vscrub').value = String(Math.round(progress * SCRUB_STEPS));
    $('vscrub').setAttribute('aria-valuetext', `Stop ${state.index + 1} of ${stops.length}, ${state.caption.title}`);
    $('vback').hidden = !looking;
    $('veil').style.opacity = view && !looking ? state.veil : 0;
    if (shown.stop === state.index) return;
    shown.stop = state.index;
    $('step-label').innerHTML = `<b>${state.index + 1}</b> ${esc(state.caption.title)}`;
    $('vstops').querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-current', i === state.index ? 'step' : 'false'));
    onStage(state.stage);
    route.arrive(state.stage);
    onChange();
  }

  // ---- the picture ----------------------------------------------------------------------------------------------------------------------
  function drawTogether({ scene, ship, meshes, followed }) {
    const group = new THREE.Group();
    group.name = 'SHIP_BATCHES';
    scene.add(group);
    ship.updateMatrixWorld(true);
    const seen = [], away = !ship.visible;
    ship.visible = true;
    ship.traverseVisible(o => { if (o.isMesh) seen.push(o); });
    ship.visible = !away;
    const own = new Set(followed), masks = meshes.map(o => [o, o.layers.mask]);
    const batches = createBatches({ scene: group, meshes: seen, moves: mesh => own.has(mesh) });
    const together = batches.assign(({ material, renderOrder }) => material.isMeshStandardMaterial && !material.transparent ? { material, renderOrder } : null);
    for (const mesh of together) mesh.layers.mask = 0;
    return { group, together: together.size, release() { batches.dispose(); group.removeFromParent(); for (const [o, mask] of masks) o.layers.mask = mask; } };
  }
  function lend(lent) {
    const { scene, ship, idOf, component, renderer, camera, controls, lights } = lent;
    const real = createYardScene(THREE, { ship, idOf, component, numbered: trace?.fixtures });
    const was = { exposure: renderer.toneMappingExposure, clear: renderer.getClearColor(new THREE.Color()).getHex(), environment: scene.environmentIntensity, fov: camera.fov };
    yard.dispose();
    yard = real;
    scene.add(yard.group);
    lights.forEach(l => { l.visible = false; });
    renderer.toneMappingExposure = yard.look.exposure;
    renderer.setClearColor(yard.look.background);
    scene.environmentIntensity = yard.look.environmentIntensity;
    view = { ...lent, was, batch: drawTogether(lent), set: yard.group.getObjectByName('TRACKED_FIXTURES'), stock: yard.group.getObjectByName('tracked_lot'), window: yard.group.getObjectByName('LIFT_WINDOW') };
    controls.addEventListener('change', look);
    loadYardWorker().then(createFigure => {
      if (!createFigure || !view || yard !== real) return;
      real.staff(createFigure);
      view.suited = true;
      onChange();
    });
    seek(progress);
    if (comeBackTo) {
      camera.position.fromArray(comeBackTo.eye);
      controls.target.fromArray(comeBackTo.target);
      camera.fov = comeBackTo.fov;
      camera.updateProjectionMatrix();
      controls.update();
      comeBackTo = null;
      looking = true;
      present();
    }
  }
  const oneFixture = new THREE.Matrix4(), partBox = new THREE.Box3(), middle = new THREE.Vector3(), extent = new THREE.Vector3(), ahead = new THREE.Vector3();
  const beingFitted = () => state.set.holder === 'setters';     // the scene's own camera rides with the machine that holds the fixtures
  function whereThePartIs() {
    partBox.makeEmpty();
    if (state.installed) {
      view.set.updateWorldMatrix(true, false);
      view.set.getMatrixAt(state.set.piece, oneFixture);
      middle.setFromMatrixPosition(oneFixture).applyMatrix4(view.set.matrixWorld);
      return FOLLOW.onShip_m;
    }
    if (state.index < stopOf('fabrication')) partBox.expandByObject(view.stock);
    else { view.set.updateWorldMatrix(true, false); view.set.computeBoundingBox(); partBox.copy(view.set.boundingBox).applyMatrix4(view.set.matrixWorld); }
    partBox.getCenter(middle);
    return Math.max(FOLLOW.smallest_m, partBox.getSize(extent).length());
  }
  function pose() {
    const { camera, followed } = view;
    view.batch.group.visible = view.ship.visible;
    const through = following && state.installed;
    for (const mesh of followed) { mesh.material.depthTest = !through; mesh.renderOrder = through ? 10 : 0; }
    if (looking) return;
    yard.apply(camera);
    if (following && !beingFitted()) {
      const size = whereThePartIs(), away = middle.distanceTo(camera.position), half = size / 2 / FOLLOW.share / Math.min(1, camera.aspect);
      camera.lookAt(middle);
      camera.fov = Math.min(state.camera.fov, Math.max(FOLLOW.narrowest_deg, 2 * Math.atan(half / away) * 180 / Math.PI));
      camera.updateProjectionMatrix();
      view.window.visible = false;
    }
  }
  function markPart() {
    const mark = $('partmark'), { camera, canvas } = view;
    mark.hidden = !following || beingFitted();
    if (mark.hidden) return;
    whereThePartIs();
    camera.updateMatrixWorld();
    middle.project(camera);
    mark.hidden = Math.abs(middle.x) > 1 || Math.abs(middle.y) > 1 || middle.z > 1;
    mark.style.transform = `translate(${(middle.x + 1) / 2 * canvas.clientWidth}px, ${(1 - middle.y) / 2 * canvas.clientHeight}px)`;
  }

  // Dragging or zooming the picture leaves the guided camera: the visitor turns round what stands in the middle of the picture.
  function inThePicture() {
    const sky = yard.group.getObjectByName('YARD_SKY'), visible = [];
    sky.visible = false;
    yard.group.traverseVisible(o => { if (o.isMesh) visible.push(o); });
    sky.visible = true;
    return visible;
  }
  const ray = new THREE.Raycaster();
  function aim() {
    if (!view || looking) return;
    const { camera, controls } = view;
    camera.updateMatrixWorld();
    camera.getWorldDirection(ahead);
    ray.setFromCamera(new THREE.Vector2(), camera);
    ray.far = LOOK.farthest_m;
    ray.layers.enableAll();
    const [hit] = ray.intersectObjects(inThePicture(), false);
    controls.target.copy(camera.position).addScaledVector(ahead, hit?.distance ?? LOOK.fallback_m);
  }
  function look() {
    if (!view || looking) return;
    looking = true;
    playing = false;
    present();
  }

  function backToRoute() {
    looking = false;
    seek(progress);
    onChange();
  }

  function frame(seconds) {
    const before = progress;
    tick(seconds);
    if (!view) return false;
    const turned = looking && view.controls.update(), moved = progress !== before;
    markPart();
    return turned || moved;
  }
  function takeBack() {
    if (!view) return;
    const { renderer, scene, camera, controls, lights, was, batch, followed } = view;
    controls.removeEventListener('change', look);
    for (const mesh of followed) { mesh.renderOrder = 0; mesh.material.depthTest = true; }
    batch.release();
    yard.dispose();
    lights.forEach(l => { l.visible = true; });
    renderer.toneMappingExposure = was.exposure;
    renderer.setClearColor(was.clear);
    scene.environmentIntensity = was.environment;
    camera.fov = was.fov;
    camera.rotation.order = 'XYZ';
    camera.updateProjectionMatrix();
    view = null;
  }
  function close() {
    route.close();
    playing = following = looking = false;
    if (view) takeBack(); else yard.dispose();
    $('veil').style.opacity = 0;
    $('partmark').hidden = true;
    $('vback').hidden = true;
    onStage(null);
  }

  $('vstops').innerHTML = stops.map((s, i) => `<li><button type="button"><b>${i + 1}</b> ${esc(s.caption.title)}<span>${esc(PLACES[s.place])}</span></button></li>`).join('');
  const route = createVisitRoute({ root: $('vroute'), engineerRoot: $('vengineer'), siteRoot: '../../', pause: () => { if (playing) play(false); },
    scanSeen: () => (passes() && numberOfPiece() !== null ? { fixture: numberOfPiece(), scan: scenario } : null),
    goToStage: stage => { playing = false; if (!passes()) scenario = 'pass'; go(entry(stopAt(stage))); } });
  const handlers = [
    ['vprev', 'click', () => step(-1)], ['vnext', 'click', () => step(1)], ['vplay', 'click', () => play(!playing)],
    ['vscrub', 'input', e => { playing = false; go(+e.target.value / SCRUB_STEPS); }],
    ['vfollow', 'click', () => { following = !following; looking = false; seek(progress); onChange(); }],
    ['vreset', 'click', reset], ['vback', 'click', backToRoute],
    ['vstops', 'click', e => { const b = e.target.closest('button'); if (b) { playing = false; go(entry([...$('vstops').querySelectorAll('button')].indexOf(b))); } }],
    ['vscan', 'click', e => { const { scan, repair: next } = e.target.closest('button')?.dataset ?? {}; if (scan) choose(scan); if (next) repair(next); }],
    ['build-view', 'pointerdown', aim, true], ['build-view', 'keydown', aim, true], ['build-view', 'wheel', () => { aim(); look(); }, true],
  ];
  return {
    open(at = {}) {
      if (['pass', 'repair', 'hold', 'unchecked'].includes(at.scenario)) scenario = at.scenario;
      const i = stopAt(at.stop ?? route.resumeAt);
      following = at.following === true;
      comeBackTo = at.look ?? null;
      for (const [id, event, run, capture] of handlers) $(id).addEventListener(event, run, { capture: !!capture, passive: true });
      seek(Number.isFinite(at.progress) ? at.progress : entry(Math.max(0, i)));
      if (cameByLink()) $('stage').scrollIntoView({ block: 'start' });
      route.callEngineer();
    },
    close() { for (const [id, event, run, capture] of handlers) $(id).removeEventListener(event, run, { capture: !!capture }); close(); },
    lend, frame, step, play, look, backToRoute, inThePicture,
    refresh: () => seek(progress),
    to: id => { const i = stopAt(id); if (i >= 0) { playing = false; go(entry(i)); } },
    playing: () => playing, lively: () => playing || looking,
    where: () => ({ stop: state.stop, progress, scenario, following,
      look: comeBackTo ?? (looking && view ? { eye: view.camera.position.toArray(), target: view.controls.target.toArray(), fov: view.camera.fov } : null) }),
    report: () => ({ ...state, playing, following, looking, live: !!view, suited: !!view?.suited, together: view?.batch.together ?? 0 }),
  };
}
