// Simulations · Dust Protection System (engineering/protection/, DUST-6, issue #67). tools/story_protection.py writes the page and
// protection.json from the DUST-5 candidate (lab/variants/whole-ship-dust-protection, results/dws.json and states.json). This script only
// draws it: the ship to scale on a 2-D side view and a view from behind, one of the eight coordinated states at a time. It computes no
// physics and adds no number: every value shown is a field of protection.json. Grains are illustrative streaks; their density follows the
// state's breach rate on a log scale. Fiction (Lance fields, plume umbrella, Veil, Crown role) is drawn dashed, only in the Fiction view,
// with zero credit. No WebGL, no model download. window.__protection is the hook for the browser checks.
const DATA = 'protection.json';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const touch = matchMedia('(pointer: coarse)').matches;
const C = 299792458;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const fmt = (v, d = 0) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const cnt = v => (v >= 10 ? fmt(v) : v > 0 ? String(+v.toPrecision(2)) : '0');

// DUST-3 visual language: roles by colour and shape; velocity yellow, thrust green, the leading face red; fiction always dashed pink.
const COL = { vel: '#E7D36A', thrust: '#86DA95', lead: '#FF7F73', dust: '#C5C5C8', passive: '#E7C876', sensing: '#59E7EF', charged: '#8C83C5',
  fiction: '#D99AC9', narrow: '#D8EAFF', wide: '#5FE1F0', hull: '#263445', hullEdge: '#55667B', blade: 'rgba(255,132,60,', ring: 'rgba(134,218,149,',
  engine: '#34445A', engineEdge: '#8C9DB2', ghost: 'rgba(154,169,186,0.45)', text: '#C9D4E0', muted: '#9AA9BA' };
const BELOW_VIEW_BUTTON = 80;
const COMP = { front: 'Front layers', bow: 'Bow Shield', cover: 'Rim Back Cover', stern: 'Stern Shield', armour: 'Engine Armour', net: 'Strike Net', eye: 'EYE turrets', lance: 'Lances' };
const COMP_COL = { front: COL.passive, bow: COL.passive, cover: COL.passive, stern: COL.passive, armour: '#F0A860', net: COL.sensing, eye: COL.sensing, lance: '#C5C5C8' };
const TITLE = { STOWED: 'At rest', ACCELERATION: 'Acceleration', COAST: 'Coast', SURVEY: 'Survey', FLIP: 'Flip', BRAKING: 'Braking', ENGINE_OUT: 'Engine out',
  POWER_LOSS: 'Power loss' };
const EYE_WORD = { STOWED: 'stowed', DEPLOYING: 'swinging', FORWARD: 'looking ahead', AFT: 'looking aft', OFF_AXIS: 'leaning out 35°', FAULT_HELD: 'held',
  POWER_LOSS: 'spring-stowing' };
const FRAMES = { ship: { x: -5, z: 0, wx: 440, wz: 120 }, bow: { x: 196, z: 0, wx: 84, wz: 104 }, stern: { x: -190, z: 0, wx: 64, wz: 104 } };

const stage = $('#stage'), side = $('#dp-side'), aft = $('#dp-aft'), sctx = side.getContext('2d'), actx = aft.getContext('2d');
const hud = $('#hud'), cap = $('#cap'), banner = $('#banner'), note = $('#layer-note');
let D, G, ui = { i: 1, view: 'baseline', frame: 'ship', on: new Set(Object.keys(COMP)), hot: null, phi: 0, phiTo: 0, t: 0, last: 0,
  playing: false, playAt: 0, plain: false, names: true, counts: true, dpr: 1, w: 0, h: 0, aw: 0, ah: 0, dirty: true };
const S = () => D.states[ui.i];
const fiction = () => ui.view === 'fiction';
const cellOf = (s, id) => (s.layers.find(l => l.id === id) || {}).cell || 'X';
const acts = (s, id) => cellOf(s, id) === 'A';

// ---------- the state's attitude: the body angle on screen (velocity always to the right) --------------------------------------
function attitudeDeg(s) { return s.id === 'FLIP' ? 90 : s.attitude === 'ENGINE_FIRST' ? 180 : 0; }

// ---------- HUD, caption, notes --------------------------------------------------------------------------------------------------
function hrow(label, value, extra = '', cls = '') { return `<div class="hrow ${cls}"><span>${label}</span><b>${value}</b>${extra ? `<i>${extra}</i>` : ''}</div>`; }
function paintText() {
  const s = S(), m = s.mechanisms, v = s.row.v_m_s;
  const lit = m.plumes.map((p, k) => `N${k + 1} ${p.toLowerCase()}`).join(' · ');
  const eyes = m.turrets.map((t, k) => `F${k + 1} ${EYE_WORD[t.state] || t.state.toLowerCase()}${t.lid === 'OPEN' ? ', lid open' : ''}`);
  const unc = s.uncovered.map(u => hrow(esc(u.where.split(' (')[0]), cnt(u.events_leg), `grains per leg · ${esc(u.note)}`, u.events_leg > D.rule ? 'bad' : ''));
  hud.innerHTML = [
    hrow('State', esc(TITLE[s.id]), `flight phase: ${esc(s.dpa4_phase.toLowerCase())} · ${esc(s.scenario === 'ref' ? 'earlier flight plan' : s.scenario.replace('_', ' ') + ' scenario')}`),
    hrow('Attitude', s.id === 'FLIP' ? 'turning' : esc(s.attitude.replace('_', ' ').toLowerCase())),
    hrow('Leads', '', esc(s.leads)),
    hrow('Speed', v > 0 ? `${fmt(v / 1000)} km/s` : 'docked', v > 0 ? `${(v / C).toFixed(4)} c` : ''),
    hrow('Breach rate', v > 0 ? `${cnt(s.row.hazard_rate)} /h` : '—', 'grains per hour that would breach a bare face (model)'),
    hrow('Engines', m.plumes.every(p => p === 'OFF') ? 'off' : `${m.plumes.filter(p => p !== 'OFF').length} lit`, esc(lit) + ` · L4 ${esc(m.l4.replace('_', ' ').toLowerCase())}`),
    hrow('EYE turrets', `${m.turrets.filter(t => t.state !== 'STOWED').length} out`, esc(eyes.join(' · '))),
    hrow('Stern Lance', esc(m.lance.replace('_', ' ').toLowerCase()), fiction() ? `field ${esc(m.field.toLowerCase())}: fictional, zero credit` : 'its field is not counted'),
    ...(unc.length ? ['<div class="hsub">Gets through</div>', ...unc] : [hrow('Gets through', 'none')]),
  ].join('');
  cap.innerHTML = `<b>${esc(TITLE[s.id])}</b><span>${esc(s.caption)}</span>`;
  banner.textContent = fiction()
    ? 'With fiction: dashed layers are fictional ideas. They count zero.'
    : 'Physics only: passive layers only. No active protection credit.';
  banner.dataset.view = ui.view;
  side.setAttribute('aria-label', `Side view, ${TITLE[s.id]}: ${s.caption} Leading: ${s.leads}.`);
  layerNote();
}

