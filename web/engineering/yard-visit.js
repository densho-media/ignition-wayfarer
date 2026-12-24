// The trainee's route to Luna Yard (#178, program #172): camera stops from the lunar surface by Luna Lift and Luna Harbor to the yard,
// framed from the bounds and anchors the host supplies. Canon gives no positions, distances or travel times (ISM-29 to ISM-37), so the
// places are separate local scenes joined by cuts. Metres, +x bow, +y up; the host draws the scene, owns the clock and shows the captions.
//
// createYardVisit(THREE, places) -> { group, stops, seek, apply, returnFrom, next, previous, dispose }
//   places.surface  { trainee, liftBase, climber(t), floor }
//   places.lift     { window(t), outlook(t) }
//   places.harbor   { transfer: box, dock: port, volumes, outward }
//   places.yard     { ship: box, envelope: box, berth: port, volumes, solids, outward, fabrication, handling, inspection: box,
//                     installation: { min, max, outward }, worksite, worker, airlock: port }
//   box = { min, max }, port = { position, outward } (or direction), volumes = [{ id, min, max }]: work volumes no camera or shuttle may enter;
//   installation = the bay the followed part goes into, outward = the way its open side faces. worksite (optional) = the eye there and the way it
//   looks; without it the bay's middle is seen from close by. worker (optional) = where the suited worker's feet are held, outward = up.
//   solids = [box]: parts of the ship that must not stand between a close view and its subject.
// seek(progress 0..1, view) -> { place, stop, local, caption, eye, yaw, pitch, fov, near, far, veil, shuttle }, the same for the same input
// in any order; view = { aspect, reducedMotion, insets: { top, right, bottom, left } as shares of the stage kept free for captions }.

const RAD = Math.PI / 180;
const STEEPEST = 78 * RAD;
const EYE_HEIGHT_M = 1.65;
const CAMERA_CLEARANCE_M = 4;
const CORNER_M = 12;
const WORKPIECE_M = 6;
const WORKER_HEIGHT_M = 1.9;
const UNDOCKED_LENGTHS = 1.7;
const HOLD_POINT_LENGTHS = 1.5;
const VEIL_SHARE = 0.18;
export const SHUTTLE = { length_m: 14, radius_m: 2.4 };

const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const sub = (a, b) => add(a, b, -1);
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const length = a => Math.hypot(...a);
const unit = a => { const l = length(a); if (!(l > 0)) throw new Error('yard visit: a direction has no length'); return a.map(v => v / l); };
const mix = (a, b, t) => a + (b - a) * t;
const mix3 = (a, b, t) => a.map((v, i) => mix(v, b[i], t));
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const ease = t => t * t * (3 - 2 * t);
const centre = b => mix3(b.min, b.max, 0.5);
const corners = b => [0, 1, 2, 3, 4, 5, 6, 7].map(i => [i & 1 ? b.max[0] : b.min[0], i & 2 ? b.max[1] : b.min[1], i & 4 ? b.max[2] : b.min[2]]);
const around = (points, r = 0) => ({ min: [0, 1, 2].map(k => Math.min(...points.map(p => p[k])) - r), max: [0, 1, 2].map(k => Math.max(...points.map(p => p[k])) + r) });

export function axes(yaw, pitch) {
  const sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch);
  return { right: [cy, 0, -sy], up: [sy * sp, cp, cy * sp], back: [sy * cp, -sp, cy * cp] };
}
const looking = dir => { const d = unit(dir); return { yaw: Math.atan2(-d[0], -d[2]), pitch: Math.asin(clamp(d[1], -1, 1)) }; };
const turn = (a, b, t) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * t;

export function project(pose, aspect, point) {
  const { right, up, back } = axes(pose.yaw, pose.pitch), v = sub(point, pose.eye), depth = -dot(v, back), h = Math.tan(pose.fov * RAD / 2);
  return { x: dot(v, right) / (depth * h * aspect), y: dot(v, up) / (depth * h), depth };
}

export function segmentMeets(a, b, volume, clearance = 0) {
  let t0 = 0, t1 = 1;
  for (let k = 0; k < 3; k++) {
    const d = b[k] - a[k], lo = volume.min[k] - clearance - a[k], hi = volume.max[k] + clearance - a[k];
    if (Math.abs(d) < 1e-9) { if (lo > 0 || hi < 0) return false; continue; }
    t0 = Math.max(t0, Math.min(lo / d, hi / d)); t1 = Math.min(t1, Math.max(lo / d, hi / d));
    if (t0 > t1) return false;
  }
  return true;
}

const portraitFov = (landscape, aspect) => aspect >= 1 ? landscape : Math.min(72, 2 * Math.atan(Math.tan(landscape * RAD / 2) / Math.sqrt(aspect)) / RAD);
const defaultInsets = aspect => aspect < 1 ? { top: 0.1, right: 0.05, bottom: 0.3, left: 0.05 } : { top: 0.08, right: 0.05, bottom: 0.24, left: 0.05 };

