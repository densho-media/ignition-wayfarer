  // #116 lab (split build only): the start perspective's packs download in parallel with the engine (Engine.preloadFile, copied into
  // the virtual file system before the game starts); a later perspective's packs are fetched by the page on request from WfPacks and
  // copied in with Engine.copyToFS, so the transfer runs outside the engine's frame loop.
  (function () {
    const files = LAB_PACK_FILES;
    const needs = { interior: ['ship', 'interior'], exterior: ['ship', 'eva'], helm: ['ship'] };
    const base = new URL('packs/', location.href).href;
    const state = {};
    window.wayfarerPacks = {
      state,
      get(name) {
        if (state[name]) return;
        state[name] = 'loading';
        const t0 = performance.now();
        fetch(base + files[name]).then((r) => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); })
          .then((b) => { engine.copyToFS('/tmp/wf_packs/' + files[name], b); state[name] = 'ready ' + Math.round(performance.now() - t0); })
          .catch((e) => { state[name] = 'failed ' + e; });
      },
    };
    for (const name of needs[experience] || needs.interior) {
      engine.preloadFile(base + files[name], '/tmp/wf_packs/' + files[name]);
      state[name] = 'preloaded';
    }
  }());
