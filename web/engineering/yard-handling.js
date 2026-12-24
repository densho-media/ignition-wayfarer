// Luna Yard · joining, machining and installing (#176, program #172; process order from Technology 43 ISM-32, 33, 36 and 37 as the
// assembly-sequence study records it). Schematic: the station layout, the motion and the timing are simulated, not specified.
//
// createYardHandling(THREE, { payload, cradle, receiver, work, keepClear })
//   payload    Object3D of the prefabricated module, owned by the host; it is moved, never copied, and handed back by dispose()
//   cradle     { position, quaternion }  centre of the module while it waits
//   receiver   { position, quaternion }  +Z points out of the receiving face; the module's -Z side seats on it
//   work       { position, quaternion }  centre of the seam; the sample section lies along X
//   keepClear  Box3 list the carried module passes above
// Metres in the returned group's own frame; +Y is the side the carrier hangs from.
//
// seek(progress, { inspection }) is a pure function of its arguments. Without inspection === 'pass' the module waits at `gate`: the
// returned progress is then the gate, and a host clock continues from that returned value so that a later pass starts from the wait.

export const YARD_HANDLING_PHASES = [
  ['fit', 0.08, 'Bring the two halves together'],
  ['join', 0.26, 'Join the seam'],
  ['change', 0.30, 'Change from joining to machining'],
  ['machine', 0.44, 'Machine the seam flush'],
  ['release', 0.48, 'Open one clamp: the section is one piece'],
  ['reach', 0.56, 'Move the carrier over the module'],
  ['grip', 0.60, 'Grip the module'],
  ['unlatch', 0.63, 'Open the cradle latches'],
  ['lift', 0.68, 'Lift clear of the cradle'],
  ['carry', 0.78, 'Carry the module across'],
  ['lower', 0.82, 'Stop short of the receiving face'],
  ['approach', 0.88, 'Close the last gap'],
  ['fasten', 0.92, 'Fasten the module'],
  ['letgo', 0.95, 'Open the grip'],
  ['retract', 1.00, 'Withdraw the carrier'],
].map(([id, to, label], i, all) => ({ id, from: i ? all[i - 1][1] : 0, to, label }));

const PHASE = Object.fromEntries(YARD_HANDLING_PHASES.map(p => [p.id, p]));
export const YARD_HANDLING_GATE = PHASE.approach.from;

const clamp01 = v => Math.min(1, Math.max(0, v));
const ease = k => k * k * k * (k * (6 * k - 15) + 10);
const within = (progress, id) => clamp01((progress - PHASE[id].from) / (PHASE[id].to - PHASE[id].from));
const eased = (progress, id) => ease(within(progress, id));

const SECTION = { radius_m: 1.1, halfLength_m: 1.9, openGap_m: 1.3, wall_m: 0.05 };
const SEAM_STEPS = 120;
const TOOL_RING_RADIUS_M = 2.5;
const JIG_TOP_M = -2.8;
const TOOL_LIFT_M = 0.4;
const OPEN_JAW_M = 0.28;
const CARRY_MARGIN_M = 0.6;
const STANDOFF_M = 1.4;