// what a switched-off layer leaves bare in this state (counts only where the lab has one)
function layerNote() {
  const s = S(), off = Object.keys(COMP).filter(k => !ui.on.has(k)), ef = s.attitude === 'ENGINE_FIRST' && s.id !== 'STOWED', bf = s.attitude === 'BOW_FIRST' && s.id !== 'STOWED';
  const x = D.exposure.reference, out = [];
  for (const k of off) {
    if ((k === 'stern' || k === 'armour') && ef) out.push(`Without the Stern Shield and Engine Armour one leg of the earlier flight plan puts about ${cnt(x.engine_fronts)} grains through the engine fronts and ${cnt(x.stern_disc)} through the rest of the stern, against a budget of ${D.rule} (DUST-4).`);
    else if (k === 'front' && bf) out.push(`Without the front layers every grain hits the Bow Shield whole. With only the near layer left, ${cnt(D.front.near_layer_only)} grains per leg get through instead of ${cnt(D.front.counts.expected)}.`);
    else if (k === 'bow' && bf) out.push('Without the Bow Shield every grain meets the tanks, rings and radiators head on. The model has no bare-bow count: it was never a design.');
    else if (k === 'cover' && ef) out.push(`Without the Rim Back Cover about ${cnt(D.front.back.nothing.expected)} grains per leg get into the back of the Bow Shield rim, instead of ${cnt(D.front.back.rim_back_cover.expected)}.`);
    else if (k === 'net') out.push('Without the Strike Net no hit is recorded: repair and the emergency rules lose their trigger.');
    else if (k === 'eye') out.push('Without the EYE turrets there is no look ahead: course and attitude decisions lose their cue.');
    else if (k === 'lance') out.push('The forward lances hold the front layers. Their field counts zero either way.');
    else out.push(`${COMP[k]} does not lead in this state: switching it off changes nothing here.`);
  }
  note.textContent = [...new Set(out)].join(' ');
}

// ---------- canvas setup ----------------------------------------------------------------------------------------------------------
function resize() {
  ui.dpr = Math.min(devicePixelRatio || 1, touch ? 1.5 : 2);
  for (const [c, wk, hk] of [[side, 'w', 'h'], [aft, 'aw', 'ah']]) {
    const w = c.clientWidth, h = c.clientHeight;
    ui[wk] = w; ui[hk] = h; c.width = Math.round(w * ui.dpr); c.height = Math.round(h * ui.dpr);
  }
  const bar = $('.dp-side'), hb = bar.getBoundingClientRect(), sb = stage.getBoundingClientRect();
  ui.free = getComputedStyle(bar).position === 'absolute' && hb.left - sb.left > ui.w * 0.45 ? hb.left - sb.left - 8 : ui.w;
  ui.dirty = true;
}
function hash(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
function arrow(ctx, x0, y0, x1, y1, col, w = 2) {
  const a = Math.atan2(y1 - y0, x1 - x0); if (Math.hypot(x1 - x0, y1 - y0) < 4) return;
  ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = w;
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1 - 7 * Math.cos(a), y1 - 7 * Math.sin(a)); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x1 - 11 * Math.cos(a - 0.4), y1 - 11 * Math.sin(a - 0.4)); ctx.lineTo(x1 - 11 * Math.cos(a + 0.4), y1 - 11 * Math.sin(a + 0.4)); ctx.fill();
}
function text(ctx, t, x, y, col = COL.muted, align = 'left', bold = false) {
  ctx.font = `${bold ? '600 ' : ''}${ui.plain ? '14px Inter, system-ui, sans-serif' : '12px ui-monospace, SFMono-Regular, Menlo, monospace'}`;
  if (ctx === sctx && ui.free) {                                    // keep side-view labels clear of the docked panels
    const w = ctx.measureText(t).width, x0 = align === 'left' ? x : align === 'right' ? x - w : x - w / 2;
    x += Math.min(0, ui.free - 6 - (x0 + w)) + Math.max(0, 6 - x0);
  }
  ctx.textAlign = align; ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(5,7,11,0.85)'; ctx.strokeText(t, x, y); ctx.fillStyle = col; ctx.fillText(t, x, y);
}

