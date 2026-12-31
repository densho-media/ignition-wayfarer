// The bridge between the visitor's optional route (trainee-state.js) and the pages it runs through: the visit to Luna Yard on the Build
// page, the start pages of the walk and the spacewalk, and the simulations. It shows where the trainee is, what comes next and how to
// skip or leave, offers the habitats and the experiments as trips beside the shift, reads from the ship session what was done aboard, leads back to the place left there, and brings the systems engineer
// (mentor.js) when a page needs them. A visitor who never joins sees one question on the Moon, and nothing is stored.
import { CHECKPOINTS, SHIFT, destination, openTrainee } from './trainee-state.js';

const SHIP_SESSION_KEY = 'wayfarerSession';                  // godot/scripts/session.gd writes it for this browser tab; nothing here does
const FIRST_ABOARD = 'inspection';
const NAMES = { luna: 'On the Moon', lift: 'Up Luna Lift', harbor: 'Through Luna Harbor', yard: 'At Luna Yard', inspection: 'Aboard, and your first inspection',
  habitats: 'The habitats', experiments: 'The experiments', flight: 'Flying the ship' };
export const INSPECTION_LABELS = { select: 'select the inspection at the work station', suit: 'suit up at the EVA airlock', exit: 'go outside',
  handrail: 'reach the handrail anchor', handoff: 'hand control to the drone', observe: 'observe the component with the drone',
  return: 'take control back', recover: 'recover the drone onto the suit', reenter: 're-enter at the airlock' };
const INSPECTION_STEPS = Object.keys(INSPECTION_LABELS);
const EXPERIMENTS = {
  dust: ['Why is a tiny grain so dangerous?', 'What hits the Bow Shield, in front of the fixtures you can inspect'],
  fusion: ['Where does the heat go?', 'Where the energy goes when the engine burns'],
  'fiji-drive': ['What is inside one engine?', 'The four engines you fly with'],
};
const { suggests: SUGGESTED } = CHECKPOINTS.find(c => c.id === 'experiments');
const HABITAT_STOPS = CHECKPOINTS.find(c => c.id === 'habitats').stops;
const ABOARD = {
  interior: { href: 'interior/', start: '', where: 'inside the ship' },
  exterior: { href: 'exterior/', start: '', where: 'outside, beside the ship' },
  helm: { href: 'helm/', start: '', where: 'at the helm' },
};
const WHAT_NEXT = { 'interior/': ['exterior/', 'Go outside'], 'exterior/': ['helm/', 'Fly the ship'], 'helm/': ['engineering/fusion-ignition/', 'How does fusion push the ship?'] };
const WALK_PLACES = { RING_A: 'in living ring A', RING_B: 'in living ring B', RAIL: 'in the trunk', HELM: 'in the helm room' };

const order = id => CHECKPOINTS.findIndex(c => c.id === id);
const isLunar = id => order(id) >= 0 && order(id) < order(FIRST_ABOARD);
const isAside = id => !SHIFT.includes(id);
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

const record = value => (value && typeof value === 'object' ? value : {});

// A short assignment runs on a practice ship: the visitor's own visit is the one set aside meanwhile (godot/scripts/assignments.gd).
export function shipSession(openStorage = () => globalThis.sessionStorage) {
  try {
    const session = record(JSON.parse(openStorage().getItem(SHIP_SESSION_KEY)));
    return record(session.assignments).free ?? session;
  } catch { return {}; }
}

export function inspectionStepsDone(session) {
  const steps = record(record(session.inspection).steps);
  const lastDone = INSPECTION_STEPS.findLastIndex(step => Object.hasOwn(steps, step));
  return INSPECTION_STEPS.slice(0, lastDone + 1);
}

export function habitatPlacesSeen(session) {
  const seen = record(record(record(session.habitat).tour).done);
  return HABITAT_STOPS.filter(stop => Object.hasOwn(seen, stop));
}

export function hasLeftTheYard(session) {
  const phase = record(record(session.flight).texts).phase;
  return session.flight_kind === 'voyage' && !!phase && phase !== 'MOORED';
}

export function fliesFree(session) {
  return hasLeftTheYard(session) && session.flight.texts.phase !== 'TOW';
}

// Where the visitor left the ship in this tab: the start page, the button that goes on from there, and the place in words.
export function placeAboard(session) {
  const left = Object.hasOwn(ABOARD, session.perspective) ? ABOARD[session.perspective] : null;
  if (!left || session.perspective !== 'interior') return left;
  return { ...left, start: session.on_shift ? '#interior-shift' : '', where: WALK_PLACES[record(session.walk).on] ?? left.where };
}

