// Lunar freight to Luna Yard (#174): four schematic local scenes on one normalized progress. Metres, y up, each scene in its own frame;
// sizes, spacing and timing are staging, not ship facts (Technology 43 ISM-29, ISM-30 and ISM-36 leave the numbers OPEN).
// Host contract: createFreight(THREE, { yard }) -> { group, seek(progress, { follow }), anchor(name), legs, dispose }.

const ARM_LINK = 8.4;
const GRIP_GAP = 0.45;
const NOSE_TO_LOT = 8;
const SEAT_PITCH = 5.5;
const TRAVEL_Y = 5;
const PAYLOAD = { lot: { size: [2.4, 2.4, 6] }, module: { size: [3.6, 3.6, 5] } };
const SEATS = {
  cart: { lot: [0, 0, 0] },
  climber: { lot: [4.2, -2, 0] },
  freighter: { lot: [0, 0, 0] },
  importer: { module: [SEAT_PITCH, 0, 0] },
  tug: { lot: [0, 0, 0], module: [SEAT_PITCH, 0, 0] },
  arm: { lot: [0, 0, 0], module: [0, 0, 0] },
  lotArm: { lot: [0, 0, 0] },
  moduleArm: { module: [0, 0, 0] },
  lotRack: { lot: [0, 0, 0] },
  moduleRack: { module: [0, 0, 0] },
};
const DEFAULT_YARD = {
  berth: { position: [0, 0, 0], approach: [1, 0, 0], up: [0, 1, 0] },
  receive: { lot: [-7, 0, -15], module: [-7, 0, 15] },
  drawStandIn: true,
};

const lerp = (a, b, k) => a + (b - a) * k;
const add = (a, b) => a.map((v, i) => v + b[i]);
const clamp01 = v => Math.min(1, Math.max(0, v));
const EASE = { both: k => k * k * (3 - 2 * k), accelerate: k => k * k, brake: k => 1 - (1 - k) ** 2, hold: () => 0 };

function along(keys, u) {
  if (u <= keys[0][0]) return keys[0][1].slice();
  for (let i = 1; i < keys.length; i++) {
    const [t1, p1, ease = 'both'] = keys[i], [t0, p0] = keys[i - 1];
    if (u < t1) return p0.map((v, a) => lerp(v, p1[a], EASE[ease]((u - t0) / (t1 - t0))));
  }
  return keys[keys.length - 1][1].slice();
}
const holderAt = (holds, u) => holds.reduce((held, [t, name]) => (u >= t ? name : held), null);

function choreography(receive) {
  const over = ([x, , z]) => [x, TRAVEL_Y, z];
  const berthLot = [NOSE_TO_LOT, 0, 0], berthModule = add(berthLot, SEATS.tug.module);
  return [
    {
      id: 'surface', name: 'Luna Lift, lunar surface', ref: 'ISM-29, ISM-30', status: 'CANON', from: 0, to: 0.24,
      say: 'Lunar stock leaves the works on a cart and is clamped into the climber, which starts up the tether.',
      movers: {
        cart: [[0, [62, 7, 0]], [0.42, [4.2, 7, 0]], [0.6, [4.2, 7, 0]], [0.9, [30, 7, 0]]],
        climber: [[0, [0, 9, 0]], [0.58, [0, 9, 0]], [1, [0, 330, 0], 'accelerate']],
      },
      holds: { lot: [[0, 'cart'], [0.5, 'climber']], module: [] },
    },
    {
      id: 'terminal', name: 'Luna Lift, transfer terminal', ref: 'ISM-29, ISM-30', status: 'CANON', from: 0.24, to: 0.48,
      say: 'The climber stops at the transfer terminal and an arm moves the same lot onto a docked freighter. The tether ends its part here.',
      movers: {
        climber: [[0, [0, -260, 0]], [0.36, [0, 0, 0], 'brake']],
        arm: [[0, [14, 0, 0]], [0.36, [14, 0, 0]], [0.44, [4.2, -2, 0]], [0.48, [4.2, -2, 0]], [0.56, [14, -2, 0]], [0.62, [20, 1.2, 0]],
          [0.69, [30, 1.2, 0]], [0.74, [30, -2, 0]], [0.78, [30, -2, 0]], [0.84, [26, 1.4, 0]]],
        freighter: [[0, [30, -2, 0]], [0.84, [30, -2, 0]], [0.91, [31, -14, 0], 'accelerate'], [1, [90, -44, 0], 'both']],
      },
      holds: { lot: [[0, 'climber'], [0.46, 'arm'], [0.76, 'freighter']], module: [] },
    },
    {
      id: 'harbor', name: 'Luna Harbor', ref: 'ISM-30, ISM-36', status: 'CANON', from: 0.48, to: 0.76,
      say: 'At modular Luna Harbor the lunar lot meets a finished module that came in on another ship. Both go onto one tug.',
      movers: {
        freighter: [[0, [150, 0, -26]], [0.2, [14, 0, -26], 'brake'], [0.26, [6, 0, -26]]],
        importer: [[0, [230, 0, 26]], [0.34, [14, 0, 26], 'brake'], [0.4, [6, 0, 26]]],
        tug: [[0, [6, 0, 0]], [0.84, [6, 0, 0]], [1, [120, 0, 0], 'accelerate']],
        lotArm: [[0, [4, 5, -26]], [0.26, [4, 5, -26]], [0.3, [6, 0, -26]], [0.32, [6, 0, -26]], [0.36, [6, 5, -26]], [0.48, [6, 5, 0]],
          [0.52, [6, 0, 0]], [0.55, [6, 0, 0]], [0.58, [4, 5, 0]], [0.65, [4, 5, -20]]],
        moduleArm: [[0, [9, 5, 26]], [0.44, [9, 5, 26]], [0.49, [6 + SEAT_PITCH, 0, 26]], [0.52, [6 + SEAT_PITCH, 0, 26]],
          [0.57, [6 + SEAT_PITCH, 5, 26]], [0.7, [6 + SEAT_PITCH, 5, 0]], [0.75, [6 + SEAT_PITCH, 0, 0]], [0.78, [6 + SEAT_PITCH, 0, 0]],
          [0.82, [9, 5, 0]], [0.92, [9, 5, 20]]],
      },
      holds: { lot: [[0, 'freighter'], [0.31, 'lotArm'], [0.535, 'tug']], module: [[0, 'importer'], [0.505, 'moduleArm'], [0.765, 'tug']] },
    },
    {
      id: 'yard', name: 'Luna Yard, cargo berth', ref: 'ISM-30, ISM-32', status: 'CANON', from: 0.76, to: 1,
      say: 'The tug docks at the independent yard, with no tether, and the berth crane sets the lot and the module on separate racks.',
      movers: {
        tug: [[0, add(berthLot, [170, 0, 0])], [0.22, add(berthLot, [11, 0, 0]), 'brake'], [0.26, add(berthLot, [11, 0, 0])],
          [0.35, berthLot], [0.88, berthLot], [1, add(berthLot, [60, 0, 0]), 'accelerate']],
        arm: [[0, [4, TRAVEL_Y, 0]], [0.35, [4, TRAVEL_Y, 0]], [0.39, berthLot], [0.41, berthLot], [0.45, over(berthLot)],
          [0.53, over(receive.lot)], [0.57, receive.lot], [0.59, receive.lot], [0.62, over(receive.lot)], [0.67, over(berthModule)],
          [0.7, berthModule], [0.72, berthModule], [0.75, over(berthModule)], [0.81, over(receive.module)], [0.84, receive.module],
          [0.86, receive.module], [0.89, over(receive.module)], [0.97, [4, TRAVEL_Y, 0]]],
        lotRack: [[0, receive.lot]],
        moduleRack: [[0, receive.module]],
      },
      holds: { lot: [[0, 'tug'], [0.4, 'arm'], [0.58, 'lotRack']], module: [[0, 'tug'], [0.71, 'arm'], [0.85, 'moduleRack']] },
    },
  ];
}

