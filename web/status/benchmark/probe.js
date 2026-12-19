(function (realm) {
  if (realm.wfDiag) return;

  const SCHEMA = 'wf-device-diagnostics/1';
  const FRAME_WINDOW_MS = 10000;
  const MILESTONE_POLL_MS = 100;
  const LONG_FRAME_MS = 50;
  const HITCH_FRAME_MS = 100;
  const PERSPECTIVE_OF_EXPERIENCE = { interior: 'interior', exterior: 'exterior', helm: 'helm' };
  const HEAVY_DOWNLOAD_KINDS = ['wasm', 'pck', 'glb'];
  const SOFTWARE_RENDERER = /swiftshader|llvmpipe|softpipe|software|basic render/i;

  const quantile = (sorted, q) => sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))];
  const rounded = (x, digits = 1) => (x == null || !isFinite(x) ? null : +x.toFixed(digits));

  function frameStats(intervalsMs) {
    if (!intervalsMs.length) return null;
    const sorted = Array.from(intervalsMs).sort((a, b) => a - b);
    const total = sorted.reduce((a, b) => a + b, 0);
    return {
      frames: sorted.length,
      p50_ms: rounded(quantile(sorted, 0.5)),
      p95_ms: rounded(quantile(sorted, 0.95)),
      p99_ms: rounded(quantile(sorted, 0.99)),
      max_ms: rounded(sorted[sorted.length - 1]),
      fps_mean: rounded(1000 * sorted.length / total, 2),
      long_frames: sorted.filter((x) => x > LONG_FRAME_MS).length,
      hitches: sorted.filter((x) => x > HITCH_FRAME_MS).length,
    };
  }

  function hookWasmMemory(win, state) {
    const wasm = win.WebAssembly;
    if (!wasm || wasm.__wfDiagHooked) return;
    const remember = (memory) => { if (memory instanceof wasm.Memory && !state.wasmMemories.includes(memory)) state.wasmMemories.push(memory); };
    const scanImports = (imports) => { for (const module of Object.values(imports || {})) for (const value of Object.values(module || {})) remember(value); };
    const scanResult = (result) => {
      const instance = result && (result.instance || result);
      for (const value of Object.values((instance && instance.exports) || {})) remember(value);
      return result;
    };
    for (const name of ['instantiate', 'instantiateStreaming']) {
      const original = wasm[name];
      if (typeof original !== 'function') continue;
      wasm[name] = function (source, imports) { scanImports(imports); return original.apply(this, arguments).then(scanResult); };
    }
    wasm.__wfDiagHooked = true;
  }

  function wasmHeapBytes(state) {
    return state.wasmMemories.reduce((sum, memory) => { try { return sum + memory.buffer.byteLength; } catch (e) { return sum; } }, 0) || null;
  }

  function jsHeap(win) {
    const memory = win.performance && win.performance.memory;
    return memory ? { used: memory.usedJSHeapSize, total: memory.totalJSHeapSize, limit: memory.jsHeapSizeLimit } : null;
  }

  function firstLookState(win) {
    const explore = win.wayfarerExplore;
    const ready = !!(explore && explore.ready);
    return { engineRunning: ready, sceneReady: ready, blockedBy: '', failed: !!(explore && explore.error) };
  }

  function controlState(win, experience) {
    if (experience === 'firstlook') return firstLookState(win);
    const play = win.wayfarerPlay, session = win.wayfarerSession, touch = win.wayfarerTouch, controls = win.wayfarerControls;
    const engineRunning = !!(play && play.state === 'running');
    const sceneReady = !!(session && session.perspective === PERSPECTIVE_OF_EXPERIENCE[experience]);
    let blockedBy = '';
    if (touch && touch.modal) blockedBy = 'touch_modal';
    else if (!touch && controls && controls.state) blockedBy = 'controls_' + controls.state;
    return { engineRunning, sceneReady, blockedBy, failed: !!(play && play.state === 'failed') };
  }

  function watchMilestones(win, state) {
    const at = state.milestonesMs;
    const poll = () => {
      const now = win.performance.now();
      const s = controlState(win, state.experience);
      if (s.failed && at.failed == null) at.failed = now;
      if (s.engineRunning && at.engine_running == null) at.engine_running = now;
      if (s.sceneReady && at.scene_ready == null) at.scene_ready = now;
      if (s.sceneReady && s.blockedBy && at.first_dialog == null) at.first_dialog = now;
      if (s.sceneReady && !s.blockedBy && at.control == null) at.control = now;
      state.blockedBy = s.blockedBy;
      if (at.control == null && at.failed == null) win.setTimeout(poll, MILESTONE_POLL_MS);
    };
    poll();
  }

  function recordFrames(win, state) {
    const tick = (t) => {
      if (state.lastFrameMs) {
        const interval = t - state.lastFrameMs;
        state.frameTimesMs.push(t);
        state.frameIntervalsMs.push(interval);
      }
      state.lastFrameMs = t;
      if (!state.stopped) win.requestAnimationFrame(tick);
    };
    win.requestAnimationFrame(tick);
    const sampleMemory = () => {
      state.memorySamples.push({ t_ms: win.performance.now(), wasm_heap: wasmHeapBytes(state), js_heap_used: (jsHeap(win) || {}).used || null });
      if (!state.stopped) win.setTimeout(sampleMemory, FRAME_WINDOW_MS / 2);
    };
    sampleMemory();
  }

  function experienceOfPage(win) {
    const hash = win.location.hash || '';
    if (/\/explore\/$/.test(win.location.pathname)) return 'firstlook';
    return /helm/i.test(hash) ? 'helm' : /eva|exterior/i.test(hash) ? 'exterior' : 'interior';
  }

  function install(win, experience) {
    win = win || realm;
    if (win.__wfDiagState) return win.__wfDiagState;
    const state = {
      experience: experience || experienceOfPage(win),
      installedMs: win.performance.now(),
      milestonesMs: {},
      drawsAtMark: {},
      frameTimesMs: [],
      frameIntervalsMs: [],
      memorySamples: [],
      wasmMemories: [],
      lastFrameMs: 0,
      blockedBy: '',
      stopped: false,
    };
    win.__wfDiagState = state;
    hookWasmMemory(win, state);
    recordFrames(win, state);
    watchMilestones(win, state);
    return state;
  }

  function mark(win, name) {
    win = win || realm;
    win.__wfDiagState.milestonesMs[name] = win.performance.now();
    if (win.wayfarerExplore) win.__wfDiagState.drawsAtMark[name] = win.wayfarerExplore.draws;
  }

  function resourceKind(url) {
    const path = url.split(/[?#]/)[0];
    const ext = (path.match(/\.([a-z0-9]+)$/i) || [, 'other'])[1].toLowerCase();
    return ['wasm', 'pck', 'js', 'json', 'html', 'glb', 'css', 'png', 'jpg', 'webp', 'svg'].includes(ext) ? ext : 'other';
  }

  function bytes(win, controlMs) {
    const entries = win.performance.getEntriesByType('resource').concat(win.performance.getEntriesByType('navigation'));
    const byKind = {};
    let transfer = 0, beforeControl = 0, reported = false;
    for (const e of entries) {
      const kind = e.entryType === 'navigation' ? 'html' : resourceKind(e.name);
      const k = byKind[kind] || (byKind[kind] = { count: 0, transfer: 0, encoded: 0, decoded: 0, response_end_ms: 0 });
      k.count++;
      k.transfer += e.transferSize || 0;
      k.encoded += e.encodedBodySize || 0;
      k.decoded += e.decodedBodySize || 0;
      k.response_end_ms = Math.max(k.response_end_ms, Math.round(e.responseEnd));
      transfer += e.transferSize || 0;
      if (controlMs == null || e.responseEnd <= controlMs) beforeControl += e.transferSize || 0;
      if (e.transferSize || e.encodedBodySize) reported = true;
    }
    return { by_kind: byKind, transfer_total: transfer, transfer_before_control: beforeControl, sizes_reported: reported };
  }

  function cacheState(byKind) {
    const heavy = HEAVY_DOWNLOAD_KINDS.map((k) => byKind[k]).filter(Boolean);
    if (!heavy.length || heavy.every((k) => k.decoded === 0 && k.transfer === 0)) return 'unknown';
    const bodyOverNetwork = (k) => k.transfer > k.encoded / 2;
    if (heavy.every(bodyOverNetwork)) return 'cold';
    if (heavy.every((k) => !bodyOverNetwork(k))) return 'warm';
    return 'mixed';
  }

  function frameWindows(state, fromMs) {
    const windows = [];
    let start = fromMs, bucket = [];
    const close = (end) => {
      const last = state.memorySamples.filter((m) => m.t_ms < end).pop() || {};
      windows.push({ t0_s: rounded((start - fromMs) / 1000), stats: frameStats(bucket), wasm_heap: last.wasm_heap || null, js_heap_used: last.js_heap_used || null });
    };
    state.frameTimesMs.forEach((t, i) => {
      if (t < fromMs) return;
      while (t >= start + FRAME_WINDOW_MS) { close(start + FRAME_WINDOW_MS); start += FRAME_WINDOW_MS; bucket = []; }
      bucket.push(state.frameIntervalsMs[i]);
    });
    if (bucket.length) close(start + FRAME_WINDOW_MS);
    return windows;
  }

  function drift(windows) {
    const full = windows.filter((w) => w.stats && w.stats.frames >= 5);
    if (full.length < 2) return null;
    const first = full[0].stats, last = full[full.length - 1].stats;
    return { windows: full.length, p50_ratio: rounded(last.p50_ms / first.p50_ms, 2), p95_ratio: rounded(last.p95_ms / first.p95_ms, 2) };
  }

  function webgl(win) {
    try {
      const gl = win.document.createElement('canvas').getContext('webgl2');
      if (!gl) return { webgl2: false };
      const info = gl.getExtension('WEBGL_debug_renderer_info');
      const out = {
        webgl2: true,
        renderer: gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER),
        vendor: gl.getParameter(info ? info.UNMASKED_VENDOR_WEBGL : gl.VENDOR),
        max_texture_size: gl.getParameter(gl.MAX_TEXTURE_SIZE),
      };
      const lose = gl.getExtension('WEBGL_lose_context');
      if (lose) lose.loseContext();
      return out;
    } catch (e) {
      return { webgl2: false, error: String(e) };
    }
  }

  async function device(win) {
    const nav = win.navigator, conn = nav.connection || {};
    let uaData = null;
    if (nav.userAgentData && nav.userAgentData.getHighEntropyValues) {
      try { uaData = await nav.userAgentData.getHighEntropyValues(['platform', 'platformVersion', 'model', 'mobile', 'fullVersionList']); } catch (e) { uaData = null; }
    }
    const scr = win.screen || {};
    return {
      user_agent: nav.userAgent,
      ua_data: uaData,
      dpr: win.devicePixelRatio,
      screen_css: [scr.width, scr.height],
      viewport_css: [win.innerWidth, win.innerHeight],
      orientation: (scr.orientation && scr.orientation.type) || null,
      pointer: win.matchMedia('(pointer: coarse)').matches ? 'coarse' : 'fine',
      cores: nav.hardwareConcurrency || null,
      device_memory_gb: nav.deviceMemory || null,
      connection: conn.effectiveType ? { effective_type: conn.effectiveType, downlink_mbps: conn.downlink, rtt_ms: conn.rtt, save_data: conn.saveData } : null,
      webgpu_api: !!nav.gpu,
      cross_origin_isolated: !!win.crossOriginIsolated,
      gl: webgl(win),
    };
  }

  function siteRoot(win) {
    const path = win.location.pathname;
    const cut = path.search(/\/(play|explore|interior|exterior|viewer|engineering|simulations|status|thumbs)\//);
    return win.location.origin + (cut >= 0 ? path.slice(0, cut + 1) : path.replace(/[^/]*$/, ''));
  }

  async function build(win) {
    const root = siteRoot(win);
    const get = async (rel) => { try { const r = await win.fetch(root + rel, { cache: 'no-store' }); return r.ok ? r.json() : null; } catch (e) { return null; } };
    const [play, viewer, firstLook] = await Promise.all([get('play/play.json'), get('viewer/build.json'), get('explore/build.json')]);
    return {
      site_root: root,
      first_look: firstLook && { git_revision: firstLook.git_revision || null, model_identity: (firstLook.model_identity || {}).id || null,
        release_build: (firstLook.model_identity || {}).release_build ?? null, glb_bytes: firstLook.glb_bytes || null },
      play: play && { entry: play.entry, godot: play.godot_short || play.godot || null, git_revision: play.git_revision || null, bytes: play.bytes || null },
      viewer: viewer && { git_revision: viewer.git_revision || null, git_dirty: viewer.git_dirty, built_utc: viewer.built_utc || null },
    };
  }

  function evidenceClass(declared, gl, emulated) {
    const software = gl && gl.renderer && SOFTWARE_RENDERER.test(gl.renderer);
    if (software) return emulated ? 'EMU+SW' : 'SW';
    if (emulated) return 'EMU';
    return declared || 'HW';
  }

  function graphicsSetting(win) {
    const pinned = new URLSearchParams(win.location.search).getAll('arg').find((a) => a.startsWith('--graphics='));
    if (pinned) return { setting: pinned.slice('--graphics='.length), pinned: true };
    let saved = null;
    try { saved = win.localStorage.getItem('wayfarer-graphics'); } catch (e) { saved = null; }
    return { setting: saved || 'default', pinned: false };
  }

  function firstLookRuntime(win, state) {
    const explore = win.wayfarerExplore;
    if (!explore) return null;
    const at = state.drawsAtMark;
    return {
      ready_ms: explore.readyMs,
      draw_calls: explore.renderer ? explore.renderer.calls : null,
      triangles: explore.renderer ? explore.renderer.triangles : null,
      draws_total: explore.draws,
      draws_measured: at.measure_start != null && at.measure_end != null ? at.measure_end - at.measure_start : null,
    };
  }

  async function snapshot(win, extra) {
    win = win || realm;
    extra = extra || {};
    const state = win.__wfDiagState;
    const at = state.milestonesMs;
    const relative = {};
    for (const [k, v] of Object.entries(at)) relative[k] = Math.round(v);
    const measureFrom = at.measure_start != null ? at.measure_start : (at.control != null ? at.control : state.installedMs);
    const measureTo = at.measure_end != null ? at.measure_end : win.performance.now();
    const measuredIntervals = state.frameIntervalsMs.filter((_, i) => state.frameTimesMs[i] >= measureFrom && state.frameTimesMs[i] <= measureTo);
    const windows = frameWindows(state, measureFrom).filter((w) => w.t0_s * 1000 < measureTo - measureFrom);
    const transfer = bytes(win, at.control);
    const touch = win.wayfarerTouch || null;
    const dev = await device(win);
    const peak = (key) => state.memorySamples.reduce((m, s) => Math.max(m, s[key] || 0), 0) || null;
    return {
      schema: SCHEMA,
      tool: extra.tool || 'probe',
      label: extra.label || '',
      notes: extra.notes || '',
      evidence_class: evidenceClass(extra.declaredClass, dev.gl, extra.emulated),
      recorded: new Date().toISOString(),
      experience: state.experience,
      url: win.location.pathname + win.location.search + win.location.hash,
      settings: Object.assign({ touch_probe: /--touch-probe/.test(win.location.search), graphics: graphicsSetting(win) }, extra.settings || {}),
      build: await build(win),
      device: dev,
      cache: cacheState(transfer.by_kind),
      timeline_ms: Object.assign(relative, {
        installed: Math.round(state.installedMs),
        wasm_response_end: transfer.by_kind.wasm ? transfer.by_kind.wasm.response_end_ms : null,
        pck_response_end: transfer.by_kind.pck ? transfer.by_kind.pck.response_end_ms : null,
      }),
      setup_dialog_s: at.first_dialog != null && at.control != null ? rounded((at.control - at.first_dialog) / 1000, 2) : null,
      bytes: transfer,
      frames: {
        window_s: rounded((measureTo - measureFrom) / 1000),
        measured: frameStats(measuredIntervals),
        windows,
        drift: drift(windows),
      },
      memory: {
        wasm_heap_hooked: state.wasmMemories.length > 0,
        wasm_heap_peak: peak('wasm_heap'),
        js_heap_used_peak: peak('js_heap_used'),
        js_heap: jsHeap(win),
        samples: state.memorySamples.length,
      },
      runtime: {
        engine_fps: touch ? touch.fps : null,
        scale_3d: touch ? touch.scale_3d : null,
        quality: touch ? touch.quality || null : null,
        first_look: firstLookRuntime(win, state),
        perspective: win.wayfarerSession ? win.wayfarerSession.perspective : null,
        blocked_by: state.blockedBy,
        play_start_ms: win.wayfarerPlay ? win.wayfarerPlay.start_ms : null,
      },
      extra: extra.driver || null,
    };
  }

  function stop(win) {
    win = win || realm;
    win.__wfDiagState.stopped = true;
  }

  realm.wfDiag = { SCHEMA, install, mark, snapshot, stop, controlState, frameStats, siteRoot };
})(typeof window !== 'undefined' ? window : globalThis);
