import * as THREE from 'three';

function placementsToBatch(model, hiddenNames) {
  const placements = [];
  const walk = (object, shown) => {
    const visible = shown && object.visible && !hiddenNames.has(object.name);
    if (object.isMesh && visible && !Array.isArray(object.material) && !object.material.transparent && !object.isInstancedMesh && !object.isSkinnedMesh
      && object.geometry.index && object.geometry.attributes.normal) {
      placements.push(object);
    }
    for (const child of object.children) walk(child, visible);
  };
  walk(model, true);
  return placements;
}

function cellKey(mesh, cellM, box, centre) {
  if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
  box.copy(mesh.geometry.boundingBox).applyMatrix4(mesh.matrixWorld);
  return Math.floor(box.getCenter(centre).x / cellM);
}

function groupByPartMaterialAndCell(placements, cellM) {
  const groups = new Map();
  const box = new THREE.Box3();
  const centre = new THREE.Vector3();
  for (const mesh of placements) {
    const key = `${mesh.userData.part ?? ''}|${mesh.material.uuid}|${cellKey(mesh, cellM, box, centre)}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(mesh);
  }
  return [...groups.values()];
}

function releaseArray() {
  this.array = null;
}

function mergePlacements(meshes, modelInverse) {
  let vertexCount = 0, indexCount = 0;
  for (const mesh of meshes) {
    vertexCount += mesh.geometry.attributes.position.count;
    indexCount += mesh.geometry.index.count;
  }
  const positions = new Float32Array(vertexCount * 3);
  const normals = new Int8Array(vertexCount * 3);
  const indices = vertexCount > 65535 ? new Uint32Array(indexCount) : new Uint16Array(indexCount);
  const nodes = [];
  const firstTriangle = new Uint32Array(meshes.length);
  const toModel = new THREE.Matrix4();
  const normalToModel = new THREE.Matrix3();
  const v = new THREE.Vector3();
  let vertexBase = 0, indexBase = 0;
  meshes.forEach((mesh, n) => {
    toModel.multiplyMatrices(modelInverse, mesh.matrixWorld);
    normalToModel.getNormalMatrix(toModel);
    const { position, normal } = mesh.geometry.attributes;
    for (let i = 0; i < position.count; i++) {
      const at = (vertexBase + i) * 3;
      v.fromBufferAttribute(position, i).applyMatrix4(toModel).toArray(positions, at);
      v.fromBufferAttribute(normal, i).applyMatrix3(normalToModel).normalize().multiplyScalar(127);
      normals[at] = Math.round(v.x);
      normals[at + 1] = Math.round(v.y);
      normals[at + 2] = Math.round(v.z);
    }
    const index = mesh.geometry.index;
    const mirrored = toModel.determinant() < 0;
    for (let i = 0; i < index.count; i += 3) {
      indices[indexBase + i] = index.getX(i) + vertexBase;
      indices[indexBase + i + 1] = index.getX(mirrored ? i + 2 : i + 1) + vertexBase;
      indices[indexBase + i + 2] = index.getX(mirrored ? i + 1 : i + 2) + vertexBase;
    }
    nodes.push(mesh.name);
    firstTriangle[n] = indexBase / 3;
    vertexBase += position.count;
    indexBase += index.count;
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normals, 3, true));
  geometry.setIndex(new THREE.BufferAttribute(indices, 1));
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  for (const attribute of [...Object.values(geometry.attributes), geometry.index]) attribute.onUpload(releaseArray);
  return { geometry, components: { nodes, firstTriangle } };
}

export function batchStaticMeshes(model, hiddenNames, cellM) {
  model.updateMatrixWorld(true);
  const modelInverse = model.matrixWorld.clone().invert();
  const emptied = new THREE.BufferGeometry();
  const batches = [];
  for (const meshes of groupByPartMaterialAndCell(placementsToBatch(model, hiddenNames), cellM)) {
    if (meshes.length < 2) continue;
    const { geometry, components } = mergePlacements(meshes, modelInverse);
    const batch = new THREE.Mesh(geometry, meshes[0].material);
    batch.name = `batch_${batches.length}`;
    batch.userData.components = components;
    batch.userData.part = meshes[0].userData.part;
    batches.push(batch);
    for (const mesh of meshes) {
      mesh.userData.batchedTriangles = mesh.geometry.index.count / 3;
      mesh.geometry = emptied;
      mesh.visible = false;
    }
  }
  model.add(...batches);
  return batches;
}
