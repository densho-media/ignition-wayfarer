// The ship's parts in few draw submissions. Every part keeps its own mesh, material, visibility and pick; parts that look the same are
// submitted together from one buffer that holds them in place, and a part outside the view is left out of its submission.
// Relies on BatchedMesh of three.js 0.170.0 (pinned in tools/web_export.py): the multi-draw and texture fields set below. Its per-part
// matrix lookup is replaced by the identity, because the vertices are already placed; no other BatchedMesh may join this page.
import * as THREE from 'three';

THREE.ShaderChunk.batching_vertex = '#ifdef USE_BATCHING\n  mat4 batchingMatrix = mat4(1.0);\n#endif';

const SMALLEST_BATCH = 2;
const NORMAL_SCALE = 32767;

const releaseArray = function () { this.array = new this.array.constructor(0); };

function squareTexture(texels, ArrayType, channels, format, type) {
  const side = Math.max(1, Math.ceil(Math.sqrt(texels)));
  return new THREE.DataTexture(new ArrayType(side * side * channels), side, side, format, type);
}
const indirectTexture = count => squareTexture(count, Uint32Array, 1, THREE.RedIntegerFormat, THREE.UnsignedIntType);

const TEXTURES = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap', 'aoMap', 'alphaMap', 'bumpMap', 'displacementMap', 'lightMap'];
function canPool(mesh) {
  const { index, attributes, groups, morphAttributes, drawRange } = mesh.geometry;
  return !!index && !!attributes.normal && !attributes.color && !groups.length && !Object.keys(morphAttributes).length
    && drawRange.count === Infinity && mesh.material.isMeshStandardMaterial && !TEXTURES.some(t => mesh.material[t]);
}

// Every part's vertices in the ship's frame; a mirrored placement keeps its outside by reversing its winding.
function placeParts(meshes) {
  const vertices = meshes.reduce((n, m) => n + m.geometry.attributes.position.count, 0);
  const indices = meshes.reduce((n, m) => n + m.geometry.index.count, 0);
  const position = new THREE.BufferAttribute(new Float32Array(vertices * 3), 3);
  const normal = new THREE.BufferAttribute(new Int16Array(vertices * 4), 4, true);       // a fourth component keeps the stride aligned
  const index = new THREE.BufferAttribute(new Uint32Array(indices), 1);
  const starts = new Int32Array(meshes.length), counts = new Int32Array(meshes.length), spheres = new Float64Array(meshes.length * 4);
  const v = new THREE.Vector3(), sphere = new THREE.Sphere(), normalMatrix = new THREE.Matrix3();
  let vertexBase = 0, indexBase = 0;
  meshes.forEach((mesh, id) => {
    const { position: p, normal: n } = mesh.geometry.attributes, source = mesh.geometry.index.array;
    normalMatrix.getNormalMatrix(mesh.matrixWorld);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld).toArray(position.array, (vertexBase + i) * 3);
      v.fromBufferAttribute(n, i).applyNormalMatrix(normalMatrix).multiplyScalar(NORMAL_SCALE).round().toArray(normal.array, (vertexBase + i) * 4);
    }
    const second = mesh.matrixWorld.determinant() < 0 ? 2 : 1;
    starts[id] = indexBase * Uint32Array.BYTES_PER_ELEMENT;
    counts[id] = source.length;
    for (let i = 0; i < source.length; i += 3) {
      index.array[indexBase++] = source[i] + vertexBase;
      index.array[indexBase++] = source[i + second] + vertexBase;
      index.array[indexBase++] = source[i + 3 - second] + vertexBase;
    }
    vertexBase += p.count;
    if (!mesh.geometry.boundingSphere) mesh.geometry.computeBoundingSphere();
    sphere.copy(mesh.geometry.boundingSphere).applyMatrix4(mesh.matrixWorld);
    sphere.center.toArray(spheres, id * 4);
    spheres[id * 4 + 3] = sphere.radius;
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', position);
  geometry.setAttribute('normal', normal);
  geometry.setIndex(index);
  for (const attribute of [position, normal, index]) attribute.onUpload(releaseArray);
  return { geometry, starts, counts, spheres };
}

