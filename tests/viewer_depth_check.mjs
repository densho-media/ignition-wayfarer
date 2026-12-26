// web/viewer/depth.js beside a stand-in for the few three.js classes it uses: node tests/viewer_depth_check.mjs <depth.js>
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

class Vector3 {
  constructor(x = 0, y = 0, z = 0) { Object.assign(this, { x, y, z }); }
  dot(v) { return this.x * v.x + this.y * v.y + this.z * v.z; }
}
class Matrix4 {
  value = null;
  equals(m) { return this.value === m.value; }
  copy(m) { this.value = m.value; return this; }
  multiplyMatrices() { return this; }
}
class Frustum { setFromProjectionMatrix() { return this; } intersectsSphere(sphere) { return !sphere.outOfPicture; } }
const chunks = ['logdepthbuf_pars_vertex', 'logdepthbuf_vertex', 'logdepthbuf_pars_fragment', 'logdepthbuf_fragment'];
globalThis.THREE_STAND_IN = { Vector3, Matrix4, Frustum, ShaderChunk: Object.fromEntries(chunks.map(c => [c, c])) };
const source = readFileSync(process.argv[2], 'utf8').replace("import * as THREE from 'three';", 'const THREE = globalThis.THREE_STAND_IN;');
const { createDepth, rangeOf, NEAREST_M } = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));

// A ship of three 10 m cubes along the view, seen along -z from `distance` before the nearest face.
const cube = (z, sphere = {}) => ({ box: { min: new Vector3(-5, -5, z - 5), max: new Vector3(5, 5, z + 5) }, sphere });
const ship = [cube(-5), cube(-55), cube(-105)];
const camera = {
  near: 0.1, far: 3000, position: new Vector3(), matrixWorld: new Matrix4(), projectionMatrix: {}, matrixWorldInverse: {},
  updateMatrixWorld() { this.matrixWorld.value = this.position.z; }, updateProjectionMatrix() {},
  getWorldDirection(v) { return Object.assign(v, { x: 0, y: 0, z: -1 }); },
};
const solid = { name: 'solid' }, sky = { renderOrder: -1000, material: { depthTest: false } };
const scene = { traverseVisible(f) { f({ material: solid }); f(sky); } };
const programs = [], drawn = [];
let compiled = true, broken = false;
const renderer = {
  info: { programs },
  compile() { programs.push({ isReady: () => compiled }); },
  render() { if (broken) throw new Error('lost'); drawn.push({ near: camera.near, far: camera.far, fitted: 'FITTED_DEPTH' in (solid.defines ?? {}), skyLast: sky.renderOrder > 0 }); },
};
const depth = createDepth({ renderer, scene, camera, sky });
const frame = (distance, parts = ship) => { camera.position.z = distance; depth.render(parts); return drawn.at(-1); };
const unchanged = () => assert.deepEqual([camera.near, camera.far, sky.renderOrder, sky.material.depthTest], [0.1, 3000, -1000, false]);

const range = (camera.position.z = 100, rangeOf(ship, camera));
assert.ok(range.near < 100 && range.far > 210, 'the range holds every part');
assert.equal(rangeOf([...ship, cube(120)], camera), null, 'a part behind the camera');
assert.deepEqual(rangeOf([...ship, cube(120, { outOfPicture: true })], camera), range, 'a part out of the picture');

assert.ok(!frame(20).fitted, 'close: logarithmic');
compiled = false;
frame(20);
assert.ok(!frame(200).fitted, 'the other shaders are not there yet');
compiled = true;
assert.ok(!frame(200).fitted, 'a resting picture does not change by itself');
const far = frame(201);
assert.ok(far.fitted && far.skyLast && far.near > 190 && far.far < 330, 'far: fitted around the ship');
unchanged();
const between = (NEAREST_M.enter + NEAREST_M.leave) / 2 / 0.98;
assert.ok(frame(between).fitted, 'fitted until the nearer limit');
assert.ok(!frame(NEAREST_M.leave - 1).fitted, 'logarithmic below it');
assert.ok(!frame(between).fitted, 'logarithmic until the farther limit');
assert.ok(frame(200).fitted);
assert.ok(!frame(200, null).fitted, 'a tool that adds to the ship gets the logarithmic depth at once');
assert.ok(frame(201).fitted);
depth.letGo();
assert.ok(!('FITTED_DEPTH' in (solid.defines ?? {})), 'a frame drawn past this module finds the logarithmic depth');
camera.position.z = 202;
assert.equal(depth.render(ship), false, 'a moving picture asks for a resting frame');
assert.equal(depth.render(ship), true);
broken = true;
assert.throws(() => frame(202));
unchanged();
console.log('ok');
