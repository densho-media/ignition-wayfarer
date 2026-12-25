import * as THREE from 'three';

// Points arrive in the Blender frame (+X bow, +Z dorsal) and leave in the three.js frame.
export const v3 = (x, y, z) => new THREE.Vector3(x, z, -y);
export function cyl(r, x0, x1, mat, y = 0, z = 0, seg = 24) {
  const g = new THREE.CylinderGeometry(r, r, x1 - x0, seg, 1, false); g.rotateZ(Math.PI / 2);
  const m = new THREE.Mesh(g, mat); m.position.copy(v3((x0 + x1) / 2, y, z)); return m;
}
export function rod(a, b, r, mat) {
  const A = v3(...a), B = v3(...b), d = B.clone().sub(A), L = d.length();
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, L, 6), mat);
  m.position.copy(A).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return m;
}
export const mat = (c, o = 1) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.65, metalness: 0.15, transparent: o < 1, opacity: o });
