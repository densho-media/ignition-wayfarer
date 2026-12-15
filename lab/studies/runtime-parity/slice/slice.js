import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const RENDER_DENSITY = 1.25, SCALE_MIN = 0.35, FPS_LOW = 24, FPS_HIGH = 45, QUALITY_WARM_S = 6, QUALITY_WINDOW_S = 2;
const LAMP_COUNT = 16, LAMP_RANGE_M = 14, LAMP_PERIOD_S = 0.25, CAMERA_LAMP = { range_m: 9, intensity: 0.35 * 4 };
const VIS_RANGE_M = 28, SMALL_MESH_RADIUS_M = 2;
const CAMERA_FOV_DEG = 75, CAMERA_NEAR_M = 0.03, CAMERA_FAR_M = 2000, CAMERA_LIFT_M = 0.15, CAMERA_CLEARANCE_M = 0.18, CAMERA_SMOOTH = 14;
const USE_REACH_M = 1.4, DOOR_OPEN_S = 1.5, DOOR_SLAB_MARGIN_M = 0.05;
const STICK_RADIUS_PX = 60, STICK_RIM = 0.9, START_PITCH_RAD = -0.12, LOOK_PX_RAD = 0.005;
const KNEE_DROP_M = 0.5, BODY_FLOAT_M = 0.01;

const t0 = performance.now();
const S = window.__slice = { ready: false, ready_ms: null, load_ms: null, control_ms: null, error: null, scale: 1, fps: null, info: null, walk: null, doors: {}, use: null };
const $ = (id) => document.getElementById(id);

const dpr = window.devicePixelRatio || 1;
const scaleCap = Math.min(1, Math.max(SCALE_MIN, RENDER_DENSITY / dpr));
let scale = scaleCap;
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(dpr * scale);
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.AgXToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.prepend(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x05080d);
scene.add(new THREE.AmbientLight(0xb6c8dc, 0.18 * Math.PI));
const sun = new THREE.DirectionalLight(0xffffff, 0.35 * Math.PI);
sun.position.set(Math.sin(0.8), Math.sin(0.6), Math.cos(0.8));
scene.add(sun);
const camera = new THREE.PerspectiveCamera(CAMERA_FOV_DEG, innerWidth / innerHeight, CAMERA_NEAR_M, CAMERA_FAR_M);
const cameraLamp = new THREE.PointLight(0xffffff, CAMERA_LAMP.intensity, CAMERA_LAMP.range_m, 2);
camera.add(cameraLamp);
scene.add(camera);
const lamps = Array.from({ length: LAMP_COUNT }, () => { const l = new THREE.PointLight(0xffffff, 0, 1, 2); scene.add(l); return l; });

addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});

const fromBlender = (v) => new THREE.Vector3(v[0], v[2], -v[1]);
const X_AXIS = new THREE.Vector3(1, 0, 0);

class OrientedBox {
  constructor(centre, axes, half) {
    this.c = centre;
    this.ax = axes.map((a) => a.clone().normalize());
    this.h = half;
    this.enabled = true;
  }
  local(p) { const d = p.clone().sub(this.c); return this.ax.map((a) => d.dot(a)); }
  pushSphereOut(p, r) {
    const l = this.local(p);
    const q = l.map((v, i) => Math.max(-this.h[i], Math.min(this.h[i], v)));
    const d = l.map((v, i) => v - q[i]);
    const dist = Math.hypot(...d);
    if (dist >= r) return false;
    if (dist > 1e-6) {
      const k = (r - dist) / dist;
      d.forEach((v, i) => p.addScaledVector(this.ax[i], v * k));
      return true;
    }
    let best = 0, depth = Infinity;
    l.forEach((v, i) => { const e = this.h[i] - Math.abs(v) + r; if (e < depth) { depth = e; best = i; } });
    p.addScaledVector(this.ax[best], Math.sign(l[best] || 1) * depth);
    return true;
  }
  rayHit(o, dir, maxT) {
    const lo = this.local(o), ld = this.ax.map((a) => dir.dot(a));
    let t0 = 0, t1 = maxT;
    for (let i = 0; i < 3; i++) {
      if (Math.abs(ld[i]) < 1e-9) { if (Math.abs(lo[i]) > this.h[i]) return null; continue; }
      let a = (-this.h[i] - lo[i]) / ld[i], b = (this.h[i] - lo[i]) / ld[i];
      if (a > b) [a, b] = [b, a];
      t0 = Math.max(t0, a); t1 = Math.min(t1, b);
      if (t0 > t1) return null;
    }
    return t0;
  }
}

