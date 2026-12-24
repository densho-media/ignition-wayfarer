// WEB-002 click-to-load launcher, shared by Explore Interior (../interior/) and Explore Exterior (../exterior/) (play/ itself redirects to ../explore/).
// The page fetches only play.json (past the browser cache) and, on Start, opens the content-named Godot page of the one shared
// package; the hash tells the engine which experience to start (shell.html, godot/scripts/web_page.gd). Nothing heavy loads before
// Start, and the other experience's files are never requested: both scenes live in the same engine and pack.
//   wayfarerLaunch({ hash: '' | '#exterior', touch: true | false })
function wayfarerLaunch(opts) {
  const start = document.getElementById('start'), size = document.getElementById('size'), cap = document.getElementById('cap');
  const playDir = '../play/';
  let play = null;
  fetch(playDir + 'play.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : Promise.reject(new Error(`play.json ${r.status}`))).then(p => {
    play = p;
    const mb = Object.values(p.bytes).reduce((a, b) => a + b, 0) / 1e6;
    size.textContent = `${mb.toFixed(0)} MB download when you press Start, once: later visits and the other experience reuse it.`;
    if (!start.dataset.blocked) start.disabled = false;
  }).catch(err => { if (window.wosNoPlay) { console.info('play package:', err.message); wosNoPlay('the interactive build is not part of this release'); } else { size.textContent = `This release has no interactive build (${err.message}).`; start.disabled = true; } });
  // Capability probe without starting anything heavy: a throwaway WebGL 2 context, released at once.
  (() => {
    const gl = document.createElement('canvas').getContext('webgl2');
    const touchOnly = matchMedia('(pointer: coarse)').matches && !matchMedia('(pointer: fine)').matches;
    const notes = [];
    if (!gl) { notes.push('This browser did not provide WebGL 2, which the engine needs. Ship 3D may still work.'); start.disabled = true; start.dataset.blocked = '1'; }
    else gl.getExtension('WEBGL_lose_context')?.loseContext();
    if (!WebAssembly?.validate) notes.push('WebAssembly is unavailable.');
    if (touchOnly) notes.push(opts.touch
      ? 'Touch device: the game shows touch controls. It needs a recent phone and the download above; Ship 3D is the lighter choice.'
      : 'Touch device: this experience is flown with a keyboard (thrusters on 12 keys); it has no touch controls yet. Explore Interior and '
        + 'Ship 3D work with touch.');
    cap.textContent = notes.join(' ');
  })();
  start.addEventListener('click', () => { if (play && !start.dataset.blocked) location.assign(playDir + play.entry + (opts.hash || '')); });
  offerNewFlight(document.getElementById('new-flight'));
  // LOCO-001/002: the other starts of the same package (the full station excursion, the hatch, the guided First Flight)
  for (const b of document.querySelectorAll('[data-start-hash]')) {
    b.disabled = true;
    const ready = setInterval(() => { if (play || start.dataset.blocked) { clearInterval(ready); b.disabled = !play || !!start.dataset.blocked; } }, 200);
    b.addEventListener('click', () => { if (play && !start.dataset.blocked) location.assign(playDir + play.entry + b.dataset.startHash); });
  }
}

// The flight to Mars outlives a visit in this browser tab (godot/scripts/session.gd): the button drops it, so the ship starts from
// its Earth orbit again.
function offerNewFlight(button) {
  if (!button) return;
  let session = null;
  try { session = JSON.parse(sessionStorage.getItem('wayfarerSession')); } catch (e) { return; }
  if (!(session?.flight_days >= 0.1)) return;
  button.hidden = false;
  button.addEventListener('click', () => {
    sessionStorage.setItem('wayfarerSession', JSON.stringify({ ...session, flight: {}, flight_days: 0 }));
    button.textContent = 'Flight set back to Earth orbit';
    button.disabled = true;
  });
}