export function usableFrame(insets) {
  return { left: -1 + 2 * insets.left, right: 1 - 2 * insets.right, bottom: -1 + 2 * insets.bottom, top: 1 - 2 * insets.top };
}

// The nearest camera, at a given heading, that holds every corner of the box inside the usable frame.
function fit(box, yaw, pitch, fov, view, minimumDepth = -Infinity) {
  const { right, up, back } = axes(yaw, pitch), f = usableFrame(view.insets), h = Math.tan(fov * RAD / 2), w = h * view.aspect;
  const pts = corners(box).map(c => [dot(c, right), dot(c, up), dot(c, back)]);
  const span = (k, lo, hi) => ({ above: Math.max(...pts.map(p => p[k] + hi * p[2])), below: Math.min(...pts.map(p => p[k] + lo * p[2])), lo, hi });
  const sx = span(0, f.left * w, f.right * w), sy = span(1, f.bottom * h, f.top * h);
  const nearest = Math.max(...pts.map(p => p[2])) + 2 * CAMERA_CLEARANCE_M;
  const depth = Math.max(nearest, minimumDepth, ...[sx, sy].map(s => (s.above - s.below) / (s.hi - s.lo)));
  const offset = s => ((s.above - s.hi * depth) + (s.below - s.lo * depth)) / 2;
  const eye = add(add(add([0, 0, 0], right, offset(sx)), up, offset(sy)), back, depth);
  return { eye, yaw, pitch, fov, depth };
}

// basis: CANON or INFERRED is the status of the process told (lab/studies/assembly-sequence, trace); STAGED is this route's own invention.
// Every view, layout and timing is staged (STAGED_NOTE).
export const STAGED_NOTE = 'Views, layout and timing are staged for this visit; the real distances and positions are open.';
const STOPS = [
  { id: 'surface', place: 'surface', stage: 'surface', hold: 1.2, travel: 0, basis: 'INFERRED', title: 'On the Moon',
    text: 'Your first day as a trainee starts at the foot of Luna Lift. The climber above you carries metal stock made from lunar soil. Hauling it up a tether costs energy but no rocket propellant.' },
  { id: 'lift', place: 'lift', stage: 'lift', hold: 1.3, travel: 0, basis: 'CANON', title: 'Up Luna Lift',
    text: 'You ride a climber as the freight does. The ground falls away and the horizon starts to curve. The tether ends at a transfer terminal; it does not reach the yard.' },
  { id: 'harbor', place: 'harbor', stage: 'harbor', hold: 1, travel: 0, basis: 'CANON', title: 'Luna Harbor',
    text: 'Lunar stock and finished modules from elsewhere meet here. A tug takes the cargo on. You change to a shuttle.' },
  { id: 'departure', place: 'harbor', stage: 'harbor', hold: 1, travel: 0.6, basis: 'STAGED', title: 'Leaving the harbor',
    text: 'The shuttle backs straight out of its port. It keeps a clear line before it turns, because nothing in free fall stops by itself.' },
  { id: 'approach', place: 'yard', stage: 'yard', hold: 1.6, travel: 0, basis: 'STAGED', title: 'Luna Yard ahead',
    text: 'The yard floats free, with no tether and no ground. Closing in is a slow, steady drift: every bit of speed gained has to be taken off again.' },
  { id: 'reveal', place: 'yard', stage: 'yard', hold: 1, travel: 0.8, basis: 'STAGED', title: 'G.U. WAYFARER 001',
    text: 'The whole ship hangs in its cradle. In free fall the cradle does not carry its weight; it holds the ship still while machines push and pull on it.' },
  { id: 'berth', place: 'yard', stage: 'yard', hold: 1, travel: 0.8, basis: 'STAGED', title: 'The visitor berth',
    text: 'Visitors dock at a berth of their own, away from cargo and moving machines. From here you watch the work from outside its reach.' },
  { id: 'fabrication', place: 'yard', stage: 'yard', hold: 1, travel: 0.9, basis: 'CANON', title: 'Making a section',
    text: 'Gantry heads build up structure in passes. Different heads lay metal, composite and ceramic, each on the parts that need it.' },
  { id: 'handling', place: 'yard', stage: 'yard', hold: 1, travel: 0.9, basis: 'CANON', title: 'Joining and carrying',
    text: 'Robots join and machine sections. Finished modules arrive whole and are carried into place. They weigh nothing here but keep all their inertia, so they move slowly.' },
  { id: 'inspection', place: 'yard', stage: 'qa', hold: 1, travel: 0.9, basis: 'CANON', title: 'Checked before it flies',
    text: 'Every part is scanned and its record kept. A part that fails goes to quarantine and repair, never to the ship.' },
  { id: 'installation', place: 'yard', stage: 'install', hold: 1.2, travel: 1, basis: 'INFERRED', title: 'Onto the ship',
    text: 'A passed part goes to its place on the ship. A worker in a suit shows how small one fixture is, and has to hold on: pushing a tool pushes the worker back just as hard.' },
  { id: 'airlock', place: 'yard', stage: 'service', hold: 1.2, travel: 1, basis: 'STAGED', title: 'At the airlock',
    text: 'The last stop is the ship’s own port. From here you can go aboard, or take the shuttle back to Luna Harbor.' },
];
const RETURN_CAPTIONS = {
  yard: { title: 'Back to the berth', text: 'You leave the way you came, outside the work areas, and the shuttle undocks.' },
  harbor: { title: 'Back at Luna Harbor', text: 'The shuttle docks again. You can set out for the yard at any time.' },
};