export function freightPlan(yard = {}) {
  const receive = { ...DEFAULT_YARD.receive, ...yard.receive };
  const legs = choreography(receive);
  const seatIn = (leg, u, holder, cargo) => add(along(leg.movers[holder], u), SEATS[holder][cargo]);
  const at = progress => {
    const p = clamp01(Number(progress) || 0);
    const index = Math.max(0, legs.findIndex(l => p < l.to || l.to === 1));
    const leg = legs[index], u = (p - leg.from) / (leg.to - leg.from);
    const movers = Object.fromEntries(Object.entries(leg.movers).map(([name, keys]) => [name, along(keys, u)]));
    const cargo = Object.fromEntries(Object.entries(leg.holds).map(([name, holds]) => {
      const holder = holderAt(holds, u);
      return [name, holder && { holder, position: seatIn(leg, u, holder, name) }];
    }));
    return { progress: p, leg: leg.id, index, u, movers, cargo };
  };
  const handoffs = legs.flatMap(leg => Object.entries(leg.holds).flatMap(([cargo, holds]) => holds.slice(1).map(([u, to], i) => ({
    leg: leg.id, cargo, from: holds[i][1], to, progress: lerp(leg.from, leg.to, u),
    given: seatIn(leg, u, holds[i][1], cargo), taken: seatIn(leg, u, to, cargo),
  }))));
  return { legs, at, handoffs, receive };
}

