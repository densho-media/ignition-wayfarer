// Simulations · The 0.016 c leg (engineering/mission/, DPA-4, issue #49). tools/story_mission.py writes the page and mission.json from the
// lab study lab/studies/mission-replay (results/dpa4.json). This script only replays it: it interpolates the study's rows on the display
// clock and draws them on a 2-D canvas. It computes no physics of its own: every number shown is a study row or a straight line between
// two rows. The dust particles are illustrative; their density follows the study's breach rate (log scale). No WebGL, no model download.
// window.__mission is the hook for the browser checks.
const DATA = 'mission.json';                        // written by tools/story_mission.py next to the page (engineering/mission/)
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const touch = matchMedia('(pointer: coarse)').matches;
const C = 299792458, G0 = 9.80665;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const fmt = (v, d = 0) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const sig = (v, p = 3) => (v === 0 ? '0' : Math.abs(v) >= 1000 ? fmt(v) : String(+v.toPrecision(p)));

const stage = $('#stage'), canvas = $('#mr-view'), ctx = canvas.getContext('2d');
const hud = $('#hud'), cap = $('#cap'), scrub = $('#scrub'), clock = $('#clock'), playBtn = $('#play'), phasesEl = $('#phases');
const COL = { body: '#D8EAFF', thrust: '#FF843C', vel: '#8FC1F0', dust: '#C9A27A', narrow: '#D8EAFF', wide: '#5FE1F0', field: '#8C83C5',
  hull: '#2A3747', hullEdge: '#5B6C82', brow: '#E7C876', blade: '#FF843C', ring: '#86DA95', sensor: '#59E7EF', bad: '#FF7F73' };

let D, S, R, E, ui = { scn: 'ref', u: 0, playing: false, fd: false, last: 0, dirty: true, span: -1, hudAt: 0, cssW: 0, cssH: 0, dpr: 1 };

// ---------- the study rows: interpolation on the display clock ----------------------------------------------------------------------
const CONT = ['t', 'body_deg', 'v', 'a', 'x', 'r', 'm', 'F', 'power', 'l4', 'lance', 'lag'];
function rowIndex(rows, u) {
  const d = rows.disp; let lo = 0, hi = d.length - 1;
  if (u <= d[0]) return [0, 0];
  if (u >= d[hi]) return [hi, 0];
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (d[m] <= u) lo = m; else hi = m; }
  return [lo, d[hi] > d[lo] ? (u - d[lo]) / (d[hi] - d[lo]) : 0];
}
function stateAt(sc, u) {
  const rows = sc.rows, [i, f] = rowIndex(rows, u), j = Math.min(i + 1, rows.t.length - 1);
  const L = (k) => rows[k][i] + (rows[k][j] - rows[k][i]) * f;
  const s = { i, f };
  for (const k of CONT) s[k] = L(k);
  s.haz = Math.exp(Math.log(rows.haz[i] + 1e-9) + (Math.log(rows.haz[j] + 1e-9) - Math.log(rows.haz[i] + 1e-9)) * f);
  for (const k of ['phase', 'mode', 'attitude', 'l4_state', 'fwd', 'wells', 'lance_state', 'field']) s[k] = E[k === 'l4_state' ? 'l4_state' : k === 'lance_state' ? 'lance_state' : k][rows[k][i]];
  s.plumes = {}; for (const e of ['N1', 'N2', 'N3', 'N4']) s.plumes[e] = E.plume[rows['p_' + e][i]];
  s.eye = {}; for (const t of ['F1', 'F2', 'F3', 'F4']) s.eye[t] = { h: L(t + '_h'), p: L(t + '_p'), lid: E.lid[rows[t + '_lid'][i]], st: E.eye_state[rows[t + '_s'][i]] };
  s.cum = {}; for (const k of D.exposure_keys) s.cum[k] = L('x_' + k);
  s.disp = u;
  return s;
}
const total = sc => sc.rows.disp[sc.rows.disp.length - 1];
function spanAt(sc, t) { let k = 0; sc.spans.forEach((sp, n) => { if (t >= sp.t0 - 1e-6) k = n; }); return k; }

