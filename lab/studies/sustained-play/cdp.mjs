import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
export const sleep = ms => new Promise(r => setTimeout(r, ms));
export const HERE = path.dirname(new URL(import.meta.url).pathname);
export async function browser({ port, cpus, size = '844,390' }) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'w291-'));
  const args = ['--headless=new', '--no-sandbox', '--no-first-run', '--disable-extensions', '--disable-component-update', '--disable-sync', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', `--window-size=${size}`, `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`, 'about:blank'];
  const exe = '/opt/pw-browsers/chromium';
  const p = cpus ? spawn('taskset', ['-c', cpus, exe, ...args], { stdio: 'ignore' }) : spawn(exe, args, { stdio: 'ignore' });
  let v; for (let i = 0; i < 100 && !v; i++) { await sleep(200); v = await fetch(`http://127.0.0.1:${port}/json/version`).then(r => r.json()).catch(() => null); }
  const ws = new WebSocket(v.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let id = 0; const waits = new Map(); const logs = [], api = {};
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) { const w = waits.get(d.id); waits.delete(d.id); d.error ? w[1](new Error(JSON.stringify(d.error))) : w[0](d.result); } else if (d.method === 'HeapProfiler.addHeapSnapshotChunk') api.onChunk?.(d.params.chunk); else if (d.method === 'Runtime.consoleAPICalled') logs.push([Date.now(), d.sessionId, d.params.args.map(a => a.value).join(' ')]); else if (d.method === 'Runtime.exceptionThrown') logs.push([Date.now(), d.sessionId, 'EXC ' + d.params.exceptionDetails.exception?.description]); };
  const send = (method, params = {}, sessionId) => new Promise((a, b) => { const i = ++id; waits.set(i, [a, b]); ws.send(JSON.stringify({ id: i, method, params, sessionId })); });
  const usage = () => usageOf(dir);
  async function tab(url, { shim = true, mobile } = {}) {
    const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
    const s = (m, q) => send(m, q, sessionId);
    await s('Runtime.enable'); await s('Page.enable');
    if (mobile) await s('Emulation.setDeviceMetricsOverride', { width: 844, height: 390, deviceScaleFactor: mobile, mobile: false });
    if (shim) await s('Page.addScriptToEvaluateOnNewDocument', { source: fs.readFileSync(path.join(HERE, 'shim.js'), 'utf8') });
    const js = async (x, wait = true) => { const r = await s('Runtime.evaluate', { expression: x, returnByValue: true, awaitPromise: wait }); if (r.exceptionDetails) throw new Error(x.slice(0, 80) + ' ' + JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value; };
    const front = () => send('Target.activateTarget', { targetId });
    const key = async (k, code, vk) => { await s('Input.dispatchKeyEvent', { type: 'keyDown', key: k, code, windowsVirtualKeyCode: vk }); await sleep(40); await s('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code, windowsVirtualKeyCode: vk }); };
    if (url) { await front(); await s('Page.navigate', { url }); }
    const until = async (x, sec = 120) => { for (const end = Date.now() + sec * 1000; Date.now() < end; await sleep(250)) if (await js(x).catch(() => 0)) return true; throw new Error('timeout ' + x + ' ' + JSON.stringify(logs.slice(-5))); };
    const idle = q => js(`(window.wfIdle(JSON.stringify({now: performance.now(), ...${JSON.stringify(q)}})), JSON.parse(window.wfIdleAnswer))`);
    return { targetId, sessionId, s, js, front, key, until, idle };
  }
  return Object.assign(api, { send, tab, logs, usage, dir, close: async () => { await send('Browser.close').catch(() => {}); await sleep(500); try { p.kill(); } catch { } fs.rmSync(dir, { recursive: true, force: true }); } });
}
export function usageOf(dir) {
  const P = {}; for (const pid of fs.readdirSync('/proc').filter(d => /^\d+$/.test(d))) try { P[pid] = { c: fs.readFileSync(`/proc/${pid}/cmdline`, 'utf8'), s: fs.readFileSync(`/proc/${pid}/stat`, 'utf8').split(') ').pop().split(' ') }; } catch { }
  const ours = new Set(Object.keys(P).filter(p => P[p].c.includes(dir))); for (let g = 1; g;) { g = 0; for (const p in P) if (!ours.has(p) && ours.has(P[p].s[1])) { ours.add(p); g = 1; } }
  const o = { t: Date.now(), cpu: {}, wake: {}, pss: {} };
  for (const p of ours) { const k = (P[p].c.match(/--type=([a-z-]+)/)?.[1] || 'browser') + (/AudioService/.test(P[p].c) ? '-audio' : ''); o.cpu[k] = (o.cpu[k] || 0) + (+P[p].s[11] + +P[p].s[12]) / 100;
    try { for (const t of fs.readdirSync(`/proc/${p}/task`)) o.wake[k] = (o.wake[k] || 0) + +fs.readFileSync(`/proc/${p}/task/${t}/status`, 'utf8').match(/^voluntary_ctxt_switches:\s+(\d+)/m)[1]; } catch { }
    try { o.pss[k] = (o.pss[k] || 0) + +fs.readFileSync(`/proc/${p}/smaps_rollup`, 'utf8').match(/^Pss:\s+(\d+)/m)[1] / 1024; } catch { } }
  return o;
}
export const rate = (a, b) => { const s = (b.t - a.t) / 1000, r = {}; for (const f of ['cpu', 'wake']) { r[f] = {}; let all = 0; for (const k in b[f]) { const v = (b[f][k] - (a[f][k] || 0)) / s; r[f][k] = +v.toFixed(3); all += v; } r[f].all = +all.toFixed(3); } r.pss = Object.fromEntries(Object.entries(b.pss).map(([k, v]) => [k, Math.round(v)])); r.s = +s.toFixed(1); return r; };
