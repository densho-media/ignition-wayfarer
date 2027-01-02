// WEB-002 click-to-load launcher, shared by experience/, interior/, exterior/, helm/ and sets/ (play/ itself redirects to ../explore/).
// Before a press the page fetches only play.json; both experiences live in one content-named package, and the hash picks the start
// (shell.html, godot/scripts/web_page.gd).
//   wayfarerLaunch({ hash: '' | '#exterior', touch: true | false }); the page's own address #interior-room-a1 starts the walk in that room
//   wayfarerDoors(links); a link with data-door="#interior" starts that game from the page it stands on, and leads to the start page where the game cannot run
const PLAY_DIR = '../play/';
const RELEASE_TRUSTED_MS = 60000;
const PAGES_CACHE_LIFETIME_MS = 600000;

function wayfarerLaunch({ hash = '', touch }) {
  const start = document.getElementById('start'), size = document.getElementById('size'), cap = document.getElementById('cap');
  const room = location.hash.startsWith(`${hash}-room-`) ? location.hash : null;
  if (room) start.textContent = 'Start in this room';
  const starts = new Map([[start, room || hash], ...[...document.querySelectorAll('[data-start-hash]')].map(b => [b, b.dataset.startHash])]);
  const release = releaseLookup();
  let opening = false;
  size.setAttribute('role', 'status');

  const showSize = () => release.current().then(play => {
    if (!opening) size.textContent = isDownloaded() ? 'Already on this device: it starts at once.' : downloadNote(play);
  }, showProblem);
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
    button.addEventListener('pointerdown', () => release.current().then(play => fetch(PLAY_DIR + play.entry)).catch(() => {}));
    button.addEventListener('click', () => open(button.dataset.goOn || startHash));
  }
  addEventListener('pageshow', e => { if (e.persisted) showSize(); });
  showSize();
  offerNewFlight(document.getElementById('new-flight'));
  showKeptVisit(size);
}

function wayfarerDoors(links) {
  if (capabilityNotes(true).blocked) return;
  const release = releaseLookup();
  for (const link of links) link.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    knock(link, release);
  });
}

function knock(link, release) {
  const row = link.closest('.scene-act');
  if (row.dataset.busy) return;
  const words = Object.assign(document.createElement('p'), { className: 'note', role: 'status' });
  const settle = () => { words.remove(); delete row.dataset.busy; row.hidden = false; };
  const enter = async () => {
    words.textContent = 'Opening…';
    try {
      const entry = await servedEntry(release, link.dataset.door);
      location.assign(PLAY_DIR + entry + link.dataset.door);
    } catch (problem) {
      if (problem.notInRelease) { location.assign(link.href); return; }
      settle();
      row.after(Object.assign(words, { textContent: 'The game could not be reached. Check your connection, then try again.' }));
      setTimeout(() => words.remove(), 8000);
    }
  };
  row.dataset.busy = 'yes';
  row.after(words);
  if (isDownloaded()) { enter(); return; }
  release.current().then(play => {
    const answer = (label, look, act) => Object.assign(document.createElement('button'), { type: 'button', className: look, textContent: label, onclick: act });
    const answers = Object.assign(document.createElement('span'), { className: 'scene-act' });
    const agree = answer('Download and start', '', () => { answers.remove(); enter(); });
    answers.append(agree, answer('Not now', 'secondary', () => { settle(); link.focus(); }));
    words.replaceChildren(`The game downloads once, ${downloadSize(play)}. After that it starts at once.`, answers);
    row.hidden = true;
    agree.focus({ preventScroll: true });
  }, () => location.assign(link.href));
  addEventListener('pageshow', event => { if (event.persisted) settle(); }, { once: true });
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
    const files = play.loads[experienceOf(startHash)], lastStart = LAST_START.read();
    const [entry] = await Promise.all([fetch(PLAY_DIR + play.entry), ...files.slice(1).map(file => bringNear(file, lastStart))]);
    if (entry.ok) { await entry.arrayBuffer(); LAST_START.write(files); return play.entry; }
    if (entry.status !== 404) throw new Error(`${play.entry} ${entry.status}`);
  }
  throw new Error('a new release is being published');
}

async function bringNear(file, lastStart) {
  if (!lastStart.files.includes(file)) prefetch(file);
  else if (Date.now() - lastStart.at > PAGES_CACHE_LIFETIME_MS) await revalidate(file);
}