// ---------- side view ----------------------------------------------------------------------------------------------------------
// ship frame (x bow, z dorsal, metres) -> screen: centred on the framing point, turned by the attitude angle, velocity to screen right.
function sideTransform() {
  const W = ui.free || ui.w, H = ui.h, f = FRAMES[ui.frame];
  const phi = ui.phi * Math.PI / 180, c = Math.cos(phi), s = Math.sin(phi), ac = Math.abs(c), as = Math.abs(s);
  const lead = ui.frame === 'ship' ? 0.1 : 0;                                                        // room ahead of the leading face for plumes and labels
  const k = Math.min((W * (1 - lead) - 24) / (f.wx * ac + f.wz * as), (H - 70) / (f.wx * as + f.wz * ac));     // the framed box fits turned either way
  const cx = W * (0.5 - lead / 2), cy = 26 + (H - 70) * 0.5 + 18;
  const P = (x, z) => [cx + ((x - f.x) * c - (z - f.z) * s) * k, cy - ((x - f.x) * s + (z - f.z) * c) * k];
  return { k, P, phi, cx, cy, W, H };
}
function poly(ctx, T, pts, fill, stroke, lw = 1, dash = null) {
  ctx.beginPath(); pts.forEach(([x, z], i) => { const [a, b] = T.P(x, z); i ? ctx.lineTo(a, b) : ctx.moveTo(a, b); }); ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.setLineDash(dash || []); ctx.stroke(); ctx.setLineDash([]); }
}
const box = (x0, x1, z0, z1) => [[x0, z0], [x1, z0], [x1, z1], [x0, z1]];
function line(ctx, T, x0, z0, x1, z1, col, lw = 1, dash = null) {
  const [a, b] = T.P(x0, z0), [c, d] = T.P(x1, z1);
  ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.setLineDash(dash || []); ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke(); ctx.setLineDash([]);
}
// a plate drawn at least `px` pixels thick whatever the scale (the real plates are centimetres)
const plate = (T, x, z0, z1, px) => box(x - px / T.k / 2, x + px / T.k / 2, z0, z1);
function compStyle(key, s, leadKeys) {
  const off = !ui.on.has(key), hot = ui.hot === key, lead = leadKeys.includes(key);
  if (off) return { fill: null, stroke: COL.ghost, dash: [4, 4], lw: 1 };
  const c = COMP_COL[key];
  return { fill: c, stroke: hot ? '#FFFFFF' : c, dash: null, lw: hot ? 2.5 : 1, alpha: hot || lead ? 1 : 0.8 };
}
function leadKeys(s) {
  if (s.id === 'STOWED') return [];
  if (s.id === 'FLIP') return ['net'];
  return s.attitude === 'BOW_FIRST' ? ['front', 'bow'] : ['stern', 'armour', 'cover'];
}