function createKit(THREE) {
  const standard = (color, roughness, metalness, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness, metalness, ...extra });
  const glow = (color, emissiveIntensity) => standard(0x15181c, 0.6, 0, { emissive: color, emissiveIntensity });
  const materials = {
    truss: standard(0xaeb4ba, 0.5, 0.55), hull: standard(0xd5d6d2, 0.62, 0.12), dark: standard(0x343a42, 0.6, 0.5),
    tank: standard(0xc3b8a2, 0.42, 0.45), panel: standard(0x27364f, 0.35, 0.4), ochre: standard(0xb9782c, 0.6, 0.2),
    regolith: standard(0x6f6b66, 1, 0), tether: standard(0xe6ebf0, 0.4, 0.2, { emissive: 0x8fa3b5, emissiveIntensity: 0.35 }),
    vault: standard(0x7d7871, 0.95, 0, { side: THREE.DoubleSide }), wheel: standard(0x59616b, 0.5, 0.6, { flatShading: true }),
    window: glow(0xffd9a0, 1.5), lamp: glow(0xf2f6ff, 2.4), cargo: standard(0x6c7178, 0.65, 0.35), suit: standard(0xe7e4da, 0.8, 0),
    lot: standard(0xe9b85a, 0.42, 0.4), lotFrame: standard(0x7a5a22, 0.5, 0.4),
    module: standard(0x7fb2e0, 0.4, 0.2), moduleFrame: standard(0xe3e7ea, 0.45, 0.25),
    ground: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0 }),
  };
  const geometries = {
    box: new THREE.BoxGeometry(1, 1, 1), strut: new THREE.CylinderGeometry(1, 1, 1, 6), drum: new THREE.CylinderGeometry(1, 1, 1, 28),
    ball: new THREE.SphereGeometry(1, 24, 16), rock: new THREE.IcosahedronGeometry(1, 1), bell: new THREE.CylinderGeometry(0.42, 1, 1, 24, 1, true), ring: new THREE.TorusGeometry(1, 0.05, 8, 48), hoop: new THREE.TorusGeometry(1, 0.016, 8, 72),
    vault: new THREE.CylinderGeometry(1, 1, 1, 28, 1, true, 0, Math.PI),
  };
  materials.bell = standard(0x4a4d52, 0.4, 0.7, { side: THREE.DoubleSide });
  const instanced = [], people = [];
  const UP = new THREE.Vector3(0, 1, 0), v = a => new THREE.Vector3(...a);
  const assemble = (parent, draw) => {
    const batches = new Map();
    const put = (geometry, material, position, quaternion, scale) => {
      const key = geometry + ':' + material;
      if (!batches.has(key)) batches.set(key, { geometry, material, matrices: [] });
      batches.get(key).matrices.push(new THREE.Matrix4().compose(position, quaternion, scale));
    };
    const still = new THREE.Quaternion(), standing = [];
    const pen = {
      box: (material, size, at) => put('box', material, v(at), still, v(size)),
      ball: (material, radius, at, geometry = 'ball') => put(geometry, material, v(at), still, v([radius, radius, radius])),
      rod: (material, a, b, radius, geometry = 'strut') => {
        const from = v(a), span = v(b).sub(from), length = span.length();
        put(geometry, material, from.addScaledVector(span, 0.5), new THREE.Quaternion().setFromUnitVectors(UP, span.divideScalar(length)), v([radius, length, radius]));
      },
      drum: (material, a, b, radius) => pen.rod(material, a, b, radius, 'drum'),
      bell: (a, b, radius) => pen.rod('bell', a, b, radius, 'bell'),
      ring: (material, at, normal, radius, geometry = 'ring') => put(geometry, material, v(at), new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), v(normal)), v([radius, radius, radius])),
      hoop: (material, at, normal, radius) => pen.ring(material, at, normal, radius, 'hoop'),
      can: (material, a, b, radius) => {
        const from = v(a), axis = v(b).sub(from).normalize(), past = (at, d) => v(at).addScaledVector(axis, d).toArray();
        pen.drum(material, a, b, radius);
        pen.drum('dark', past(a, -0.5), past(b, 0.5), radius * 0.72);
        pen.drum('hull', past(a, -0.7), past(b, 0.7), radius * 0.42);
        for (const at of [past(a, 0.5), past(b, -0.5)]) pen.hoop('truss', at, axis.toArray(), radius * 1.02);
      },
      vault: (material, fromX, toX, z, radius) => put('vault', material, v([(fromX + toX) / 2, 0, z]),
        new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(v([0, 1, 0]), v([1, 0, 0]), v([0, 0, -1]))), v([radius, toX - fromX, radius])),
      truss: (a, b, width, bay, material = 'truss', radius = 0.11) => {
        const start = v(a), axis = v(b).sub(start), length = axis.length(), bays = Math.max(1, Math.round(length / bay));
        axis.divideScalar(length);
        const side = new THREE.Vector3().crossVectors(axis, Math.abs(axis.y) > 0.9 ? v([1, 0, 0]) : UP).normalize(), top = new THREE.Vector3().crossVectors(side, axis);
        const corner = (i, k) => start.clone().addScaledVector(axis, length * k / bays)
          .addScaledVector(side, (i === 0 || i === 3 ? -1 : 1) * width / 2).addScaledVector(top, (i < 2 ? -1 : 1) * width / 2).toArray();
        for (let i = 0; i < 4; i++) {
          pen.rod(material, corner(i, 0), corner(i, bays), radius);
          for (let k = 0; k <= bays; k++) {
            pen.rod(material, corner(i, k), corner((i + 1) % 4, k), radius * 0.6);
            if (k < bays) pen.rod(material, corner(k % 2 ? i : (i + 1) % 4, k), corner(k % 2 ? (i + 1) % 4 : i, k + 1), radius * 0.6);
          }
        }
      },
      person: ([x, y, z], [towardX, towardZ]) => standing.push({ position: [x, y, z], up: [0, 1, 0], facing: [towardX - x, 0, towardZ - z] }),
      standIn: ({ position: [x, y, z] }) => {
        pen.rod('suit', [x, y, z], [x, y + 1.35, z], 0.27, 'drum');
        pen.ball('suit', 0.26, [x, y + 1.55, z]);
        pen.box('dark', [0.5, 0.7, 0.3], [x, y + 1.05, z + 0.3]);
      },
    };
    draw(pen);
    for (const { geometry, material, matrices } of batches.values()) {
      const mesh = new THREE.InstancedMesh(geometries[geometry], materials[material], matrices.length);
      matrices.forEach((m, i) => mesh.setMatrixAt(i, m));
      mesh.name = geometry + ':' + material;
      mesh.userData.shape = geometry;
      instanced.push(mesh);
      parent.add(mesh);
    }
    if (standing.length) {
      const place = new THREE.Group();
      place.name = 'people';
      parent.add(place);
      people.push({ group: place, slots: standing });
      assemble(place, crowd => standing.forEach(crowd.standIn));
    }
    return parent;
  };
  return {
    materials, geometries, assemble, people,
    named: (name, draw) => { const g = new THREE.Group(); g.name = name; return draw ? assemble(g, draw) : g; },
    keep: (name, geometry) => { geometries[name] = geometry; return geometry; },
    dispose: () => {
      instanced.forEach(m => m.dispose());
      Object.values(geometries).forEach(g => g.dispose());
      Object.values(materials).forEach(m => m.dispose());
    },
  };
}

const cell = (x, z) => { const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return s - Math.floor(s); };
function smoothNoise(x, z) {
  const i = Math.floor(x), j = Math.floor(z), a = EASE.both(x - i), b = EASE.both(z - j);
  return lerp(lerp(cell(i, j), cell(i + 1, j), a), lerp(cell(i, j + 1), cell(i + 1, j + 1), a), b);
}
const CRATERS = [[-150, -210, 62], [210, -260, 88], [-330, 60, 120], [120, 250, 70], [-90, 170, 28], [420, 120, 150], [-60, -110, 16], [150, -95, 20], [-520, -480, 210], [60, -620, 170]];
function groundHeight(x, z) {
  const r = Math.hypot(x - 35, z), rough = EASE.both(clamp01((r - 75) / 160));
  let h = (smoothNoise(x / 90, z / 90) - 0.5) * 20 + (smoothNoise(x / 24, z / 24) - 0.5) * 3 + Math.max(0, r - 700) * 0.09 * smoothNoise(x / 420 + 9, z / 420);
  for (const [cx, cz, radius] of CRATERS) {
    const d = Math.hypot(x - cx, z - cz) / radius;
    if (d < 1.7) h += radius * (d < 1 ? 0.26 * d * d - 0.2 : 0.06 * (1 - (d - 1) / 0.7) ** 2);
  }
  return h * rough;
}
function lunarGround(THREE, kit) {
  const RINGS = 96, SECTORS = 120, REACH = 2400, position = [], color = [], index = [];
  for (let i = 0; i <= RINGS; i++) for (let j = 0; j <= SECTORS; j++) {
    const r = REACH * (i / RINGS) ** 2.1, a = j / SECTORS * 2 * Math.PI, x = 35 + r * Math.cos(a), z = r * Math.sin(a);
    const shade = 0.055 + 0.05 * smoothNoise(x / 60, z / 60) + 0.035 * smoothNoise(x / 9, z / 9);
    position.push(x, groundHeight(x, z), z);
    color.push(shade, shade * 0.98, shade * 0.94);
    if (i < RINGS && j < SECTORS) { const k = i * (SECTORS + 1) + j, n = k + SECTORS + 1; index.push(k, k + 1, n, k + 1, n + 1, n); }
  }
  const geometry = kit.keep('ground', new THREE.BufferGeometry());
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  const mesh = new THREE.Mesh(geometry, kit.materials.ground);
  mesh.name = 'lunar_ground';
  mesh.userData.backdrop = true;
  return mesh;
}

