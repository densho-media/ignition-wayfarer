// Watches one game page from inside: frames, presses and the game's own messages, and can hold back the drawing or add fixed work.
// It wraps the browser's own functions before the game loads, so any build can be measured unchanged.
(() => {
  const P = window.wfProbe = { frames: [], lines: [], errors: [], touches: [], answered: [], draws: 0, programs: 0, holdDrawing: false, extraWorkMs: 0, wakes: 0 };
  const KEPT = 6000;
  const ask = requestAnimationFrame.bind(window);
  let drawsBefore = 0;
  window.requestAnimationFrame = step => ask(t => {
    const began = performance.now();
    step(t);
    for (const end = performance.now() + P.extraWorkMs; performance.now() < end;);
    const ended = performance.now();
    P.frames.push([began, ended, P.draws - drawsBefore, P.programs]);
    drawsBefore = P.draws;
    for (const at of P.touches.splice(0)) P.answered.push([at, ended]);
    if (P.frames.length > KEPT) P.frames.splice(0, KEPT / 2);
  });
  const { setTimeout: later, setInterval: every } = window;
  window.setTimeout = (f, ...rest) => later(typeof f === 'function' ? (...a) => { P.wakes++; f(...a); } : f, ...rest);
  window.setInterval = (f, ...rest) => every(typeof f === 'function' ? (...a) => { P.wakes++; f(...a); } : f, ...rest);
  for (const kind of ['touchstart', 'pointerdown']) addEventListener(kind, e => { if (e.target?.id === 'canvas' && kind === 'touchstart') P.touches.push(performance.now()); }, true);
  const say = console.log.bind(console), complain = console.error.bind(console);
  console.log = (...a) => { const text = String(a[0]); if (/^(WF_|T3)/.test(text)) P.lines.push([performance.now(), text.slice(0, 2500)]); say(...a); };
  console.error = (...a) => { P.errors.push([performance.now(), String(a[0]?.stack || a[0]).slice(0, 500)]); complain(...a); };
  addEventListener('error', e => P.errors.push([performance.now(), 'PAGE ' + String(e.error?.stack || e.message).slice(0, 700)]));
  addEventListener('unhandledrejection', e => P.errors.push([performance.now(), 'PAGE ' + String(e.reason?.stack || e.reason).slice(0, 700)]));
  const GL = WebGL2RenderingContext.prototype;
  for (const name of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced', 'drawRangeElements']) {
    const draw = GL[name];
    GL[name] = function (...a) { P.draws++; if (!P.holdDrawing) draw.apply(this, a); };
  }
  const make = GL.createProgram;
  GL.createProgram = function () { P.programs++; return make.call(this); };

  const at = (sorted, share) => sorted.length ? +sorted[Math.min(sorted.length - 1, Math.floor(share * sorted.length))].toFixed(1) : null;
  P.spread = (from, to = Infinity) => {
    const f = P.frames.filter(x => x[0] >= from && x[0] <= to);
    const step = f.map(x => x[1] - x[0]).sort((a, b) => a - b), gap = f.slice(1).map((x, i) => x[0] - f[i][0]).sort((a, b) => a - b);
    const mean = v => v.length ? +(v.reduce((a, b) => a + b, 0) / v.length).toFixed(1) : null;
    return { frames: f.length, gap: { mean: mean(gap), p50: at(gap, .5), p95: at(gap, .95), p99: at(gap, .99), longest: at(gap, 1) },
      step: { mean: mean(step), p50: at(step, .5), p95: at(step, .95), p99: at(step, .99), longest: at(step, 1) }, draws: f.length ? f[f.length - 1][2] : 0 };
  };
  P.said = (start, since = 0) => P.lines.find(l => l[0] > since && l[1].startsWith(start))?.[0];
  P.button = id => (window.wayfarerTouch?.buttons || []).find(b => b[0] === id && b[2][2] > 0)?.[2];
  P.panel = start => (window.wayfarerTouch?.panel || []).find(p => String(p[0]).startsWith(start) && p[1][2] > 0 && p[1][0] + p[1][1] > 0)?.[1];
  let finger = 40;
  const send = (kind, id, x, y) => {
    const canvas = document.getElementById('canvas'), touch = new Touch({ identifier: id, target: canvas, clientX: x, clientY: y, pageX: x, pageY: y });
    const down = kind === 'touchend' ? [] : [touch];
    canvas.dispatchEvent(new TouchEvent(kind, { bubbles: true, cancelable: true, touches: down, targetTouches: down, changedTouches: [touch] }));
  };
  P.drag = (x, y, dx, dy, ms) => new Promise(done => {
    const id = finger++, began = performance.now();
    send('touchstart', id, x, y);
    const move = () => {
      const share = Math.min(1, (performance.now() - began) / ms);
      send(share < 1 ? 'touchmove' : 'touchend', id, x + dx * share, y + dy * share);
      if (share < 1) later(move, 16); else done();
    };
    later(move, 16);
  });
  P.tap = ([x, y, w, h]) => P.drag(x + w / 2, y + h / 2, 0, 0, 60);
})();
