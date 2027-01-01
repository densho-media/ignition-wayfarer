// One question, answered step by step (docs/WOS.md section 9). tools/story_question.py lays the page out, questions/<page>.js lists the steps.
//
// A step is { say, show, ask, go, facts, fiction }. `say` is the sentence and `show` sets the picture. `ask` is the "What if" that leads to the
// step and `go` the words on its button (without them the button says Next). `facts` are the few values that matter now, as [name, value] pairs.
// `where` opens a page with the whole ship and one part marked (a key of PLACES); the simulation is not needed for it.
// `fiction` marks a picture that shows something nobody can build. `say` and `facts` may be functions; they run after `show`.
import { fitFirstScreen } from './first-screen.js';
const $ = id => document.getElementById(id);
const STEP_ADDRESS = /^#step-(\d+)$/;
/** Resolves when a page script says that it is ready; the scripts of the simulations load their data by themselves. */
export async function until(ready, limitMs = 60000) {
  for (const start = performance.now(); !ready();) {
    if (performance.now() - start > limitMs) throw new Error('it took too long to load');
    await new Promise(next => setTimeout(next, 50));
  }
}
const now = value => typeof value === 'function' ? value() : value;
const element = (tag, properties, ...children) => { const e = Object.assign(document.createElement(tag), properties); e.append(...children); return e; };

/** The one "View" button in the corner of a picture. Everything that changes the view and nothing else belongs in it, on every page in
    this order and with these words: Whole, Close, what a drag does, Names, Reset. `more` holds what only this page can show. */
export function viewMenu(picture, { whole, close, drag, names, reset, more = [] }) {
  const list = element('div', { className: 'q-view-list' }, ...[whole && viewButton('Whole', whole), close && viewButton('Close', close), ...more, drag, names,
    reset && viewButton('Reset', reset)].filter(Boolean));
  list.setAttribute('role', 'group'); list.setAttribute('aria-label', 'View');
  const menu = element('details', { className: 'q-view' }, element('summary', { textContent: 'View' }), list);
  document.addEventListener('pointerdown', e => { if (!menu.contains(e.target)) menu.open = false; });
  menu.addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.open) { menu.open = false; menu.firstElementChild.focus(); e.stopPropagation(); }
  });
  picture.append(menu);
  return menu;
}

export function viewButton(name, act, pressed) {
  const button = element('button', { type: 'button', textContent: name });
  if (pressed !== undefined) button.setAttribute('aria-pressed', String(pressed));
  button.addEventListener('click', () => act(button));
  return button;
}

/** Names on the parts of a picture. `place` takes [{ name, x, y }] in picture pixels; `button` switches them for the View menu. */
export function partNames(picture, shown = false) {
  const layer = element('div', { className: 'q-names' }), tags = new Map();
  layer.setAttribute('aria-hidden', 'true'); layer.hidden = !shown;
  picture.append(layer);
  const place = parts => {
    const shown = new Set(parts.map(part => part.name)), width = layer.clientWidth, height = layer.clientHeight;
    for (const [name, tag] of tags) tag.hidden = !shown.has(name);
    for (const { name, x, y } of parts) {
      if (!tags.has(name)) { const tag = element('span', { textContent: name }); layer.append(tag); tags.set(name, tag); }
      const tag = tags.get(name), w = tag.offsetWidth, h = tag.offsetHeight;
      tag.hidden = x < 0 || y < 0 || x > width || y > height;
      tag.style.transform = `translate(${Math.min(width - w - 4, Math.max(4, x - w / 2)).toFixed(1)}px, ${Math.min(height - h - 4, Math.max(4, y - h - 10)).toFixed(1)}px)`;
    }
  };
  const button = viewButton('Names', b => { layer.hidden = !layer.hidden; b.setAttribute('aria-pressed', String(!layer.hidden)); }, shown);
  return { place, button };
}

// Places on the ship-side picture in shares of its width and height, engines on the left and the front on the right.
const PLACES = { ship: null, engines: ['Engines', 0.105, 0.45, 0.085], rings: ['Living rings', 0.64, 0.45, 0.075], shield: ['Bow Shield', 0.915, 0.45, 0.08] };
const SHIP_FROM_THE_SIDE = width => new URL(`../thumbs/ship-side-${width}.webp`, import.meta.url).href;

/** The first picture of a page: the whole ship with one part marked. Going on moves in on the part and uncovers the simulation. */
function wholeShip(picture) {
  const ring = element('span', { className: 'q-ring' }), name = element('b', { className: 'q-ring-name' });
  const ship = element('div', { className: 'q-ship' }, element('img', { alt: '', width: 1920, height: 640, decoding: 'async' }), ring, name);
  const cover = element('div', { className: 'q-where', hidden: true }, ship);
  picture.append(cover);
  return place => {
    if (place === undefined) { cover.classList.add('moved-in'); return; }
    const image = ship.firstChild, part = PLACES[place];
    if (!image.src) { image.srcset = `${SHIP_FROM_THE_SIDE(960)} 960w, ${SHIP_FROM_THE_SIDE(1920)} 1920w`; image.sizes = '(min-width: 1240px) 1240px, 100vw'; image.src = SHIP_FROM_THE_SIDE(960); }
    image.alt = `The whole ship from the side${part ? `, ${part[0]} marked` : ''}`;
    ring.hidden = name.hidden = !part;
    if (part) {
      name.textContent = part[0];
      for (const [property, share] of [['--x', part[1]], ['--y', part[2]], ['--r', part[3]]]) ship.style.setProperty(property, `${100 * share}%`);
    }
    cover.hidden = false;
    cover.classList.remove('moved-in');
  };
}