const clipFromWorld = new THREE.Matrix4();
const frustum = new THREE.Frustum();

class PartsBatch extends THREE.BatchedMesh {
  constructor(parts, material, { renderOrder, nearestFirst, color }) {
    super(1, 0, 0, material);
    Object.assign(this, { parts, renderOrder, nearestFirst, geometry: parts.geometry, ids: [], frustumCulled: false, matrixAutoUpdate: false,
                          boundingSphere: new THREE.Sphere(), drawnFrom: new THREE.Matrix4(), stale: true, name: 'parts_batch' });
    if (color) this._colorsTexture = parts.colors;
  }

  raycast() {}

  assign(ids) {
    this.visible = ids.length > 0;
    if (ids.length === this.ids.length && ids.every((id, i) => id === this.ids[i])) return;
    this.ids = ids;
    this.stale = true;
    if (ids.length <= this._multiDrawStarts.length) return;
    this._multiDrawStarts = new Int32Array(ids.length);
    this._multiDrawCounts = new Int32Array(ids.length);
    this._indirectTexture.dispose();
    this._indirectTexture = indirectTexture(ids.length);
  }

  onBeforeRender(renderer, scene, camera) {
    clipFromWorld.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    if (!this.stale && clipFromWorld.equals(this.drawnFrom)) return;
    this.drawnFrom.copy(clipFromWorld);
    this.stale = false;
    const { starts, counts } = this.parts, order = this.inView();
    if (this.nearestFirst) this.sortByDepth(order, camera);
    this._multiDrawCount = order.length;
    for (let n = 0; n < order.length; n++) {
      this._multiDrawStarts[n] = starts[order[n]];
      this._multiDrawCounts[n] = counts[order[n]];
    }
    if (!this._colorsTexture) return;
    this._indirectTexture.image.data.set(order);
    this._indirectTexture.needsUpdate = true;
  }

  inView() {
    const { planes } = frustum.setFromProjectionMatrix(clipFromWorld), { spheres } = this.parts, seen = [];
    for (const id of this.ids) {
      const x = spheres[id * 4], y = spheres[id * 4 + 1], z = spheres[id * 4 + 2], r = spheres[id * 4 + 3];
      let inside = true;
      for (let k = 0; k < 6 && inside; k++) {
        const { normal, constant } = planes[k];
        inside = normal.x * x + normal.y * y + normal.z * z + constant >= -r;
      }
      if (inside) seen.push(id);
    }
    return seen;
  }

  sortByDepth(order, camera) {
    const v = camera.matrixWorldInverse.elements, { depth, spheres } = this.parts;
    for (const id of order) depth[id] = -(v[2] * spheres[id * 4] + v[6] * spheres[id * 4 + 1] + v[10] * spheres[id * 4 + 2]);
    order.sort((a, b) => depth[a] - depth[b] || a - b);
  }

  release() {
    this.removeFromParent();
    this._indirectTexture.dispose();
    this._matricesTexture.dispose();
  }
}

// Materials that differ in name only share one submission.
const LOOK = ['roughness', 'metalness', 'emissiveIntensity', 'envMapIntensity', 'opacity', 'alphaTest', 'side', 'flatShading', 'wireframe',
              'depthTest', 'depthWrite', 'polygonOffset', 'polygonOffsetFactor', 'polygonOffsetUnits', 'toneMapped'];
const lookKey = m => [m.color.toArray(), m.emissive.toArray(), ...LOOK.map(k => m[k]), m.customProgramCacheKey(), m.userData.skin,
                      ...(m.clippingPlanes || []).map(p => [...p.normal.toArray(), p.constant])].join('|');

