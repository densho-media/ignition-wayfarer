const PERSON_HEIGHT_M = 1.75;
const PAD_GAP_M = 0.5;
const ARM_WITHDRAW_FROM = 0.9;
const GALLERY = { length_m: 18, radius_m: 3 };
const WALKWAY_DEPTH_M = 2;
const WORKSITE = { length_m: 6, depth_m: 3, above_ship_m: 2, aft_of_part_m: 17.6, outboard_of_part_m: 1 };
const VISITOR_PORT_RADIUS_M = 1.6;
const CARGO_PORT_RADIUS_M = 3.2;
const LANDSCAPE_VIEW = [0.62, 0.34, 0.71];
const PORTRAIT_VIEW = [0.8, 0.5, 0.36];

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
const add = (a, b) => a.map((v, i) => v + b[i]);
const subtract = (a, b) => a.map((v, i) => v - b[i]);
const scale = (a, s) => a.map(v => v * s);
const dot = (a, b) => a.reduce((sum, v, i) => sum + v * b[i], 0);
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = a => scale(a, 1 / Math.hypot(...a));
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

function requireBounds(bounds, label) {
  const { min, max } = bounds ?? {};
  const valid = [min, max].every(p => p?.length === 3 && p.every(Number.isFinite)) && min.every((v, i) => v < max[i]);
  if (!valid) throw new RangeError(`yard-frame: ${label} needs finite min and max [x, y, z] in metres with min below max`);
}

function trussStruts(from, to, sideways, depth_m, strutRadius_m) {
  const span = subtract(to, from), along = unit(span);
  const side = scale(unit(sideways), depth_m / 2), rise = scale(unit(cross(along, sideways)), depth_m / 2);
  const corners = [[1, 1], [-1, 1], [-1, -1], [1, -1]].map(([s, r]) => add(scale(side, s), scale(rise, r)));
  const bays = Math.max(1, Math.round(Math.hypot(...span) / (depth_m * 1.3)));
  const node = (bay, corner) => add(mix(from, to, bay / bays), corners[corner % 4]);
  const struts = corners.map((_, c) => ({ from: node(0, c), to: node(bays, c), radius_m: strutRadius_m }));
  for (let bay = 0; bay <= bays; bay++) for (let c = 0; c < 4; c++) {
    struts.push({ from: node(bay, c), to: node(bay, c + 1), radius_m: strutRadius_m * 0.6 });
    if (bay < bays) struts.push({ from: node(bay, c + bay % 2), to: node(bay + 1, c + 1 - bay % 2), radius_m: strutRadius_m * 0.6 });
  }
  return struts;
}

function railedDeck([x, floorY, z], length_m, depth_m, railedEdge) {
  const railZ = z + railedEdge * (depth_m / 2 - 0.05), posts = Math.max(2, Math.round(length_m / 3));
  const bar = (height_m, thick_m) => ({ role: 'handrail', center: [x, floorY + height_m, railZ], size: [length_m, thick_m, thick_m] });
  return [
    { role: 'deck', center: [x, floorY - 0.1, z], size: [length_m, 0.2, depth_m] }, bar(1.1, 0.07), bar(0.55, 0.05),
    ...Array.from({ length: posts + 1 }, (_, i) => ({
      role: 'handrail', center: [x + (i / posts - 0.5) * (length_m - 0.1), floorY + 0.55, railZ], size: [0.06, 1.1, 0.06],
    })),
  ];
}