// ---------- formatting ---------------------------------------------------------------------------------------------------------
function missionTime(t) {
  if (t < 0) return `T − ${fmt(-t / 60)} min`;
  const d = Math.floor(t / 86400), h = Math.floor((t % 86400) / 3600), m = Math.floor((t % 3600) / 60), s = Math.floor(t % 60);
  return d ? `T + ${d} d ${String(h).padStart(2, '0')} h ${String(m).padStart(2, '0')} min` : `T + ${h} h ${String(m).padStart(2, '0')} min ${String(s).padStart(2, '0')} s`;
}
function rate(sp) {
  const k = (sp.t1 - sp.t0) / sp.display_s;
  return k >= 86400 ? `1 s = ${sig(k / 86400, 2)} d` : k >= 3600 ? `1 s = ${sig(k / 3600, 2)} h` : k >= 60 ? `1 s = ${sig(k / 60, 2)} min` : `1 s = ${sig(k, 2)} s`;
}
const EYE_WORD = { STOWED: 'stowed', DEPLOYING: 'swinging out', FORWARD: 'forward', AFT: 'aft', OFF_AXIS: 'off-axis 35°', STOWING: 'swinging home', POWER_LOSS: 'spring-stowing' };

function hudRow(label, value, note = '', cls = '') { return `<div class="hrow ${cls}"><span>${label}</span><b>${value}</b>${note ? `<i>${note}</i>` : ''}</div>`; }
function paintHud(s) {
  const sc = S, sp = sc.spans[spanAt(sc, s.t)], lit = Object.entries(s.plumes).filter(([, m]) => m !== 'OFF');
  const plume = lit.length ? `${lit.length} × ${lit[0][1].toLowerCase()}` : 'off';
  const eyes = ['F1', 'F2'].map(t => `${t} ${EYE_WORD[s.eye[t].st]}${s.eye[t].lid === 'OPEN' ? ', lid open' : ''}`).join(' · ');
  const lead = s.cum.engine_fronts + s.cum.stern_disc;
  hud.innerHTML = [
    hudRow('Phase', esc(s.phase.replace('_', ' ')), esc(rate(sp))),
    hudRow('Mission time', missionTime(s.t)),
    hudRow('Speed', `${fmt(s.v / 1000)} km/s`, `${(s.v / C).toFixed(4)} c, departure frame`),
    hudRow('Acceleration', `${s.a.toFixed(3)} m/s²`, `${(s.a / G0).toFixed(3)} g`),
    hudRow('Thrust', `${s.F.toFixed(2)} MN`, `${fmt(100 * s.F / D.drive.cap_MN)} % of this flight's 21.77 MN · ${fmt(100 * s.power)} % power`, s.F > D.drive.cap_MN + 1e-6 ? 'bad' : ''),
    hudRow('Distance', `${s.x.toFixed(2)} AU`, `${s.r.toFixed(2)} AU from the Sun`),
    hudRow('Mass', `${fmt(s.m)} t`, `${fmt(D.drive.departure_t - s.m)} t propellant used`),
    hudRow('Attitude', esc(s.attitude.replace('_', ' ').toLowerCase()), `bow ${fmt(s.body_deg)}° from the velocity`),
    hudRow('Plume', plume, `L4 ${(s.l4 * D.ship.l4_wide_m).toFixed(2)} m forward · ${esc(s.l4_state.replace(/_/g, ' ').toLowerCase())}`),
    hudRow('EYE turrets', '', esc(eyes)),
    hudRow('Stern Lance', `${(7.5 + s.lance * (20.7582 - 7.5)).toFixed(1)} m`, `field ${s.field.toLowerCase()} (strength OPEN)`),
    hudRow('Dust, leading stern', sig(lead), `expected breaching grains so far · now ${sig(s.haz)} per h`, lead > D.target_events ? 'bad' : ''),
    hudRow('Dust, Bow Shield', sig(s.cum.brow), `flip side ${sig(s.cum.flip_side)} · EYE windows ${sig(s.cum.eye_windows)}`),
  ].join('');
}

