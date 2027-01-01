// The Equipment page: the task filter, one window per machine (its address is the machine's name) and the 3D model that shows it at work.
import { createViewControls } from '../viewer/view-controls.js';

const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const FIRST_VIEW = { azimuth: Math.PI / 5, polar: Math.PI / 2.7 };
const FRAME_MARGIN = 1.02;
const SWEEP_SAMPLES = 10;
let kit = null, stage = null;

function loadKit() {
  kit ??= Promise.all([import('three'), import('three/addons/controls/OrbitControls.js'), import('three/addons/loaders/GLTFLoader.js'),
    import('three/addons/loaders/DRACOLoader.js'), import('three/addons/environments/RoomEnvironment.js')])
    .then(modules => Object.assign({}, { THREE: modules[0] }, ...modules.slice(1)));
  kit.catch(() => { kit = null; });
  return kit;
}

async function loadMachine({ GLTFLoader, DRACOLoader }, address) {
  const draco = new DRACOLoader().setDecoderPath('../viewer/vendor/three/draco/');
  try { return await new GLTFLoader().setDRACOLoader(draco).loadAsync(address); } finally { draco.dispose(); }
}

function light(THREE, RoomEnvironment, renderer, scene) {
  const room = new THREE.PMREMGenerator(renderer);
  scene.environment = room.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.35;
  room.dispose();
  const key = new THREE.DirectionalLight(0xffe9cf, 2.5), rim = new THREE.DirectionalLight(0xa9c8ff, 1.8);
  key.position.set(3, 4, 2);
  rim.position.set(-3, 2, -4);
  scene.add(key, rim);
}

function openStage(modules, gltf, box) {
  const { THREE, OrbitControls, RoomEnvironment } = modules;
  const canvas = document.createElement('canvas');
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', `${box.querySelector('img').alt} in 3D. Drag it or use the arrow keys to turn it, plus and minus to zoom, Home to show it whole.`);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setClearColor(0x05070b);
  renderer.toneMapping = THREE.AgXToneMapping;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.01, 60), controls = new OrbitControls(camera, canvas);
  light(THREE, RoomEnvironment, renderer, scene);
  scene.add(gltf.scene);
  const rails = [], machine = new THREE.Box3();
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(part => {
    if (!part.isMesh) return;
    let named = part;
    while (named && !named.name.includes('FIXTURE_RAIL')) named = named.parent;
    if (named) rails.push(part); else machine.expandByObject(part);
  });
  const parts = [];
  gltf.scene.traverse(part => { if (part.isMesh && !rails.includes(part)) parts.push(part); });
  const radiusOf = box => box.getSize(new THREE.Vector3()).length() / 2, radius = radiusOf(machine);
  controls.minDistance = radius * 0.8;
  controls.maxDistance = radius * 12;
  let shown = machine;
  const lookFrom = direction => {
    const half = THREE.MathUtils.degToRad(camera.fov / 2), narrow = Math.min(half, Math.atan(Math.tan(half) * camera.aspect));
    shown.getCenter(controls.target);
    camera.position.copy(controls.target).addScaledVector(direction, FRAME_MARGIN * radiusOf(shown) / Math.sin(narrow));
    controls.update();
  };
  const whole = () => lookFrom(new THREE.Vector3().setFromSphericalCoords(1, FIRST_VIEW.polar, FIRST_VIEW.azimuth));

  const mixer = new THREE.AnimationMixer(gltf.scene), clock = new THREE.Clock();
  let playing = null, frame = 0, closed = false;
  const sweeps = new Map();
  const sweepOf = (clip, action) => {
    if (!sweeps.has(clip.name)) {
      const box = machine.clone(), pose = new THREE.Box3();
      for (let i = 0; i <= SWEEP_SAMPLES; i++) {
        action.time = clip.duration * i / SWEEP_SAMPLES;
        mixer.update(0);
        gltf.scene.updateMatrixWorld(true);
        for (const part of parts) box.union(pose.copy(part.geometry.boundingBox).applyMatrix4(part.matrixWorld));
      }
      sweeps.set(clip.name, box);
    }
    return sweeps.get(clip.name);
  };
  const request = () => { if (!closed) frame ||= requestAnimationFrame(draw); };
  function draw() {
    frame = 0;
    const step = Math.min(clock.getDelta(), 0.1);
    if (playing) mixer.update(step);
    renderer.render(scene, camera);
    if (playing && !document.hidden) request();
  }
  const fit = () => {
    if (!box.clientWidth) return;
    const first = !canvas.dataset.sized;
    canvas.dataset.sized = 'yes';
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(box.clientWidth, box.clientHeight, false);
    camera.aspect = box.clientWidth / box.clientHeight;
    camera.updateProjectionMatrix();
    if (first) whole();
    request();
  };
  const sizes = new ResizeObserver(fit);
  document.addEventListener('visibilitychange', request);
  controls.addEventListener('change', request);
  const reach = machine.clone().expandByScalar(radius * 2);
  box.append(canvas);
  fit();
  sizes.observe(box);
  const viewControls = createViewControls({ THREE, camera, controls, canvas, bounds: () => reach, whole, meshes: () => [gltf.scene], changed: request });
  const row = viewControls.controlRow();
  box.append(row);

  return {
    box,
    play(name, ended) {
      mixer.stopAllAction();
      playing = null;
      const clip = gltf.animations.find(a => a.name === name);
      if (!clip) return request();
      const action = mixer.clipAction(clip).setLoop(THREE.LoopOnce);
      action.clampWhenFinished = true;
      action.play();
      shown = sweepOf(clip, action);
      lookFrom(camera.position.clone().sub(controls.target).normalize());
      action.reset();
      if (reduced.matches) { mixer.setTime(clip.duration / 2); ended(); return request(); }
      playing = action;
      mixer.addEventListener('finished', function done() { mixer.removeEventListener('finished', done); playing = null; ended(); });
      clock.getDelta();
      request();
    },
    close() {
      closed = true;
      cancelAnimationFrame(frame);
      sizes.disconnect();
      document.removeEventListener('visibilitychange', request);
      controls.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      canvas.remove();
      row.remove();
    },
  };
}

