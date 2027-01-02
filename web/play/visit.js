// The one visit this browser keeps (#442), for the game (shell.html, godot/scripts/session.gd writes it) and the start pages (launch.js,
// trainee-route.js). It lives on the visitor's device and is sent nowhere. Where the device keeps nothing, it lasts as long as the tab.
// A game that opens takes the visit over, and the one in an older tab stops writing: two tabs never overwrite each other.
(function () {
  if (globalThis.wayfarerVisit) return;
  const RECORD = 'wayfarerSession', HOLDER = 'wayfarerVisitHolder', SCHEMA = 1;
  const KEPT = {
    device: 'Your visit is kept in this browser, on this device only.',
    window: 'This is a private window: your visit is kept only until you close it.',
    unsure: 'Your visit is kept in this browser, on this device only. A private window forgets it when you close it.',
    tab: 'This browser has no room to keep your visit. It lasts until you close this tab.',
  };

  function openVisit({ device, tab, storage = globalThis.navigator?.storage, newId = () => `${Date.now()}-${Math.random().toString(36).slice(2)}`, now = () => Date.now() / 1000 }) {
    const attempt = (open, act) => { try { return { ok: true, value: act(open()) }; } catch (e) { return { ok: false, value: null }; } };
    const get = (open, key) => attempt(open, store => store.getItem(key)).value;
    const set = (open, key, text) => attempt(open, store => store.setItem(key, text)).ok;
    const remove = (open, key) => attempt(open, store => store.removeItem(key));
    const id = newId();
    let onlyThisTab = false, stopped = false, hasRoom = true, isPrivate = null;
    let onElsewhere = () => {}, onNoRoom = () => {};

    function parse(text) {
      if (!text) return null;
      try {
        const visit = JSON.parse(text);
        return visit && typeof visit === 'object' && visit.schema === SCHEMA ? visit : null;
      } catch (e) { return null; }
    }
    // The tab holds a copy only while the device had no room for it, or from before the device kept one.
    function text() {
      const copies = (onlyThisTab ? [tab] : [device, tab]).map(open => get(open, RECORD)).filter(Boolean).map(text => ({ text, visit: parse(text) }));
      const savedAt = copy => copy.visit ? Number(copy.visit.saved_at) || 0 : -1;
      return copies.reduce((best, copy) => best && savedAt(best) >= savedAt(copy) ? best : copy, null)?.text ?? '';
    }
    function read() {
      const kept = text();
      return { visit: parse(kept), isDamaged: kept !== '' && !parse(kept) };
    }
    function write(record) {
      const fits = !onlyThisTab && set(device, RECORD, record);
      if (fits) remove(tab, RECORD);
      else set(tab, RECORD, record);
      if (hasRoom && !fits && !onlyThisTab) { hasRoom = false; onNoRoom(); } else hasRoom = fits || onlyThisTab;
    }
    function takeOver() {
      if (!set(device, HOLDER, id)) remove(device, HOLDER);
    }
    function stop() {
      if (stopped) return;
      stopped = true;
      onElsewhere();
    }

    return {
      text, read,
      hasVisit: () => !!read().visit?.perspective,
      // A page opened with engine arguments (a check, a comparison) keeps its visit to itself.
      play(options) {
        ({ onlyThisTab = false, onElsewhere = onElsewhere, onNoRoom = onNoRoom } = options);
        if (!onlyThisTab) takeOver();
      },
      keep(record) {
        if (stopped) return;
        const holder = onlyThisTab ? id : get(device, HOLDER);
        if (holder && holder !== id) { stop(); return; }
        if (!holder) takeOver();
        write(record);
      },
      heard(event) {
        if (!onlyThisTab && event.key === HOLDER && event.newValue && event.newValue !== id) stop();
      },
      change(visit) {
        takeOver();
        write(JSON.stringify({ ...visit, saved_at: now() }));
      },
      startAnew() {
        takeOver();
        for (const open of [device, tab]) remove(open, RECORD);
      },
      where: () => !hasRoom ? KEPT.tab : isPrivate === null ? KEPT.unsure : isPrivate ? KEPT.window : KEPT.device,
      // Firefox and Safari refuse a private window its own files; Chrome and its kin do not tell, so the words cover both there.
      async look() {
        if (!attempt(device, store => { store.setItem(HOLDER + 'Test', '1'); store.removeItem(HOLDER + 'Test'); }).ok && hasRoom) { hasRoom = false; onNoRoom(); }
        if (!globalThis.chrome && storage?.getDirectory) isPrivate = await storage.getDirectory().then(() => false, () => true);
        return this.where();
      },
    };
  }

  const visit = globalThis.wayfarerVisit = openVisit({ device: () => globalThis.localStorage, tab: () => globalThis.sessionStorage });
  visit.openVisit = openVisit;
  globalThis.addEventListener?.('storage', event => visit.heard(event));
}());
