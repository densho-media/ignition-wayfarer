// Luna Yard fabrication workcell (#175, program #172): a schematic, not an engineering model. The host passes its own three.js and drives
// seek(); nothing here starts a renderer, a clock or a download. Metres, +x along the rails, +y up, y = 0 at the bottom of the bounds.

export const OPERATIONS = [
  { id: 'metal', label: 'Metal deposition', material: 'Metal wire',
    caption: 'An electron beam melts wire into a frame, one pass on top of the last.' },
  { id: 'composite', label: 'Composite lay-up', material: 'Fibre tape',
    caption: 'A heated roller presses tape onto a curved tool, ply by ply, each ply in a new direction.' },
  { id: 'coating', label: 'Refractory coating', material: 'Ceramic powder',
    caption: 'A plasma torch sprays a ceramic layer from a fixed distance, first lengthwise, then across.' },
];

export const DISCLOSURES = [
  'Illustrative workcell: its layout, speeds and layer thickness are simulated and enlarged so each pass can be seen.',
  'Three separate representative samples. No ship part goes through all three processes, and none of the samples is the Brow fixture.',
  'Yard-made primary structure still needs inspection and qualification before it carries load.',
];

export const SUGGESTED_BOUNDS = { min: [-13, 0, -5], max: [13, 7.6, 5] };
export const MINIMUM_SIZE_M = [18.2, 7.6, 8];

const RAIL_TOP_M = 0.8, TABLE_TOP_M = 1.3, BEAM_M = 5.6;
const PALLET_M = [3.0, 0.12, 2.6];
const TOOL_REACH_M = 0.85, SPRAY_STANDOFF_M = 0.28;
const PIVOT_TRAVEL_M = 4.35, PIVOT_DOCKED_M = 3.6;
const DOCK_SLOT_X_M = { metal: -1.05, composite: 0, coating: 1.05 };
const GRIP_ABOVE_PALLET_M = 1.1, GRIP_TRAVEL_M = 4.75;
const STORE_SLOT_M = { metal: 3.2, composite: 2.05, coating: 1.0 };
const PROCESS_HALF_LENGTH_M = 2.0, HANDLER_HALF_LENGTH_M = 0.55;
const GAPS_M = { parkToMetal: 3.0, betweenStations: 3.8, coatingToStore: 3.4 };
const END_ROOM_M = { park: 2.3, store: 1.9 };
const WHEEL_RADIUS_M = 0.16;

const METAL = { passes: 6, beadWidth: 0.11, beadHeight: 0.08, plateTop: 0.05 };
const COMPOSITE = { radius: 1.3, crown: 0.52, length: 2.2, arc: 1.7, tapeWidth: 0.2, tapeGap: 0.008, plyThickness: 0.008, plyInset: 0.05,
                    headings: [0, -Math.PI / 4, Math.PI / 2] };
const COATING = { radius: 5, crown: 0.3, length: 2.2, arc: 1.7, pitch: 0.2, overrun: 0.12 };

const clamp01 = x => Math.min(1, Math.max(0, x));
const ease = x => x * x * (3 - 2 * x);
const mix = (a, b, k) => a + (b - a) * k;

// ---- tool paths ---------------------------------------------------------------------------------------------------------------------
// A stroke is a polyline of {p, n}: the point the tool acts on and the surface normal there. Between strokes the tool lifts off and hops.

const flat = (x, y, z) => ({ p: [x, y, z], n: [0, 1, 0] });
const onCylinder = ({ radius, crown }, x, s, raise = 0) => {
  const a = s / radius, c = Math.cos(a), k = Math.sin(a);
  return { p: [x, crown - radius + (radius + raise) * c, (radius + raise) * k], n: [0, c, k] };
};

function divide(a, b, step, at) {
  const n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / step));
  return Array.from({ length: n + 1 }, (_, i) => at(mix(a[0], b[0], i / n), mix(a[1], b[1], i / n)));
}

function metalStrokes() {
  const hx = 1.05, hz = 0.72, r = 0.25, strokes = [];
  const outline = [];
  for (const [cx, cz, from] of [[hx - r, -hz + r, -90], [hx - r, hz - r, 0], [-hx + r, hz - r, 90], [-hx + r, -hz + r, 180]])
    for (let i = 0; i <= 6; i++) {
      const a = (from + i * 15) * Math.PI / 180;
      outline.push([cx + r * Math.cos(a), cz + r * Math.sin(a)]);
    }
  outline.push(outline[0]);
  const web = [[-0.72, -hz], [0, hz], [0.72, -hz]];
  for (let pass = 0; pass < METAL.passes; pass++) {
    const y = METAL.plateTop + (pass + 1) * METAL.beadHeight;
    for (const line of [outline, pass % 2 ? [...web].reverse() : web]) {
      const points = [];
      for (let i = 1; i < line.length; i++) points.push(...divide(line[i - 1], line[i], 0.05, (x, z) => flat(x, y, z)).slice(i > 1 ? 1 : 0));
      strokes.push({ points, heading: 0, layer: pass });
    }
  }
  return strokes;
}

function clipToPanel(o, d, hx, hs) {
  let lo = -Infinity, hi = Infinity;
  for (const [q, v, h] of [[o[0], d[0], hx], [o[1], d[1], hs]]) {
    if (Math.abs(v) < 1e-9) { if (Math.abs(q) > h) return null; continue; }
    const a = (-h - q) / v, b = (h - q) / v;
    lo = Math.max(lo, Math.min(a, b));
    hi = Math.min(hi, Math.max(a, b));
  }
  return hi - lo > COMPOSITE.tapeWidth ? [lo, hi] : null;
}

function compositeStrokes() {
  const strokes = [];
  COMPOSITE.headings.forEach((heading, ply) => {
    const d = [Math.cos(heading), -Math.sin(heading)], across = [-d[1], d[0]];
    const hx = COMPOSITE.length / 2 - ply * COMPOSITE.plyInset, hs = COMPOSITE.arc / 2 - ply * COMPOSITE.plyInset;
    const reach = Math.abs(across[0]) * hx + Math.abs(across[1]) * hs, n = Math.floor(2 * reach / COMPOSITE.tapeWidth);
    for (let i = 0, laid = 0; i < n; i++) {
      const off = (i - (n - 1) / 2) * COMPOSITE.tapeWidth, o = [across[0] * off, across[1] * off];
      const span = clipToPanel(o, d, hx, hs);
      if (!span) continue;
      const [a, b] = laid++ % 2 ? [span[1], span[0]] : span;
      const raise = (ply + 1) * COMPOSITE.plyThickness;
      strokes.push({ heading, layer: ply, points: divide([o[0] + d[0] * a, o[1] + d[1] * a], [o[0] + d[0] * b, o[1] + d[1] * b], 0.06,
                                                         (x, s) => onCylinder(COMPOSITE, x, s, raise)) });
    }
  });
  return strokes;
}