const CURTAIN_M = 390, CURTAIN_AHEAD_M = 230;
const curtainX = T => Math.min(T.W - 26, T.cx + CURTAIN_AHEAD_M * T.k);
function drawSide(dt) {
  const s = S(), m = s.mechanisms, ctx = sctx, T = sideTransform(), g = G, k = T.k;
  ctx.setTransform(ui.dpr, 0, 0, ui.dpr, 0, 0); ctx.clearRect(0, 0, ui.w, ui.h);
  const v = s.row.v_m_s, vrel = v / (0.016 * C), lk = leadKeys(s);

  // incoming grains: straight streaks from the velocity side, moving to screen left (ship frame); density from the breach rate
  if (v > 0) {
    const n = Math.round((touch ? 70 : 140) * Math.max(0.12, Math.min(1, (Math.log10(s.row.hazard_rate + 1e-6) + 3) / 4.5)));
    const len = 8 + 30 * vrel, drift = calm ? 0 : ui.t * (0.25 + 0.6 * vrel);
    ctx.strokeStyle = COL.dust; ctx.lineWidth = 1;
    const wall = ui.curtain ? curtainX(T) : -Infinity;
    for (let i = 0; i < n; i++) {
      const x = ((hash(i) - drift * (0.6 + 0.8 * hash(i + 99))) % 1 + 1) % 1 * (T.W + 60) - 30, y = hash(i + 7) * ui.h;
      if (x < wall && Math.abs(y - T.cy) < CURTAIN_M / 2 * k) continue;
      ctx.globalAlpha = 0.25 + 0.45 * hash(i + 3); ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + len, y); ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }

  // plumes (real exhaust, both views): NARROW white, WIDE cyan; behind the engines
  const th = g.theta_deg, ex0 = g.engines[0].l4_aft_x;
  [[0, 1], [1, 1], [2, -1], [3, -1]].forEach(([e, sg]) => {
    const mode = m.plumes[e]; if (mode === 'OFF') return;
    const zc = sg * 17.74, t = Math.tan(th[mode] * Math.PI / 180), Lp = 240, r0 = g.plume_r0;
    const grd = ctx.createLinearGradient(...T.P(ex0, zc), ...T.P(ex0 - Lp, zc));
    const c = mode === 'WIDE' ? '95,225,240' : '216,234,255';
    grd.addColorStop(0, `rgba(${c},${ui.frame === 'ship' ? 0.38 : 0.2})`); grd.addColorStop(1, `rgba(${c},0)`);
    poly(ctx, T, [[ex0, zc + r0], [ex0 - Lp, zc + r0 + Lp * t], [ex0 - Lp, zc - r0 - Lp * t], [ex0, zc - r0]], grd, null);
  });

  // structure for context (not toggled): radiator blades, body, rings, engine hub and engines
  poly(ctx, T, box(-166.49, 5.8, -37, -6.5), COL.blade + '0.11)', COL.blade + '0.40)');
  poly(ctx, T, box(-166.49, 5.8, 3.25, 18.5), COL.blade + '0.07)', COL.blade + '0.28)');
  { const [a, b] = T.P(-80, -30); if (ui.frame === 'ship' && !(ui.plain && s.id === 'FLIP')) text(ctx, 'radiators', a, b, 'rgba(255,132,60,0.8)', 'center'); }
  const hg = ctx.createLinearGradient(...T.P(0, 6.5), ...T.P(0, -6.5));
  hg.addColorStop(0, '#3A4A5E'); hg.addColorStop(0.5, COL.hull); hg.addColorStop(1, '#1A2431');
  poly(ctx, T, box(g.hub_aft_x, g.hull.fwd_x, -6.5, 6.5), hg, COL.hullEdge);
  poly(ctx, T, box(g.hub_aft_x, -150, -9, 9), hg, COL.hullEdge);
  for (const x of g.rings.x) poly(ctx, T, box(x - 2, x + 2, -30, 30), COL.ring + '0.30)', COL.ring + '0.70)');
  for (const zc of [17.74, -17.74]) {
    const er = g.engine_r;
    poly(ctx, T, [[-152, zc + 6], [-160, zc + er], [-197, zc + er * 0.95], [-197, zc - er * 0.95], [-160, zc - er], [-152, zc - 6]], '#34445A', COL.engineEdge);
    const xl = ex0 + (m.l4.startsWith('WIDE') ? g.l4_wide_m : 0);
    poly(ctx, T, box(xl, xl + 2.7, zc + 9.8, zc + 11.0), '#B07AA4'); poly(ctx, T, box(xl, xl + 2.7, zc - 11.0, zc - 9.8), '#B07AA4');
  }

  // ---- the protection layers ----
  const st = (key, fn) => { const y = compStyle(key, s, lk); ctx.globalAlpha = y.alpha || 1; fn(y); ctx.globalAlpha = 1; };
  const br = g.brow, faceLine = nose => br.profile.toReversed().map(([sag, z]) => [nose - sag, z]);
  st('bow', y => poly(ctx, T, [...faceLine(br.face_x), [br.rim_aft_x, -br.radius], [br.rim_aft_x, br.radius]], y.fill ? 'rgba(231,200,118,0.55)' : null, y.stroke, y.lw, y.dash));
  st('front', y => {
    for (const q of br.layers) {
      ctx.beginPath(); faceLine(q.x_nose).forEach(([x, z], i) => { const [a, b] = T.P(x, z); i ? ctx.lineTo(a, b) : ctx.moveTo(a, b); });
      ctx.strokeStyle = y.fill ? COL.passive : COL.ghost; ctx.lineWidth = Math.max(1.5, 0.4 * k); ctx.setLineDash(y.dash || []); ctx.stroke(); ctx.setLineDash([]);
    }
  });
  const cv = g.cover;
  st('cover', y => { for (const sg of [1, -1]) poly(ctx, T, plate(T, cv.x, sg * cv.r[0], sg * cv.r[1], Math.max(3, 0.6 * k)), y.fill, y.stroke, y.lw, y.dash); });
  // Stern Shield: the segmented disc on eight posts from the Crown hub aft face
  const sn = g.stern;
  st('stern', y => {
    for (const sg of [1, -1]) {
      line(ctx, T, g.hub_aft_x, sg * sn.posts.r, sn.x, sg * sn.posts.r, y.fill ? 'rgba(231,200,118,0.6)' : COL.ghost, 1, y.dash);
      const half = sn.profile.filter(([, z]) => z >= sn.lance_port_r), thick = Math.max(3, 0.8 * k) / T.k; poly(ctx, T, [...half.map(([x, z]) => [x, sg * z]), ...half.toReversed().map(([x, z]) => [x + thick, sg * z])], y.fill, y.stroke, y.lw, y.dash);
    }
  });
  // Engine Armour: the plate on each cowl ring (r_in to the lip), seen edge-on
  const am = g.armour;
  st('armour', y => {
    for (const zc of [17.74, -17.74]) for (const sg of [1, -1])
      poly(ctx, T, plate(T, am.x, zc + sg * am.r_in, zc + sg * am.lip_r, Math.max(3, 0.7 * k)), y.fill, y.stroke, y.lw, y.dash);
  });
  // forward Lance and stern Lance masts
  const sl = g.stern_lance, len = m.lance === 'STOWED' ? g.stern_lance_m.stowed : g.stern_lance_m.deployed;
  st('lance', y => {
    for (const z of g.fwd_lance.z) line(ctx, T, g.fwd_lance.root_x, z, g.fwd_lance.tip_x, z, y.fill ? '#D5DDE6' : COL.ghost, Math.max(1, 0.5 * k), y.dash);
    line(ctx, T, sl.root_x, 0, sl.root_x - len, 0, y.fill ? '#D5DDE6' : COL.ghost, Math.max(1.5, 0.9 * k), y.dash);
  });
  // EYE turrets (F1/F2 above, F3/F4 below): arm from the hinge, head along its polar angle, line of sight when the lid is open
  st('eye', y => {
    const tu = g.turret;
    m.turrets.forEach((e, idx) => {
      const sgn = idx < 2 ? 1 : -1, h = e.hinge_deg * Math.PI / 180, p = e.polar_deg * Math.PI / 180;
      const hx = tu.hinge_x, hz = sgn * tu.hinge_r, ox = hx - tu.arm * Math.sin(h), oz = hz - sgn * tu.arm * Math.cos(h);
      line(ctx, T, hx, hz, ox, oz, y.fill ? '#C5C5C8' : COL.ghost, Math.max(1, 0.5 * k), y.dash);
      const ax = Math.cos(p), az = sgn * Math.sin(p), nx = -az, nz = ax, L = tu.head_len / 2, R = tu.head_r;
      poly(ctx, T, [[ox - ax * L + nx * R, oz - az * L + nz * R], [ox + ax * L + nx * R, oz + az * L + nz * R], [ox + ax * L - nx * R, oz + az * L - nz * R],
        [ox - ax * L - nx * R, oz - az * L - nz * R]], y.fill, y.stroke, y.lw, y.dash);
      if (y.fill && e.lid === 'OPEN') {
        const r = ui.frame === 'bow' ? 60 : 140, wob = calm ? 0 : 0.03 * Math.sin(ui.t * 0.6 + idx);
        const a1 = Math.atan2(az, ax) + wob, x1 = ox + Math.cos(a1) * r, z1 = oz + Math.sin(a1) * r;
        line(ctx, T, ox + ax * L, oz + az * L, x1, z1, COL.sensing, 1.2, [6, 4]);
      }
    });
  });
  // Strike Net tiles (every face): small squares; bright on the faces that lead
  st('net', y => {
    const sz = Math.max(2.5, Math.min(6, 0.5 * k));
    for (const [x, , z] of g.net.tiles) {
      const [a, b] = T.P(x, z);
      ctx.fillStyle = y.fill ? COL.sensing : COL.ghost; ctx.globalAlpha = y.fill ? (acts(s, 'L06') ? 0.95 : 0.5) : 0.6;
      ctx.fillRect(a - sz / 2, b - sz / 2, sz, sz);
    }
    ctx.globalAlpha = 1;
  });

  // ---- fiction overlay (dashed, zero credit) ----
  if (fiction()) {
    const fx = new Set(s.fiction.map(f => f.id));
    const dash = [6, 4];
    ctx.lineWidth = 1.4;
    const glyph = (x, dir, label) => {
      ctx.strokeStyle = COL.charged; ctx.setLineDash(dash);
      for (const r of [8, 15, 22]) { ctx.beginPath(); const [a, b] = T.P(x, 0); ctx.arc(a, b, r * k, (dir > 0 ? -1.1 : Math.PI - 1.1) - T.phi, (dir > 0 ? 1.1 : Math.PI + 1.1) - T.phi); ctx.stroke(); }
      ctx.setLineDash([]); const [a, b] = T.P(x + dir * 26, 0); text(ctx, label, a, b - 8, COL.charged, 'center');
    };
    if (fx.has('L10') || m.forward_field === 'ON' && s.attitude === 'BOW_FIRST' && s.id !== 'STOWED') glyph(g.fwd_lance.tip_x, 1, 'Lance field · zero credit');
    if (fx.has('L11')) glyph(sl.root_x - len, -1, 'Lance field · zero credit');
    if (fx.has('L14')) {
      ctx.strokeStyle = COL.fiction; ctx.setLineDash(dash); ctx.lineWidth = 1.4;
      poly(ctx, T, [[ex0 - 4, 48], [ex0 - 90, 70], [ex0 - 90, -70], [ex0 - 4, -48]], 'rgba(217,154,201,0.08)', COL.fiction, 1.4, dash);
      const [a, b] = T.P(ex0 - 60, -76); text(ctx, 'protective plume · zero credit', a, b, COL.fiction, 'center');
    }
    if (fx.has('L05')) {
      const [a, b] = T.P(br.face_x + 120, 0); ctx.strokeStyle = COL.fiction; ctx.setLineDash(dash);
      ctx.beginPath(); ctx.ellipse(a, b, 10 * k, 50 * k, -T.phi, 0, 2 * Math.PI); ctx.stroke(); ctx.setLineDash([]);
      text(ctx, 'Veil, far ahead · zero credit', a, b - 56 * k * Math.abs(Math.cos(T.phi)) - 6, COL.fiction, 'center');
    }
    if (fx.has('L08')) for (const sg of [1, -1]) {
      const [a, b] = T.P(br.rim_x + 3, sg * 42.6); ctx.strokeStyle = COL.fiction; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(a - 6, b - 6); ctx.lineTo(a + 6, b); ctx.lineTo(a - 6, b + 6); ctx.stroke(); ctx.setLineDash([]);
      if (sg > 0) text(ctx, 'dust guns · zero credit', a, b - 12, COL.fiction, 'center');
    }
  }

  if (ui.curtain) {
    const x = curtainX(T), half = CURTAIN_M / 2 * k; ctx.strokeStyle = '#cfe6ff'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, T.cy - half); ctx.lineTo(x, T.cy + half); ctx.stroke();
    ctx.fillStyle = '#d5bd85'; for (const y of [-half, half]) { ctx.beginPath(); ctx.arc(x, T.cy + y, 4, 0, 7); ctx.fill(); }
    if (ui.names) text(ctx, 'Curtain', x - 8, Math.max(70, T.cy - half + 16), '#cfe6ff', 'right', true);
  }
  if (ui.scouts) for (const dy of [-0.24, 0, 0.24]) {
    const x = T.W - 34, y = T.cy + dy * ui.h; ctx.strokeStyle = COL.sensing; ctx.setLineDash([5, 5]); ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(T.P(G.turret.hinge_x, 0)[0], T.cy); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = COL.sensing; ctx.beginPath(); ctx.moveTo(x + 8, y); ctx.lineTo(x, y - 6); ctx.lineTo(x - 8, y); ctx.lineTo(x, y + 6); ctx.fill(); if (ui.names && !dy) text(ctx, 'Scouts', x, y - 12, COL.sensing, 'center', true);
  }

  // ---- what is not covered (Science Baseline: always shown) ----
  for (const u of ui.counts ? s.uncovered : []) {
    ctx.strokeStyle = COL.lead; ctx.fillStyle = 'rgba(255,127,115,0.18)'; ctx.lineWidth = 2;
    if (u.zone === 'GAP-BOW') {
      const [a, b] = T.P(br.layers.at(-1).x_nose, -60); text(ctx, `≈${cnt(u.events_leg)} grains/leg get past`, a, Math.min(b + 26, ui.h - (ui.w < 700 ? 40 : 120)), u.events_leg > D.rule ? COL.lead : COL.text, 'center', true);
    } else if (u.zone === 'ENGINE_BORES') {
      for (const zc of [17.74, -17.74]) { const [a, b] = T.P(am.x - 1, zc); ctx.beginPath(); ctx.arc(a, b, Math.max(4, am.r_in * k), 0, 2 * Math.PI); ctx.fill(); ctx.stroke(); }
      const [a, b] = T.P(am.x + 4, -34); text(ctx, `bores: ≈${cnt(u.events_leg)}/leg`, a, b, COL.lead, Math.cos(T.phi) >= 0 ? 'left' : 'right', true);   // on the hull side, clear of the plume and the panels
    } else if (u.zone === 'FLIP_SIDE') {
      line(ctx, T, -190, -40, 178, -40, COL.lead, 3);
      const [a, b] = T.P(0, -46); text(ctx, `side, no stand-off: ${cnt(u.events_leg)}/leg (300 s)`, a, b + 14, COL.lead, 'center', true);
    }
  }
  // the leading face (red), as the DPA film draws it
  if (s.id !== 'STOWED' && s.id !== 'FLIP') {
    if (s.attitude === 'ENGINE_FIRST') line(ctx, T, am.x - 4, 45, am.x - 4, -45, COL.lead, 3);
  }

  // ---- labels on the protection parts (the highlighted one, and the leading ones) ----
  const lab = {      // anchor on the part, label outside the hull envelope
    front: [[br.layers.at(-1).x_nose, 10], [br.layers.at(-1).x_nose - 2, 58]], bow: [[br.rim_x, -44], [br.rim_x - 12, -58]], cover: [[cv.x, -42], [cv.x - 6, -58]], stern: [[sn.x, 33], [sn.x + 4, 58]],
    armour: [[am.x, -17.74 - am.lip_r], [am.x - 2, -58]], net: [[sn.x - 0.1, -4], [sn.x + 16, -66]],
    eye: [[g.turret.hinge_x, g.turret.hinge_r], [g.turret.hinge_x - 16, 66]], lance: [[sl.root_x - len, 0], [sl.root_x - len - 4, 66]],
  };
  const inFrame = key => ui.frame === 'ship' || Math.abs(lab[key][0][0] - FRAMES[ui.frame].x) < FRAMES[ui.frame].wx * 0.6;
  const show = !ui.names ? [] : ui.hot ? [ui.hot] : (ui.frame === 'ship' || ui.plain ? lk.filter(k => k !== 'net') : Object.keys(lab).filter(inFrame));
  for (const key of show) {
    if (!lab[key]) continue;
    const [a, b] = T.P(...lab[key][0]); let [c, d] = T.P(...lab[key][1]);
    c = Math.max(60, Math.min(T.W - 60, c)); d = Math.max(ui.plain ? BELOW_VIEW_BUTTON : 64, Math.min(ui.h - (touch || ui.w < 700 ? 60 : 150), d));
    if (a < 0 || a > T.W || b < 0 || b > ui.h) continue;
    ctx.strokeStyle = ui.on.has(key) ? COMP_COL[key] : COL.ghost; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(a, b); ctx.lineTo(c, d); ctx.stroke();
    text(ctx, COMP[key] + (ui.on.has(key) ? '' : ' (off)'), c, d + (d > b ? 12 : -4), ui.on.has(key) ? COMP_COL[key] : COL.muted, 'center', true);
  }

  // ---- arrows: velocity in the departure frame (screen right), thrust on the ship along the body axis ----
  const A = Math.min(T.W, ui.h) * 0.2, ty = ui.plain ? ui.h - 84 : ui.w < 700 ? 74 : 32;
  if (v > 0) {
    arrow(ctx, T.W - 24 - A, ty, T.W - 24, ty, COL.vel, 3); text(ctx, ui.plain ? 'flies this way' : `velocity ${fmt(v / 1000)} km/s`, T.W - 24, ty + 18, COL.vel, 'right');
    arrow(ctx, T.W - 24, ty + 40, T.W - 24 - A * 0.7, ty + 40, COL.dust, 2); text(ctx, ui.plain ? 'dust comes from here' : 'grains arrive from here', T.W - 24, ty + 58, COL.dust, 'right');
  } else text(ctx, 'docked: no dust stream', T.W - 24, ty + 4, COL.muted, 'right');
  const burning = m.plumes.some(p => p !== 'OFF');
  if (burning && !(ui.plain && ui.frame !== 'ship')) {
    const bx = Math.cos(T.phi), by = -Math.sin(T.phi), L = A * 0.55 * (m.plumes.filter(p => p !== 'OFF').length / 4);
    const ay = ui.h - 58;
    arrow(ctx, T.cx - bx * L / 2, ay, T.cx + bx * L / 2, ay, COL.thrust, 3);
    text(ctx, ui.plain ? 'the engines push' : 'thrust on the ship', T.cx + bx * L / 2 + (bx > 0 ? 8 : -8), ay + 4, COL.thrust, bx > 0 ? 'left' : 'right');
  }
  if (ui.plain) return;
  // scale bar
  const sb = ui.frame === 'ship' ? 50 : 10, px = sb * k;
  ctx.strokeStyle = COL.muted; ctx.lineWidth = 1; ctx.beginPath(); const yb = ui.h - 30; ctx.moveTo(14, yb); ctx.lineTo(14 + px, yb); ctx.moveTo(14, yb - 4); ctx.lineTo(14, yb + 4);
  ctx.moveTo(14 + px, yb - 4); ctx.lineTo(14 + px, yb + 4); ctx.stroke(); text(ctx, `${sb} m`, 20 + px, yb + 4, COL.muted);
}

