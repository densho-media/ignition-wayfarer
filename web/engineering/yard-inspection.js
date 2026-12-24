// Luna Yard · inspection and repair station (#177, program #172). Simulated layout and timing for Technology 43 ISM-37: inspection robots
// scan a part, record lot, tool and process, and quarantine what fails.
//   inspectionAt(progress, scenario)    the pure state: phase, records, release, pose. No three.js, clock or memory of earlier seeks.
//   state.inspection                    'pass' means released and nothing else does; 'fail' and 'unchecked' stay behind the gate.
//   installProgress(state, wanted)      the installation gate for the host: 0 until this lot has passed and left the station.
//   createYardInspection(THREE, opts)   the drawn station: { group, anchors, seek, dispose }. The host owns renderer, lights and clock.
// Station frame: +x along the line toward installation, +y away from the bed, -z toward quarantine; metres.

export const SCENARIOS = {
  pass: ['receive', 'lock', 'scan', 'assess', 'release', 'transfer'],
  repair: ['receive', 'lock', 'scan', 'assess', 'found', 'quarantine', 'remove', 'refill', 'dress', 'return', 'rescan', 'assess', 'release', 'transfer'],
  hold: ['receive', 'lock', 'scan', 'assess', 'found', 'quarantine', 'held'],
  unchecked: ['receive', 'refused'],
};
const FAULTY = new Set(['repair', 'hold']);

const PHASES = {
  receive: { weight: 10, tool: 'Pallet shuttle', process: 'Receipt', title: 'The set arrives', text: 'A shuttle brings the set in. Every piece is clamped in its tray, so nothing drifts.' },
  lock: { weight: 5, tool: 'Pallet locks', process: 'Fixturing', title: 'Held for inspection', text: 'Four locks hold the pallet still while the scanner moves.' },
  scan: { weight: 30, tool: 'Line scanner', process: 'Surface scan', title: 'Scanning the surface', text: 'The gantry draws a line of light across the set and records the surface it has seen.' },
  assess: { weight: 8, tool: 'Inspection record', process: 'Assessment', title: 'Reading the record', text: 'The scan is checked for breaks in the surface. Until that is done, the set stays here.' },
  found: { weight: 6, tool: 'Inspection record', process: 'Marking', title: 'A flaw is found', text: 'One piece has a crack where its post meets the flange. The whole set fails and the piece is marked.' },
  quarantine: { weight: 10, tool: 'Pallet shuttle', process: 'Quarantine', title: 'Into quarantine', text: 'The failed set leaves the line. The gate to installation stays shut.' },
  held: { weight: 12, tool: 'Quarantine bay', process: 'Hold', title: 'Held in quarantine', text: 'Without a repair and a new scan, this set goes no further.' },
  remove: { weight: 12, tool: 'Cutter', process: 'Material removal', title: 'Cutting out the crack', text: 'The arm cuts the crack away under a hood that catches the chips.' },
  refill: { weight: 12, tool: 'Deposition nozzle', process: 'Metal deposition', title: 'Filling the groove', text: 'New metal is laid along the groove, bead by bead.' },
  dress: { weight: 9, tool: 'Dressing wheel', process: 'Surface dressing', title: 'Dressing the repair', text: 'The repair is worked level. It is still unproven, so the set stays failed.' },
  return: { weight: 9, tool: 'Pallet shuttle', process: 'Return for rescan', title: 'Back to the scanner', text: 'A repair does not release the set. It has to be scanned again.' },
  rescan: { weight: 16, tool: 'Line scanner', process: 'Repair rescan', title: 'Scanning the repair', text: 'The scanner covers the repaired surface, which the first scan no longer describes.' },
  release: { weight: 6, tool: 'Installation gate', process: 'Release', title: 'The gate opens', text: 'The record is complete and clear, so the gate opens for this set.' },
  transfer: { weight: 14, tool: 'Pallet shuttle', process: 'Transfer', title: 'On to installation', text: 'The set leaves the station with its record.' },
  refused: { weight: 14, tool: 'Installation gate', process: 'Release request', title: 'Stopped at the gate', text: 'This set was never scanned, so the gate does not open.' },
};

const clamp01 = v => v > 0 ? Math.min(1, v) : 0;
const span = (u, a, b) => clamp01((u - a) / (b - a));
const ease = u => u * u * (3 - 2 * u);
const mix = (a, b, u) => a + (b - a) * u;

function completePhase(evidence, id) {
  const e = { ...evidence };
  let outcome = 'done';
  if (id === 'scan' || id === 'rescan') { e.surface = 'recorded'; outcome = 'recorded'; }
  if (id === 'remove' || id === 'refill' || id === 'dress') { e.surface = 'altered'; e.verdict = 'fail'; }
  if (id === 'dress') { e.flaw = false; e.repaired = true; }
  if (id === 'assess') outcome = e.verdict = assessment(e);
  if (id === 'refused') outcome = 'refused';
  if (id === 'held') outcome = 'held';
  return { evidence: e, outcome };
}
const assessment = e => e.surface !== 'recorded' ? 'unchecked' : e.flaw ? 'fail' : 'pass';