function coatingStrokes() {
  const strokes = [], hx = COATING.length / 2, hs = COATING.arc / 2;
  for (const layer of [0, 1]) {
    const lanes = layer ? hx : hs, run = (layer ? hs : hx) + COATING.overrun, n = Math.round(2 * lanes / COATING.pitch);
    for (let i = 0; i < n; i++) {
      const lane = (i + 0.5) * 2 * lanes / n - lanes, a = i % 2 ? run : -run;
      const ends = layer ? [[lane, a], [lane, -a]] : [[a, lane], [-a, lane]];
      strokes.push({ heading: 0, layer, points: divide(...ends, 0.1, (x, s) => onCylinder(COATING, x, s)) });
    }
  }
  return strokes;
}

const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

function toolpath(strokes, { seconds, lift }) {
  const HOP_S = 0.45, LAYER_HOP_S = 1.1, HOP_MPS = 1.8;
  let laid = 0;
  for (const s of strokes) {
    s.start = laid;
    s.at = [0];
    for (let i = 1; i < s.points.length; i++) s.at.push(s.at[i - 1] + distance(s.points[i - 1].p, s.points[i].p));
    s.length = s.at.at(-1);
    laid += s.length;
  }
  const hops = strokes.map((s, i) => !i ? HOP_S : Math.max(s.layer === strokes[i - 1].layer ? HOP_S : LAYER_HOP_S,
    distance(strokes[i - 1].points.at(-1).p, s.points[0].p) / HOP_MPS));
  const speed = laid / (seconds - hops.reduce((a, b) => a + b, 0) - HOP_S);
  const events = [];
  let t = 0;
  const add = (kind, i, dt) => { events.push({ kind, i, t0: t, t1: t + dt }); t += dt; };
  strokes.forEach((s, i) => { add('hop', i, hops[i]); add('stroke', i, s.length / speed); });
  add('hop', strokes.length, HOP_S);
  const lifted = (q, h) => ({ p: q.p.map((v, k) => v + q.n[k] * h), n: q.n });
  const first = strokes[0], last = strokes.at(-1);

  function at(u) {
    const now = clamp01(u) * t, e = events.find(x => now <= x.t1) || events.at(-1), k = clamp01((now - e.t0) / (e.t1 - e.t0));
    if (e.kind === 'stroke') {
      const s = strokes[e.i], d = k * s.length;
      let j = 1;
      while (j < s.at.length - 1 && s.at[j] < d) j++;
      const f = clamp01((d - s.at[j - 1]) / (s.at[j] - s.at[j - 1])), a = s.points[j - 1], b = s.points[j];
      const n = a.n.map((v, c) => mix(v, b.n[c], f)), l = Math.hypot(...n);
      return { p: a.p.map((v, c) => mix(v, b.p[c], f)), n: n.map(v => v / l), heading: s.heading, working: true, laid: s.start + d, stroke: e.i, layer: s.layer };
    }
    const from = e.i ? strokes[e.i - 1] : null, to = strokes[e.i] || null, q = ease(k);
    const a = from ? from.points.at(-1) : lifted(first.points[0], lift), b = to ? to.points[0] : lifted(last.points.at(-1), lift);
    const n = a.n.map((v, c) => mix(v, b.n[c], q)), l = Math.hypot(...n), rise = from && to ? lift * Math.sin(Math.PI * k) : 0;
    const normal = n.map(v => v / l);
    return { p: a.p.map((v, c) => mix(v, b.p[c], q) + normal[c] * rise), n: normal, heading: mix((from || to).heading, (to || from).heading, q),
             working: false, laid: to ? to.start : laid, stroke: Math.min(e.i, strokes.length - 1), layer: (to || from).layer };
  }
  const uAtLayer = (layer, share) => {
    const own = events.filter(e => e.kind === 'stroke' && strokes[e.i].layer === layer), e = own[Math.min(own.length - 1, Math.floor(share * own.length))];
    return mix(e.t0, e.t1, 0.6) / t;
  };
  return { strokes, at, length: laid, seconds, uAtLayer };
}

// ---- choreography -------------------------------------------------------------------------------------------------------------------

class Track {
  constructor(pose) { this.pose = pose; this.t = 0; this.segments = []; }
  move(seconds, change = {}) {
    const from = this.pose, to = { ...from, ...change };
    this.segments.push({ t0: this.t, t1: this.t + seconds, at: k => Object.fromEntries(Object.keys(to).map(c =>
      [c, typeof to[c] === 'number' ? mix(from[c], to[c], ease(k)) : k < 1 ? from[c] : to[c]])) });
    this.pose = to;
    this.t += seconds;
    return this;
  }
  run(seconds, pose) {
    this.segments.push({ t0: this.t, t1: this.t + seconds, at: pose });
    this.pose = pose(1);
    this.t += seconds;
    return this;
  }
  waitUntil(t) { return t > this.t ? this.move(t - this.t) : this; }
  at(t) {
    const s = this.segments.find(x => t < x.t1) || this.segments.at(-1);
    return s.at(clamp01((t - s.t0) / (s.t1 - s.t0)));
  }
}

function layoutFor(size) {
  const short = size.findIndex((v, i) => v < MINIMUM_SIZE_M[i] - 1e-6);
  if (short >= 0) throw new RangeError(`The fabrication workcell needs at least ${MINIMUM_SIZE_M.join(' x ')} m, got ${size.map(v => +v.toFixed(2)).join(' x ')} m`);
  const least = GAPS_M.parkToMetal + 2 * GAPS_M.betweenStations + GAPS_M.coatingToStore;
  const stretch = (size[0] - END_ROOM_M.park - END_ROOM_M.store) / least, park = -size[0] / 2 + END_ROOM_M.park;
  const metal = park + GAPS_M.parkToMetal * stretch, composite = metal + GAPS_M.betweenStations * stretch, coating = composite + GAPS_M.betweenStations * stretch;
  const railZ = Math.min(size[2] / 2 - 0.9, 4.4);
  return { length: size[0], railZ, dockZ: -(railZ - 0.8), park, store: size[0] / 2 - END_ROOM_M.store, station: { metal, composite, coating } };
}

const GRIP_S = 0.5;
const stillness = (track, channel, t) => {
  const here = track.at(t)[channel], near = d => Math.abs(track.at(Math.max(0, t + d))[channel] - here) < 1e-9;
  let k = 0;
  while (k < 5 && near(-(k + 1) / 5 * GRIP_S) && near((k + 1) / 5 * GRIP_S)) k++;
  return ease(k / 5);
};

const TRAVEL_MPS = 2.6;
const travelSeconds = metres => Math.max(2.5, Math.abs(metres) / TRAVEL_MPS);

