// Size comparison: airliners nose to tail right under the ship, as long together as its body, and a person at the nose of the first one, all at
// the same scale and in the same scene, with a measuring line under each. Every step looks along the ship, so the ship stays behind its subject.
// Both are illustrative stand-ins of familiar sizes; nothing here is part of the ship or its records.
// `body` is the ship's body length from wos.json, centred on the model's origin; the engine cluster reaches past its aft end. Runtime axes: metres, bow +X, up +Y.
import * as THREE from 'three';
import { createCaptions } from './captions.js';

const AIRLINER = { length_m: 71, span_m: 64, fuselage_radius_m: 3, people: 350 };
const PERSON = { height_m: 1.75 };
const GAP_M = 10, TAIL_ABOVE_AXIS_M = 13;

const metres = v => `${v < 10 ? v.toFixed(2).replace(/0$/, '') : Math.round(v)} m`;

function plate(points, thickness, material) {
  const shape = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));
  const geometry = new THREE.ExtrudeGeometry(shape, { depth: thickness, bevelEnabled: false });
  geometry.translate(0, 0, -thickness / 2);
  return new THREE.Mesh(geometry, material);
}

function buildAirliner() {
  const { length_m: length, span_m: span, fuselage_radius_m: radius } = AIRLINER;
  const paint = new THREE.MeshStandardMaterial({ color: 0xdfe6ee, roughness: 0.45, metalness: 0.1, side: THREE.DoubleSide });
  const glass = new THREE.MeshStandardMaterial({ color: 0x16202c, roughness: 0.3, metalness: 0.2 });
  const livery = new THREE.MeshStandardMaterial({ color: 0x2b5c8a, roughness: 0.45, metalness: 0.1, side: THREE.DoubleSide });
  const plane = new THREE.Group();
  const noseLength = 7;
  const roundNose = Array.from({ length: 25 }, (_, i) => 1 - Math.cos(i / 24 * Math.PI / 2)).map(t => [Math.sqrt(1 - (1 - t) ** 2), noseLength * t]);
  const profile = [...roundNose, [1, 48], [0.95, 52], [0.82, 57], [0.62, 62], [0.4, 66.5], [0.12, length]];
  const body = new THREE.Mesh(new THREE.LatheGeometry(profile.map(([r, x]) => new THREE.Vector2(r * radius, x)), 48), paint);
  body.rotation.z = Math.PI / 2;
  body.position.x = length / 2;
  plane.add(body);
  const half = span / 2, nose = length / 2;
  for (const side of [1, -1]) {
    const wing = plate([[nose - 22, side * 2], [nose - 41, side * half], [nose - 44, side * half], [nose - 37, side * 10], [nose - 36, side * 2]], 0.7, paint);
    wing.rotation.x = Math.PI / 2 - side * 0.09;
    wing.position.y = -1.6;
    plane.add(wing);
    const tail = plate([[nose - 60, side * 0.5], [nose - 67, side * 10], [nose - 69.5, side * 10], [nose - 67, side * 0.5]], 0.4, paint);
    tail.rotation.x = Math.PI / 2;
    tail.position.y = 1;
    plane.add(tail);
    const engine = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 1.4, 6, 24), livery);
    engine.rotation.z = -Math.PI / 2;
    engine.position.set(nose - 26, -3.3, side * 10);
    plane.add(engine);
    const intake = new THREE.Mesh(new THREE.CircleGeometry(1.5, 24), glass);
    intake.rotation.y = Math.PI / 2;
    intake.position.set(nose - 22.98, -3.3, side * 10);
    plane.add(intake);
    const windows = new THREE.Mesh(new THREE.BoxGeometry(43, 0.42, 0.06), glass);
    windows.position.set(nose - 28, 0.7, side * 2.94);
    plane.add(windows);
  }
  plane.add(plate([[nose - 55, 2.4], [nose - 66, 13], [nose - 70, 13], [nose - 67.5, 1.4]], 0.5, livery));
  const cockpit = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.6, 2.9), glass);
  cockpit.position.set(nose - 2.9, 1.5, 0);
  cockpit.rotation.z = -0.5;
  plane.add(cockpit);
  return plane;
}

export function buildPerson() {
  const suit = new THREE.MeshStandardMaterial({ color: 0xffa45c, roughness: 0.7 });
  const skin = new THREE.MeshStandardMaterial({ color: 0xb9866a, roughness: 0.8 });
  const person = new THREE.Group();
  const limb = (radius, length, x, y, z, tilt = 0) => {
    const mesh = new THREE.Mesh(new THREE.CapsuleGeometry(radius, length, 6, 12), suit);
    mesh.position.set(x, y, z);
    mesh.rotation.z = tilt;
    person.add(mesh);
  };
  for (const side of [1, -1]) {
    limb(0.075, 0.68, side * 0.1, 0.42, 0);
    limb(0.05, 0.5, side * 0.25, 1.13, 0, side * 0.12);
  }
  limb(0.15, 0.32, 0, 1.15, 0);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.115, 20, 16), skin);
  head.scale.set(0.9, 1.15, 1);
  head.position.y = PERSON.height_m - 0.13;
  person.add(head);
  return person;
}