class RingDeck {
  constructor(stage) {
    this.cx = stage.centre_x_m;
    this.phase = stage.phase_rad;
    this.bodyRadius = stage.body_radius_m;
    this.bodyHeight = stage.body_height_m;
    this.roomFloorRadius = Math.hypot(stage.circuit_m[0][1], stage.circuit_m[0][2]);
    this.segments = stage.segments;
    this.boxes = stage.boxes.map((b) => new OrientedBox(fromBlender(b.centre_m), b.axes.map(fromBlender), b.half_m));
  }
  cylinder(p) { return { u: p.x - this.cx, r: Math.hypot(p.y, p.z), t: Math.atan2(p.y, -p.z) - this.phase }; }
  at(u, r, t) { const a = t + this.phase; return new THREE.Vector3(this.cx + u, r * Math.sin(a), -r * Math.cos(a)); }
  up(p) { return new THREE.Vector3(0, -p.y, -p.z).normalize(); }
  tangent(p) { return this.up(p).cross(X_AXIS).normalize(); }
  segmentAt(t) {
    const wrap = (x, from) => { let v = x; while (v < from) v += 2 * Math.PI; while (v >= from + 2 * Math.PI) v -= 2 * Math.PI; return v; };
    return this.segments.filter((s) => wrap(t, s.t_rad[0]) <= s.t_rad[1]);
  }
  centreRadius(t) {
    const segs = this.segmentAt(t);
    const floor = segs.length ? Math.max(...segs.map((s) => s.r_m[1])) : this.roomFloorRadius;
    return floor - this.bodyHeight / 2 - BODY_FLOAT_M;
  }
  settle(p, doors) {
    const knee = () => p.clone().addScaledVector(this.up(p), -KNEE_DROP_M);
    for (let pass = 0; pass < 3; pass++) {
      for (const box of [...this.boxes, ...doors.filter((d) => d.box.enabled).map((d) => d.box)]) {
        box.pushSphereOut(p, this.bodyRadius);
        const k = knee();
        if (box.pushSphereOut(k, this.bodyRadius)) p.add(k.sub(knee()));
      }
      const c = this.cylinder(p);
      const segs = this.segmentAt(c.t);
      if (segs.length) {
        const u0 = Math.min(...segs.map((s) => s.u_m[0])) + this.bodyRadius, u1 = Math.max(...segs.map((s) => s.u_m[1])) - this.bodyRadius;
        c.u = Math.max(u0, Math.min(u1, c.u));
      }
      p.copy(this.at(c.u, this.centreRadius(c.t), c.t));
    }
    return p;
  }
  cameraReach(from, dir, maxT, doors) {
    let t = maxT;
    for (const box of [...this.boxes, ...doors.filter((d) => d.box.enabled).map((d) => d.box)]) {
      const h = box.rayHit(from, dir, t);
      if (h !== null && h < t) t = h;
    }
    return t;
  }
}

class Door {
  constructor(rec, leaf) {
    this.id = rec.id;
    this.travel = rec.travel_m;
    this.leaf = leaf;
    this.rest = leaf ? leaf.position.clone() : null;
    this.box = new OrientedBox(fromBlender(rec.centre_m), rec.axes.map(fromBlender),
      [rec.half_m[0] + DOOR_SLAB_MARGIN_M, rec.half_m[1] + DOOR_SLAB_MARGIN_M, rec.half_m[2]]);
    this.value = 0;
    this.target = 0;
  }
  step(dt) {
    const v = this.value + Math.sign(this.target - this.value) * dt / DOOR_OPEN_S;
    this.value = this.target > this.value ? Math.min(this.target, v) : Math.max(this.target, v);
    if (this.leaf) this.leaf.position.set(this.rest.x - this.travel * this.value, this.rest.y, this.rest.z);
    this.box.enabled = this.value < 0.999;
  }
}