// ---------- drawing ------------------------------------------------------------------------------------------------------------
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  ui.dpr = Math.min(devicePixelRatio || 1, touch ? 1.5 : 2);
  if (w !== ui.cssW || h !== ui.cssH || canvas.width !== Math.round(w * ui.dpr)) {
    ui.cssW = w; ui.cssH = h; canvas.width = Math.round(w * ui.dpr); canvas.height = Math.round(h * ui.dpr);
  }
  const hud = $('#hud');                                    // the free drawing width: left of the HUD where it floats over the stage
  ui.free = hud && getComputedStyle(hud).position === 'absolute' && hud.offsetLeft > w * 0.4 ? hud.offsetLeft - 8 : w;
  ui.dirty = true;
}
function hash(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }

function arrow(x0, y0, x1, y1, col, w = 2) {
  const a = Math.atan2(y1 - y0, x1 - x0), L = Math.hypot(x1 - x0, y1 - y0); if (L < 3) return;
  ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = w;
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1 - 7 * Math.cos(a), y1 - 7 * Math.sin(a)); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x1 - 10 * Math.cos(a - 0.4), y1 - 10 * Math.sin(a - 0.4)); ctx.lineTo(x1 - 10 * Math.cos(a + 0.4), y1 - 10 * Math.sin(a + 0.4)); ctx.fill();
}
function label(t, x, y, col = '#9AA9BA', align = 'left') { ctx.fillStyle = col; ctx.textAlign = align; ctx.fillText(t, x, y); }

// ---------- the steps of the page: one stretch of a replay, with the few words that a first look needs ---------------------------------------
let told = null, nameParts = null, zoom = 1;
const CLOSE_LOOK = 1.7, FILL = 1.3, FILL_PHONE = 1.05, PHONE = 520;
function tell({ scenario = 'ref', from, to, seconds, engines = false }) {
  setScenario(scenario, true); stage.tabIndex = -1;
  told = { to, rate: (to - from) / seconds, engines };
  ui.u = calm ? to : from; ui.dirty = true;
  setPlay(!calm); frame(performance.now());
}
function drawPlainWords(s, F, H) {
  ctx.font = '600 16px system-ui, sans-serif';
  if (s.v > 500) {
    const length = Math.max(24, F * 0.34 * s.v / (0.016 * C)), y = H - 26;
    arrow(16, y, 16 + length, y, COL.vel, 4);
    label(`${fmt(s.v / 1000)} kilometres per second`, 16, y - 14, COL.vel);
  } else label('Standing still', 16, H - 22, COL.vel);
  if (told.engines) drawEngines(s, F - 74, H - 112, 28, 13, false);
}
function placeNames(cx, cy, k, phi, g) {
  const parts = [['Engines', -180, 0], ['Radiators', -80, -30], ['Rings', (g.rings.x[0] + g.rings.x.at(-1)) / 2, 0], ['Front shield', g.brow.face_x, 0]];
  nameParts(parts.map(([name, x, z]) => ({ name, x: cx + k * (x * Math.cos(phi) - z * Math.sin(phi)), y: cy - k * (x * Math.sin(phi) + z * Math.cos(phi)) })));
}
function drawEngines(s, ix, iy, ir, dot, tagged) {
  ctx.strokeStyle = '#3B4B60'; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(ix, iy, ir + dot + 6, 0, 2 * Math.PI); ctx.stroke();
  for (const [e, az] of [['N1', 45], ['N2', 135], ['N3', -45], ['N4', -135]]) {
    const a = az * Math.PI / 180, x = ix - ir * Math.cos(a), y = iy - ir * Math.sin(a), m = s.plumes[e];
    ctx.fillStyle = m === 'WIDE' ? COL.wide : m === 'NARROW' ? COL.narrow : '#2A3747'; ctx.beginPath(); ctx.arc(x, y, dot, 0, 2 * Math.PI); ctx.fill();
    if (tagged) label(e, x, y + (y > iy ? 17 : -9), '#9AA9BA', 'center');
  }
  if (tagged) label('engines from behind', ix, iy + ir + 26, '#9AA9BA', 'center');
}

