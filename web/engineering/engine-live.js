// The engine picture turned in 3D on request: the part geometry and the flows tools/story_engine.py wrote (engine-live.json, engine-geometry.bin).
import { createViewControls } from '../viewer/view-controls.js';

const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const DOTS_PER_FLOW = 7;
const LOOP_SECONDS = { fuel: 3, jet: 0.9, rays: 1.1, lithium: 4 };
const DOT_RADIUS_M = { fuel: 0.45, jet: 0.35, rays: 0.24, lithium: 0.6 };
const LINE_RADIUS_M = { fuel: 0.14, jet: 0.08, rays: 0.05, lithium: 0.24, thrust: 0.35 };
let shared = null;

function load(src) {
  shared ??= Promise.all([import('three'), import('three/addons/controls/OrbitControls.js'),
    fetch(`${src}engine-live.json`).then(r => r.json()), fetch(`${src}engine-geometry.bin`).then(r => r.arrayBuffer())])
    .then(([THREE, { OrbitControls }, data, buffer]) => ({ THREE, OrbitControls, data, buffer }));
  return shared;
}

function engineMeshes({ THREE, data, buffer }, mode) {
  const positions = new Float32Array(new Int16Array(buffer, 0, data.vertices * 3)).map(v => v * data.quantum);
  const indices = new Uint16Array(buffer, data.vertices * 6);
  const cut = [new THREE.Plane(new THREE.Vector3(1, 0, 0), -data.cutBehind), new THREE.Plane(new THREE.Vector3(0, -1, 0), 0),
    new THREE.Plane(new THREE.Vector3(0, 0, -1), 0)];
  const group = new THREE.Group();
  for (const [category, colour] of Object.entries(data.colours[mode])) {
    const triangles = data.parts.filter(p => p[0] === category)
      .flatMap(([, firstVertex, , firstIndex, count]) => Array.from(indices.subarray(firstIndex, firstIndex + count), i => i + firstVertex));
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geometry.setIndex(triangles);
    group.add(new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: new THREE.Color(...colour.map(c => c / 255)).convertSRGBToLinear(),
      flatShading: true, side: THREE.DoubleSide, roughness: 0.75, metalness: 0.1, clippingPlanes: cut, clipIntersection: true })));
  }
  return group;
}

function flows({ THREE, data }, mode) {
  const group = new THREE.Group();
  const moving = [];
  const glowing = (colour, opacity = 1) => new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity, depthTest: false, depthWrite: false });
  const { plasma, jet } = data.scene;
  const along = (mesh, from, to) => { mesh.rotation.z = Math.PI / 2; mesh.position.x = (from + to) / 2; return mesh; };
  group.add(along(new THREE.Mesh(new THREE.CylinderGeometry(plasma.radius, plasma.radius, plasma.to - plasma.from, 24), glowing(0xfff3fb, 0.95)), plasma.from, plasma.to));
  if (mode === 'push') {
    group.add(along(new THREE.Mesh(new THREE.CylinderGeometry(jet.radii[1], jet.radii[0], jet.from - jet.to, 32, 1, true), glowing(data.flowColours.jet, 0.16)), jet.to, jet.from));
  }
  for (const [kind, points] of data.scene.flows[mode]) {
    const path = new THREE.CurvePath();
    const corners = points.map(p => new THREE.Vector3(...p));
    corners.slice(1).forEach((corner, i) => path.add(new THREE.LineCurve3(corners[i], corner)));
    const line = new THREE.Mesh(new THREE.TubeGeometry(path, 40, LINE_RADIUS_M[kind], 6), glowing(data.flowColours[kind], 0.55));
    group.add(line);
    if (kind === 'thrust') {
      const tip = new THREE.Mesh(new THREE.ConeGeometry(1, 2.6, 16), glowing(data.flowColours.thrust));
      tip.position.copy(corners.at(-1));
      tip.rotation.z = -Math.PI / 2;
      group.add(tip);
      continue;
    }
    const dots = Array.from({ length: DOTS_PER_FLOW }, () => new THREE.Mesh(new THREE.SphereGeometry(DOT_RADIUS_M[kind], 10, 8), glowing(data.flowColours[kind])));
    group.add(...dots);
    moving.push(seconds => dots.forEach((dot, i) => dot.position.copy(path.getPointAt((seconds / LOOP_SECONDS[kind] + i / DOTS_PER_FLOW) % 1))));
  }
  group.children.forEach((child, i) => { child.renderOrder = 10 + i; });
  return { group, move: seconds => moving.forEach(step => step(seconds)) };
}