class Gait {
  constructor(model, clips, loco) {
    this.loco = loco;
    this.mixer = new THREE.AnimationMixer(model);
    this.actions = {};
    for (const name of ['idle', 'walk', 'run']) {
      const clip = clips.find((c) => c.name === name);
      if (!clip) continue;
      const a = this.mixer.clipAction(clip);
      a.play();
      a.setEffectiveWeight(name === 'idle' ? 1 : 0);
      this.actions[name] = a;
    }
    this.clip = 'idle';
  }
  update(dt, speed) {
    const { walk_speed_m_s: walk, run_speed_m_s: run, walk_run_from_m_s: from, walk_run_to_m_s: to } = this.loco;
    const move = Math.min(1, speed / (walk * 0.5));
    const runShare = Math.max(0, Math.min(1, (speed - from) / (to - from)));
    const w = { idle: 1 - move, walk: move * (1 - runShare), run: move * runShare };
    for (const [n, a] of Object.entries(this.actions)) a.setEffectiveWeight(w[n]);
    if (this.actions.walk) this.actions.walk.setEffectiveTimeScale(Math.max(0.3, speed / walk));
    if (this.actions.run) this.actions.run.setEffectiveTimeScale(Math.max(0.3, speed / run));
    this.clip = Object.entries(w).sort((a, b) => b[1] - a[1])[0][0];
    this.mixer.update(dt);
  }
}

const input = { stick: null, look: null, move: new THREE.Vector2(), lookDelta: new THREE.Vector2(), usePressed: false };
function bindTouch(useButton) {
  const el = renderer.domElement;
  const knob = $('knob');
  const firstControl = () => { if (S.control_ms === null && S.ready) S.control_ms = Math.round(performance.now() - t0); };
  el.addEventListener('pointerdown', (e) => {
    firstControl();
    if (e.clientX < innerWidth / 2 && !input.stick) input.stick = { id: e.pointerId, x: e.clientX, y: e.clientY };
    else if (!input.look) input.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
  });
  el.addEventListener('pointermove', (e) => {
    if (input.stick && e.pointerId === input.stick.id) {
      const v = new THREE.Vector2(e.clientX - input.stick.x, input.stick.y - e.clientY).divideScalar(STICK_RADIUS_PX);
      if (v.length() > 1) v.normalize();
      input.move.copy(v);
      knob.style.transform = `translate(${v.x * 30}px, ${-v.y * 30}px)`;
    }
    if (input.look && e.pointerId === input.look.id) {
      input.lookDelta.x += (e.clientX - input.look.x) * LOOK_PX_RAD;
      input.lookDelta.y += (e.clientY - input.look.y) * LOOK_PX_RAD;
      input.look.x = e.clientX; input.look.y = e.clientY;
    }
  });
  const end = (e) => {
    if (input.stick && e.pointerId === input.stick.id) { input.stick = null; input.move.set(0, 0); knob.style.transform = ''; }
    if (input.look && e.pointerId === input.look.id) input.look = null;
  };
  el.addEventListener('pointerup', end);
  el.addEventListener('pointercancel', end);
  useButton.addEventListener('pointerdown', (e) => { e.stopPropagation(); firstControl(); input.usePressed = true; });
}

function drawMap(ctx, deck, body, doors) {
  const w = ctx.canvas.width, c = w / 2, r = w * 0.38;
  ctx.clearRect(0, 0, w, w);
  ctx.strokeStyle = '#7fb0d0'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(c, c, r, 0, 2 * Math.PI); ctx.stroke();
  for (const d of doors) {
    const a = deck.cylinder(d.box.c).t + deck.phase;
    ctx.fillStyle = d.value > 0.999 ? '#3ec46d' : '#e8453c';
    ctx.beginPath(); ctx.arc(c + r * Math.sin(a), c - r * Math.cos(a), 4, 0, 2 * Math.PI); ctx.fill();
  }
  const a = deck.cylinder(body).t + deck.phase;
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(c + r * Math.sin(a), c - r * Math.cos(a), 6, 0, 2 * Math.PI); ctx.fill();
}

function visibilityLayer(root) {
  const small = [];
  const box = new THREE.Box3(), sphere = new THREE.Sphere();
  root.traverse((o) => {
    if (!o.isMesh) return;
    box.setFromObject(o).getBoundingSphere(sphere);
    if (sphere.radius < SMALL_MESH_RADIUS_M) small.push({ o, c: sphere.center.clone(), r: sphere.radius });
  });
  return (eye) => { for (const m of small) m.o.visible = m.c.distanceTo(eye) < VIS_RANGE_M + m.r; };
}

