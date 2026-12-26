// Which shader programs the first picture needs: node programs.mjs <site> <hash> <out>
import fs from 'node:fs'; import { open, sleep } from './lib.mjs';
const [site, hash, out, ...args] = process.argv.slice(2), g = await open({ site, args, ledger: false });
await g.page.addInitScript(() => { window.wfPrograms = []; const P = WebGL2RenderingContext.prototype, src = new WeakMap(), of = new WeakMap(), used = new Map(); let cur = null;
  const s = P.shaderSource; P.shaderSource = function (h, t) { src.set(h, t); return s.call(this, h, t); };
  const a = P.attachShader; P.attachShader = function (p, h) { (of.get(p) || of.set(p, []).get(p)).push(src.get(h)); return a.call(this, p, h); };
  const l = P.linkProgram; P.linkProgram = function (p) { const e = { t: performance.now(), src: of.get(p), draws: 0 }; used.set(p, e); window.wfPrograms.push(e); return l.call(this, p); };
  const u = P.useProgram; P.useProgram = function (p) { cur = used.get(p); return u.call(this, p); };
  for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) { const o = P[k]; P[k] = function (...x) { if (cur) cur.draws++; return o.apply(this, x); }; } });
await g.go(hash); await sleep(1500);
const all = await g.ask(() => window.wfPrograms); fs.writeFileSync(out, JSON.stringify(all)); console.log(all.length, 'drawn with', all.filter(p => p.draws).length); await g.close();