function timeline(stops) {
  const total = stops.reduce((s, x) => s + x.hold + x.travel, 0);
  let t = 0;
  return stops.map((x, i) => {
    const leave = t / total, start = (t + x.travel) / total; t += x.travel + x.hold;
    const end = i === stops.length - 1 ? 1 : t / total, cutNext = i < stops.length - 1 && stops[i + 1].place !== x.place;
    return { ...x, index: i, leave, start, end, at: cutNext ? end - VEIL_SHARE * (end - start) : end };
  });
}

function requirePlaces(places) {
  const need = { surface: ['trainee', 'liftBase', 'climber'], lift: ['window', 'outlook'], harbor: ['transfer', 'dock'],
    yard: ['ship', 'berth', 'fabrication', 'handling', 'inspection', 'installation', 'airlock'] };
  for (const [place, keys] of Object.entries(need)) for (const k of keys) if (!places?.[place]?.[k]) throw new Error(`yard visit: ${place}.${k} is missing`);
}

// The viewing side of a place: past the lane plane nothing of the place can be hit, so every path there is free.
function side(place, boxes) {
  const n = unit(place.outward || [0, 0, 1]), volumes = place.volumes || [];
  const reach = Math.max(...[...volumes, ...boxes].flatMap(corners).map(c => dot(c, n)));
  return { n, volumes, blocks: [...volumes, ...(place.solids || [])], lane: reach + CAMERA_CLEARANCE_M + CORNER_M };
}
const port = (p, n) => { const outward = unit(p.outward || p.direction || n); return { position: p.position, outward: dot(outward, n) > 0.2 ? outward : n }; };
const clear = (a, b, s, r = CAMERA_CLEARANCE_M) => !s.volumes.some(v => segmentMeets(a, b, v, r));
const beyondLane = (eye, s) => dot(eye, s.n) >= s.lane - 1e-6;
const toLane = (eye, s) => add(eye, s.n, Math.max(0, s.lane - dot(eye, s.n)));

function sideHeading(s, azimuth, elevation) {
  const flat = Math.hypot(s.n[0], s.n[2]) > 0.3 ? unit([s.n[0], 0, s.n[2]]) : [0, 0, 1], yaw = Math.atan2(flat[0], flat[2]);
  return { yaw: yaw + azimuth * RAD, pitch: -(Math.abs(s.n[1]) > 0.7 ? Math.sign(s.n[1]) * (50 + elevation / 2) : elevation) * RAD };
}
const beside = (s, turns) => turns.map(([a, e]) => sideHeading(s, a, e));
function facing(outward, turns) {
  const h = looking(outward.map(v => -v));
  return turns.map(([a, e]) => ({ yaw: h.yaw + a * RAD, pitch: clamp(h.pitch - e * RAD, -STEEPEST, STEEPEST) }));
}

// A close view if the camera can move straight in from the lane; otherwise the same subject from outside the lane.
function detail(box, s, fov, view, headings, allowed = () => true) {
  const frames = headings.map(h => fit(box, h.yaw, h.pitch, fov, view));
  const c = centre(box);
  const wayIn = f => !s.blocks.some(v => segmentMeets(f.eye, toLane(f.eye, s), v, CAMERA_CLEARANCE_M));
  const inSight = f => !s.blocks.some(v => segmentMeets(f.eye, c, v) && !segmentMeets(c, c, v));
  const open = frames.find(f => wayIn(f) && inSight(f) && allowed(f));
  if (open) return { ...open, held: false };
  const outward = frames.filter(f => dot(axes(f.yaw, f.pitch).back, s.n) > 0.35), [whole] = beside(s, [[0, 20]]);
  const outside = (outward.length ? outward : [fit(box, whole.yaw, whole.pitch, fov, view)]).map(f => outsideLane(box, f, s, view));
  return { ...(outside.find(f => inSight(f) && allowed(f)) || outside.find(allowed) || outside[0]), held: true };
}

function outsideLane(box, frame, s, view) {
  let f = frame;
  for (let i = 0; i < 60 && !beyondLane(f.eye, s); i++) {
    const { back } = axes(f.yaw, f.pitch);
    f = fit(box, f.yaw, f.pitch, f.fov, view, f.depth + (s.lane - dot(f.eye, s.n)) / Math.max(0.2, dot(back, s.n)) + 0.01);
  }
  return f;
}

