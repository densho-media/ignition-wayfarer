// Isolated checks of web/engineering/yard-inspection.js (#177). Run from the project root:
//   node tests/yard_inspection_check.mjs [--pictures <folder>]
// The rules and clearances need only node and the pinned three.js; --pictures also draws the station in Chromium (Playwright).
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = resolve(fileURLToPath(import.meta.url), '../..'), MODULE = join(ROOT, 'web/engineering/yard-inspection.js');
const pictures = process.argv.includes('--pictures') ? resolve(process.argv[process.argv.indexOf('--pictures') + 1]) : null;
const temp = mkdtempSync(join(tmpdir(), 'yard-inspection-'));
process.on('exit', () => rmSync(temp, { recursive: true, force: true }));
const tarball = execFileSync('python3', ['-c', 'import sys; sys.path[:0] = ["tools", "src/wayfarer"]; import web_export; print(web_export.three_package())'], { cwd: ROOT, encoding: 'utf8' }).trim();
execFileSync('tar', ['xzf', tarball, '-C', temp]);
const THREE = await import(pathToFileURL(join(temp, 'package/build/three.module.min.js')));
writeFileSync(join(temp, 'module.mjs'), readFileSync(MODULE));
const Y = await import(pathToFileURL(join(temp, 'module.mjs')));

const checks = [];
const check = (name, run) => checks.push([name, run]);
const steps = n => Array.from({ length: n + 1 }, (_, i) => i / n);
const scenarios = Object.keys(Y.SCENARIOS);
const SIZES = [[2.4, 0.255, 1.6], [5.2, 1.1, 2.6], [1.1, 0.4, 0.9]];
const at = (scenario, phase, u) => {
  const stops = Y.phaseStops(scenario), i = stops.findLastIndex(s => s.phase === phase), next = stops[i + 1]?.at ?? 1;
  return stops[i].at + (next - stops[i].at) * u;
};

check('a part is released only on a scan newer than its last change, and only without a flaw', () => {
  for (const scenario of scenarios) for (const p of steps(2000)) {
    const s = Y.inspectionAt(p, scenario), done = s.records.map(r => r.process);
    const seen = Math.max(done.lastIndexOf('Surface scan'), done.lastIndexOf('Repair rescan'));
    const changed = Math.max(done.lastIndexOf('Material removal'), done.lastIndexOf('Surface dressing'));
    const judged = done.lastIndexOf('Assessment'), good = judged > seen && seen > changed && s.records[judged]?.outcome === 'pass';
    assert.equal(s.released, good, `${scenario} ${p}`);
    assert.equal(s.released, s.inspection === 'pass');
    if (!s.released) { assert.equal(s.pose.gate, 0); assert.equal(s.pose.out, 0); }
  }
});
check('a held or unchecked part never installs, whatever is asked', () => {
  for (const scenario of ['hold', 'unchecked']) for (const p of [...steps(500), 1.5, 99, Infinity, '1', NaN, -1, undefined]) {
    const s = Y.inspectionAt(p, scenario);
    assert.equal(s.released, false); assert.equal(s.complete, false); assert.equal(Y.installProgress(s, 1), 0);
  }
});
check('installation waits for the whole transfer on a released part', () => {
  for (const scenario of ['pass', 'repair']) {
    assert.equal(Y.installProgress(Y.inspectionAt(0.999, scenario), 1), 0);
    assert.equal(Y.installProgress(Y.inspectionAt(1, scenario), 0.4), 0.4);
    assert.equal(Y.installProgress(Y.inspectionAt(1, scenario), NaN), 0);
  }
});
check('the record names lot, tool, process and outcome; the repair path fails first and passes after the rescan', () => {
  const s = Y.inspectionAt(1, 'repair', 'Lot under test');
  assert.ok(s.records.every(r => r.lot === 'Lot under test' && r.tool && r.process && r.outcome));
  assert.deepEqual(s.records.filter(r => r.process === 'Assessment').map(r => r.outcome), ['fail', 'pass']);
  assert.equal(Y.inspectionAt(at('repair', 'dress', 1), 'repair').inspection, 'fail');
  assert.throws(() => Y.inspectionAt(0, 'waive'), RangeError);
});
check('the scan path covers the whole surface, each patch once', () => {
  for (const size of SIZES) for (let i = 0; i < 200; i++) {
    const x = (Math.random() - 0.5) * size[0], z = (Math.random() - 0.5) * size[2];
    const seen = steps(300).map(u => Y.surfaceSeen(u, x, z, size));
    assert.ok(!seen[0] && seen.at(-1)); assert.equal(seen.lastIndexOf(false) + 1, seen.indexOf(true));
  }
});

