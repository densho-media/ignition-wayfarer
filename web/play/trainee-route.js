// The bridge between the visitor's optional route (trainee-state.js) and the pages it runs through: the visit to Luna Yard on the Build
// page and the start pages of the walk and the spacewalk. It shows where the trainee is, what comes next and how to skip or leave, and
// brings the systems engineer (mentor.js) when a page needs them. A visitor who never joins sees one question and nothing is stored.
import { CHECKPOINTS, destination, openTrainee } from './trainee-state.js';

const SHIP_SESSION_KEY = 'wayfarerSession';                  // godot/scripts/session.gd keeps the inspection there, for this browser tab
const FIRST_ABOARD = 'inspection';
const NAMES = { luna: 'On the Moon', lift: 'Up Luna Lift', harbor: 'Through Luna Harbor', yard: 'At Luna Yard', inspection: 'Your first inspection',
  habitats: 'The habitats', experiments: 'The experiments', flight: 'Flying the ship' };
export const INSPECTION_LABELS = { select: 'select the inspection at the work station', suit: 'suit up at the EVA airlock', exit: 'go outside',
  handrail: 'reach the handrail anchor', handoff: 'hand control to the drone', observe: 'observe the component with the drone',
  return: 'take control back', recover: 'recover the drone onto the suit', reenter: 're-enter at the airlock' };
const INSPECTION_STEPS = Object.keys(INSPECTION_LABELS);
const LAUNCHER_WORDS = { habitats: 'Walk both rings and see where the crew lives and works. The habitat tour below shows the way.',
  flight: 'Take the helm on the training flight to Mars.' };

const order = id => CHECKPOINTS.findIndex(c => c.id === id);
const isLunar = id => order(id) >= 0 && order(id) < order(FIRST_ABOARD);
const isTrainee = trainee => trainee.state.mode === 'apprentice';

// ---- where the trainee is ---------------------------------------------------------------------------------------------------------------
export function arriveAtStage(trainee, stage) {
  if (!isTrainee(trainee) || order(trainee.state.at) > order(FIRST_ABOARD)) return;
  const here = CHECKPOINTS.find(c => isLunar(c.id) && c.stops.includes(stage))?.id ?? FIRST_ABOARD;
  if (order(here) === order(trainee.state.at) + 1) trainee.complete();
  else if (here !== trainee.state.at) trainee.visit(here);
  if (trainee.state.stops[here] !== stage) trainee.reachStop(stage);
}

export function stageToResume(trainee) {
  const { at, stops } = trainee.state;
  return isTrainee(trainee) && isLunar(at) ? stops[at] ?? CHECKPOINTS[order(at)].stops[0] : null;
}

export function inspectionStepsDone(openStorage = () => globalThis.sessionStorage) {
  let steps = null;
  try { steps = JSON.parse(openStorage().getItem(SHIP_SESSION_KEY))?.inspection?.steps; } catch { steps = null; }
  const lastDone = INSPECTION_STEPS.findLastIndex(step => Object.hasOwn(steps ?? {}, step));
  return INSPECTION_STEPS.slice(0, lastDone + 1);
}

export function takeOverInspection(trainee, stepsDone) {
  if (!isTrainee(trainee) || trainee.state.at !== FIRST_ABOARD || !stepsDone.length) return;
  if (stepsDone.length === INSPECTION_STEPS.length) trainee.complete();
  else if (trainee.state.stops[FIRST_ABOARD] !== stepsDone.at(-1)) trainee.reachStop(stepsDone.at(-1));
}

// ---- the panel --------------------------------------------------------------------------------------------------------------------------
const button = (act, label, look = 'secondary route-quiet') => `<button type="button" class="${look}" data-route="${act}">${label}</button>`;
const link = (href, label, look = 'button secondary') => `<a class="${look}" href="${href}">${label}</a>`;
const place = id => `<p class="route-at" tabindex="-1"><b>Trainee route, part ${order(id) + 1} of ${CHECKPOINTS.length}:</b> ${NAMES[id]}</p>`;
const actions = (...all) => `<div class="route-act">${all.join('')}</div>`;
const unsaved = trainee => trainee.saved ? '' : '<p class="note">This browser does not store your place, so it lasts until you leave this page.</p>';

function loadStyle() {
  const href = new URL('./mentor.css', import.meta.url).href;
  if (!document.head.querySelector(`link[href="${href}"]`)) document.head.append(Object.assign(document.createElement('link'), { rel: 'stylesheet', href }));
}

async function bringEngineer(root, options) {
  try {
    const { openMentor } = await import('./mentor.js');
    return await openMentor(root, options);
  } catch (error) {
    console.info('the engineer’s lessons did not load:', error);
    return null;
  }
}

function panel(root, draw, choices, signal) {
  loadStyle();
  root.classList.add('route');
  const refresh = () => { const html = draw(); root.hidden = !html; if (root.innerHTML !== html) root.innerHTML = html; };
  root.addEventListener('click', event => {
    const chosen = event.target.closest('[data-route]')?.dataset.route;
    if (!chosen) return;
    choices[chosen]();
    refresh();
    root.querySelector('.route-at')?.focus({ preventScroll: true });
  }, { signal });
  return refresh;
}

