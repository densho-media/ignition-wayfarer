// The systems engineer's panel: closed until the visitor asks, one lesson of mentor-lessons.js at a time, every lesson skippable. It
// keeps nothing and changes no other state; a page that follows the apprenticeship (trainee-state.js) decides in `onOutcome` what a
// finished checkpoint means. The page links site.css and mentor.css.
//
//   const mentor = await openMentor(document.querySelector('#mentor'), { siteRoot: '../', checkpoint: 'habitats', stop: 'TUBE_A' });
//   mentor.show('flight');   // the visitor moved on; an open panel stays open, a closed one stays closed
import { CHECKPOINTS } from './trainee-state.js';
import { attempt, claimText, factValues, goalText, lessonsAt, nearestSetting, settingText } from './mentor-lessons.js';

const FACTS_URL = new URL('./mentor-facts.json', import.meta.url);
let panels = 0;

async function loadFacts() {
  const response = await fetch(FACTS_URL);
  if (!response.ok) throw new Error(`mentor-facts.json ${response.status}`);
  return response.json();
}

function element(tag, properties = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(properties)) {
    if (key in node) node[key] = value; else node.setAttribute(key, value);
  }
  node.append(...children.filter(child => child !== null));
  return node;
}

// A number and its unit stay on one line.
const unbroken = text => text.replace(/(\d) (?=[a-zA-Zµ°%])/g, '$1\u00a0');

const placeOnSite = l => CHECKPOINTS.find(c => c.id === l.checkpoint).open(l.stop ?? undefined);

function claimMark(marks, key) {
  const { glyph, name, meaning } = marks[key];
  return element('span', { className: `ev ev-${key}`, title: meaning }, `${glyph} ${name}`);
}

function numbersUsed(l, record) {
  return l.facts.map(key => {
    const { label, value, unit, mark, source } = record.facts[key];
    const origin = source.startsWith('https:') ? element('a', { href: source, rel: 'noopener' }, 'source') : element('code', {}, source);
    const shown = value.toLocaleString('en-GB', { maximumSignificantDigits: 4, notation: value >= 1e9 || value < 1e-3 ? 'scientific' : 'standard' });
    return element('li', {}, `${label}: ${shown}${unit ? ` ${unit}` : ''} `, claimMark(record.marks, mark), ' ', origin);
  });
}

function reasoning(l, record) {
  const sources = (l.sources ?? []).map(url => element('li', {}, element('a', { href: url, rel: 'noopener' }, new URL(url).hostname + new URL(url).pathname)));
  return element('details', { className: 'mentor-why' },
    element('summary', {}, 'Why it works'),
    element('p', {}, l.why),
    element('p', { className: 'mentor-maths' }, l.maths),
    element('ul', { className: 'mentor-claims' }, ...l.claims.map(claim => element('li', {}, claimMark(record.marks, claim[0]), ` ${claimText(claim, factValues(record))}`))),
    element('details', { className: 'mentor-numbers' }, element('summary', {}, 'Numbers and sources'),
      element('ul', {}, ...numbersUsed(l, record), ...sources), element('p', {}, 'Ship part: ', element('code', {}, l.component))));
}

