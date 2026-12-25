// Which fixture is which (#246): the followed component is one exported mesh of many small fixtures. Their numbers and places come with
// the page's data (sequence.json `trace.fixtures`, from src/wayfarer/forward_shield.py), the same numbers the spacewalk uses. A piece of the
// loaded model gets a number only when it stands at that number's place; without such a match it stays unnamed.

const FIXTURE_REACH_M = 0.6, SAME_PLACE_M = 0.2;

export function separateFixtures(THREE, meshes) {
  const found = [], v = new THREE.Vector3(), n = new THREE.Vector3(), normalMatrix = new THREE.Matrix3();
  for (const mesh of meshes) {
    const { position, normal } = mesh.geometry.attributes, owner = new Int32Array(position.count), index = mesh.geometry.index;
    normalMatrix.getNormalMatrix(mesh.matrixWorld);
    const first = found.length;
    for (let i = 0; i < position.count; i++) {
      v.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld);
      let k = found.findIndex((f, at) => at >= first && f.seed.distanceTo(v) < FIXTURE_REACH_M);
      if (k < 0) { k = found.length; found.push({ seed: v.clone(), box: new THREE.Box3(), points: [], normals: [], renamed: new Map(), index: [] }); }
      const f = found[k];
      owner[i] = k;
      f.renamed.set(i, f.points.length / 3);
      f.points.push(v.x, v.y, v.z);
      n.fromBufferAttribute(normal, i).applyMatrix3(normalMatrix).normalize();
      f.normals.push(n.x, n.y, n.z);
      f.box.expandByPoint(v);
    }
    const count = index ? index.count : position.count;
    for (let i = 0; i < count; i++) { const vertex = index ? index.getX(i) : i, f = found[owner[vertex]]; f.index.push(f.renamed.get(vertex)); }
  }
  const centres = found.map(f => f.box.getCenter(new THREE.Vector3())), [sample] = found;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(sample.points, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(sample.normals, 3));
  geometry.setIndex(sample.index);
  geometry.translate(...centres[0].clone().negate().toArray());
  return { geometry, centres, boxes: found.map(f => f.box), size: sample.box.getSize(new THREE.Vector3()) };
}

const apart = (a, b) => Math.hypot(a.x - b[0], a.y - b[1], a.z - b[2]);

// { index, apart_m } of the piece standing where fixture `number` belongs, or null: a different count, an unknown number or an empty place
// means that this model and these numbers do not describe the same set.
export function pieceNumbered(number, centres, fixtures) {
  const place = fixtures?.at?.[number - fixtures.first];
  if (!place || centres.length !== fixtures.at.length) return null;
  const near = centres.map((centre, index) => ({ index, apart_m: apart(centre, place) })).filter(c => c.apart_m <= SAME_PLACE_M);
  return near.length === 1 ? near[0] : null;
}

// The yard's outcomes that end on the ship. A held or unscanned set never leaves the yard, so it has no history in service.
export const RELEASED = { pass: 'Passed its first scan', repair: 'Cracked, repaired, scanned again and passed' };
export const inServiceLink = (number, scenario) => `#fixture=${number}${RELEASED[scenario] ? `&yard=${scenario}` : ''}`;
export function readInServiceLink(hash) {
  const p = new URLSearchParams(hash.replace(/^#/, '')), number = p.get('fixture'), scenario = p.get('yard');
  if (number === null) return null;
  return { number: /^\d{1,3}$/.test(number) ? Number(number) : null, scenario: Object.hasOwn(RELEASED, scenario ?? '') ? scenario : null };
}
