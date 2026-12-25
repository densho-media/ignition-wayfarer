// Size comparison: a wide-body airliner and a person beside the ship, at the same scale and in the same scene, with a measuring line under each.
// Both are illustrative stand-ins of familiar sizes; nothing here is part of the ship or its records.
// `body` is the ship's body length from wos.json, centred on the model's origin; the engine cluster reaches past its aft end. Runtime axes: metres, bow +X, up +Y.
import * as THREE from 'three';
import { createCaptions } from './captions.js';

const AIRLINER = { length_m: 71, span_m: 64, fuselage_radius_m: 3 };
const PERSON = { height_m: 1.75 };
const GAP_M = 14, TOWARDS_BOW_M = 32;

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
    const engine = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 1.4, 6, 24), paint);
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
  plane.add(plate([[nose - 55, 2.4], [nose - 66, 13], [nose - 70, 13], [nose - 67.5, 1.4]], 0.5, paint));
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

export function createScale({ scene, shipBox, body, holder }) {
  const group = new THREE.Group();
  group.name = 'size_comparison';
  const centre = shipBox.getCenter(new THREE.Vector3()).add(new THREE.Vector3(TOWARDS_BOW_M, 0, 0));
  const airliner = buildAirliner(), person = buildPerson();
  const ground = shipBox.min.y - GAP_M - 13;
  airliner.position.set(centre.x, ground, centre.z);
  const noseX = centre.x + AIRLINER.length_m / 2;
  const feet = ground - AIRLINER.fuselage_radius_m - 2.2;
  person.position.set(noseX + 3, feet, centre.z);
  group.add(airliner, person);
  const shipRuleY = shipBox.min.y - 5, planeRuleY = feet - 1.5;
  if (body) group.add(rule(new THREE.Vector3(-body.value / 2, shipRuleY, centre.z), new THREE.Vector3(body.value / 2, shipRuleY, centre.z)));
  group.add(rule(new THREE.Vector3(noseX - AIRLINER.length_m, planeRuleY, centre.z), new THREE.Vector3(noseX, planeRuleY, centre.z)),
            rule(new THREE.Vector3(noseX + 3.6, feet, centre.z), new THREE.Vector3(noseX + 3.6, feet + PERSON.height_m, centre.z)));
  scene.add(group);

  const captions = createCaptions(holder, [
    { text: body ? `Wayfarer's body · ${metres(body.value)}` : 'Wayfarer', at: new THREE.Vector3(shipBox.min.x + 0.25 * (shipBox.max.x - shipBox.min.x), shipRuleY, centre.z), below: true },
    { text: `Airliner · ${metres(AIRLINER.length_m)}`, at: new THREE.Vector3(centre.x, planeRuleY, centre.z), below: true },
    { text: `Person · ${metres(PERSON.height_m)}`, at: new THREE.Vector3(noseX + 3.6, feet + PERSON.height_m / 2, centre.z), below: false },
  ]);

  const boxes = {
    ship: shipBox.clone().union(new THREE.Box3().setFromObject(airliner)),
    airliner: new THREE.Box3().setFromObject(airliner).union(new THREE.Box3().setFromObject(person)),
    person: new THREE.Box3(new THREE.Vector3(noseX - 6, feet - 1, centre.z - 1), new THREE.Vector3(noseX + 6, feet + 6.5, centre.z + 1)),
  };
  boxes.ship.expandByPoint(new THREE.Vector3(centre.x, planeRuleY - 8, centre.z));
  boxes.airliner.expandByPoint(new THREE.Vector3(centre.x, planeRuleY - 3, centre.z));

  function show(on) {
    group.visible = on;
    captions.show(on);
  }
  return { boxes, show, captions };
}
