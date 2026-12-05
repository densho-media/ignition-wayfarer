// The acceleration couch and its room, shared by The Burn (burn.js) and First Ignition (first-ignition.js). Couch frame: x across, y out of
// the back toward the bow when lying, z from the head to the feet; the eye at (0, 0.30, -0.50). Parts come from lab/studies/acceleration-couch
// (couch.json, published in human_g.json "couch"), the same list the Blender variant draws.

// couch.json parts: box (full size), cyl (radius, length, radius; axis y), sph (radii); rotations XYZ in degrees. M maps a material role to a
// three.js material; a role mapped to null is skipped (the screen is the live instrument panel, drawn by the page).
export function couchParts(THREE, parts, M) {
  const g = new THREE.Group(), geo = { box: new THREE.BoxGeometry(1, 1, 1), cyl: new THREE.CylinderGeometry(1, 1, 1, 20), sph: new THREE.SphereGeometry(1, 20, 14) };
  for (const p of parts) {
    if (!M[p.mat]) continue;
    const o = new THREE.Mesh(geo[p.kind], M[p.mat]); o.position.fromArray(p.pos); o.scale.fromArray(p.size);
    o.rotation.set(...p.rot_deg.map(d => d * Math.PI / 180), 'XYZ'); o.name = p.name; g.add(o);
  }
  return g;
}

// The berth-sector panorama (couch_pano.webp, couch_view.py) looks at the bow with the head end up; in the couch frame the bow is +y and the
// head -z, so the background turns the panorama's (bow, head, right) = (+x, +y, +z) onto (+y, -z, -x). Raised (upright), the room turns -90
// degrees about x with the couch.
export function panoTurn(THREE, scene, upright) {
  const m = new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, -1), new THREE.Vector3(-1, 0, 0));
  if (upright) m.premultiply(new THREE.Matrix4().makeRotationX(-Math.PI / 2));
  // three samples the background with makeRotationFromEuler(-rotation): give it the Euler of the inverse, negated
  const e = new THREE.Euler().setFromRotationMatrix(m.invert()); scene.backgroundRotation.set(-e.x, -e.y, -e.z);
}
