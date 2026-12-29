// The acceleration couch and its room, shared by The Burn (burn.js) and First Ignition (first-ignition.js). Couch frame: x across, y out of
// the back toward the bow when lying, z from the head to the feet; the eye at (0, 0.30, -0.50). Parts come from lab/studies/acceleration-couch
// (couch.json, published in human_g.json "couch"), the same list the Blender variant draws.

// Parts: box (full size), cyl (radius, length, radius; axis y), sph (radii); either the production couch's three unit axes (human_g.json
// couch.parts from src/wayfarer/acceleration_couch.py, BURN pose) or the study's rotations XYZ in degrees. M maps a material role to a
// three.js material; a role mapped to null is skipped (the screen is the live instrument panel, drawn by the page).
export function couchParts(THREE, parts, M) {
  const g = new THREE.Group(), geo = { box: new THREE.BoxGeometry(1, 1, 1), cyl: new THREE.CylinderGeometry(1, 1, 1, 20), sph: new THREE.SphereGeometry(1, 20, 14) };
  for (const p of parts) {
    if (!M[p.mat]) continue;
    const o = new THREE.Mesh(geo[p.kind], M[p.mat]); o.position.fromArray(p.pos); o.scale.fromArray(p.size);
    if (p.axes) o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(...p.axes.map(a => new THREE.Vector3(...a))));   // production parts
    else o.rotation.set(...p.rot_deg.map(d => d * Math.PI / 180), 'XYZ');
    o.name = p.name; g.add(o);
  }
  return g;
}

// The berth-sector panorama (couch_pano.webp, couch_view.py) looks at the bow with the head end up; in the couch frame the bow is +y and the
// head -z, so the background turns the panorama's (bow, head, right) = (+x, +y, +z) onto (+y, -z, -x). Raised (upright), the room turns -90
// degrees about x with the couch.
export function panoTurn(THREE, scene, upright, trim = 0) {
  const m = new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, -1), new THREE.Vector3(-1, 0, 0));
  if (upright) m.premultiply(new THREE.Matrix4().makeRotationX(-Math.PI / 2));
  if (trim) m.premultiply(new THREE.Matrix4().makeRotationX(trim));     // the room turned against the couch's trim (trimRoom)
  // three samples the background with makeRotationFromEuler(-rotation): give it the Euler of the inverse, negated
  const e = new THREE.Euler().setFromRotationMatrix(m.invert()); scene.backgroundRotation.set(-e.x, -e.y, -e.z);
}

// Where the stations look from, in the couch frame: the production couch's eye (human_g.json couch.eye) or the study's. The look point runs
// at the display arch, with the knees below it; up is toward the head.
export function couchEye(THREE, C) {
  const eye = new THREE.Vector3(...(C && C.eye ? C.eye : [0, 0.3, -0.5]));
  // production: the gaze 40 degrees up from the back plane, just below the display arch (about 48 degrees up, 0.28 m away), the knees below
  const look = C && C.joints ? eye.clone().add(new THREE.Vector3(0, 0.84, 1.0)) : new THREE.Vector3(0, 0.72, 0.66);
  return { eye, look, up: new THREE.Vector3(0, 0.25, -1) };
}

// The display arch: a group at the production arch panel's centre (its plane meshes face +z), turned to face the eye, or the study's
// placement. The production model draws the arch panel tilted 67 degrees off the line of sight (arch_burn_deg); the page's live display turns
// on its clip to face the occupant, a presentation choice that changes no couch geometry.
export function archGroup(THREE, C, eye) {
  const g = new THREE.Group();
  if (C && C.arch) {
    const p = new THREE.Vector3(...C.arch.pos), n = eye.clone().sub(p).normalize();
    g.position.copy(p).addScaledVector(n, 0.03); g.up.set(0, 0.25, -1); g.lookAt(eye);
  } else { g.position.set(0, 0.74, 0.3); g.up.set(0, 0.25, -1); g.lookAt(0, 0.3, -0.5); }
  return g;
}

// The emergency trim (study FX-C1: 6 degrees head-down for a 10 g emergency) turns the couch on its trunnions, the head toward the engine (-y);
// the stations show it by turning the room the other way, bow toward the feet. Returns the room's rotation about x in radians for a
// head-down trim in degrees.
export const trimRoom = deg => deg * Math.PI / 180;

// The station's vertical field of view: 82 degrees, widened on narrow screens until the 0.70 m display arch (about 107 degrees across from the
// eye) fits across, at most 120.
export const stationFov = aspect => Math.min(120, Math.max(82, 2 * Math.atan(Math.tan(56 * Math.PI / 180) / aspect) * 180 / Math.PI));

// The person on the couch: the walk's crew figure in the couch's burn pose (src/wayfarer/export/couch_crew.py, built with the site), so the
// pages wear the same suit as the walk. add() puts one into a group; `self` leaves out the head the camera looks from and gives the chest
// (breathe, 0..1) and the hands to move. The scene is complete without the figure while it loads.
const CLOTH_UNDER_LAMPS = 0.22;     // matt cloth, and a share of the stations' lamps, which are set for dark metal, so the suit keeps its colours
export function crewFigure(THREE, url = '../crew_couch.glb') {
  const waiting = []; let model = null;
  const place = ({ group, self, onReady }) => {
    const figure = model.clone(true), at = name => figure.getObjectByName(name);
    at('Crew_Head').visible = !self; group.add(figure);
    if (onReady) onReady({ breathe: v => { at('Crew_Body').morphTargetInfluences[0] = v; }, hands: [at('Crew_Hand_R'), at('Crew_Hand_L')] });
  };
  import('three/addons/loaders/GLTFLoader.js').then(({ GLTFLoader }) => new GLTFLoader().loadAsync(url)).then(gltf => {
    model = gltf.scene;
    model.traverse(o => { if (o.isMesh) o.material = new THREE.MeshLambertMaterial({ map: o.material.map, color: new THREE.Color().setScalar(CLOTH_UNDER_LAMPS) }); });
    waiting.splice(0).forEach(place);
  }).catch(e => console.warn('crew figure not loaded', e));
  return { add(group, self = false, onReady = null) { const p = { group, self, onReady }; model ? place(p) : waiting.push(p); } };
}

/** What the couch display says in the steps of a page: how heavy you are and whether you can still do your job. */
export function drawWeightScreen(canvas, { g, status, good, time = '' }) {
  const c = canvas.getContext('2d'), w = canvas.width, h = canvas.height, text = (words, size, y, color) => {
    c.font = `600 ${size * h}px system-ui, sans-serif`;
    c.fillStyle = color; c.fillText(words, 0.07 * h, y * h, w - 0.14 * h);
  };
  c.fillStyle = '#05080D'; c.fillRect(0, 0, w, h); c.textBaseline = 'alphabetic';
  text('You weigh', 0.09, 0.16, '#9AA7B6');
  text(`${g < 0.05 || g > 2 ? Math.round(g) : g.toFixed(1)} ×`, 0.38, 0.54, g > 1.5 ? '#FFB14A' : '#DCE8F5');
  text('as much as on Earth', 0.09, 0.69, '#9AA7B6');
  text(status, 0.1, 0.9, good ? '#7FD39B' : '#FF6B5B');
  if (time) { c.textAlign = 'right'; c.font = `600 ${0.1 * h}px system-ui, sans-serif`; c.fillStyle = '#DCE8F5'; c.fillText(time, w - 0.07 * h, 0.16 * h); c.textAlign = 'left'; }
}
