// WEB-002 click-to-load launcher, shared by interior/, exterior/ and sets/ (play/ itself redirects to ../explore/).
// Before a press the page fetches only play.json; both experiences live in one content-named package, and the hash picks the start
// (shell.html, godot/scripts/web_page.gd).
//   wayfarerLaunch({ hash: '' | '#exterior', touch: true | false })
const PLAY_DIR = '../play/';
const RELEASE_TRUSTED_MS = 60000;

function wayfarerLaunch({ hash = '', touch }) {
  const start = document.getElementById('start'), size = document.getElementById('size'), cap = document.getElementById('cap');
  const starts = new Map([[start, hash], ...[...document.querySelectorAll('[data-start-hash]')].map(b => [b, b.dataset.startHash])]);
  const release = releaseLookup();
  let opening = false;
  size.setAttribute('role', 'status');

  const showSize = () => release.current().then(play => { if (!opening) size.textContent = downloadNote(play); }, showProblem);
  function showProblem(problem) {
    if (problem.notInRelease && window.wosNoPlay) { console.info('play package:', problem.message); wosNoPlay('the interactive build is not part of this release'); }
    else if (!opening) size.textContent = `The ship package could not be reached (${problem.message}). Check your connection, then press a start button again.`;
  }
  async function open(startHash) {
    if (opening) return;
    opening = true;
    size.textContent = 'Opening…';
    const problem = await servedEntry(release, startHash).then(entry => location.assign(PLAY_DIR + entry + startHash), e => e);
    opening = false;
    if (problem) showProblem(problem);
  }

  const notes = capabilityNotes(touch);
  cap.textContent = notes.text;
  for (const [button, startHash] of starts) {
    button.disabled = notes.blocked;
    if (notes.blocked) { button.dataset.blocked = '1'; continue; }
    button.addEventListener('pointerdown', () => release.current().then(play => play.loads[experienceOf(startHash)].slice(0, 2).forEach(readyInCache), () => {}));
    button.addEventListener('click', () => open(startHash));
  }
  addEventListener('pageshow', e => { if (e.persisted) showSize(); });
  showSize();
  offerNewFlight(document.getElementById('new-flight'));
}

function releaseLookup() {
  let request = null, requestedAt = 0;
  const refresh = () => {
    requestedAt = performance.now();
    const asked = request = fetch(PLAY_DIR + 'play.json', { cache: 'no-store' }).then(r => {
      if (r.ok) return r.json();
      throw Object.assign(new Error(`play.json ${r.status}`), { notInRelease: r.status === 404 });
    });
    asked.catch(() => { if (request === asked) request = null; });
    return asked;
  };
  return { refresh, current: () => request && performance.now() - requestedAt < RELEASE_TRUSTED_MS ? request : refresh() };
}

async function servedEntry(release, startHash) {
  for (const lookUp of [release.current, release.refresh]) {
    const play = await lookUp();
    const [entry] = await Promise.all([fetch(PLAY_DIR + play.entry), ...play.loads[experienceOf(startHash)].map(readyInCache)]);
    if (entry.ok) { await entry.arrayBuffer(); return play.entry; }
    if (entry.status !== 404) throw new Error(`${play.entry} ${entry.status}`);
  }
  throw new Error('a new release is being published');
}

async function readyInCache(file) {
  const cached = await headersOnly(file, { cache: 'only-if-cached', mode: 'same-origin' });
  if (!cached?.ok) prefetch(file);
  else if (pastItsLifetime(cached)) await headersOnly(file, { cache: 'no-cache' });
}

async function headersOnly(file, options) {
  const response = await fetch(PLAY_DIR + file, options).catch(() => null);
  response?.body?.cancel();
  return response;
}

function pastItsLifetime(response) {
  const lifetimeS = Number(/max-age=(\d+)/.exec(response.headers.get('Cache-Control'))?.[1] ?? 0);
  const ageS = (Date.now() - Date.parse(response.headers.get('Date'))) / 1000 + Number(response.headers.get('Age') ?? 0);
  return !(ageS < lifetimeS);
}

function prefetch(file) {
  const href = PLAY_DIR + file;
  if (document.head.querySelector(`link[rel="prefetch"][href="${href}"]`)) return;
  const link = Object.assign(document.createElement('link'), { rel: 'prefetch', href });
  link.onload = link.onerror = () => link.remove();
  document.head.append(link);
}

const experienceOf = startHash => /helm/.test(startHash) ? 'helm' : /exterior/.test(startHash) ? 'exterior' : 'interior';

function downloadNote(play) {
  const mb = Object.values(play.bytes).reduce((a, b) => a + b, 0) / 1e6;
  return `${mb.toFixed(0)} MB download when you press Start, once: later visits and the other experience reuse it.`;
}

function capabilityNotes(touch) {
  const gl = document.createElement('canvas').getContext('webgl2');
  const touchOnly = matchMedia('(pointer: coarse)').matches && !matchMedia('(pointer: fine)').matches;
  const notes = [];
  if (gl) gl.getExtension('WEBGL_lose_context')?.loseContext();
  else notes.push('This browser did not provide WebGL 2, which the engine needs. Ship 3D may still work.');
  if (!window.WebAssembly?.validate) notes.push('WebAssembly is unavailable.');
  if (touchOnly) notes.push(touch
    ? 'Touch device: the game shows touch controls. It needs a recent phone and the download above; Ship 3D is the lighter choice.'
    : 'Touch device: this experience is flown with a keyboard (thrusters on 12 keys); it has no touch controls yet. Explore Interior and '
      + 'Ship 3D work with touch.');
  return { blocked: !gl, text: notes.join(' ') };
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
