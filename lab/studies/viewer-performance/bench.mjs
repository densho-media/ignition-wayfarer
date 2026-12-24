import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync } from 'node:fs';
import { execSync } from 'node:child_process';

const require = createRequire(import.meta.url);
let playwright;
try { playwright = require('playwright'); } catch { playwright = require(`${execSync('npm root -g').toString().trim()}/playwright`); }

const [url, out, width = '1280', height = '800', cpuSlowdown = '1'] = process.argv.slice(2);
if (!url || !out) throw new Error('usage: node bench.mjs <viewer url> <output folder> [width] [height] [cpu slowdown]');
mkdirSync(out, { recursive: true });

const browser = await playwright.chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--js-flags=--expose-gc'] });
const page = await browser.newPage({ viewport: { width: Number(width), height: Number(height) } });
const pageErrors = [];
page.on('pageerror', e => pageErrors.push(String(e)));
page.on('console', m => { if (m.type() === 'error') pageErrors.push(m.text()); });

await page.addInitScript(() => {
  const counts = window.glCounts = { calls: 0, draws: 0, buffer_bytes: 0, texture_bytes: 0 };
  const sizes = new WeakMap(), bound = new Map();
  const proto = WebGL2RenderingContext.prototype;
  for (const name of Object.getOwnPropertyNames(proto)) {
    const d = Object.getOwnPropertyDescriptor(proto, name);
    if (typeof d.value !== 'function') continue;
    const original = d.value, draw = name.startsWith('draw');
    proto[name] = function (...a) { counts.calls++; if (draw) counts.draws++; return original.apply(this, a); };
  }
  const { getExtension } = proto;
  proto.getExtension = function (name) {
    const extension = getExtension.call(this, name);
    if (name === 'WEBGL_multi_draw' && extension && !extension.counted) {
      const { multiDrawElementsWEBGL } = extension;
      extension.multiDrawElementsWEBGL = function (...a) { counts.calls++; counts.draws++; return multiDrawElementsWEBGL.apply(this, a); };
      extension.counted = true;
    }
    return extension;
  };
  const { bindBuffer, bufferData, deleteBuffer } = proto;
  proto.bindBuffer = function (target, b) { bound.set(target, b); return bindBuffer.call(this, target, b); };
  proto.bufferData = function (target, data, ...rest) {
    const b = bound.get(target), n = typeof data === 'number' ? data : data?.byteLength ?? 0;
    if (b) { counts.buffer_bytes += n - (sizes.get(b) ?? 0); sizes.set(b, n); }
    return bufferData.call(this, target, data, ...rest);
  };
  proto.deleteBuffer = function (b) { if (b) { counts.buffer_bytes -= sizes.get(b) ?? 0; sizes.delete(b); } return deleteBuffer.call(this, b); };
});

await page.goto(url);
await page.waitForFunction(() => window.wayfarer?.stats.ready_ms, null, { timeout: 240000 });
if (Number(cpuSlowdown) > 1) await (await page.context().newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: Number(cpuSlowdown) });

await page.evaluate(() => {
  const w = window.wayfarer, { THREE, renderer, camera, controls } = w, scene = w.model.parent, gl = renderer.getContext();
  renderer.setAnimationLoop(null);
  const draw = w.draw ?? (() => renderer.render(scene, camera));
  const pixel = new Uint8Array(4), finish = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
  const quantile = (list, q) => [...list].sort((a, b) => a - b)[Math.min(list.length - 1, Math.floor(list.length * q))];
  const round = v => +v.toFixed(2);
  window.pose = (position, target, near = 0.1) => {
    camera.position.set(...position); controls.target.set(...target); camera.up.set(0, 1, 0);
    camera.near = near; camera.far = 3000; camera.lookAt(...target); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  };
  window.measure = poses => {
    const submit = [], frame = [];
    let calls = 0, draws = 0;
    window.pose(...poses[0]); draw(); finish();
    for (const p of poses) {
      window.pose(...p);
      const c0 = window.glCounts.calls, d0 = window.glCounts.draws, t0 = performance.now();
      draw();
      const t1 = performance.now(); finish(); const t2 = performance.now();
      calls += window.glCounts.calls - c0 - 1; draws += window.glCounts.draws - d0;
      submit.push(t1 - t0); frame.push(t2 - t0);
    }
    return { poses: poses.length, submit_ms_p50: round(quantile(submit, 0.5)), submit_ms_p95: round(quantile(submit, 0.95)),
             frame_ms_p50: round(quantile(frame, 0.5)), frame_ms_p95: round(quantile(frame, 0.95)),
             gl_calls: Math.round(calls / poses.length), draw_submissions: Math.round(draws / poses.length),
             triangles: renderer.info.render.triangles };
  };
  window.still = (...p) => { window.pose(...p); draw(); return renderer.domElement.toDataURL('image/png'); };
  window.memory = () => { globalThis.gc?.(); const m = renderer.info.memory;
    return { geometries: m.geometries, textures: m.textures, programs: renderer.info.programs.length,
             buffer_mb: round(window.glCounts.buffer_bytes / 1e6), js_heap_mb: round(performance.memory.usedJSHeapSize / 1e6) }; };
  window.picks = () => {
    const r = renderer.domElement.getBoundingClientRect(), ids = [], ms = [];
    for (let j = 1; j < 12; j++) for (let i = 1; i < 16; i++) {
      const t0 = performance.now();
      ids.push(w.pickAt(r.left + r.width * i / 16, r.top + r.height * j / 12)?.id ?? null);
      ms.push(performance.now() - t0);
    }
    return { ids, pick_ms_p50: round(quantile(ms, 0.5)), pick_ms_p95: round(quantile(ms, 0.95)) };
  };
});

