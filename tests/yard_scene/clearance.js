// Where solids of the yard scene touch: every mesh (or instance) as its own oriented box, shrunk by a tolerance, against triangles of another set.
// A person is one mesh, whose box is mostly air between arms, tool and legs: the suit's own surface has to reach the other solid's box as well.
const PERSON = /^Worker_/;
export function createClearance(THREE) {
  const corners = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()], world = new THREE.Matrix4(), instance = new THREE.Matrix4();
  const localBox = mesh => { if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox(); return mesh.geometry.boundingBox; };
  function solids(root, nameOf = o => o.name) {
    const found = [];
    root.updateWorldMatrix(true, true);
    root.traverseVisible(mesh => {
      if (!mesh.isMesh || [].concat(mesh.material).some(m => m.transparent && m.opacity < 0.5)) return;
      let named = mesh;
      while (!nameOf(named) && named !== root && named.parent) named = named.parent;
      for (let i = 0; i < (mesh.isInstancedMesh ? mesh.count : 1); i++) {
        world.copy(mesh.matrixWorld);
        if (mesh.isInstancedMesh) { mesh.getMatrixAt(i, instance); world.multiply(instance); }
        if (Math.abs(world.determinant()) < 1e-12) continue;
        found.push({ mesh, name: nameOf(named) || '?', matrix: world.clone(), box: localBox(mesh).clone().applyMatrix4(world) });
      }
    });
    return found;
  }
  function touches(a, b, shrink) {
    const toA = a.matrix.clone().invert().multiply(b.matrix), box = localBox(a.mesh).clone(), scale = new THREE.Vector3().setFromMatrixScale(a.matrix);
    const size = box.getSize(new THREE.Vector3());
    box.expandByVector(new THREE.Vector3(...['x', 'y', 'z'].map(k => -Math.min(shrink / scale[k], size[k] * 0.49))));
    const { position } = b.mesh.geometry.attributes, { index } = b.mesh.geometry, count = index ? index.count : position.count, triangle = new THREE.Triangle();
    for (let i = 0; i < count; i += 3) {
      corners.forEach((v, k) => v.fromBufferAttribute(position, index ? index.getX(i + k) : i + k).applyMatrix4(toA));
      if (box.intersectsTriangle(triangle.set(...corners))) return true;
    }
    return false;
  }
  function contacts(movers, fixed, shrink = 0.03) {
    const found = new Map();
    for (const a of movers) for (const b of fixed) {
      if (!a.box.intersectsBox(b.box)) continue;
      const key = `${a.name} × ${b.name}`;
      if (!found.has(key) && touches(a, b, shrink) && (!PERSON.test(a.name) || touches(b, a, shrink))) found.set(key, a.box.getCenter(new THREE.Vector3()).toArray().map(v => +v.toFixed(1)));
    }
    return found;
  }
  return { solids, contacts };
}