function drawTether(pen, bottom, top) {
  for (const z of [-0.6, 0.6]) pen.box('tether', [0.08, top - bottom, 0.5], [0, (top + bottom) / 2, z]);
}

const LANDING_FIELD = { x: 24, z: -58, radius: 13 };
function drawLandingField(pen) {
  const { x, z, radius } = LANDING_FIELD;
  pen.drum('regolith', [x, -1, z], [x, 0.5, z], radius);
  for (const share of [0.55, 0.96]) pen.hoop('ochre', [x, 0.55, z], [0, 1, 0], radius * share);
  for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, at = [x + radius * Math.cos(a), 0, z + radius * Math.sin(a)]; pen.rod('truss', at, [at[0], 1.6, at[2]], 0.09); pen.ball('lamp', 0.3, [at[0], 1.7, at[2]]); }
  for (let k = 0; k < 4; k++) {
    const a = (k + 0.5) * Math.PI / 2, c = Math.cos(a), s = Math.sin(a);
    pen.rod('truss', [x + 2.2 * c, 5.4, z + 2.2 * s], [x + 4.8 * c, 0.8, z + 4.8 * s], 0.2);
    pen.rod('truss', [x + 2.2 * c, 3, z + 2.2 * s], [x + 4.8 * c, 0.8, z + 4.8 * s], 0.13);
    pen.drum('dark', [x + 4.8 * c, 0.5, z + 4.8 * s], [x + 4.8 * c, 0.8, z + 4.8 * s], 0.8);
    pen.ball('tank', 1.5, [x + 1.9 * c, 4.2, z + 1.9 * s]);
  }
  pen.bell([x, 3.4, z], [x, 1.6, z], 1.1);
  pen.can('hull', [x, 5.8, z], [x, 10.6, z], 2.7);
  pen.box('window', [3, 0.7, 0.2], [x, 9, z + 2.68]);
  pen.box('window', [0.2, 0.7, 3], [x - 2.68, 9, z]);
  pen.rod('truss', [x, 11, z], [x, 14, z], 0.1);
  pen.ball('lamp', 0.3, [x, 14.1, z]);
}

function surfaceScene(THREE, kit) {
  const scene = kit.named('surface', pen => {
    pen.drum('regolith', [0, -1, 0], [0, 1.1, 0], 17);
    pen.drum('dark', [0, 1.1, 0], [0, 1.5, 0], 3);
    pen.hoop('ochre', [0, 1.2, 0], [0, 1, 0], 13);
    for (let k = 0; k < 6; k++) {
      const a = (k + 0.5) * Math.PI / 3, x = Math.cos(a), z = Math.sin(a);
      pen.truss([x * 15, 1, z * 15], [x * 15, 27, z * 15], 1.4, 3.2);
      pen.ball('lamp', 0.4, [x * 14, 26, z * 14]);
    }
    pen.hoop('truss', [0, 27.5, 0], [0, 1, 0], 15);
    pen.hoop('truss', [0, 25, 0], [0, 1, 0], 15);
    pen.box('dark', [84, 0.3, 0.35], [45, 5, -1.1]);
    pen.box('dark', [84, 0.3, 0.35], [45, 5, 1.1]);
    for (let x = 4; x <= 86; x += 6) for (const z of [-1.1, 1.1]) {
      pen.rod('truss', [x, 0, z * 1.8], [x, 4.9, z], 0.14);
      if (x < 86) pen.rod('truss', [x, 0.4, z * 1.75], [x + 6, 4.8, z], 0.08);
    }
    pen.vault('vault', 52, 90, 0, 12);
    for (const x of [52, 71, 90]) for (let k = 0; k < 12; k++) {
      const p = i => [x, 12.1 * Math.sin(i * Math.PI / 12), 12.1 * Math.cos(i * Math.PI / 12)];
      pen.rod('truss', p(k), p(k + 1), 0.22);
    }
    for (const x of [56, 66, 76]) pen.box('lamp', [1.6, 0.15, 5], [x, 10.9, 0]);
    for (const [x0, x1, z] of [[56, 88, -30], [60, 86, 31], [96, 122, -16]]) {
      pen.vault('vault', x0, x1, z, 9);
      pen.box('hull', [0.5, 7, 9], [x0 + 0.6, 3.5, z]);
      pen.box('window', [0.2, 0.8, 5], [x0 + 0.3, 5.4, z]);
    }
    for (let k = 0; k < 5; k++) pen.drum('tank', [98 + k * 8, 0, 18], [98 + k * 8, 9, 18], 3.2);
    for (let row = 0; row < 3; row++) for (let k = 0; k < 7; k++) {
      pen.box('panel', [9, 5, 0.2], [-50 - row * 17, 4.5, -40 + k * 13]);
      pen.rod('truss', [-50 - row * 17, 0, -40 + k * 13], [-50 - row * 17, 2, -40 + k * 13], 0.2);
    }
    drawLandingField(pen);
    for (const at of [[10, 1.1, 6.5], [11.4, 1.1, 7.4]]) pen.person(at, [0, 0]);
    for (const [x, z] of [[24, 8], [46, -7]]) pen.person([x, 0, z], [x, 0]);
    for (let k = 0; k < 90; k++) {
      const a = cell(k, 3) * 2 * Math.PI, d = 45 + 260 * cell(k, 7) ** 1.6, x = 35 + d * Math.cos(a), z = d * Math.sin(a);
      if (Math.abs(z) > 45 || x < -20) pen.ball('regolith', 0.4 + 1.8 * cell(k, 11) ** 3, [x, groundHeight(x, z), z], 'rock');
    }
    for (const x of [16, 34]) for (const z of [-9, 9]) { pen.rod('truss', [x, 0, z], [x, 11, z], 0.12); pen.ball('lamp', 0.35, [x, 11, z]); }
  });
  const tether = kit.named('tether', pen => drawTether(pen, 1.5, 6000));
  scene.add(lunarGround(THREE, kit), tether);
  return scene;
}