async function turn(figure) {
  const mode = figure.dataset.engine, view = figure.querySelector('.eng-view'), button = figure.querySelector('.eng-turn');
  button.disabled = true;
  button.textContent = 'Loading the 3D engine';
  const kit = await load(figure.dataset.src);
  const { THREE, OrbitControls, data } = kit;
  const canvas = document.createElement('canvas');
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', 'The engine in 3D. Drag it or use the arrow keys to turn it, Shift with an arrow key to move it, plus and minus to zoom, Home to show it whole.');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.localClippingEnabled = true;
  renderer.setClearColor(0x090c11);
  const scene = new THREE.Scene();
  const engine = engineMeshes(kit, mode);
  scene.add(engine, new THREE.HemisphereLight(0xffffff, 0x30343c, 1.5));
  const { centre, span, yaw, pitch, aspect } = data.camera;
  const camera = new THREE.OrthographicCamera(-span / 2, span / 2, span / 2 / aspect, -span / 2 / aspect, 1, 400);
  const target = new THREE.Vector3(...centre);
  const radians = THREE.MathUtils.degToRad;
  const lamp = new THREE.DirectionalLight(0xffffff, 2.2);
  scene.add(lamp, lamp.target);
  lamp.target.position.copy(target);
  const flowing = mode === 'parts' ? null : flows(kit, mode);
  if (flowing) scene.add(flowing.group);
  view.prepend(canvas);
  figure.classList.add('eng-live');
  button.hidden = true;

  const controls = new OrbitControls(camera, canvas);
  controls.minZoom = 1;
  controls.maxZoom = 8;
  const wholeEngine = () => {
    controls.target.copy(target);
    camera.position.setFromSphericalCoords(150, Math.PI / 2 - radians(pitch), radians(yaw)).add(target);
    camera.zoom = 1;
    camera.updateProjectionMatrix();
    controls.update();
  };
  wholeEngine();
  canvas.style.touchAction = 'pan-y';

  const pinned = mode === 'parts'
    ? data.groups.map(g => ({ at: new THREE.Vector3(...g.at), line: figure.querySelector(`line[data-label="${g.id}"]`), dot: figure.querySelector(`circle[data-label="${g.id}"]`) }))
    : [...figure.querySelectorAll('.eng-n')].map((badge, i) => ({ at: new THREE.Vector3(...data.scene.marks[mode][i]), badge }));
  const box = figure.querySelector('.eng-lines')?.viewBox.baseVal;
  const follow = () => {
    for (const { at, line, dot, badge } of pinned) {
      const seen = at.clone().project(camera);
      const x = (seen.x + 1) / 2, y = (1 - seen.y) / 2;
      if (badge) Object.assign(badge.style, { left: `${100 * x}%`, top: `${100 * y}%` });
      else {
        line.setAttribute('x2', x * box.width); line.setAttribute('y2', y * box.height);
        dot.setAttribute('cx', x * box.width); dot.setAttribute('cy', y * box.height);
      }
    }
  };
  let visible = true, frame = 0;
  const animated = () => flowing && !reduced.matches;
  const draw = now => {
    frame = 0;
    flowing?.move(reduced.matches ? 0 : now / 1000);
    lamp.position.copy(camera.position).add(new THREE.Vector3(-40, 60, 0));
    camera.updateMatrixWorld();
    follow();
    renderer.render(scene, camera);
    if (visible && animated()) request();
  };
  const request = () => { frame ||= requestAnimationFrame(draw); };
  new ResizeObserver(() => {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    request();
  }).observe(canvas);
  new IntersectionObserver(entries => { visible = entries.at(-1).isIntersecting; if (visible) request(); }).observe(canvas);
  controls.addEventListener('change', request);
  const engineBounds = new THREE.Box3().setFromObject(engine);
  const controlsOfView = createViewControls({ THREE, camera, controls, canvas, bounds: () => engineBounds, whole: wholeEngine, meshes: () => [engine],
    wheelNeedsFocus: true, changed: request });
  button.after(controlsOfView.controlRow());
  canvas.focus({ preventScroll: true });
}

for (const figure of document.querySelectorAll('.eng')) {
  const button = figure.querySelector('.eng-turn');
  button.hidden = false;
  button.addEventListener('click', () => turn(figure).catch(() => { button.textContent = 'This browser cannot show it in 3D'; }));
}