export function inspectionAt(progress, scenario = 'pass', lot = 'Sample lot') {
  const route = SCENARIOS[scenario];
  if (!route) throw new RangeError(`unknown inspection scenario: ${scenario}`);
  const p = clamp01(Number(progress)), total = route.reduce((sum, id) => sum + PHASES[id].weight, 0);
  let evidence = { surface: 'unseen', verdict: 'unchecked', flaw: FAULTY.has(scenario), repaired: false };
  const records = [];
  let index = 0, begun = 0;
  for (; index < route.length; index++) {
    const id = route[index], end = begun + PHASES[id].weight;
    const over = p * total >= end - 1e-9;
    if (over) {
      const done = completePhase(evidence, id);
      evidence = done.evidence;
      records.push({ lot, tool: PHASES[id].tool, process: PHASES[id].process, outcome: done.outcome });
    }
    if (!over || index === route.length - 1) break;
    begun = end;
  }
  const id = route[index], u = clamp01((p * total - begun) / PHASES[id].weight);
  const released = evidence.verdict === 'pass';
  return {
    scenario, progress: p, phase: id, index, phases: route.length, phaseProgress: u, lot, tool: PHASES[id].tool, process: PHASES[id].process,
    title: PHASES[id].title, text: PHASES[id].text, status: 'SIMULATION', ref: 'ISM-37',
    inspection: evidence.verdict, released, complete: released && id === 'transfer' && u === 1,
    records, pose: poseOf(route, index, u, evidence, released),
  };
}

export const installProgress = (state, wanted) => state.complete ? clamp01(Number(wanted)) : 0;

// Phase starting point on the timeline, for stop buttons and for the host's own sequence.
export function phaseStops(scenario = 'pass') {
  const route = SCENARIOS[scenario], total = route.reduce((sum, id) => sum + PHASES[id].weight, 0);
  let at = 0;
  return route.map(id => { const stop = { phase: id, at: at / total }; at += PHASES[id].weight; return stop; });
}

function poseOf(route, index, u, evidence, released) {
  const id = route[index], done = x => route.indexOf(x) >= 0 && route.indexOf(x) < index, during = (x, v, after = 1) => id === x ? v : done(x) ? after : 0;
  const inCell = during('receive', ease(u)), away = during('quarantine', ease(span(u, 0.18, 1))) - during('return', ease(span(u, 0, 0.82)));
  const out = released ? during('transfer', ease(u)) : 0, refused = during('refused', ease(span(u, 0, 0.45)));
  const sweep = during('scan', span(u, 0.04, 0.96)), repairSweep = during('rescan', span(u, 0.12, 0.88));
  const work = ['remove', 'refill', 'dress'].indexOf(id);
  const reach = work < 0 ? 0 : ease(span(u, 0.08, 0.3)) * (1 - ease(span(u, 0.8, 1)));
  const effort = work < 0 ? 0 : span(u, 0.32, 0.78);
  const locks = id === 'lock' ? ease(u) : id === 'return' ? ease(span(u, 0.85, 1)) : id === 'quarantine' ? 1 - ease(span(u, 0, 0.18))
    : id === 'release' ? 1 - ease(span(u, 0.5, 1)) : ['scan', 'assess', 'found', 'rescan'].includes(id) ? 1 : 0;
  return {
    inCell, away: Math.max(0, away), out, refused, locks, sweep,
    repairSweep, scanning: id === 'scan' && sweep > 0 && sweep < 1, rescanning: id === 'rescan' && repairSweep > 0 && repairSweep < 1,
    gate: released ? during('release', ease(span(u, 0, 0.7))) : 0,
    turret: work >= 0 ? work - (work ? 1 - ease(span(u, 0, 0.08)) : 0) : id === 'return' ? 2 + ease(span(u, 0, 0.3)) : 0, reach, effort: work >= 0 ? effort : 0,
    marked: evidence.flaw && evidence.verdict === 'fail', cut: during('remove', effort), fill: during('refill', effort), dressed: during('dress', effort),
    altered: done('remove') || (id === 'remove' && effort > 0), focus: id === 'transfer' ? 'release' : id === 'refused' || id === 'release' ? 'gate' : away > 0.5 ? 'quarantine' : 'cell',
  };
}

// Head position over the part for the two lanes of the full scan: out along the far half, back along the near half.
export function scanHead(sweep, [sx, , sz], overrun = 0.5) {
  const lane = sweep < 0.5 ? 0 : 1, v = lane ? ease(span(sweep, 0.54, 1)) : ease(span(sweep, 0, 0.46)), reach = sx / 2 + overrun;
  const shift = ease(span(sweep, 0.46, 0.54));
  return { lane, x: lane ? mix(reach, -reach, v) : mix(-reach, reach, v), z: mix(-sz / 4, sz / 4, shift) };
}
export function surfaceSeen(sweep, x, z, size) {
  if (sweep >= 1) return true;
  const head = scanHead(sweep, size), lane = z < 0 ? 0 : 1;
  if (sweep <= 0 || lane > head.lane) return false;
  return lane < head.lane || (lane ? x >= head.x : x <= head.x);
}