function draw(s) {
  const W = ui.cssW, H = ui.cssH, g = D.ship, vt = 0.016 * C;
  ctx.setTransform(ui.dpr, 0, 0, ui.dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  ctx.font = `${touch ? 10 : 11}px ui-monospace, monospace`;
  const F = Math.min(W, ui.free || W);
  const k = Math.min(F * 0.62, H * 0.74) / 400 * zoom * (!told ? 1 : F < PHONE ? FILL_PHONE : FILL);           // px per metre: the ship fits turned either way
  const cx = F * 0.5, cy = H * 0.54, phi = s.body_deg * Math.PI / 180;
  const vrel = s.v / vt;
  // dust: illustrative streaks from the velocity side (screen +x), density from the study's breach rate
  const nMax = touch ? 110 : 220;
  const n = s.v > 0 ? Math.round(nMax * Math.max(0, Math.min(1, (Math.log10(s.haz + 1e-6) + 3) / 7))) + (s.v > 0 ? 12 : 0) : 0;
  const braking = s.body_deg > 135 && s.F > 0, wideLit = Object.values(s.plumes).some(m => m === 'WIDE');
  const fdOn = ui.fd && braking && wideLit;
  const len = 6 + 34 * vrel, drift = calm ? 0 : s.disp * (0.15 + 0.9 * vrel);
  ctx.lineWidth = 1;
  for (let i = 0; i < n; i++) {
    let x = ((hash(i) - drift * (0.6 + 0.8 * hash(i + 99))) % 1 + 1) % 1 * (W + 80) - 40, y = hash(i + 7) * H;
    let col = 'rgba(201,162,122,0.75)';
    if (fdOn) {                                            // PROPOSED FD-DPA-P only: charged residue turned aside ahead of the stern
      const sx = x - cx, sy = y - cy;
      if (sx > 200 * k && Math.abs(sy) < (sx - 200 * k) * 0.58 + 60 * k) { y = cy + Math.sign(sy || 1) * ((sx - 200 * k) * 0.58 + 60 * k + 6); col = 'rgba(95,225,240,0.55)'; }
    }
    ctx.strokeStyle = col; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + len, y); ctx.stroke();
  }
  // the ship, in the body frame (metres, +X bow, +Z up), turned by the angle between the bow and the velocity
  ctx.save(); ctx.translate(cx, cy); ctx.scale(k, -k); ctx.rotate(phi);
  const rect = (x0, x1, z0, z1, fill, stroke) => { ctx.fillStyle = fill; ctx.fillRect(x0, z0, x1 - x0, z1 - z0); if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 1 / k; ctx.strokeRect(x0, z0, x1 - x0, z1 - z0); } };
  // plumes first (behind the engines)
  for (const [zc, pair] of [[17.74, ['N1', 'N2']], [-17.74, ['N3', 'N4']]]) {
    const mode = pair.map(e => s.plumes[e]).find(m => m !== 'OFF');
    if (!mode) continue;
    const th = g.theta_deg[mode] * Math.PI / 180, x0 = g.engines[0].l4_aft_x + s.l4 * g.l4_wide_m, Lp = 260, r1 = g.plume_r0 + Lp * Math.tan(th);
    const gr = ctx.createLinearGradient(x0, 0, x0 - Lp, 0), c = mode === 'WIDE' ? '95,225,240' : '216,234,255';
    gr.addColorStop(0, `rgba(${c},0.85)`); gr.addColorStop(1, `rgba(${c},0)`);
    ctx.fillStyle = gr; ctx.beginPath(); ctx.moveTo(x0, zc + g.plume_r0); ctx.lineTo(x0 - Lp, zc + r1); ctx.lineTo(x0 - Lp, zc - r1); ctx.lineTo(x0, zc - g.plume_r0); ctx.fill();
  }
  rect(-166.49, 5.8, -37, -6.5, 'rgba(255,132,60,0.22)', 'rgba(255,132,60,0.5)');      // HOT blade at 270 deg
  rect(-166.49, 5.8, 3.25, 18.5, 'rgba(255,132,60,0.14)', 'rgba(255,132,60,0.35)');     // the 30 and 150 deg blades, foreshortened
  rect(g.hub_aft_x, g.hull.fwd_x, -6.5, 6.5, COL.hull, COL.hullEdge);                     // body
  rect(g.hub_aft_x, -150, -9, 9, COL.hull, COL.hullEdge);                                  // engine hub
  for (const x of g.rings.x) rect(x - 2, x + 2, -30, 30, 'rgba(134,218,149,0.35)', 'rgba(134,218,149,0.7)');
  const faceLine = (nose, rim) => { ctx.moveTo(rim, 45); ctx.lineTo(nose, g.brow.cone_r); ctx.lineTo(nose, -g.brow.cone_r); ctx.lineTo(rim, -45); };
  ctx.fillStyle = 'rgba(231,200,118,0.55)'; ctx.strokeStyle = COL.brow; ctx.lineWidth = 1.4 / k; ctx.beginPath(); faceLine(g.brow.face_x, g.brow.rim_x); ctx.lineTo(g.brow.rim_aft_x, -45); ctx.lineTo(g.brow.rim_aft_x, 45); ctx.closePath(); ctx.fill(); ctx.stroke();
  for (const q of g.brow.layers) { ctx.beginPath(); faceLine(q.x_nose, q.x_rim); ctx.stroke(); }
  ctx.strokeStyle = '#C5C5C8'; ctx.lineWidth = 0.8 / k * 1.6; ctx.beginPath(); for (const z of g.fwd_lance.z) { ctx.moveTo(g.fwd_lance.root_x, z); ctx.lineTo(g.fwd_lance.tip_x, z); } ctx.stroke();
  for (const zc of [17.74, -17.74]) {                                                       // engine pairs (N1/N2 above, N3/N4 below)
    ctx.fillStyle = '#3B4B60'; ctx.strokeStyle = '#8C9DB2'; ctx.lineWidth = 1 / k;
    ctx.beginPath(); ctx.moveTo(-152, zc + 6); ctx.lineTo(-160, zc + g.engine_r); ctx.lineTo(-197, zc + g.engine_r * 0.95); ctx.lineTo(-197, zc - g.engine_r * 0.95);
    ctx.lineTo(-160, zc - g.engine_r); ctx.lineTo(-152, zc - 6); ctx.closePath(); ctx.fill(); ctx.stroke();
    const xl = g.engines[0].l4_aft_x + s.l4 * g.l4_wide_m;                                  // the L4 group (true stroke, 0.99 m)
    rect(xl, xl + 2.7, zc + 9.8, zc + 11.0, '#D99AC9'); rect(xl, xl + 2.7, zc - 11.0, zc - 9.8, '#D99AC9');
  }
  // stern Dust Lance and its field
  const tip = g.stern_lance.root_x - (7.5 + s.lance * (20.7582 - 7.5));
  ctx.strokeStyle = '#C5C5C8'; ctx.lineWidth = Math.max(1.4, 1.6 / k); ctx.beginPath(); ctx.moveTo(g.stern_lance.root_x, 0); ctx.lineTo(tip, 0); ctx.stroke();
  const fieldGlyph = (x, dir, state) => {
    if (told || state === 'OFF') return;
    ctx.strokeStyle = COL.field; ctx.globalAlpha = state === 'DECAYING' ? 0.35 : state === 'STANDBY' ? 0.45 : 0.9;
    ctx.setLineDash(state === 'STANDBY' ? [2 / k, 4 / k] : [5 / k, 3 / k]); ctx.lineWidth = 1.2 / k;
    for (const r of [10, 18, 26]) { ctx.beginPath(); ctx.arc(x, 0, r, dir > 0 ? -1.1 : Math.PI - 1.1, dir > 0 ? 1.1 : Math.PI + 1.1); ctx.stroke(); }
    ctx.setLineDash([]); ctx.globalAlpha = 1;
  };
  fieldGlyph(tip, -1, s.field);
  fieldGlyph(g.fwd_lance.tip_x, 1, s.fwd);
  // EYE turrets, drawn in their own plane: F1/F2 above, F3/F4 below
  if (!told) for (const [t, sgn] of [['F1', 1], ['F3', -1]]) {
    const e = s.eye[t], h = e.h * Math.PI / 180, p = e.p * Math.PI / 180, tu = g.turret;
    const hx = tu.hinge_x, hz = sgn * tu.hinge_r, ox = hx - tu.arm * Math.sin(h), oz = hz - sgn * tu.arm * Math.cos(h);
    ctx.strokeStyle = '#C5C5C8'; ctx.lineWidth = Math.max(1, 0.8 / k * 1.5); ctx.beginPath(); ctx.moveTo(hx, hz); ctx.lineTo(ox, oz); ctx.stroke();
    const ax = Math.cos(p), az = sgn * Math.sin(p);
    ctx.save(); ctx.translate(ox, oz); ctx.rotate(Math.atan2(az, ax));
    ctx.fillStyle = COL.sensor; ctx.globalAlpha = 0.85; ctx.fillRect(-tu.head_len / 2, -tu.head_r, tu.head_len, 2 * tu.head_r); ctx.globalAlpha = 1;
    if (e.lid === 'OPEN') {                                                                 // line of sight
      ctx.strokeStyle = COL.sensor; ctx.setLineDash([6 / k, 4 / k]); ctx.lineWidth = 1 / k; ctx.beginPath(); ctx.moveTo(tu.head_len / 2, 0); ctx.lineTo(140, 0); ctx.stroke(); ctx.setLineDash([]);
    }
    ctx.restore();
  }
  ctx.restore();
  if (nameParts) placeNames(cx, cy, k, phi, g);
  if (told) return drawPlainWords(s, F, H);
  // arrows: velocity and dust in the departure frame (fixed on screen), body axis and thrust on the ship
  const A = Math.min(W, H) * 0.22;
  const bx = Math.cos(phi), by = -Math.sin(phi);
  arrow(cx, cy, cx + bx * A * 1.05, cy + by * A * 1.05, COL.body, 1.5);
  if (s.F > 0) arrow(cx - bx * 14, cy - by * 14 + 10, cx + bx * (A * 0.5 * s.F / D.drive.cap_MN) - bx * 14, cy + by * (A * 0.5 * s.F / D.drive.cap_MN) - by * 14 + 10, COL.thrust, 3);
  const ty = 26;
  if (s.v > 0) {
    arrow(cx - A * 0.6, ty, cx - A * 0.6 + Math.max(16, A * 1.2 * vrel), ty, COL.vel, 3);
    label(`velocity ${fmt(s.v / 1000)} km/s`, cx - A * 0.6, ty - 8, COL.vel);
    arrow(F - 16, ty + 22, F - 16 - Math.max(16, A * 0.8 * vrel), ty + 22, COL.dust, 2);
    label('dust comes from here', F - 16, ty + 40, COL.dust, 'right');
  } else label('at rest in the departure frame', cx, ty, COL.vel, 'center');
  if (fdOn) label(F < 520 ? 'Fictional: drawn, not counted' : 'Fictional: drawn, not counted', F - 16, ty + 58, COL.wide, 'right');
  // inset: the crown from behind (which engines are lit, and how)
  drawEngines(s, F - 58, H - (touch ? 96 : 110), 15, 6, true);
}

