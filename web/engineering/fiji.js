// Engineering · The Fiji Drive (engineering/fiji-drive/, journey step XD-1, issue #42). The page and its data are written by
// tools/story_fiji.py from data/architecture/fiji_crown.json; this script only makes them interactive: the parts of the schematic cutaway,
// the three flows, the crown's balanced sets and a trip, and the thrust table of the operating modes. Presentation only: every number is the
// study's, and the thrust readout is checked against F = 2 eta P / v (window.__fiji for the browser checks). No WebGL, no downloads.
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const D = JSON.parse($('#fiji-data').textContent);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const root = $('#fj');
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const f0 = v => v.toLocaleString('en-US', { maximumFractionDigits: 0 });
const f1 = v => v.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const f2 = v => v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const chip = (c, w) => `<span class="st st-${c}">${esc(w)}</span>`;
const ui = { tab: 'engine', part: null, flow: null, set: ['N1', 'N2', 'N3', 'N4'], tripped: [], mode: 'economy', mass: 'departure' };

// ---- tabs (WAI-ARIA tabs; the hash names the tab so the journey can link into it) ------------------------------------------------------
const tabs = $$('[role="tab"]', root);
function tab(id, focus = false) {
  ui.tab = id; root.dataset.tab = id;
  for (const b of tabs) { const on = b.dataset.tab === id; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; if (on && focus) b.focus(); }
  for (const p of $$('[role="tabpanel"]', root)) p.hidden = p.id !== `p-${id}`;
  if (id !== 'engine' || location.hash.length > 1) history.replaceState(null, '', id === 'engine' ? location.pathname + location.search : `#${id}`);
}
tabs.forEach((b, i) => {
  b.addEventListener('click', () => tab(b.dataset.tab));
  b.addEventListener('keydown', e => {
    const k = { ArrowRight: 1, ArrowLeft: -1, Home: -i, End: tabs.length - 1 - i }[e.key];
    if (k === undefined) return;
    e.preventDefault(); tab(tabs[(i + k + tabs.length) % tabs.length].dataset.tab, true);
  });
});

// ---- one engine: parts and flows ---------------------------------------------------------------------------------------------------
const STAND = { physics: ['KNOWN', 'real physics'], proposed: ['PROPOSED', 'proposed Fiji mechanism'], open: ['OPEN', 'open'] };
function part(id) {
  ui.part = id;
  for (const g of $$('.fj-engine .part')) g.classList.toggle('on', g.dataset.part === id);
  $('.fj-engine').classList.toggle('picked', !!id);
  for (const b of $$('.fj-parts [data-part]')) b.setAttribute('aria-pressed', b.dataset.part === id);
  const p = D.parts.find(x => x.id === id), out = $('#fj-part');
  if (!p) return;
  const A = D.anatomy[p.cat];
  out.innerHTML = `<h3>${esc(p.label)}</h3><p>${esc(A.purpose)}</p><p class="meta">${esc(A.how)}</p><dl>`
    + `<dt>${chip(...STAND.physics)}</dt><dd>${esc(A.physics)}</dd>`
    + `<dt>${chip(...STAND.proposed)}</dt><dd>${esc(A.speculative)}</dd>`
    + `<dt>${chip(...STAND.open)}</dt><dd>${esc(A.open)}</dd></dl>`
    + `<p><a href="../../viewer/#eng=N1&amp;cat=${encodeURIComponent(p.cat)}">See these parts in the 3D model</a></p>`;
}
for (const g of $$('.fj-engine .part')) {
  g.addEventListener('click', () => part(g.dataset.part));
  g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); part(g.dataset.part); } });
}
for (const b of $$('.fj-parts [data-part]')) b.addEventListener('click', () => part(b.dataset.part));

const S = D.ship, R = D.radiation;
const FLOW = {
  energy: `Energy: ${f0(S.fusion_TW)} TW of fusion power, ${f0(S.jet_TW)} TW of it leaving as jet (${Math.round(100 * D.eta)} %). The curtain catches ${f1(R.intercepted_TW)} TW of radiation and is meant to hand it on to the exhaust (proposed, open).`,
  mass: `Reaction mass: hydrogen from the hub through the cartridge into the curtain rings and the injector ring at the throat, leaving as the jet (${f2(S.thrust_MN * 1e6 / D.ve_m_s)} kg/s for all four at the rating).`,
  heat: `Waste heat: what reaches the machinery leaves through the 3,000 K rims of the crown and shield, and by lithium loops through the hub to the ship's HOT blades (${f0(S.hot_T_needed_K)} K needed, 2,400 K ceiling).`,
};
function flow(k) {
  ui.flow = ui.flow === k ? null : k;
  for (const b of $$('[data-flow]')) b.setAttribute('aria-pressed', b.dataset.flow === ui.flow);
  const svg = $('.fj-engine'); svg.dataset.flow = ui.flow || '';
  svg.classList.toggle('moving', !!ui.flow && !calm);
  $('#fj-flowtext').textContent = ui.flow ? FLOW[ui.flow] : '';
}
for (const b of $$('[data-flow]')) b.addEventListener('click', () => flow(b.dataset.flow));