function rule(from, to) {
  const across = new THREE.Vector3(0, 1, 0);
  if (Math.abs(to.y - from.y) > Math.abs(to.x - from.x)) across.set(1, 0, 0);
  const tick = Math.max(0.06, 0.02 * from.distanceTo(to));
  const points = [from, to];
  for (const end of [from, to]) points.push(end.clone().addScaledVector(across, tick), end.clone().addScaledVector(across, -tick));
  return new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineBasicMaterial({ color: 0x74d7e8, toneMapped: false }));
}

export function createScale({ scene, shipBox, body, crew, holder }) {
  const group = new THREE.Group();
  group.name = 'size_comparison';
  const middleZ = shipBox.getCenter(new THREE.Vector3()).z;
  const bodyLength = body?.value ?? shipBox.max.x - shipBox.min.x, noseX = body ? bodyLength / 2 : shipBox.max.x;
  const planesInARow = Math.floor(bodyLength / AIRLINER.length_m);
  const axisY = shipBox.min.y - GAP_M - TAIL_ABOVE_AXIS_M, feet = axisY - AIRLINER.fuselage_radius_m - 2.2;
  const first = buildAirliner(), person = buildPerson(), row = [first];
  for (let k = 1; k < planesInARow; k++) row.push(first.clone());
  row.forEach((plane, k) => plane.position.set(noseX - (k + 0.5) * AIRLINER.length_m, axisY, middleZ));
  const personAt = new THREE.Vector3(noseX + 3, feet, middleZ + 2);
  person.position.copy(personAt);
  person.rotation.y = Math.PI / 3;
  const rulerAt = personAt.clone().add(new THREE.Vector3(0.2, 0, -0.6));
  const planeRuleY = feet - 1.5;
  const level = fromX => rule(new THREE.Vector3(fromX, planeRuleY, middleZ), new THREE.Vector3(noseX, planeRuleY, middleZ));
  const below = length => ({ at: new THREE.Vector3(noseX - length / 2, planeRuleY, middleZ), below: true });
  const measures = {
    ship: { line: level(noseX - bodyLength), text: body ? `Ship's body, without front layers and engine nozzles · ${metres(bodyLength)}` : 'The ship', ...below(bodyLength) },
    airliner: { line: level(noseX - AIRLINER.length_m), text: `Airliner · ${metres(AIRLINER.length_m)}`, ...below(AIRLINER.length_m) },
    person: { line: rule(rulerAt, rulerAt.clone().setY(feet + PERSON.height_m)), text: `Person · ${metres(PERSON.height_m)}`,
              at: rulerAt.clone().setY(feet + PERSON.height_m / 2), below: false },
  };
  const captions = Object.fromEntries(Object.entries(measures).map(([step, words]) => [step, createCaptions(holder, [words])]));
  group.add(...row, person, ...Object.values(measures).map(({ line }) => line));
  scene.add(group);

  const around = (from, to) => new THREE.Box3(new THREE.Vector3(...from), new THREE.Vector3(...to));
  const wing = AIRLINER.span_m / 2;
  const shots = {
    ship: { box: shipBox.clone().expandByPoint(new THREE.Vector3(noseX, planeRuleY - 12, middleZ)), direction: new THREE.Vector3(0.12, 0.06, 1).normalize() },
    airliner: { box: around([noseX - AIRLINER.length_m, planeRuleY, middleZ - wing], [noseX + 9, axisY + 30, middleZ + wing]), direction: new THREE.Vector3(0.85, -0.1, 0.62).normalize() },
    person: { box: around([personAt.x - 2.5, feet - 0.3, personAt.z - 2.5], [personAt.x + 2.5, feet + 7, personAt.z + 2.5]), direction: new THREE.Vector3(0.93, -0.3, 0.3).normalize() },
  };
  const inWords = ['no', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight'];
  const notes = {
    ship: `${inWords[planesInARow] ?? planesInARow} airliners, nose to tail, are as long as the ship's body.`,
    airliner: `A plane like this carries about ${AIRLINER.people} people.${crew?.known ? ` The ship above it is made for ${crew.value}.` : ''}`,
    person: `A person at its nose. The ship's body is as long as ${Math.round(bodyLength / PERSON.height_m / 10) * 10} people lying in a row.`,
  };

  let shown = null;
  function show(step) {
    shown = step;
    group.visible = !!step;
    for (const [name, { line }] of Object.entries(measures)) { line.visible = name === step; captions[name].show(name === step); }
  }
  return { shots, notes, show, captions: { place: (...view) => captions[shown]?.place(...view) } };
}