// ---------- page ---------------------------------------------------------------------------------------------------------------
function setScenario(id, keep = false) {
  ui.scn = id; S = D.scenarios.find(x => x.id === id); R = S.rows;
  for (const b of $$('[data-scn]')) b.setAttribute('aria-pressed', b.dataset.scn === id);
  $('#mr-line').textContent = S.line;
  phasesEl.innerHTML = S.spans.map((sp, n) => `<li><button type="button" data-span="${n}">${esc(sp.phase.replace('_', ' ').toLowerCase())}`
    + `<small>${sp.t1 - sp.t0 >= 86400 ? sig((sp.t1 - sp.t0) / 86400, 3) + ' d' : sp.t1 - sp.t0 >= 3600 ? sig((sp.t1 - sp.t0) / 3600, 2) + ' h' : fmt(sp.t1 - sp.t0) + ' s'}</small></button></li>`).join('');
  if (!keep) ui.u = 0;
  ui.span = -1; ui.dirty = true;
}
function seekSpan(n) { const sp = S.spans[n]; const d = S.clock[n][1]; ui.u = d + 1e-3; ui.dirty = true; if (!ui.playing) frame(performance.now()); }
function setPlay(p) { ui.playing = p && !document.hidden; playBtn.textContent = ui.playing ? '❚❚' : '▶'; playBtn.setAttribute('aria-label', ui.playing ? 'Pause' : 'Play'); if (ui.playing) { ui.last = performance.now(); requestAnimationFrame(frame); } }