/** Runs the steps of a page. `open` makes the picture ready; with `opensAtOnce` it runs with the page, else on the first Next.
    `lab` runs when the full lab opens after a step was shown, so that the picture leaves that step.
    `controls` selects what has to stand on one screen with the picture there, and `below` names what lies further down. */
export function askQuestion({ steps, open = async () => {}, opensAtOnce = false, lab = () => {}, controls = '.itools', below }) {
  const page = $('q'), picture = page.querySelector('[data-q="picture"]'), say = $('q-say'), ask = $('q-ask'), go = $('q-go'), back = $('q-back');
  const fiction = element('span', { className: 'q-fiction', textContent: '✦ Fiction', hidden: true }), facts = element('dl', { className: 'q-facts', hidden: true });
  picture.append(element('div', { className: 'q-over' }, facts, fiction));
  const lookAtTheShip = wholeShip(picture);
  const fitLab = fitFirstScreen(page, picture, { controls, below });
  let at = 0, opening = null;
  const ready = () => opening ??= Promise.resolve(open()).catch(error => { opening = null; throw error; });

  function paint(loaded = true) {
    const step = steps[at], next = steps[at + 1], values = loaded && now(step.facts) || [];
    say.textContent = loaded || typeof step.say === 'string' ? now(step.say) : 'Loading…';
    ask.textContent = next?.ask || '';
    go.textContent = next?.go || (next ? 'Next' : 'Start again');
    go.classList.toggle('secondary', !next);
    back.hidden = !at || !next;
    $('q-onward').hidden = !!next;
    $('q-count').textContent = `${at + 1} of ${steps.length}`;
    fiction.hidden = !step.fiction;
    facts.hidden = !values.length;
    facts.replaceChildren(...values.map(([name, value]) => element('div', {}, element('dt', { textContent: name }), element('dd', { textContent: value }))));
    page.dataset.step = at + 1;
    page.toggleAttribute('data-where', 'where' in step);
    lookAtTheShip(step.where);
  }
  async function show(to) {
    go.disabled = back.disabled = true;
    const slow = setTimeout(() => { go.textContent = 'Loading…'; }, 150);
    try {
      if (steps[to].where) { if (opensAtOnce) ready().catch(() => {}); } else await ready();
      at = to;
      await steps[at].show?.();
      history.replaceState(null, '', at ? `#step-${at + 1}` : location.pathname);
      paint();
    } catch (error) {
      paint(false);
      say.textContent = `The picture could not start: ${error.message}`;
    } finally {
      clearTimeout(slow);
      go.disabled = back.disabled = false;
    }
  }
  const move = to => show(to).then(() => go.focus({ preventScroll: true }));
  go.addEventListener('click', () => move((at + 1) % steps.length));
  back.addEventListener('click', () => move(at - 1));

  function setLab(on) {
    if ((page.dataset.mode === 'lab') === on) return;
    page.dataset.mode = on ? 'lab' : 'steps';
    $('q-lab').setAttribute('aria-expanded', String(on));
    fitLab();
    window.dispatchEvent(new Event('resize'));
    if (!opening) return;
    if (on) opening.then(() => { if (page.dataset.mode === 'lab') lab(); }, () => {}); else show(at);
  }
  $('q-lab').addEventListener('click', () => { const on = page.dataset.mode !== 'lab'; setLab(on); page.scrollIntoView({ block: 'start' }); (on ? $('q-steps') : go).focus({ preventScroll: true }); });
  $('q-steps').addEventListener('click', () => { setLab(false); go.focus({ preventScroll: true }); });

  // An address that names a step shows it. One that names anything else outside the lines below belongs to the lab.
  function follow() {
    const step = STEP_ADDRESS.exec(location.hash);
    if (step) { setLab(false); show(Math.min(steps.length, Math.max(1, +step[1])) - 1); return; }
    const target = location.hash.length > 1 ? document.getElementById(location.hash.slice(1)) : null;
    if (target && $('q-deep').contains(target)) { $('numbers').open = true; target.scrollIntoView(); return; }
    if (location.hash.length > 1 || location.search.length > 1) { setLab(true); target?.scrollIntoView(); }
  }
  paint(false);
  follow();
  addEventListener('hashchange', follow);
  if (opensAtOnce && page.dataset.mode === 'steps' && !STEP_ADDRESS.test(location.hash)) show(0);
  window.__question = { steps: steps.length, state: () => ({ at, mode: page.dataset.mode, opened: !!opening }), show, setLab };
}
