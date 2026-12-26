// Which WebGL calls and script a long step consists of: window.wfCalls.steps = [{at, ms, calls: {name: [count, ms]}}] for every step over 150 ms.
(() => {
  const steps = [];
  let now = {}, name;
  const of = WebGL2RenderingContext.prototype;
  for (const key of Object.getOwnPropertyNames(of)) {
    const how = Object.getOwnPropertyDescriptor(of, key);
    if (typeof how.value !== 'function') continue;
    of[key] = function (...a) {
      const began = performance.now();
      const got = how.value.apply(this, a);
      const sum = now[key] ??= [0, 0];
      sum[0]++; sum[1] += performance.now() - began;
      return got;
    };
  }
  const plain = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = f => plain(t => {
    now = {};
    const began = performance.now();
    f(t);
    const ms = performance.now() - began;
    if (ms > 150) steps.push({ at: Math.round(began), ms: Math.round(ms), calls: Object.fromEntries(Object.entries(now).filter(([, v]) => v[1] > 3).sort((a, b) => b[1][1] - a[1][1]).slice(0, 12).map(([k, v]) => [k, [v[0], Math.round(v[1])]])) });
  });
  window.wfCalls = { steps };
})();