// ---------- view from behind (looking forward): y to screen left, z up ----------------------------------------------------------
function annular(ctx, cx, cy, k, r0, r1, a0, a1) {
  const A0 = -a0 * Math.PI / 180, A1 = -a1 * Math.PI / 180;      // screen x = -y, screen y = -z: azimuth runs clockwise on screen from the left
  ctx.beginPath(); ctx.arc(cx, cy, r1 * k, Math.PI - A0, Math.PI - A1, false); ctx.arc(cx, cy, r0 * k, Math.PI - A1, Math.PI - A0, true); ctx.closePath();
}
function drawAft() {
  const s = S(), m = s.mechanisms, ctx = actx, W = ui.aw, H = ui.ah, g = G, k = Math.min(W, H) / 2 / 48, cx = W / 2, cy = H / 2;
  const at = (y, z) => [cx - y * k, cy - z * k];
  ctx.setTransform(ui.dpr, 0, 0, ui.dpr, 0, 0); ctx.clearRect(0, 0, W, H);
  ctx.strokeStyle = 'rgba(231,200,118,0.35)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(cx, cy, g.brow.radius * k, 0, 2 * Math.PI); ctx.stroke();  // Bow Shield rim, far ahead
  const ef = s.attitude === 'ENGINE_FIRST' && s.id !== 'STOWED' && s.id !== 'FLIP';
  const seg = (key, list) => {
    const on = ui.on.has(key), hot = ui.hot === key;
    for (const [r0, r1, a0, a1] of list) {
      annular(ctx, cx, cy, k, r0, r1, a0, a1);
      ctx.fillStyle = on ? (hot ? 'rgba(255,230,160,0.75)' : 'rgba(231,200,118,0.42)') : 'rgba(0,0,0,0)'; ctx.fill();
      ctx.strokeStyle = on ? (ef ? 'rgba(255,127,115,0.55)' : 'rgba(10,15,21,0.9)') : COL.ghost; ctx.lineWidth = 0.7; ctx.setLineDash(on ? [] : [3, 3]); ctx.stroke(); ctx.setLineDash([]);
    }
  };
  seg('cover', [[...g.cover.r, 0, 180], [...g.cover.r, 180, 360]]);
  const sternOn = ui.on.has('stern');
  for (const plate of g.stern.plates) {
    ctx.beginPath(); plate.forEach(([y, z], i) => { const [a, b] = at(y, z); i ? ctx.lineTo(a, b) : ctx.moveTo(a, b); }); ctx.closePath();
    ctx.fillStyle = sternOn ? (ui.hot === 'stern' ? 'rgba(255,230,160,0.75)' : 'rgba(231,200,118,0.42)') : 'rgba(0,0,0,0)'; ctx.fill();
    ctx.strokeStyle = sternOn ? (ef ? 'rgba(255,127,115,0.55)' : 'rgba(10,15,21,0.9)') : COL.ghost; ctx.lineWidth = 0.7; ctx.setLineDash(sternOn ? [] : [3, 3]); ctx.stroke(); ctx.setLineDash([]);
  }
  // ports: the engines leave aft through them; the Lance runs out through the central one
  ctx.save(); ctx.globalCompositeOperation = 'destination-out';
  for (const e of g.engines_axis) { const [a, b] = at(e.exit[1], e.exit[2]); ctx.beginPath(); ctx.arc(a, b, g.stern.port_r * k, 0, 2 * Math.PI); ctx.fill(); }
  { const [a, b] = at(0, 0); ctx.beginPath(); ctx.arc(a, b, g.stern.lance_port_r * k, 0, 2 * Math.PI); ctx.fill(); }
  ctx.restore();
  // engines: Engine Armour ring and lip, the bore, the plume state
  g.engines_axis.forEach((e, idx) => {
    const [a, b] = at(e.exit[1], e.exit[2]), am = g.armour, mode = m.plumes[idx], on = ui.on.has('armour');
    ctx.beginPath(); ctx.arc(a, b, am.lip_r * k, 0, 2 * Math.PI); ctx.arc(a, b, am.r_in * k, 0, 2 * Math.PI, true);
    ctx.fillStyle = on ? (ui.hot === 'armour' ? 'rgba(255,200,140,0.9)' : 'rgba(240,168,96,0.6)') : 'rgba(0,0,0,0)'; ctx.fill();
    ctx.strokeStyle = on ? '#F0A860' : COL.ghost; ctx.setLineDash(on ? [] : [3, 3]); ctx.lineWidth = 1; ctx.stroke(); ctx.setLineDash([]);
    ctx.beginPath(); ctx.arc(a, b, am.r_in * k, 0, 2 * Math.PI);
    ctx.fillStyle = mode === 'WIDE' ? COL.wide : mode === 'NARROW' ? COL.narrow : '#0E141C'; ctx.globalAlpha = mode === 'OFF' ? 1 : 0.8 + (calm ? 0 : 0.15 * Math.sin(ui.t * 3 + idx)); ctx.fill(); ctx.globalAlpha = 1;
    if (ef && s.uncovered.some(u => u.zone === 'ENGINE_BORES')) { ctx.strokeStyle = COL.lead; ctx.lineWidth = 2; ctx.stroke(); }
    text(ctx, W < 200 ? `N${idx + 1}` : `N${idx + 1} ${mode.toLowerCase()}`, a + (W < 200 ? 0 : (a > cx ? 8 : -8)), b + (b > cy ? am.lip_r * k + 14 : -am.lip_r * k - 5), mode === 'OFF' ? COL.muted : mode === 'WIDE' ? COL.wide : COL.narrow, 'center');
  });
  // Strike Net tiles on the faces seen from behind
  if (ui.on.has('net')) {
    ctx.fillStyle = COL.sensing; const z = Math.max(2, 0.35 * k);
    for (const [x, y, zz] of g.net.tiles) if (x < 160) { const [a, b] = at(y, zz); ctx.fillRect(a - z / 2, b - z / 2, z, z); }
  }
  // the stern Lance tip, end-on
  if (ui.on.has('lance') && m.lance !== 'STOWED') { const [a, b] = at(0, 0); ctx.fillStyle = '#D5DDE6'; ctx.beginPath(); ctx.arc(a, b, 2.5, 0, 2 * Math.PI); ctx.fill(); }
  const lbl = $('.dp-aft span'), want = ef ? 'From behind: this face leads' : 'From behind, looking forward';
  if (lbl.textContent !== want) { lbl.textContent = want; lbl.classList.toggle('lead', ef); }
}

