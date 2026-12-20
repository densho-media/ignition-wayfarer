// Wayfarer Operating System shell behaviour (docs/WOS.md): shortcuts, full screen, the sections and help sheets (browser Back closes
// an open sheet), panel toggles with remembered state, and the scenario chip. Presentation only: it never writes ship, simulation or scenario values anywhere but
// the chip, and every page works without it.
(() => {
  const root = document.documentElement, KEY = 'wos.v1';
  root.classList.add('js');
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
  // The current section tab stays in view on a narrow screen; a link to a section inside a closed disclosure opens it.
  const sub = document.querySelector('.wos-sub');
  if (sub) {
    const cur = sub.querySelector('[aria-current]');
    if (cur) sub.scrollLeft = cur.offsetLeft - (sub.clientWidth - cur.offsetWidth) / 2;
    // More sections off to a side: an edge fade and an arrow say so; the arrow scrolls the row (mouse users have no sideways wheel).
    const btn = side => sub.parentNode.querySelector(`.wos-sub-more[data-side="${side}"]`);
    const edge = () => {
      const l = sub.scrollLeft > 4, r = sub.scrollLeft + sub.clientWidth < sub.scrollWidth - 4;
      sub.dataset.more = [l && 'l', r && 'r'].filter(Boolean).join(' ');
      btn('l').hidden = !l; btn('r').hidden = !r;
    };
    for (const side of ['l', 'r']) btn(side)?.addEventListener('click', () => sub.scrollBy({ left: (side === 'r' ? 1 : -1) * sub.clientWidth * 0.7, behavior: 'smooth' }));
    sub.addEventListener('scroll', edge, { passive: true }); addEventListener('resize', edge); edge();
  }
  const reveal = () => { const t = location.hash && document.getElementById(location.hash.slice(1)); const d = t?.closest?.('details'); if (d) d.open = true; };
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

  // A module announces a running simulation or scenario; it is a property of this page only (never stored, never shared).
  const chip = bar?.querySelector('.wos-scn');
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
