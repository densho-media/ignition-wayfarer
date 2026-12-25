// The assembled Luna Yard (web/engineering/yard-scene.js, #179), on demand from the project root:
//   node tests/yard_scene/check.mjs                                  journey, repair, rewind, pause and disposal around a stand-in ship
//   node tests/yard_scene/check.mjs --site <built site> [--pictures <folder>]    the same around the real ship in a browser, with clearances and costs
// Costs come from Chromium's software renderer: draw calls and triangles are exact, times only relative.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { extname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { examine } from './behaviour.js';

const ROOT = resolve(fileURLToPath(import.meta.url), '../../..'), option = name => process.argv.includes(name) ? resolve(process.argv[process.argv.indexOf(name) + 1]) : null;
const site = option('--site'), pictures = option('--pictures');

async function aroundStandIn() {
  const temp = mkdtempSync(join(tmpdir(), 'yard-scene-'));
  process.on('exit', () => rmSync(temp, { recursive: true, force: true }));
  const tarball = execFileSync('python3', ['-c', 'import sys; sys.path[:0] = ["tools", "src/wayfarer"]; import web_export; print(web_export.three_package())'], { cwd: ROOT, encoding: 'utf8' }).trim();
  execFileSync('tar', ['xzf', tarball, '-C', temp]);
  const THREE = await import(pathToFileURL(join(temp, 'package/build/three.module.min.js')));
  const Y = await import(pathToFileURL(join(ROOT, 'web/engineering/yard-scene.js')));
  const ship = new THREE.Group(), material = new THREE.MeshStandardMaterial();
  const add = (name, geometry, x, y = 0, z = 0) => { const mesh = new THREE.Mesh(geometry, material); mesh.name = name; mesh.position.set(x, y, z); ship.add(mesh); return mesh; };
  const barrel = (radius, length) => new THREE.CylinderGeometry(radius, radius, length, 32).rotateZ(Math.PI / 2);
  add('Hull', barrel(14, 370), -15);
  add('Brow_Plate', barrel(45, 1.5), 177);
  add('Dock_Primary_Capture_Ring', new THREE.BoxGeometry(2, 2, 0.8), 98, -3.7, 13.9);
  const fixtures = [];
  for (const [row, angle] of [-0.52, -0.7, -0.87].entries()) for (let k = 0; k < 6; k++) {
    const radius = 36 - 4.4 * k + row * 0.1, one = new THREE.CylinderGeometry(0.16, 0.08, 0.3, 12).rotateZ(Math.PI / 2);
    fixtures.push(one.translate(176, radius * Math.cos(angle), radius * Math.sin(angle)));
  }
  const merged = new THREE.BufferGeometry(), index = [];
  for (const name of ['position', 'normal']) merged.setAttribute(name, new THREE.Float32BufferAttribute(fixtures.flatMap(g => [...g.attributes[name].array]), 3));
  fixtures.reduce((offset, g) => { index.push(...[...g.index.array].map(i => i + offset)); return offset + g.attributes.position.count; }, 0);
  merged.setIndex(index);
  const followed = add('Brow_Panel_Fixtures_02', merged, 0), materialsBefore = new Map([[followed, material]]);
  const scene = new THREE.Scene(), yard = Y.createYardScene(THREE, { ship, idOf: o => o.name });
  scene.add(ship, yard.group);
  const { failures, note } = examine(THREE, yard, { ship, scenarios: Object.keys(Y.SCENARIOS), materialsBefore });
  assert.deepEqual(failures, []);
  yard.dispose();
  assert.ok(ship.visible && followed.visible && followed.material === material && !yard.group.parent, 'the ship is not handed back as it was');
  assert.throws(() => Y.createYardScene(THREE, { ship, idOf: () => null }), RangeError);

  const suit = new THREE.MeshStandardMaterial(), roles = [], createFigure = ({ role }) => { roles.push(role); return new THREE.Mesh(new THREE.BoxGeometry(0.6, 1.9, 0.4).translate(0, 0.95, 0), suit); };
  const staffed = Y.createYardScene(THREE, { ship, idOf: o => o.name }), places = name => { const found = []; staffed.group.traverse(o => { if (o.name === name) found.push(o); }); return found; };
  staffed.staff(createFigure);
  assert.deepEqual(roles.sort(), ['crew', 'fitter']);
  const crowds = [...places('YARD_CREW'), ...places('people')], shown = crowds.map(place => place.children.filter(o => o.visible).flatMap(o => o.children.length ? o.children : [o]));
  assert.ok(crowds.length >= 4 && shown.every(([figures, ...others]) => figures.material === suit && !others.length), 'a simple worker is left beside the supplied figures');
  assert.equal(shown[0][0].count, staffed.slots.length, 'a supplied figure stands at every place in the yard');
  assert.deepEqual(places('Visit_Worker')[0].children.filter(o => o.visible).map(o => o.name || o.material === suit), ['Visit_Worker_Foot_Restraint', true]);
  let freed = 0;
  suit.addEventListener('dispose', () => { freed++; });
  staffed.dispose();
  assert.ok(freed > 0, 'the supplied figures stay in memory');
  console.log('ok: stand-in ship', JSON.stringify(note));
}