// Metres in the ship's runtime axes: bow +X, up +Y. The cradle closes the keel and -Z sides and stays open to +Z, +Y and both ends.
// `focus` is the box of the part a visitor follows; its installation lane comes in from the open +Y side.
export function yardFrameLayout({ bounds, brow, focus }) {
  requireBounds(bounds, 'bounds');
  const { min, max } = bounds;
  const [length, height, width] = subtract(max, min);
  const [, midY, midZ] = mix(min, max, 0.5);
  const section = Math.max(height, width);
  const bow = brow ?? { min: [max[0] - section * 0.1, min[1], min[2]], max };
  requireBounds(bow, 'brow');
  const browCentre = mix(bow.min, bow.max, 0.5);
  const part = focus ?? { min: subtract(browCentre, [0.5, 0.5, 0.5]), max: add(browCentre, [0.5, 0.5, 0.5]) };
  requireBounds(part, 'focus');
  const partCentre = mix(part.min, part.max, 0.5);

  const clearance_m = clamp(section * 0.06, 2, 8);
  const beam_m = clamp(section * 0.06, 1.2, 6);
  const rib_m = beam_m * 0.7;
  const strut_m = beam_m * 0.06;
  const keelY = min[1] - clearance_m - beam_m / 2, wallZ = min[2] - clearance_m - beam_m / 2;
  const ribKeelY = keelY - beam_m / 2 - rib_m / 2, ribWallZ = wallZ - beam_m / 2 - rib_m / 2;
  const zAt = share => midZ + share * width / 2, yAt = share => midY + share * height / 2;
  const structure = [], decks = [], arms = [], lamps = [];

  const beams = {
    keel_near: { y: keelY, z: zAt(0.55), inward: [0, 1, 0], across: [0, 0, 1] },
    keel_far: { y: keelY, z: zAt(-0.55), inward: [0, 1, 0], across: [0, 0, 1] },
    wall_low: { y: yAt(-0.45), z: wallZ, inward: [0, 0, 1], across: [0, 1, 0] },
    wall_high: { y: yAt(0.55), z: wallZ, inward: [0, 0, 1], across: [0, 1, 0] },
  };
  const railWidth_m = beam_m * 0.06, rails = {};
  for (const [name, { y, z, inward, across }] of Object.entries(beams)) {
    structure.push(...trussStruts([min[0], y, z], [max[0], y, z], across, beam_m, strut_m));
    const railCentre = add([0, y, z], scale(inward, beam_m / 2 + railWidth_m / 2));
    const onRail = x => add([x, 0, 0], railCentre);
    rails[name] = { start: onRail(min[0]), end: onRail(max[0]), inward, across, gauge_m: beam_m * 0.7 };
    for (const side of [-1, 1]) decks.push({
      role: 'rail', center: add(onRail((min[0] + max[0]) / 2), scale(across, side * beam_m * 0.35)),
      size: [length, railWidth_m, railWidth_m],
    });
  }

  const ribCount = Math.max(3, Math.round(length / (section * 0.5)) + 1);
  const ribStations = Array.from({ length: ribCount }, (_, i) => min[0] + rib_m / 2 + (length - rib_m) * i / (ribCount - 1));
  ribStations.forEach((x, i) => {
    const path = [[x, ribKeelY, zAt(0.75)], [x, ribKeelY, min[2]], [x, min[1], ribWallZ], [x, yAt(0.75), ribWallZ]];
    for (let k = 1; k < path.length; k++) structure.push(...trussStruts(path[k - 1], path[k], [1, 0, 0], rib_m, strut_m));
    lamps.push(path[0], path.at(-1));
    if (i % 2 === 0) for (const { y, z, inward } of Object.values(beams)) {
      const root = add([x, y, z], scale(inward, beam_m / 2));
      arms.push({ root, inward, reach_m: clearance_m - PAD_GAP_M });
    }
  });

  const outboardZ = max[2] + clearance_m;
  const galleryZ = outboardZ + Math.max(12, width * 0.25);
  const galleryX = Math.max(min[0] + GALLERY.length_m, bow.min[0] - section * 0.2);
  const galleryY = yAt(-0.55);
  const pierTop = galleryY - GALLERY.radius_m;
  structure.push(
    ...trussStruts([galleryX, ribKeelY, zAt(0.4)], [galleryX, ribKeelY, galleryZ + rib_m / 2], [1, 0, 0], rib_m, strut_m),
    ...trussStruts([galleryX, ribKeelY, galleryZ], [galleryX, pierTop, galleryZ], [1, 0, 0], rib_m, strut_m));
  const gallery = { center: [galleryX, galleryY, galleryZ], ...GALLERY };
  const walkwayZ = galleryZ - GALLERY.radius_m - 1;
  const walkwayY = galleryY - 1.6;
  decks.push(...railedDeck([galleryX, walkwayY, walkwayZ], GALLERY.length_m, WALKWAY_DEPTH_M, -1));
  for (const share of [-0.3, -0.18, -0.06, 0.06, 0.18, 0.3]) decks.push({
    role: 'window', center: [galleryX + share * GALLERY.length_m, galleryY + 0.7, galleryZ - GALLERY.radius_m * 0.94],
    size: [GALLERY.length_m * 0.1, 1.5, 0.5],
  });
  const people = [-0.36, -0.28, 0.05, 0.31].map(share => [galleryX + share * GALLERY.length_m, walkwayY, walkwayZ]);

  const site = [part.min[0] - WORKSITE.aft_of_part_m, max[1] + WORKSITE.above_ship_m, part.min[2] - WORKSITE.outboard_of_part_m];
  const boomY = site[1] + rib_m / 2;
  structure.push(
    ...trussStruts([site[0], yAt(0.55), ribWallZ], [site[0], boomY + rib_m / 2, ribWallZ], [1, 0, 0], rib_m, strut_m),
    ...trussStruts([site[0], boomY, ribWallZ + rib_m / 2], [site[0], boomY, site[2] - WORKSITE.depth_m / 2], [1, 0, 0], rib_m, strut_m));
  decks.push(...railedDeck(site, WORKSITE.length_m, WORKSITE.depth_m, 1), ...[1.1, 0.55].map(height_m => ({
    role: 'handrail', center: add(site, [WORKSITE.length_m / 2 - 0.05, height_m, 0]), size: [0.06, 0.06, WORKSITE.depth_m],
  })), { role: 'handrail', center: add(site, [WORKSITE.length_m / 2 - 0.05, 0.55, 0.05 - WORKSITE.depth_m / 2]), size: [0.06, 1.1, 0.06] });
  const leaningOut = add(site, [WORKSITE.length_m / 2 + 0.2, 0, 0.3]);
  people.push(add(site, [0, 0, 0.6]), add(site, [-WORKSITE.length_m * 0.3, 0, -0.3]));

  const cargoX = min[0] + length * 0.28, cargoLength = clamp(section * 0.3, 14, 30);
  const cargoFar = outboardZ + cargoLength;
  for (const side of [-1, 1]) {
    const x = cargoX + side * cargoLength * 0.35;
    structure.push(...trussStruts([x, ribKeelY, zAt(0.4)], [x, ribKeelY, cargoFar], [1, 0, 0], rib_m, strut_m));
    lamps.push([x, ribKeelY + rib_m / 2 + 0.6, cargoFar]);
    decks.push({ role: 'guide', center: [x, ribKeelY + rib_m / 2 + 0.3, (outboardZ + cargoFar) / 2], size: [0.6, 0.6, cargoLength] });
  }
  structure.push(...trussStruts([cargoX - cargoLength / 2, ribKeelY, cargoFar], [cargoX + cargoLength / 2, ribKeelY, cargoFar], [0, 0, 1], rib_m, strut_m));
  const cargoPort = [cargoX, ribKeelY + rib_m / 2 + CARGO_PORT_RADIUS_M, cargoFar];
  const visitorPort = [galleryX, galleryY, galleryZ + GALLERY.radius_m + 0.8];
  const ports = [
    { center: cargoPort, radius_m: CARGO_PORT_RADIUS_M, tube_m: 0.35 },
    { center: visitorPort, radius_m: VISITOR_PORT_RADIUS_M, tube_m: 0.25 },
  ];

  const eyeOf = ([x, y, z]) => [x, y + PERSON_HEIGHT_M * 0.94, z];
  const lookingAt = (position, target) => ({ position, direction: unit(subtract(target, position)) });
  const railPoint = (name, share) => mix(rails[name].start, rails[name].end, share);
  const anchors = {
    docking: {
      cargo: { position: cargoPort, direction: [0, 0, 1] },
      visitor: { position: visitorPort, direction: [0, 0, 1] },
    },
    work: {
      receiving: { position: [cargoX, ribKeelY + rib_m / 2 + 0.6, outboardZ], direction: [0, 0, -1] },
      fabrication: { position: railPoint('keel_near', 0.28), direction: [0, 1, 0] },
      finishing: { position: railPoint('keel_near', 0.46), direction: [0, 1, 0] },
      inspection: { position: railPoint('keel_near', 0.62), direction: [0, 1, 0] },
      installation: lookingAt([part.min[0] - 1, max[1] + clearance_m, partCentre[2]], partCentre),
    },
    observation: {
      walkway: lookingAt(eyeOf([galleryX, walkwayY, walkwayZ]), browCentre),
      gallery: lookingAt([galleryX, galleryY + 0.7, galleryZ], browCentre),
      worksite: lookingAt(eyeOf(leaningOut), partCentre),
    },
  };
  const extents = {
    min: [min[0], ribKeelY - rib_m / 2, ribWallZ - rib_m / 2],
    max: [max[0], boomY + rib_m / 2, Math.max(cargoFar + rib_m / 2, visitorPort[2] + 0.25)],
  };
  return { bounds, brow: bow, focus: part, clearance_m, extents, structure, decks, arms, lamps, gallery, people, ports, rails, anchors };
}