// Out to the lane, along it and in again, the corners rounded outside the work volumes.
function lanePath(a, b, s) {
  const pts = [a, toLane(a, s), toLane(b, s), b].filter((p, i, all) => !i || length(sub(p, all[i - 1])) > 1e-6), out = [pts[0]];
  for (let i = 1; i < pts.length - 1; i++) {
    const [p, q, r] = [pts[i - 1], pts[i], pts[i + 1]], reach = Math.min(CORNER_M, length(sub(q, p)) / 2, length(sub(r, q)) / 2);
    const from = add(q, unit(sub(p, q)), reach), to = add(q, unit(sub(r, q)), reach);
    for (let k = 0; k <= 8; k++) out.push(mix3(mix3(from, q, k / 8), mix3(q, to, k / 8), k / 8));
  }
  if (pts.length > 1) out.push(pts[pts.length - 1]);
  const at = [0];
  for (let i = 1; i < out.length; i++) at.push(at[i - 1] + length(sub(out[i], out[i - 1])));
  const total = at[at.length - 1];
  return t => {
    if (!(total > 0)) return a;
    const d = clamp(t, 0, 1) * total, i = Math.max(1, at.findIndex(v => v >= d));
    return mix3(out[i - 1], out[i], at[i] > at[i - 1] ? (d - at[i - 1]) / (at[i] - at[i - 1]) : 1);
  };
}

const depthRange = (eye, box) => {
  const far = Math.max(...corners(box).map(c => length(sub(c, eye))));
  return { near: Math.max(0.1, far / 4000), far: far * 20 };
};

