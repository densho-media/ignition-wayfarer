// The visitor's optional apprenticeship: which part of the journey they are at, kept in this browser. It is separate from the ship
// session (wayfarerSession, godot/scripts/session.gd), which owns the clock, the flight and the inspection record; nothing here
// writes to that. No checkpoint is ever locked: the route only suggests what comes next.

export const SCHEMA = 1;
export const STORE_KEY = 'wayfarer-trainee';
export const FIXTURE_ID = 'Brow_Panel_Fixtures_02';
const TRAIL_LIMIT = 16;

const freeze = o => { Object.values(o).forEach(v => v && typeof v === 'object' && freeze(v)); return Object.freeze(o); };
const buildStage = stop => ({ href: `engineering/build/#visit-${stop}`, start: null });
const launcher = (href, start) => () => ({ href, start });

// Stops reuse the IDs of what they point at: the build page's trace stages (its visit to Luna Yard opens at them), the inspection's steps, the habitat tour's checkpoints
// and the simulations' addresses. The first shift runs from Luna to flight; an `aside` is a trip beside it that leads back. `start` is the launcher button to press ('' is a launcher's main Start). `suggests` are the few stops the route proposes.
export const CHECKPOINTS = freeze([
  { id: 'luna', stops: ['surface'], open: buildStage },
  { id: 'lift', stops: ['lift'], open: buildStage },
  { id: 'harbor', stops: ['freight', 'harbor'], open: buildStage },
  { id: 'yard', stops: ['yard', 'qa', 'install'], open: buildStage },
  { id: 'inspection', stops: ['select', 'suit', 'exit', 'handrail', 'handoff', 'observe', 'return', 'recover', 'reenter'],
    open: launcher('interior/', '#interior-shift') },
  { id: 'flight', stops: [], open: launcher('exterior/', '#helm') },
  { id: 'habitats', aside: true, stops: ['SECTOR_A1', 'SECTOR_A2', 'SECTOR_A3', 'LAP_A', 'TUBE_A', 'TRUNK', 'DECK_B', 'SECTOR_B1', 'SECTOR_B2',
    'SECTOR_B3', 'LAP_B', 'BACK_A'], open: launcher('interior/', '') },
  { id: 'experiments', aside: true, stops: ['fusion-ignition', 'fiji-drive', 'fusion', 'ignition', 'first-ignition', 'human-g', 'burn',
    'flight', 'fortress', 'dust', 'protection', 'leading-side', 'mission', 'compare', 'breakthrough-lab'],
    suggests: ['dust', 'fusion', 'fiji-drive'],
    open: stop => ({ href: `engineering/${stop}/`, start: null }) },
]);

const checkpoint = id => CHECKPOINTS.find(c => c.id === id) || null;
export const SHIFT = freeze(CHECKPOINTS.filter(c => !c.aside).map(c => c.id));
const SCANS = ['pass', 'repair'];
const hasStop = (id, stop) => !!checkpoint(id)?.stops.includes(stop);
const isRecord = v => !!v && typeof v === 'object' && !Array.isArray(v);
const following = (id, outcomes) => (checkpoint(id).aside ? SHIFT.find(part => !outcomes[part]) ?? SHIFT.at(-1) : SHIFT[SHIFT.indexOf(id) + 1]);
const isWitnessed = yard => isRecord(yard) && Number.isInteger(yard.fixture) && SCANS.includes(yard.scan);

export const newState = () => ({ schema: SCHEMA, mode: 'undecided', at: null, route: null, outcomes: {}, stops: {}, trail: [] });

function moveTo(state, id) {
  if (!checkpoint(id)) return state;
  const route = state.mode === 'apprentice' ? id : state.route;
  if (id === state.at) return { ...state, route };
  return { ...state, at: id, route, trail: state.at ? [...state.trail, state.at].slice(-TRAIL_LIMIT) : state.trail };
}

function leaveCheckpoint(state, outcome) {
  if (!state.at) return state;
  const outcomes = { ...state.outcomes, [state.at]: state.outcomes[state.at] === 'done' ? 'done' : outcome };
  return state.mode === 'apprentice' ? moveTo({ ...state, outcomes }, following(state.at, outcomes)) : { ...state, outcomes };
}

