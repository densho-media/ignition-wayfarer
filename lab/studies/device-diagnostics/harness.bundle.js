(function () {
const PROBE_SRC = "(function (realm) {\nif (realm.wfDiag) return;\nconst SCHEMA = 'wf-device-diagnostics/1';\nconst FRAME_WINDOW_MS = 10000;\nconst MILESTONE_POLL_MS = 100;\nconst LONG_FRAME_MS = 50;\nconst HITCH_FRAME_MS = 100;\nconst PERSPECTIVE_OF_EXPERIENCE = { interior: 'interior', exterior: 'exterior', helm: 'helm' };\nconst HEAVY_DOWNLOAD_KINDS = ['wasm', 'pck', 'glb'];\nconst SOFTWARE_RENDERER = /swiftshader|llvmpipe|softpipe|software|basic render/i;\nconst quantile = (sorted, q) => sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))];\nconst rounded = (x, digits = 1) => (x == null || !isFinite(x) ? null : +x.toFixed(digits));\nfunction frameStats(intervalsMs) {\nif (!intervalsMs.length) return null;\nconst sorted = Array.from(intervalsMs).sort((a, b) => a - b);\nconst total = sorted.reduce((a, b) => a + b, 0);\nreturn {\nframes: sorted.length,\np50_ms: rounded(quantile(sorted, 0.5)),\np95_ms: rounded(quantile(sorted, 0.95)),\np99_ms: rounded(quantile(sorted, 0.99)),\nmax_ms: rounded(sorted[sorted.length - 1]),\nfps_mean: rounded(1000 * sorted.length / total, 2),\nlong_frames: sorted.filter((x) => x > LONG_FRAME_MS).length,\nhitches: sorted.filter((x) => x > HITCH_FRAME_MS).length,\n};\n}\nfunction hookWasmMemory(win, state) {\nconst wasm = win.WebAssembly;\nif (!wasm || wasm.__wfDiagHooked) return;\nconst remember = (memory) => { if (memory instanceof wasm.Memory && !state.wasmMemories.includes(memory)) state.wasmMemories.push(memory); };\nconst scanImports = (imports) => { for (const module of Object.values(imports || {})) for (const value of Object.values(module || {})) remember(value); };\nconst scanResult = (result) => {\nconst instance = result && (result.instance || result);\nfor (const value of Object.values((instance && instance.exports) || {})) remember(value);\nreturn result;\n};\nfor (const name of ['instantiate', 'instantiateStreaming']) {\nconst original = wasm[name];\nif (typeof original !== 'function') continue;\nwasm[name] = function (source, imports) { scanImports(imports); return original.apply(this, arguments).then(scanResult); };\n}\nwasm.__wfDiagHooked = true;\n}\nfunction wasmHeapBytes(state) {\nreturn state.wasmMemories.reduce((sum, memory) => { try { return sum + memory.buffer.byteLength; } catch (e) { return sum; } }, 0) || null;\n}\nfunction jsHeap(win) {\nconst memory = win.performance && win.performance.memory;\nreturn memory ? { used: memory.usedJSHeapSize, total: memory.totalJSHeapSize, limit: memory.jsHeapSizeLimit } : null;\n}\nfunction firstLookState(win) {\nconst explore = win.wayfarerExplore;\nconst ready = !!(explore && explore.ready);\nreturn { engineRunning: ready, sceneReady: ready, blockedBy: '', failed: !!(explore && explore.error) };\n}\nfunction controlState(win, experience) {\nif (experience === 'firstlook') return firstLookState(win);\nconst play = win.wayfarerPlay, session = win.wayfarerSession, touch = win.wayfarerTouch, controls = win.wayfarerControls;\nconst engineRunning = !!(play && play.state === 'running');\nconst sceneReady = !!(session && session.perspective === PERSPECTIVE_OF_EXPERIENCE[experience]);\nlet blockedBy = '';\nif (touch && touch.modal) blockedBy = 'touch_modal';\nelse if (!touch && controls && controls.state) blockedBy = 'controls_' + controls.state;\nreturn { engineRunning, sceneReady, blockedBy, failed: !!(play && play.state === 'failed') };\n}\nfunction watchMilestones(win, state) {\nconst at = state.milestonesMs;\nconst poll = () => {\nconst now = win.performance.now();\nconst s = controlState(win, state.experience);\nif (s.failed && at.failed == null) at.failed = now;\nif (s.engineRunning && at.engine_running == null) at.engine_running = now;\nif (s.sceneReady && at.scene_ready == null) at.scene_ready = now;\nif (s.sceneReady && s.blockedBy && at.first_dialog == null) at.first_dialog = now;\nif (s.sceneReady && !s.blockedBy && at.control == null) at.control = now;\nstate.blockedBy = s.blockedBy;\nif (at.control == null && at.failed == null) win.setTimeout(poll, MILESTONE_POLL_MS);\n};\npoll();\n}\nfunction recordFrames(win, state) {\nconst tick = (t) => {\nif (state.lastFrameMs) {\nconst interval = t - state.lastFrameMs;\nstate.frameTimesMs.push(t);\nstate.frameIntervalsMs.push(interval);\n}\nstate.lastFrameMs = t;\nif (!state.stopped) win.requestAnimationFrame(tick);\n};\nwin.requestAnimationFrame(tick);\nconst sampleMemory = () => {\nstate.memorySamples.push({ t_ms: win.performance.now(), wasm_heap: wasmHeapBytes(state), js_heap_used: (jsHeap(win) || {}).used || null });\nif (!state.stopped) win.setTimeout(sampleMemory, FRAME_WINDOW_MS / 2);\n};\nsampleMemory();\n}\nfunction experienceOfPage(win) {\nconst hash = win.location.hash || '';\nif (/\\/explore\\/$/.test(win.location.pathname)) return 'firstlook';\nreturn /helm/i.test(hash) ? 'helm' : /eva|exterior/i.test(hash) ? 'exterior' : 'interior';\n}\nfunction install(win, experience) {\nwin = win || realm;\nif (win.__wfDiagState) return win.__wfDiagState;\nconst state = {\nexperience: experience || experienceOfPage(win),\ninstalledMs: win.performance.now(),\nmilestonesMs: {},\ndrawsAtMark: {},\nframeTimesMs: [],\nframeIntervalsMs: [],\nmemorySamples: [],\nwasmMemories: [],\nlastFrameMs: 0,\nblockedBy: '',\nstopped: false,\n};\nwin.__wfDiagState = state;\nhookWasmMemory(win, state);\nrecordFrames(win, state);\nwatchMilestones(win, state);\nreturn state;\n}\nfunction mark(win, name) {\nwin = win || realm;\nwin.__wfDiagState.milestonesMs[name] = win.performance.now();\nif (win.wayfarerExplore) win.__wfDiagState.drawsAtMark[name] = win.wayfarerExplore.draws;\n}\nfunction resourceKind(url) {\nconst path = url.split(/[?#]/)[0];\nconst ext = (path.match(/\\.([a-z0-9]+)$/i) || [, 'other'])[1].toLowerCase();\nreturn ['wasm', 'pck', 'js', 'json', 'html', 'glb', 'css', 'png', 'jpg', 'webp', 'svg'].includes(ext) ? ext : 'other';\n}\nfunction bytes(win, controlMs) {\nconst entries = win.performance.getEntriesByType('resource').concat(win.performance.getEntriesByType('navigation'));\nconst byKind = {};\nlet transfer = 0, beforeControl = 0, reported = false;\nfor (const e of entries) {\nconst kind = e.entryType === 'navigation' ? 'html' : resourceKind(e.name);\nconst k = byKind[kind] || (byKind[kind] = { count: 0, transfer: 0, encoded: 0, decoded: 0, response_end_ms: 0 });\nk.count++;\nk.transfer += e.transferSize || 0;\nk.encoded += e.encodedBodySize || 0;\nk.decoded += e.decodedBodySize || 0;\nk.response_end_ms = Math.max(k.response_end_ms, Math.round(e.responseEnd));\ntransfer += e.transferSize || 0;\nif (controlMs == null || e.responseEnd <= controlMs) beforeControl += e.transferSize || 0;\nif (e.transferSize || e.encodedBodySize) reported = true;\n}\nreturn { by_kind: byKind, transfer_total: transfer, transfer_before_control: beforeControl, sizes_reported: reported };\n}\nfunction cacheState(byKind) {\nconst heavy = HEAVY_DOWNLOAD_KINDS.map((k) => byKind[k]).filter(Boolean);\nif (!heavy.length || heavy.every((k) => k.decoded === 0 && k.transfer === 0)) return 'unknown';\nconst bodyOverNetwork = (k) => k.transfer > k.encoded / 2;\nif (heavy.every(bodyOverNetwork)) return 'cold';\nif (heavy.every((k) => !bodyOverNetwork(k))) return 'warm';\nreturn 'mixed';\n}\nfunction frameWindows(state, fromMs) {\nconst windows = [];\nlet start = fromMs, bucket = [];\nconst close = (end) => {\nconst last = state.memorySamples.filter((m) => m.t_ms < end).pop() || {};\nwindows.push({ t0_s: rounded((start - fromMs) / 1000), stats: frameStats(bucket), wasm_heap: last.wasm_heap || null, js_heap_used: last.js_heap_used || null });\n};\nstate.frameTimesMs.forEach((t, i) => {\nif (t < fromMs) return;\nwhile (t >= start + FRAME_WINDOW_MS) { close(start + FRAME_WINDOW_MS); start += FRAME_WINDOW_MS; bucket = []; }\nbucket.push(state.frameIntervalsMs[i]);\n});\nif (bucket.length) close(start + FRAME_WINDOW_MS);\nreturn windows;\n}\nfunction drift(windows) {\nconst full = windows.filter((w) => w.stats && w.stats.frames >= 5);\nif (full.length < 2) return null;\nconst first = full[0].stats, last = full[full.length - 1].stats;\nreturn { windows: full.length, p50_ratio: rounded(last.p50_ms / first.p50_ms, 2), p95_ratio: rounded(last.p95_ms / first.p95_ms, 2) };\n}\nfunction webgl(win) {\ntry {\nconst gl = win.document.createElement('canvas').getContext('webgl2');\nif (!gl) return { webgl2: false };\nconst info = gl.getExtension('WEBGL_debug_renderer_info');\nconst out = {\nwebgl2: true,\nrenderer: gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER),\nvendor: gl.getParameter(info ? info.UNMASKED_VENDOR_WEBGL : gl.VENDOR),\nmax_texture_size: gl.getParameter(gl.MAX_TEXTURE_SIZE),\n};\nconst lose = gl.getExtension('WEBGL_lose_context');\nif (lose) lose.loseContext();\nreturn out;\n} catch (e) {\nreturn { webgl2: false, error: String(e) };\n}\n}\nasync function device(win) {\nconst nav = win.navigator, conn = nav.connection || {};\nlet uaData = null;\nif (nav.userAgentData && nav.userAgentData.getHighEntropyValues) {\ntry { uaData = await nav.userAgentData.getHighEntropyValues(['platform', 'platformVersion', 'model', 'mobile', 'fullVersionList']); } catch (e) { uaData = null; }\n}\nconst scr = win.screen || {};\nreturn {\nuser_agent: nav.userAgent,\nua_data: uaData,\ndpr: win.devicePixelRatio,\nscreen_css: [scr.width, scr.height],\nviewport_css: [win.innerWidth, win.innerHeight],\norientation: (scr.orientation && scr.orientation.type) || null,\npointer: win.matchMedia('(pointer: coarse)').matches ? 'coarse' : 'fine',\ncores: nav.hardwareConcurrency || null,\ndevice_memory_gb: nav.deviceMemory || null,\nconnection: conn.effectiveType ? { effective_type: conn.effectiveType, downlink_mbps: conn.downlink, rtt_ms: conn.rtt, save_data: conn.saveData } : null,\nwebgpu_api: !!nav.gpu,\ncross_origin_isolated: !!win.crossOriginIsolated,\ngl: webgl(win),\n};\n}\nfunction siteRoot(win) {\nconst path = win.location.pathname;\nconst cut = path.search(/\\/(play|explore|interior|exterior|viewer|engineering|simulations|status|thumbs)\\//);\nreturn win.location.origin + (cut >= 0 ? path.slice(0, cut + 1) : path.replace(/[^/]*$/, ''));\n}\nasync function build(win) {\nconst root = siteRoot(win);\nconst get = async (rel) => { try { const r = await win.fetch(root + rel, { cache: 'no-store' }); return r.ok ? r.json() : null; } catch (e) { return null; } };\nconst [play, viewer, firstLook] = await Promise.all([get('play/play.json'), get('viewer/build.json'), get('explore/build.json')]);\nreturn {\nsite_root: root,\nfirst_look: firstLook && { git_revision: firstLook.git_revision || null, model_identity: (firstLook.model_identity || {}).id || null,\nrelease_build: (firstLook.model_identity || {}).release_build ?? null, glb_bytes: firstLook.glb_bytes || null },\nplay: play && { entry: play.entry, godot: play.godot_short || play.godot || null, git_revision: play.git_revision || null, bytes: play.bytes || null },\nviewer: viewer && { git_revision: viewer.git_revision || null, git_dirty: viewer.git_dirty, built_utc: viewer.built_utc || null },\n};\n}\nfunction evidenceClass(declared, gl, emulated) {\nconst software = gl && gl.renderer && SOFTWARE_RENDERER.test(gl.renderer);\nif (software) return emulated ? 'EMU+SW' : 'SW';\nif (emulated) return 'EMU';\nreturn declared || 'HW';\n}\nfunction graphicsSetting(win) {\nconst pinned = new URLSearchParams(win.location.search).getAll('arg').find((a) => a.startsWith('--graphics='));\nif (pinned) return { setting: pinned.slice('--graphics='.length), pinned: true };\nlet saved = null;\ntry { saved = win.localStorage.getItem('wayfarer-graphics'); } catch (e) { saved = null; }\nreturn { setting: saved || 'default', pinned: false };\n}\nfunction firstLookRuntime(win, state) {\nconst explore = win.wayfarerExplore;\nif (!explore) return null;\nconst at = state.drawsAtMark;\nreturn {\nready_ms: explore.readyMs,\ndraw_calls: explore.renderer ? explore.renderer.calls : null,\ntriangles: explore.renderer ? explore.renderer.triangles : null,\ndraws_total: explore.draws,\ndraws_measured: at.measure_start != null && at.measure_end != null ? at.measure_end - at.measure_start : null,\n};\n}\nasync function snapshot(win, extra) {\nwin = win || realm;\nextra = extra || {};\nconst state = win.__wfDiagState;\nconst at = state.milestonesMs;\nconst relative = {};\nfor (const [k, v] of Object.entries(at)) relative[k] = Math.round(v);\nconst measureFrom = at.measure_start != null ? at.measure_start : (at.control != null ? at.control : state.installedMs);\nconst measureTo = at.measure_end != null ? at.measure_end : win.performance.now();\nconst measuredIntervals = state.frameIntervalsMs.filter((_, i) => state.frameTimesMs[i] >= measureFrom && state.frameTimesMs[i] <= measureTo);\nconst windows = frameWindows(state, measureFrom).filter((w) => w.t0_s * 1000 < measureTo - measureFrom);\nconst transfer = bytes(win, at.control);\nconst touch = win.wayfarerTouch || null;\nconst dev = await device(win);\nconst peak = (key) => state.memorySamples.reduce((m, s) => Math.max(m, s[key] || 0), 0) || null;\nreturn {\nschema: SCHEMA,\ntool: extra.tool || 'probe',\nlabel: extra.label || '',\nnotes: extra.notes || '',\nevidence_class: evidenceClass(extra.declaredClass, dev.gl, extra.emulated),\nrecorded: new Date().toISOString(),\nexperience: state.experience,\nurl: win.location.pathname + win.location.search + win.location.hash,\nsettings: Object.assign({ touch_probe: /--touch-probe/.test(win.location.search), graphics: graphicsSetting(win) }, extra.settings || {}),\nbuild: await build(win),\ndevice: dev,\ncache: cacheState(transfer.by_kind),\ntimeline_ms: Object.assign(relative, {\ninstalled: Math.round(state.installedMs),\nwasm_response_end: transfer.by_kind.wasm ? transfer.by_kind.wasm.response_end_ms : null,\npck_response_end: transfer.by_kind.pck ? transfer.by_kind.pck.response_end_ms : null,\n}),\nsetup_dialog_s: at.first_dialog != null && at.control != null ? rounded((at.control - at.first_dialog) / 1000, 2) : null,\nbytes: transfer,\nframes: {\nwindow_s: rounded((measureTo - measureFrom) / 1000),\nmeasured: frameStats(measuredIntervals),\nwindows,\ndrift: drift(windows),\n},\nmemory: {\nwasm_heap_hooked: state.wasmMemories.length > 0,\nwasm_heap_peak: peak('wasm_heap'),\njs_heap_used_peak: peak('js_heap_used'),\njs_heap: jsHeap(win),\nsamples: state.memorySamples.length,\n},\nruntime: {\nengine_fps: touch ? touch.fps : null,\nscale_3d: touch ? touch.scale_3d : null,\nquality: touch ? touch.quality || null : null,\nfirst_look: firstLookRuntime(win, state),\nperspective: win.wayfarerSession ? win.wayfarerSession.perspective : null,\nblocked_by: state.blockedBy,\nplay_start_ms: win.wayfarerPlay ? win.wayfarerPlay.start_ms : null,\n},\nextra: extra.driver || null,\n};\n}\nfunction stop(win) {\nwin = win || realm;\nwin.__wfDiagState.stopped = true;\n}\nrealm.wfDiag = { SCHEMA, install, mark, snapshot, stop, controlState, frameStats, siteRoot };\n})(typeof window !== 'undefined' ? window : globalThis);";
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
})();