function plan(places, view) {
  const { surface, lift, harbor, yard } = places, { aspect } = view;
  const wide = portraitFov(38, aspect), close = portraitFov(42, aspect), eyes = portraitFov(58, aspect);
  const dockRoom = SHUTTLE.length_m + 2 * SHUTTLE.radius_m;

  const hs = side(harbor, [harbor.transfer]), dock = port(harbor.dock, hs.n);
  const undocked = add(dock.position, dock.outward, UNDOCKED_LENGTHS * SHUTTLE.length_m);
  const envelope = around([...corners(yard.ship), ...corners(yard.envelope || yard.ship)]);
  const berthN = unit(yard.outward || [0, 0, 1]), berth = port(yard.berth, berthN);
  const shuttleAt = position => around([position, add(position, berth.outward, SHUTTLE.length_m)], SHUTTLE.radius_m), parkedShuttle = shuttleAt(berth.position);
  const cells = [yard.fabrication, yard.handling, yard.inspection], ys = side(yard, [envelope, parkedShuttle, ...cells]);
  ys.blocks.push(parkedShuttle, ...cells);
  for (const [name, s, p, run] of [['harbor.dock', hs, dock, UNDOCKED_LENGTHS * SHUTTLE.length_m], ['yard.berth', ys, berth, SHUTTLE.length_m]]) {
    if (!clear(p.position, add(p.position, p.outward, run), s, SHUTTLE.radius_m)) throw new Error(`yard visit: ${name} has a work volume in the shuttle's way`);
  }

  const whole = sideHeading(ys, mix(62, 34, clamp((aspect - 0.45) / 1.2, 0, 1)), 24);
  let reveal = fit(envelope, whole.yaw, whole.pitch, wide, view);
  for (let i = 0; i < 60 && !beyondLane(reveal.eye, ys); i++) reveal = fit(envelope, whole.yaw, whole.pitch, wide, view, reveal.depth * 1.08);
  const shipCentre = centre(envelope), span = length(sub(envelope.max, envelope.min));

  // The shuttle comes in along the berth's own line: far out, then to a waiting point outside the lane, then to the berth.
  const laneRun = Math.max(0, ys.lane - dot(berth.position, ys.n)) / dot(berth.outward, ys.n);
  const waiting = add(berth.position, berth.outward, laneRun + 4 * SHUTTLE.length_m), first = add(waiting, berth.outward, 3.2 * span), holdPoint = add(berth.position, berth.outward, HOLD_POINT_LENGTHS * SHUTTLE.length_m);
  if (!clear(berth.position, first, ys, SHUTTLE.radius_m)) throw new Error("yard visit: yard.berth has a work volume in the shuttle's way");
  const lineIn = around([berth.position, add(waiting, berth.outward, SHUTTLE.length_m)], SHUTTLE.radius_m);
  const besideTheLine = f => !segmentMeets(f.eye, toLane(f.eye, ys), lineIn, CAMERA_CLEARANCE_M) && !segmentMeets(reveal.eye, toLane(f.eye, ys), shuttleAt(waiting), CAMERA_CLEARANCE_M);
  const chase = t => {
    const s = mix3(first, waiting, 1 - (1 - t) ** 2.2), half = Math.tan(wide * RAD / 2);
    const behind = 2.6 * SHUTTLE.length_m / Math.min(1, Math.sqrt(aspect)), eye = add(add(s, berth.outward, SHUTTLE.length_m + behind), [0, 1, 0], 0.32 * behind);
    const mid = add(s, berth.outward, SHUTTLE.length_m / 2), toShuttle = looking(sub(mid, eye)), toShip = looking(sub(shipCentre, eye));
    const low = Math.atan((usableFrame(view.insets).bottom + 0.22) * half);
    return { eye, yaw: turn(toShuttle.yaw, toShip.yaw, 0.5), pitch: toShuttle.pitch - low, fov: wide, shuttle: { position: s, outward: berth.outward } };
  };

  const airlock = port(yard.airlock, ys.n);
  const frame = usableFrame(view.insets), below = y => Math.atan(y * Math.tan(eyes * RAD / 2));
  const faces = unit(yard.installation.outward || ys.n), bay = centre(yard.installation), workpiece = around([bay], WORKPIECE_M / 2);
  const worksite = () => {
    const near = () => detail(workpiece, ys, close, view, facing(faces, [[24, 12], [-24, 12], [50, 10], [-50, 10], [0, 40]]));
    if (!yard.worksite) return near();
    const eye = yard.worksite.position, h = looking(yard.worksite.direction || sub(bay, eye));
    if (ys.blocks.some(v => segmentMeets(eye, toLane(eye, ys), v, CAMERA_CLEARANCE_M))) return near();
    const narrow = aspect < 1 && yard.worker, fov = narrow ? eyes : close;
    const middle = narrow ? turn(h.yaw, looking(sub(yard.worker.position, eye)).yaw, 0.4) : h.yaw;
    return { eye, yaw: middle, pitch: h.pitch - Math.atan((frame.top + frame.bottom) / 2 * Math.tan(fov * RAD / 2)), fov, held: false };
  };
  const shots = {
    installation: worksite,
    surface: t => {
      const eye = add(surface.trainee, [0, EYE_HEIGHT_M, 0]), base = looking(sub(surface.liftBase, eye)), cab = looking(sub(surface.climber(t), eye));
      return { eye, yaw: turn(base.yaw, cab.yaw, 0.5), pitch: Math.max(base.pitch - below(frame.bottom), cab.pitch - below(0.8 * frame.top)), fov: eyes };
    },
    lift: t => { const eye = lift.window(t), h = looking(sub(lift.outlook(t), eye)); return { eye, yaw: h.yaw, pitch: h.pitch - below((frame.top + frame.bottom) / 2), fov: eyes }; },
    harbor: () => detail(harbor.transfer, hs, close, view, beside(hs, [[-28, 14], [28, 14], [0, 20], [0, 50]])),
    departure: t => {
      const run = around([dock.position, add(undocked, dock.outward, dockRoom)], SHUTTLE.radius_m);
      return { ...detail(run, hs, close, view, beside(hs, [[40, 16], [-40, 16], [60, 30], [-60, 30]])), shuttle: { position: mix3(dock.position, undocked, ease(t)), outward: dock.outward } };
    },
    approach: chase,
    reveal: () => ({ ...reveal, shuttle: { position: waiting, outward: berth.outward } }),
    berth: t => {
      const room = around([berth.position, add(berth.position, berth.outward, SHUTTLE.length_m)], 2 * SHUTTLE.radius_m);
      return { ...detail(room, ys, close, view, beside(ys, [[-48, 16], [48, 16], [-70, 30], [70, 30], [-110, 16], [110, 16]]), besideTheLine), shuttle: { position: mix3(holdPoint, berth.position, ease(t)), outward: berth.outward } };
    },
    fabrication: () => detail(yard.fabrication, ys, close, view, beside(ys, [[-30, 18], [30, 18], [0, 30], [0, 55]])),
    handling: () => detail(yard.handling, ys, close, view, beside(ys, [[24, 14], [-24, 14], [0, 30], [0, 55]])),
    inspection: () => detail(yard.inspection, ys, close, view, beside(ys, [[-16, 12], [16, 12], [0, 30], [0, 55]])),
    airlock: () => detail(around([airlock.position], 3), ys, close, view, facing(airlock.outward, [[12, 6], [-12, 10], [-35, 12], [35, 12], [0, 35]])),
  };
  const moving = new Set(['surface', 'lift', 'departure', 'approach', 'berth']), still = {};
  const shot = (id, t) => {
    if (id !== 'departure' && id !== 'berth' && moving.has(id)) return shots[id](t);
    still[id] ||= shots[id](1);
    if (id === 'departure') return { ...still[id], shuttle: { position: mix3(dock.position, undocked, ease(t)), outward: dock.outward } };
    if (id === 'berth') return { ...still[id], shuttle: { position: mix3(holdPoint, berth.position, ease(t)), outward: berth.outward } };
    return still[id];
  };
  const reach = Math.abs(dot(sub(yard.installation.max, bay), faces.map(Math.abs)));
  const worker = yard.worker ? { position: yard.worker.position, up: unit(yard.worker.outward || [0, 1, 0]) }
    : { position: add(add(bay, faces, reach + 0.5), [0, 1, 0], -WORKER_HEIGHT_M / 2), up: [0, 1, 0] };
  const parked = { harbor: { position: dock.position, outward: dock.outward }, yard: { position: berth.position, outward: berth.outward } };
  const subjects = { approach: shipCentre, reveal: shipCentre, berth: berth.position, fabrication: centre(yard.fabrication), handling: centre(yard.handling),
    inspection: centre(yard.inspection), installation: bay, airlock: airlock.position, harbor: centre(harbor.transfer), departure: dock.position };
  return { shot, subjects, holdPoint, worker: { ...worker, facing: faces.map(v => -v) }, sides: { harbor: hs, yard: ys }, parked, undocked, waiting,
    scenery: { surface: around([surface.trainee, surface.liftBase, surface.climber(1)], 200), lift: around([lift.window(0), lift.outlook(1), lift.window(1)], 200),
      harbor: around([...corners(harbor.transfer), undocked, dock.position], 60), yard: around([...corners(envelope), berth.position, waiting], 60) } };
}