function terminalScene(kit) {
  const scene = kit.named('terminal', pen => {
    for (const y of [8, 10.5]) pen.hoop('truss', [0, y, 0], [0, 1, 0], 16);
    for (let k = 0; k < 16; k++) {
      const a = k * Math.PI / 8, b = a + Math.PI / 8;
      pen.rod('truss', [16 * Math.cos(a), 8, 16 * Math.sin(a)], [16 * Math.cos(b), 10.5, 16 * Math.sin(b)], 0.16);
    }
    for (let k = 0; k < 4; k++) {
      const a = (k + 0.5) * Math.PI / 2;
      pen.truss([16 * Math.cos(a), 10.5, 16 * Math.sin(a)], [3 * Math.cos(a), 32, 3 * Math.sin(a)], 1.2, 3);
    }
    pen.can('hull', [0, 31, 0], [0, 38, 0], 4);
    pen.ring('ochre', [0, 34.5, 0], [0, 1, 0], 4.2);
    pen.truss([15, 10.5, 0], [46, 10.5, 0], 3.6, 3.6);
    for (const z of [-4.8, 4.8]) {
      pen.rod('truss', [26, 9, z / 3], [26, 6, z], 0.25);
      pen.rod('truss', [26, 6, z], [26, -4.4, z], 0.25);
      pen.box('ochre', [1, 0.8, 0.8], [26, -4.6, z]);
    }
    for (const z of [-3.4, 3.4]) {
      pen.can('hull', [31, 15.2, z], [44, 15.2, z], 2.7);
      pen.box('window', [8, 0.6, 0.2], [37.5, 15.6, z * 1.79]);
      pen.rod('truss', [33, 12.2, z / 2], [33, 13.2, z], 0.25);
      pen.rod('truss', [42, 12.2, z / 2], [42, 13.2, z], 0.25);
    }
    pen.truss([-27, 9, 0], [-58, 9, 0], 2, 3.4);
    for (const x of [-37, -52]) for (const z of [-10, 10]) pen.box('panel', [12, 0.2, 16], [x, 9, z]);
    pen.can('hull', [-17, 9, 0], [-26, 9, 0], 3.2);
    pen.box('window', [6, 0.7, 0.4], [-21.5, 9.6, 3.05]);
    pen.box('window', [6, 0.7, 0.4], [-21.5, 9.6, -3.05]);
    for (const x of [19, 27, 35, 43]) pen.ball('lamp', 0.28, [x, 8.4, 0]);
    for (const at of [[22, 12.4, 1], [28, 12.4, -1]]) pen.person(at, [0, 0]);
  });
  const moon = kit.named('distant_moon', pen => pen.ball('regolith', 270, [0, -9000, 0]));
  moon.userData.backdrop = true;
  scene.add(kit.named('tether', pen => drawTether(pen, -9000, 700)), moon);
  return scene;
}

function drawCraneRail(pen, x, fromZ, toZ, [footX, footY]) {
  pen.truss([x, 12, fromZ], [x, 12, toZ], 2, 3.2);
  const posts = Math.max(1, Math.round((toZ - fromZ) / 26));
  for (let k = 0; k <= posts; k++) { const z = lerp(fromZ, toZ, k / posts); pen.truss([x - 0.5, 12, z], [footX, footY, z], 1.1, 2.6); }
}

function harborScene(kit) {
  return kit.named('harbor', pen => {
    for (let k = -3; k <= 3; k++) {
      const z = k * 13;
      pen.drum(k % 2 ? 'hull' : 'tank', [-15, 0, z - 4.6], [-15, 0, z + 4.6], 3.4);
      for (const end of [-3.6, 3.6]) pen.ring('dark', [-15, 0, z + end], [0, 0, 1], 3.45);
      pen.box('window', [0.3, 0.7, 5], [-11.6, 0.9, z]);
      if (k < 3) pen.drum('dark', [-15, 0, z + 4.5], [-15, 0, z + 8.5], 1.7);
    }
    for (const z of [-26, 0, 26]) {
      pen.truss([-11.8, -3.1, z], [-3.6, -3.1, z], 2, 2.7);
      pen.drum('ochre', [-3.6, -3.1, z], [-2.1, -3.1, z], 1.5);
      for (const side of [-1.9, 1.9]) { pen.rod('truss', [-3.8, -2.2, z + side / 2], [-2.8, -1.3, z + side], 0.07); pen.ball('lamp', 0.24, [-2.8, -1.2, z + side]); }
    }
    for (const z of [-45, 45]) {
      pen.truss([-15, 0, z * 0.95], [-15, 0, z * 1.5], 1.6, 3);
      for (const x of [-32, 2]) pen.box('panel', [26, 0.2, 12], [x, 0, z * 1.34]);
    }
    pen.truss([-18, 0, 0], [-40, 0, 0], 3, 3.6);
    pen.can('hull', [-40, 0, -8], [-40, 0, 8], 4.6);
    pen.ball('tank', 5, [-40, 11, 0]);
    pen.ball('tank', 5, [-40, -11, 0]);
    drawCraneRail(pen, 0, -39, 39, [-12.4, 1.5]);
    for (const [x, z] of [[-9, 1], [-7, -25.4], [-8, 26.8]]) pen.person([x, -1.9, z], [0, z]);
  });
}

