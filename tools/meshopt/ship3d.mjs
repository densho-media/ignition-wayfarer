// Ship 3D's model file: the plain Blender export with the Brow's inspection surface put into its own nodes, Draco 16-bit positions
// (17-bit on meshes longer than 160 m, no finer than 0.25 mm on small ones) and 9-bit normals on one grid per mesh. Surfaces
// without a picture on them lose their picture coordinates. The insides of the ring bays go into a file of their own, which a page loads when
// a visitor comes near a ring. Each file is read back and compared with its share of the export before it is written.
// node ship3d.mjs <plain.glb> <manifest.json> <out.glb> <insides.json> <insides.glb> [surface folder]
import fs from 'node:fs';
import { isDeepStrictEqual } from 'node:util';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { cloneDocument, draco, prune } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';

const POSITION_BITS = 16, NORMAL_BITS = 9, UV_BITS = 12, FLOATS_PER_VERTEX = 8;
const ERROR_P99_LIMIT_M = 0.0025, LONG_MESH_M = 160, FINEST_STEP_M = 0.00025;
const positionBits = range => (range > LONG_MESH_M ? POSITION_BITS + 1 : POSITION_BITS);
const [plainFile, manifestFile, outFile, insidesListFile, insidesFile, surfaceFolder] = process.argv.slice(2);

const gridOfPositions = new WeakMap();
const encoder = await draco3d.createEncoderModule();
quantizeOnMeshGrid(encoder);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'draco3d.encoder': encoder, 'draco3d.decoder': await draco3d.createDecoderModule() });

// gltf-transform 4.2.1 gives every primitive its own grid, which pulls apart the points two surfaces of one part share.
function quantizeOnMeshGrid({ MeshBuilder, ExpertEncoder }) {
  const { AddFloatAttribute } = MeshBuilder.prototype, { SetAttributeQuantization } = ExpertEncoder.prototype;
  let positionGrid = null;
  MeshBuilder.prototype.AddFloatAttribute = function (mesh, type, count, size, values) {
    const id = AddFloatAttribute.call(this, mesh, type, count, size, values);
    if (gridOfPositions.has(values)) positionGrid = { id, ...gridOfPositions.get(values) };
    return id;
  };
  ExpertEncoder.prototype.SetAttributeQuantization = function (id, bits) {
    if (id !== positionGrid?.id) return SetAttributeQuantization.call(this, id, bits);
    this.SetAttributeExplicitQuantization(id, positionBits(positionGrid.range), 3, positionGrid.min, positionGrid.range);
    positionGrid = null;
  };
}

const positionsOf = primitive => primitive.getAttribute('POSITION').getArray();

function gridOf(mesh) {
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const primitive of mesh.listPrimitives()) positionsOf(primitive).forEach((v, i) => { min[i % 3] = Math.min(min[i % 3], v); max[i % 3] = Math.max(max[i % 3], v); });
  return { min, range: Math.max(...max.map((v, k) => v - min[k]), FINEST_STEP_M * (2 ** POSITION_BITS - 1)) };
}

function putSurface(document, folder, manifest) {
  const { primitives } = JSON.parse(fs.readFileSync(`${folder}/surface.json`)), blob = fs.readFileSync(`${folder}/surface.bin`), root = document.getRoot(), [buffer] = root.listBuffers();
  const texture = name => document.createTexture(name).setMimeType('image/png').setImage(new Uint8Array(fs.readFileSync(`${folder}/${name}.png`)));
  const sheets = { normal: texture('trim_normal'), orm: texture('trim_orm'), marks: texture('marks') }, dressed = new Map();
  const dress = (material, kind) => {
    const name = `${material.getName()}_${kind}`;
    if (!dressed.has(name)) {
      const own = material.clone().setName(name);
      if (kind === 'trim') own.setNormalTexture(sheets.normal).setMetallicRoughnessTexture(sheets.orm).setOcclusionTexture(sheets.orm);
      if (kind === 'card') own.setBaseColorTexture(sheets.marks).setAlphaMode('MASK').setAlphaCutoff(0.5);
      dressed.set(name, own);
    }
    return dressed.get(name);
  };
  const replaced = new Set();
  for (const object of new Set(primitives.map(p => p.object))) {
    const { node: id } = manifest.nodes.find(r => r.source_name === object) ?? {}, node = root.listNodes().find(n => n.getName() === id);
    if (!node) throw new Error(`${object} is not in the export`);
    if (node.getWorldMatrix().some((v, i) => Math.abs(v - (i % 5 ? 0 : 1)) > 1e-9)) throw new Error(`${object} is not placed at the ship's origin`);
    const mesh = node.getMesh(), materials = mesh.listPrimitives().map(p => p.getMaterial());
    mesh.listPrimitives().forEach(p => mesh.removePrimitive(p));
    for (const { material, kind, at, vertices, indices } of primitives.filter(p => p.object === object)) {
      const base = materials.find(m => new RegExp(`Prod_${material}_\\d+$`).test(m.getName()));
      if (!base) throw new Error(`${object} has no material ${material}`);
      const start = blob.byteOffset + at, end = start + vertices * FLOATS_PER_VERTEX * 4;
      const rows = new Float32Array(blob.buffer.slice(start, end)), order = new Uint32Array(blob.buffer.slice(end, end + indices * 4));
      const column = (from, size) => document.createAccessor().setBuffer(buffer).setType(`VEC${size}`)
        .setArray(Float32Array.from({ length: vertices * size }, (_, i) => rows[Math.floor(i / size) * FLOATS_PER_VERTEX + from + i % size]));
      const primitive = document.createPrimitive().setMaterial(kind === 'plain' ? base : dress(base, kind)).setAttribute('POSITION', column(0, 3)).setAttribute('NORMAL', column(3, 3))
        .setIndices(document.createAccessor().setBuffer(buffer).setType('SCALAR').setArray(order));
      if (kind !== 'plain') primitive.setAttribute('TEXCOORD_0', column(6, 2));
      mesh.addPrimitive(primitive);
    }
    replaced.add(id);
  }
  return replaced;
}

