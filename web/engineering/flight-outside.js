// High-g flight from outside: the ship at its true size and attitude (../fortress/fortress.json), the debris cloud at its true place.
import * as THREE from 'three';
import { cyl, mat, rod, v3 } from './ship-shapes.js';

const DOTS = 4200, STARS = 1400, CLOUD_DEPTH_M = 16e3, CLOUD_HEIGHT_M = 60e3, STAR_DISTANCE_M = 4e6;
const CAMERA_DISTANCE_M = 620, CAMERA_HEIGHT_M = 170, PAN_PER_S = 0.9;
const FULL_THRUST_G = 10, PLUME_LENGTH_M = 260, OUTER_BEAM_RADIUS_M = 0.8;
const UP = new THREE.Vector3(0, 1, 0);

const seeded = seed => () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

function dots(count, place, color, size) {
  const at = new Float32Array(3 * count);
  for (let i = 0; i < count; i++) at.set(place(i), 3 * i);
  const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(at, 3));
  const cloud = new THREE.Points(geometry, new THREE.PointsMaterial({ color, size, sizeAttenuation: false }));
  cloud.frustumCulled = false;
  return cloud;
}

function shipFrom(shape) {
  const ship = new THREE.Group(), hull = mat('#AEB9C6'), blade = mat('#5C6675'), tank = mat('#8FB1D6'), ring = mat('#D5DCE4');
  const [deck] = shape.farm_x, aft = shape.x_aft, span = shape.r_outer - shape.r_root;
  ship.add(cyl(shape.body_r, aft, deck, hull), cyl(shape.brow_r, ...shape.brow_x, hull, 0, 0, 48));
  for (const zone of shape.zones) for (const azimuth of shape.blades) {
    const a = azimuth * Math.PI / 180, r = shape.r_root + span / 2;
    const panel = new THREE.Mesh(new THREE.BoxGeometry(zone.x[1] - zone.x[0], span, 0.4), blade);
    panel.position.copy(v3((zone.x[0] + zone.x[1]) / 2, r * Math.cos(a), r * Math.sin(a)));
    panel.rotation.x = -a;
    ship.add(panel);
  }
  for (const azimuth of shape.beam_az_deg) {
    const a = azimuth * Math.PI / 180, y = shape.beam_r * Math.cos(a), z = shape.beam_r * Math.sin(a);
    ship.add(rod([aft, y, z], [shape.brow_x[0], y, z], OUTER_BEAM_RADIUS_M, hull));
  }
  for (const x of shape.ring_x) {
    const torus = new THREE.Mesh(new THREE.TorusGeometry(shape.ring_r, 2, 10, 64), ring);
    torus.rotation.y = Math.PI / 2;
    torus.position.copy(v3(x, 0, 0));
    ship.add(torus);
  }
  for (const vessel of shape.vessels) {
    const a = vessel.az * Math.PI / 180;
    ship.add(cyl(vessel.a, ...vessel.x, tank, vessel.R * Math.cos(a), vessel.R * Math.sin(a), 18));
  }
  const plumes = new THREE.Group();
  for (let k = 0; k < 4; k++) {
    const a = Math.PI * (k / 2 + 0.25), y = 6 * Math.cos(a), z = 6 * Math.sin(a);
    ship.add(cyl(3.2, aft - 12, aft, mat('#C9A27A'), y, z));
    const plume = new THREE.Mesh(new THREE.ConeGeometry(9, 1, 20, 1, true).translate(0, -0.5, 0).rotateZ(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ color: '#BFD8FF', transparent: true, opacity: 0.45, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
    plume.position.copy(v3(aft - 12, y, z));
    plumes.add(plume);
  }
  ship.add(plumes);
  return { ship, plumes };
}

export function buildOutside(shape) {
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(42, 1, 1, 1e7), random = seeded(20261225);
  scene.background = new THREE.Color('#04070C');
  scene.add(new THREE.HemisphereLight('#9FB6D4', '#10151C', 0.9));
  const sun = new THREE.DirectionalLight('#FFF3E0', 3.2);
  sun.position.set(-0.6, 0.8, 1);
  scene.add(sun);
  const onSky = () => {
    const height = 2 * random() - 1, turn = 2 * Math.PI * random(), r = Math.sqrt(1 - height * height);
    return [r * Math.cos(turn), height, r * Math.sin(turn)].map(v => STAR_DISTANCE_M * v);
  };
  scene.add(dots(STARS, onSky, '#8FA3BA', 1.2));
  const cloud = dots(DOTS, () => [CLOUD_DEPTH_M * (random() - 0.5), CLOUD_HEIGHT_M * (random() - 0.5) * random(), 2 * random() - 1], '#FF6B5E', 2.2);
  scene.add(cloud);
  const { ship, plumes } = shipFrom(shape);
  scene.add(ship);
  const toCloud = new THREE.Vector3(1, 0, 0), wanted = new THREE.Vector3();

  function update(flight, scenario, seconds) {
    const state = flight?.sh, halfWidth = flight ? flight.half : scenario.cloud_half_width_m;
    const ahead = scenario.v_approach_m_s * (scenario.cross_s - (state?.t ?? 0)) - (state?.x ?? 0), aside = state?.y ?? 0;
    ship.rotation.y = -(state?.th ?? 0);
    cloud.position.set(ahead, 0, -aside);
    cloud.scale.set(1, 1, halfWidth);
    const thrust = (state?.g ?? 0) / FULL_THRUST_G;
    plumes.visible = thrust > 0.001;
    for (const plume of plumes.children) plume.scale.set(PLUME_LENGTH_M * Math.sqrt(thrust) + 1, 0.6 + thrust, 0.6 + thrust);
    wanted.set(ahead, 0, Math.min(halfWidth, Math.max(-halfWidth, aside)) - aside).normalize();
    toCloud.lerp(wanted, Math.min(1, PAN_PER_S * seconds)).setY(0);
    if (toCloud.lengthSq() < 0.01) toCloud.crossVectors(wanted, UP);
    toCloud.normalize();
    camera.position.copy(toCloud).multiplyScalar(-CAMERA_DISTANCE_M).addScaledVector(UP, CAMERA_HEIGHT_M);
    camera.lookAt(0, 0, 0);
  }
  return { scene, camera, update };
}