function yardScene(kit, receive) {
  return kit.named('yard', pen => {
    const reachZ = [receive.lot[2], receive.module[2], 0], fromZ = Math.min(...reachZ) - 6, toZ = Math.max(...reachZ) + 6;
    pen.truss([-10, -3.1, 0], [-1.6, -3.1, 0], 2, 2.7);
    pen.drum('ochre', [-1.6, -3.1, 0], [-0.1, -3.1, 0], 1.5);
    pen.truss([-13, -4.6, fromZ], [-13, -4.6, toZ], 3, 3.6);
    drawCraneRail(pen, 2, fromZ, toZ, [-12.6, -3.2]);
    for (const [cargo, material] of [['lot', 'lotFrame'], ['module', 'moduleFrame']]) {
      const [x, y, z] = receive[cargo], floor = y - PAYLOAD[cargo].size[1] / 2 - 0.35;
      for (const side of [-1.8, 1.8]) {
        pen.box(material, [4.4, 0.35, 0.4], [x, floor, z + side]);
        pen.rod('truss', [x - 1.5, floor, z + side], [-13, -4.6, z + side], 0.18);
      }
      for (const side of [-1.8, 1.8]) pen.ball('lamp', 0.24, [x + 2.35, floor, z + side]);
    }
    for (const side of [-1.9, 1.9]) { pen.rod('truss', [-1.8, -2.2, side / 2], [-0.8, -1.3, side], 0.07); pen.ball('lamp', 0.24, [-0.8, -1.2, side]); }
    for (const at of [[-6, -1.9, 0.4], [-13, -3, 6]]) pen.person(at, [0, 0]);
  });
}

function clampPair(THREE, kit, parent, cargo, seat) {
  const [, height, length] = PAYLOAD[cargo].size;
  const jaws = [-1, 1].map(side => {
    const jaw = kit.named('jaw', pen => {
      pen.box('ochre', [0.7, height * 0.55, 0.22], [0, height * 0.28, 0]);
      pen.box('ochre', [0.7, 0.3, 0.22], [0, height * 0.55, 0]);
    });
    jaw.position.set(seat[0], seat[1] - height / 2, seat[2] + side * (length / 2 + 0.18));
    parent.add(jaw);
    return { jaw, side };
  });
  return closed => jaws.forEach(({ jaw, side }) => { jaw.rotation.x = side * (1 - closed) * 1.1; });
}

function spacecraft(THREE, kit, name, { seats, bulk, accent }) {
  const aft = seats * SEAT_PITCH - 1.5;
  return kit.named(name, pen => {
    pen.truss([-5, -3.1, 0], [aft + 1, -3.1, 0], 1.8, 2.4, 'truss', 0.13);
    pen.drum('hull', [-6.6, -3.1, 0], [-5, -3.1, 0], 1.3);
    pen.drum('dark', [-NOSE_TO_LOT, -3.1, 0], [-6.6, -3.1, 0], 0.95);
    pen.drum('hull', [-4.4, -5.4, 0], [0.4, -5.4, 0], 1.45);
    pen.box('window', [0.25, 0.6, 1.5], [-4.45, -5.1, 0]);
    pen.box(accent, [4.9, 0.35, 0.12], [-2, -5.3, 1.45]);
    pen.box(accent, [4.9, 0.35, 0.12], [-2, -5.3, -1.45]);
    pen.box('truss', [0.5, 0.5, 9], [-4, -3.1, 0]);
    for (let k = 0; k < seats; k++) for (const z of [-1.6, 1.6]) {
      pen.box('dark', [0.5, 0.25, 1.7], [k * SEAT_PITCH, -2, z * 1.5]);
      pen.rod('dark', [k * SEAT_PITCH, -2, z * 1.98], [k * SEAT_PITCH, -1.2, z * 1.98], 0.1);
      pen.rod('truss', [k * SEAT_PITCH, -3, z / 2], [k * SEAT_PITCH, -2.1, z], 0.16);
    }
    for (const k of bulk) {
      pen.box('cargo', [2.4, 2.4, 6], [k * SEAT_PITCH, 0, 0]);
      for (const z of [-2.2, 0, 2.2]) pen.box('dark', [2.55, 2.55, 0.2], [k * SEAT_PITCH, 0, z]);
      pen.rod('dark', [k * SEAT_PITCH, -2, 0], [k * SEAT_PITCH, -1, 0], 0.5);
    }
    for (const [y, z] of [[-1.3, -1.9], [-1.3, 1.9], [-4.9, -1.9], [-4.9, 1.9]]) pen.ball('tank', 1.75, [aft + 3, y, z]);
    pen.drum('dark', [aft + 4.8, -3.1, 0], [aft + 5.4, -3.1, 0], 2.8);
    for (const z of [-1.4, 1.4]) pen.bell([aft + 5.4, -3.1, z], [aft + 8.2, -3.1, z], 1.15);
    for (const side of [-1, 1]) {
      pen.box('panel', [4.2, 0.16, 7], [aft + 2.6, -3.1, side * 8]);
      pen.rod('truss', [aft + 2.6, -3.1, side * 1], [aft + 2.6, -3.1, side * 4.6], 0.16);
      pen.box('hull', [0.7, 0.7, 0.7], [-4, -3.1, side * 4.7]);
      pen.ball('lamp', 0.16, [-4, -2.6, side * 4.7]);
    }
  });
}

