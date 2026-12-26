(() => {
  const c = window.wfCount = { raf: 0, gaps: [], timeout: 0, interval: 0, draws: 0, gl: 0, store: 0, store_chars: 0, events: [], clock: [], audio: [], visible_ms: 0, noDraw: location.search.includes('nodraw') };
  const now = () => performance.now(); let last = 0;
  const raf = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = f => raf(t => { c.raf++; const n = now(); if (t !== last) { if (last) c.gaps.push(+(t - last).toFixed(1)); last = t; } if (c.gaps.length > 60000) c.gaps.splice(0, 20000); f(t); c.busy = (c.busy || 0) + now() - n; });
  const st = window.setTimeout.bind(window), si = window.setInterval.bind(window);
  window.setTimeout = (f, d, ...a) => st(typeof f === 'function' ? (...b) => { c.timeout++; f(...b); } : f, d, ...a);
  window.setInterval = (f, d, ...a) => si(typeof f === 'function' ? (...b) => { c.interval++; f(...b); } : f, d, ...a);
  for (const e of ['visibilitychange', 'freeze', 'resume']) document.addEventListener(e, () => { c.events.push([e, document.visibilityState, +now().toFixed(1), Date.now()]); if (!document.hidden) last = 0; }, true);
  for (const e of ['pageshow', 'pagehide', 'focus', 'blur']) window.addEventListener(e, () => c.events.push([e, document.visibilityState, +now().toFixed(1), Date.now()]), true);
  for (const K of [window.WebGL2RenderingContext, window.WebGLRenderingContext]) if (K) { const G = K.prototype;
    for (const n of Object.getOwnPropertyNames(G)) { const d = Object.getOwnPropertyDescriptor(G, n); if (typeof d.value !== 'function' || n === 'constructor') continue; const f = d.value, draw = /^draw(Arrays|Elements|Range)/.test(n);
      if (draw) G[n] = function (...a) { c.draws++; c.gl++; if (!c.noDraw) return f.apply(this, a); }; } }
  const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { c.store++; c.store_chars += String(v).length; return set.call(this, k, v); };
  let session; Object.defineProperty(window, 'wayfarerSession', { get: () => session, set: v => { session = v; const s = typeof v === 'string' ? JSON.parse(v) : v; if (s) c.clock.push([+now().toFixed(1), Date.now(), s.clock_s, s.flight?.met_s, s.flight?.lag_ticks]); }, configurable: true });
  const A = window.AudioContext; if (A) window.AudioContext = class extends A { constructor(...a) { super(...a); c.audio.push(this); } };
})();