function choreograph(layout) {
  const paths = {
    metal: toolpath(metalStrokes(), { seconds: 30, lift: 0.22 }),
    composite: toolpath(compositeStrokes(), { seconds: 36, lift: 0.2 }),
    coating: toolpath(coatingStrokes(), { seconds: 24, lift: 0.12 }),
  };
  const sampleTop = TABLE_TOP_M + PALLET_M[1], times = {};
  const handler = new Track({ x: layout.store, y: GRIP_TRAVEL_M, grip: 0 });
  for (const { id } of OPERATIONS) {
    const t = times[id] = {}, haul = travelSeconds(layout.store - layout.station[id]);
    handler.move(1.8, { y: STORE_SLOT_M[id] + GRIP_ABOVE_PALLET_M }).move(0.7, { grip: 1 });
    t.lifted = handler.t;
    handler.move(2, { y: GRIP_TRAVEL_M }).move(haul, { x: layout.station[id] }).move(2, { y: TABLE_TOP_M + GRIP_ABOVE_PALLET_M });
    t.seated = handler.t;
    handler.move(0.7).move(0.7, { grip: 0 }).move(1.8, { y: GRIP_TRAVEL_M });
    t.clear = handler.t;
    handler.move(haul, { x: layout.store });
  }

  const pose = (id, q) => ({ gantry: layout.station[id], x: q.p[0] + q.n[0] * TOOL_REACH_M, y: sampleTop + q.p[1] + q.n[1] * TOOL_REACH_M,
                             z: q.p[2] + q.n[2] * TOOL_REACH_M, tilt: Math.atan2(q.n[2], q.n[1]), yaw: q.heading, tool: id });
  const process = new Track({ gantry: layout.park, x: 0, y: PIVOT_TRAVEL_M, z: 0, tilt: 0, yaw: 0, tool: null });
  const dock = (id, tool) => process.move(2, { x: DOCK_SLOT_X_M[id], z: layout.dockZ, y: PIVOT_TRAVEL_M, tilt: 0, yaw: 0 })
    .move(0.8, { y: PIVOT_DOCKED_M }).move(0.5, { tool }).move(0.8, { y: PIVOT_TRAVEL_M });
  OPERATIONS.forEach(({ id }, i) => {
    const t = times[id];
    if (i) dock(OPERATIONS[i - 1].id, null);
    t.change = process.t;
    dock(id, id).move(2, { x: 0, z: 0 });
    process.waitUntil(t.clear + 1).move(travelSeconds(layout.station[id] - process.pose.gantry), { gantry: layout.station[id] });
    process.move(1.6, pose(id, paths[id].at(0)));
    t.start = process.t;
    process.run(paths[id].seconds, k => pose(id, paths[id].at(k)));
    t.end = process.t;
    process.move(1.2, { y: PIVOT_TRAVEL_M, tilt: 0, yaw: 0 });
  });
  dock('coating', null).move(1.2, { x: 0, z: 0 });
  process.move(travelSeconds(layout.station.coating - layout.park), { gantry: layout.park });
  return { paths, times, handler, process, duration: process.t };
}

// ---- geometry -----------------------------------------------------------------------------------------------------------------------

function kit(THREE, own) {
  const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0);
  return class Kit {
    constructor() { this.parts = new Map(); }
    add(material, geometry, matrix) {
      geometry.applyMatrix4(matrix);
      if (!this.parts.has(material)) this.parts.set(material, []);
      this.parts.get(material).push(geometry);
      return this;
    }
    box(material, size, at, turn = [0, 0, 0]) {
      return this.add(material, new THREE.BoxGeometry(...size), new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...turn)).setPosition(...at));
    }
    rod(material, a, b, radius, sides = 6, radiusB = radius) {
      const p = new THREE.Vector3(...a), q = new THREE.Vector3(...b), d = q.clone().sub(p), l = d.length();
      const turn = new THREE.Quaternion().setFromUnitVectors(Y, d.divideScalar(l));
      return this.add(material, new THREE.CylinderGeometry(radiusB, radius, l, sides), new THREE.Matrix4().compose(p.add(q).multiplyScalar(0.5), turn, new THREE.Vector3(1, 1, 1)));
    }
    girder(material, inset, size, at) {
      const axis = size.indexOf(Math.max(...size)), run = size[axis], n = Math.max(2, Math.round(run / 0.75)), bay = run / n;
      this.box(material, size, at);
      for (let i = 0; i <= n; i++) {
        const rib = size.map(v => v + 0.035), c = [...at];
        rib[axis] = 0.05;
        c[axis] += mix(-run / 2 + 0.025, run / 2 - 0.025, i / n);
        this.box(material, rib, c);
      }
      for (const face of [0, 1, 2]) {
        if (face === axis) continue;
        for (let i = 0; i < n; i++) {
          const plate = size.map(v => v - 0.1), c = [...at];
          plate[axis] = bay - 0.16;
          plate[face] = size[face] + 0.012;
          c[axis] += (i + 0.5) * bay - run / 2;
          this.box(inset, plate, c);
        }
      }
      return this;
    }
    truss(chord, web, a, b, width, height, bays) {
      const p = new THREE.Vector3(...a), d = new THREE.Vector3(...b).sub(p), side = Math.abs(d.x) > Math.abs(d.z) ? new THREE.Vector3(0, 0, width / 2) : X.clone().multiplyScalar(width / 2);
      const node = (i, s, v) => p.clone().addScaledVector(d, i / bays).addScaledVector(side, s).addScaledVector(Y, v * height / 2).toArray();
      for (const s of [-1, 1]) for (const v of [-1, 1]) this.rod(chord, node(0, s, v), node(bays, s, v), 0.05);
      for (let i = 0; i < bays; i++) {
        for (const s of [-1, 1]) this.rod(web, node(i, s, i % 2 ? 1 : -1), node(i + 1, s, i % 2 ? -1 : 1), 0.028, 5);
        this.rod(web, node(i, -1, 1), node(i + 1, 1, 1), 0.024, 5);
        for (const v of [-1, 1]) this.rod(web, node(i, -1, v), node(i, 1, v), 0.024, 5);
      }
      return this;
    }
    build(parent) {
      for (const [material, list] of this.parts) {
        const count = list.reduce((n, g) => n + g.attributes.position.count, 0), indices = list.reduce((n, g) => n + g.index.count, 0);
        const position = new Float32Array(count * 3), normal = new Float32Array(count * 3), index = new Uint32Array(indices);
        let v = 0, i = 0;
        for (const g of list) {
          position.set(g.attributes.position.array, v * 3);
          normal.set(g.attributes.normal.array, v * 3);
          for (const x of g.index.array) index[i++] = x + v;
          v += g.attributes.position.count;
          g.dispose();
        }
        const merged = own(new THREE.BufferGeometry());
        merged.setAttribute('position', new THREE.BufferAttribute(position, 3));
        merged.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
        merged.setIndex(new THREE.BufferAttribute(index, 1));
        const mesh = new THREE.Mesh(merged, material);
        mesh.castShadow = mesh.receiveShadow = true;
        parent.add(mesh);
      }
      return parent;
    }
  };
}