// ---------- loop and state changes -----------------------------------------------------------------------------------------------
function frame(now) {
  const dt = Math.min(0.1, (now - (ui.last || now)) / 1000); ui.last = now;
  if (!calm) ui.t += dt;
  if (ui.phi !== ui.phiTo) {
    const d = ui.phiTo - ui.phi, step = (calm ? 1e9 : 70) * dt;
    ui.phi = Math.abs(d) <= step ? ui.phiTo : ui.phi + Math.sign(d) * step; ui.dirty = true;
  }
  if (ui.playing && now - ui.playAt > 5200) { if (ui.i < D.states.length - 1) select(ui.i + 1); else setPlay(false); ui.playAt = now; }
  if (!calm || ui.dirty) { drawSide(dt); drawAft(); ui.dirty = false; }
  requestAnimationFrame(frame);
}
function select(i, focus = false) {
  ui.i = Math.max(0, Math.min(D.states.length - 1, i));
  const s = S();
  ui.phiTo = attitudeDeg(s);
  if (calm) ui.phi = ui.phiTo;
  $$('#states [role=tab]').forEach((b, k) => { b.setAttribute('aria-selected', String(k === ui.i)); b.tabIndex = k === ui.i ? 0 : -1; if (k === ui.i && focus) b.focus(); });
  stage.dataset.state = s.id;
  paintText(); ui.dirty = true;
}
function setPlay(on) {
  ui.playing = on; ui.playAt = performance.now();
  const b = $('#play'); b.textContent = on ? '❚❚ Pause' : (ui.i === D.states.length - 1 ? '↺ Replay' : '▶ Play'); b.setAttribute('aria-label', on ? 'Pause' : 'Play the sequence');
}
function radio(group, key, value) {
  $$(`button[data-${group}]`).forEach(b => b.setAttribute('aria-checked', String(b.dataset[group] === value)));
  ui[key] = value; stage.dataset[key] = value; paintText(); resize();
}