export function stationLayout(size) {
  const [sx, sy, sz] = size, pitch = sx + 1.4, deck = 0.62, park = sx / 2 + 0.5;
  const gate = sx / 2 + 1.25, release = gate + sx / 2 + 0.9;
  return { size, deck, park, inbound: -pitch, gate, stop: gate - sx / 2 - 0.45, release, quarantine: -(sz + 2.3), gauge: sz + 1.0, clear: deck + sy + 0.75, top: deck + sy + 1.6 };
}

// The stand-in: a tray of 18 grip fixtures the size of the Brow panel fixtures (forward_shield.brow_panel_fixtures), flange down, so the joint
// between post and flange faces the scanner. The host may pass its own tray as `payload`, with `items` [{ x, z, radius }] for the record board
// and `flawAt`, the centre of the cracked joint, both in the payload's own bounds: x and z from the centre, y from the underside.
const SAMPLE = { size: [2.4, 0.255, 1.6], columns: 6, rows: 3, pitch: [0.385, 0.5], tray: 0.08, flange: { radius: 0.16, height: 0.025 }, post: { radius: 0.08, height: 0.15 }, cracked: 16 };
const JOINT_ARC = 0.9, JOINT_BEADS = 17;

export function createYardInspection(THREE, { size, payload = null, flawAt = null, items = null, lot = 'Sample lot' } = {}) {
  const partSize = size || (payload ? new THREE.Box3().setFromObject(payload).getSize(new THREE.Vector3()).toArray() : SAMPLE.size);
  if (partSize.length !== 3 || !partSize.every(v => Number.isFinite(v) && v > 0)) throw new RangeError('the inspected part needs three positive dimensions');
  const [sx, sy, sz] = partSize, L = stationLayout(partSize), k = Math.min(1.6, Math.max(0.7, Math.min(sx / 2.4, sz / SAMPLE.size[2])));
  const V = (x, y, z) => new THREE.Vector3(x, y, z), group = new THREE.Group(), owned = new Set(), restore = [];
  group.name = 'YARD_INSPECTION';
  const own = x => { owned.add(x); return x; };
  const metal = (color, roughness = 0.5, metalness = 0.6) => own(new THREE.MeshStandardMaterial({ color, roughness, metalness }));
  const lamp = (color, intensity = 1.4) => own(new THREE.MeshStandardMaterial({ color: 0x10141a, emissive: color, emissiveIntensity: intensity, roughness: 0.6 }));
  const M = { frame: metal(0x8d98a5, 0.55), rail: metal(0xc3ccd6, 0.32, 0.85), body: metal(0x2b323c, 0.6, 0.35), shell: metal(0xdfe4e8, 0.55, 0.1), mover: metal(0xd9932f, 0.5, 0.25),
    part: metal(0xaab2bb, 0.38, 0.8), dark: metal(0x090b0e, 0.95, 0.1), fresh: metal(0xe6ebf0, 0.25, 0.85), cyan: lamp(0x74d7e8, 1.6), good: lamp(0x4fc777, 0.9), warn: lamp(0xe9a52f, 0.9), bad: lamp(0xf2453a, 0.9) };
  M.hood = own(new THREE.MeshStandardMaterial({ color: 0x9fc6d6, roughness: 0.15, metalness: 0, transparent: true, opacity: 0.32, depthWrite: false, side: THREE.DoubleSide }));
  M.tray = metal(0x4a5563, 0.6, 0.4);
  M.hot = lamp(0xffa64a, 3);
  const G = { box: own(new THREE.BoxGeometry(1, 1, 1)), rod: own(new THREE.CylinderGeometry(1, 1, 1, 18)), cup: own(new THREE.CylinderGeometry(1, 1.15, 1, 28, 1, true)), disc: own(new THREE.CircleGeometry(1, 32).rotateX(-Math.PI / 2)),
    ring: own(new THREE.TorusGeometry(1, 0.09, 8, 40).rotateX(Math.PI / 2)), cone: own(new THREE.CylinderGeometry(1, 0.35, 1, 18)) };

  const node = (parent, name, x = 0, y = 0, z = 0) => { const o = new THREE.Group(); o.name = name; o.position.set(x, y, z); parent.add(o); return o; };
  const mesh = (parent, geo, mat, at, scale, name = '') => { const o = new THREE.Mesh(geo, mat); o.position.set(...at); o.scale.set(...scale); o.name = name; parent.add(o); return o; };
  const boxes = (parent, mat, list, name) => {
    const o = new THREE.InstancedMesh(G.box, mat, list.length), m = new THREE.Matrix4(), q = new THREE.Quaternion(), X = V(1, 0, 0);
    list.forEach(([a, b, w, h = w], i) => {
      const from = V(...a), dir = V(...b).sub(from), length = dir.length();
      q.setFromUnitVectors(X, dir.clone().normalize());
      o.setMatrixAt(i, m.compose(from.addScaledVector(dir, 0.5), q, V(length, h, w)));
    });
    o.name = name; o.computeBoundingBox(); o.computeBoundingSphere(); parent.add(o); own(o);
    return o;
  };

  // ---- the bed: an open truss under the line and the quarantine siding
  const fixed = node(group, 'INSPECTION_BED');
  const west = L.inbound - sx / 2 - 0.5, east = L.release + sx / 2 + 0.5, half = L.gauge / 2, back = L.quarantine - sz / 2 - 0.5;
  function truss(along, from, to, lo, hi, y0, y1) {
    const at = (s, t, y) => along === 'x' ? [s, y, t] : [t, y, s], out = [], n = Math.max(2, Math.round(Math.abs(to - from) / 1.25));
    for (const t of [lo, hi]) for (const y of [y0, y1]) out.push([at(from, t, y), at(to, t, y), 0.075]);
    for (let i = 0; i <= n; i++) {
      const s = mix(from, to, i / n), e = mix(from, to, (i + 1) / n);
      out.push([at(s, lo, y1), at(s, hi, y1), 0.05], [at(s, lo, y0), at(s, lo, y1), 0.05], [at(s, hi, y0), at(s, hi, y1), 0.05]);
      if (i < n) out.push([at(s, lo, i % 2 ? y1 : y0), at(e, lo, i % 2 ? y0 : y1), 0.04], [at(s, hi, i % 2 ? y1 : y0), at(e, hi, i % 2 ? y0 : y1), 0.04], [at(s, lo, y0), at(e, hi, y0), 0.04]);
    }
    return out;
  }
  boxes(fixed, M.frame, [...truss('x', west, east, -half, half, -0.95, 0), ...truss('z', -half, back, -sx / 2 - 0.35, sx / 2 + 0.35, -0.95, 0)], 'INSPECTION_TRUSS');
  boxes(fixed, M.rail, [
    ...[-half, half].map(z => [[-L.park - 0.4, 0.09, z], [L.park + 0.35, 0.09, z], 0.12, 0.1]),
    ...[-sz * 0.28, sz * 0.28].map(z => [[west, 0.12, z], [east, 0.12, z], 0.09, 0.16]),
    ...[-sx * 0.32, sx * 0.32].map(x => [[x, 0.12, half - 0.25], [x, 0.12, back], 0.09, 0.16]),
  ], 'INSPECTION_RAILS');

  // ---- the quarantine bay: marked posts and a status bar at its mouth
  const bayX = sx / 2 + 0.35, mouth = L.quarantine + sz / 2 + 0.35, bayTop = L.deck + sy + 0.35;
  boxes(fixed, M.mover, [[-bayX, mouth], [bayX, mouth], [-bayX, back], [bayX, back]].map(([x, z]) => [[x, 0, z], [x, bayTop, z], 0.11]), 'QUARANTINE_POSTS');
  const bayLamp = boxes(fixed, M.body, [[[-bayX, bayTop, back], [bayX, bayTop, back], 0.12], [[-bayX, bayTop, back], [-bayX, bayTop, mouth], 0.12], [[bayX, bayTop, back], [bayX, bayTop, mouth], 0.12]], 'QUARANTINE_LAMP');

  // ---- the installation gate: two blades across the line, closed unless this lot has passed
  const gate = node(group, 'INSTALLATION_GATE', L.gate), gateHalf = half + 0.1, bladeTop = L.deck + sy + 0.2, header = bladeTop + 0.35;
  boxes(gate, M.shell, [[[0, 0, -gateHalf], [0, header, -gateHalf], 0.2], [[0, 0, gateHalf], [0, header, gateHalf], 0.2], [[0, header, -gateHalf - 0.1], [0, header, gateHalf + 0.1], 0.22]], 'GATE_FRAME');
  const blades = [-1, 1].map(side => {
    const hinge = node(gate, `GATE_BLADE_${side < 0 ? 'FAR' : 'NEAR'}`, 0.16, 0, side * (gateHalf - 0.06));
    const bars = [0.42, 0.6, 0.78, 0.96].map(f => [[0, bladeTop * f, 0], [0, bladeTop * f, -side * (gateHalf - 0.12)], 0.07, 0.09]);
    boxes(hinge, M.mover, bars, 'GATE_BARS');
    return { hinge, side };
  });

  // ---- the record board over the gate: one cell per patch of surface, and a sign whose shape gives the verdict without colour
  const board = node(gate, 'RECORD_BOARD', 0, header + 0.2, 0), cols = 36, rows = 18, boardW = Math.max(1.7, sx * 0.85), cell = boardW / cols, boardH = cell * rows;
  board.rotation.x = -0.18;
  mesh(board, G.box, M.body, [0, boardH / 2 + 0.05, 0], [boardW + 0.95 * k, boardH + 0.16, 0.09], 'RECORD_PANEL');
  const cells = new THREE.InstancedMesh(G.box, own(new THREE.MeshBasicMaterial({ color: 0xffffff })), cols * rows);
  cells.name = 'RECORD_CELLS'; own(cells); board.add(cells);
  const cellX = i => ((i % cols) + 0.5) / cols - 0.5, cellZ = i => (Math.floor(i / cols) + 0.5) / rows - 0.5;
  for (let i = 0, m = new THREE.Matrix4(); i < cols * rows; i++) cells.setMatrixAt(i, m.compose(V(cellX(i) * boardW - 0.4 * k, boardH * (0.5 - cellZ(i)) + 0.05, 0.055), new THREE.Quaternion(), V(cell * 0.82, cell * 0.82, 0.02)));
  const C = Object.fromEntries(Object.entries({ blank: 0x1c2530, bed: 0x2b5663, seen: 0x4fa9bb, flaw: 0xff7f73, altered: 0xe9b85a }).map(([n, c]) => [n, new THREE.Color(c)]));
  for (let i = 0; i < cols * rows; i++) cells.setColorAt(i, C.blank);
  cells.computeBoundingSphere();
  const signs = node(board, 'VERDICT_SIGN', boardW / 2 + 0.05 * k, boardH / 2 + 0.05, 0.08), r = 0.22 * k;
  const SIGN = {
    unchecked: boxes(signs, M.warn, [[[-r, 0, 0], [-r * 0.45, 0, 0], 0.06, 0.08 * k], [[-r * 0.25, 0, 0], [r * 0.25, 0, 0], 0.06, 0.08 * k], [[r * 0.45, 0, 0], [r, 0, 0], 0.06, 0.08 * k]], 'SIGN_UNCHECKED'),
    fail: boxes(signs, M.bad, [[[-r, -r, 0], [r, r, 0], 0.06, 0.09 * k], [[-r, r, 0], [r, -r, 0], 0.06, 0.09 * k]], 'SIGN_FAIL'),
    pass: boxes(signs, M.good, [[[-r, 0, 0], [-r * 0.25, -r * 0.8, 0], 0.06, 0.09 * k], [[-r * 0.32, -r * 0.8, 0], [r, r * 0.85, 0], 0.06, 0.09 * k]], 'SIGN_PASS'),
  };

  // ---- the pallet and its part
  const carrier = node(group, 'INSPECTION_CARRIER'), deckY = L.deck;
  boxes(carrier, M.body, [[[-sx / 2, 0.42, 0], [sx / 2, 0.42, 0], sz * 0.98, 0.12], [[-sx * 0.4, 0.28, 0], [sx * 0.4, 0.28, 0], sz * 0.72, 0.16]], 'PALLET');
  boxes(carrier, M.mover, [-1, 1].flatMap(a => [-1, 1].map(b => [[a * sx * 0.36, 0.42, b * (sz / 2 + 0.05)], [a * sx * 0.36, deckY + 0.12, b * (sz / 2 + 0.05)], 0.08, 0.16])), 'PALLET_GRIPS');
  const part = node(carrier, 'INSPECTED_PART', 0, deckY, 0);
  if (payload) {
    const box = new THREE.Box3().setFromObject(payload), c = box.getCenter(V(0, 0, 0)), parent = payload.parent, at = payload.position.clone();
    const holder = node(part, 'PAYLOAD', -c.x, -box.min.y, -c.z);
    holder.add(payload);
    restore.push(() => { payload.position.copy(at); parent ? parent.add(payload) : payload.removeFromParent(); });
  }
  const fx = sx / SAMPLE.size[0], fy = sy / SAMPLE.size[1], fz = sz / SAMPLE.size[2], fit = Math.min(fx, fz);
  const pieces = items || (payload ? [] : Array.from({ length: SAMPLE.columns * SAMPLE.rows }, (_, i) => ({ x: (i % SAMPLE.columns - (SAMPLE.columns - 1) / 2) * SAMPLE.pitch[0] * fx,
    z: (Math.floor(i / SAMPLE.columns) - (SAMPLE.rows - 1) / 2) * SAMPLE.pitch[1] * fz, radius: SAMPLE.flange.radius * fit })));
  if (!payload) sampleSet();
  const flaw = flawAt || (payload ? [sx * 0.21, sy, 0] : [pieces[SAMPLE.cracked].x, (SAMPLE.tray + SAMPLE.flange.height) * fy, pieces[SAMPLE.cracked].z]);
  const joint = (payload ? SAMPLE.post.radius * k : SAMPLE.post.radius * fit), around = 0.2 * k;

  function sampleSet() {
    const { tray, flange, post } = SAMPLE, m = new THREE.Matrix4(), q = new THREE.Quaternion(), top = tray * fy, clip = flange.radius * fit;
    mesh(part, G.box, M.tray, [0, top / 2, 0], [sx, top, sz], 'SAMPLE_TRAY');
    for (const [name, radius, from, height] of [['SAMPLE_FLANGES', flange.radius, tray, flange.height], ['SAMPLE_POSTS', post.radius, tray + flange.height, post.height]]) {
      const o = new THREE.InstancedMesh(G.rod, M.part, pieces.length);
      pieces.forEach((c, i) => o.setMatrixAt(i, m.compose(V(c.x, (from + height / 2) * fy, c.z), q, V(radius * fit, height * fy, radius * fit))));
      o.name = name; o.computeBoundingBox(); o.computeBoundingSphere(); part.add(o); own(o);
    }
    boxes(part, M.mover, pieces.flatMap(c => [-1, 1].map(a => [[c.x + a * clip * 0.86, top * 1.25, c.z - clip * 0.2], [c.x + a * clip * 0.86, top * 1.25, c.z + clip * 0.2], 0.05 * fit, top * 0.6])), 'SAMPLE_CLIPS');
  }

  // The scan exists only as light on the surface: a line where the head points and a tint where the record is complete.
  const scan = { uHead: { value: new THREE.Vector4() }, uSeen: { value: new THREE.Vector4() }, uSite: { value: new THREE.Vector4(flaw[0], flaw[2], around, 0) } };
  const surfaces = [];
  part.updateMatrixWorld(true); group.updateMatrixWorld(true);
  const partInverse = part.matrixWorld.clone().invert();
  part.traverse(o => {
    if (!o.isMesh) return;
    const original = o.material, toPart = { value: partInverse.clone().multiply(o.matrixWorld) };
    const patched = [].concat(original).map(source => {
      const m = own(source.clone());
      m.onBeforeCompile = shader => {
        Object.assign(shader.uniforms, scan, { uToPart: toPart });
        shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 uToPart; varying vec3 vPart; varying vec3 vUp;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\nmat4 toPart = uToPart;\n#ifdef USE_INSTANCING\ntoPart = uToPart * instanceMatrix;\n#endif\nvPart = (toPart * vec4(transformed, 1.0)).xyz; vUp = mat3(toPart) * normal;');
        shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec4 uHead; uniform vec4 uSeen; uniform vec4 uSite; varying vec3 vPart; varying vec3 vUp;')
          .replace('#include <opaque_fragment>', `
            float facing = step(0.35, normalize(vUp).y);
            float farLane = step(vPart.z, 0.0);
            float seen = max(uSeen.z, mix(step(uSeen.y, vPart.x), step(vPart.x, uSeen.x), farLane));
            float site = step(distance(vPart.xz, uSite.xy), uSite.z);
            seen = mix(seen, step(vPart.x, uSite.w), site * uSeen.w);
            vec2 grid = abs(fract(vPart.xz * 9.0) - 0.5);
            float mesh = smoothstep(0.44, 0.48, max(grid.x, grid.y));
            outgoingLight = mix(outgoingLight, vec3(0.07, 0.36, 0.43), facing * seen * (0.2 + 0.4 * mesh));
            float beam = uHead.w * step(abs(vPart.z - uHead.y), uHead.z);
            outgoingLight += facing * beam * vec3(0.35, 1.5, 1.8) * exp(-pow((vPart.x - uHead.x) / 0.022, 2.0));
            #include <opaque_fragment>`);
      };
      m.customProgramCacheKey = () => 'yard-inspection-surface';
      return m;
    });
    o.material = Array.isArray(original) ? patched : patched[0];
    surfaces.push(o);
    restore.push(() => { o.material = original; });
  });

  // ---- the flaw, its mark and the repair
  const site = node(part, 'INSPECTION_SITE', flaw[0], flaw[1], flaw[2]);
  const beadAngle = i => mix(-JOINT_ARC, JOINT_ARC, i / (JOINT_BEADS - 1));
  const seam = (name, mat, width, height, wander = 0) => boxes(site, mat, Array.from({ length: JOINT_BEADS }, (_, i) => {
    const a = beadAngle(i), h = JOINT_ARC / JOINT_BEADS * 1.25, radius = joint * 1.1 + width / 2 + wander * Math.sin(i * 2.3);
    return [[radius * Math.sin(a - h), height / 2, radius * Math.cos(a - h)], [radius * Math.sin(a + h), height / 2, radius * Math.cos(a + h)], width, height];
  }), name);
  const crack = seam('SURFACE_BREAK', M.dark, 0.012 * k, 0.004, 0.006 * k), groove = seam('REPAIR_GROOVE', M.dark, 0.034 * k, 0.006), deposit = seam('REPAIR_DEPOSIT', M.hot, 0.034 * k, 0.018), patch = seam('REPAIR_BEAD', M.fresh, 0.036 * k, 0.014);
  const mark = mesh(site, G.ring, M.bad, [0, 0.012, 0], [around * 0.92, around * 0.9, around * 0.92], 'FLAW_MARK');

  // ---- the scanning gantry
  const gantry = node(group, 'SCAN_GANTRY'), span2 = half, beamY = L.clear + 0.5;
  boxes(gantry, M.shell, [[[0, 0.2, -span2], [0, beamY, -span2], 0.2], [[0, 0.2, span2], [0, beamY, span2], 0.2], [[0, beamY, -span2 - 0.12], [0, beamY, span2 + 0.12], 0.3, 0.24]], 'GANTRY_ARCH');
  boxes(gantry, M.mover, [-1, 1].map(s => [[-0.28, 0.2, s * span2], [0.28, 0.2, s * span2], 0.2, 0.16]), 'GANTRY_BOGIES');
  const headLamp = boxes(gantry, M.cyan, [-1, 1].map(s => [[0, 0.45, s * (span2 + 0.105)], [0, beamY - 0.15, s * (span2 + 0.105)], 0.02, 0.05]), 'GANTRY_LAMP');
  const head = node(gantry, 'SCAN_HEAD');
  boxes(head, M.body, [[[-0.2, beamY, 0], [0.2, beamY, 0], 0.34, 0.34], [[0, beamY - 0.1, 0], [0, L.clear + 0.2, 0], 0.12], [[-0.07, L.clear + 0.12, 0], [0.07, L.clear + 0.12, 0], 0.62 * k, 0.16]], 'SCAN_HEAD_BODY');
  mesh(head, G.box, M.cyan, [0, L.clear + 0.03, 0], [0.03, 0.02, 0.4 * k], 'SCAN_LINE_LAMP');
  for (const z of [-0.24, 0.24]) mesh(head, G.rod, M.rail, [0, L.clear + 0.02, z * k], [0.05, 0.06, 0.05], 'SCAN_EYE');

  // ---- pallet locks at the scan cell
  const locks = [-1, 1].flatMap(a => [-1, 1].map(b => {
    const o = node(group, 'PALLET_LOCK', a * sx * 0.2, 0, b * sz * 0.5);
    boxes(o, M.mover, [[[0, 0.18, b * 0.09], [0, 0.5, b * 0.09], 0.06, 0.12], [[0, 0.46, b * 0.09], [0, 0.46, -b * 0.02], 0.12, 0.05]], 'PALLET_LOCK_JAW');
    return o;
  }));

  // ---- the repair arm in the quarantine bay
  const armX = flaw[0], armZ = back + 0.12, shoulderY = L.top + 0.1, toolLength = 0.55 * k;
  const target = V(flaw[0], deckY + flaw[1], L.quarantine + flaw[2]), farthest = Math.hypot(target.z - armZ, shoulderY - target.y) + 0.2, link = farthest * 0.56;
  boxes(fixed, M.shell, [[[armX, 0, armZ], [armX, shoulderY - 0.1, armZ], 0.26]], 'REPAIR_COLUMN');
  const shoulder = node(group, 'REPAIR_ARM', armX, shoulderY, armZ);
  mesh(shoulder, G.rod, M.mover, [0, 0, 0], [0.17 * k, 0.34 * k, 0.17 * k], 'REPAIR_SHOULDER').rotation.z = Math.PI / 2;
  boxes(shoulder, M.shell, [[[0, 0, 0], [0, 0, link], 0.17 * k, 0.2 * k]], 'REPAIR_UPPER_ARM');
  const elbow = node(shoulder, 'REPAIR_ELBOW', 0, 0, link);
  mesh(elbow, G.rod, M.mover, [0, 0, 0], [0.13 * k, 0.28 * k, 0.13 * k], 'REPAIR_ELBOW_JOINT').rotation.z = Math.PI / 2;
  boxes(elbow, M.shell, [[[0, 0, 0], [0, 0, link], 0.13 * k, 0.15 * k]], 'REPAIR_FOREARM');
  const wrist = node(elbow, 'REPAIR_WRIST', 0, 0, link), turret = node(wrist, 'REPAIR_TURRET');
  mesh(turret, G.rod, M.body, [0, 0, 0], [0.12 * k, 0.22 * k, 0.12 * k], 'REPAIR_TURRET_HUB').rotation.z = Math.PI / 2;
  [M.rail, M.hot, M.dark].forEach((tip, i) => {
    const tool = node(turret, ['CUTTER', 'DEPOSITION_NOZZLE', 'DRESSING_WHEEL'][i]);
    tool.rotation.x = i * Math.PI * 2 / 3;
    mesh(tool, G.rod, M.shell, [0, -toolLength * 0.42, 0], [0.045 * k, toolLength * 0.5, 0.045 * k]);
    mesh(tool, [G.cone, G.cone, G.rod][i], tip, [0, -toolLength * 0.84, 0], [[0.022, 0.026, 0.026][i] * k, toolLength * 0.34, [0.022, 0.026, 0.026][i] * k]);
  });
  const hood = mesh(group, G.cup, M.hood, [0, 0, 0], [around * 0.92, 0.32 * k, around * 0.92], 'CHIP_HOOD');

  shoulder.rotation.order = 'YXZ';
  function solveArm(x, y, z) {
    const out = Math.hypot(x - armX, z - armZ), dy = y - shoulderY, d = Math.min(Math.hypot(out, dy), link * 1.999), bend = 2 * Math.acos(d / (2 * link));
    const lift = Math.atan2(dy, out) + bend / 2;
    shoulder.rotation.set(-lift, Math.atan2(x - armX, z - armZ), 0); elbow.rotation.x = bend; wrist.rotation.x = lift - bend;
  }

  const anchors = {};
  for (const [name, at] of Object.entries({ inbound: [L.inbound, deckY, 0], cell: [0, deckY + sy, 0], quarantine: [0, deckY + sy, L.quarantine], repair: target.toArray(), gate: [L.gate, deckY + sy, 0], release: [L.release, deckY, 0],
    observe: [L.release * 0.55, header + 1.4, half + Math.max(east - west, 8) * 0.75] })) { anchors[name] = node(group, `ANCHOR_${name.toUpperCase()}`, ...at); }
  let state = null;

  function seek(progress, { scenario = 'pass', handedOver = false } = {}) {
    state = inspectionAt(progress, scenario, lot);
    const p = state.pose, open = state.released;
    const line = mix(L.inbound, 0, p.inCell) + p.refused * L.stop + p.out * L.release;
    carrier.position.set(open ? line : Math.min(line, L.stop), 0, p.away * L.quarantine);
    carrier.visible = !(handedOver && state.complete);
    for (const { hinge, side } of blades) hinge.rotation.y = -side * p.gate * Math.PI * 0.47;

    const full = scanHead(p.sweep, partSize), reach = sx / 2 + 0.5, near = around * 1.5;
    const x = state.phase === 'rescan' ? rescanX(state.phaseProgress, reach, near) : full.x;
    const over = ease(span(state.phaseProgress, 0, 0.12)) * (1 - ease(span(state.phaseProgress, 0.88, 1)));
    const z = state.phase === 'rescan' ? mix(full.z, flaw[2], over) : full.z;
    const parked = !['scan', 'rescan'].includes(state.phase);
    gantry.position.x = parked ? -reach : x; head.position.z = z;
    const lit = p.scanning || p.rescanning;
    headLamp.material = lit ? M.cyan : M.body;
    scan.uHead.value.set(gantry.position.x, z, p.rescanning ? around * 1.2 : sz / 4, lit ? 1 : 0);
    const begun = state.phase === 'scan' && p.sweep > 0;
    scan.uSeen.value.set(begun ? (full.lane ? 1e3 : full.x) : -1e3, begun && full.lane ? full.x : 1e3, p.sweep >= 1 ? 1 : 0, p.altered ? 1 : 0);
    scan.uSite.value.w = p.repairSweep >= 1 ? 1e3 : p.rescanning ? gantry.position.x : -1e3;

    for (const o of locks) o.position.y = -0.42 * (1 - p.locks);

    crack.visible = FAULTY.has(scenario) && p.cut < 1;
    const beads = u => Math.round(u * JOINT_BEADS);
    groove.count = beads(p.cut); groove.visible = groove.count > 0 && p.fill < 1;
    deposit.count = beads(p.fill); deposit.visible = state.phase === 'refill' && deposit.count > 0;
    patch.visible = p.fill >= 1 && state.phase !== 'refill'; patch.material = p.dressed >= 1 ? M.fresh : M.rail;
    mark.visible = p.marked || (p.altered && !open); mark.material = p.dressed >= 1 ? M.warn : M.bad;

    const a = beadAngle(p.effort * (JOINT_BEADS - 1)), radius = joint * 1.1 + 0.03 * k, lifted = 0.75 * k * (1 - p.reach);
    solveArm(target.x + radius * Math.sin(a), target.y + 0.016 + lifted + toolLength, target.z + radius * Math.cos(a));
    turret.rotation.x = -p.turret * Math.PI * 2 / 3;
    hood.visible = ['remove', 'refill', 'dress'].includes(state.phase);
    hood.position.set(target.x, mix(target.y + 0.75 * k, target.y + 0.14 * k, p.reach), target.z);

    for (const [name, sign] of Object.entries(SIGN)) sign.visible = name === state.inspection;
    bayLamp.material = p.away > 0.5 ? M.bad : M.body;
    paintBoard(p, scenario);
    group.updateMatrixWorld(true);
    return state;
  }
  function rescanX(u, reach, near) {
    const from = flaw[0] - near, to = flaw[0] + near;
    return u < 0.12 ? mix(-reach, from, ease(u / 0.12)) : u < 0.88 ? mix(from, to, span(u, 0.12, 0.88)) : mix(to, -reach, ease(span(u, 0.88, 1)));
  }
  function paintBoard(p, scenario) {
    for (let i = 0; i < cols * rows; i++) {
      const x = cellX(i) * sx, z = cellZ(i) * sz, near = Math.hypot(x - flaw[0], z - flaw[2]) < around * 0.95;
      const passedAgain = p.repairSweep >= 1 || (p.rescanning && x <= gantry.position.x), piece = !pieces.length || pieces.some(c => Math.hypot(x - c.x, z - c.z) < c.radius * 0.95);
      const c = !surfaceSeen(p.sweep, x, z, partSize) ? C.blank : near && p.altered && !passedAgain ? C.altered : near && !p.altered && FAULTY.has(scenario) ? C.flaw : piece ? C.seen : C.bed;
      cells.setColorAt(i, c);
    }
    cells.instanceColor.needsUpdate = true;
  }
  function dispose() {
    for (const undo of restore.splice(0).reverse()) undo();
    for (const x of owned) x.dispose();
    owned.clear(); group.removeFromParent(); group.clear();
  }
  seek(0);
  return { group, anchors, layout: L, seek, state: () => state, dispose };
}