export const actions = freeze({
  followRoute: state => moveTo({ ...state, mode: 'apprentice' }, state.route ?? CHECKPOINTS[0].id),
  exploreFreely: (state, id = null) => moveTo({ ...state, mode: 'free' }, id),
  visit: moveTo,
  reachStop: (state, stop) => (hasStop(state.at, stop) ? { ...state, stops: { ...state.stops, [state.at]: stop } } : state),
  witness: (state, fixture, scan) => (isWitnessed({ fixture, scan }) ? { ...state, yard: { fixture, scan } } : state),
  complete: state => leaveCheckpoint(state, 'done'),
  skip: state => leaveCheckpoint(state, 'skipped'),
  back: state => (state.trail.length ? { ...moveTo(state, state.trail.at(-1)), trail: state.trail.slice(0, -1) } : state),
});

export const nextUnvisited = state => CHECKPOINTS.find(c => !state.outcomes[c.id])?.id ?? null;

export function destination(state, id = state.at) {
  const c = checkpoint(id);
  return c && c.open(state.stops[id] ?? c.suggests?.[0] ?? c.stops[0]);
}

const known = (record, accepts) => Object.fromEntries(CHECKPOINTS.map(c => [c.id, isRecord(record) && Object.hasOwn(record, c.id) ? record[c.id] : null])
  .filter(([id, value]) => accepts(id, value)));

// Reads a stored text. `problem`: null, 'unreadable' (starts afresh), 'repaired' (what could be recognised was kept) or 'newer'
// (written by a later version of the site, so it must not be overwritten).
export function readState(text) {
  if (text === null || text === undefined) return { state: newState(), problem: null };
  let raw = null;
  try { raw = JSON.parse(text); } catch { raw = null; }
  if (!isRecord(raw) || !Number.isInteger(raw.schema) || raw.schema < 1) return { state: newState(), problem: 'unreadable' };
  if (raw.schema > SCHEMA) return { state: newState(), problem: 'newer' };
  const at = checkpoint(raw.at)?.id ?? null;
  const state = {
    schema: SCHEMA,
    mode: raw.mode === 'free' || (raw.mode === 'apprentice' && at) ? raw.mode : 'undecided',
    at,
    route: checkpoint(raw.route)?.id ?? null,
    outcomes: known(raw.outcomes, (id, v) => v === 'done' || v === 'skipped'),
    stops: known(raw.stops, hasStop),
    trail: (Array.isArray(raw.trail) ? raw.trail : []).filter(checkpoint).slice(-TRAIL_LIMIT),
    ...(isWitnessed(raw.yard) && { yard: { fixture: raw.yard.fixture, scan: raw.yard.scan } }),
  };
  return { state, problem: sameContent(state, raw) ? null : 'repaired' };
}

function sameContent(a, b) {
  if (!a || !b || typeof a !== 'object' || typeof b !== 'object') return a === b;
  const keys = Object.keys(a);
  return Array.isArray(a) === Array.isArray(b) && keys.length === Object.keys(b).length && keys.every(k => Object.hasOwn(b, k) && sameContent(a[k], b[k]));
}

// The state with its store. A blocked, full or missing store never stops the visitor: the state carries on in memory and `saved`
// says whether it will survive a reload. A later version's record is left alone unless the visitor resets. `openStorage` is a
// function because merely naming localStorage can throw.
export function openTrainee(openStorage = () => globalThis.localStorage) {
  const attempt = use => { try { return { ok: true, value: use(openStorage()) }; } catch { return { ok: false, value: null }; } };
  const stored = attempt(storage => storage.getItem(STORE_KEY));
  let { state, problem } = readState(stored.value);
  if (!stored.ok) problem = 'storage';
  let saved = stored.ok && stored.value !== null && problem === null;
  let keepStored = problem === 'newer';

  const trainee = {
    get state() { return state; },
    get problem() { return problem; },
    get saved() { return saved; },
    reset() {
      state = newState();
      saved = false;
      const removed = attempt(storage => storage.removeItem(STORE_KEY)).ok;
      if (removed) { keepStored = false; problem = null; }
      return removed;
    },
  };
  for (const [name, act] of Object.entries(actions)) {
    trainee[name] = (...args) => {
      state = act(state, ...args);
      saved = !keepStored && attempt(storage => storage.setItem(STORE_KEY, JSON.stringify(state))).ok;
      return state;
    };
  }
  return Object.freeze(trainee);
}