function climberCar(THREE, kit) {
  const car = kit.named('climber', pen => {
    pen.truss([0, -6.5, 0], [0, 6.5, 0], 3.4, 3.25, 'hull', 0.16);
    for (const z of [-2.2, 2.2]) { pen.box('ochre', [4.4, 0.25, 0.5], [3.6, -3.5, z]); pen.box('ochre', [0.6, 0.25, 1.2], [4.2, -3.5, z * 1.25]); pen.rod('truss', [1.7, -6, z * 0.7], [5.2, -3.6, z], 0.13); }
    pen.drum('hull', [-4.6, -2.8, 0], [-4.6, 3.6, 0], 2.5);
    pen.ball('hull', 2.5, [-4.6, 3.6, 0]);
    pen.drum('window', [-4.6, 1.2, 0], [-4.6, 2.3, 0], 2.54);
    pen.drum('dark', [-4.6, -3.4, 0], [-4.6, -2.8, 0], 2.1);
    for (const side of [-1, 1]) {
      pen.box('panel', [3, 0.15, 9], [0, -6, side * 7]);
      pen.rod('truss', [0, -2, side * 1.7], [0, -5.9, side * 9], 0.1);
      pen.ball('lamp', 0.22, [side * 1.7, 6.9, 1.7]);
    }
  });
  const wheels = [-4.5, 0, 4.5].flatMap(y => [-1, 1].map(side => {
    const wheel = new THREE.Mesh(kit.geometries.wheel || kit.keep('wheel', new THREE.CylinderGeometry(0.72, 0.72, 2, 10).rotateX(Math.PI / 2)), kit.materials.wheel);
    wheel.position.set(side * 0.78, y, 0);
    car.add(wheel);
    return { wheel, side };
  }));
  return { car, roll: height => wheels.forEach(({ wheel, side }) => { wheel.rotation.z = side * (height / 0.72 % (2 * Math.PI)); }) };
}

function craneArm(THREE, kit, name, { shoulderY, shoulderX, rides, bend }) {
  const root = kit.named(name);
  const base = kit.named('base', pen => { pen.box('ochre', [2.6, 0.7, 2.6], [0, 0.6, 0]); pen.ball('dark', 0.75, [0, 0, 0]); });
  const link = width => kit.named('link', pen => {
    pen.truss([0, 0, 0], [0, ARM_LINK, 0], width, 1.7, 'hull', 0.12);
    pen.ball('dark', 0.55, [0, ARM_LINK, 0]);
  });
  const upper = link(0.95), lower = link(0.7);
  const hand = kit.named('hand', pen => { pen.drum('dark', [0, 0.1, 0], [0, 0.75, 0], 0.5); pen.box('ochre', [1.5, 0.22, 2.6], [0, 0, 0]); });
  const fingers = [-1, 1].map(side => {
    const finger = kit.named('finger', pen => pen.box('ochre', [0.7, 0.47, 0.16], [0, -0.235, 0]));
    finger.userData.side = side;
    hand.add(finger);
    return finger;
  });
  root.add(base, upper, lower, hand);
  const UP = new THREE.Vector3(0, 1, 0), shoulder = new THREE.Vector3(), wrist = new THREE.Vector3(), elbow = new THREE.Vector3(), span = new THREE.Vector3(), pole = new THREE.Vector3();
  return {
    root,
    reach([x, y, z], topOffset, closed) {
      shoulder.set(shoulderX, shoulderY, rides ? z : 0);
      hand.position.set(x, y + topOffset + GRIP_GAP, z);
      wrist.copy(hand.position);
      wrist.y += 0.75;
      span.subVectors(wrist, shoulder);
      const length = span.length();
      if (length > 2 * ARM_LINK) throw new RangeError('Freight crane cannot reach ' + [x, y, z].map(n => n.toFixed(1)).join(', '));
      span.divideScalar(length);
      pole.set(0, 0, bend).addScaledVector(span, -span.z * bend).normalize();
      elbow.copy(shoulder).addScaledVector(span, length / 2).addScaledVector(pole, Math.sqrt(ARM_LINK ** 2 - length ** 2 / 4));
      base.position.copy(shoulder);
      upper.position.copy(shoulder);
      upper.quaternion.setFromUnitVectors(UP, span.subVectors(elbow, shoulder).normalize());
      lower.position.copy(elbow);
      lower.quaternion.setFromUnitVectors(UP, span.subVectors(wrist, elbow).normalize());
      fingers.forEach(f => f.position.set(0, 0, f.userData.side * lerp(1.45, 0.95, closed)));
    },
  };
}

function lotCargo(kit) {
  return kit.named('tracked_lot', pen => {
    for (const x of [-1.1, 1.1]) for (const y of [-1.1, 1.1]) pen.box('lotFrame', [0.18, 0.18, 6], [x, y, 0]);
    for (const z of [-2.9, 0, 2.9]) for (const s of [-1.1, 1.1]) { pen.box('lotFrame', [2.4, 0.18, 0.18], [0, s, z]); pen.box('lotFrame', [0.18, 2.4, 0.18], [s, 0, z]); }
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) pen.drum('lot', [-0.72 + i * 0.48, -0.72 + j * 0.48, -2.75], [-0.72 + i * 0.48, -0.72 + j * 0.48, 2.75], 0.22);
  });
}
function importedModule(kit) {
  return kit.named('imported_module', pen => {
    pen.drum('module', [0, 0, -2.1], [0, 0, 2.1], 1.5);
    for (const z of [-2.1, -0.7, 0.7, 2.1]) pen.ring('moduleFrame', [0, 0, z], [0, 0, 1], 1.55);
    for (const z of [-2.35, 2.35]) pen.drum('moduleFrame', [0, 0, z - 0.15], [0, 0, z + 0.15], 1.25);
    for (const x of [-1.5, 1.5]) pen.box('moduleFrame', [0.25, 0.3, 4.6], [x, -1.45, 0]);
    for (const z of [-1.4, 1.4]) { pen.box('moduleFrame', [3.2, 0.25, 0.3], [0, -1.65, z]); pen.box('moduleFrame', [1.2, 0.35, 0.3], [0, 1.62, z]); }
  });
}