// assign(lookOf) follows every change of a part's material or visibility; lookOf(mesh) names what the part is drawn with:
// { material, renderOrder, nearestFirst, color }, or null to draw it on its own. It returns the meshes the batches now draw; those stay
// in the scene for picking, so the caller leaves them out of its render. moves(mesh) keeps out a part with its own motion.
export function createBatches({ scene, meshes, moves }) {
  const pooled = meshes.filter(m => !moves(m) && canPool(m)).sort((a, b) => a.id - b.id);   // equal depths draw in the order three.js gives them
  const colors = squareTexture(pooled.length, Float32Array, 4, THREE.RGBAFormat, THREE.FloatType);
  colors.colorSpace = THREE.ColorManagement.workingColorSpace;
  const parts = { ...placeParts(pooled), colors, depth: new Float64Array(pooled.length) };
  const batches = new Map(), representative = new Map(), known = new Map();
  const sharedMaterial = material => {
    if (!material.isMeshStandardMaterial) return material;
    if (!known.has(material)) {
      const key = lookKey(material);
      if (!representative.has(key)) representative.set(key, material);
      known.set(material, representative.get(key));
    }
    return known.get(material);
  };

  function assign(lookOf) {
    const members = new Map(), together = new Set();
    pooled.forEach((mesh, id) => {
      const look = mesh.visible ? lookOf(mesh) : null;
      if (!look) return;
      const material = sharedMaterial(look.material);
      if (!members.has(material)) members.set(material, { look, ids: [] });
      members.get(material).ids.push(id);
      if (look.color) { look.color.toArray(colors.image.data, id * 4); colors.needsUpdate = true; }
    });
    for (const [material, { look, ids }] of members) {
      if (ids.length < SMALLEST_BATCH) { members.delete(material); continue; }
      if (!batches.has(material)) {
        batches.set(material, new PartsBatch(parts, material, look));
        scene.add(batches.get(material));
      }
      batches.get(material).assign(ids);
      for (const id of ids) together.add(pooled[id]);
    }
    for (const [material, batch] of batches) if (!members.has(material)) batch.assign([]);
    return together;
  }

  function dispose() {
    for (const batch of batches.values()) batch.release();
    batches.clear();
    parts.geometry.dispose();
    colors.dispose();
  }
  return { assign, dispose };
}

// The wire edges of many parts as one line draw: positions once, an index over the parts shown now.
export function createEdges({ scene, material }) {
  const ranges = new Map();
  let lines = null, shown = [];
  const v = new THREE.Vector3();
  function build(meshes, edgesOf) {
    const all = [...new Set([...ranges.keys(), ...meshes])], count = all.reduce((n, m) => n + edgesOf(m).attributes.position.count, 0);
    const position = new THREE.BufferAttribute(new Float32Array(count * 3), 3);
    let base = 0;
    for (const mesh of all) {
      const p = edgesOf(mesh).attributes.position;
      for (let i = 0; i < p.count; i++) v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld).toArray(position.array, (base + i) * 3);
      ranges.set(mesh, [base, p.count]);
      base += p.count;
    }
    dispose({ keepRanges: true });
    const geometry = new THREE.BufferGeometry().setAttribute('position', position);
    geometry.setIndex(new THREE.BufferAttribute(new Uint32Array(count), 1).setUsage(THREE.DynamicDrawUsage));
    geometry.boundingSphere = new THREE.Sphere();
    lines = new THREE.LineSegments(geometry, material);
    lines.name = 'holo_edges';
    lines.frustumCulled = false;
    lines.raycast = () => {};
    position.onUpload(releaseArray);
    scene.add(lines);
  }
  function show(meshes, edgesOf) {
    if (meshes.length === shown.length && meshes.every((m, i) => m === shown[i])) return;
    if (!meshes.length) { dispose(); return; }
    if (meshes.some(m => !ranges.has(m))) build(meshes, edgesOf);
    shown = meshes;
    const { index } = lines.geometry;
    let at = 0;
    for (const m of meshes) { const [base, count] = ranges.get(m); for (let i = 0; i < count; i++) index.array[at++] = base + i; }
    index.needsUpdate = true;
    lines.geometry.setDrawRange(0, at);
  }
  function dispose({ keepRanges = false } = {}) {
    lines?.removeFromParent();
    lines?.geometry.dispose();
    lines = null;
    shown = [];
    if (!keepRanges) ranges.clear();
  }
  return { show, dispose };
}