// Swept along the strokes in the order they are laid, so a draw range up to the laid length is exactly the material placed so far.
function depositGeometry(THREE, path, profile, tint) {
  const position = [], normal = [], order = [], color = [], index = [], endOfSegment = [], lengthAt = [];
  const t = new THREE.Vector3(), n = new THREE.Vector3(), side = new THREE.Vector3(), v = new THREE.Vector3(), m = profile.length;
  path.strokes.forEach((s, si) => s.points.forEach((q, i) => {
    const a = s.points[Math.max(0, i - 1)].p, b = s.points[Math.min(s.points.length - 1, i + 1)].p, base = position.length / 3, shade = tint(s, si);
    n.fromArray(q.n);
    t.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
    side.crossVectors(t, n).normalize();
    for (const [w, h, nw, nh] of profile) {
      v.fromArray(q.p).addScaledVector(side, w).addScaledVector(n, h);
      position.push(v.x, v.y, v.z);
      v.copy(side).multiplyScalar(nw).addScaledVector(n, nh).normalize();
      normal.push(v.x, v.y, v.z);
      order.push(s.start + s.at[i]);
      color.push(...shade);
    }
    if (!i) return;
    for (let k = 0; k < m - 1; k++) {
      const p = base - m + k, r = base + k;
      index.push(p, r, p + 1, p + 1, r, r + 1);
    }
    endOfSegment.push(index.length);
    lengthAt.push(s.start + s.at[i]);
  }));
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  g.setAttribute('laidAt', new THREE.Float32BufferAttribute(order, 1));
  g.setIndex(index);
  const drawnFor = laid => {
    let lo = 0, hi = lengthAt.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (lengthAt[mid] <= laid + 1e-6) lo = mid + 1; else hi = mid; }
    return lo ? endOfSegment[lo - 1] : 0;
  };
  return { geometry: g, drawnFor };
}

const HEAT_SHADER = {
  vertex: ['#include <common>', '#include <common>\nattribute float laidAt; varying float vLaidAt;', '#include <begin_vertex>', '#include <begin_vertex>\nvLaidAt = laidAt;'],
  fragment: ['#include <common>', '#include <common>\nuniform float laid; uniform float heat; uniform float fade; uniform vec3 ember; varying float vLaidAt;',
             '#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nfloat warm = heat * exp(-max(0.0, laid - vLaidAt) / fade);\ntotalEmissiveRadiance += ember * warm + vec3(1.0, 0.75, 0.4) * warm * warm * warm;'],
};

function heatedMaterial(THREE, options, { ember, fade }) {
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, ...options });
  const uniforms = { laid: { value: 0 }, heat: { value: 0 }, fade: { value: fade }, ember: { value: new THREE.Color(...ember) } };
  material.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, uniforms);
    const [a, b, c, d] = HEAT_SHADER.vertex, [e, f, g, h] = HEAT_SHADER.fragment;
    shader.vertexShader = shader.vertexShader.replace(a, b).replace(c, d);
    shader.fragmentShader = shader.fragmentShader.replace(e, f).replace(g, h);
  };
  material.customProgramCacheKey = () => 'yard-fabrication-heat';
  return { material, uniforms };
}