function buildShuttle(THREE) {
  const g = new THREE.Group(), r = SHUTTLE.radius_m, L = SHUTTLE.length_m;
  const hull = new THREE.MeshStandardMaterial({ color: 0xc9cdd0, roughness: 0.55, metalness: 0.25 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x2a2f35, roughness: 0.6, metalness: 0.4 });
  const lit = new THREE.MeshStandardMaterial({ color: 0x1a1d22, emissive: 0xffd9a0, emissiveIntensity: 1.6 });
  const rail = new THREE.MeshStandardMaterial({ color: 0xe9b85a, roughness: 0.6 });
  const bell = new THREE.MeshStandardMaterial({ color: 0x6d6259, roughness: 0.45, metalness: 0.7, side: THREE.DoubleSide });
  const part = (name, geometry, material, x, y, z, along = true) => {
    const o = new THREE.Mesh(geometry, material); o.name = `Visit_Shuttle_${name}`; o.position.set(x, y, z); if (along) o.rotation.x = Math.PI / 2; g.add(o);
  };
  const ring = (name, radius, width, material, z) => part(name, new THREE.CylinderGeometry(radius, radius, width, 32), material, 0, 0, z);
  ring('Docking_Collar', 1.0, 0.8, dark, 0.4);
  part('Nose', new THREE.CylinderGeometry(r, 1.15, 1.5, 32), hull, 0, 0, 1.55);
  ring('Cabin', r, 5.6, hull, 5.1);
  for (const [i, z] of [2.4, 7.8].entries()) ring(`Frame_${i + 1}`, r + 0.07, 0.22, dark, z);
  for (const x of [-1, 1]) {
    for (let i = 0; i < 4; i++) part(`Window_${x < 0 ? 'Port' : 'Starboard'}_${i + 1}`, new THREE.CylinderGeometry(0.24, 0.24, 0.1, 20).rotateZ(Math.PI / 2), lit, x * (r - 0.02), 0.15, 3.4 + i * 1.15, false);
    part(`Hatch_Rail_${x < 0 ? 'Port' : 'Starboard'}`, new THREE.CylinderGeometry(0.035, 0.035, 4.8, 8), rail, x * (r * 0.72 + 0.1), r * 0.72 + 0.1, 5.1);
    part(`Radiator_${x < 0 ? 'Port' : 'Starboard'}`, new THREE.BoxGeometry(2.4, 0.08, 2.6), hull, x * (r + 1.3), 0, 9.9, false);
    part(`Radiator_Boom_${x < 0 ? 'Port' : 'Starboard'}`, new THREE.BoxGeometry(1.4, 0.16, 0.3), dark, x * (r - 0.3), 0, 9.9, false);
  }
  part('Truss_Core', new THREE.CylinderGeometry(0.7, 0.7, 4.2, 16), dark, 0, 0, 10);
  for (const [i, [x, y]] of [[1, 1], [-1, 1], [-1, -1], [1, -1]].entries()) {
    part(`Tank_${i + 1}`, new THREE.CapsuleGeometry(0.72, 1.7, 8, 20), hull, x * 1.05, y * 1.05, 9.7);
    part(`Thruster_Block_${i + 1}`, new THREE.BoxGeometry(0.5, 0.5, 0.6), dark, x * r * 0.72, y * r * 0.72, 7.3, false);
  }
  ring('Thrust_Plate', 1.7, 0.25, dark, 11.75);
  part('Engine_Bell', new THREE.CylinderGeometry(1.05, 0.35, L - 11.9, 28, 1, true), bell, 0, 0, (L + 11.9) / 2);
  g.name = 'Visit_Shuttle'; g.visible = false;
  return g;
}

