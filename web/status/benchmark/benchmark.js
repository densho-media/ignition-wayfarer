// #145 Status › Benchmark: an opt-in run of First Look, the walk, EVA and the helm on this device, one local JSON per device.
(() => {
  const SCHEMA = 'wf-browser-benchmark/1';
  const WARM_UP_S = 4;
  const CONTROL_TIMEOUT_S = 300;
  const POLL_MS = 250;
  const INSTALL_POLL_MS = 5;
  const FRAME_OPEN_TIMEOUT_MS = 30000;
  const MIN_MEASURED_SHARE = 0.9;
  const FIRST_LOOK_TURN_MS = 80;
  const FIRST_LOOK_ZOOM_EVERY = 25;
  const KEPT_STORAGE = /^wayfarer/i;
  const SESSION_KEY = 'wayfarerSession';
  const EXPERIENCES = {
    firstlook: { name: 'First Look', page: 'explore/' },
    interior: { name: 'Walk', hash: '#interior' },
    exterior: { name: 'EVA', hash: '#exterior-walkway' },
    helm: { name: 'Helm', hash: '#helm' },
  };

  const $ = (id) => document.getElementById(id);
  const ui = {
    run: $('run'), cancel: $('cancel'), stageCancel: $('stage-cancel'), options: $('options'), compare: $('compare'), extended: $('extended'),
    label: $('label'), progress: $('progress'), bar: $('bar'), now: $('now'), result: $('result'), stage: $('stage'), stageNow: $('stage-now'),
    frame: $('frame'),
  };
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const el = (tag, attrs = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) k === 'class' ? (e.className = v) : e.setAttribute(k, v);
    for (const k of kids.flat()) e.append(k instanceof Node ? k : String(k));
    return e;
  };
  const NA = 'n/a';
  const num = (x, unit, digits = 1) => (x == null || !isFinite(x) ? NA : `${(+x).toFixed(digits)}${unit}`);
  const mb = (bytes) => (bytes == null ? NA : `${(bytes / 1e6).toFixed(1)} MB`);

  function plan(options) {
    const steps = [
      { experience: 'firstlook', seconds: 20, purpose: 'first' },
      { experience: 'interior', graphics: 'auto', seconds: 30, purpose: 'first' },
      { experience: 'exterior', graphics: 'auto', seconds: 30, purpose: 'first' },
      { experience: 'helm', graphics: 'auto', seconds: 30, purpose: 'first' },
    ];
    if (options.compare) for (const graphics of ['high', 'medium', 'low']) steps.push({ experience: 'interior', graphics, seconds: 20, purpose: 'compare' });
    steps.push({ experience: 'firstlook', seconds: 10, purpose: 'again' });
    if (options.extended) steps.push({ experience: 'interior', graphics: 'auto', seconds: 600, purpose: 'stability' });
    return steps;
  }

  const stepName = (s) => `${EXPERIENCES[s.experience].name}${s.graphics ? ` · ${s.graphics[0].toUpperCase()}${s.graphics.slice(1)}` : ''}`
    + (s.purpose === 'again' ? ' · again' : s.purpose === 'stability' ? ' · ten minutes' : '');
  const planSeconds = (steps) => steps.reduce((t, s) => t + s.seconds + WARM_UP_S, 0);

  function describePlan() {
    const steps = plan(readOptions());
    const minutes = Math.max(1, Math.round(planSeconds(steps) / 60));
    $('plan').textContent = `${steps.length} steps, about ${minutes} min plus loading. Nothing loads or runs until you press Run; `
      + 'nothing is sent anywhere: the result stays on this device until you save it.';
  }

  const readOptions = () => ({ compare: ui.compare.checked, extended: ui.extended.checked, label: ui.label.value.trim() });

  function snapshotStorage() {
    const pick = (store) => {
      const kept = {};
      try { for (let i = 0; i < store.length; i++) { const k = store.key(i); if (KEPT_STORAGE.test(k)) kept[k] = store.getItem(k); } } catch (e) { return null; }
      return kept;
    };
    return { local: pick(localStorage), session: pick(sessionStorage) };
  }

  function restoreStorage(saved) {
    const put = (store, kept) => {
      if (!kept) return;
      try {
        for (const k of Object.keys(store).filter((key) => KEPT_STORAGE.test(key) && !(key in kept))) store.removeItem(k);
        for (const [k, v] of Object.entries(kept)) if (store.getItem(k) !== v) store.setItem(k, v);
      } catch (e) { return; }
    };
    put(localStorage, saved.local);
    put(sessionStorage, saved.session);
  }

  let probeSource = null;
  async function loadProbe() {
    if (probeSource) return probeSource;
    const response = await fetch('probe.js', { cache: 'no-cache' });
    if (!response.ok) throw new Error(`probe.js: HTTP ${response.status}`);
    probeSource = await response.text();
    (0, eval)(probeSource);
    return probeSource;
  }

  function stepUrl(root, play, step) {
    const exp = EXPERIENCES[step.experience];
    if (exp.page) return root + exp.page;
    if (!play) throw new Error('the interactive build is not part of this release');
    const args = ['--', '--touch-probe', `--graphics=${step.graphics}`, '--benchmark'];
    return `${root}play/${play.entry}?${args.map((a) => `arg=${a}`).join('&')}${exp.hash}`;
  }

  function emptyFrame() {
    const fresh = document.createElement('iframe');
    for (const name of ['id', 'title', 'allow']) if (ui.frame.hasAttribute(name)) fresh.setAttribute(name, ui.frame.getAttribute(name));
    ui.frame.replaceWith(fresh);
    ui.frame = fresh;
    return fresh;
  }

  function openInFrame(url, experience) {
    const frame = emptyFrame();
    return new Promise((resolve, reject) => {
      const started = performance.now();
      const target = url.split('#')[0];
      frame.src = url;
      const tryInstall = () => {
        let child = null;
        try { child = frame.contentWindow; } catch (e) { child = null; }
        const opened = child && child.location && child.location.href.split('#')[0] === target && child.document;
        if (opened) {
          child.eval(probeSource);
          const diag = child.wfDiag;
          const state = diag.install(child, experience);
          resolve(measuredPage(frame, child, diag, state));
          return;
        }
        if (performance.now() - started > FRAME_OPEN_TIMEOUT_MS) { reject(new Error('the page did not open in the frame')); return; }
        setTimeout(tryInstall, INSTALL_POLL_MS);
      };
      tryInstall();
    });
  }

  function measuredPage(frame, child, diag, state) {
    const present = () => {
      try { return ui.frame === frame && child.__wfDiagState === state; } catch (e) { return false; }
    };
    const where = () => { try { return child.location.pathname + child.location.hash; } catch (e) { return 'another page'; } };
    const ensurePresent = () => { if (!present()) throw new Error(`the measured page was replaced during the step (the frame now shows ${where()}); nothing from it is kept`); };
    return {
      child, state, present,
      mark: (name) => { ensurePresent(); diag.mark(child, name); },
      snapshot: (extra) => { ensurePresent(); return diag.snapshot(child, extra); },
      stop: () => { if (present()) diag.stop(child); },
    };
  }

  function turnFirstLook(child, state) {
    const canvas = child.document.getElementById('view');
    if (!canvas) return () => {};
    let ticks = 0;
    const press = (key) => canvas.dispatchEvent(new child.KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
    const timer = setInterval(() => {
      if (state.cancelled) return;
      ticks++;
      press('ArrowLeft');
      if (ticks % FIRST_LOOK_ZOOM_EVERY === 0) press(Math.floor(ticks / FIRST_LOOK_ZOOM_EVERY) % 4 < 2 ? '+' : '-');
    }, FIRST_LOOK_TURN_MS);
    return () => clearInterval(timer);
  }

  async function runStep(step, index, total, ctx) {
    const say = (text) => { ui.stageNow.textContent = `${index + 1}/${total} ${stepName(step)}: ${text}`; ui.now.textContent = ui.stageNow.textContent; };
    if (step.experience !== 'firstlook') { try { sessionStorage.removeItem(SESSION_KEY); } catch (e) { /* storage blocked */ } }
    say('loading…');
    const page = await openInFrame(stepUrl(ctx.root, ctx.play, step), step.experience);
    const { child, state } = page;
    const outcome = { reached_control: false, cancelled: false, failure: null, hidden_while_measuring: false };
    const opened = Date.now();
    for (;;) {
      if (ctx.cancelled) { outcome.cancelled = true; break; }
      if (!page.present()) break;
      const at = state.milestonesMs;
      if (at.failed != null) { outcome.failure = (child.wayfarerPlay && child.wayfarerPlay.error) || (child.wayfarerExplore && String(child.wayfarerExplore.error)) || 'the experience failed to start'; break; }
      if (at.control != null) { outcome.reached_control = true; break; }
      const waited = (Date.now() - opened) / 1000;
      if (waited > CONTROL_TIMEOUT_S) { outcome.failure = `not ready after ${CONTROL_TIMEOUT_S} s` + (state.blockedBy ? ` (waiting on ${state.blockedBy})` : ''); break; }
      say(`loading… ${Math.round(waited)} s`);
      await wait(POLL_MS);
    }
    if (outcome.reached_control) {
      for (let s = WARM_UP_S; s > 0 && !ctx.cancelled && page.present(); s--) { say(`ready, measuring in ${s} s`); await wait(1000); }
      page.mark('measure_start');
      const stopMotion = step.experience === 'firstlook' ? turnFirstLook(child, ctx) : () => {};
      const onVisibility = () => { if (document.hidden) outcome.hidden_while_measuring = true; };
      document.addEventListener('visibilitychange', onVisibility);
      const end = Date.now() + step.seconds * 1000;
      while (!ctx.cancelled && Date.now() < end && page.present()) {
        const left = Math.ceil((end - Date.now()) / 1000);
        say(`measuring, ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')} left`);
        ui.bar.value = (ctx.doneSeconds + step.seconds - left) / ctx.totalSeconds;
        await wait(POLL_MS);
      }
      stopMotion();
      document.removeEventListener('visibilitychange', onVisibility);
      page.mark('measure_end');
      outcome.cancelled = ctx.cancelled;
    }
    const record = await page.snapshot({
      tool: 'benchmark',
      label: ctx.options.label,
      emulated: !!navigator.webdriver,
      settings: { step: index + 1, purpose: step.purpose, graphics_requested: step.graphics || null, seconds: step.seconds, warm_up_s: WARM_UP_S,
        frame: 'iframe', benchmark_input: step.experience !== 'firstlook', ...outcome },
    });
    page.stop();
    emptyFrame();
    const verdict = judge(step, record);
    Object.assign(record.settings, verdict);
    return record;
  }

  function judge(step, record) {
    const s = record.settings;
    const measuredS = record.frames.window_s;
    const reason = s.failure ? `failed: ${s.failure}`
      : s.cancelled ? 'cancelled'
      : !s.reached_control ? 'never ready'
      : s.hidden_while_measuring ? 'page hidden while measuring'
      : !record.frames.measured ? 'no frames measured'
      : measuredS < step.seconds * MIN_MEASURED_SHARE ? `measured ${measuredS} of ${step.seconds} s`
      : null;
    return { valid: !reason, invalid_reason: reason };
  }

  async function siteFacts(root) {
    const get = async (rel) => { try { const r = await fetch(root + rel, { cache: 'no-store' }); return r.ok ? r.json() : null; } catch (e) { return null; } };
    const [release, play] = await Promise.all([get('release.json'), get('play/play.json')]);
    return { release, play };
  }

  function unavailable(steps) {
    const missing = new Set(['GPU memory', 'device temperature and throttling state']);
    const any = (fn) => steps.some((s) => fn(s));
    if (!any((s) => s.memory.js_heap_used_peak)) missing.add('JavaScript heap (this browser does not report it)');
    if (!any((s) => s.memory.wasm_heap_peak)) missing.add('engine (WebAssembly) memory');
    if (!any((s) => s.bytes.sizes_reported)) missing.add('transfer sizes (this browser does not report them)');
    if (!any((s) => s.frames.drift)) missing.add('drift (no step lasted two full ten-second windows)');
    missing.add('whole-tab memory (not exposed to a web page)');
    return [...missing];
  }

  function summaryRow(step, record) {
    const s = record.settings;
    const m = (s.valid && record.frames.measured) || {};
    const t = record.timeline_ms;
    return {
      step: stepName(step), experience: record.experience, graphics: s.graphics_requested, evidence_class: record.evidence_class, cache: record.cache,
      ready_s: t.control != null ? +(t.control / 1000).toFixed(2) : null, transfer_before_ready_bytes: record.bytes.sizes_reported ? record.bytes.transfer_before_control : null,
      p50_ms: m.p50_ms ?? null, p95_ms: m.p95_ms ?? null, p99_ms: m.p99_ms ?? null, fps_mean: m.fps_mean ?? null,
      drift_p95_ratio: s.valid && record.frames.drift ? record.frames.drift.p95_ratio : null,
      wasm_heap_peak_bytes: record.memory.wasm_heap_peak, js_heap_used_peak_bytes: record.memory.js_heap_used_peak,
      valid: s.valid,
      result: s.valid ? 'measured' : `not valid: ${s.invalid_reason}`,
    };
  }

  function fileName(report) {
    const slug = (report.label || 'device').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'device';
    const status = report.status === 'complete' ? '' : `_${report.status.toUpperCase()}`;
    return `wayfarer-benchmark_${slug}_${report.evidence_class}${status}_${report.recorded.replace(/[:.]/g, '-')}.json`;
  }

  function showResult(report) {
    const head = ['Step', 'Cache', 'Ready', 'Before ready', 'Frame p50 / p95 / p99', 'Drift p95', 'Engine memory', 'Result'];
    const rows = report.summary.map((r) => el('tr', {}, el('th', { scope: 'row' }, r.step), el('td', {}, r.cache), el('td', {}, num(r.ready_s, ' s')),
      el('td', {}, mb(r.transfer_before_ready_bytes)), el('td', {}, `${num(r.p50_ms, '')} / ${num(r.p95_ms, '')} / ${num(r.p99_ms, ' ms')}`),
      el('td', {}, r.drift_p95_ratio == null ? NA : `${r.drift_p95_ratio}×`), el('td', {}, mb(r.wasm_heap_peak_bytes)), el('td', {}, r.result)));
    const json = JSON.stringify(report, null, 1);
    const blob = new Blob([json], { type: 'application/json' });
    const save = el('a', { class: 'button', href: URL.createObjectURL(blob), download: fileName(report) }, 'Download JSON');
    const copy = el('button', { type: 'button', class: 'secondary' }, 'Copy JSON');
    copy.addEventListener('click', () => navigator.clipboard.writeText(json).then(() => { copy.textContent = 'Copied'; }, () => { copy.textContent = 'Copy refused'; }));
    const actions = el('div', { class: 'actions' }, save, copy);
    const file = typeof File === 'function' ? new File([json], fileName(report), { type: 'application/json' }) : null;
    if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
      const share = el('button', { type: 'button', class: 'secondary' }, 'Share…');
      share.addEventListener('click', () => navigator.share({ files: [file], title: fileName(report) }).catch(() => null));
      actions.append(share);
    }
    const cls = report.evidence_class;
    const kind = cls === 'NONE' ? 'No step measured validly: this file is no performance evidence.'
      : cls === 'HW' ? 'HW: measured on this device\'s graphics processor.' : `${cls}: not a real-device result (${cls.includes('SW') ? 'the browser draws in software' : 'an automated or emulated browser'}).`;
    const incomplete = report.status === 'complete' ? []
      : [el('p', { class: 'note' }, `${report.status[0].toUpperCase()}${report.status.slice(1)}: ${report.valid_steps} of ${report.planned_steps} planned steps measured validly. `
        + 'Only those rows carry frame times; the file is marked ' + report.status + ' and is not a complete device result.')];
    ui.result.replaceChildren(
      el('h2', {}, report.status === 'complete' ? 'Result' : `Result (${report.status})`),
      ...incomplete,
      el('p', { class: 'note' }, `${kind} Revision ${report.build.git_revision ? report.build.git_revision.slice(0, 7) : NA}. Not available here: ${report.unavailable.join('; ')}.`),
      el('div', { class: 'scroll', tabindex: '0' }, el('table', {}, el('thead', {}, el('tr', {}, head.map((h) => el('th', { scope: 'col' }, h)))), el('tbody', {}, rows))),
      actions,
    );
    window.wayfarerBenchmark.report = report;
  }

  async function enterFullScreen() {
    try { await (ui.stage.requestFullscreen ? ui.stage.requestFullscreen({ navigationUI: 'hide' }) : ui.stage.webkitRequestFullscreen()); return true; } catch (e) { return false; }
  }

  function setRunning(running) {
    ui.run.hidden = running;
    ui.cancel.hidden = !running;
    ui.options.querySelectorAll('input').forEach((i) => { i.disabled = running; });
    ui.progress.hidden = !running;
    ui.stage.hidden = !running;
    window.wayfarerBenchmark.state = running ? 'running' : 'idle';
  }

  async function run() {
    const options = readOptions();
    const steps = plan(options);
    const ctx = { options, cancelled: false, doneSeconds: 0, totalSeconds: planSeconds(steps), root: window.wfDiag ? window.wfDiag.siteRoot(window) : null };
    window.wayfarerBenchmark.ctx = ctx;
    const saved = snapshotStorage();
    ui.result.replaceChildren();
    setRunning(true);
    const fullScreen = await enterFullScreen();
    const records = [];
    let status = 'complete', failure = null;
    try {
      await loadProbe();
      ctx.root = window.wfDiag.siteRoot(window);
      const facts = await siteFacts(ctx.root);
      ctx.play = facts.play;
      ctx.release = facts.release;
      for (const [index, step] of steps.entries()) {
        if (ctx.cancelled) break;
        try {
          records.push({ step, record: await runStep(step, index, steps.length, ctx) });
        } catch (e) {
          records.push({ step, error: String(e && e.message || e) });
        }
        ctx.doneSeconds += step.seconds + WARM_UP_S;
        ui.bar.value = ctx.doneSeconds / ctx.totalSeconds;
      }
    } catch (e) {
      status = 'failed';
      failure = String(e && e.message || e);
    } finally {
      emptyFrame();
      restoreStorage(saved);
      if (document.fullscreenElement && document.exitFullscreen) await document.exitFullscreen().catch(() => null);
      setRunning(false);
    }
    const measured = records.filter((r) => r.record);
    const valid = measured.filter((r) => r.record.settings.valid);
    if (status !== 'failed') status = ctx.cancelled ? 'cancelled' : valid.length === steps.length ? 'complete' : 'incomplete';
    const classes = [...new Set(valid.map((r) => r.record.evidence_class))];
    const release = ctx.release || {};
    const report = {
      schema: SCHEMA,
      recorded: new Date().toISOString(),
      label: options.label,
      status,
      failure,
      evidence_class: classes.length ? classes.join('/') : 'NONE',
      planned_steps: steps.length,
      valid_steps: valid.length,
      build: { release: release.release || null, git_revision: release.git_revision || null, built_utc: release.built_utc || null,
        model_identity: (release.model && release.model.identity && release.model.identity.id) || null },
      options: { compare: options.compare, extended: options.extended, full_screen: fullScreen, warm_up_s: WARM_UP_S },
      device: measured.length ? measured[0].record.device : null,
      summary: records.map((r) => (r.record ? summaryRow(r.step, r.record) : { step: stepName(r.step), valid: false, result: `not valid: failed: ${r.error}` })),
      unavailable: unavailable(measured.map((r) => r.record)),
      steps: records.map((r) => r.record || { experience: r.step.experience, error: r.error }),
    };
    showResult(report);
    return report;
  }

  function cancel() {
    const ctx = window.wayfarerBenchmark.ctx;
    if (ctx) ctx.cancelled = true;
    ui.now.textContent = 'Cancelling…';
  }

  window.wayfarerBenchmark = { state: 'idle', plan, run, cancel, report: null, ctx: null };
  ui.run.addEventListener('click', () => { run(); });
  ui.cancel.addEventListener('click', cancel);
  ui.stageCancel.addEventListener('click', cancel);
  ui.compare.addEventListener('change', describePlan);
  ui.extended.addEventListener('change', describePlan);
  describePlan();
})();