// ---- on the visit to Luna Yard ----------------------------------------------------------------------------------------------------------
export function createVisitRoute({ root, engineerRoot, siteRoot, goToStage, pause, trainee = openTrainee() }) {
  const visit = new AbortController();
  const desk = engineerRoot.appendChild(document.createElement('div'));
  let stage = null, engineer = null;
  const shownPlace = () => CHECKPOINTS.find(c => isLunar(c.id) && c.stops.includes(stage))?.id ?? FIRST_ABOARD;

  function draw() {
    const { mode, at } = trainee.state;
    if (mode === 'undecided') return `<p class="route-at" tabindex="-1"><b>Welcome to the Moon.</b> Come along as a trainee? This browser then keeps your place on the way to the ship
      and beyond. Everything stays open either way.</p>${actions(button('join', 'Join as a trainee', 'secondary'), button('leave', 'Just look around'))}`;
    if (mode === 'free') return `<p class="route-at" tabindex="-1">You are looking around freely.</p>${actions(button('join', 'Join as a trainee'))}`;
    if (isLunar(at)) return place(at) + unsaved(trainee) + actions(button('skip', 'Skip this part'), button('leave', 'Leave the route'));
    if (at === FIRST_ABOARD) return `${place(at)}<p>You have come all the way from the Moon. Go aboard and check a part yourself.</p>${unsaved(trainee)}${
      actions(button('leave', 'Leave the route'))}`;
    return place(at) + unsaved(trainee) + actions(link(siteRoot + destination(trainee.state).href, 'Go there'), button('leave', 'Leave the route'));
  }
  const refresh = panel(root, draw, {
    join() { trainee.followRoute(); arriveAtStage(trainee, stage); },
    leave: () => trainee.exploreFreely(),
    skip() {
      trainee.skip();
      if (isLunar(trainee.state.at)) goToStage(CHECKPOINTS[order(trainee.state.at)].stops[0]);
      else location.assign(siteRoot + destination(trainee.state).href);
    },
  }, visit.signal);
  desk.addEventListener('click', () => { if (engineer?.open) pause(); });

  return {
    resumeAt: stageToResume(trainee),
    arrive(next) {
      const before = stage && shownPlace();
      stage = next;
      arriveAtStage(trainee, stage);
      refresh();
      if (shownPlace() !== before) engineer?.show(shownPlace(), stage);
    },
    async callEngineer() {
      engineer = await bringEngineer(desk, { siteRoot, checkpoint: shownPlace(), stop: stage });
      engineer?.show(shownPlace(), stage);
    },
    close() {
      visit.abort();
      desk.remove();
    },
  };
}

// ---- on a start page --------------------------------------------------------------------------------------------------------------------
function inspectionWords(stepsDone, remembered) {
  if (stepsDone.length) return `Your inspection is open: ${stepsDone.length} of ${INSPECTION_STEPS.length} steps are done. Next: ${INSPECTION_LABELS[INSPECTION_STEPS[stepsDone.length]]}.`;
  const again = remembered ? ` Last time you got as far as “${INSPECTION_LABELS[remembered]}”. That was in another browser tab, so the shift starts from the ring again.` : '';
  return `At the Yard you saw every part checked before it flies. Now check one in service: join the crew shift, suit up and send your drone to a fixture behind the Bow Shield.${again}`;
}
const inspectionList = stepsDone => `<details><summary>The inspection, step by step</summary><ol>${INSPECTION_STEPS.map(step =>
  `<li>${INSPECTION_LABELS[step]}${stepsDone.includes(step) ? ' <b>✓ done</b>' : ''}</li>`).join('')}</ol></details>`;

function putForward(startHash) {
  const main = document.getElementById('start');
  const forward = startHash ? document.querySelector(`[data-start-hash="${startHash}"]`) : main;
  for (const start of [main, ...document.querySelectorAll('[data-start-hash]')]) {
    start.classList.toggle('secondary', start !== forward);
    start.style.order = start === forward && forward !== main ? -1 : '';
    start.style.gridColumn = start === forward ? '1 / -1' : '';
  }
}

export function showRouteOnStartPage({ root, engineerRoot, page, siteRoot = '../', trainee = openTrainee() }) {
  if (!isTrainee(trainee)) return;
  let stepsDone = [], engineer = null;

  function draw() {
    const { at, stops } = trainee.state, there = destination(trainee.state), isHere = there.href === page;
    putForward(isTrainee(trainee) && isHere ? there.start : '');
    engineerRoot.hidden = !isTrainee(trainee) || !isHere;
    if (!isTrainee(trainee)) return `<p class="route-at" tabindex="-1">You left the route. It keeps your place.</p>${actions(button('join', 'Take it up again'))}`;
    const words = at === FIRST_ABOARD ? inspectionWords(stepsDone, stops[at]) : isHere ? LAUNCHER_WORDS[at] : '';
    return `${place(at)}<p>${words}</p>${at === FIRST_ABOARD ? inspectionList(stepsDone) : ''}${unsaved(trainee)}${actions(
      isHere ? '' : link(siteRoot + there.href, 'Go there'), order(at) < CHECKPOINTS.length - 1 ? button('skip', 'Skip this part') : '',
      at === FIRST_ABOARD ? link(siteRoot + destination(trainee.state, 'yard').href, 'Back to Luna Yard', 'route-quiet') : '', button('leave', 'Leave the route'))}`;
  }
  const showEngineer = () => engineer?.show(trainee.state.at, stepsDone.at(-1) ?? null);
  const refresh = panel(root, draw, {
    join: () => trainee.followRoute(),
    leave: () => trainee.exploreFreely(),
    skip() { trainee.skip(); showEngineer(); },
  });
  function lookAgain() {
    stepsDone = inspectionStepsDone();
    takeOverInspection(trainee, stepsDone);
    refresh();
    showEngineer();
  }
  addEventListener('pageshow', event => { if (event.persisted) lookAgain(); });
  lookAgain();
  bringEngineer(engineerRoot, { siteRoot, checkpoint: trainee.state.at }).then(arrived => { engineer = arrived; showEngineer(); });
}