const range = (n, f) => Array.from({ length: n }, (_, i) => f(i / (n - 1)));
const orbit = (radius, target, from, to) => range(6, t => {
  const a = from + (to - from) * t;
  return [[target[0] + radius * Math.cos(a), target[1] + 0.35 * radius, target[2] + radius * Math.sin(a)], target];
});
const ENGINES = [-185, 0, 0], RINGS = await page.evaluate(() => {
  const w = window.wayfarer, b = new w.THREE.Box3();
  for (const r of w.records) if (/HABITAT/i.test(r.assembly)) for (const m of r.meshes) b.expandByObject(m);
  return b.getCenter(new w.THREE.Vector3()).toArray();
});
const STILLS = {
  orbital: [[330, 200, 380], [0, 0, 0], 0.5],
  distant: [[1500, 900, 1700], [0, 0, 0], 1],
  engines: [[-225, 14, 32], ENGINES],
  rings: [[RINGS[0] + 34, 22, 46], RINGS],
  hull_close: [[RINGS[0] + 26, 5, 9], [RINGS[0] + 20, 0, 0], 0.05],
  bow: [[235, 18, 30], [170, 0, 0]],
};
const WORKLOADS = {
  orbital_movement: orbit(520, [0, 0, 0], 0.4, 1.6),
  close_movement: orbit(45, RINGS, 0.2, 1.4),
  zoom: range(8, t => { const d = 700 * (12 / 700) ** t; return [[RINGS[0] + 0.6 * d, 0.35 * d + 4, 0.7 * d], RINGS]; }),
};

const result = { url, renderer: await page.evaluate(() => { const g = window.wayfarer.renderer.getContext(); return g.getParameter(g.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL ?? g.RENDERER); }),
                 viewport: [Number(width), Number(height)], cpu_slowdown: Number(cpuSlowdown), glb: await page.evaluate(() => window.wayfarer.build.glb_file),
                 ready_ms: await page.evaluate(() => window.wayfarer.stats.ready_ms), memory: {}, workloads: {}, picks: {} };
const save = (name, data) => writeFileSync(`${out}/${name}.png`, Buffer.from(data.split(',')[1], 'base64'));

result.memory.standard = await page.evaluate(() => { window.still([330, 200, 380], [0, 0, 0], 0.5); return window.memory(); });
for (const [name, poses] of Object.entries(WORKLOADS)) result.workloads[name] = await page.evaluate(p => window.measure(p), poses);
for (const [name, p] of Object.entries(STILLS)) {
  save(`standard_${name}`, await page.evaluate(p => window.still(...p), p));
  if (name !== 'distant') result.picks[name] = await page.evaluate(() => window.picks());
}

const chosen = result.picks.engines.ids.find(Boolean);
result.selected = chosen;
result.selection_ms = await page.evaluate(id => {
  const w = window.wayfarer, draw = w.draw ?? (() => w.renderer.render(w.model.parent, w.camera)), ms = [];
  window.pose([-225, 14, 32], [-185, 0, 0]);
  for (const next of [id, null, id]) { const t0 = performance.now(); w.select(next); draw(); ms.push(+(performance.now() - t0).toFixed(2)); }
  return ms;
}, chosen);
save('selected_engines', await page.evaluate(p => window.still(...p), STILLS.engines));
await page.evaluate(() => window.wayfarer.select(null));

for (const style of ['subsystem', 'engine', 'hybrid']) {
  await page.evaluate(s => window.wayfarer.update(x => { x.style = s; }), style);
  if (style === 'hybrid') await page.evaluate(id => window.wayfarer.select(id), chosen);
  result.workloads[`${style}_movement`] = await page.evaluate(p => window.measure(p), WORKLOADS.orbital_movement.slice(0, 4));
  save(`${style}_orbital`, await page.evaluate(p => window.still(...p), STILLS.orbital));
  save(`${style}_engines`, await page.evaluate(p => window.still(...p), STILLS.engines));
}
result.memory.after_styles = await page.evaluate(() => window.memory());
await page.evaluate(() => window.wayfarer.resetAppearance());
save('reset_orbital', await page.evaluate(p => window.still(...p), STILLS.orbital));
result.memory.after_reset = await page.evaluate(() => window.memory());
result.page_errors = pageErrors;
writeFileSync(`${out}/bench.json`, JSON.stringify(result, null, 1) + '\n');
const { picks, ...shown } = result;
console.log(JSON.stringify({ ...shown, picks: Object.fromEntries(Object.entries(picks).map(([k, v]) => [k, [v.pick_ms_p50, v.pick_ms_p95, v.ids.filter(Boolean).length]])) }, null, 1));
await browser.close();