function panelGeometry(THREE, surface, nx, ns) {
  const position = [], normal = [], index = [];
  for (let j = 0; j <= ns; j++) for (let i = 0; i <= nx; i++) {
    const q = onCylinder(surface, (i / nx - 0.5) * surface.length, (j / ns - 0.5) * surface.arc);
    position.push(...q.p);
    normal.push(...q.n);
    if (i < nx && j < ns) { const a = j * (nx + 1) + i, b = a + nx + 1; index.push(a, b, a + 1, a + 1, b, b + 1); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
  g.setIndex(index);
  return g;
}

function curvedBlock(THREE, surface, margin, segments = 48) {
  const shape = new THREE.Shape(), half = surface.arc / 2 + margin, top = [];
  for (let i = 0; i <= segments; i++) { const q = onCylinder(surface, 0, (i / segments * 2 - 1) * half, -0.004); top.push([q.p[2], q.p[1]]); }
  shape.moveTo(top[0][0], 0);
  for (const [z, y] of top) shape.lineTo(z, y);
  shape.lineTo(top.at(-1)[0], 0);
  const length = surface.length + 2 * margin, g = new THREE.ExtrudeGeometry(shape, { depth: length, bevelEnabled: false });
  return g.rotateY(-Math.PI / 2).translate(length / 2, 0, 0);
}

function spraySpread(path, geometry) {
  const SPREAD_M = 0.115, at = geometry.attributes.position, reach = [];
  for (let i = 0; i < at.count; i++) {
    const here = [at.getX(i), at.getY(i), at.getZ(i)], near = [];
    for (const s of path.strokes) {
      const a = s.points[0].p, b = s.points.at(-1).p, along = s.layer ? 2 : 0, across = s.layer ? 0 : 2;
      const w = Math.exp(-(((here[across] - a[across]) / SPREAD_M) ** 2)), k = (here[along] - a[along]) / (b[along] - a[along]);
      if (w > 0.03) near.push([w, s.start + k * s.length]);
    }
    reach.push(near);
  }
  return { coverageAt: (vertex, laid) => {
    let sum = 0;
    for (const [w, passed] of reach[vertex]) sum += w * clamp01((laid - passed) / (2 * SPREAD_M) + 0.5);
    return Math.min(1, sum * 0.52);
  } };
}

function glowTexture(THREE) {
  const n = 32, data = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const r = Math.hypot(x - 15.5, y - 15.5) / 16, a = Math.max(0, 1 - r) ** 2;
    data.set([255, 255, 255, Math.round(255 * a)], (y * n + x) * 4);
  }
  const t = new THREE.DataTexture(data, n, n);
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

// ---- the workcell -------------------------------------------------------------------------------------------------------------------

/**
 * @param THREE the host's three.js module
 * @param options.bounds {min, max} as arrays or Vector3 in the parent's space; the workcell stretches its rails to fit and never scales
 * @returns {{group, duration_s, anchors, views, milestones, windows, seek, inspect, dispose}} radius_m is what a view must keep in frame
 */
export function createYardFabrication(THREE, { bounds = SUGGESTED_BOUNDS } = {}) {
  const list = v => Array.isArray(v) ? v : [v.x, v.y, v.z];
  const min = list(bounds.min), max = list(bounds.max), size = max.map((v, i) => v - min[i]);
  const layout = layoutFor(size), plan = choreograph(layout), { paths, times, duration } = plan;
  const owned = new Set(), own = x => { owned.add(x); return x; }, Kit = kit(THREE, own);
  const standard = (color, roughness, metalness, extra = {}) => own(new THREE.MeshStandardMaterial({ color: new THREE.Color(...color), roughness, metalness, ...extra }));
  const M = {
    frame: standard([0.30, 0.32, 0.34], 0.55, 0.35), web: standard([0.20, 0.215, 0.23], 0.6, 0.35), rail: standard([0.56, 0.57, 0.58], 0.35, 0.9),
    gantry: standard([0.62, 0.63, 0.62], 0.5, 0.15), plate: standard([0.43, 0.45, 0.46], 0.6, 0.15), handlerPlate: standard([0.15, 0.20, 0.25], 0.6, 0.2), handler: standard([0.26, 0.33, 0.40], 0.5, 0.2), dark: standard([0.05, 0.055, 0.06], 0.6, 0.2),
    steel: standard([0.52, 0.53, 0.54], 0.4, 0.8), edge: standard([0.78, 0.48, 0.08], 0.55, 0.05), copper: standard([0.9, 0.58, 0.47], 0.35, 0.9),
    fibre: standard([0.035, 0.035, 0.038], 0.4, 0.1), ceramic: standard([0.72, 0.69, 0.62], 0.85, 0), tooling: standard([0.55, 0.52, 0.47], 0.42, 0.7),
    lamp: own(new THREE.MeshBasicMaterial({ color: 0xdfe8f0 })),
  };
  const group = new THREE.Group();
  group.name = 'yard-fabrication';
  group.position.set((min[0] + max[0]) / 2, min[1], (min[2] + max[2]) / 2);
  const node = (name, parent = group) => { const g = new THREE.Group(); g.name = name; parent.add(g); return g; };
  const { railZ, dockZ } = layout, half = layout.length / 2 - 0.1;

  const bed = new Kit(), bays = Math.round(2 * half / 1.3);
  for (const s of [-1, 1]) {
    bed.truss(M.frame, M.web, [-half, 0.36, s * railZ], [half, 0.36, s * railZ], 0.55, 0.62, bays);
    bed.box(M.rail, [2 * half, 0.1, 0.14], [0, RAIL_TOP_M - 0.05, s * railZ]);
    bed.rod(M.edge, [-half, 0.62, s * (railZ + 0.45)], [half, 0.62, s * (railZ + 0.45)], 0.02);
    for (let i = 0; i <= bays; i += 2) bed.rod(M.edge, [mix(-half, half, i / bays), 0.62, s * (railZ + 0.45)], [mix(-half, half, i / bays), 0.62, s * (railZ + 0.27)], 0.014, 5);
    for (const e of [-1, 1]) bed.box(M.edge, [0.12, 0.3, 0.3], [e * (half - 0.06), RAIL_TOP_M + 0.15, s * railZ]);
  }
  const crossings = [layout.park, ...Object.values(layout.station), layout.store];
  for (const x of crossings) for (const e of [-1.2, 1.2]) bed.truss(M.frame, M.web, [x + e, 0.36, -railZ], [x + e, 0.36, railZ], 0.3, 0.5, 6);
  for (const x of Object.values(layout.station)) {
    for (const e of [-1.2, 1.2]) for (const z of [-0.9, 0.9]) bed.rod(M.steel, [x + e, 0.6, z], [x + e, TABLE_TOP_M - 0.1, z], 0.07, 10);
    bed.box(M.dark, [2.8, 0.1, 2.3], [x, TABLE_TOP_M - 0.05, 0]).rod(M.steel, [x - 1.68, 0.6, 1.3], [x - 1.68, TABLE_TOP_M + 0.3, 1.3], 0.025, 8);
    for (const e of [-1, 1]) bed.rod(M.steel, [x + e * 1.2, 0.6, -0.9], [x + e * 1.2, TABLE_TOP_M - 0.1, 0.9], 0.035, 8);
    const z = -(railZ + 0.55), y = 0.62;
    bed.box(M.web, [1.9, 0.04, 0.55], [x, y, z]);
    for (const h of [0.55, 1.1]) bed.rod(M.edge, [x - 0.95, y + h, z - 0.24], [x + 0.95, y + h, z - 0.24], 0.02);
    for (const e of [-0.95, 0, 0.95]) bed.rod(M.edge, [x + e, y, z - 0.24], [x + e, y + 1.1, z - 0.24], 0.018);
    bed.box(M.handler, [0.5, 0.8, 0.22], [x + 0.55, y + 0.42, z - 0.05]);
  }
  for (const e of [-1.66, 1.66]) for (const z of [-0.95, 0.95]) bed.box(M.frame, [0.12, 3.5 - 0.5, 0.12], [layout.store + e, 2.0, z]);
  for (const e of [-1.66, 1.66]) for (const y of [0.9, 1.95, 3.1]) bed.box(M.frame, [0.08, 0.08, 1.9], [layout.store + e, y, 0]);
  bed.build(node('bed'));

  const wheelGeometry = own(new THREE.CylinderGeometry(WHEEL_RADIUS_M, WHEEL_RADIUS_M, 0.12, 8).rotateX(Math.PI / 2));
  const wheels = [], railGrips = [];
  const bogies = (parent, kitHere, halfLength, body) => {
    for (const s of [-1, 1]) {
      kitHere.box(body, [2 * halfLength, 0.24, 0.34], [0, RAIL_TOP_M + 0.44, s * railZ]);
      for (const e of [-1, 1]) {
        const at = e * (halfLength - 0.24);
        kitHere.box(M.dark, [0.3, 0.2, 0.42], [at, RAIL_TOP_M + 0.3, s * railZ]);
        kitHere.box(M.edge, [0.06, 0.2, 0.34], [e * halfLength, RAIL_TOP_M + 0.42, s * railZ]);
        const wheel = new THREE.Mesh(wheelGeometry, M.steel);
        wheel.position.set(at, RAIL_TOP_M + WHEEL_RADIUS_M, s * railZ);
        parent.add(wheel);
        wheels.push(wheel);
        for (const side of [-1, 1]) {
          const grip = node('rail-grip', parent);
          new Kit().box(M.steel, [0.2, 0.42, 0.05], [0, -0.21, 0]).box(M.edge, [0.2, 0.05, 0.1], [0, -0.42, -side * 0.05]).build(grip);
          grip.position.set(at + e * -0.3, RAIL_TOP_M + 0.3, s * railZ);
          grip.userData = { side, rest: s * railZ, held: parent };
          railGrips.push(grip);
        }
      }
    }
  };

  const gantry = node('process-gantry'), gk = new Kit(), post = PROCESS_HALF_LENGTH_M - 0.3;
  bogies(gantry, gk, PROCESS_HALF_LENGTH_M, M.gantry);
  for (const s of [-1, 1]) {
    for (const e of [-1, 1]) {
      gk.girder(M.gantry, M.plate, [0.24, BEAM_M - 1.3, 0.26], [e * post, (BEAM_M + 1.3) / 2, s * railZ]);
      gk.rod(M.web, [e * post, BEAM_M - 0.95, s * railZ], [e * (post - 0.8), BEAM_M - 0.1, s * railZ], 0.05)
        .rod(M.web, [e * post, 2.1, s * railZ], [e * (post - 0.75), 1.3, s * railZ], 0.05);
    }
    gk.girder(M.gantry, M.plate, [2 * post + 0.24, 0.26, 0.26], [0, BEAM_M, s * railZ]);
    gk.girder(M.gantry, M.plate, [0.26, 0.4, 2 * railZ], [s * post, BEAM_M, 0]);
    gk.box(M.rail, [0.1, 0.06, 2 * railZ - 0.3], [s * post, BEAM_M + 0.23, 0]);
    gk.box(M.lamp, [0.05, 0.03, 2 * railZ - 1.6], [s * (post - 0.16), BEAM_M - 0.2, 0]);
  }
  const rackZ = dockZ - 0.3;
  gk.box(M.frame, [2 * post, 0.12, 0.1], [0, PIVOT_DOCKED_M + 0.1, rackZ]);
  for (const e of [-1, 1]) gk.rod(M.frame, [e * (post - 0.03), PIVOT_DOCKED_M + 0.1, rackZ], [e * post, BEAM_M - 0.15, rackZ], 0.04);
  for (const x of Object.values(DOCK_SLOT_X_M)) for (const e of [-0.19, 0.19]) gk.box(M.edge, [0.05, 0.05, 0.42], [x + e, PIVOT_DOCKED_M - 0.13, rackZ + 0.22]);
  gk.build(gantry);

  const bridge = node('bridge', gantry), bk = new Kit();
  for (const e of [-0.2, 0.2]) bk.box(M.gantry, [2 * post, 0.16, 0.12], [0, BEAM_M + 0.36, e]);
  for (const e of [-1, 1]) bk.box(M.dark, [0.34, 0.2, 0.62], [e * post, BEAM_M + 0.36, 0]);
  bk.build(bridge);
  const trolley = node('trolley', bridge), tk = new Kit();
  tk.box(M.steel, [0.5, 0.14, 0.62], [0, BEAM_M + 0.51, 0]).box(M.dark, [0.3, 0.3, 0.24], [0.02, BEAM_M + 0.72, 0.16]).box(M.gantry, [0.27, 1.15, 0.27], [0, BEAM_M + 0.06, 0]);
  tk.build(trolley);

  const telescope = (parent, material, widths) => widths.map((w, i) => {
    const g = node(`mast-${i + 1}`, parent);
    new Kit().box(i ? M.steel : material, [w, 1.15, w], [0, 0.575, 0]).box(M.dark, [w + 0.025, 0.05, w + 0.025], [0, 0.03, 0]).build(g);
    return g;
  });
  const extend = (stages, top, foot) => stages.forEach((g, i) => { g.position.y = mix(top, foot, (i + 1) / stages.length); });
  const mast = telescope(trolley, M.gantry, [0.21, 0.155]);
  const wrist = node('wrist', trolley);
  new Kit().rod(M.dark, [-0.13, 0, 0], [0.13, 0, 0], 0.11, 14).rod(M.steel, [0, 0, 0], [0, -0.1, 0], 0.09, 14).build(wrist);

  const tools = {}, spools = {};
  const tool = id => {
    const g = tools[id] = node(`tool-${id}`, gantry), k = new Kit();
    k.rod(M.steel, [0, -0.1, 0], [0, -0.16, 0], 0.13, 16).box(M.gantry, [0.26, 0.22, 0.24], [0, -0.27, 0]);
    return [g, k];
  };
  const spool = (id, parent, at, radius, width, material) => {
    const g = spools[id] = node('feed', parent);
    g.position.set(...at);
    const k = new Kit().rod(material, [0, 0, -width / 2], [0, 0, width / 2], radius, 18);
    for (const e of [-1, 1]) k.rod(M.steel, [0, 0, e * width / 2], [0, 0, e * (width / 2 + 0.012)], radius * 1.18, 18);
    for (const a of [0, 1, 2]) k.box(M.dark, [radius * 1.9, 0.03, width + 0.04], [0, 0, 0], [0, 0, a * Math.PI / 3]);
    k.build(g);
  };
  {
    const [g, k] = tool('metal');
    k.rod(M.steel, [0, -0.38, 0], [0, -0.6, 0], 0.075, 14).rod(M.copper, [0, -0.6, 0], [0, -0.74, 0], 0.075, 14, 0.03)
      .rod(M.copper, [0.2, -0.5, 0], [0.012, -TOOL_REACH_M + 0.012, 0], 0.012, 6).box(M.dark, [0.08, 0.1, 0.1], [0.2, -0.46, 0]);
    k.build(g);
    spool('metal', g, [0.27, -0.27, 0], 0.13, 0.12, M.copper);
  }
  {
    const [g, k] = tool('composite');
    for (const e of [-1, 1]) k.box(M.steel, [0.09, 0.46, 0.02], [0, -0.58, e * (COMPOSITE.tapeWidth / 2 + 0.02)]);
    k.rod(M.dark, [0, -TOOL_REACH_M + 0.07, -COMPOSITE.tapeWidth / 2], [0, -TOOL_REACH_M + 0.07, COMPOSITE.tapeWidth / 2], 0.07, 18)
      .box(M.fibre, [0.012, 0.36, COMPOSITE.tapeWidth - 0.02], [0.13, -0.56, 0], [0, 0, -0.45]).box(M.copper, [0.07, 0.07, COMPOSITE.tapeWidth], [-0.13, -0.7, 0], [0, 0, 0.6]);
    k.build(g);
    spool('composite', g, [0.24, -0.3, 0], 0.17, COMPOSITE.tapeWidth - 0.02, M.fibre);
  }
  {
    const [g, k] = tool('coating');
    k.rod(M.steel, [0, -0.38, 0], [0, -0.5, 0], 0.085, 14).rod(M.dark, [0, -0.5, 0], [0, -TOOL_REACH_M + SPRAY_STANDOFF_M, 0], 0.06, 14, 0.045)
      .rod(M.ceramic, [0.23, -0.05, 0], [0.23, -0.4, 0], 0.09, 16).rod(M.steel, [0.23, -0.4, 0], [0.05, -0.51, 0], 0.016, 6);
    k.build(g);
  }

  const handler = node('handling-gantry'), hk = new Kit();
  bogies(handler, hk, HANDLER_HALF_LENGTH_M, M.handler);
  for (const s of [-1, 1]) for (const e of [-1, 1]) hk.rod(M.handler, [e * 0.42, 1.3, s * railZ], [e * 0.16, BEAM_M, s * railZ], 0.08, 8);
  hk.girder(M.handler, M.handlerPlate, [0.42, 0.42, 2 * railZ + 0.2], [0, BEAM_M + 0.1, 0]).box(M.lamp, [0.03, 0.03, 2 * railZ - 1.6], [0.22, BEAM_M - 0.06, 0])
    .box(M.dark, [0.5, 0.5, 0.6], [0, BEAM_M + 0.45, 0]).box(M.handler, [0.3, 1, 0.3], [0, BEAM_M - 0.2, 0]);
  hk.build(handler);
  const hoist = telescope(handler, M.handler, [0.24, 0.19, 0.14]);
  const gripper = node('gripper', handler), fingers = [-1, 1].map(s => node('finger', gripper));
  const palletEdge = PALLET_M[2] / 2;
  new Kit().box(M.steel, [0.3, 0.14, 2 * palletEdge + 0.5], [0, 0, 0]).box(M.steel, [1.8, 0.1, 0.16], [0, 0, palletEdge]).box(M.steel, [1.8, 0.1, 0.16], [0, 0, -palletEdge]).build(gripper);
  fingers.forEach((g, i) => {
    const s = i ? 1 : -1, k = new Kit();
    for (const x of [-0.8, 0.8]) k.box(M.edge, [0.12, GRIP_ABOVE_PALLET_M + 0.08, 0.06], [x, -GRIP_ABOVE_PALLET_M / 2, s * 0.03]).box(M.edge, [0.12, 0.05, 0.14], [x, -GRIP_ABOVE_PALLET_M - 0.028, -s * 0.05]);
    k.build(g);
  });

  const pallets = {}, clamps = {}, lugs = {}, lamps = {};
  for (const { id } of OPERATIONS) {
    const g = pallets[id] = node(`sample-${id}`), k = new Kit();
    k.box(M.frame, PALLET_M, [0, PALLET_M[1] / 2, 0]);
    for (const x of [-1.42, -1.33, 1.33, 1.42]) k.box(M.dark, [0.025, 0.004, 2.3], [x, PALLET_M[1], 0]);
    for (const s of [-1, 1]) k.box(M.dark, [2.5, 0.004, 0.03], [0, PALLET_M[1], s * 1.2]);
    if (id === 'metal') k.box(M.steel, [2.5, METAL.plateTop, 1.85], [0, PALLET_M[1] + METAL.plateTop / 2, 0]);
    k.build(g);
    clamps[id] = [-1, 1].flatMap(s => [-1.15, 1.15].map(x => {
      const c = node('clamp');
      new Kit().box(M.steel, [0.16, 0.3, 0.08], [0, 0.05, s * 0.05]).box(M.edge, [0.16, 0.05, 0.2], [0, 0.18, -s * 0.03]).build(c);
      c.position.set(layout.station[id] + x, TABLE_TOP_M - 0.02, s * (palletEdge + 0.02));
      c.userData.side = s;
      return c;
    }));
    lugs[id] = [-1, 1].map(s => {
      const l = node('lug');
      new Kit().box(M.edge, [0.26, 0.05, 1.5], [0, -0.025, 0]).build(l);
      l.position.y = STORE_SLOT_M[id];
      l.userData.side = s;
      return l;
    });
    const lamp = lamps[id] = new THREE.Mesh(own(new THREE.SphereGeometry(0.09, 12, 8)), own(new THREE.MeshBasicMaterial()));
    lamp.position.set(layout.station[id] - 1.68, TABLE_TOP_M + 0.36, 1.3);
    group.add(lamp);
  }

  const bead = Array.from({ length: 9 }, (_, i) => { const a = -i / 8 * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a);
    return [c * METAL.beadWidth / 2, -METAL.beadHeight / 2 + s * METAL.beadHeight * 0.58, c, s]; });
  const tapeHalf = (COMPOSITE.tapeWidth - COMPOSITE.tapeGap) / 2;
  const deposits = {
    metal: { ...depositGeometry(THREE, paths.metal, bead, s => s.layer % 2 ? [0.54, 0.5, 0.45] : [0.6, 0.56, 0.5]),
             ...heatedMaterial(THREE, { roughness: 0.42, metalness: 0.75 }, { ember: [2.6, 0.55, 0.08], fade: 0.7 }) },
    composite: { ...depositGeometry(THREE, paths.composite, [[tapeHalf, 0, 0, 1], [-tapeHalf, 0, 0, 1]], (s, i) => { const v = [0.055, 0.1, 0.034][s.layer] * (i % 2 ? 1.18 : 1); return [v, v, v * 1.08]; }),
                 ...heatedMaterial(THREE, { roughness: 0.38, metalness: 0.15 }, { ember: [0.5, 0.09, 0.02], fade: 0.25 }) },
  };
  const deposited = (id, name) => {
    const mesh = new THREE.Mesh(own(deposits[id].geometry), own(deposits[id].material));
    mesh.name = name;
    mesh.position.y = PALLET_M[1];
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    pallets[id].add(mesh);
    return mesh;
  };
  deposits.metal.mesh = deposited('metal', 'deposited-frame');
  deposits.composite.mesh = deposited('composite', 'laid-tape');
  const block = (id, surface, margin, material) => {
    const mesh = new THREE.Mesh(own(curvedBlock(THREE, surface, margin)), material);
    mesh.position.y = PALLET_M[1];
    mesh.castShadow = mesh.receiveShadow = true;
    pallets[id].add(mesh);
  };
  block('composite', COMPOSITE, 0.08, M.tooling);
  block('coating', COATING, 0.05, M.dark);
  const panel = own(panelGeometry(THREE, COATING, 66, 52)), spread = spraySpread(paths.coating, panel);
  const BARE = [0.05, 0.05, 0.055], COATED = [0.74, 0.70, 0.61], panelColor = new THREE.Float32BufferAttribute(new Float32Array(panel.attributes.position.count * 3), 3);
  panel.setAttribute('color', panelColor);
  const panelMesh = new THREE.Mesh(panel, own(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, metalness: 0 })));
  panelMesh.name = 'coated-panel';
  panelMesh.position.y = PALLET_M[1] + 0.002;
  panelMesh.receiveShadow = true;
  pallets.coating.add(panelMesh);
  let paintedTo = null;
  const paint = laid => {
    if (laid === paintedTo) return;
    paintedTo = laid;
    for (let i = 0; i < panelColor.count; i++) {
      const c = spread.coverageAt(i, laid);
      panelColor.setXYZ(i, ...BARE.map((v, k) => mix(v, COATED[k], c * c)));
    }
    panelColor.needsUpdate = true;
  };

  const texture = own(glowTexture(THREE)), glows = {};
  for (const [id, color, scale] of [['metal', 0xffc27a, 0.5], ['composite', 0xff6a2a, 0.22], ['coating', 0x8fb0ff, 0.26]]) {
    const s = glows[id] = new THREE.Sprite(own(new THREE.SpriteMaterial({ map: texture, color, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true })));
    s.scale.setScalar(scale);
    s.position.y = -TOOL_REACH_M + 0.03;
    tools[id].add(s);
  }
  const plumeGeometry = own(new THREE.CylinderGeometry(0.03, 0.13, SPRAY_STANDOFF_M, 16, 1, true)), fade = [];
  for (let i = 0; i < plumeGeometry.attributes.position.count; i++) fade.push(...(plumeGeometry.attributes.position.getY(i) > 0 ? [0.55, 0.62, 0.8] : [0.05, 0.05, 0.045]));
  plumeGeometry.setAttribute('color', new THREE.Float32BufferAttribute(fade, 3));
  const plume = new THREE.Mesh(plumeGeometry, own(new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })));
  plume.position.y = -TOOL_REACH_M + SPRAY_STANDOFF_M / 2;
  tools.coating.add(plume);

  const LAMP = { waiting: [0.10, 0.11, 0.12], ready: [0.55, 0.62, 0.70], working: [1.0, 0.58, 0.12], done: [0.25, 0.75, 0.45] };
  const windows = Object.fromEntries(OPERATIONS.map(({ id }) => [id, [times[id].change / duration, (times[id].end + 1.2) / duration]]));
  const progressAt = t => clamp01(t / duration);
  const during = (id, u) => progressAt(mix(times[id].start, times[id].end, u));
  const milestones = [
    { id: 'frame-half-built', operation: 'metal', progress: during('metal', paths.metal.uAtLayer(3, 0)), label: 'Frame half built: three passes down, the fourth under way' },
    { id: 'second-ply', operation: 'composite', progress: during('composite', paths.composite.uAtLayer(1, 0.55)), label: 'Second ply going down across the first' },
    { id: 'cross-coat', operation: 'coating', progress: during('coating', paths.coating.uAtLayer(1, 0.45)), label: 'First coat on, second coat half across' },
  ];
  let status = null;

  function seek(progress, { operation = null } = {}) {
    if (operation && !windows[operation]) throw new RangeError(`Unknown operation ${operation}`);
    const overall = operation ? mix(...windows[operation], clamp01(progress)) : clamp01(progress), t = overall * duration;
    const P = plan.process.at(t), H = plan.handler.at(t);
    const running = OPERATIONS.find(({ id }) => t >= times[id].start && t < times[id].end), current = operation ? OPERATIONS.find(({ id }) => id === operation) : [...OPERATIONS].reverse().find(({ id }) => t >= times[id].change) || null;

    gantry.position.x = P.gantry;
    handler.position.x = H.x;
    wheels.forEach((w, i) => { w.rotation.z = -(i < 4 ? P.gantry : H.x) / WHEEL_RADIUS_M; });
    for (const g of railGrips) {
      const [track, moving] = g.userData.held === gantry ? ['process', 'gantry'] : ['handler', 'x'];
      g.position.z = g.userData.rest + g.userData.side * mix(0.17, 0.1, stillness(plan[track], moving, t));
    }
    bridge.position.z = P.z;
    trolley.position.x = P.x;
    wrist.position.y = P.y;
    wrist.rotation.x = P.tilt;
    extend(mast, BEAM_M - 0.5, P.y + 0.08);
    gripper.position.y = H.y;
    extend(hoist, BEAM_M - 0.7, H.y);
    fingers.forEach((g, i) => { g.position.z = (i ? 1 : -1) * (palletEdge + mix(0.22, 0.01, H.grip)); });

    let working = null;
    for (const { id } of OPERATIONS) {
      const at = times[id], held = t >= at.lifted && t < at.seated, seated = t >= at.seated;
      pallets[id].position.set(held ? H.x : seated ? layout.station[id] : layout.store, held ? H.y - GRIP_ABOVE_PALLET_M : seated ? TABLE_TOP_M : STORE_SLOT_M[id], 0);
      const shut = ease(clamp01((t - at.seated) / 0.7)), freed = ease(clamp01((t - at.lifted - 0.3) / 0.7));
      for (const c of clamps[id]) c.rotation.x = c.userData.side * (1 - shut) * 1.1;
      for (const l of lugs[id]) l.position.x = layout.store + l.userData.side * mix(1.5, 1.72, freed);

      const mounted = P.tool === id, g = tools[id];
      g.position.set(mounted ? P.x : DOCK_SLOT_X_M[id], mounted ? P.y : PIVOT_DOCKED_M, mounted ? P.z : dockZ);
      g.rotation.set(mounted ? P.tilt : 0, mounted ? P.yaw : 0, 0, 'XYZ');
      const u = clamp01((t - at.start) / (at.end - at.start)), q = paths[id].at(u), on = running?.id === id && q.working, laid = t < at.start ? 0 : q.laid;
      if (on) working = q;
      if (spools[id]) spools[id].rotation.z = -laid * 1.6;
      glows[id].visible = on;
      if (id === 'coating') { plume.visible = on; paint(laid); }
      else {
        const d = deposits[id];
        d.mesh.geometry.setDrawRange(0, d.drawnFor(laid));
        d.mesh.visible = laid > 0;
        d.uniforms.laid.value = laid;
        d.uniforms.heat.value = t < at.end ? 1 : 1 - clamp01((t - at.end) / 3);
      }
      lamps[id].material.color.setRGB(...LAMP[t >= at.end ? 'done' : t >= at.start ? 'working' : seated ? 'ready' : 'waiting']);
    }
    status = { progress: overall, operation: current?.id || null, phase: !current ? 'delivery' : running ? (working ? 'working' : 'retracted') : t < times[current.id].start ? 'tool change' : 'finished',
               caption: current?.caption || '', material: P.tool ? OPERATIONS.find(o => o.id === P.tool).material : null, layer: working ? working.layer + 1 : null };
    return status;
  }

  const world = v => new THREE.Vector3(...v).add(group.position);
  const anchors = { park: world([layout.park, RAIL_TOP_M, 0]), store: world([layout.store, RAIL_TOP_M, 0]),
                    ...Object.fromEntries(OPERATIONS.map(({ id }) => [id, world([layout.station[id], TABLE_TOP_M + PALLET_M[1], 0])])) };
  const views = {
    cell: { target: world([0, 2.2, 0]), direction: new THREE.Vector3(-0.85, 0.62, 0.8).normalize(), radius_m: layout.length * 0.34 },
    ...Object.fromEntries(OPERATIONS.map(({ id }) => [id, { target: anchors[id].clone().add(new THREE.Vector3(0, 0.55, 0)), direction: new THREE.Vector3(0.1, 0.4, 1).normalize(), radius_m: 1.85 }])),
  };
  const inspect = () => {
    group.updateWorldMatrix(true, true);
    const id = OPERATIONS.find(o => plan.process.at(status.progress * duration).tool === o.id)?.id, t = status.progress * duration;
    const inGroup = (o, v = [0, 0, 0]) => group.worldToLocal(o.localToWorld(new THREE.Vector3(...v))).toArray();
    const q = id && t >= times[id].start && t <= times[id].end ? paths[id].at((t - times[id].start) / (times[id].end - times[id].start)) : null;
    return { tool: id || null, tip: id ? inGroup(tools[id], [0, -TOOL_REACH_M, 0]) : null, surface: q ? inGroup(pallets[id], [q.p[0], q.p[1] + PALLET_M[1], q.p[2]]) : null, working: !!q?.working,
             laid_m: Object.fromEntries(OPERATIONS.map(o => [o.id, t < times[o.id].start ? 0 : paths[o.id].at((t - times[o.id].start) / (times[o.id].end - times[o.id].start)).laid])),
             drawn: Object.fromEntries(['metal', 'composite'].map(k => [k, deposits[k].mesh.geometry.drawRange.count])),
             coated: Array.from(panelColor.array).reduce((a, b) => a + b, 0) / panelColor.array.length,
             gantries: [gantry.position.x, handler.position.x], gantry_gap_m: Math.abs(handler.position.x - gantry.position.x) - PROCESS_HALF_LENGTH_M - HANDLER_HALF_LENGTH_M,
             samples: Object.fromEntries(OPERATIONS.map(o => [o.id, pallets[o.id].position.toArray()])), tools: Object.fromEntries(OPERATIONS.map(o => [o.id, inGroup(tools[o.id])])) };
  };
  const dispose = () => { group.removeFromParent(); for (const x of owned) x.dispose(); owned.clear(); group.clear(); };
  seek(0);
  return { group, duration_s: duration, anchors, views, milestones, windows, seek, inspect, dispose };
}