const snapshot = group => {
  const out = [];
  group.traverse(o => { out.push(o.name, o.visible, ...o.matrixWorld.elements.map(v => +v.toFixed(9)), o.material ? [].concat(o.material).map(m => m.uuid).join() : ''); if (o.isInstancedMesh) out.push(o.count); if (o.instanceColor) out.push(...o.instanceColor.array); });
  return JSON.stringify(out);
};
check('any seek order gives the same scene, and a reset equals the start', () => {
  const y = Y.createYardInspection(THREE), first = snapshot(y.group), forward = {};
  for (const scenario of scenarios) forward[scenario] = steps(60).map(p => { y.seek(p, { scenario }); return snapshot(y.group); });
  for (const scenario of [...scenarios].reverse()) for (const i of [...steps(60).keys()].reverse()) { y.seek(i / 60, { scenario }); assert.equal(snapshot(y.group), forward[scenario][i], `${scenario} ${i}`); }
  y.seek(0); assert.equal(snapshot(y.group), first);
  y.dispose();
});

const boxesOf = root => {
  const out = [], m = new THREE.Matrix4();
  root.traverse(o => {
    if (!o.isMesh) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    const n = o.isInstancedMesh ? o.count : 1;
    for (let i = 0; i < n; i++) { if (o.isInstancedMesh) { o.getMatrixAt(i, m); m.premultiply(o.matrixWorld); } else m.copy(o.matrixWorld); out.push([o.name, new THREE.Box3().copy(o.geometry.boundingBox).applyMatrix4(m)]); }
  });
  return out;
};
check('no machine touches the part or its pallet outside contact, and nothing jumps', () => {
  for (const size of SIZES) {
    const y = Y.createYardInspection(THREE, { size }), g = n => y.group.getObjectByName(n);
    const machines = ['SCAN_GANTRY', 'INSTALLATION_GATE', 'REPAIR_ARM', 'INSPECTION_BED'].map(g), carrier = g('INSPECTION_CARRIER'), part = g('INSPECTED_PART');
    for (const scenario of scenarios) {
      let last = null;
      for (const p of steps(600)) {
        const s = y.seek(p, { scenario }), body = boxesOf(carrier).filter(([n]) => !/SURFACE|REPAIR|FLAW/.test(n) && !(s.pose.reach > 0 && n === 'SAMPLE_POSTS'));
        for (const machine of machines) for (const [name, box] of boxesOf(machine)) for (const [own, b] of body)
          if (box.intersectsBox(b)) assert.fail(`${size} ${scenario} ${p.toFixed(3)} ${s.phase}: ${name} meets ${own}`);
        const now = ['INSPECTION_CARRIER', 'SCAN_GANTRY', 'SCAN_HEAD', 'REPAIR_WRIST', 'CHIP_HOOD'].map(n => g(n).getWorldPosition(new THREE.Vector3()));
        const limit = 0.12 * (size[0] + size[2] + 3);
        if (last) now.forEach((v, i) => { if (i < 4 && v.distanceTo(last[i]) > limit) assert.fail(`${size} ${scenario} ${p.toFixed(3)} ${s.phase}: jump ${i} ${v.distanceTo(last[i])}`); });
        last = now;
        if (!s.released) assert.ok(new THREE.Box3().setFromObject(part).max.x < y.layout.gate - 0.3, 'short of the gate');
      }
    }
    y.dispose();
  }
});
check('the tool reaches the flaw, and one part exists at every moment', () => {
  const y = Y.createYardInspection(THREE);
  for (const [i, phase] of ['remove', 'refill', 'dress'].entries()) {
    for (const u of [0.34, 0.45, 0.55, 0.65, 0.77]) {
      y.seek(at('repair', phase, u), { scenario: 'repair' });
      const tip = new THREE.Box3().setFromObject(y.group.getObjectByName(['CUTTER', 'DEPOSITION_NOZZLE', 'DRESSING_WHEEL'][i]).children[1]), c = tip.getCenter(new THREE.Vector3()), joint = y.group.getObjectByName('INSPECTION_SITE').getWorldPosition(new THREE.Vector3());
      const radius = Math.hypot(c.x - joint.x, c.z - joint.z), thick = (tip.max.x - tip.min.x) / 2;
      assert.ok(tip.min.y > joint.y && tip.min.y < joint.y + 0.03, `${phase} ${u} height ${tip.min.y - joint.y}`);
      assert.ok(radius - thick > 0.08 && radius < 0.14, `${phase} ${u}: ${radius} from the post axis, ${thick} thick`);
    }
  }
  for (const p of steps(200)) { y.seek(p, { scenario: 'hold', handedOver: true }); assert.equal(y.group.getObjectByName('INSPECTION_CARRIER').visible, true); }
  y.seek(1, { scenario: 'pass', handedOver: true }); assert.equal(y.group.getObjectByName('INSPECTION_CARRIER').visible, false);
  y.dispose();
});
check('a supplied tray is used as it is and given back unchanged', () => {
  const host = new THREE.Group(), material = new THREE.MeshStandardMaterial(), mine = new THREE.Mesh(new THREE.BoxGeometry(3, 0.8, 1), material);
  let disposed = 0; mine.geometry.addEventListener('dispose', () => disposed++); material.addEventListener('dispose', () => disposed++);
  mine.position.set(7, 8, 9); host.add(mine);
  const y = Y.createYardInspection(THREE, { payload: mine, lot: 'Brow_Panel_Fixtures_02' });
  assert.deepEqual(y.layout.size.map(v => +v.toFixed(6)), [3, 0.8, 1]); assert.equal(y.seek(0.5).lot, 'Brow_Panel_Fixtures_02');
  y.dispose();
  assert.equal(mine.parent, host); assert.equal(mine.material, material); assert.deepEqual(mine.position.toArray(), [7, 8, 9]); assert.equal(disposed, 0);
});

