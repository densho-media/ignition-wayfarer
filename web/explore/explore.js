import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { applyHeroLook, HERO_SKY } from '../viewer/hero-look.js';
import { MeshoptDecoder } from './vendor/meshopt_decoder.module.js';
import { createInsides } from '../viewer/bay-insides.js';
import { patchShield } from '../viewer/shield.js';
import { loadSkin, patchSkins } from '../viewer/skin.js';
import { createViewControls, showHelp } from '../viewer/view-controls.js';
import { batchStaticMeshes } from './batch.js';
import { showDrawing } from '../part-drawing.js';

const OPENING_DIRECTION = new THREE.Vector3(0.95, 0.2, 0.5).normalize();
const PORTRAIT_ELEVATION_RAD = THREE.MathUtils.degToRad(40);
const PORTRAIT_AZIMUTHS_RAD = [20, 25, 30, 35, 40, 45, 50].map(THREE.MathUtils.degToRad);
const BATCH_CELL_M = 40;
const FRAME_MARGIN = 1.08;
const ACTIVE_AFTER_CHANGE_MS = 1500;
const MAX_PIXEL_RATIO = 2;
const STILL_POSE_FRACTION = 1e-6;
const MIN_DISTANCE_OF_RADIUS = 0.03;
const TAP_MAX_MOVE_PX = 10;
const TAP_MAX_MS = 600;
const FLY_MS = 450;
const HIGHLIGHT_COLOUR = 0x74d7e8;
const HIGHLIGHT_OPACITY = 0.38;
const SHEET_SIZES = ['half', 'full', 'peek'];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const dockedSheet = matchMedia('(min-width: 700px), (max-height: 499px)');

const stage = document.getElementById('stage');
const canvas = document.getElementById('view');
const status = document.getElementById('status');
const hint = document.getElementById('hint');
const fullViewerLinks = [document.getElementById('go-full'), document.getElementById('list-full')];
const toolsButton = document.getElementById('tools-open');
const tools = document.getElementById('tools');
const sheet = document.getElementById('sheet');
const sheetBody = sheet.querySelector('.explore-sheet-body');
const partsButton = document.getElementById('parts-open');
const explore = window.wayfarerExplore = { ready: false, error: null, model: null, draws: 0, startedMs: performance.now(), readyMs: null };

function fail(message, error) {
  explore.error = String(error);
  status.textContent = message;
  status.classList.add('error');
  status.hidden = false;
}

function megabytes(bytes) {
  return (bytes / 1e6).toFixed(1);
}

function describeCosts(build) {
  const cost = document.getElementById('cost');
  const walk = build.wire?.walk_gzip_bytes;
  cost.textContent = walk
    ? `This view: about ${megabytes(build.wire.view_gzip_bytes)} MB. Walking inside or going outside downloads about ${megabytes(walk)} MB more, once, when you press Start.`
    : `This view: about ${megabytes(build.wire.view_gzip_bytes)} MB. The walk and the spacewalk are not part of this build.`;
  const model = document.getElementById('model');
  const identity = build.model_identity;
  if (identity.release_build) return;
  model.textContent = `CANDIDATE · not released · ${identity.id} · ${build.git_revision?.slice(0, 7) ?? ''}`;
  model.title = model.textContent;
  model.classList.add('candidate');
  model.hidden = false;
}

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer: true });
} catch (error) {
  fail('This browser cannot show 3D here. The picture shows the ship, and the menu still works.', error);
}