function dropUnusedPictureCoordinates(document) {
  for (const mesh of document.getRoot().listMeshes()) for (const primitive of mesh.listPrimitives()) {
    const material = primitive.getMaterial();
    const hasPicture = material.getBaseColorTexture() || material.getNormalTexture() || material.getMetallicRoughnessTexture() || material.getOcclusionTexture() || material.getEmissiveTexture();
    if (!hasPicture) primitive.listSemantics().filter(semantic => semantic.startsWith('TEXCOORD')).forEach(semantic => primitive.setAttribute(semantic, null));
  }
}

const trianglesOf = primitive => primitive.getIndices().getCount() / 3;
const placementsOf = document => document.getRoot().listNodes().map(n => ({
  name: n.getName(), parent: n.getParentNode()?.getName() ?? null, placed: n.getWorldMatrix().map(v => +v.toFixed(6)),
  surfaces: n.getMesh()?.listPrimitives().map(p => p.getMaterial().getName()) }));

function sharedPoints(primitives) {
  const owners = new Map();
  primitives.forEach((primitive, k) => {
    const p = positionsOf(primitive);
    for (let i = 0; i < p.length; i += 3) { const key = `${p[i].toFixed(6)},${p[i + 1].toFixed(6)},${p[i + 2].toFixed(6)}`; owners.has(key) ? owners.get(key).add(k) : owners.set(key, new Set([k])); }
  });
  return [...owners].filter(([, by]) => by.size > 1).map(([key]) => key.split(',').map(Number));
}

const cornerAreas = primitive => {
  const p = positionsOf(primitive), order = primitive.getIndices().getArray(), areas = [];
  for (let i = 0; i < order.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map(k => p.subarray(order[i + k] * 3, order[i + k] * 3 + 3)), u = b.map((v, k) => v - a[k]), w = c.map((v, k) => v - a[k]);
    areas.push(Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2);
  }
  return areas;
};

// Distance from every source vertex to the nearest packed vertex of the same surface.
function vertexErrors(source, packed, step) {
  const cells = new Map(), q = positionsOf(packed), p = positionsOf(source), errors = [];
  const cellOf = (a, i, dx = 0, dy = 0, dz = 0) => `${Math.floor(a[i] / step) + dx},${Math.floor(a[i + 1] / step) + dy},${Math.floor(a[i + 2] / step) + dz}`;
  for (let i = 0; i < q.length; i += 3) { const key = cellOf(q, i); cells.has(key) ? cells.get(key).push(i) : cells.set(key, [i]); }
  for (let i = 0; i < p.length; i += 3) {
    let nearest = Infinity;
    for (let dx = -1; dx < 2; dx++) for (let dy = -1; dy < 2; dy++) for (let dz = -1; dz < 2; dz++)
      for (const j of cells.get(cellOf(p, i, dx, dy, dz)) ?? []) nearest = Math.min(nearest, Math.hypot(p[i] - q[j], p[i + 1] - q[j + 1], p[i + 2] - q[j + 2]));
    errors.push(nearest);
  }
  return errors;
}