async function revalidate(file) {
  const response = await fetch(PLAY_DIR + file, { cache: 'no-cache' }).catch(() => null);
  response?.body?.cancel();
}

const LAST_START = {
  key: 'wayfarerLastStart',
  read() {
    try { return JSON.parse(localStorage.getItem(this.key)) || { files: [] }; } catch (e) { return { files: [] }; }
  },
  write(files) {
    try { localStorage.setItem(this.key, JSON.stringify({ files, at: Date.now() })); } catch (e) { }
  },
};

function prefetch(file) {
  const href = PLAY_DIR + file;
  if (document.head.querySelector(`link[rel="prefetch"][href="${href}"]`)) return;
  const link = Object.assign(document.createElement('link'), { rel: 'prefetch', href });
  link.onload = link.onerror = () => link.remove();
  document.head.append(link);
}

const experienceOf = startHash => /helm/.test(startHash) ? 'helm' : /exterior/.test(startHash) ? 'exterior' : 'interior';

const isDownloaded = () => LAST_START.read().files.length > 0;

const downloadSize = play => `${(Object.values(play.bytes).reduce((a, b) => a + b, 0) / 1e6).toFixed(0)} MB`;

const downloadNote = play => `The first start downloads ${downloadSize(play)}, once for all three games.`;

function capabilityNotes(touch) {
  const gl = document.createElement('canvas').getContext('webgl2');
  const touchOnly = matchMedia('(pointer: coarse)').matches && !matchMedia('(pointer: fine)').matches;
  const notes = [];
  if (gl) gl.getExtension('WEBGL_lose_context')?.loseContext();
  else notes.push('This browser did not provide WebGL 2, which the game needs. The ship in 3D may still work.');
  if (!window.WebAssembly?.validate) notes.push('WebAssembly is unavailable.');
  if (touchOnly) notes.push(touch
    ? ''
    : 'This game needs a keyboard. The walk inside works with touch.');
  return { blocked: !gl, text: notes.join(' ') };
}

// The flight is part of the kept visit (visit.js): the button drops it, so the ship starts from the Yard again.
function offerNewFlight(button) {
  const visit = button && window.wayfarerVisit?.read().visit;
  const ownVisit = visit?.assignments?.free ?? visit;      // set aside while a short assignment runs on a practice ship
  if (!(ownVisit?.flight_days >= 0.1)) return;
  button.hidden = false;
  askFirst(button, 'Are you sure? The voyage under way ends. ', 'Yes, bring it back', 'Keep flying', () => {
    Object.assign(ownVisit, { flight: {}, flight_days: 0 });
    wayfarerVisit.change(visit);
    button.textContent = 'The ship is back at the Yard';
    button.disabled = true;
  });
}

function askFirst(button, words, yes, no, act) {
  const question = Object.assign(document.createElement('span'), { className: 'sure', hidden: true, textContent: words });
  const choice = (label, onclick) => Object.assign(document.createElement('button'), { type: 'button', className: 'secondary', textContent: label, onclick });
  const ask = asking => { question.hidden = !asking; button.hidden = asking; };
  const keep = choice(no, () => { ask(false); button.focus(); });
  question.setAttribute('role', 'group');
  question.append(choice(yes, () => { ask(false); act(); }), ' ', keep);
  button.after(question);
  button.addEventListener('click', () => { ask(true); keep.focus(); });
}

// Under the start button: where the visit is kept, and the way to begin anew. Continue is the start button itself (trainee-route.js).
function showKeptVisit(above) {
  const { visit, isDamaged } = window.wayfarerVisit?.read() ?? {};
  const line = Object.assign(document.createElement('p'), { className: 'note', id: 'kept-visit', hidden: !visit && !isDamaged });
  above.before(line);
  if (isDamaged) line.textContent = 'Your saved visit cannot be read. Your next start begins a new one.';
  if (!visit) return;
  const words = Object.assign(document.createElement('span'), { textContent: wayfarerVisit.where() });
  const anew = Object.assign(document.createElement('button'), { type: 'button', className: 'secondary', id: 'start-anew', textContent: 'Start anew' });
  line.append(words, document.createElement('br'), anew);
  wayfarerVisit.look().then(where => { words.textContent = where; });
  askFirst(anew, 'Your place, the voyage and the missions you did are given up. ', 'Yes, start anew', 'Keep my visit', () => {
    wayfarerVisit.startAnew();
    location.reload();
  });
}