if (renderer) {
  renderer.setPixelRatio(Math.min(devicePixelRatio, MAX_PIXEL_RATIO));

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x000000);

  const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 10000);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.12;
  controls.zoomToCursor = true;

  let shipBox = null;
  let shipRadiusM = 1;
  let activeUntilMs = 0;
  const wake = () => { activeUntilMs = performance.now() + ACTIVE_AFTER_CHANGE_MS; };
  const drawnPosition = new THREE.Vector3(Infinity, 0, 0);
  const drawnQuaternion = new THREE.Quaternion();

  function cameraMovedSinceDrawn() {
    return camera.position.distanceTo(drawnPosition) > shipRadiusM * STILL_POSE_FRACTION
      || 1 - Math.abs(camera.quaternion.dot(drawnQuaternion)) > STILL_POSE_FRACTION;
  }

  function updateWithoutDamping() {
    controls.enableDamping = false;
    controls.update();
    controls.enableDamping = true;
  }

  function viewHalfAngles(visibleWidth = 1, visibleHeight = 1) {
    const halfVertical = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * visibleHeight);
    const halfHorizontal = Math.atan(Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * camera.aspect * visibleWidth);
    return { halfVertical, halfHorizontal };
  }

  function framingDistance(box, direction, centre, { halfVertical, halfHorizontal } = viewHalfAngles()) {
    const right = new THREE.Vector3().crossVectors(camera.up, direction).normalize();
    const up = new THREE.Vector3().crossVectors(direction, right).normalize();
    let halfWidth = 0, halfHeight = 0, depth = 0;
    for (let corner = 0; corner < 8; corner++) {
      const offset = new THREE.Vector3(
        corner & 1 ? box.max.x : box.min.x, corner & 2 ? box.max.y : box.min.y, corner & 4 ? box.max.z : box.min.z,
      ).sub(centre);
      halfWidth = Math.max(halfWidth, Math.abs(offset.dot(right)));
      halfHeight = Math.max(halfHeight, Math.abs(offset.dot(up)));
      depth = Math.max(depth, offset.dot(direction));
    }
    return FRAME_MARGIN * Math.max(halfHeight / Math.tan(halfVertical), halfWidth / Math.tan(halfHorizontal)) + depth;
  }

  function portraitDirections() {
    return PORTRAIT_AZIMUTHS_RAD.map((azimuth) => new THREE.Vector3(
      Math.cos(PORTRAIT_ELEVATION_RAD) * Math.cos(azimuth), Math.sin(PORTRAIT_ELEVATION_RAD), Math.cos(PORTRAIT_ELEVATION_RAD) * Math.sin(azimuth)));
  }

  function closestFraming(centre) {
    const candidates = camera.aspect < 1 ? [OPENING_DIRECTION, ...portraitDirections()] : [OPENING_DIRECTION];
    const angles = viewHalfAngles(...visibleFractions());
    return candidates.map((direction) => ({ direction, distance: framingDistance(shipBox, direction, centre, angles) }))
      .reduce((best, next) => (next.distance < best.distance ? next : best));
  }

  let flight = null;

  function moveCamera(position, target) {
    if (reducedMotion.matches) {
      flight = null;
      camera.position.copy(position);
      controls.target.copy(target);
      updateWithoutDamping();
    } else {
      flight = { from: [camera.position.clone(), controls.target.clone()], to: [position, target], startMs: performance.now() };
    }
    wake();
  }

  function stepFlight(nowMs) {
    if (!flight) return;
    const t = Math.min(1, (nowMs - flight.startMs) / FLY_MS);
    const eased = t * t * (3 - 2 * t);
    camera.position.lerpVectors(flight.from[0], flight.to[0], eased);
    controls.target.lerpVectors(flight.from[1], flight.to[1], eased);
    updateWithoutDamping();
    if (t === 1) flight = null;
    wake();
  }

  function flyToShip() {
    const centre = shipBox.getCenter(new THREE.Vector3());
    const { direction, distance } = closestFraming(centre);
    moveCamera(centre.clone().addScaledVector(direction, distance), centre);
  }

  function frameShip() {
    const centre = shipBox.getCenter(new THREE.Vector3());
    const { direction, distance } = closestFraming(centre);
    view.setNearest(shipRadiusM * MIN_DISTANCE_OF_RADIUS);
    controls.maxDistance = distance * 3;
    camera.near = Math.max(0.05, controls.minDistance / 20);
    camera.far = distance * 3 + shipRadiusM * 4;
    camera.updateProjectionMatrix();
    flight = null;
    camera.position.copy(centre).addScaledVector(direction, distance);
    controls.target.copy(centre);
    updateWithoutDamping();
  }

  function openCameraBookmark() {
    const values = /cam=([-\d.,e]+)/.exec(location.hash)?.[1].split(',').map(Number);
    if (!values || values.length !== 6 || !values.every(Number.isFinite)) return;
    camera.position.set(values[0], values[1], values[2]);
    controls.target.set(values[3], values[4], values[5]);
    updateWithoutDamping();
  }

  function viewerPose() {
    const metres = (v) => v.toArray().map((x) => +x.toFixed(2)).join(',');
    return `cam=${metres(camera.position)},${metres(controls.target)}`;
  }

  function carryPoseToFullViewer() {
    for (const link of fullViewerLinks) link.href = `../viewer/#${viewerPose()}&tools=1`;
  }

  function letGo() {
    if (!sheet.hidden) closeSheet();
  }

  function goToSpot(ray) {
    const spot = surfaceAlong(ray);
    if (!spot) return;
    const distance = Math.max(controls.minDistance, ray.origin.distanceTo(spot) / 2);
    moveCamera(spot.clone().addScaledVector(ray.direction, -distance), spot);
  }

  const view = createViewControls({
    THREE, camera, controls, canvas, bounds: () => shipBox, whole: () => { frameShip(); wake(); }, letGo, goTo: goToSpot, changed: wake,
  });
  tools.prepend(view.modeButtons());
  toolsButton.addEventListener('click', () => {
    tools.hidden = !tools.hidden;
    toolsButton.setAttribute('aria-expanded', String(!tools.hidden));
  });
  showHelp(hint, { pick: true });

  function hideHint() {
    hint.hidden = true;
  }

  canvas.addEventListener('keydown', hideHint);
  canvas.addEventListener('pointerdown', hideHint);
  canvas.addEventListener('wheel', hideHint, { passive: true });
  controls.addEventListener('change', wake);
  controls.addEventListener('start', () => { flight = null; });
  for (const link of fullViewerLinks) {
    for (const type of ['pointerdown', 'focus', 'click']) link.addEventListener(type, () => { if (shipBox) carryPoseToFullViewer(); });
  }

  function resize() {
    const { clientWidth: width, clientHeight: height } = stage;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    applySheetOffset();
    wake();
  }
  new ResizeObserver(resize).observe(stage);

  renderer.setAnimationLoop((nowMs) => {
    stepFlight(nowMs);
    controls.update();
    if (!explore.model) return;
    if (cameraMovedSinceDrawn()) wake();
    insides.near(camera.position);
    if (nowMs > activeUntilMs) return;
    renderer.render(scene, camera);
    drawnPosition.copy(camera.position);
    drawnQuaternion.copy(camera.quaternion);
    explore.draws++;
  });
  addEventListener('pagehide', () => { renderer.setAnimationLoop(null); renderer.dispose(); renderer.forceContextLoss(); });

  let parts = null;
  let partById = new Map();
  let pickables = [];
  let highlight = [];
  let opener = null;
  const highlightMaterial = new THREE.MeshBasicMaterial({
    color: HIGHLIGHT_COLOUR, transparent: true, opacity: HIGHLIGHT_OPACITY, depthWrite: false, depthFunc: THREE.LessEqualDepth,
    polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1, side: THREE.DoubleSide, toneMapped: false,
  });
  const pickTarget = new THREE.WebGLRenderTarget(1, 1);
  const pickPixel = new Uint8Array(4);
  const pickMaterials = new Map();
  const el = (id) => document.getElementById(id);

  function nodeParts(nodes) {
    const byIndex = new Map();
    for (const [id, runs] of Object.entries(nodes)) {
      let index = 0;
      for (let i = 0; i < runs.length; i += 2) {
        index += runs[i];
        for (let n = 0; n < runs[i + 1]; n++) byIndex.set(index++, id);
      }
    }
    return byIndex;
  }

  function tagParts(gltf, byIndex) {
    gltf.scene.traverse((object) => {
      if (!object.isMesh) return;
      for (let o = object; o; o = o.parent) {
        const index = gltf.parser.associations.get(o)?.nodes;
        if (index !== undefined) {
          if (byIndex.has(index)) object.userData.part = byIndex.get(index);
          return;
        }
      }
    });
  }

  function collectPickables(model) {
    const found = [];
    const walk = (object) => {
      if (!object.visible) return;
      if (object.isMesh && object.geometry.attributes.position) found.push(object);
      for (const child of object.children) walk(child);
    };
    walk(model);
    return found;
  }

  function pickMaterial(part) {
    const code = part ? 1 + parts.parts.findIndex((p) => p.id === part) : 0;
    if (!pickMaterials.has(code)) {
      pickMaterials.set(code, new THREE.MeshBasicMaterial({ color: new THREE.Color(code / 255, 0, 0), side: THREE.DoubleSide, toneMapped: false }));
    }
    return pickMaterials.get(code);
  }

  // Draws one pixel of the ship with other materials: the merged meshes keep no triangles in memory a ray could meet.
  function pixelOf(eye, materialOf, clearColour) {
    const drawn = pickables.map((mesh) => mesh.material);
    pickables.forEach((mesh) => { mesh.material = materialOf(mesh); });
    const background = scene.background;
    const sky = scene.getObjectByName(HERO_SKY);
    scene.background = null;
    if (sky) sky.visible = false;
    renderer.setRenderTarget(pickTarget);
    renderer.setClearColor(clearColour, 1);
    renderer.clear();
    renderer.render(scene, eye);
    renderer.readRenderTargetPixels(pickTarget, 0, 0, 1, 1, pickPixel);
    renderer.setRenderTarget(null);
    renderer.setClearColor(0x000000, 1);
    scene.background = background;
    if (sky) sky.visible = true;
    pickables.forEach((mesh, i) => { mesh.material = drawn[i]; });
    return pickPixel;
  }

  function partAt(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    const shown = camera.view?.enabled ? { ...camera.view } : null;
    camera.setViewOffset(rect.width, rect.height, (shown?.offsetX ?? 0) + clientX - rect.left, (shown?.offsetY ?? 0) + clientY - rect.top, 1, 1);
    const [code] = pixelOf(camera, (mesh) => pickMaterial(mesh.userData.part), 0x000000);
    if (shown) camera.setViewOffset(shown.fullWidth, shown.fullHeight, shown.offsetX, shown.offsetY, shown.width, shown.height);
    else camera.clearViewOffset();
    return parts.parts[code - 1]?.id ?? null;
  }

  const depthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
  function surfaceAlong(ray) {
    const entry = shipBox.containsPoint(ray.origin) ? ray.origin : ray.intersectBox(shipBox, new THREE.Vector3());
    if (!entry) return null;
    const near = Math.max(camera.near, 0.9 * ray.origin.distanceTo(entry)), far = near + 3 * shipRadiusM;
    const probe = new THREE.PerspectiveCamera(0.05, 1, near, far);
    probe.position.copy(ray.origin);
    probe.lookAt(ray.origin.clone().add(ray.direction));
    probe.updateMatrixWorld();
    const packed = pixelOf(probe, () => depthMaterial, 0xffffff);
    const depth = packed[0] / 256 + packed[1] / 256 ** 2 + packed[2] / 256 ** 3 + packed[3] / 255 / 256 ** 3;
    if (depth >= 1 - 1e-7) return null;
    const alongM = (near * far) / (far - depth * (far - near));
    return ray.origin.clone().addScaledVector(ray.direction, alongM);
  }

  function sheetDocked() {
    return dockedSheet.matches;
  }

  function sheetCover() {
    if (sheet.hidden) return { right: 0, bottom: 0 };
    return sheetDocked() ? { right: sheet.offsetWidth, bottom: 0 } : { right: 0, bottom: sheet.offsetHeight };
  }

  function visibleFractions() {
    const { right, bottom } = sheetCover();
    const width = stage.clientWidth || 1, height = stage.clientHeight || 1;
    return [Math.max(0.2, (width - right) / width), Math.max(0.2, (height - bottom) / height)];
  }

  function applySheetOffset() {
    const { right, bottom } = sheetCover();
    const width = stage.clientWidth, height = stage.clientHeight;
    if (right || bottom) camera.setViewOffset(width, height, right / 2, bottom / 2, width, height);
    else camera.clearViewOffset();
    camera.updateProjectionMatrix();
  }

  function partBox(id) {
    const box = new THREE.Box3();
    for (const mesh of pickables) {
      if (mesh.userData.part !== id) continue;
      if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
      box.union(mesh.geometry.boundingBox.clone().applyMatrix4(mesh.matrixWorld));
    }
    return box;
  }

  function shipAxis() {
    const size = shipBox.getSize(new THREE.Vector3());
    const longest = Math.max(size.x, size.y, size.z);
    return new THREE.Vector3(size.x === longest ? 1 : 0, size.x !== longest && size.y === longest ? 1 : 0, size.x !== longest && size.y !== longest ? 1 : 0);
  }

  function acrossShipAxis(direction) {
    const axis = shipAxis();
    const across = direction.clone().addScaledVector(axis, -0.75 * direction.dot(axis));
    return across.lengthSq() > 1e-6 ? across.normalize() : direction;
  }

  function framePart(id) {
    const box = partBox(id);
    if (box.isEmpty()) return;
    const centre = box.getCenter(new THREE.Vector3());
    const direction = acrossShipAxis(camera.position.clone().sub(controls.target).normalize());
    const distance = Math.max(controls.minDistance, framingDistance(box, direction, centre, viewHalfAngles(...visibleFractions())));
    moveCamera(centre.clone().addScaledVector(direction, distance), centre);
  }

  function setHighlight(id) {
    for (const mesh of highlight) mesh.removeFromParent();
    highlight = pickables.filter((mesh) => id && mesh.userData.part === id).map((mesh) => {
      const overlay = new THREE.Mesh(mesh.geometry, highlightMaterial);
      overlay.matrixAutoUpdate = false;
      overlay.matrix.copy(mesh.matrixWorld);
      overlay.renderOrder = 1;
      scene.add(overlay);
      return overlay;
    });
    wake();
  }

  function setSheetSize(size) {
    sheet.dataset.size = size;
    el('sheet-grip').setAttribute('aria-label', `Sheet size: ${size}. Press to change`);
    applySheetOffset();
    wake();
  }

  function factRow(fact) {
    const row = document.createElement('div');
    const term = document.createElement('dt');
    term.textContent = fact.label;
    const value = document.createElement('dd');
    value.className = fact.known ? 'num' : 'num explore-open';
    value.textContent = fact.known ? `${fact.text}${fact.unit ? ` ${fact.unit}` : ''}` : 'not decided yet';
    const mark = document.createElement('dd');
    mark.className = `explore-mark ev ev-${fact.evidence}`;
    mark.textContent = parts.evidence[fact.evidence];
    mark.title = `${fact.canon_status}${fact.source_ref ? ` · ${fact.source_ref} (data/source_map.toml)` : ''}`;
    row.append(term, value, mark);
    return row;
  }

  function showPart(id) {
    const part = partById.get(id);
    el('part-eyebrow').textContent = part.eyebrow;
    el('part-eyebrow').style.setProperty('--part', `rgb(${part.color.map((c) => Math.round(c * 255)).join(' ')})`);
    el('sheet-title').textContent = part.name;
    el('part-line').textContent = part.line;
    showDrawing(el('part-drawing'), part.drawing);
    el('part-facts').replaceChildren(...part.facts.map(factRow));
    el('part-facts').hidden = !part.facts.length;
    const [mainAction, ...furtherLinks] = part.actions.map((action, i) => Object.assign(document.createElement('a'), {
      className: i ? 'explore-textlink' : 'button', href: `../${action.href}`, textContent: action.label,
    }));
    const inViewer = Object.assign(document.createElement('a'), { className: 'explore-textlink', textContent: 'More views of this part', href: '../viewer/' });
    inViewer.addEventListener('pointerdown', () => { inViewer.href = `../viewer/#${viewerPose()}&focus=s:${id}&tools=1`; });
    inViewer.addEventListener('focus', () => { inViewer.href = `../viewer/#${viewerPose()}&focus=s:${id}&tools=1`; });
    el('part-actions').replaceChildren(mainAction);
    el('part-more').replaceChildren(...furtherLinks, inViewer);
    el('part-subsystem').textContent = `Subsystem ${part.id}: ${part.subsystem}.`;
    el('part-maturity').textContent = `Maturity: ${part.maturity}`;
    el('part-sources').textContent = `Sources: ${part.sources}`;
    el('part-view').hidden = false;
    el('list-view').hidden = true;
    sheetBody.scrollTop = 0;
  }

  function showList(all = false) {
    const listed = all ? parts.parts : parts.first.map((id) => partById.get(id));
    el('list-all').hidden = all;
    el('part-buttons').replaceChildren(...listed.map((part) => {
      const item = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'explore-part';
      button.style.setProperty('--part', `rgb(${part.color.map((c) => Math.round(c * 255)).join(' ')})`);
      button.innerHTML = '<span class="dot" aria-hidden="true"></span><span class="name"></span>';
      button.querySelector('.name').textContent = part.name;
      button.addEventListener('click', () => selectPart(part.id, { from: button }));
      item.append(button);
      return item;
    }));
    el('part-view').hidden = true;
    el('list-view').hidden = false;
  }

  function openSheet(kind, id, { push = true, from = null } = {}) {
    const wasOpen = !sheet.hidden;
    if (!wasOpen) opener = from ?? document.activeElement;
    const hash = kind === 'part' ? `#part=${id}` : '#parts';
    if (push && !wasOpen) history.pushState({ explore: hash }, '', hash);
    else if (location.hash !== hash) history.replaceState({ explore: hash }, '', hash);
    if (kind === 'part') showPart(id);
    else showList();
    sheet.hidden = false;
    stage.classList.add('sheet-open');
    partsButton.setAttribute('aria-expanded', 'true');
    if (!wasOpen) setSheetSize(sheetDocked() ? 'half' : sheet.dataset.size === 'peek' ? 'half' : sheet.dataset.size);
    else applySheetOffset();
    el(kind === 'part' ? 'sheet-title' : 'list-title').focus({ preventScroll: true });
    explore.sheet = { kind, id: id ?? null };
  }

  function hideSheet() {
    if (sheet.hidden) return;
    sheet.hidden = true;
    stage.classList.remove('sheet-open');
    partsButton.setAttribute('aria-expanded', 'false');
    const hadPart = explore.selected;
    explore.selected = null;
    setHighlight(null);
    applySheetOffset();
    if (hadPart) flyToShip();
    explore.sheet = null;
    const back = opener?.isConnected && !sheet.contains(opener) ? opener : canvas;
    opener = null;
    back.focus({ preventScroll: true });
  }

  function closeSheet() {
    if (history.state?.explore) history.back();
    else {
      history.replaceState(null, '', location.pathname + location.search);
      hideSheet();
    }
  }

  function selectPart(id, { push = true, from = null } = {}) {
    if (!partById.has(id)) return;
    setHighlight(id);
    openSheet('part', id, { push, from });
    framePart(id);
    explore.selected = id;
  }

  function openFromHash({ push = false } = {}) {
    const part = /^#part=(\w+)/.exec(location.hash)?.[1];
    if (part && partById.has(part)) selectPart(part, { push });
    else if (location.hash === '#parts') { setHighlight(null); explore.selected = null; openSheet('list', null, { push }); }
    else hideSheet();
  }

  addEventListener('popstate', () => { if (parts) openFromHash(); });

  let press = null;
  canvas.addEventListener('pointerdown', (event) => {
    press = press ? { ...press, multi: true } : { id: event.pointerId, x: event.clientX, y: event.clientY, t: performance.now(), multi: false };
  });
  let tapAt = null;
  canvas.addEventListener('pointerup', (event) => {
    const tap = press && !press.multi && press.id === event.pointerId && performance.now() - press.t < TAP_MAX_MS
      && Math.hypot(event.clientX - press.x, event.clientY - press.y) < TAP_MAX_MOVE_PX;
    press = null;
    tapAt = tap ? [event.clientX, event.clientY] : null;
  });
  canvas.addEventListener('click', () => {
    const at = tapAt;
    tapAt = null;
    if (!at || !parts || !explore.model || view.wasDoubleTap()) return;
    const id = partAt(...at);
    if (id) selectPart(id, { from: canvas });
    else if (!sheet.hidden) closeSheet();
  });
  canvas.addEventListener('pointercancel', () => { press = null; });

  partsButton.addEventListener('click', () => {
    if (!parts) return;
    if (!sheet.hidden && !el('list-view').hidden) closeSheet();
    else openSheet('list', null, { from: partsButton });
  });
  el('list-all').addEventListener('click', () => showList(true));
  el('part-list').addEventListener('click', () => { explore.selected = null; setHighlight(null); openSheet('list', null); showList(true); });
  el('sheet-close').addEventListener('click', closeSheet);
  el('sheet-grip').addEventListener('click', () => setSheetSize(SHEET_SIZES[(SHEET_SIZES.indexOf(sheet.dataset.size) + 1) % SHEET_SIZES.length]));
  let grip = null;
  el('sheet-grip').addEventListener('pointerdown', (event) => { grip = { y: event.clientY }; });
  addEventListener('pointerup', (event) => {
    if (!grip) return;
    const dy = event.clientY - grip.y;
    grip = null;
    if (Math.abs(dy) < 24) return;
    const order = ['peek', 'half', 'full'];
    const next = order[THREE.MathUtils.clamp(order.indexOf(sheet.dataset.size) + (dy < 0 ? 1 : -1), 0, 2)];
    if (dy > 0 && sheet.dataset.size === 'peek') closeSheet();
    else setSheetSize(next);
    el('sheet-grip').dataset.dragged = '1';
  });
  el('sheet-grip').addEventListener('click', (event) => {
    if (el('sheet-grip').dataset.dragged) { delete el('sheet-grip').dataset.dragged; event.stopImmediatePropagation(); }
  }, { capture: true });
  sheet.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') { event.stopPropagation(); closeSheet(); return; }
    if (event.key !== 'Tab' || sheet.dataset.size !== 'full' || sheetDocked()) return;
    const focusable = [...sheet.querySelectorAll('button, a[href], summary')].filter((e) => e.offsetParent);
    const [first, last] = [focusable[0], focusable.at(-1)];
    if (event.shiftKey && document.activeElement === first) { last.focus(); event.preventDefault(); }
    else if (!event.shiftKey && document.activeElement === last) { first.focus(); event.preventDefault(); }
  });
  el('reset-view').addEventListener('click', () => { if (shipBox) { frameShip(); wake(); } });
  dockedSheet.addEventListener('change', () => { applySheetOffset(); wake(); });


  let insides = createInsides({ insides: null });
  const fetchModel = (file, onProgress) => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(file, onProgress);

  function dress(gltf, hidden, skin, nodes) {
    gltf.scene.traverse((object) => {
      if (hidden.has(object.name)) object.visible = false;
      if (object.isMesh) for (const material of [].concat(object.material)) material.side = THREE.DoubleSide;
    });
    const dressed = patchSkins(gltf.scene, skin);
    if (nodes) tagParts(gltf, nodeParts(nodes));
    return dressed;
  }

  function takeInsides(gltf, skin) {
    dress(gltf, new Set(), skin, parts?.insides_nodes);
    explore.insidesBatches = batchStaticMeshes(gltf.scene, new Set(), BATCH_CELL_M);
    scene.add(gltf.scene);
    gltf.scene.updateMatrixWorld(true);
    pickables.push(...collectPickables(gltf.scene));
    explore.insides = gltf.scene;
    setHighlight(explore.selected);
  }

  async function load() {
    const build = await fetch('build.json', { cache: 'no-store' }).then((response) => {
      if (!response.ok) throw new Error(`build.json: HTTP ${response.status}`);
      return response.json();
    });
    applyHeroLook(THREE, renderer, scene, build.hero);
    describeCosts(build);
    const partsData = fetch(build.parts_file).then((response) => (response.ok ? response.json() : null)).catch(() => null);
    const shieldGlsl = build.shield_file && fetch(build.shield_file).then((response) => (response.ok ? response.text() : null)).catch(() => null);
    const skin = loadSkin(THREE, build.skin, '../viewer/');
    const gltf = await fetchModel(build.glb_file, (progress) => {
      status.textContent = `Loading the ship… ${Math.min(99, Math.round(100 * progress.loaded / build.glb_bytes))} %`;
    });
    const driveEffects = new Set(build.hidden_nodes);
    explore.shieldMaterials = patchShield(gltf.scene, build.shield, shieldGlsl ? await shieldGlsl : null);
    parts = await partsData;
    if (parts) partById = new Map(parts.parts.map((part) => [part.id, part]));
    explore.skinMaterials = dress(gltf, driveEffects, await skin, parts?.nodes);
    const batchStartedMs = performance.now();
    explore.batches = batchStaticMeshes(gltf.scene, driveEffects, BATCH_CELL_M);
    explore.batchMs = Math.round(performance.now() - batchStartedMs);
    scene.add(gltf.scene);
    gltf.scene.updateMatrixWorld(true);
    pickables = collectPickables(gltf.scene);
    shipBox = new THREE.Box3().setFromObject(gltf.scene);
    const skinPattern = await skin;
    insides = createInsides({ insides: build.insides, fetchModel, take: (rooms) => takeInsides(rooms, skinPattern) });
    shipRadiusM = shipBox.getSize(new THREE.Vector3()).length() / 2;
    resize();
    frameShip();
    openCameraBookmark();
    renderer.render(scene, camera);
    explore.model = gltf.scene;
    explore.renderer = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, ...renderer.info.memory };
    explore.camera = () => [...camera.position.toArray(), ...controls.target.toArray()];
    explore.parts = parts ? parts.parts.map((part) => part.id) : [];
    explore.partAt = (x, y) => partAt(x, y);
    explore.readyMs = Math.round(performance.now() - explore.startedMs);
    explore.ready = true;
    stage.classList.add('drawn');
    status.hidden = true;
    hint.hidden = false;
    partsButton.disabled = !parts;
    if (parts) openFromHash();
    wake();
  }

  load().catch((error) => fail('The ship could not be loaded here. The picture shows it, and the menu still works.', error));
}