async function turn(machine) {
  const box = machine.querySelector('.robot-stage'), button = box.querySelector('.robot-turn'), says = box.querySelector('.robot-says');
  if (stage?.box === box) return stage;
  button.hidden = true;
  says.textContent = 'Loading the 3D model';
  try {
    const modules = await loadKit(), gltf = await loadMachine(modules, box.dataset.model);
    if (!machine.open) return null;
    if (stage?.box === box) return stage;
    stage?.close();
    stage = openStage(modules, gltf, box);
    return stage;
  } catch (reason) {
    console.error(reason);
    says.textContent = 'This browser cannot show it in 3D.';
    return null;
  } finally {
    if (stage?.box === box) says.textContent = '';
    else if (!machine.open) { says.textContent = ''; button.hidden = false; }
  }
}

async function show(machine, chosen) {
  const jobs = machine.querySelectorAll('[data-action]');
  for (const job of jobs) job.setAttribute('aria-pressed', job === chosen);
  const live = await turn(machine);
  if (chosen.getAttribute('aria-pressed') !== 'true') return;
  if (live) live.play(chosen.dataset.action, () => chosen.setAttribute('aria-pressed', 'false'));
  else chosen.setAttribute('aria-pressed', 'false');
}

const windows = [...document.querySelectorAll('.robot-window')];
function leave(machine) {
  if (stage?.box.parentElement === machine) { stage.close(); stage = null; }
  machine.querySelector('.robot-turn').hidden = false;
  machine.querySelector('.robot-says').textContent = '';
  for (const job of machine.querySelectorAll('[data-action]')) job.setAttribute('aria-pressed', 'false');
}
function follow() {
  const wanted = windows.find(w => `#${w.id}` === location.hash);
  for (const machine of windows) if (machine !== wanted && machine.open) { machine.dataset.moving = 'yes'; machine.close(); delete machine.dataset.moving; leave(machine); }
  if (wanted && !wanted.open) { wanted.showModal(); wanted.querySelector('.robot-about').scrollTop = 0; }
}
for (const machine of windows) {
  machine.addEventListener('cancel', event => { event.preventDefault(); machine.close(); });
  machine.addEventListener('close', () => {
    if (location.hash !== `#${machine.id}`) return;
    leave(machine);
    history.replaceState(null, '', location.pathname + location.search);
    document.querySelector(`.robot a[href="#${machine.id}"]`)?.focus({ preventScroll: true });
  });
  machine.addEventListener('click', event => {
    const chosen = event.target.closest('[data-action], [data-close], .robot-turn, .robot-nav a');
    if (event.target === machine || chosen?.matches('[data-close]')) return machine.close();
    if (chosen?.matches('.robot-nav a')) { event.preventDefault(); history.replaceState(null, '', chosen.hash); return follow(); }
    if (chosen?.matches('.robot-turn')) return turn(machine).then(live => live?.box.querySelector('canvas').focus({ preventScroll: true }));
    if (chosen) show(machine, chosen);
  });
}
addEventListener('hashchange', follow);
follow();

const filters = document.querySelector('.robot-tasks');
filters.hidden = false;
filters.addEventListener('click', event => {
  const chosen = event.target.closest('button');
  if (!chosen) return;
  for (const button of filters.children) button.setAttribute('aria-pressed', button === chosen);
  for (const card of document.querySelectorAll('.robot')) card.hidden = !!chosen.dataset.task && !card.dataset.tasks.split(' ').includes(chosen.dataset.task);
});