export function yardFraming({ extents }, { fov_deg, aspect, margin = 1.06 }) {
  const toCamera = unit(aspect < 1 ? PORTRAIT_VIEW : LANDSCAPE_VIEW);
  const right = unit(cross([0, 1, 0], toCamera)), up = cross(toCamera, right);
  const target = mix(extents.min, extents.max, 0.5);
  const tanUp = Math.tan(fov_deg * Math.PI / 360), tanRight = tanUp * aspect;
  let distance = 0;
  for (let corner = 0; corner < 8; corner++) {
    const p = subtract([0, 1, 2].map(axis => (corner >> axis & 1 ? extents.max : extents.min)[axis]), target);
    distance = Math.max(distance, dot(p, toCamera) + margin * Math.max(Math.abs(dot(p, right)) / tanRight, Math.abs(dot(p, up)) / tanUp));
  }
  return { position: add(target, scale(toCamera, distance)), target };
}

export function createYardFrame(THREE, { bounds, brow, focus }) {
  const layout = yardFrameLayout({ bounds, brow, focus });
  const group = new THREE.Group();
  group.name = 'yard-frame';
  group.userData = { representation: 'SCHEMATIC', supports: 'SCHEMATIC' };
  const owned = [];
  const own = resource => { owned.push(resource); return resource; };
  const metal = (color, roughness = 0.6) => own(new THREE.MeshStandardMaterial({ color, roughness, metalness: 0.35 }));
  const glow = color => own(new THREE.MeshBasicMaterial({ color, toneMapped: false }));
  const materials = {
    structure: metal(0xa9b3be), rail: metal(0xc4ccd4, 0.35), service: metal(0xd8a23c), hull: metal(0xd5dae0, 0.5),
    suit: metal(0xf2f4f6, 0.8), visor: metal(0x2a3340, 0.25), window: glow(0xffd9a0), lamp: glow(0xffc56e),
  };
  const boxGeometry = own(new THREE.BoxGeometry(1, 1, 1));
  const matrix = new THREE.Matrix4(), turn = new THREE.Quaternion(), size = new THREE.Vector3(), at = new THREE.Vector3();
  const vertical = new THREE.Vector3(0, 1, 0), heading = new THREE.Vector3();

  function repeated(name, geometry, material, items, place) {
    const mesh = own(new THREE.InstancedMesh(geometry, material, items.length));
    mesh.name = `yard-frame:${name}`;
    items.forEach((item, i) => { place(item); mesh.setMatrixAt(i, matrix.compose(at, turn, size)); });
    mesh.computeBoundingSphere();
    group.add(mesh);
    return mesh;
  }
  function placeBar(from, to, radius_m) {
    heading.set(...to).sub(at.set(...from));
    size.set(radius_m, heading.length(), radius_m);
    at.addScaledVector(heading, 0.5);
    turn.setFromUnitVectors(vertical, heading.normalize());
  }
  const placeUpright = (center, dimensions) => { at.set(...center); size.set(...dimensions); turn.identity(); };

  const strutGeometry = own(new THREE.CylinderGeometry(1, 1, 1, 6, 1, true));
  repeated('structure', strutGeometry, materials.structure, layout.structure, s => placeBar(s.from, s.to, s.radius_m));
  const deckMaterial = { rail: materials.rail, deck: materials.structure, handrail: materials.service, guide: materials.service, window: materials.window };
  for (const [role, material] of Object.entries(deckMaterial))
    repeated(role, boxGeometry, material, layout.decks.filter(d => d.role === role), d => placeUpright(d.center, d.size));
  repeated('lamps', own(new THREE.SphereGeometry(1, 8, 6)), materials.lamp, layout.lamps, p => {
    const radius_m = Math.max(0.35, layout.clearance_m * 0.12);
    placeUpright(p, [radius_m, radius_m, radius_m]);
  });
  const helmet_m = 0.17, bodyHeight_m = PERSON_HEIGHT_M - 1.6 * helmet_m;
  repeated('people', own(new THREE.CapsuleGeometry(0.24, bodyHeight_m - 0.48, 4, 10)), materials.suit, layout.people,
    ([x, y, z]) => placeUpright([x, y + bodyHeight_m / 2, z], [1, 1, 0.8]));
  repeated('helmets', own(new THREE.SphereGeometry(helmet_m, 12, 8)), materials.visor, layout.people,
    ([x, y, z]) => placeUpright([x, y + PERSON_HEIGHT_M - helmet_m, z], [1, 1, 1]));

  const { gallery } = layout;
  const hull = new THREE.Mesh(own(new THREE.CapsuleGeometry(gallery.radius_m, gallery.length_m - gallery.radius_m, 6, 24)), materials.hull);
  hull.name = 'yard-frame:gallery';
  hull.position.set(...gallery.center);
  hull.rotation.z = Math.PI / 2;
  group.add(hull);
  for (const [i, port] of layout.ports.entries()) {
    const ring = new THREE.Mesh(own(new THREE.TorusGeometry(port.radius_m, port.tube_m, 8, 32)), materials.service);
    ring.name = `yard-frame:port-${['cargo', 'visitor'][i]}`;
    ring.position.set(...port.center);
    group.add(ring);
  }

  const armRadius_m = layout.clearance_m * 0.06;
  const armMesh = repeated('support-arms', strutGeometry, materials.service, layout.arms,
    arm => placeBar(arm.root, add(arm.root, scale(arm.inward, arm.reach_m)), armRadius_m));
  const padMesh = repeated('support-pads', boxGeometry, materials.service, layout.arms, arm => placePad(arm, arm.reach_m));
  function placePad(arm, reach_m) {
    const thick_m = armRadius_m, broad_m = armRadius_m * 7;
    placeUpright(add(arm.root, scale(arm.inward, reach_m - thick_m / 2)), arm.inward.map(v => v ? thick_m : broad_m));
  }

  const outline = new THREE.Group();
  outline.name = 'yard-frame:ship-outline';
  const cornerPoints = [];
  for (let corner = 0; corner < 8; corner++) {
    const pick = axis => (corner >> axis & 1 ? bounds.max : bounds.min)[axis];
    const reach_m = Math.min(...subtract(bounds.max, bounds.min)) * 0.18;
    for (let axis = 0; axis < 3; axis++) {
      const start = [pick(0), pick(1), pick(2)], end = [...start];
      end[axis] += (corner >> axis & 1 ? -1 : 1) * reach_m;
      cornerPoints.push(...start, ...end);
    }
  }
  const outlineGeometry = own(new THREE.BufferGeometry());
  outlineGeometry.setAttribute('position', new THREE.Float32BufferAttribute(cornerPoints, 3));
  outline.add(new THREE.LineSegments(outlineGeometry, own(new THREE.LineBasicMaterial({ color: 0x74d7e8, transparent: true, opacity: 0.7 }))));
  group.add(outline);

  const anchors = {};
  for (const [kind, named] of Object.entries(layout.anchors)) {
    anchors[kind] = {};
    for (const [name, { position, direction }] of Object.entries(named)) {
      const anchor = new THREE.Object3D();
      anchor.name = `yard-frame:${kind}.${name}`;
      anchor.position.set(...position);
      anchor.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), heading.set(...direction));
      group.add(anchor);
      anchors[kind][name] = anchor;
    }
  }

  function seek(progress, { outline: showOutline = true } = {}) {
    const p = clamp(progress, 0, 1);
    const withdrawn = clamp((p - ARM_WITHDRAW_FROM) / (1 - ARM_WITHDRAW_FROM), 0, 1);
    layout.arms.forEach((arm, i) => {
      const reach_m = arm.reach_m * (1 - 0.8 * withdrawn);
      placeBar(arm.root, add(arm.root, scale(arm.inward, reach_m)), armRadius_m);
      armMesh.setMatrixAt(i, matrix.compose(at, turn, size));
      placePad(arm, reach_m);
      padMesh.setMatrixAt(i, matrix.compose(at, turn, size));
    });
    armMesh.instanceMatrix.needsUpdate = padMesh.instanceMatrix.needsUpdate = true;
    outline.visible = showOutline;
  }
  function dispose() {
    group.removeFromParent();
    for (const resource of owned) resource.dispose();
    owned.length = 0;
  }
  seek(0);
  return { group, anchors, rails: layout.rails, extents: layout.extents, clearance_m: layout.clearance_m,
           framing: view => yardFraming(layout, view), seek, dispose };
}