export function createYardHandling(THREE, { payload, cradle, receiver, work, keepClear = [] }) {
  if (!payload?.isObject3D) throw new TypeError('createYardHandling needs the module to install as `payload`');
  const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const UP = V(0, 1, 0);
  const receiverOut = V(0, 0, 1).applyQuaternion(receiver.quaternion);
  for (const [name, at] of [['cradle', cradle], ['receiver', receiver]])
    if (V(0, 1, 0).applyQuaternion(at.quaternion).y < 0.5) throw new RangeError(`the ${name}'s +Y must point towards the carrier (+Y of the group)`);
  if (receiverOut.y < -0.3) throw new RangeError('the receiving face must not point away from the carrier');

  const group = new THREE.Group();
  group.name = 'YARD_HANDLING';
  const owned = new Set();
  const own = x => { owned.add(x); return x; };
  const metal = (color, roughness, metalness, extra) => own(new THREE.MeshStandardMaterial({ color, roughness, metalness, ...extra }));
  const M = {
    frame: metal(0x7f8b99, 0.6, 0.5),
    machine: metal(0xd8dce0, 0.5, 0.3),
    grip: metal(0xf2a93b, 0.5, 0.2),
    tool: metal(0x2c3644, 0.45, 0.6),
    section: metal(0xa9b2bc, 0.55, 0.6, { side: THREE.DoubleSide }),
    bead: metal(0x6b5d52, 0.85, 0.4),
    glow: metal(0xffb060, 0.6, 0, { emissive: 0xff7a1e, emissiveIntensity: 2.2 }),
    flush: metal(0xf4f8fc, 0.18, 0.9),
  };
  const box = own(new THREE.BoxGeometry(1, 1, 1));
  const rod = own(new THREE.CylinderGeometry(1, 1, 1, 16));

  const node = (parent, name) => { const g = new THREE.Group(); g.name = name; parent.add(g); return g; };
  function block(parent, material, size, position = [0, 0, 0], geometry = box) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.scale.set(...size);
    mesh.position.set(...position);
    parent.add(mesh);
    return mesh;
  }
  // A jaw touching its load along one axis: a painted body with a dark pad on the contact side.
  const PAD_SHARE = 0.35;
  function paddedJaw(parent, axis, side, size, position) {
    const index = 'xyz'.indexOf(axis), depth = size[index];
    for (const [material, share, shift, inset] of [[M.grip, 1 - PAD_SHARE, PAD_SHARE / 2, 1], [M.tool, PAD_SHARE, -(1 - PAD_SHARE) / 2, 0.86]]) {
      const partSize = size.map((v, i) => i === index ? v * share : v * inset), at = [...position];
      at[index] += side * depth * shift;
      block(parent, material, partSize, at);
    }
  }
  const place = (g, at) => { g.position.copy(at.position); g.quaternion.copy(at.quaternion); };

  function lattice(parent, spans, side) {
    const bars = [];
    const bar = (a, b, thickness) => bars.push([a, b, thickness]);
    for (const { from, to } of spans) {
      const along = to.clone().sub(from), bays = Math.max(1, Math.round(along.length() / (side * 1.6)));
      const across = Math.abs(along.x) > along.length() / 2 ? V(0, 0, side / 2) : V(side / 2, 0, 0);
      const outward = Math.abs(along.y) > along.length() / 2 ? V(0, 0, side / 2) : V(0, side / 2, 0);
      const corner = (k, u, v) => from.clone().addScaledVector(along, k).addScaledVector(across, u).addScaledVector(outward, v);
      for (const u of [-1, 1]) for (const v of [-1, 1]) bar(corner(0, u, v), corner(1, u, v), side * 0.14);
      for (let i = 0; i < bays; i++) for (const s of [-1, 1]) {
        const flip = i % 2 ? -1 : 1;
        bar(corner(i / bays, s, -flip), corner((i + 1) / bays, s, flip), side * 0.08);
        bar(corner(i / bays, -flip, s), corner((i + 1) / bays, flip, s), side * 0.08);
      }
    }
    const mesh = own(new THREE.InstancedMesh(box, M.frame, bars.length));
    const matrix = new THREE.Matrix4(), turn = new THREE.Quaternion();
    bars.forEach(([a, b, thickness], i) => {
      const d = b.clone().sub(a), length = d.length();
      turn.setFromUnitVectors(UP, d.divideScalar(length));
      mesh.setMatrixAt(i, matrix.compose(a.clone().lerp(b, 0.5), turn, V(thickness, length, thickness)));
    });
    mesh.computeBoundingBox();
    mesh.computeBoundingSphere();
    parent.add(mesh);
    return mesh;
  }

  // ---- the sample section and its station -----------------------------------------------------------------------------------------
  const station = node(group, 'YARD_HANDLING_STATION');
  place(station, work);
  const { radius_m: radius, halfLength_m: halfLength, openGap_m: openGap, wall_m: wall } = SECTION;
  const shell = own(new THREE.CylinderGeometry(radius, radius, halfLength, 64, 1, true));
  const stiffener = own(new THREE.TorusGeometry(radius - wall, wall, 8, 64));
  function sectionHalf(side) {
    const half = node(station, side < 0 ? 'SECTION_FIXED' : 'SECTION_MOVING');
    const skin = new THREE.Mesh(shell, M.section);
    skin.rotation.z = Math.PI / 2;
    skin.position.x = side * halfLength / 2;
    half.add(skin);
    for (const x of [0.12, 0.5, 0.95]) {
      const ring = new THREE.Mesh(stiffener, M.section);
      ring.rotation.y = Math.PI / 2;
      ring.position.x = side * halfLength * x;
      half.add(ring);
    }
    return half;
  }
  const fixedHalf = sectionHalf(-1), movingHalf = sectionHalf(1);
  function clampTruck(half, side) {
    const truck = node(half, side < 0 ? 'TRUCK_FIXED' : 'TRUCK_MOVING'), x = side * halfLength * 0.72;
    block(truck, M.machine, [0.6, 0.35, 2.9], [x, -radius - 0.75, 0]);
    for (const z of [-1, 1]) block(truck, M.frame, [0.4, -radius - 0.9 - JIG_TOP_M, 0.3], [x, (JIG_TOP_M - radius - 0.9) / 2, z]);
    return [-1, 1].map(s => {
      const jaw = node(truck, 'JAW');
      block(jaw, M.machine, [0.3, radius + 0.7, 0.2], [x, -(radius + 0.7) / 2, s * (radius + 0.27)]);
      paddedJaw(jaw, 'z', s, [0.4, 0.5, 0.17], [x, 0, s * (radius + 0.085)]);
      block(jaw, M.tool, [0.09, 0.5, 0.09], [x, -radius - 0.75, s * (radius + 0.6)], rod).rotation.x = Math.PI / 2;
      return { jaw, side: s };
    });
  }
  clampTruck(fixedHalf, -1);
  const movingJaws = clampTruck(movingHalf, 1);
  const jigReach = halfLength + openGap;
  lattice(station, [-1, 1].map(s => ({ from: V(-halfLength, JIG_TOP_M - 0.2, s), to: V(jigReach, JIG_TOP_M - 0.2, s) })), 0.4);

  const seam = node(station, 'SEAM');
  seam.rotation.z = Math.PI / 2;
  const seamPoint = angle => V(Math.sin(angle) * radius, 0, Math.cos(angle) * radius);
  class SeamTwoTurns extends THREE.Curve {
    getPoint(t, target = V()) { return target.copy(seamPoint(t * 4 * Math.PI)); }
  }
  const BEAD_SIDES = 6;
  const beadGeometry = own(new THREE.TubeGeometry(new SeamTwoTurns(), SEAM_STEPS * 2, 0.045, BEAD_SIDES, false));
  const hotGeometry = own(new THREE.BufferGeometry());
  hotGeometry.setIndex(beadGeometry.index);
  for (const name of ['position', 'normal']) hotGeometry.setAttribute(name, beadGeometry.attributes[name]);
  const flushGeometry = own(new THREE.CylinderGeometry(radius + 0.006, radius + 0.006, 0.2, SEAM_STEPS, 1, true, Math.PI));
  const bead = new THREE.Mesh(beadGeometry, M.bead), hot = new THREE.Mesh(hotGeometry, M.glow), flush = new THREE.Mesh(flushGeometry, M.flush);
  bead.name = 'BEAD'; hot.name = 'BEAD_HOT'; flush.name = 'SEAM_FLUSH';
  seam.add(bead, hot, flush);
  function drawTurns(mesh, fromTurn, toTurn, indicesPerStep) {
    const from = Math.round(fromTurn * SEAM_STEPS), to = Math.round(toTurn * SEAM_STEPS);
    mesh.geometry.setDrawRange(from * indicesPerStep, Math.max(0, to - from) * indicesPerStep);
    mesh.visible = to > from;
  }

  const track = new THREE.Mesh(own(new THREE.TorusGeometry(TOOL_RING_RADIUS_M, 0.07, 8, 72)), M.machine);
  track.rotation.x = Math.PI / 2;
  const toolRing = node(seam, 'TOOL_RING');
  toolRing.add(track);
  block(station, M.frame, [0.3, 0.12, 3.8], [0, JIG_TOP_M + 0.06, 0]);
  for (const s of [-1, 1]) block(station, M.frame, [0.16, 0.95, 0.16], [0, JIG_TOP_M + 0.52, s * 1.8]);
  function toolHead(name, turn) {
    const arm = node(toolRing, name);
    arm.rotation.y = turn * 2 * Math.PI;
    block(arm, M.tool, [0.5, 0.42, 0.34], [0, 0, TOOL_RING_RADIUS_M - 0.2]);
    const slide = node(arm, `${name}_SLIDE`);
    block(slide, M.machine, [0.2, 0.2, 0.5], [0, 0, radius + 0.55]);
    return slide;
  }
  const joiner = toolHead('JOINING_HEAD', 0), cutter = toolHead('MACHINING_HEAD', 0.5);
  const alongRadius = mesh => { mesh.rotation.x = Math.PI / 2; return mesh; };
  alongRadius(block(joiner, M.grip, [0.07, 0.26, 0.07], [0, 0, radius + 0.18], rod));
  const arc = block(joiner, M.glow, [0.06, 0.05, 0.06], [0, 0, radius + 0.03], rod);
  alongRadius(arc).name = 'JOINING_SPOT';
  const spindle = node(cutter, 'SPINDLE');
  spindle.position.z = radius + 0.18;
  alongRadius(block(spindle, M.tool, [0.1, 0.34, 0.1], [0, 0, 0], rod));
  for (const a of [0, 1, 2]) block(spindle, M.flush, [0.24, 0.03, 0.05], [0, 0, -0.13]).rotation.z = a * Math.PI / 3;
  alongRadius(block(cutter, M.machine, [0.17, 0.16, 0.17], [0, 0, radius + 0.32], rod)).name = 'CHIP_HOOD';

  // ---- the module, its cradle and its receiver ------------------------------------------------------------------------------------
  const home = { parent: payload.parent, position: payload.position.clone(), quaternion: payload.quaternion.clone() };
  const carried = node(group, 'YARD_HANDLING_PAYLOAD');
  payload.removeFromParent();
  payload.position.set(0, 0, 0);
  payload.quaternion.identity();
  payload.updateMatrixWorld(true);
  const bounds = new THREE.Box3().setFromObject(payload);
  if (bounds.isEmpty()) throw new RangeError('the payload has no geometry');
  payload.position.copy(bounds.getCenter(V())).negate();
  carried.add(payload);
  const size = bounds.getSize(V()), half = size.clone().multiplyScalar(0.5);
  const jaw = Math.min(0.24, Math.max(0.08, size.length() * 0.05));

  const cradleNode = node(group, 'YARD_HANDLING_CRADLE');
  place(cradleNode, cradle);
  block(cradleNode, M.frame, [size.x + 0.5, 0.18, size.z + 0.5], [0, -half.y - 0.09, 0]);
  const latches = [-1, 1].map(s => {
    const latch = node(cradleNode, 'CRADLE_LATCH');
    paddedJaw(latch, 'z', s, [size.x * 0.3, size.y * 0.45, jaw], [0, -half.y * 0.55, s * (half.z + jaw / 2)]);
    return { latch, side: s };
  });

  const receiverNode = node(group, 'YARD_HANDLING_RECEIVER');
  place(receiverNode, receiver);
  const dogs = [-1, 1].map(s => {
    const dog = node(receiverNode, 'RECEIVER_DOG');
    paddedJaw(dog, 'x', s, [jaw, size.y * 0.4, size.z * 0.22], [s * (half.x + jaw / 2), -half.y * 0.4, size.z * 0.12]);
    return { dog, side: s };
  });

  // ---- the carrier's path ----------------------------------------------------------------------------------------------------------
  const seated = receiver.position.clone().addScaledVector(receiverOut, half.z);
  const waiting = seated.clone().addScaledVector(receiverOut, STANDOFF_M);
  group.updateMatrixWorld(true);
  const reachRadius = half.length();
  const obstacles = [new THREE.Box3().setFromObject(station), ...keepClear];
  const travelY = Math.max(cradle.position.y + size.y + CARRY_MARGIN_M, waiting.y, ...obstacles.map(b => b.max.y + reachRadius + CARRY_MARGIN_M));
  const aboveCradle = V(cradle.position.x, travelY, cradle.position.z);
  const aboveWait = V(waiting.x, travelY, waiting.z);
  const palmHeight = half.y + 0.12, tipHeight = palmHeight + 0.42;
  const openHeight = size.y + 0.5;
  const pose = (position, quaternion) => ({ position, quaternion });
  const parked = pose(aboveCradle.clone().lerp(aboveWait, 0.5).setY(travelY + openHeight), cradle.quaternion);
  const overCradle = pose(aboveCradle.clone().setY(travelY + openHeight), cradle.quaternion);
  const palmUpAtReceiver = V(0, 1, 0).applyQuaternion(receiver.quaternion);
  const withdrawn = pose(seated.clone().addScaledVector(palmUpAtReceiver, openHeight), receiver.quaternion);
  const stowed = pose(V(withdrawn.position.x, travelY + openHeight, withdrawn.position.z), receiver.quaternion);
  const along = (target, a, b, k) => {
    target.position.lerpVectors(a.position, b.position, k);
    target.quaternion.slerpQuaternions(a.quaternion, b.quaternion, k);
  };
  function through(target, poses, k) {
    const leg = Math.min(poses.length - 2, Math.floor(k * (poses.length - 1)));
    along(target, poses[leg], poses[leg + 1], ease(k * (poses.length - 1) - leg));
  }
  const inCradle = pose(cradle.position.clone(), cradle.quaternion);
  const lifted = pose(aboveCradle, cradle.quaternion), carriedOver = pose(aboveWait, receiver.quaternion);
  const atWait = pose(waiting, receiver.quaternion), atReceiver = pose(seated, receiver.quaternion);

  // ---- the carrier: two rails along X, a bridge across them, a mast through the bridge, a wrist and a grip ----------------------------
  const carrier = node(group, 'YARD_HANDLING_CARRIER');
  const poses = [parked, overCradle, inCradle, lifted, carriedOver, atWait, atReceiver, withdrawn, stowed];
  const tipOf = p => p.position.clone().addScaledVector(V(0, 1, 0).applyQuaternion(p.quaternion), tipHeight);
  const reach = new THREE.Box3().setFromPoints(poses.map(tipOf));
  const railSide = 0.5, bridgeY = reach.max.y + 0.9;
  const railZ = [reach.min.z - 1.6, reach.max.z + 1.6], railX = [reach.min.x - 1.8, reach.max.x + 1.8];
  const rails = lattice(carrier, railZ.map(z => ({ from: V(railX[0], bridgeY - 0.6, z), to: V(railX[1], bridgeY - 0.6, z) })), railSide);
  rails.name = 'CARRIER_RAILS';
  const bridge = node(carrier, 'CARRIER_BRIDGE');
  lattice(bridge, [-1, 1].map(s => ({ from: V(s * 0.45, bridgeY, railZ[0]), to: V(s * 0.45, bridgeY, railZ[1]) })), 0.4).name = 'BRIDGE_BEAMS';
  for (const z of railZ) block(bridge, M.machine, [1.5, 0.22, 0.7], [0, bridgeY - 0.27, z]);
  const trolley = node(bridge, 'CARRIER_TROLLEY');
  block(trolley, M.machine, [1.5, 0.3, 0.9], [0, bridgeY + 0.38, 0]);
  const mastLength = reach.max.y - reach.min.y + 1.8;
  const mast = node(trolley, 'CARRIER_MAST');
  lattice(mast, [{ from: V(), to: V(0, mastLength, 0) }], 0.34);
  block(mast, M.tool, [0.1, mastLength, 0.06], [0, mastLength / 2, 0.19]).name = 'MAST_RACK';
  const grip = node(carrier, 'CARRIER_GRIP');
  block(grip, M.tool, [0.24, 0.12, 0.24], [0, tipHeight - 0.02, 0], rod);
  block(grip, M.machine, [0.13, 0.5, 0.13], [0, tipHeight - 0.16, 0], rod).rotation.x = Math.PI / 2;
  block(grip, M.tool, [0.17, 0.16, 0.17], [0, palmHeight + 0.2, 0], rod);
  block(grip, M.machine, [size.x + 2 * (jaw + OPEN_JAW_M), 0.14, Math.max(0.3, size.z * 0.35)], [0, palmHeight + 0.07, 0]);
  const fingers = [-1, 1].map(s => {
    const finger = node(grip, 'CARRIER_FINGER');
    const length = palmHeight + half.y * 0.3;
    const x = s * (half.x + jaw / 2), z = size.z * 0.12;
    paddedJaw(finger, 'x', s, [jaw, length * 0.45, size.z * 0.3], [x, palmHeight - length * 0.775, z]);
    block(finger, M.grip, [jaw * 0.6, length * 0.55, size.z * 0.16], [x + s * jaw * 0.2, palmHeight - length * 0.275, z]);
    block(finger, M.tool, [jaw * 1.6, 0.12, Math.max(0.34, size.z * 0.4)], [x, palmHeight + 0.18, 0]);
    block(finger, M.machine, [0.045, half.x * 0.7, 0.045], [s * half.x * 0.65, palmHeight + 0.19, 0], rod).rotation.z = Math.PI / 2;
    return { finger, side: s };
  });
  const tip = V();
  function moveCarrier(p) {
    grip.position.copy(p.position);
    grip.quaternion.copy(p.quaternion);
    tip.set(0, tipHeight, 0).applyQuaternion(p.quaternion).add(p.position);
    bridge.position.x = tip.x;
    trolley.position.z = tip.z;
    mast.position.y = tip.y;
  }

  // ---- one pose per progress --------------------------------------------------------------------------------------------------------
  const carrierPose = pose(V(), new THREE.Quaternion()), payloadPose = pose(V(), new THREE.Quaternion());
  const gripPath = [parked, overCradle, inCradle];
  const leavePath = [atReceiver, withdrawn, stowed];

  function seek(requested, { inspection } = {}) {
    const wanted = clamp01(Number(requested) || 0);
    const progress = inspection === 'pass' ? wanted : Math.min(wanted, YARD_HANDLING_GATE);
    const held = progress < wanted;
    const phase = YARD_HANDLING_PHASES.find(p => progress < p.to) || YARD_HANDLING_PHASES.at(-1);

    movingHalf.position.x = openGap * (1 - eased(progress, 'fit'));
    const released = eased(progress, 'release');
    for (const { jaw: j, side } of movingJaws) j.position.z = side * OPEN_JAW_M * released;
    const joined = within(progress, 'join'), machined = within(progress, 'machine');
    toolRing.rotation.y = (joined + machined) * 2 * Math.PI;
    const joinerDown = eased(progress, 'fit') * (1 - ease(clamp01(within(progress, 'change') * 2)));
    const cutterDown = ease(clamp01(within(progress, 'change') * 2 - 1)) * (1 - released);
    joiner.position.z = TOOL_LIFT_M * (1 - joinerDown);
    cutter.position.z = TOOL_LIFT_M * (1 - cutterDown);
    const joining = joined > 0 && joined < 1;
    arc.visible = joining;
    spindle.rotation.z = machined * 80 * Math.PI;
    if (machined > 0) drawTurns(bead, 0.5 + machined, 1.5, BEAD_SIDES * 6);
    else drawTurns(bead, 0, joined, BEAD_SIDES * 6);
    drawTurns(hot, Math.max(0, joined - 0.06), joining ? joined : 0, BEAD_SIDES * 6);
    drawTurns(flush, 0, machined, 6);

    if (progress < PHASE.lift.from) along(payloadPose, inCradle, inCradle, 0);
    else if (progress < PHASE.carry.from) along(payloadPose, inCradle, lifted, eased(progress, 'lift'));
    else if (progress < PHASE.lower.from) along(payloadPose, lifted, carriedOver, eased(progress, 'carry'));
    else if (progress < PHASE.approach.from) along(payloadPose, carriedOver, atWait, eased(progress, 'lower'));
    else along(payloadPose, atWait, atReceiver, eased(progress, 'approach'));
    carried.position.copy(payloadPose.position);
    carried.quaternion.copy(payloadPose.quaternion);

    if (progress < PHASE.grip.from) through(carrierPose, gripPath, within(progress, 'reach'));
    else if (progress >= PHASE.retract.from) through(carrierPose, leavePath, within(progress, 'retract'));
    else along(carrierPose, payloadPose, payloadPose, 0);
    moveCarrier(carrierPose);

    const gripClosed = eased(progress, 'grip') * (1 - eased(progress, 'letgo'));
    const cradleClosed = 1 - eased(progress, 'unlatch');
    const receiverClosed = eased(progress, 'fasten');
    for (const { finger, side } of fingers) finger.position.x = side * OPEN_JAW_M * (1 - gripClosed);
    for (const { latch, side } of latches) latch.position.z = side * OPEN_JAW_M * (1 - cradleClosed);
    for (const { dog, side } of dogs) dog.position.x = side * OPEN_JAW_M * (1 - receiverClosed);

    return {
      requested: wanted, progress, held, phase: phase.id, label: held ? 'Waiting for the inspection to pass' : phase.label,
      joined, machined, installed: receiverClosed === 1,
      heldBy: [cradleClosed === 1 && 'cradle', gripClosed === 1 && 'carrier', receiverClosed === 1 && 'receiver'].filter(Boolean),
    };
  }

  function dispose() {
    group.removeFromParent();
    payload.removeFromParent();
    payload.position.copy(home.position);
    payload.quaternion.copy(home.quaternion);
    home.parent?.add(payload);
    for (const resource of owned) resource.dispose();
    owned.clear();
  }

  seek(0);
  return { group, seek, dispose, phases: YARD_HANDLING_PHASES, gate: YARD_HANDLING_GATE };
}
