// Wayfarer Operating System shell behaviour (docs/WOS.md): shortcuts, full screen, the sections and help sheets (browser Back closes
// an open sheet), panel toggles with remembered state, and the scenario chip. Presentation only: it never writes ship, simulation or scenario values anywhere but
// the chip, and every page works without it.
(() => {
  const root = document.documentElement, KEY = 'wos.v1';
  root.classList.add('js');
  const MEANING = {
    phys: 'Physics: established physics or a published measurement.', model: 'Model: our own calculation, simulation or estimate.',
    target: 'Target: a design value or requirement, not a demonstrated capability.', open: 'Open: not resolved yet.',
    fic: "Fiction: a declared assumption beyond today's engineering.",
  };
  const prefs = (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } })();
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(prefs)); } catch { /* storage blocked: defaults stay */ } };
  const bar = document.getElementById('wos-bar');
  const page = location.pathname.replace(/index\.html$/, '');

  // Panel toggles: <button data-wos-toggle="id"> opens and closes #id (hidden), remembered per page.
  const panels = (prefs.panels ||= {})[page] ||= {};
  for (const b of document.querySelectorAll('[data-wos-toggle]')) {
    const target = document.getElementById(b.dataset.wosToggle);
    if (!target) continue;
    b.setAttribute('aria-controls', target.id);
    const set = open => { target.hidden = !open; b.setAttribute('aria-expanded', String(open)); };
    if (b.dataset.wosToggle in panels) set(panels[b.dataset.wosToggle]);
    else b.setAttribute('aria-expanded', String(!target.hidden));
    b.addEventListener('click', () => { const open = target.hidden; set(open); panels[b.dataset.wosToggle] = open; save(); });
  }

  // Full screen (focus mode): the workspace takes the whole screen (and the screen, where the browser allows); the exit button, \ or Esc
  // returns. The button that was pressed keeps the keyboard focus on its counterpart.
  const focus = on => {
    const from = document.activeElement;
    root.classList.toggle('wos-focus', on);
    if (from?.matches?.('.wos-imm, .wos-exit')) document.querySelector(on ? '.wos-exit' : '.wos-imm')?.focus();
    window.dispatchEvent(new Event('resize'));
    if (on && root.requestFullscreen && matchMedia('(pointer: fine)').matches) root.requestFullscreen().catch(() => {});
    if (!on && document.fullscreenElement) document.exitFullscreen().catch(() => {});
  };
  document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && root.classList.contains('wos-focus')) focus(false); });
  for (const b of document.querySelectorAll('[data-wos-focus]')) b.addEventListener('click', () => focus(!root.classList.contains('wos-focus')));

  // The sheets (the ship line's own disclosures): one open at a time, closed by Escape, a click elsewhere or browser Back. An open
  // sheet is a history entry, so Back closes it before it leaves the page; a link inside it leaves that entry first.
  const sheets = [...document.querySelectorAll('.wos-bar > details')];
  let leaveTo = null;
  document.addEventListener('click', e => { for (const d of sheets) if (d.open && (!d.contains(e.target) || e.target === d)) d.open = false; });
  for (const d of sheets) {
    d.addEventListener('toggle', () => {
      if (d.open) {
        for (const o of sheets) if (o !== d) o.open = false;
        if (!history.state?.wosSheet) history.pushState({ ...history.state, wosSheet: 1 }, '');
      } else if (d.dataset.popped) delete d.dataset.popped;
      else if (history.state?.wosSheet && !sheets.some(o => o.open)) history.back();
    });
    d.addEventListener('click', e => {
      const a = e.target.closest('a[href]');
      if (!a || !d.contains(a) || !history.state?.wosSheet || e.ctrlKey || e.metaKey || e.shiftKey || a.target) return;
      e.preventDefault(); leaveTo = a.href; history.back();
    });
  }
  addEventListener('popstate', () => {
    for (const d of sheets) if (d.open) { d.dataset.popped = 1; d.open = false; }
    if (leaveTo) { const to = leaveTo; leaveTo = null; location.assign(to); }
  });

  // Guidance strips (docs/WOS.md section 7): dismissed ones stay closed in this browser; the help sheet shows them again.
  const guides = prefs.guides ||= {};
  for (const g of document.querySelectorAll('[data-guide]')) {
    if (guides[g.dataset.guide]) g.hidden = true;
    g.querySelector('[data-wos-dismiss]')?.addEventListener('click', () => { g.hidden = true; guides[g.dataset.guide] = 1; save(); });
  }
  // The journey strip: the steps already visited in this browser are marked on its dots. Steps are keyed by their page, so a new step
  // keeps the marks; marks kept by position before the Fiji Drive step (#42) are moved to their pages once.
  const jr = document.querySelector('.wos-journey[data-step]');
  if (jr) {
    const seen = prefs.journey ||= {};
    const before = ['fusion-ignition', 'fusion', 'fortress', 'human-g', 'burn', 'flight', 'first-ignition'];
    for (const k of Object.keys(seen)) if (/^\d+$/.test(k)) { if (before[k]) seen[before[k]] = 1; delete seen[k]; }
    seen[jr.dataset.step] = 1; save();
    for (const d of jr.querySelectorAll('[data-j]')) if (seen[d.dataset.j]) d.classList.add('seen');
  }
  document.querySelector('[data-wos-reset-guides]')?.addEventListener('click', () => {
    prefs.guides = {}; save();
    for (const g of document.querySelectorAll('[data-guide]')) g.hidden = false;
  });
  // A link to a section inside a closed disclosure opens it.
  const reveal = () => { const t = location.hash && document.getElementById(location.hash.slice(1)); for (let d = t?.closest?.('details') ?? t?.querySelector?.(':scope > details'); d; d = d.parentElement.closest('details')) d.open = true; };
  addEventListener('hashchange', reveal); reveal();

  // Shortcuts: g then a destination or Science area letter (earlier module letters too); \ full screen; Esc closes a sheet or leaves it.
  const keys = new Map();
  for (const a of bar?.querySelectorAll('[data-wos-key]') || []) for (const k of a.dataset.wosKey + (a.dataset.wosAlias || '')) keys.set(k, a.href);
  let lead = 0;
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.('input, textarea, select, [contenteditable]')) return;
    if (e.key === 'Escape') {
      const open = sheets.find(d => d.open);
      if (open) { open.open = false; open.querySelector('summary').focus(); return; }
      if (root.classList.contains('wos-focus')) focus(false);
      return;
    }
    if (e.key === '\\') { focus(!root.classList.contains('wos-focus')); e.preventDefault(); return; }
    if (e.key === 'g' && !lead) { lead = e.timeStamp; return; }
    if (lead && e.timeStamp - lead < 1500 && keys.has(e.key)) { e.preventDefault(); location.href = keys.get(e.key); }
    lead = 0;
  }, true);

  // Over a 3D view the controls step back while the pointer rests; any movement, touch or key brings them back. They stay while the
  // keyboard or the pointer is on one, while a panel is open and until the view has been used once.
  const FADE_AFTER_MS = 3500;
  const fading = [...document.querySelectorAll('[data-wos-fade]')];
  if (fading.length) {
    let rest = 0, used = false;
    const inUse = () => fading.some(e => e.matches(':hover, :has(:focus-visible), :focus-visible') || e.querySelector('[aria-expanded="true"]'))
      || sheets.some(d => d.open);
    const fade = () => { if (inUse()) wakeControls(); else root.classList.add('wos-idle'); };
    const wakeControls = e => {
      used ||= e?.type === 'pointerdown' || e?.type === 'wheel';
      root.classList.remove('wos-idle');
      clearTimeout(rest);
      if (used) rest = setTimeout(fade, FADE_AFTER_MS);
    };
    for (const type of ['pointermove', 'pointerdown', 'wheel', 'touchmove', 'keydown', 'focusin']) addEventListener(type, wakeControls, { capture: true, passive: true });
  }

  // A module announces a running simulation or scenario; it is a property of this page only (never stored, never shared).
  const chip = bar?.querySelector('.wos-scn');
  const narrow = matchMedia('(max-width: 699px), (max-height: 499px)');
  const placeChip = () => {              // a short ship line has no room for the page name and the chip: the chip goes below it
    if (!chip) return;
    chip.classList.toggle('below', narrow.matches);
    if (narrow.matches) bar.after(chip); else bar.querySelector('.wos-nav')?.after(chip);
  };
  narrow.addEventListener('change', placeChip); placeChip();

  // A label says what it means: a click or tap on one opens a short note, with the way to the legend page. The mark comes from the
  // stylesheet (tools/marks.py), so a label a simulation writes later works the same.
  const home = bar?.querySelector('.mark')?.href || './';
  let note = null;
  const closeNote = () => { note?.remove(); note = null; };
  document.addEventListener('click', e => {
    if (note?.contains(e.target)) return;
    closeNote();
    const label = e.target.closest?.('.st, .cls, .cl, .bt, .ev');
    if (!label || label.closest('a, button, label, summary, select')) return;
    const key = getComputedStyle(label).getPropertyValue('--mark').trim() || /\bev-(\w+)/.exec(label.className)?.[1];
    if (!key || !(key in MEANING)) return;
    note = document.createElement('p');
    note.className = 'wos-note'; note.role = 'status';
    note.append(`${MEANING[key]} `, Object.assign(document.createElement('a'), { href: `${home}labels/#${key}`, textContent: 'What the labels mean' }));
    document.body.append(note);
    const r = label.getBoundingClientRect();
    note.style.left = `${Math.max(12, Math.min(r.left, innerWidth - note.offsetWidth - 12)) + scrollX}px`;
    note.style.top = `${(r.bottom + 6 + note.offsetHeight > innerHeight ? r.top - note.offsetHeight - 6 : r.bottom + 6) + scrollY}px`;
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeNote(); });

  // Tables and diagrams on a narrow screen: a table wider than its place becomes one card per row, each value under its column's name.
  // A long one shows its first rows and a button for the rest. One with several header rows keeps its columns and says that it goes on
  // sideways, as a wide diagram does.
  const CARDS_AT_FIRST = 12, CARD_SHORT_VALUE = 18, FIGURE_TEXT_SCALE = 0.9;
  const sideways = place => place.classList.toggle('swipe', place.scrollWidth > place.clientWidth + 1);
  const asCards = table => {
    const first = table.rows[0], header = first?.querySelector('th:not(:first-child)') ? first : null, names = [...header?.cells || []];
    const plain = first?.cells.length > 1 && names.every(c => c.tagName === 'TH' && c.colSpan === 1)
      && [...table.rows].every(r => r === header || !r.querySelector('th:not(:first-child)'));
    if (!plain) return false;
    header?.classList.add('names');
    for (const name of names) name.setAttribute('role', 'columnheader');
    table.setAttribute('role', 'table');
    for (const row of table.rows) {
      row.setAttribute('role', 'row');
      if (row !== header) [...row.cells].forEach((cell, i) => {
        cell.setAttribute('role', i || cell.tagName === 'TD' ? 'cell' : 'rowheader');
        if (row.cells.length === names.length) cell.dataset.name = names[i].textContent.trim();
        cell.classList.toggle('across', !i || cell.textContent.trim().length > CARD_SHORT_VALUE);
      });
    }
    table.classList.add('cards');
    offerLaterRows(table);
    return true;
  };
  const offerLaterRows = table => {
    const rows = [...table.rows].filter(r => !r.classList.contains('names')), later = rows.slice(CARDS_AT_FIRST);
    if (table.dataset.rows || later.length < CARDS_AT_FIRST / 2) return;
    table.dataset.rows = 'first';
    for (const row of later) row.classList.add('later');
    const all = Object.assign(document.createElement('button'), { type: 'button', className: 'secondary all-rows', textContent: `Show all ${rows.length} rows` });
    all.addEventListener('click', () => { table.dataset.rows = 'all'; all.remove(); later[0].tabIndex = -1; later[0].focus({ preventScroll: true }); });
    table.after(all);
  };
  const fitNarrow = () => {
    if (innerWidth >= 700) {
      for (const table of document.querySelectorAll('table.cards')) table.classList.remove('cards');
      for (const figure of document.querySelectorAll('main svg.figure-svg')) figure.style.minWidth = '';
      return;
    }
    for (const table of document.querySelectorAll('main table')) {
      if (!table.offsetWidth || table.closest('.wos-table')) continue;
      const place = table.closest('.scroll') || table.parentElement;
      if ((table.classList.contains('cards') || table.scrollWidth > place.clientWidth + 1) && asCards(table)) place.classList.remove('swipe');
      else if (getComputedStyle(place).overflowX === 'auto') sideways(place);
    }
    for (const figure of document.querySelectorAll('main svg.figure-svg')) {
      const place = figure.parentElement, drawnWidth = figure.viewBox.baseVal?.width || 0;
      if (!place.clientWidth || drawnWidth * FIGURE_TEXT_SCALE <= place.clientWidth) continue;
      figure.style.minWidth = `${Math.round(drawnWidth * FIGURE_TEXT_SCALE)}px`;
      place.style.overflowX = 'auto';
      sideways(place);
    }
  };
  let fitTimer = 0;
  const fitSoon = () => { fitTimer ||= setTimeout(() => { fitTimer = 0; fitNarrow(); }, 250); };
  const work = document.querySelector('main');
  if (work && document.body.dataset.kind !== 'app') {
    new MutationObserver(() => { if (innerWidth < 700) fitSoon(); }).observe(work, { childList: true, subtree: true });
    addEventListener('toggle', fitSoon, true); addEventListener('resize', fitSoon); fitNarrow();
  }

  window.wos = {
    profile: () => matchMedia('(max-width: 699px), (max-height: 499px)').matches ? 'terminal'
      : matchMedia('(max-width: 1099px)').matches ? 'compact' : 'workstation',
    scenario(s) {
      if (!chip) return;
      chip.hidden = !s;
      chip.textContent = s ? `${s.class === 'SCENARIO' ? 'SCENARIO' : 'SIM'} · ${s.label}` : '';
      chip.classList.toggle('scn', s?.class === 'SCENARIO');
      chip.title = s ? `${s.class === 'SCENARIO' ? 'Scenario' : 'Simulation'} running on this page only: the ship state above is unchanged` : '';
    },
    prefs, save,
  };
  const line = `This screen: ${window.wos.profile()} layout, ${innerWidth} × ${innerHeight} px, `
    + `${matchMedia('(pointer: coarse)').matches ? 'touch' : 'pointer'} input.`;
  for (const e of document.querySelectorAll('#profile-now, [data-wos-profile]')) e.textContent = line;
})();