function lampUpdater(emitters) {
  return (eye) => {
    const near = emitters.map((em) => [em.p.distanceTo(eye), em]).filter(([d]) => d < LAMP_RANGE_M).sort((a, b) => a[0] - b[0]);
    lamps.forEach((l, i) => {
      const em = near[i] && near[i][1];
      if (!em) { l.intensity = 0; return; }
      l.position.copy(em.p); l.color.setRGB(...em.c); l.distance = em.range; l.intensity = em.energy;
    });
  };
}

async function json(url) { const r = await fetch(url); if (!r.ok) throw new Error(`${url} ${r.status}`); return r.json(); }

async function main() {
  const [stage, lights] = await Promise.all([json('assets/ring.json'), json('assets/lights.json')]);
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [ship, person] = await Promise.all([loader.loadAsync('assets/docked-meshopt.glb'), loader.loadAsync('assets/newcomer.glb')]);
  S.load_ms = Math.round(performance.now() - t0);
  scene.add(ship.scene);
  ship.scene.updateMatrixWorld(true);
  const showNear = visibilityLayer(ship.scene);
  const placeLamps = lampUpdater(lights.map((l) => ({ p: new THREE.Vector3(...l.p), c: l.c, range: l.range, energy: l.energy })));

  const deck = new RingDeck(stage);
  const doors = stage.doors.map((d) => new Door(d, d.leaf_node ? ship.scene.getObjectByName(d.leaf_node) : null));
  S.missing_leaves = doors.filter((d) => !d.leaf).map((d) => d.id);
  const loco = stage.locomotion;

  const mouth = fromBlender(stage.landing_m[1]);
  const mouthT = deck.cylinder(mouth).t;
  const body = deck.at(mouth.x - deck.cx, deck.centreRadius(mouthT), mouthT);
  let heading = deck.up(body).cross(X_AXIS).normalize();
  const look = { along: 1, across: 0, pitch: START_PITCH_RAD };
  const lookDir = (p) => {
    const up = deck.up(p), fwd = deck.tangent(p).multiplyScalar(look.along).addScaledVector(X_AXIS, look.across).normalize();
    return fwd.multiplyScalar(Math.cos(look.pitch)).addScaledVector(up, Math.sin(look.pitch)).normalize();
  };

  const character = person.scene;
  scene.add(character);
  const gait = new Gait(character, person.animations, loco);
  const cameraTarget = new THREE.Vector3();
  let cameraPrimed = false;

  const useButton = $('use');
  bindTouch(useButton);
  const mapCtx = $('map').getContext('2d');
  $('goal').textContent = 'Ring A, Wayfarer in COAST: the rings turn at 4 rpm and the deck presses up at about 0.50 g. Walk along the circuit; doors open with Use.';

  const doorInReach = () => {
    let best = null, bestD = USE_REACH_M;
    for (const d of doors) { const dist = body.distanceTo(d.box.c); if (dist < bestD) { bestD = dist; best = d; } }
    return best;
  };

  let lampT = LAMP_PERIOD_S, fpsT = 0, fpsN = 0, warm = 0, last = performance.now(), recordT = 0, speed = 0;
  const step = (now) => {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    warm += dt;

    if (input.lookDelta.lengthSq()) {
      const yaw = -input.lookDelta.x, ca = Math.cos(yaw), sa = Math.sin(yaw);
      [look.along, look.across] = [look.along * ca - look.across * sa, look.along * sa + look.across * ca];
      look.pitch = Math.max(-1.45, Math.min(1.45, look.pitch - input.lookDelta.y));
      input.lookDelta.set(0, 0);
    }
    const up = deck.up(body);
    const viewFwd = lookDir(body);
    const flatFwd = viewFwd.clone().addScaledVector(up, -viewFwd.dot(up)).normalize();
    const right = flatFwd.clone().cross(up).normalize();
    const stick = input.move.length();
    const want = flatFwd.clone().multiplyScalar(input.move.y).addScaledVector(right, input.move.x);
    const target = stick > STICK_RIM ? loco.run_speed_m_s : stick * loco.walk_speed_m_s;
    const before = body.clone();
    if (want.lengthSq() > 1e-6) {
      want.normalize();
      const ang = Math.atan2(heading.clone().cross(want).dot(up), heading.dot(want));
      const lim = THREE.MathUtils.degToRad(loco.turn_rate_deg_s) * dt;
      heading.applyAxisAngle(up, Math.max(-lim, Math.min(lim, ang))).normalize();
      body.addScaledVector(want, target * dt);
    }
    deck.settle(body, doors);
    const newUp = deck.up(body);
    heading.addScaledVector(newUp, -heading.dot(newUp)).normalize();
    speed = body.distanceTo(before) / Math.max(dt, 1e-6);

    if (input.usePressed) {
      input.usePressed = false;
      const d = doorInReach();
      if (d) d.target = d.target < 1 ? 1 : 0;
    }
    for (const d of doors) d.step(dt);
    const reach = doorInReach();
    useButton.hidden = !reach;
    if (reach) useButton.textContent = `Use · ${reach.target > 0 ? 'close' : 'open'} door`;
    S.use = reach ? reach.id : null;
    $('hint').textContent = reach ? `Use  ${reach.target > 0 ? 'close' : 'open'} door ${reach.id.replace('CIRC.', '')} · View  view` : 'View  view';

    character.position.copy(body).addScaledVector(newUp, -deck.bodyHeight / 2);
    const basis = new THREE.Matrix4().makeBasis(newUp.clone().cross(heading).normalize(), newUp, heading);
    character.quaternion.setFromRotationMatrix(basis);
    gait.update(dt, speed);

    const followAt = body.clone().addScaledVector(newUp, loco.camera_height_m);
    if (!cameraPrimed || cameraTarget.distanceTo(followAt) > 3) { cameraTarget.copy(followAt); cameraPrimed = true; }
    cameraTarget.lerp(followAt, 1 - Math.exp(-dt * CAMERA_SMOOTH));
    const view = lookDir(body);
    const behind = view.clone().negate().multiplyScalar(loco.camera_distance_m).addScaledVector(newUp, CAMERA_LIFT_M);
    const dir = behind.clone().normalize();
    const free = deck.cameraReach(cameraTarget, dir, behind.length(), doors);
    const dist = Math.max(0, free - (free < behind.length() ? CAMERA_CLEARANCE_M : 0));
    camera.position.copy(cameraTarget).addScaledVector(dir, dist);
    camera.up.copy(newUp);
    camera.lookAt(cameraTarget);
    character.visible = dist >= 0.6;

    showNear(camera.position);
    lampT += dt;
    if (lampT >= LAMP_PERIOD_S) { lampT = 0; placeLamps(camera.position); drawMap(mapCtx, deck, body, doors); }

    if (warm >= QUALITY_WARM_S) {
      fpsT += dt; fpsN++;
      if (fpsT >= QUALITY_WINDOW_S) {
        const fps = fpsN / fpsT; fpsT = 0; fpsN = 0;
        const was = scale;
        if (fps < FPS_LOW && scale > SCALE_MIN + 1e-3) scale = Math.max(SCALE_MIN, scale * 0.85);
        else if (fps > FPS_HIGH && scale < scaleCap - 1e-3) scale = Math.min(scaleCap, scale / 0.9);
        if (scale !== was) { renderer.setPixelRatio(dpr * scale); renderer.setSize(innerWidth, innerHeight); }
        S.fps = fps;
      }
    }
    S.scale = scale;

    renderer.render(scene, camera);
    recordT += dt;
    if (recordT >= 1) {
      recordT = 0;
      const i = renderer.info;
      S.info = { calls: i.render.calls, triangles: i.render.triangles, geometries: i.memory.geometries, textures: i.memory.textures, programs: i.programs.length };
      S.walk = { x: +body.x.toFixed(2), y: +body.y.toFixed(2), z: +body.z.toFixed(2), speed: +speed.toFixed(2), clip: gait.clip, zone: 'RING_A' };
      S.doors = Object.fromEntries(doors.map((d) => [d.id, +d.value.toFixed(2)]));
      S.buttons = [...document.querySelectorAll('.btn[data-id]')].filter((b) => !b.hidden).map((b) => {
        const r = b.getBoundingClientRect();
        return [b.dataset.id, b.textContent, [r.x, r.y, r.width, r.height]];
      });
      $('stats').textContent = `${S.info.calls} calls · ${(S.info.triangles / 1000).toFixed(0)} k tris · scale ${scale.toFixed(2)} · ${(S.fps || 0).toFixed(1)} fps`;
    }
    requestAnimationFrame(step);
  };

  placeLamps(body);
  renderer.compile(scene, camera);
  S.ready = true;
  S.ready_ms = Math.round(performance.now() - t0);
  requestAnimationFrame((n) => { last = n; step(n); });
}

main().catch((e) => { S.error = String((e && e.stack) || e); $('goal').textContent = `error: ${S.error}`; });
