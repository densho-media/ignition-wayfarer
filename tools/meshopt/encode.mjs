// Explore's first look: Ship 3D's file with meshopt instead of Draco. Positions lie on a grid of at least 0.5 mm, so that a small part doesn't pay for
// a precision nobody sees; a mesh longer than 8 m gets 16,383 steps along its longest side.
// Every node's place is written in the fewest digits that give the same single-precision number, which is what a graphics card reads.
// The result is read back, and it is written only when every part lies where the source file has it.
// node encode.mjs <ship3d.glb> <out.glb>
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { quantize, reorder } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const FINEST_STEP_M = 0.0005, STEPS_TO_EACH_SIDE = 8191, LARGEST_INT16 = 32767, CORNER_ERROR_LIMIT_M = 0.02;
const ALREADY_PLACED_POSITIONS_EXCLUDED = /^(TEXCOORD|JOINTS|WEIGHTS|COLOR)(_\d+)?$/;

const [input, output] = process.argv.slice(2);
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.decoder': await draco3d.createDecoderModule(),
  'meshopt.decoder': MeshoptDecoder,
  'meshopt.encoder': MeshoptEncoder,
});

function gridOf(positions) {
  const corners = positions.flatMap((accessor) => [accessor.getMin([]), accessor.getMax([])]);
  const low = [0, 1, 2].map((axis) => Math.min(...corners.map((corner) => corner[axis])));
  const high = [0, 1, 2].map((axis) => Math.max(...corners.map((corner) => corner[axis])));
  const longestHalf = Math.max(...high.map((value, axis) => (value - low[axis]) / 2));
  return { middle: high.map((value, axis) => (value + low[axis]) / 2), step: Math.max(FINEST_STEP_M, longestHalf / STEPS_TO_EACH_SIDE) };
}

const onGrid = (accessor, { middle, step }) =>
  accessor.clone().setArray(Int16Array.from(accessor.getArray(), (value, i) => Math.round((value - middle[i % 3]) / step))).setNormalized(true);

function placeFromGrid(node, { middle, step }) {
  if (node.listChildren().length) throw new Error(`${node.getName()} carries a mesh and other nodes`);
  const matrix = node.getMatrix();
  for (const row of [0, 1, 2]) matrix[12 + row] += middle.reduce((moved, value, axis) => moved + matrix[4 * axis + row] * value, 0);
  node.setMatrix(matrix.map((value, i) => (i < 12 ? value * step * LARGEST_INT16 : value)));
}

function putOnGrid(mesh) {
  const positions = [...new Set(mesh.listPrimitives().map((primitive) => primitive.getAttribute('POSITION')))];
  const grid = gridOf(positions), packed = new Map(positions.map((accessor) => [accessor, onGrid(accessor, grid)]));
  for (const primitive of mesh.listPrimitives()) primitive.setAttribute('POSITION', packed.get(primitive.getAttribute('POSITION')));
  for (const parent of mesh.listParents()) if (parent.propertyType === 'Node') placeFromGrid(parent, grid);
}

const SINGLE_PRECISION_DIGITS = 9;

function shortestInSinglePrecision(value) {
  for (let digits = 1; digits < SINGLE_PRECISION_DIGITS; digits += 1) {
    const short = Number(value.toPrecision(digits));
    if (Math.fround(short) === Math.fround(value)) return short;
  }
  return Number(value.toPrecision(SINGLE_PRECISION_DIGITS));
}

function shortenPlace(node) {
  node.setTranslation(node.getTranslation().map(shortestInSinglePrecision));
  node.setRotation(node.getRotation().map(shortestInSinglePrecision));
  node.setScale(node.getScale().map(shortestInSinglePrecision));
}

function worldBoxes(document) {
  const boxes = new Map();
  for (const node of document.getRoot().listNodes()) {
    const matrix = node.getWorldMatrix();
    node.getMesh()?.listPrimitives().forEach((primitive, k) => {
      const positions = primitive.getAttribute('POSITION'), low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity], point = [];
      for (let i = 0; i < positions.getCount(); i++) {
        positions.getElement(i, point);
        for (const row of [0, 1, 2]) {
          const value = matrix[row] * point[0] + matrix[4 + row] * point[1] + matrix[8 + row] * point[2] + matrix[12 + row];
          low[row] = Math.min(low[row], value);
          high[row] = Math.max(high[row], value);
        }
      }
      boxes.set(`${node.getName()} surface ${k}`, [...low, ...high]);
    });
  }
  return boxes;
}

function compareWorldBoxes(source, packed) {
  const wanted = worldBoxes(source), found = worldBoxes(packed);
  const errors = [...wanted].map(([surface, box]) => [surface, Math.max(...box.map((value, i) => Math.abs(value - (found.get(surface)?.[i] ?? Infinity))))]);
  const misplaced = errors.filter(([, error]) => !(error <= CORNER_ERROR_LIMIT_M)), [worst, worstError] = errors.reduce((a, b) => (b[1] > a[1] ? b : a));
  const problems = misplaced.length ? [`${misplaced.length} of ${errors.length} surfaces lie elsewhere or have another size than in the source, ${worst} by ${worstError.toFixed(3)} m`] : [];
  return { problems, surfaces: errors.length, worst_corner_mm: +(worstError * 1000).toFixed(1) };
}

const document = await io.read(input);
document.getRoot().listExtensionsUsed().find((extension) => extension.extensionName === 'KHR_draco_mesh_compression')?.dispose();
document.getRoot().listMeshes().forEach(putOnGrid);
document.createExtension(KHRMeshQuantization).setRequired(true);
await document.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ pattern: ALREADY_PLACED_POSITIONS_EXCLUDED }));
document.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
document.getRoot().listNodes().forEach(shortenPlace);
const bytes = await io.writeBinary(document), report = compareWorldBoxes(await io.read(input), await io.readBinary(bytes));
console.log(JSON.stringify(report));
if (report.problems.length) process.exit(1);
fs.writeFileSync(output, bytes);