// A suited worker at the installation bay, the human scale of the last close view: feet at the origin, +y up, facing -z with a tool in hand.
function buildWorker(THREE) {
  const g = new THREE.Group();
  const suit = new THREE.MeshStandardMaterial({ color: 0xe9ebec, roughness: 0.8 }), pack = new THREE.MeshStandardMaterial({ color: 0xaeb4b8, roughness: 0.7 });
  const visor = new THREE.MeshStandardMaterial({ color: 0x3a2a12, roughness: 0.2, metalness: 0.8 }), tool = new THREE.MeshStandardMaterial({ color: 0xe9b85a, roughness: 0.5 });
  const part = (name, geometry, material, [x, y, z], pitch = 0, roll = 0) => {
    const o = new THREE.Mesh(geometry, material); o.name = `Visit_Worker_${name}`; o.position.set(x, y, z); o.rotation.set(pitch, 0, roll); g.add(o);
  };
  part('Torso', new THREE.CapsuleGeometry(0.25, 0.36, 6, 16), suit, [0, 1.17, 0]);
  part('Life_Support', new THREE.BoxGeometry(0.46, 0.66, 0.24), pack, [0, 1.25, 0.32]);
  part('Helmet', new THREE.SphereGeometry(0.2, 20, 14), suit, [0, 1.7, 0]);
  part('Visor', new THREE.SphereGeometry(0.17, 20, 14), visor, [0, 1.7, -0.06]);
  for (const x of [-1, 1]) {
    const name = x < 0 ? 'Left' : 'Right';
    part(`${name}_Thigh`, new THREE.CapsuleGeometry(0.11, 0.3, 4, 12), suit, [x * 0.14, 0.7, -0.04], 0.2);
    part(`${name}_Shin`, new THREE.CapsuleGeometry(0.1, 0.3, 4, 12), suit, [x * 0.14, 0.3, 0], -0.15);
    part(`${name}_Boot`, new THREE.BoxGeometry(0.15, 0.12, 0.32), pack, [x * 0.14, 0.06, -0.04]);
    part(`${name}_Upper_Arm`, new THREE.CapsuleGeometry(0.085, 0.22, 4, 12), suit, [x * 0.34, 1.28, -0.08], 0.7, x * 0.25);
    part(`${name}_Forearm`, new THREE.CapsuleGeometry(0.075, 0.24, 4, 12), suit, [x * 0.27, 1.18, -0.36], 1.45, -x * 0.35);
  }
  part('Driver_Body', new THREE.CylinderGeometry(0.06, 0.06, 0.34, 14), tool, [0.18, 1.2, -0.6], Math.PI / 2);
  part('Driver_Grip', new THREE.BoxGeometry(0.05, 0.2, 0.07), pack, [0.18, 1.08, -0.52]);
  part('Foot_Restraint', new THREE.BoxGeometry(0.7, 0.05, 0.5), tool, [0, -0.03, 0]);
  g.name = 'Visit_Worker'; g.visible = false;
  return g;
}

