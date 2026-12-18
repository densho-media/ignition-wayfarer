(function () {
  if (window.wfDiagHarness) { window.wfDiagHarness.show(); return; }
  (0, eval)(PROBE_SRC);

  const HARNESS_VERSION = '2';
  const WARM_UP_S = 6;
  const CONTROL_TIMEOUT_S = 600;
  const POLL_MS = 250;
  const INSTALL_POLL_MS = 5;
  const EXPERIENCES = {
    firstlook: { page: 'explore/', name: 'First look (3-D ship view)', task: 'Turn the ship slowly with one finger (or drag); pinch or scroll to zoom now and then.' },
    interior: { hash: '#interior', name: 'Explore Interior (walk)', task: 'Walk: hold the left stick (or your forward key) and keep walking; turn when you reach a wall.' },
    exterior: { hash: '#exterior', name: 'Explore Exterior (EVA)', task: 'Look around slowly with the right stick (or drag) and thrust a little now and then.' },
    helm: { hash: '#helm', name: 'Fly the ship (helm)', task: 'Leave the ship flying; tap Warp + once, then just watch.' },
  };
  const DURATIONS_S = [60, 180, 300, 600];
  const GRAPHICS_SETTINGS = [['', 'As saved in the game (default)'], ['auto', 'Pin Auto'], ['high', 'Pin High'], ['medium', 'Pin Medium'], ['low', 'Pin Low']];

  const css = (el, style) => { Object.assign(el.style, style); return el; };
  const make = (tag, props, style) => css(Object.assign(document.createElement(tag), props || {}), style || {});
  const fmt = (x, unit, digits = 1) => (x == null ? 'n/a' : `${(+x).toFixed(digits)} ${unit}`);
  const mb = (bytesCount) => (bytesCount == null ? 'n/a' : `${(bytesCount / 1e6).toFixed(1)} MB`);

  const panel = make('div', { id: 'wf-diag-panel' }, {
    position: 'fixed', inset: '0', zIndex: 2147483646, background: '#0b0f14', color: '#e8eef4', font: '15px/1.4 system-ui, sans-serif',
    overflow: 'auto', padding: '16px',
  });
  const stage = make('div', { id: 'wf-diag-stage' }, { position: 'fixed', inset: '0', zIndex: 2147483645, background: '#000', display: 'none' });
  const frame = make('iframe', { title: 'Wayfarer experience under measurement', allow: 'fullscreen; autoplay; gamepad' }, { border: '0', width: '100%', height: '100%', display: 'block' });
  const pill = make('div', { role: 'status' }, {
    position: 'fixed', top: '4px', left: '50%', transform: 'translateX(-50%)', zIndex: 2147483647, background: 'rgba(11,15,20,.82)', color: '#e8eef4',
    font: '12px/1.3 system-ui, sans-serif', padding: '4px 10px', borderRadius: '12px', display: 'none', maxWidth: '70vw', textAlign: 'center',
  });
  const stopButton = make('button', { type: 'button', textContent: 'Stop' }, { marginLeft: '8px', font: 'inherit', padding: '2px 8px' });
  const pillText = make('span');
  pill.append(pillText, stopButton);
  stage.append(frame);
  document.body.append(stage, pill, panel);

  const field = (labelText, input) => {
    const label = make('label', {}, { display: 'block', margin: '10px 0' });
    label.append(make('span', { textContent: labelText }, { display: 'block', fontWeight: '600' }), input);
    return label;
  };
  const select = (options) => {
    const s = make('select', {}, { font: 'inherit', padding: '6px', marginTop: '4px', maxWidth: '100%' });
    for (const [value, text] of options) s.append(make('option', { value, textContent: text }));
    return s;
  };
  const experienceInput = select(Object.entries(EXPERIENCES).map(([k, v]) => [k, v.name]));
  const durationInput = select(DURATIONS_S.map((s) => [String(s), `${s / 60} min`]));
  const graphicsInput = select(GRAPHICS_SETTINGS);
  const classInput = select([['HW', 'Real device (HW)'], ['EMU', 'Emulated device or devtools device mode (EMU)']]);
  const probeInput = make('input', { type: 'checkbox', checked: true });
  const labelInput = make('input', { type: 'text', placeholder: 'e.g. Pixel 7, Chrome 131, battery 80 %' }, { font: 'inherit', padding: '6px', width: '100%', marginTop: '4px' });
  const notesInput = make('input', { type: 'text', placeholder: 'optional: charger, power saving, other tabs' }, { font: 'inherit', padding: '6px', width: '100%', marginTop: '4px' });
  const startButton = make('button', { type: 'button', textContent: 'Start measurement' }, { font: 'inherit', padding: '10px 16px', marginTop: '8px' });
  const closeButton = make('button', { type: 'button', textContent: 'Close' }, { font: 'inherit', padding: '10px 16px', margin: '8px 0 0 8px' });
  const output = make('div', { role: 'status' }, { marginTop: '16px' });
  const probeLabel = make('label', {}, { display: 'block', margin: '10px 0' });
  probeLabel.append(probeInput, document.createTextNode(' Read the touch state (--touch-probe): exact time to control; costs a little frame time'));
  panel.append(
    make('h2', { textContent: 'Wayfarer device diagnostics' }, { margin: '0 0 4px', fontSize: '20px' }),
    make('p', { textContent: 'Opt-in and local: the results stay on this device until you save or share them. Nothing is sent anywhere.' }, { margin: '0 0 8px', opacity: '.8' }),
    field('Experience', experienceInput), field('Measured time after control', durationInput), field('Graphics (walk, EVA, helm; never saved)', graphicsInput), field('Device', classInput),
    field('Label', labelInput), field('Notes', notesInput), probeLabel, startButton, closeButton, output,
  );

  let run = null;

  function playUrl(entry, experience, touchProbe, graphics) {
    const root = window.wfDiag.siteRoot(window);
    if (EXPERIENCES[experience].page) return root + EXPERIENCES[experience].page;
    const args = (touchProbe ? ['--touch-probe'] : []).concat(graphics ? ['--graphics=' + graphics] : []);
    const query = args.length ? '?' + ['--'].concat(args).map((a) => 'arg=' + a).join('&') : '';
    return root + 'play/' + entry + query + EXPERIENCES[experience].hash;
  }

  function installInFrame(targetUrl, experience) {
    return new Promise((resolve, reject) => {
      const started = performance.now();
      const tryInstall = () => {
        let child = null;
        try { child = frame.contentWindow; } catch (e) { child = null; }
        const sameDocument = child && child.location && child.location.href.split('#')[0] === targetUrl.split('#')[0];
        const ready = sameDocument && child.document && child.document.readyState !== 'uninitialized';
        if (ready) {
          child.eval(PROBE_SRC);
          resolve(child.wfDiag.install(child, experience) && child);
          return;
        }
        if (performance.now() - started > 30000) { reject(new Error('the experience page did not open in the frame')); return; }
        setTimeout(tryInstall, INSTALL_POLL_MS);
      };
      tryInstall();
    });
  }

  async function enterFullScreen() {
    try {
      await (stage.requestFullscreen ? stage.requestFullscreen({ navigationUI: 'hide' }) : stage.webkitRequestFullscreen());
      if (screen.orientation && screen.orientation.lock) await screen.orientation.lock('landscape');
    } catch (e) { return false; }
    return true;
  }

  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const say = (text) => { pillText.textContent = text; };

  async function measure(options) {
    run = { stopped: false, options };
    const play = await fetch(window.wfDiag.siteRoot(window) + 'play/play.json', { cache: 'no-store' }).then((r) => (r.ok ? r.json() : Promise.reject(new Error('play.json ' + r.status))));
    const url = playUrl(play.entry, options.experience, options.touchProbe, options.graphics);
    panel.style.display = 'none';
    stage.style.display = 'block';
    pill.style.display = 'block';
    const fullScreen = await enterFullScreen();
    say('Loading…');
    frame.src = url;
    const child = await installInFrame(url, options.experience);
    const startedAt = Date.now();
    while (!run.stopped) {
      const at = child.__wfDiagState.milestonesMs;
      if (at.control != null || at.failed != null) break;
      if ((Date.now() - startedAt) / 1000 > CONTROL_TIMEOUT_S) break;
      const blocked = child.__wfDiagState.blockedBy;
      say(blocked ? 'Answer the game\'s first dialog, then play' : `Loading… ${Math.round((Date.now() - startedAt) / 1000)} s`);
      await wait(POLL_MS);
    }
    const reachedControl = child.__wfDiagState.milestonesMs.control != null;
    if (reachedControl) {
      for (let s = WARM_UP_S; s > 0 && !run.stopped; s--) { say(`Ready. Measuring starts in ${s} s`); await wait(1000); }
      child.wfDiag.mark(child, 'measure_start');
      const end = Date.now() + options.seconds * 1000;
      while (!run.stopped && Date.now() < end) {
        const left = Math.ceil((end - Date.now()) / 1000);
        say(`${EXPERIENCES[options.experience].task} ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`);
        await wait(POLL_MS);
      }
      child.wfDiag.mark(child, 'measure_end');
    }
    const record = await child.wfDiag.snapshot(child, {
      tool: 'harness',
      label: options.label,
      notes: options.notes,
      declaredClass: options.declaredClass,
      emulated: options.declaredClass === 'EMU',
      settings: { graphics_requested: options.graphics || 'default', seconds: options.seconds, warm_up_s: WARM_UP_S, harness: HARNESS_VERSION, full_screen: fullScreen, frame: 'iframe', stopped_early: run.stopped, reached_control: reachedControl },
    });
    child.wfDiag.stop(child);
    frame.src = 'about:blank';
    if (document.fullscreenElement && document.exitFullscreen) await document.exitFullscreen().catch(() => null);
    stage.style.display = 'none';
    pill.style.display = 'none';
    panel.style.display = 'block';
    show(record);
    return record;
  }

  function fileName(record) {
    const slug = (record.label || 'device').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'device';
    return `wfdiag_${slug}_${record.experience}_${record.cache}_${record.recorded.replace(/[:.]/g, '-')}.json`;
  }

  function show(record) {
    output.textContent = '';
    if (!record) return;
    const m = record.frames.measured || {};
    const t = record.timeline_ms;
    const rows = [
      ['Evidence', `${record.evidence_class}, ${record.cache} cache, ${record.experience}`],
      ['Engine running', fmt(t.engine_running / 1000, 's')],
      ['Control', fmt(t.control / 1000, 's') + (record.setup_dialog_s != null ? ` (of which first dialog ${record.setup_dialog_s} s)` : '')],
      ['Downloaded before control', mb(record.bytes.transfer_before_control)],
      ['Frame p50 / p95', `${fmt(m.p50_ms, 'ms')} / ${fmt(m.p95_ms, 'ms')} (${fmt(m.fps_mean, 'fps')})`],
      ['Drift last/first window p50', record.frames.drift ? `${record.frames.drift.p50_ratio}x over ${record.frames.drift.windows} windows` : 'n/a'],
      ['Wasm heap peak', mb(record.memory.wasm_heap_peak)],
      ['JS heap peak', mb(record.memory.js_heap_used_peak)],
      ['Revision', [record.build.play && record.build.play.git_revision, record.build.first_look && record.build.first_look.git_revision].filter(Boolean).map((r) => r.slice(0, 7)).join(' / ') || 'n/a'],
      ['Graphics', record.settings.graphics ? record.settings.graphics.setting + (record.settings.graphics.pinned ? ' (pinned)' : '') : 'n/a'],
      ['First look draw calls / redraws', record.runtime.first_look ? `${record.runtime.first_look.draw_calls ?? 'n/a'} / ${record.runtime.first_look.draws_measured ?? 'n/a'}` : 'n/a'],
      ['Render scale / engine fps', `${record.runtime.scale_3d ?? 'n/a'} / ${record.runtime.engine_fps ?? 'n/a'}`],
    ];
    const table = make('table', {}, { borderCollapse: 'collapse', margin: '8px 0' });
    for (const [k, v] of rows) {
      const tr = make('tr');
      tr.append(make('th', { textContent: k, scope: 'row' }, { textAlign: 'left', padding: '2px 12px 2px 0', fontWeight: '600' }), make('td', { textContent: v }));
      table.append(tr);
    }
    const json = JSON.stringify(record, null, 1);
    const blob = new Blob([json], { type: 'application/json' });
    const save = make('a', { href: URL.createObjectURL(blob), download: fileName(record), textContent: 'Save JSON' }, { color: '#9cd0ff', marginRight: '16px' });
    const copy = make('button', { type: 'button', textContent: 'Copy JSON' }, { font: 'inherit', padding: '6px 10px', marginRight: '8px' });
    copy.addEventListener('click', () => navigator.clipboard.writeText(json).then(() => { copy.textContent = 'Copied'; }, () => { copy.textContent = 'Copy refused'; }));
    output.append(make('h3', { textContent: 'Result' }, { margin: '8px 0 0' }), table, save, copy);
    const file = typeof File === 'function' ? new File([json], fileName(record), { type: 'application/json' }) : null;
    if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
      const share = make('button', { type: 'button', textContent: 'Share…' }, { font: 'inherit', padding: '6px 10px' });
      share.addEventListener('click', () => navigator.share({ files: [file], title: fileName(record) }).catch(() => null));
      output.append(share);
    }
    output.append(make('p', { textContent: 'Run again now for a warm (cached) start; clear this site\'s data first for another cold start.' }, { opacity: '.8' }));
  }

  startButton.addEventListener('click', () => {
    output.textContent = '';
    measure({
      experience: experienceInput.value,
      graphics: graphicsInput.value,
      seconds: Number(durationInput.value),
      declaredClass: classInput.value,
      touchProbe: probeInput.checked,
      label: labelInput.value.trim(),
      notes: notesInput.value.trim(),
    }).then((record) => { window.wfDiagHarness.last = record; }, (err) => {
      stage.style.display = 'none'; pill.style.display = 'none'; panel.style.display = 'block';
      output.textContent = 'Measurement failed: ' + (err && err.message || err);
    });
  });
  stopButton.addEventListener('click', () => { if (run) run.stopped = true; });
  closeButton.addEventListener('click', () => { panel.style.display = 'none'; });

  window.wfDiagHarness = { show: () => { panel.style.display = 'block'; }, measure, last: null };
})();