function lessonView(l, { record, position, total, siteRoot, id, onLeave }) {
  const facts = factValues(record);
  const { control } = l;
  const place = placeOnSite(l);
  let reached = false;

  const setting = element('strong');
  const result = element('p', { className: 'mentor-result' });
  const learned = element('p', { className: 'mentor-learned', hidden: true });
  const spoken = element('p', { className: 'mentor-spoken', role: 'status' });
  const leave = element('button', { type: 'button', className: 'secondary' });
  const slider = element('input', { type: 'range', id: `${id}-control`, min: control.min, max: control.max, step: control.step });
  slider.setAttribute('aria-describedby', `${id}-goal`);

  const shownSetting = () => settingText(control, Number(slider.value));
  function update() {
    const now = attempt(l, Number(slider.value), facts);
    setting.textContent = unbroken(shownSetting());
    slider.setAttribute('aria-valuetext', shownSetting());
    result.textContent = unbroken(`${now.reached ? '✓ ' : ''}${now.result}`);
    result.classList.toggle('reached', now.reached);
    if (now.reached && !reached) {
      reached = true;
      learned.textContent = unbroken(l.learned(facts));
      learned.hidden = false;
      leave.className = '';
    }
    leave.textContent = !reached ? 'Skip this one' : position < total ? 'Next question' : 'Done';
    return now;
  }
  function announce() {
    const now = update();
    spoken.textContent = [`${shownSetting()}.`, now.result, now.reached ? learned.textContent : ''].join(' ');
  }
  const setTo = value => { slider.value = nearestSetting(control, value); announce(); };
  const nudge = (steps, name) => element('button', { type: 'button', className: 'secondary mentor-nudge', 'aria-label': name,
    onclick: () => setTo(Number(slider.value) + steps * control.step) }, steps < 0 ? '−' : '+');

  slider.value = control.start;
  slider.addEventListener('input', update);
  slider.addEventListener('change', announce);
  leave.addEventListener('click', () => onLeave(reached ? 'done' : 'skipped'));
  const heading = element('h2', { id: `${id}-title`, tabIndex: -1 }, l.title);
  update();

  const body = element('div', { className: 'mentor-lesson' },
    element('p', { className: 'mentor-count' }, `Systems engineer · ${position} of ${total}`),
    heading,
    element('p', {}, unbroken(l.prompt)),
    element('div', { className: 'mentor-try' },
      element('p', { id: `${id}-goal`, className: 'mentor-goal' }, goalText(l, facts)),
      element('label', { htmlFor: slider.id }, `${control.label}: `, setting),
      element('div', { className: 'mentor-control' }, nudge(-1, 'A little less'), slider, nudge(1, 'A little more')),
      result, learned, spoken),
    element('div', { className: 'mentor-act' }, leave,
      element('button', { type: 'button', className: 'secondary', onclick: () => setTo(l.answer(facts)) }, 'Show me')),
    element('p', { className: 'mentor-ship' }, `${l.onShip} `, element('a', { href: siteRoot + place.href }, 'Go there'), ' · ',
      element('a', { href: `${siteRoot}explore/#part=${l.part}` }, `See the part: ${record.parts[l.part]}`)),
    reasoning(l, record));
  return { body, heading };
}

export async function openMentor(root, { siteRoot = '../', checkpoint = null, stop = null, onOutcome = () => {}, facts = null } = {}) {
  const record = facts ?? await loadFacts();
  const id = `mentor-${++panels}`;
  const ask = element('button', { type: 'button', className: 'secondary mentor-ask', 'aria-expanded': 'false', 'aria-controls': `${id}-panel` }, 'Ask the engineer');
  const content = element('div');
  const panel = element('section', { id: `${id}-panel`, className: 'panel mentor-panel', hidden: true, 'aria-labelledby': `${id}-title` });
  const close = element('button', { type: 'button', className: 'secondary mentor-close' }, 'Close');
  panel.append(close, content);
  root.classList.add('mentor');
  root.replaceChildren(ask, panel);
  let lessons = [];
  let index = 0;

  function draw(focusHeading) {
    const l = lessons[index];
    ask.hidden = !l;
    if (!l) { setOpen(false); content.replaceChildren(); return; }
    const view = lessonView(l, { record, position: index + 1, total: lessons.length, siteRoot, id, onLeave: outcome => leaveLesson(l, outcome) });
    content.replaceChildren(view.body);
    if (focusHeading) view.heading.focus();
  }
  function setOpen(open) {
    panel.hidden = !open;
    ask.setAttribute('aria-expanded', String(open));
  }
  function dismiss() { setOpen(false); ask.focus(); }
  function leaveLesson(l, outcome) {
    const last = index === lessons.length - 1;
    index = last ? 0 : index + 1;
    draw(!last);
    if (last) dismiss();
    onOutcome({ lesson: l.id, checkpoint: l.checkpoint, outcome, last });
  }
  ask.addEventListener('click', () => { setOpen(panel.hidden); if (!panel.hidden) draw(true); });
  close.addEventListener('click', dismiss);
  panel.addEventListener('keydown', event => { if (event.key === 'Escape') { event.stopPropagation(); dismiss(); } });

  const mentor = Object.freeze({
    get open() { return !panel.hidden; },
    get lesson() { return lessons[index]?.id ?? null; },
    show(nextCheckpoint, nextStop = null) { lessons = lessonsAt(nextCheckpoint, nextStop); index = 0; draw(false); },
    close: () => setOpen(false),
  });
  mentor.show(checkpoint, stop);
  return mentor;
}