if (pictures) check('the station draws in the browser', async () => {
  mkdirSync(pictures, { recursive: true });
  const page = `<!doctype html><meta name="viewport" content="width=device-width"><style>body{margin:0;background:#07090c}canvas{display:block}</style><script type="importmap">{"imports":{"three":"/package/build/three.module.min.js","three/addons/":"/package/examples/jsm/"}}</script><script type="module">
    import * as THREE from 'three'; import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'; import * as Y from '/module.js';
    const renderer = new THREE.WebGLRenderer({ antialias: true, logarithmicDepthBuffer: true, preserveDrawingBuffer: true }); renderer.setPixelRatio(devicePixelRatio); renderer.setSize(innerWidth, innerHeight); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.setClearColor(0x07090c); document.body.append(renderer.domElement);
    const scene = new THREE.Scene(); scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.35; scene.add(new THREE.HemisphereLight(0xb8c4d0, 0x1a1d22, 0.9));
    for (const [c, i, p] of [[0xfff4e6, 2.2, [0.6, 0.8, 0.5]], [0x8aa4c0, 0.5, [-0.7, -0.3, -0.6]]]) { const l = new THREE.DirectionalLight(c, i); l.position.set(...p); scene.add(l); }
    const y = Y.createYardInspection(THREE); scene.add(y.group); const camera = new THREE.PerspectiveCamera(35, innerWidth / innerHeight, 0.1, 500);
    window.draw = (p, scenario, focus, radius) => { const s = y.seek(p, { scenario }); const c = focus ? y.anchors[focus].position.clone() : new THREE.Vector3(0.3, 0.9, -1.4); const d = radius / Math.sin(35 * Math.PI / 360) / Math.min(1, camera.aspect * 1.1);
      camera.position.copy(c).add(new THREE.Vector3(...(['quarantine', 'repair'].includes(focus) ? [-0.12, 1, 0.62] : [-0.22, 0.62, 0.95])).normalize().multiplyScalar(d)); camera.lookAt(c); renderer.render(scene, camera); return { phase: s.phase, verdict: s.inspection, calls: renderer.info.render.calls, triangles: renderer.info.render.triangles, image: renderer.domElement.toDataURL() }; };
    window.ready = true;</script>`;
  const files = { '/': ['text/html', () => page], '/module.js': ['text/javascript', () => readFileSync(MODULE)] };
  const server = createServer((q, a) => { const f = files[q.url] || (q.url.startsWith('/package/') && !q.url.includes('..') ? ['text/javascript', () => readFileSync(join(temp, q.url))] : null); if (!f) { a.writeHead(404).end(); return; } a.writeHead(200, { 'Content-Type': f[0] }).end(f[1]()); });
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  const { chromium } = createRequire(import.meta.url)('playwright'), browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  try {
    for (const [name, width, height, wide, close] of [['portrait', 390, 700, 4.2, 1.9], ['landscape', 844, 390, 5, 1.7]]) {
      const tab = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 }), errors = [];
      tab.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/favicon|GPU stall|ReadPixels/.test(m.text())) errors.push(m.text()); }); tab.on('pageerror', e => errors.push(String(e)));
      await tab.goto(`http://127.0.0.1:${server.address().port}/`); await tab.waitForFunction('window.ready');
      const draw = (...a) => tab.evaluate(v => window.draw(...v), a);
      const save = async (label, ...a) => { const r = await draw(...a); writeFileSync(join(pictures, `${name}_${label}.png`), Buffer.from(r.image.split(',')[1], 'base64')); console.log(`  ${name} ${label}: ${r.phase}, ${r.verdict}, ${r.calls} draw calls, ${r.triangles} triangles`); return r.image; };
      const before = await save('1_scan', at('repair', 'scan', 0.65), 'repair', null, wide);
      await save('2_scan_close', at('repair', 'scan', 0.7), 'repair', 'cell', close);
      await save('3_found', at('repair', 'found', 0.5), 'repair', null, wide);
      await save('4_cut', at('repair', 'remove', 0.6), 'repair', 'quarantine', close);
      await save('4_cut_close', at('repair', 'remove', 0.6), 'repair', 'repair', 0.45);
      await save('5_refill', at('repair', 'refill', 0.6), 'repair', 'quarantine', close);
      await save('5_refill_close', at('repair', 'refill', 0.6), 'repair', 'repair', 0.45);
      await save('5_repaired_close', at('repair', 'dress', 0.95), 'repair', 'repair', 0.45);
      await save('6_rescan', at('repair', 'rescan', 0.5), 'repair', 'cell', close);
      await save('7_released', 1, 'repair', null, wide);
      await save('8_held', 1, 'hold', null, wide);
      await save('9_unchecked', 1, 'unchecked', null, wide);
      assert.ok((await draw(at('repair', 'scan', 0.65), 'repair', null, wide)).image === before, 'the same seek draws the same pixels');
      assert.deepEqual(errors, []);
      await tab.close();
    }
  } finally { await browser.close(); server.close(); }
});

let failed = 0;
for (const [name, run] of checks) {
  try { await run(); console.log(`PASS ${name}`); } catch (e) { failed++; console.log(`FAIL ${name}\n     ${e.message}`); }
}
process.exitCode = failed ? 1 : 0;