// ---- the crown: balanced sets and the pair trip ------------------------------------------------------------------------------------
const PAIR = Object.fromEntries(D.pairs.flatMap(([a, b]) => [[a, b], [b, a]]));
const per = D.ship.thrust_MN / 4;
export function crown(set) {
  const on = new Set(set), n = on.size;
  const pair = D.pairs.find(p => p.every(e => on.has(e)) && n === 2);
  const balanced = n === 4 || !!pair;
  return { engines: n, thrust_MN: per * n, share: n / 4, balanced, pair: pair ? pair.join('+') : null,
           note: n === 4 ? 'the normal set: thrust matched within 0.5 % per engine, ripple phases 90° apart'
             : pair ? 'a balanced diagonal pair at full power: half thrust, no net dipole, the same exhaust velocity'
               : n === 3 ? 'not a balanced set: asymmetric thrust and a net dipole; it exists only until the partner trips' : 'no thrust' };
}
let tripTimer = null;
function showCrown() {
  const live = ui.set.filter(e => !ui.tripped.includes(e)), c = crown(live), red = D.reduced_engine;
  for (const g of $$('.fj-crown .eng')) {
    const id = g.dataset.engine;
    g.classList.toggle('lit', live.includes(id)); g.classList.toggle('trip', ui.tripped.includes(id));
    g.setAttribute('aria-label', `Engine ${id}: ${live.includes(id) ? 'burning, choose to trip it' : ui.tripped.includes(id) ? 'tripped' : 'off'}`);
  }
  for (const l of $$('.fj-crown .pair')) l.classList.toggle('lit', live.length === 2 && l.dataset.pair === live.join(''));
  const days = c.engines === 4 ? red.four_engines : c.engines === 2 ? red.diagonal_pair : null;
  $('#fj-crown-out').innerHTML = `<h3>${c.engines === 4 ? 'Four engines' : c.pair ? `Diagonal pair ${c.pair}` : `${c.engines} engines`}</h3>`
    + `<table><tr><th>Thrust</th><td>${f1(c.thrust_MN)} MN (${Math.round(100 * c.share)} %)</td></tr>`
    + `<tr><th>Balanced</th><td>${c.balanced ? 'yes' : 'no'}</td></tr>`
    + (days ? `<tr><th>Four burns</th><td>${f0(days.total_days)} days of burning, ${f2(days.a_start_g)} to ${f2(days.a_end_g)} g</td></tr>` : '')
    + `</table><p>${esc(c.note)}.</p>`
    + (ui.tripped.length ? `<p>${esc(ui.tripped[0])} tripped; its diagonal partner ${esc(PAIR[ui.tripped[0]])} followed in ${D.partner_lag_s} s over the direct link. `
      + `The mission delta-v and the reserve do not change; every burn takes twice as long.</p>` : '')
    + `<p class="meta">Choose an engine to trip it. Lighting: one engine charges at a time from its own hub banks, lit as a diagonal pair, then the second pair.</p>`;
  for (const b of $$('[data-set]')) b.setAttribute('aria-pressed', !ui.tripped.length && b.dataset.set === ui.set.join(','));
  for (const b of $$('[data-trip]')) b.setAttribute('aria-pressed', ui.tripped.length > 0);
  return c;
}
function setEngines(list) { clearTimeout(tripTimer); ui.set = list; ui.tripped = []; return showCrown(); }
function trip(id) {
  clearTimeout(tripTimer);
  if (!ui.set.includes(id) || ui.tripped.includes(id)) { ui.set = ['N1', 'N2', 'N3', 'N4']; ui.tripped = []; }
  ui.tripped = [id];
  const partner = PAIR[id];
  const first = showCrown();                                   // three engines, unbalanced, for the partner lag
  const done = () => { if (ui.set.includes(partner)) ui.tripped = [id, partner]; return showCrown(); };
  if (calm) return { first, after: done() };
  tripTimer = setTimeout(done, 700);                          // the 0.05 s lag, slowed so it can be seen
  return { first };
}
for (const b of $$('[data-set]')) b.addEventListener('click', () => setEngines(b.dataset.set.split(',')));
for (const b of $$('[data-trip]')) b.addEventListener('click', () => trip(b.dataset.trip));
for (const g of $$('.fj-crown .eng')) {
  g.addEventListener('click', () => trip(g.dataset.engine));
  g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); trip(g.dataset.engine); } });
}