export function createFreight(THREE, { yard = {} } = {}) {
  const plan = freightPlan(yard), kit = createKit(THREE);
  const berth = { ...DEFAULT_YARD.berth, ...yard.berth };
  const group = kit.named('yard_freight');
  const scenes = {
    surface: surfaceScene(THREE, kit), terminal: terminalScene(kit), harbor: harborScene(kit),
    yard: yard.drawStandIn ?? DEFAULT_YARD.drawStandIn ? yardScene(kit, plan.receive) : kit.named('yard'),
  };
  const approach = new THREE.Vector3(...berth.approach).normalize(), up = new THREE.Vector3(...berth.up);
  const side = new THREE.Vector3().crossVectors(approach, up).normalize();
  scenes.yard.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(approach, up.crossVectors(side, approach), side));
  scenes.yard.position.set(...berth.position);
  group.add(...Object.values(scenes));

  const { car, roll } = climberCar(THREE, kit);
  const vehicles = {
    cart: kit.named('cart', pen => {
      pen.box('dark', [4, 0.5, 2.6], [0, -1.6, 0]);
      pen.box('ochre', [3.4, 0.2, 0.3], [0, -1.3, -1]);
      pen.box('ochre', [3.4, 0.2, 0.3], [0, -1.3, 1]);
    }),
    climber: car,
    freighter: spacecraft(THREE, kit, 'freighter', { seats: 3, bulk: [1, 2], accent: 'ochre' }),
    importer: spacecraft(THREE, kit, 'import_ship', { seats: 3, bulk: [2], accent: 'module' }),
    tug: spacecraft(THREE, kit, 'tug', { seats: 2, bulk: [], accent: 'lot' }),
  };
  const jaws = [['climber', 'lot'], ['freighter', 'lot'], ['importer', 'module'], ['tug', 'lot'], ['tug', 'module']]
    .map(([holder, cargo]) => ({ holder, cargo, set: clampPair(THREE, kit, vehicles[holder], cargo, SEATS[holder][cargo]) }));
  const arms = {
    terminal: { arm: craneArm(THREE, kit, 'terminal_arm', { shoulderX: 17, shoulderY: 7.4, rides: false, bend: 1 }) },
    harbor: {
      lotArm: craneArm(THREE, kit, 'harbor_lot_arm', { shoulderX: 0, shoulderY: 9.7, rides: true, bend: -1 }),
      moduleArm: craneArm(THREE, kit, 'harbor_module_arm', { shoulderX: 0, shoulderY: 9.7, rides: true, bend: 1 }),
    },
    yard: { arm: craneArm(THREE, kit, 'berth_arm', { shoulderX: 2, shoulderY: 9.7, rides: true, bend: -1 }) },
  };
  for (const [leg, set] of Object.entries(arms)) for (const { root } of Object.values(set)) scenes[leg].add(root);
  const cargo = { lot: lotCargo(kit), module: importedModule(kit) };

  const closing = (holds, holder, u) => {
    const takes = holds.findIndex(([, name]) => name === holder);
    if (takes < 0) return 0;
    const start = holds[takes][0], end = holds[takes + 1]?.[0] ?? Infinity, settle = 0.015;
    const taken = start === 0 ? 1 : clamp01((u - start + settle) / settle);
    return Math.min(taken, 1 - clamp01((u - end) / settle));
  };
  const nextCargo = (leg, holder, u) => Object.entries(leg.holds)
    .filter(([, holds]) => holds.some(([, name]) => name === holder))
    .find(([, holds]) => { const i = holds.findIndex(([, name]) => name === holder); return u < (holds[i + 1]?.[0] ?? Infinity) + 0.03; })?.[0];

  let shown = null;
  function seek(progress, { follow = 'lot' } = {}) {
    const pose = plan.at(progress), leg = plan.legs[pose.index], here = scenes[pose.leg];
    for (const [id, scene] of Object.entries(scenes)) scene.visible = id === pose.leg;
    for (const [name, vehicle] of Object.entries(vehicles)) {
      vehicle.visible = !!pose.movers[name];
      if (!vehicle.visible) continue;
      if (vehicle.parent !== here) here.add(vehicle);
      vehicle.position.set(...pose.movers[name]);
    }
    if (pose.movers.climber) roll(pose.movers.climber[1]);
    for (const { holder, cargo: name, set } of jaws) if (vehicles[holder].visible) set(closing(leg.holds[name], holder, pose.u));
    for (const [name, arm] of Object.entries(arms[pose.leg] || {})) {
      const load = nextCargo(leg, name, pose.u);
      const lotTop = PAYLOAD.lot.size[1] / 2, moduleTop = PAYLOAD.module.size[1] / 2;
      const top = pose.leg === 'yard' ? lerp(lotTop, moduleTop, EASE.both(clamp01((pose.u - 0.62) / 0.05))) : load === 'module' || name === 'moduleArm' ? moduleTop : lotTop;
      arm.reach(pose.movers[name], top, load ? closing(leg.holds[load], name, pose.u) : 0);
    }
    for (const [name, object] of Object.entries(cargo)) {
      object.visible = !!pose.cargo[name];
      if (!object.visible) continue;
      if (object.parent !== here) here.add(object);
      object.position.set(...pose.cargo[name].position);
    }
    kit.materials.lot.emissive.set(follow === 'lot' ? 0x6a4410 : 0x000000);
    kit.materials.module.emissive.set(follow === 'module' ? 0x1d4a78 : 0x000000);
    shown = pose;
    return pose;
  }

  const anchorObjects = { ...cargo, ...vehicles, ...scenes, cabin: car };
  const anchorOffsets = { cabin: [-4.6, 1.75, 0], surface: [0, 9, 0], yard: [NOSE_TO_LOT, 0, 0] };
  seek(0);
  return {
    group, people: kit.people, seek, legs: plan.legs.map(({ id, name, ref, status, say, from, to }) => ({ id, name, ref, status, say, from, to })),
    handoffs: plan.handoffs,
    pose: () => shown,
    anchor(name) {
      const object = anchorObjects[name];
      if (!object) throw new RangeError('Unknown freight anchor ' + name);
      for (let o = object; o && o !== group; o = o.parent) if (!o.visible) return null;
      if (object !== group && !object.parent) return null;
      group.updateWorldMatrix(true, true);
      return object.localToWorld(new THREE.Vector3(...(anchorOffsets[name] || [0, 0, 0])));
    },
    dispose() { group.removeFromParent(); group.clear(); kit.dispose(); },
  };
}