function frame(now) {
  if (ui.playing) {
    const end = told?.to ?? total(S);
    ui.u += Math.min(0.1, (now - ui.last) / 1000) * (told?.rate ?? 1); ui.last = now;
    if (ui.u >= end) { ui.u = end; setPlay(false); }
    ui.dirty = true;
  }
  if (ui.dirty) {
    const t0 = performance.now();
    const s = stateAt(S, ui.u);
    draw(s);
    if (now - ui.hudAt > 90 || !ui.playing) { paintHud(s); ui.hudAt = now; }
    const n = spanAt(S, s.t);
    if (n !== ui.span) {
      ui.span = n; cap.textContent = S.spans[n].caption;
      $$('button', phasesEl).forEach((b, k) => { b.classList.toggle('past', k < n); b.toggleAttribute('aria-current', k === n); });
    }
    scrub.value = Math.round(1000 * ui.u / total(S));
    clock.textContent = `${fmt(ui.u, 1)} / ${fmt(total(S))} s · ${rate(S.spans[n])}`;
    window.__mission.stats = { cpu_ms: performance.now() - t0, dpr: ui.dpr, w: canvas.width, h: canvas.height };
    ui.dirty = false;
  }
  if (ui.playing) requestAnimationFrame(frame);
}

async function start() {
  try {
    D = await (await fetch(DATA)).json();
  } catch (err) { cap.textContent = 'The replay data could not be loaded; the tables below hold every number.'; return; }
  E = D.enums;
  stage.classList.add('live');
  setScenario('ref');
  resize();
  new ResizeObserver(() => { resize(); if (!ui.playing) frame(performance.now()); }).observe(canvas);
  $$('[data-scn]').forEach(b => b.addEventListener('click', () => { setScenario(b.dataset.scn); setPlay(!calm); frame(performance.now()); }));
  phasesEl.addEventListener('click', ev => { const b = ev.target.closest('[data-span]'); if (b) seekSpan(+b.dataset.span); });
  playBtn.addEventListener('click', () => { if (!ui.playing && ui.u >= total(S)) ui.u = 0; setPlay(!ui.playing); });
  $('#restart').addEventListener('click', () => { ui.u = 0; ui.dirty = true; setPlay(!calm); frame(performance.now()); });
  scrub.addEventListener('input', ev => { ui.u = (+ev.target.value / 1000) * total(S); setPlay(false); ui.dirty = true; frame(performance.now()); });
  $('#fd').addEventListener('change', ev => { ui.fd = ev.target.checked; ui.dirty = true; if (!ui.playing) frame(performance.now()); });
  stage.tabIndex = 0;
  stage.addEventListener('keydown', ev => {
    if (told) return;
    const step = { ArrowRight: 1, ArrowLeft: -1 }[ev.key];
    if (ev.key === ' ') { ev.preventDefault(); setPlay(!ui.playing); }
    else if (step) { ev.preventDefault(); ui.u = Math.max(0, Math.min(total(S), ui.u + step)); ui.dirty = true; frame(performance.now()); }
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) setPlay(false); });
  if (calm) seekSpan(S.spans.findIndex(sp => sp.phase === 'BRAKING')); else if ($('#q')?.dataset.mode !== 'steps') setPlay(true);
  frame(performance.now());
  window.__mission.ready = true;
}

window.__mission = {
  ready: false, stats: null,
  get data() { return D; },
  get scn() { return ui.scn; },
  tell,
  tellFreely: () => { told = null; zoom = 1; stage.tabIndex = 0; setScenario('ref'); setPlay(!calm); frame(performance.now()); },
  look: close => { zoom = close ? CLOSE_LOOK : 1; ui.dirty = true; if (!ui.playing) frame(performance.now()); },
  named: place => { nameParts = place; ui.dirty = true; if (!ui.playing) frame(performance.now()); },
  days: (id, phase) => { const sp = D.scenarios.find(x => x.id === id).spans.find(x => x.phase === phase); return (sp.t1 - sp.t0) / 86400; },
  scenario: id => { setScenario(id); setPlay(false); frame(performance.now()); },
  seek: u => { ui.u = u; ui.dirty = true; setPlay(false); frame(performance.now()); },
  seekSpan: n => { setPlay(false); seekSpan(n); },
  state: () => stateAt(S, ui.u),
  at: (id, u) => stateAt(D.scenarios.find(x => x.id === id), u),
  total: () => total(S),
  pause: () => setPlay(false),
  fd: on => { $('#fd').checked = on; ui.fd = on; ui.dirty = true; frame(performance.now()); },
};
start();