function compare(source, packed) {
  const problems = [], errors = [], shared = { source: 0, packed: 0 }, triangles = { source: 0, packed: 0, lost_with_area: 0 };
  if (!isDeepStrictEqual(placementsOf(source), placementsOf(packed))) problems.push('nodes, parents, placements or materials differ');
  const packedMeshes = new Map(packed.getRoot().listNodes().filter(n => n.getMesh()).map(n => [n.getName(), n.getMesh()])), seen = new Set(), placements = new Map();
  for (const node of source.getRoot().listNodes()) placements.set(node.getMesh(), (placements.get(node.getMesh()) ?? 0) + 1);
  for (const node of source.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh || seen.has(mesh)) continue;
    seen.add(mesh);
    const scale = Math.max(...node.getWorldScale().map(Math.abs)), step = Math.max(gridOf(mesh).range / 65535, 1e-6), before = mesh.listPrimitives(), after = packedMeshes.get(node.getName()).listPrimitives();
    before.forEach((primitive, k) => {
      for (const e of vertexErrors(primitive, after[k], step * 2)) for (let n = 0; n < placements.get(mesh); n++) errors.push(e * scale);
      const [had, has] = [trianglesOf(primitive), trianglesOf(after[k])];
      triangles.source += had; triangles.packed += has;
      if (had !== has) triangles.lost_with_area += Math.max(0, cornerAreas(primitive).filter(a => a > step * step * 4).length - has);
    });
    if (before.length < 2) continue;
    const touching = sharedPoints(before), stillTouching = sharedPoints(after);
    shared.source += touching.length;
    shared.packed += stillTouching.length ? touching.filter(p => stillTouching.some(q => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) < step * 2)).length : 0;
  }
  errors.sort((a, b) => a - b);
  const p99 = errors[Math.floor(errors.length * 0.99)];
  if (p99 > ERROR_P99_LIMIT_M) problems.push(`99 % of the points are within ${(p99 * 1000).toFixed(2)} mm, allowed ${ERROR_P99_LIMIT_M * 1000} mm`);
  if (shared.packed < shared.source) problems.push(`${shared.source - shared.packed} of ${shared.source} points shared by two surfaces of a part came apart`);
  if (triangles.lost_with_area) problems.push(`${triangles.lost_with_area} triangles with an area were lost`);
  return { problems, p99_mm: +(p99 * 1000).toFixed(3), worst_mm: +(errors.at(-1) * 1000).toFixed(3), shared, triangles };
}

async function shareOf(document, isWanted) {
  const share = cloneDocument(document), root = share.getRoot();
  root.listNodes().filter(node => node.getMesh() && !isWanted(node.getName())).forEach(node => node.dispose());
  await share.transform(prune({ keepAttributes: true, keepLeaves: true, keepExtras: true }));
  return share;
}

function withoutEmptyGroups(document) {
  const holdsAMesh = node => !!node.getMesh() || node.listChildren().some(holdsAMesh);
  document.getRoot().listNodes().filter(node => !holdsAMesh(node)).forEach(node => node.dispose());
  return document;
}

async function pack(document) {
  const source = await io.readBinary(await io.writeBinary(document));
  await document.transform(draco({ quantizePosition: POSITION_BITS, quantizeNormal: NORMAL_BITS, quantizeTexcoord: UV_BITS }));
  for (const mesh of document.getRoot().listMeshes()) for (const primitive of mesh.listPrimitives()) gridOfPositions.set(positionsOf(primitive), gridOf(mesh));
  const bytes = await io.writeBinary(document);
  return { bytes, report: { bytes: bytes.length, ...compare(source, await io.readBinary(bytes)) } };
}

const document = await io.read(plainFile), manifest = JSON.parse(fs.readFileSync(manifestFile)), insides = new Set(JSON.parse(fs.readFileSync(insidesListFile)));
const replaced = surfaceFolder ? putSurface(document, surfaceFolder, manifest) : new Set();
dropUnusedPictureCoordinates(document);
const ship = await pack(await shareOf(document, name => !insides.has(name)));
const rooms = insides.size ? await pack(withoutEmptyGroups(await shareOf(document, name => insides.has(name)))) : null;
const problems = [...ship.report.problems, ...(rooms?.report.problems ?? []).map(problem => `insides: ${problem}`)];
console.log(JSON.stringify({ ...ship.report, problems, replaced: [...replaced], insides: rooms?.report ?? null }));
if (problems.length) process.exit(1);
fs.writeFileSync(outFile, ship.bytes);
if (rooms) fs.writeFileSync(insidesFile, rooms.bytes);
