/* Engineering 2.0 (tools/story_lab.py): progressive enhancement for the Weakest Links filter, the Breakthrough Lab scenario builder
   and the Ship Evolution envelope picker. Every number shown comes from the precomputed record embedded in the page (#bt-data); this
   script only selects a case and formats its recorded values. It never computes, scales or interpolates a mass or a performance value. */
(function () {
  'use strict';
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const DIGITS = { departure_t: 0, propellant_t: 0, thrust_MN: 2, peak_g: 4, burn_years: 2, min_round_trip_years: 2, pellet_rate_Hz: 0,
    gain: 0, stand_off_m: 1, hot_GW: 0, warm_GW: 0, hot_km2: 2, warm_km2: 2, wing_tip_radius_m: 2 };
  const SCALE = { wing_tip_radius_m: 1e-3 };
  function num(k, v) {
    if (typeof v !== 'number' || !isFinite(v)) return '–';
    const d = DIGITS[k] === undefined ? 2 : DIGITS[k];
    return (v * (SCALE[k] || 1)).toLocaleString('en-GB', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  const badge = (kind, value, text) => `<span class="bt bt-${esc(kind)} bt-${esc(kind)}-${esc(value)}">${esc(text || value)}</span>`;

  /* ---------------------------------------------------------------- Weakest Links filter */
  const wf = $('form[data-filter=wl]');
  if (wf) {
    wf.hidden = false;
    const cards = $$('.wl');
    const rows = $$('.register-summary tbody tr');
    const apply = () => {
      const f = Object.fromEntries(new FormData(wf));
      let n = 0;
      cards.forEach((c) => {
        const show = (!f.tier || c.dataset.tier === f.tier) && (!f.subsystem || c.dataset.subsystem === f.subsystem)
          && (!f.speculative || c.dataset.speculative === f.speculative) && (!f.q || c.dataset.text.includes(f.q.toLowerCase().trim()));
        c.hidden = !show;
        if (show) n++;
      });
      rows.forEach((r) => { const id = r.querySelector('a').getAttribute('href').slice(1); r.hidden = document.getElementById(id).hidden; });
      wf.elements.count.value = `${n} of ${cards.length} shown`;
    };
    wf.addEventListener('input', apply);
    wf.addEventListener('submit', (e) => e.preventDefault());
    apply();
  }

  const dataEl = $('#bt-data');
  if (!dataEl) return;
  let D;
  try { D = JSON.parse(dataEl.textContent); } catch (e) { return; }
  const BT = Object.fromEntries(D.breakthroughs.map((b) => [b.id, b]));
  const keyOf = (levels) => D.order.map((b) => `${b}:${levels[b]}`).join('|');
  const inWords = (text) => String(text).replace(/BT-\d{3}(?!:)/g, (id) => (BT[id] ? BT[id].name : id));
  const parseKey = (k) => { const o = {}; k.split('|').forEach((p) => { const [b, l] = p.split(':'); o[b] = l; }); return o; };
  const valid = (k) => Object.prototype.hasOwnProperty.call(D.cases, k);
  const levelOf = (b, key) => BT[b].levels.find((x) => x.key === key);

  /* ---------------------------------------------------------------- Breakthrough Lab picture: how the ship grows, and which inventions work */
  const picture = $('#lab-stage');
  const INVENTIONS = {
    'BT-001': ['Squeeze the fuel', '<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l2.5 2.5M16.5 16.5L19 19M19 5l-2.5 2.5M7.5 16.5L5 19"/>'],
    'BT-005': ['Deliver the fuel', '<circle cx="18" cy="12" r="3"/><path d="M2 12h10M4 8h6M4 16h6"/>'],
    'BT-003': ['Steer the fire', '<path d="M3 9v6M7 6c0 4 0 8 0 12M7 6c5 0 9-1 14-3M7 18c5 0 9 1 14 3M11 12h9"/>'],
    'BT-002': ['Stronger materials', '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 3v9M4 7.5l8 4.5 8-4.5M12 12v9"/>'],
    'BT-004': ['Lighter radiators', '<path d="M4 4v16M20 4v16M4 7h16M4 12h16M4 17h16"/>'],
    'BT-006': ['Lighter electrics', '<path d="M13 2L5 13h6l-1 9 8-12h-6z"/>'],
  };
  const SHIP_PARTS = [['Fuel', 'propellant_t'], ['Engine', 'drive_t'], ['Radiators', 'radiator_t'], ['Tanks', 'tank_t']];
  const TALLEST_T = 12, ROUNDS = 7;
  const closes = (c) => c && c.status === 'CLOSES';
  const extraOf = (c) => { const m = /loop gain ([\d.]+)/.exec((c && c.reason) || ''); return m ? +m[1] : null; };
  const filled = (lv) => Object.fromEntries(D.order.map((b) => [b, lv[b] || 'L0']));
  const worksWithout = (b) => Object.values(D.cases).some((c) => closes(c) && c.levels[b] === 'L0');
  const tonnesShort = (t) => (t < 10 ? t.toFixed(1).replace('.0', '') : Math.round(t).toLocaleString('en')) + ' t';
  if (picture) {
    picture.innerHTML = '<div class="lab-draw" data-q-keep><div class="lab-growth"></div><ul class="lab-inventions"></ul></div>';
    const growth = $('.lab-growth', picture);
    const tiles = $('.lab-inventions', picture);
    tiles.innerHTML = Object.entries(INVENTIONS).map(([b, [name, icon]]) => `<li data-bt="${b}"><svg viewBox="0 0 24 24" aria-hidden="true">${icon}</svg><span>${name}</span></li>`).join('');
    const light = (on) => $$('li', tiles).forEach((li) => li.classList.toggle('on', on.includes(li.dataset.bt)));
    const drawGrowing = (extra, rounds) => {
      const columns = Array.from({ length: ROUNDS }, (_, i) => extra ** i);
      growth.innerHTML = `<div class="lab-columns">${columns.map((t, i) => `<div class="${i ? 'round' : 'first'}${t > TALLEST_T ? ' over' : ''}" ${i < rounds ? '' : 'data-later'}>`
        + `<b>${tonnesShort(t)}</b><i style="height:${Math.min(100, 100 * t / TALLEST_T).toFixed(1)}%"></i></div>`).join('')}</div>`
        + '<p><span>One extra tonne</span><span>What it needs, round after round</span></p>';
    };
    const drawShip = (s) => {
      const rest = s.departure_t - SHIP_PARTS.reduce((sum, [, k]) => sum + s[k], 0);
      growth.innerHTML = `<div class="lab-ship"><b>${Math.round(s.departure_t).toLocaleString('en')} t</b><div class="lab-bar-ship">`
        + [...SHIP_PARTS.map(([name, k]) => [name, s[k]]), ['Everything else', rest]].map(([name, t]) => `<i style="flex-grow:${(t / s.departure_t).toFixed(4)}" data-part="${name}"></i>`).join('')
        + `</div><ul>${[...SHIP_PARTS.map(([name]) => name), 'Everything else'].map((name) => `<li data-part="${name}">${name}</li>`).join('')}</ul></div>`;
    };
    const draw = (lv, { rounds = ROUNDS } = {}) => {
      const levels = filled(lv), c = D.cases[keyOf(levels)];
      light(D.order.filter((b) => levels[b] !== 'L0'));
      if (closes(c)) drawShip(c.summary);
      else if (extraOf(c)) drawGrowing(extraOf(c), rounds);
      else growth.innerHTML = '<p>This combination was not calculated.</p>';
    };
    const needed = () => D.order.filter((b) => !worksWithout(b));
    const names = (list) => { const n = list.map((b) => INVENTIONS[b][0].toLowerCase()); return n.length > 1 ? `${n.slice(0, -1).join(', ')} and ${n.at(-1)}` : n.join(''); };
    const all = parseKey(D.v4_key);
    window.__lab = { all, draw, needed, names, extraPerTonne: (lv) => extraOf(D.cases[keyOf(filled(lv))]), ship: (lv) => D.cases[keyOf(filled(lv))].summary,
      drawNeeded: () => { draw(all); light(needed()); } };
  }

  /* ---------------------------------------------------------------- Breakthrough Lab builder */
  const form = $('form[data-lab]');
  const out = $('[data-result]');
  if (form && out) {
    const bar = $('[data-bar]');
    const paintBar = (c) => {
      const s = c.summary || {};
      const numbers = s.departure_t !== undefined ? `<span><b>${num('departure_t', s.departure_t)} t</b> at departure</span><span><b>${num('peak_g', s.peak_g)} g</b> at most</span>` : '';
      bar.innerHTML = `${badge('st', c.status, D.vocab.status[c.status])} ${numbers}<a href="#result">Details</a>`;
      bar.hidden = false;
    };
    bar.addEventListener('click', (e) => { if (e.target.closest('a')) { e.preventDefault(); out.scrollIntoView({ behavior: 'smooth', block: 'start' }); } });
    const custom = {};   // lever id -> {value, state} when a value outside the level table was typed
    const levels = () => {
      const o = {};
      D.order.forEach((b) => { const r = form.querySelector(`input[name="${b}"]:checked`); o[b] = r ? r.value : 'L0'; });
      return o;
    };
    const setLevels = (lv) => {
      D.order.forEach((b) => { const r = form.querySelector(`input[name="${b}"][value="${lv[b]}"]`); if (r) r.checked = true; delete custom[b]; });
      $$('input[type=number]', form).forEach((i) => { i.value = ''; });
    };
    const panel = (title, c, ref) => {
      const s = (c && c.summary) || {};
      const rs = (ref && ref.summary) || {};
      const rows = D.cmp.map((k) => `<tr><td>${esc(D.labels[k][0])}</td><td class="num">${num(k, s[k])} ${s[k] !== undefined ? esc(D.labels[k][1]) : ''}</td>`
        + (ref ? `<td class="num delta">${num(k, rs[k])}</td>` : '') + '</tr>').join('');
      const why = c && c.reason ? `<p class="note">Calculator: ${esc(c.reason)}${c.max_a0_g !== undefined ? `; the most it reaches is ${c.max_a0_g.toFixed(4)} g` : ''}.</p>` : '';
      return `<div class="panel"><h3>${esc(title)}</h3><p class="scenario-status">${c ? badge('st', c.status, D.vocab.status[c.status]) : ''}</p>${why}`
        + `<table>${ref ? '<thead><tr><th></th><th>Yours</th><th>Full package</th></tr></thead>' : ''}<tbody>${rows}</tbody></table></div>`;
    };
    const render = () => {
      const lv = levels();
      const k = keyOf(lv);
      let c = D.cases[k];
      let note = '';
      const cust = Object.entries(custom);
      if (cust.length) {
        const over = cust.filter(([, x]) => x.state === 'OUT_OF_RANGE');
        c = { status: over.length ? 'OUT_OF_RANGE' : 'NOT_COMPUTED', levels: lv };
        note = over.length
          ? `Out of range: ${over.map(([b, x]) => `${esc(BT[b].name)} at ${esc(x.value)} is beyond the limit ${BT[b].limit.max} (${esc(BT[b].limit.why)})`).join('; ')}. `
          : `Not computed: ${cust.map(([b, x]) => `${esc(BT[b].name)} at ${esc(x.value)}`).join('; ')} lies between the calculated values. Nothing is guessed; choose one of the listed values.`;
      } else if (!c) {
        c = { status: 'NOT_COMPUTED', levels: lv };
        note = 'This combination was not calculated.';
      } else if (c.status === 'DOES_NOT_CLOSE') {
        note = `The calculator finds no working ship for this: ${esc(c.reason || '')}.`;
      } else if (c.status === 'NOT_COMPUTED') {
        note = c.inferred ? 'Not calculated, because it already fails when the fuel pellets always arrive; a slower launcher only makes it harder.' : 'Not calculated.';
      }
      if (window.__lab && document.getElementById('q')?.dataset.mode !== 'steps') window.__lab.draw(lv);
      const ref = D.cases[D.reference_key];
      const v4 = D.cases[D.v4_key];
      const on = D.order.filter((b) => lv[b] !== 'L0');
      const onList = on.map((b) => { const L = levelOf(b, lv[b]); return `<li><a href="#${b}">${esc(BT[b].name)}</a>: ${esc(L.label)} ${badge('ev', L.evidence, D.vocab.evidence[L.evidence])} </li>`; }).join('')
        || '<li>None: this is today\'s science.</li>';
      const addressed = new Set(on.flatMap((b) => BT[b].weakest_links));
      const linkLi = (w) => `<li><a href="../weakest-links/#${w.id}">${esc(w.name)}</a> ${badge('tier', w.tier, D.vocab.tiers[w.tier])}</li>`;
      const yes = D.links.filter((w) => addressed.has(w.id)).map(linkLi).join('') || '<li>None.</li>';
      const no = D.links.filter((w) => !addressed.has(w.id)).map(linkLi).join('') || '<li>None.</li>';
      const open = [...new Set(on.flatMap((b) => BT[b].unbooked))].concat(
        D.breakthroughs.filter((b) => !b.computed).map((b) => `${b.name}: not calculated yet`)
      ).map((t) => `<li>${esc(t)}</li>`).join('');
      const cp = c.coupled;
      const coupled = cp ? `<p><strong>Stricter check</strong> (magnet coils sized again on every pass${cp.rate_cap_Hz ? `, pulse rate held at the launcher cap ${num('pellet_rate_Hz', cp.rate_cap_Hz)} Hz` : ''}): ${badge('cfg', cp.status.split(' ')[0].replace('-', '_'), cp.status)}`
        + (cp.summary ? ` ${num('departure_t', cp.summary.departure_t)} t at ${num('pellet_rate_Hz', cp.summary.pellet_rate_Hz)} Hz, after ${cp.iterations} passes.` : '')
        + (cp.loop_gain !== undefined && !cp.summary ? ` Each tonne added calls for ${cp.loop_gain.toFixed(2)} t more, so the mass never settles.` : '') + '</p>' : '';
      const launch = c.launcher ? `<p><strong>Launcher</strong> ${num('x', c.launcher.speed_m_s / 1000)} km/s: ${c.launcher.binding ? `caps the pulse rate at ${num('pellet_rate_Hz', c.launcher.rate_cap_Hz)} Hz` : 'does not bind'}.</p>` : '';
      const dep = (D.cases[k] && D.cases[k].dependency_unmet) || [];
      const depNote = dep.length ? `<p class="warn">Dependency not met: ${dep.map(inWords).map(esc).join('; ')}. The calculator result is shown, but the scenario assumes a breakthrough without its prerequisite.</p>` : '';
      out.innerHTML = `<p class="scenario-status">${badge('st', c.status, D.vocab.status[c.status])} <strong>A what-if</strong>, not part of the official design. ${note}</p>` + depNote
        + `<div class="grid2">${panel('Today\'s science (reference)', ref)}${panel('Your scenario', c, v4)}</div>`
        + coupled + launch
        + `<div class="grid2"><div class="panel"><h3>Breakthroughs switched on</h3><ul class="plain">${onList}</ul></div>`
        + `<div class="panel"><h3>Weakest links</h3><p class="note">Addressed by a switched-on breakthrough (assumed, not demonstrated):</p><ul class="plain">${yes}</ul>`
        + `<p class="note">Not addressed by any switched-on breakthrough:</p><ul class="plain">${no}</ul></div></div>`
        + `<div class="panel"><h3>Still not computed in this scenario</h3><ul class="plain open-list">${open}</ul></div>`;
      paintBar(c);
      if (!cust.length && valid(k) && document.getElementById('q')?.dataset.mode !== 'steps') history.replaceState(null, '', '#' + k);
      $$('.preset').forEach((p) => { if (p.dataset.case === k) p.setAttribute('aria-current', 'true'); else p.removeAttribute('aria-current'); });
      $$('table.grid tr').forEach((r) => r.classList.toggle('sel', !!r.querySelector(`a[data-case="${CSS.escape(k)}"]`)));
    };
    form.addEventListener('change', (e) => { if (e.target.type === 'radio') { delete custom[e.target.name]; const n = form.querySelector(`input[type=number][data-bt="${e.target.name}"]`); if (n) n.value = ''; } render(); });
    form.addEventListener('input', (e) => {
      const t = e.target;
      if (t.type !== 'number') return;
      const b = t.dataset.bt;
      const v = parseFloat(t.value);
      if (t.value === '' || !isFinite(v)) { delete custom[b]; render(); return; }
      const hit = BT[b].levels.find((x) => x.set[t.dataset.path] === v);
      if (hit) { form.querySelector(`input[name="${b}"][value="${hit.key}"]`).checked = true; delete custom[b]; }
      else custom[b] = { value: v, path: t.dataset.path, state: v > parseFloat(t.dataset.max) ? 'OUT_OF_RANGE' : 'NOT_COMPUTED' };
      render();
    });
    form.addEventListener('submit', (e) => e.preventDefault());
    document.addEventListener('click', (e) => {
      const a = e.target.closest('a[data-case]');
      if (!a || !valid(a.dataset.case)) return;
      e.preventDefault();
      setLevels(parseKey(a.dataset.case));
      render();
      $('#builder').scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    const h = decodeURIComponent(location.hash.slice(1));
    setLevels(parseKey(valid(h) ? h : D.v4_key));
    render();
    if (window.__lab) window.__lab.render = render;
  }

  /* ---------------------------------------------------------------- Ship Evolution picker */
  const evo = $('form[data-evo]');
  const evoOut = $('[data-evo-out]');
  const shipEl = $('#ship-data');
  if (evo && evoOut && shipEl) {
    const ship = JSON.parse(shipEl.textContent);
    const sel = evo.elements.case;
    const closing = Object.keys(D.cases).filter((k) => D.cases[k].envelope);
    const name = (k) => { const lv = parseKey(k); const on = D.order.filter((b) => lv[b] !== 'L0').map((b) => `${BT[b].name.replace(/^(Advanced|Lightweight) /, '')}${BT[b].levels.length > 2 ? ` (${levelOf(b, lv[b]).label.split(':')[0]})` : ''}`); return on.join(', ') || 'today\'s science'; };
    sel.innerHTML = closing.map((k) => `<option value="${esc(k)}">${esc(name(k))} · ${num('departure_t', D.cases[k].summary.departure_t)} t</option>`).join('');
    evo.hidden = false;
    const svg = (c, scale) => {
      const e = Object.assign({}, c.envelope, { tip: c.summary.wing_tip_radius_m });
      const W = 880, H = scale === 'ship' ? 300 : 320;
      const x0 = scale === 'ship' ? -420 : -1500, x1 = scale === 'ship' ? 460 : 1500;
      const rmax = scale === 'ship' ? 180 : Math.max(12000, e.tip * 1.05);
      const sx = W / (x1 - x0), sy = scale === 'ship' ? sx : (H - 30) / rmax;
      const X = (x) => ((x - x0) * sx).toFixed(1), Y = (r) => (H - 20 - r * sy).toFixed(1);
      const h = ship.hull;
      const p = [`<line x1="0" y1="${Y(0)}" x2="${W}" y2="${Y(0)}" class="axis"/>`,
        `<rect class="hull" x="${X(h.x_aft)}" y="${Y(h.r)}" width="${((h.x_fwd - h.x_aft) * sx).toFixed(1)}" height="${(h.r * sy).toFixed(1)}"/>`,
        `<rect class="hull" x="${X(h.ring_x - 2)}" y="${Y(h.ring_r)}" width="${Math.max(1.5, 6 * sx).toFixed(1)}" height="${(h.ring_r * sy).toFixed(1)}"/>`,
        `<rect class="wing" x="${X(e.wing_x_m[0])}" y="${Y(Math.min(e.tip, rmax))}" width="${((e.wing_x_m[1] - e.wing_x_m[0]) * sx).toFixed(1)}" height="${((Math.min(e.tip, rmax) - 10) * sy).toFixed(1)}"/>`,
        `<rect class="shield" x="${X(e.x_shield_aft_m)}" y="${Y(e.shield_r_m)}" width="${Math.max(1.5, (e.x_shield_fwd_m - e.x_shield_aft_m) * sx).toFixed(1)}" height="${(e.shield_r_m * sy).toFixed(1)}"/>`,
        `<rect class="module" x="${X(e.x_shield_fwd_m)}" y="${Y(6.5)}" width="${((e.x_module_fwd_m - e.x_shield_fwd_m) * sx).toFixed(1)}" height="${(6.5 * sy).toFixed(1)}"/>`];
      if (e.x_bow_m > h.x_fwd) p.push(`<rect class="stretch" x="${X(h.x_fwd)}" y="${Y(h.r)}" width="${((e.x_bow_m - h.x_fwd) * sx).toFixed(1)}" height="${(h.r * sy).toFixed(1)}"/>`);
      e.loops.forEach((L) => { if (L.r_m <= rmax) p.push(`<circle class="loop" cx="${X(L.x_m)}" cy="${Y(L.r_m)}" r="3"/>`); });
      p.push(`<circle class="burn" cx="${X(e.x_burn_m)}" cy="${Y(0)}" r="4"/>`);
      const bar = scale === 'ship' ? 100 : 5000;
      p.push(`<g class="bar"><line x1="12" y1="${H - 6}" x2="${(12 + bar * sx).toFixed(1)}" y2="${H - 6}"/><text x="12" y="${H - 11}">${scale === 'ship' ? '100 m' : '5 km along the axis'}</text></g>`);
      return `<svg class="env" viewBox="0 0 ${W} ${H}" role="img" aria-label="Envelope ${scale}">${p.join('')}</svg>`;
    };
    const draw = () => {
      const k = sel.value;
      const c = D.cases[k];
      if (!c) { evoOut.innerHTML = ''; return; }
      const e = c.envelope;
      evoOut.innerHTML = `<figure class="figure"><figcaption>${badge('st', c.status, D.vocab.status[c.status])} ${esc(name(k))}: ${num('departure_t', c.summary.departure_t)} t, `
        + `layout length ${num('x', e.length_m)} m, shield r ${num('x', e.shield_r_m)} m, radiator tip ${num('wing_tip_radius_m', c.summary.wing_tip_radius_m)} km`
        + (c.coupled ? `; coupled check ${esc(c.coupled.status)}${c.coupled.summary ? ' ' + num('departure_t', c.coupled.summary.departure_t) + ' t' : ''}` : '')
        + `</figcaption>${svg(c, 'ship')}${svg(c, 'span')}</figure>`;
    };
    sel.addEventListener('change', draw);
    draw();
  }
})();