export function createYardVisit(THREE, places) {
  requirePlaces(places);
  const stops = timeline(STOPS), plans = new Map(), shuttle = buildShuttle(THREE), worker = buildWorker(THREE), group = new THREE.Group();
  group.name = 'Yard_Visit'; group.add(shuttle, worker);

  const viewOf = v => { const aspect = clamp(v?.aspect || 16 / 9, 0.3, 4); return { aspect, reducedMotion: !!v?.reducedMotion, insets: v?.insets || defaultInsets(aspect) }; };
  const planned = view => {
    const key = JSON.stringify([view.aspect, view.insets]);
    if (!plans.has(key)) { if (plans.size > 4) plans.clear(); plans.set(key, plan(places, view)); }
    return plans.get(key);
  };
  const place = s => {
    shuttle.visible = !!s;
    if (!s) return;
    shuttle.position.set(...s.position);
    const back = looking(s.outward.map(v => -v));
    shuttle.rotation.set(back.pitch, back.yaw, 0, 'YXZ');
  };
  const standWorker = (w, seen) => {
    worker.visible = seen;
    if (!seen) return;
    worker.position.set(...w.position); worker.up.set(...w.up); worker.lookAt(...add(w.position, w.facing, -1));
  };
  const lookedAt = (pose, subject) => add(pose.eye, axes(pose.yaw, pose.pitch).back, -length(sub(subject, pose.eye)));
  // Between two stops the camera keeps to the line between their subjects, so the way there is never a view of empty space.
  const travel = (p, a, b, [from, to], place, t) => {
    const k = ease(t), eye = lanePath(a.eye, b.eye, p.sides[place])(k);
    const { yaw, pitch } = looking(sub(mix3(lookedAt(a, p.subjects[from]), lookedAt(b, p.subjects[to]), k), eye));
    return { eye, yaw, pitch, fov: mix(a.fov, b.fov, k) };
  };
  const finish = (p, stop, local, pose, caption, veil, extra) => {
    place(pose.shuttle);
    standWorker(p.worker, stop.place === 'yard');
    return { place: stop.place, stop: stop.id, index: stop.index, stage: stop.stage, local, caption, eye: pose.eye, yaw: pose.yaw, pitch: pose.pitch,
      fov: pose.fov, ...depthRange(pose.eye, p.scenery[stop.place]), veil, held: !!pose.held, shuttle: pose.shuttle || null, ...extra };
  };
  const captionOf = s => ({ number: s.index + 1, of: stops.length, title: s.title, text: s.text, basis: s.basis });

  function seek(progress, options) {
    const view = viewOf(options), p = planned(view), u = clamp(Number.isFinite(progress) ? progress : 0, 0, 1);
    let i = stops.findIndex(s => u <= s.end); if (i < 0) i = stops.length - 1;
    let stop = stops[i];
    if (view.reducedMotion) {
      if (i && u < (stop.leave + stop.start) / 2) stop = stops[i - 1];
      return finish(p, stop, 1, p.shot(stop.id, 1), captionOf(stop), 0, { moving: false });
    }
    if (u < stop.start) {
      const t = (u - stop.leave) / (stop.start - stop.leave), from = stops[i - 1], b = p.shot(stop.id, 0);
      const arriving = stop.id === 'berth' && { ...b.shuttle, position: mix3(p.waiting, p.holdPoint, ease(t)) };
      return finish(p, stop, 0, { ...travel(p, p.shot(from.id, 1), b, [from.id, stop.id], stop.place, t), shuttle: arriving || b.shuttle || (stop.place === 'yard' ? p.parked.yard : null) },
        captionOf(t < 0.5 ? from : stop), 0, { moving: true });
    }
    const t = (u - stop.start) / (stop.end - stop.start), next = stops[i + 1], pose = p.shot(stop.id, t);
    const cutIn = i > 0 && stops[i - 1].place !== stop.place, cutOut = next && next.place !== stop.place;
    const veil = Math.max(cutIn ? 1 - t / VEIL_SHARE : 0, cutOut ? 1 - (1 - t) / VEIL_SHARE : 0, 0);
    const docked = stop.place === 'yard' && i > stops.findIndex(s => s.id === 'berth') ? p.parked.yard : stop.id === 'harbor' ? p.parked.harbor : null;
    return finish(p, stop, t, { ...pose, shuttle: pose.shuttle || docked }, captionOf(stop), veil, { moving: false });
  }

  // From any stop back to Luna Harbor. Before the shuttle has reached the berth there is nothing to leave, so it is a cut.
  function returnFrom(progress) {
    const start = clamp(Number.isFinite(progress) ? progress : 0, 0, 1), harborStop = stops.find(s => s.id === 'departure'), berthStop = stops.find(s => s.id === 'berth');
    return { seek(t, options) {
      const view = viewOf(options), p = planned(view), u = clamp(Number.isFinite(t) ? t : 0, 0, 1), from = seek(start, options), dock = p.shot('departure', 0);
      const caption = where => ({ number: null, of: null, ...RETURN_CAPTIONS[where], basis: 'STAGED' });
      const atHarbor = (local, veil) => finish(p, harborStop, local, { ...dock, shuttle: { ...p.parked.harbor, position: mix3(p.undocked, p.parked.harbor.position, ease(local)) } }, caption('harbor'), veil, { moving: false });
      if (from.index < berthStop.index) return atHarbor(1, 0);
      const berth = p.shot('berth', 1);
      if (view.reducedMotion) return u < 0.5 ? finish(p, berthStop, 1, berth, caption('yard'), 0, { moving: false }) : atHarbor(1, 0);
      if (u < 0.4) return finish(p, berthStop, 1, { ...travel(p, from, berth, [from.stop, 'berth'], 'yard', u / 0.4), shuttle: from.shuttle }, caption('yard'), 0, { moving: true });
      if (u < 0.7) {
        const k = (u - 0.4) / 0.3, leaving = { ...from.shuttle, position: mix3(from.shuttle.position, p.waiting, ease(k)) };
        return finish(p, berthStop, 1, { ...berth, shuttle: leaving }, caption('yard'), Math.max(0, 1 - (1 - k) / VEIL_SHARE), { moving: false });
      }
      const k = (u - 0.7) / 0.3;
      return atHarbor(k, Math.max(0, 1 - k / VEIL_SHARE));
    } };
  }

  return { group, stops: stops.map(s => ({ id: s.id, place: s.place, stage: s.stage, start: s.start, at: s.at, caption: captionOf(s) })), seek, returnFrom,
    next: progress => (stops.find(s => s.at > progress + 1e-9) || stops[stops.length - 1]).at,
    previous: progress => ([...stops].reverse().find(s => s.at < progress - 1e-9) || stops[0]).at,
    apply(camera, pose) {
      camera.position.set(...pose.eye); camera.rotation.set(pose.pitch, pose.yaw, 0, 'YXZ');
      camera.fov = pose.fov; camera.near = pose.near; camera.far = pose.far; camera.updateProjectionMatrix();
    },
    dispose() { group.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); group.removeFromParent(); group.clear(); plans.clear(); } };
}