async function aroundRealShip() {
  const { chromium } = createRequire(import.meta.url)('playwright');
  const TYPES = { '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.html': 'text/html' };
  const roots = { '/site/': site, '/web/': join(ROOT, 'web'), '/tests/': join(ROOT, 'tests') };
  const server = createServer((request, response) => {
    const path = decodeURIComponent(request.url.split('?')[0]), root = Object.keys(roots).find(r => path.startsWith(r)), file = root && join(roots[root], path.slice(root.length));
    if (!file || !file.startsWith(roots[root]) || !existsSync(file)) return response.writeHead(404).end();
    response.writeHead(200, { 'content-type': TYPES[extname(file)] ?? 'application/octet-stream' }).end(readFileSync(file));
  }).listen(0, '127.0.0.1');
  await new Promise(done => server.once('listening', done));
  const browser = await chromium.launch(), problems = [];
  const open = async () => {
    const page = await browser.newPage({ viewport: { width: 1280, height: 860 } });
    page.on('pageerror', e => problems.push(String(e)));
    page.on('console', m => { if (m.type() === 'error' && !/favicon/.test(m.location().url)) problems.push(m.text()); });
    await page.goto(`http://127.0.0.1:${server.address().port}/tests/yard_scene/index.html`);
    await page.waitForFunction(() => window.ready, null, { timeout: 120000 });
    return page;
  };
  try {
    const PARTS = 3, expected = [
      /TRACKED_FIXTURES × M8\.BROW\.AFT/, /CARRIER_RAILS × yard:box:structure/, /INSPECTION_(TRUSS|RAILS) × yard:/, /Foot_Restraint × yard:strut/, /Docking_Collar × yard-frame:port-visitor/];
    const clear = Array.from({ length: PARTS }, async (_, k) => {
      const page = await open(), from = 0.25 + 0.75 * k / PARTS;
      return page.evaluate(async range => { window.open(); const { clearances } = await import('./behaviour.js'); return clearances(THREE, yard, { ship, idOf, ...range }); }, { from, to: from + 0.75 / PARTS, samples: 60 });
    });
    const behaves = open().then(page => page.evaluate(() => window.examineAll()));
    const [behaviour, ...contacts] = await Promise.all([behaves, ...clear]);
    assert.deepEqual(behaviour.failures, []);
    assert.deepEqual(behaviour.disposal, { shipVisible: true, materials: true, detached: true, geometriesLeft: 0, texturesLeft: 0 });
    const touching = Object.assign({}, ...contacts), unexpected = Object.entries(touching).filter(([pair]) => !expected.some(e => e.test(pair)));
    assert.deepEqual(unexpected, []);
    console.log('ok: real ship', JSON.stringify(behaviour.note), '\nmounted or joined on purpose:', Object.keys(touching).join('; '));

    const page = await open(), created_ms = await page.evaluate(() => window.open()), costs = {};
    if (pictures) mkdirSync(pictures, { recursive: true });
    for (const [device, size] of Object.entries({ phone: { width: 390, height: 844 }, desktop: { width: 1280, height: 720 } })) {
      for (const [id, share] of [['surface', 0.4], ['lift', 0.3], ['terminal', 0.5], ['harbor', 0.5], ['departure', 0.8], ['approach', 0.5], ['reveal', 0.8], ['berth', 0.6], ['fabrication', 0.5], ['handling', 0.4], ['inspection', 0.45], ['installation', 0.68], ['airlock', 0.95]]) {
        const cost = await page.evaluate(([id, share, size]) => {
          const { start: from, end: to } = yard.stops.find(s => s.id === id);
          const { calls, triangles } = draw(from + (to - from) * share, size);
          return { calls, triangles };
        }, [id, share, size]);
        (costs[device] ??= {})[id] = cost;
        if (pictures) writeFileSync(join(pictures, `${device}-${id}.jpg`), Buffer.from((await page.evaluate(() => document.querySelector('canvas').toDataURL('image/jpeg', 0.92))).split(',')[1], 'base64'));
      }
    }
    const seek_ms = await page.evaluate(() => { const start = performance.now(); for (let i = 0; i < 400; i++) yard.seek(i / 400, { aspect: 0.46 }); return (performance.now() - start) / 400; });
    const ship_only = await page.evaluate(() => { yard.seek(0.33, { aspect: 390 / 844 }); yard.apply(camera); yard.group.visible = false; renderer.render(scene, camera); const { calls, triangles } = renderer.info.render; yard.group.visible = true; return { calls, triangles }; });
    assert.deepEqual(problems, []);
    console.log(JSON.stringify({ created_ms: +created_ms.toFixed(0), seek_ms: +seek_ms.toFixed(2), costs, ship_only }, null, 1));
  } finally { await browser.close(); server.close(); }
}

await (site ? aroundRealShip() : aroundStandIn());
