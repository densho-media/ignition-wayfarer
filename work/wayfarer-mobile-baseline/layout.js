(() => {
  const vw = innerWidth, vh = innerHeight, de = document.documentElement;
  const box = e => { if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; };
  const shown = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !e.closest('[hidden], details:not([open]) > :not(summary)'); };
  const bar = document.querySelector('.wos-bar'), mods = document.querySelector('.wos-bar nav, .wos-mods'), sub = document.querySelector('nav.wos-sub');
  const fixedBottom = [...document.querySelectorAll('body *')].filter(e => { const s = getComputedStyle(e);
    const r = e.getBoundingClientRect(); return (s.position === 'fixed' || s.position === 'sticky') && r.bottom >= vh - 2 && r.height > 20 && r.width > vw / 2; });
  const stickyTop = [...document.querySelectorAll('body *')].filter(e => { const s = getComputedStyle(e);
    const r = e.getBoundingClientRect(); return (s.position === 'fixed' || s.position === 'sticky') && r.top <= 1 && r.height > 20 && r.width > vw / 2; });
  const rail = [...document.querySelectorAll('body *')].filter(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
    return (s.position === 'fixed' || s.position === 'sticky') && r.left <= 1 && r.height > vh / 2 && r.width < vw / 3; })
    .reduce((m, e) => Math.max(m, e.getBoundingClientRect().right), 0);
  const chromeTop = stickyTop.reduce((m, e) => Math.max(m, e.getBoundingClientRect().bottom), 0);
  const chromeBottom = fixedBottom.reduce((m, e) => Math.max(m, vh - e.getBoundingClientRect().top), 0);
  const targets = [...document.querySelectorAll('a[href], button, summary, input, select, [role="button"], [role="tab"]')].filter(shown);
  const small = targets.filter(e => { const r = e.getBoundingClientRect(); return r.width < 44 || r.height < 44; });
  const inShell = e => !!e.closest('.wos-bar, nav.wos-sub, .wos-journey');
  const clipped = [...document.querySelectorAll('nav, [role="tablist"], .tabs, table')].filter(e => shown(e) && e.scrollWidth > e.clientWidth + 1)
    .map(e => ({sel: e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).join('.') : ''),
                scroll: e.scrollWidth, client: e.clientWidth}));
  const primary = [...document.querySelectorAll('#wos-work .button, main .button, .button')].filter(shown)[0];
  const h1 = document.querySelector('h1');
  const guides = [...document.querySelectorAll('.wos-guide')].filter(shown).length;
  const counts = [...document.querySelectorAll('.wos-bar [class*="adv"], .wos-bar .count, .wos-bar .badge')].filter(shown).map(e => e.textContent.trim()).filter(t => /\d/.test(t));
  const tabs = sub ? [...sub.querySelectorAll('a')] : [];
  const tabsOut = tabs.filter(a => { const r = a.getBoundingClientRect(), n = sub.getBoundingClientRect(); return r.left < n.left - 1 || r.right > n.right + 1; }).length;
  return {
    kind: document.body.dataset.kind || null,
    profile: document.body.dataset.profile || de.dataset.profile || null,
    title: document.title, h1: h1 ? h1.textContent.trim().slice(0, 90) : null,
    doc: [de.scrollWidth, de.scrollHeight], overflow_x: de.scrollWidth > vw + 1, screens: +(de.scrollHeight / vh).toFixed(2),
    ship_line: box(bar), module_bar: box(mods), bar_at_bottom: !!mods && mods.getBoundingClientRect().top > vh / 2,
    tab_row: sub ? {box: box(sub), tabs: tabs.length, out_of_view: tabsOut, clipped: sub.scrollWidth > sub.clientWidth + 1} : null,
    journey: !!document.querySelector('.wos-journey'), guides,
    shell_counts: counts,
    chrome_px: {top: Math.round(chromeTop), bottom: Math.round(chromeBottom), left_rail: Math.round(rail),
      share: +(1 - (vh - chromeTop - chromeBottom) * (vw - rail) / (vw * vh)).toFixed(2)},
    primary: primary ? {text: primary.textContent.trim().slice(0, 40), box: box(primary), above_fold: primary.getBoundingClientRect().bottom <= vh - chromeBottom} : null,
    canvases: [...document.querySelectorAll('canvas')].filter(shown).map(box),
    first_canvas_share: (() => { const c = [...document.querySelectorAll('canvas')].filter(shown)[0]; if (!c) return 0;
      const r = c.getBoundingClientRect(); const h = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0)); return +(h * Math.min(r.width, vw) / (vw * vh)).toFixed(2); })(),
    targets: targets.length, small_targets: small.length, small_shell_targets: small.filter(inShell).length,
    clipped,
    details: document.querySelectorAll('details').length,
  };
})()