async function main() {
  D = await (await fetch(DATA)).json(); G = D.ship;
  $('#motion').textContent = calm ? 'motion reduced' : 'time not to scale';
  $$('#states [role=tab]').forEach((b, k) => b.addEventListener('click', () => { setPlay(false); select(k); }));
  $('#states').addEventListener('keydown', e => {
    const n = { ArrowRight: ui.i + 1, ArrowLeft: ui.i - 1, Home: 0, End: D.states.length - 1 }[e.key];
    if (n !== undefined) { e.preventDefault(); setPlay(false); select(n, true); }
  });
  stage.addEventListener('keydown', e => {
    const n = { ArrowRight: ui.i + 1, ArrowLeft: ui.i - 1 }[e.key];
    if (n !== undefined) { e.preventDefault(); setPlay(false); select(n); }
  });
  $('#prev').addEventListener('click', () => { setPlay(false); select(ui.i - 1); });
  $('#next').addEventListener('click', () => { setPlay(false); select(ui.i + 1); });
  $('#play').addEventListener('click', () => {
    if (ui.playing) return setPlay(false);
    if (ui.i === D.states.length - 1) select(1);
    setPlay(true);
  });
  $$('[data-view]').forEach(b => b.addEventListener('click', () => radio('view', 'view', b.dataset.view)));
  $$('[data-frame]').forEach(b => b.addEventListener('click', () => radio('frame', 'frame', b.dataset.frame)));
  for (const grp of ['view', 'frame']) {
    const btns = $$(`[data-${grp}]`);
    btns.forEach((b, k) => b.addEventListener('keydown', e => {
      const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!d) return;
      e.preventDefault(); const nb = btns[(k + d + btns.length) % btns.length]; nb.focus(); nb.click();
    }));
  }
  $$('[data-layer]').forEach(c => {
    c.addEventListener('change', () => { c.checked ? ui.on.add(c.dataset.layer) : ui.on.delete(c.dataset.layer); paintText(); ui.dirty = true; });
    const lab = c.closest('label');
    for (const [ev, v] of [['pointerenter', c.dataset.layer], ['pointerleave', null], ['focusin', c.dataset.layer], ['focusout', null]])
      lab.addEventListener(ev, () => { ui.hot = v; ui.dirty = true; });
  });
  $$('.dp-card[data-comp]').forEach(c => {
    if (!COMP[c.dataset.comp]) return;
    c.addEventListener('pointerenter', () => { ui.hot = c.dataset.comp; ui.dirty = true; });
    c.addEventListener('pointerleave', () => { ui.hot = null; ui.dirty = true; });
  });
  new ResizeObserver(resize).observe(stage);
  addEventListener('resize', resize);
  resize(); select(1); ui.phi = ui.phiTo;
  stage.classList.add('live');
  requestAnimationFrame(frame);
  window.__protection = {
    ready: true, data: D, state: () => ({ id: S().id, i: ui.i, view: ui.view, frame: ui.frame, phi: ui.phi, layers: [...ui.on], playing: ui.playing }),
    parts: Object.keys(COMP), helpers: ({ curtain = false, scouts = false } = {}) => { Object.assign(ui, { curtain, scouts }); ui.dirty = true; }, plainly: on => { ui.plain = on; ui.curtain = ui.scouts = false; ui.counts = !on; ui.names = true; resize(); }, names: on => { ui.names = on; ui.dirty = true; },
    select: id => select(D.states.findIndex(s => s.id === id)), view: v => radio('view', 'view', v), frame: f => radio('frame', 'frame', f),
    layer: (k, on) => { const c = $(`[data-layer="${k}"]`); if (c.checked !== on) c.click(); }, settle: () => { ui.phi = ui.phiTo; ui.dirty = true; },
  };
}
main().catch(e => { cap.innerHTML = `<b>Could not load the data</b><span>${esc(e.message)}</span>`; });