export function takeOverInspection(trainee, stepsDone) {
  if (!isTrainee(trainee) || trainee.state.at !== FIRST_ABOARD || !stepsDone.length) return;
  if (stepsDone.length === INSPECTION_STEPS.length) trainee.complete();
  else if (trainee.state.stops[FIRST_ABOARD] !== stepsDone.at(-1)) trainee.reachStop(stepsDone.at(-1));
}

// What was done aboard moves the route on. The ship session stays the only record of it.
export function takeOverSession(trainee, session) {
  takeOverInspection(trainee, inspectionStepsDone(session));
  if (!isTrainee(trainee)) return;
  if (trainee.state.at === FIRST_ABOARD && hasLeftTheYard(session)) trainee.skip();
  if (trainee.state.at === 'habitats' && habitatPlacesSeen(session).length === HABITAT_STOPS.length) trainee.complete();
  if (trainee.state.at === 'flight' && fliesFree(session) && trainee.state.outcomes.flight !== 'done') trainee.complete();
}

export function experimentAfter(slug) {
  const i = SUGGESTED.indexOf(slug);
  return i < 0 ? SUGGESTED[0] : SUGGESTED[i + 1] ?? null;
}

// ---- the panel --------------------------------------------------------------------------------------------------------------------------
const button = (act, label, look = 'secondary route-quiet') => `<button type="button" class="${look}" data-route="${act}">${label}</button>`;
const link = (href, label, look = 'button secondary') => `<a class="${look}" href="${href}">${label}</a>`;
const whereItStands = id => (isAside(id) ? 'Beside your first shift:' : `First shift, part ${SHIFT.indexOf(id) + 1} of ${SHIFT.length}:`);
const place = id => `<p class="route-at" tabindex="-1"><b>${whereItStands(id)}</b> ${NAMES[id]}</p>`;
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
export function createVisitRoute({ root, engineerRoot, siteRoot, goToStage, pause, scanSeen = () => null, trainee = openTrainee() }) {
  const visit = new AbortController();
  const desk = engineerRoot.appendChild(document.createElement('div'));
  let stage = null, engineer = null;
  const shownPlace = () => CHECKPOINTS.find(c => isLunar(c.id) && c.stops.includes(stage))?.id ?? FIRST_ABOARD;

  function draw() {
    const { mode, at } = trainee.state;
    if (mode === 'undecided') return `<p class="route-at" tabindex="-1"><b>Welcome to the Moon. Your first shift can start here.</b> The systems engineer comes with you: up to the Yard, aboard, out to check a part, and
      off in the ship. About 25 minutes; every part can be skipped, and this browser keeps your place.</p>${actions(button('join', 'Join as a trainee', 'secondary'), button('leave', 'Just look around'))}`;
    if (mode === 'free') return `<p class="route-at" tabindex="-1">You are looking around freely.</p>${actions(button('join', 'Join as a trainee'))}`;
    if (isLunar(at)) return place(at) + unsaved(trainee) + actions(button('skip', 'Skip this part'), button('leave', 'Leave the route'));
    if (at === FIRST_ABOARD) return `${place(at)}<p>You have come all the way from the Moon. Go aboard and check a part yourself.</p>${unsaved(trainee)}${
      actions(button('leave', 'Leave the route'))}`;
    return place(at) + unsaved(trainee) + actions(link(siteRoot + destination(trainee.state).href, 'Go there'), button('leave', 'Leave the route'));
  }
  function rememberTheScan() {
    const seen = trainee.state.at === FIRST_ABOARD && isTrainee(trainee) && scanSeen();
    const { yard } = trainee.state;
    if (seen && (seen.fixture !== yard?.fixture || seen.scan !== yard?.scan)) trainee.witness(seen.fixture, seen.scan);
  }
  function join() { trainee.followRoute(); arriveAtStage(trainee, stage); rememberTheScan(); }
  const refresh = panel(root, draw, {
    join,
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
    join() { join(); refresh(); },
    arrive(next) {
      const before = stage && shownPlace();
      stage = next;
      arriveAtStage(trainee, stage);
      rememberTheScan();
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
function inspectionWords(stepsDone, remembered, yard) {
  if (stepsDone.length) return `Your inspection is open: ${stepsDone.length} of ${INSPECTION_STEPS.length} steps are done. Next: ${INSPECTION_LABELS[INSPECTION_STEPS[stepsDone.length]]}.`;
  const again = remembered ? ` Last time you got as far as “${INSPECTION_LABELS[remembered]}”. That was in another browser tab, so the shift starts from the ring again.` : '';
  const part = yard ? `fixture ${yard.fixture}, the one you saw ${yard.scan === 'repair' ? 'repaired and scanned again' : 'scanned'} at the Yard` : 'a fixture behind the Bow Shield';
  return `The systems engineer meets you on ring A. Feel the ring’s weight, climb out of it, then suit up and send your drone to ${part}.${again}`;
}
const inspectionList = stepsDone => `<details><summary>The inspection, step by step</summary><ol>${INSPECTION_STEPS.map(step =>
  `<li>${INSPECTION_LABELS[step]}${stepsDone.includes(step) ? ' <b>✓ done</b>' : ''}</li>`).join('')}</ol></details>`;

// The first button of a start page goes on where the visitor left the ship, or begins the next part of the first shift.
function putForward(startHash, isKept) {
  const main = document.getElementById('start'), inThisRoom = location.hash.includes('-room-');
  main.dataset.usualLabel ??= main.textContent;
  if (startHash && !inThisRoom) main.dataset.goOn = startHash; else delete main.dataset.goOn;
  main.textContent = isKept ? 'Continue' : startHash ? 'Start your shift' : main.dataset.usualLabel;
}

function suggestNext(page, siteRoot, isKept) {
  const row = document.getElementById('what-next');
  if (!row) return;
  const [href, label] = WHAT_NEXT[page];
  row.hidden = !isKept;
  row.innerHTML = isKept ? `<a href="${siteRoot}${href}">Next: ${label}</a>` : '';
}

// On the Experience page: the picture of the place the visitor left offers to go on from there.
export function showPlaceOnDoors(doors, session = shipSession()) {
  const left = placeAboard(session);
  if (!left) return;
  for (const door of doors) {
    if (!door.getAttribute('href').endsWith(left.href)) continue;
    door.textContent = 'Continue';
    if (left.start) door.dataset.door = left.start;
  }
}

function habitatWords(seen) {
  const start = 'Walk both rings and see where the crew lives and works.';
  return seen.length ? `You have seen ${seen.length} of ${HABITAT_STOPS.length} places in the rings. The tour goes on from there.` : `${start} The tour shows the way.`;
}
const flightWords = (flown, inspected, ship = inspected ? 'the ship you inspected' : 'the ship') => (flown
  ? `First shift complete: ${ship} flies free. It is yours now, set any course. Two trips beside the shift are open too.`
  : `Take ${ship} out of Luna Yard. You choose where it goes; tugs pull it clear.`);
const experimentList = siteRoot => `<ul class="route-try">${SUGGESTED.map(slug =>
  `<li>${link(`${siteRoot}engineering/${slug}/`, EXPERIMENTS[slug][0], '')}<span>${EXPERIMENTS[slug][1]}.</span></li>`).join('')}</ul>`;
const ASIDES = CHECKPOINTS.filter(c => c.aside).map(c => c.id);
const asides = () => `<details><summary>Beside the shift</summary>${actions(...ASIDES.map(id => button(id, NAMES[id])))}</details>`;
const placeKept = left => `<p class="route-at" tabindex="-1"><b>The ship keeps your place:</b> ${left.where}.</p>`;

export function showRouteOnStartPage({ root, engineerRoot, page, siteRoot = '../', trainee = openTrainee() }) {
  let session = {}, engineer = null, justLeft = false;

  // An inspection under way goes on where the astronaut is, not at the start of the shift.
  function next() {
    const there = destination(trainee.state), left = placeAboard(session);
    return trainee.state.at === FIRST_ABOARD && inspectionStepsDone(session).length && left?.href === 'exterior/' && !left.start ? left : there;
  }
  function drawFree() {
    const left = placeAboard(session);
    const isKept = left?.href === page;
    putForward(isKept ? left.start : '', isKept);
    suggestNext(page, siteRoot, isKept);
    engineerRoot.hidden = true;
    return left && !isKept ? placeKept(left) + actions(link(siteRoot + left.href, 'Back to it')) : '';
  }
  function draw() {
    if (trainee.state.mode === 'free' && justLeft) return `<p class="route-at" tabindex="-1">You left the route. It keeps your place.</p>${actions(button('join', 'Take it up again'))}`;
    if (!isTrainee(trainee)) return drawFree();
    const { at, stops, outcomes } = trainee.state, there = next(), isHere = there.href === page;
    const stepsDone = inspectionStepsDone(session);
    putForward(isHere ? there.start : '', isHere && placeAboard(session)?.href === page);
    engineerRoot.hidden = !isHere;
    const words = { inspection: inspectionWords(stepsDone, stops[at], trainee.state.yard), habitats: habitatWords(habitatPlacesSeen(session)),
      experiments: 'Three to try. Each one leads back to your shift.', flight: flightWords(outcomes.flight === 'done', outcomes[FIRST_ABOARD] === 'done') }[at] ?? '';
    const more = { inspection: inspectionList(stepsDone), experiments: experimentList(siteRoot), flight: outcomes.flight === 'done' ? actions(...ASIDES.map(id => button(id, NAMES[id]))) : '' }[at] ?? '';
    const beside = isAside(at) || outcomes.flight === 'done' ? '' : asides();
    return `${place(at)}<p>${words}</p>${more}${unsaved(trainee)}${actions(
      isHere || at === 'experiments' ? '' : link(siteRoot + there.href, 'Go there'), isAside(at) ? button('skip', 'Back to your shift') : at !== SHIFT.at(-1) ? button('skip', 'Skip this part') : '',
      at === FIRST_ABOARD ? link(siteRoot + destination(trainee.state, 'yard').href, 'Back to Luna Yard', 'route-quiet') : '', button('leave', 'Leave the route'))}${beside}`;
  }
  const showEngineer = () => engineer?.show(trainee.state.at, inspectionStepsDone(session).at(-1) ?? null);
  async function callEngineer() {
    if (!isTrainee(trainee)) return;
    engineer ??= await bringEngineer(engineerRoot, { siteRoot, checkpoint: trainee.state.at });
    showEngineer();
  }
  const refresh = panel(root, draw, {
    join() { justLeft = false; trainee.followRoute(); callEngineer(); },
    leave() { justLeft = true; trainee.exploreFreely(); },
    skip() { trainee.skip(); showEngineer(); },
    ...Object.fromEntries(ASIDES.map(id => [id, () => { trainee.visit(id); showEngineer(); }])),
  });
  function lookAgain() {
    session = shipSession();
    takeOverSession(trainee, session);
    refresh();
    showEngineer();
  }
  addEventListener('pageshow', event => { if (event.persisted) lookAgain(); });
  lookAgain();
  callEngineer();
}

// ---- on a simulation's page -------------------------------------------------------------------------------------------------------------
export function showRouteOnSimulation({ root, engineerRoot, placeLink, slug, siteRoot, trainee = openTrainee() }) {
  const atExperiments = () => isTrainee(trainee) && trainee.state.at === 'experiments';
  const left = placeAboard(shipSession());
  if (!atExperiments()) {
    if (left) Object.assign(placeLink, { hidden: false, href: siteRoot + left.href, title: `The ship keeps your place: ${left.where}` });
    else if (isTrainee(trainee)) {
      Object.assign(placeLink, { hidden: false, href: siteRoot + destination(trainee.state).href, title: `Your first shift goes on: ${NAMES[trainee.state.at]}` });
      placeLink.querySelector('span').textContent = 'Back to your shift';
    }
    return;
  }
  const backAboard = link(siteRoot + (left ?? ABOARD.interior).href, 'Back aboard', 'route-quiet');

  function draw() {
    engineerRoot.hidden = !atExperiments();
    if (!atExperiments()) return '';
    const next = experimentAfter(slug), step = SUGGESTED.indexOf(slug) + 1;
    return `<p class="route-at" tabindex="-1"><b>${whereItStands('experiments')}</b> ${
      step ? `experiment ${step} of ${SUGGESTED.length}. ${EXPERIMENTS[slug][1]}.` : NAMES.experiments}</p>${actions(
      next ? link(`${siteRoot}engineering/${next}/`, `Next: ${EXPERIMENTS[next][0]}`) : button('shift', 'Back to your shift', 'secondary'),
      backAboard, next ? button('shift', 'Back to your shift') : '', button('leave', 'Leave the route'))}`;
  }
  const goOn = move => { move(); location.assign(siteRoot + destination(trainee.state).href); };
  const refresh = panel(root, draw, {
    shift: () => goOn(experimentAfter(slug) ? trainee.skip : trainee.complete),
    leave: () => trainee.exploreFreely(),
  });
  if (trainee.state.stops.experiments !== slug) trainee.reachStop(slug);
  refresh();
  bringEngineer(engineerRoot, { siteRoot, checkpoint: 'experiments', stop: slug });
}