// ---- thrust and reaction mass: the operating modes at fixed jet power ----------------------------------------------------------------
// F = 2 eta P / v: below the rating the plain drive throttles; above it hydrogen is loaded into the jet (FD-S1), v falls and the flow grows.
const P = D.ship.jet_TW * 1e12;
export function thrust(mode, mass = 'departure') {
  const m = D.modes.find(x => x.id === mode), c = m[mass];
  const ve = c.ve_km_s * 1e3, eta = c.fd_s1 ? (c.thrust_MN * 1e6 * ve) / (2 * c.power_share * P) : 1;   // the mixing efficiency the study used
  return { mode, g: m.g, mass, thrust_MN: 2 * eta * c.power_share * P / ve / 1e6, per_engine_MN: c.per_engine_MN, ve_km_s: c.ve_km_s, flow_kg_s: c.flow_kg_s,
           power_share: c.power_share, fd_s1: c.fd_s1, eta, propellant_t: c.propellant_t, duration_s: m.duration_s, standing: m.standing, rules: m.rules,
           study_thrust_MN: c.thrust_MN };
}
const dur = s => s == null ? 'as the mission needs' : s >= 3600 ? `about ${f0(s / 3600)} h` : `about ${f0(s)} s`;
function showThrust() {
  const x = thrust(ui.mode, ui.mass), all = D.modes.filter(m => m.departure).map(m => thrust(m.id, ui.mass));
  const max = k => Math.max(...all.map(a => a[k]));
  const bar = (k, label, v, unit, cls) => `<div class="fj-bar ${cls}"><span>${label}</span><i style="--w:${(100 * Math.log1p(x[k]) / Math.log1p(max(k))).toFixed(1)}%"></i><b>${v} ${unit}</b></div>`;
  $('#fj-bars').innerHTML = bar('thrust_MN', 'Thrust', f1(x.thrust_MN), 'MN', 'b-thrust') + bar('ve_km_s', 'Exhaust velocity', f0(x.ve_km_s), 'km/s', 'b-ve')
    + bar('flow_kg_s', 'Reaction mass', f1(x.flow_kg_s), 'kg/s', 'b-flow')
    + `<p class="meta">Bars on a log scale. Jet power ${f0(x.power_share * D.ship.jet_TW)} TW (${Math.round(100 * x.power_share)} % of the rating).</p>`;
  $('#fj-thrust-out').innerHTML = `<h3>${esc(x.mode[0].toUpperCase() + x.mode.slice(1))}, ${x.g} g</h3><table>`
    + `<tr><th>Standing</th><td>${esc(x.standing || '')}</td></tr>`
    + `<tr><th>Per engine</th><td>${f1(x.per_engine_MN)} MN</td></tr>`
    + `<tr><th>How</th><td>${x.fd_s1 ? 'surge: hydrogen loaded into the jet at constant power; the heat stays the same' : 'the plain drive at its exhaust velocity'}</td></tr>`
    + `<tr><th>Duration</th><td>${dur(x.duration_s)}</td></tr>`
    + (x.propellant_t ? `<tr><th>Reaction mass</th><td>${f0(x.propellant_t)} t for the event</td></tr>` : '')
    + `</table><p class="meta">${esc(x.rules.join('; '))}.</p>`;
  for (const b of $$('[data-mode]', root)) b.setAttribute('aria-pressed', b.dataset.mode === ui.mode);
  for (const b of $$('[data-case]')) b.setAttribute('aria-pressed', b.dataset.case === ui.mass);
  return x;
}
for (const b of $$('[data-mode]', root)) b.addEventListener('click', () => { ui.mode = b.dataset.mode; showThrust(); });
for (const b of $$('[data-case]')) b.addEventListener('click', () => { ui.mass = b.dataset.case; showThrust(); });

// ---- start ----------------------------------------------------------------------------------------------------------------------
showCrown(); showThrust();
const fromHash = () => { const h = location.hash.slice(1); if (['engine', 'crown', 'thrust'].includes(h) && h !== ui.tab) tab(h); };
fromHash();
addEventListener('hashchange', fromHash);
window.__fiji = { ready: true, data: D, crown, thrust, trip, setEngines, tab, part, flow, state: () => ({ ...ui }) };
