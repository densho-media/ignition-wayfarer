import assert from 'node:assert/strict';
import { test } from 'node:test';
import { pathToFileURL } from 'node:url';

const T = await import(pathToFileURL(process.env.TRAINEE_STATE_MODULE));
const ids = T.CHECKPOINTS.map(c => c.id);

function memoryStorage(text = null) {
  const kept = new Map(text === null ? [] : [[T.STORE_KEY, text]]);
  return { kept, getItem: k => kept.get(k) ?? null, setItem: (k, v) => kept.set(k, String(v)), removeItem: k => kept.delete(k) };
}
const visitBy = storage => T.openTrainee(() => storage);
const read = record => T.readState(JSON.stringify(record));

test('the first shift runs from Luna to flight and stops there', () => {
  const t = visitBy(memoryStorage());
  t.followRoute();
  assert.deepEqual(T.SHIFT, ['luna', 'lift', 'harbor', 'yard', 'inspection', 'flight']);
  for (const id of T.SHIFT) { assert.equal(t.state.at, id); t.complete(); }
  assert.equal(t.state.at, 'flight');
  assert.deepEqual(t.state.outcomes, Object.fromEntries(T.SHIFT.map(id => [id, 'done'])));
});

test('every part can be skipped, and a trip beside the shift leads back to the first part left', () => {
  const t = visitBy(memoryStorage());
  t.followRoute(); t.skip();
  t.visit('habitats'); t.skip();
  assert.deepEqual([t.state.at, t.state.outcomes], ['lift', { luna: 'skipped', habitats: 'skipped' }]);
  while (t.state.at !== 'flight') t.skip();
  t.complete(); t.visit('experiments'); t.complete();
  assert.deepEqual([t.state.at, t.state.outcomes.flight], ['flight', 'done']);
});

test('the scan seen at the Yard is kept for the spacewalk, and only a real one', () => {
  const storage = memoryStorage(), t = visitBy(storage);
  t.followRoute(); t.witness(25, 'repair');
  assert.deepEqual(visitBy(storage).state.yard, { fixture: 25, scan: 'repair' });
  assert.equal(visitBy(storage).problem, null);
  assert.deepEqual(t.witness('25', 'pass').yard, { fixture: 25, scan: 'repair' });
  assert.equal(t.witness(25, 'hold').yard.scan, 'repair');
  assert.equal(read({ ...T.newState(), yard: { fixture: 25, scan: 'lost' } }).state.yard, undefined);
});

test('every checkpoint opens directly on a first visit, without the route', () => {
  for (const id of ids) {
    const t = visitBy(memoryStorage());
    t.exploreFreely(id);
    assert.equal(t.state.mode, 'free');
    assert.equal(t.state.at, id);
    assert.deepEqual(t.state.outcomes, {});
    assert.ok(T.destination(t.state).href);
  }
});

test('free exploration keeps the place on the route', () => {
  const t = visitBy(memoryStorage());
  t.followRoute(); t.complete();
  t.exploreFreely('flight'); t.complete();
  assert.equal(t.state.at, 'flight');
  t.exploreFreely('habitats');
  t.followRoute();
  assert.equal(t.state.at, 'lift');
  assert.equal(t.state.outcomes.flight, 'done');
});

test('skip moves on, stays distinct from done and can be made good', () => {
  const t = visitBy(memoryStorage());
  t.followRoute(); t.skip();
  assert.deepEqual([t.state.at, t.state.outcomes.luna, T.nextUnvisited(t.state)], ['lift', 'skipped', 'lift']);
  t.back(); t.complete();
  assert.equal(t.state.outcomes.luna, 'done');
  t.back(); t.skip();
  assert.equal(t.state.outcomes.luna, 'done');
});

test('back retraces the visit, also after a jump, and rests at the beginning', () => {
  const t = visitBy(memoryStorage());
  t.followRoute(); t.visit('experiments'); t.visit('yard');
  assert.equal(t.back().at, 'experiments');
  assert.equal(t.back().at, 'luna');
  assert.equal(t.back().at, 'luna');
  assert.equal(t.state.route, 'luna');
});

test('the trail stays bounded', () => {
  const t = visitBy(memoryStorage());
  for (let i = 0; i < 100; i++) t.visit(ids[i % ids.length]);
  assert.ok(t.state.trail.length <= 16);
  assert.ok(JSON.stringify(t.state).length < 1024);
});

test('a reload resumes the same checkpoint and stop', () => {
  const storage = memoryStorage();
  const before = visitBy(storage);
  before.followRoute(); before.visit('yard'); before.reachStop('qa');
  assert.equal(before.saved, true);
  const after = visitBy(storage);
  assert.deepEqual(after.state, before.state);
  assert.deepEqual([after.problem, after.saved], [null, true]);
  assert.equal(T.destination(after.state).href, 'engineering/build/#visit-qa');
});

test('reset forgets everything, also after a reload', () => {
  const storage = memoryStorage();
  const t = visitBy(storage);
  t.followRoute(); t.complete();
  assert.equal(t.reset(), true);
  assert.deepEqual(t.state, T.newState());
  assert.deepEqual(visitBy(storage).state, T.newState());
});

test('unknown checkpoints and foreign stops change nothing', () => {
  const t = visitBy(memoryStorage());
  t.followRoute();
  const before = t.state;
  for (const id of ['mars', '__proto__', 'constructor', undefined, 3]) assert.deepEqual(t.visit(id), before);
  assert.deepEqual(t.reachStop('qa'), before);
});

test('an unreadable record starts afresh and the next step replaces it', () => {
  for (const text of ['', '{', 'null', '[]', '7', '"luna"', '{}', '{"schema":"1"}', '{"schema":0}']) {
    const storage = memoryStorage(text);
    const t = visitBy(storage);
    assert.deepEqual([t.state, t.problem], [T.newState(), 'unreadable'], text);
    t.followRoute();
    assert.equal(visitBy(storage).state.at, 'luna');
  }
});

test('a damaged record keeps what is recognised', () => {
  const { state, problem } = read({ schema: 1, mode: 'apprentice', at: 'yard', route: 'nowhere', outcomes: { luna: 'done', lift: 'eaten', mars: 'done' },
    stops: { yard: 'qa', harbor: 'qa' }, trail: ['luna', 4, 'mars', 'lift'], extra: true });
  assert.equal(problem, 'repaired');
  assert.deepEqual(state, { schema: 1, mode: 'apprentice', at: 'yard', route: null, outcomes: { luna: 'done' }, stops: { yard: 'qa' }, trail: ['luna', 'lift'] });
  assert.deepEqual(read({ schema: 1, mode: 'apprentice', at: 'nowhere', outcomes: 5, stops: null, trail: 'x' }).state, T.newState());
});

test('a later version\'s record is not overwritten, only reset by the visitor', () => {
  const later = JSON.stringify({ schema: T.SCHEMA + 1, at: 'yard' });
  const storage = memoryStorage(later);
  const t = visitBy(storage);
  t.followRoute(); t.complete();
  assert.deepEqual([t.state.at, t.saved, t.problem], ['lift', false, 'newer']);
  assert.equal(storage.getItem(T.STORE_KEY), later);
  assert.equal(t.reset(), true);
  t.followRoute();
  assert.equal(t.saved, true);
});

test('blocked, missing and full stores leave a working visit in memory', () => {
  const blocked = () => { throw new DOMException('denied', 'SecurityError'); };
  const full = { ...memoryStorage(), setItem() { throw new DOMException('full', 'QuotaExceededError'); } };
  for (const open of [blocked, () => undefined, () => null, () => full]) {
    const t = T.openTrainee(open);
    t.followRoute(); t.complete();
    assert.deepEqual([t.state.at, t.saved], ['lift', false]);
  }
  assert.equal(T.openTrainee(blocked).problem, 'storage');
  assert.equal(T.openTrainee(blocked).reset(), false);
});

test('a store that recovers saves the whole visit again', () => {
  const storage = memoryStorage();
  const setItem = storage.setItem;
  const t = visitBy(storage);
  storage.setItem = () => { throw new Error('full'); };
  t.followRoute(); t.complete();
  storage.setItem = setItem;
  t.complete();
  assert.equal(t.saved, true);
  assert.deepEqual(visitBy(storage).state, t.state);
});

test('the ship session and other keys are never touched', () => {
  const storage = memoryStorage();
  storage.setItem('wayfarerSession', 'the flight');
  const t = visitBy(storage);
  t.followRoute(); t.reset();
  assert.deepEqual([...storage.kept], [['wayfarerSession', 'the flight']]);
});

test('actions leave the state they were given unchanged', () => {
  const frozen = o => { Object.values(o).forEach(v => v && typeof v === 'object' && frozen(v)); return Object.freeze(o); };
  const state = frozen({ ...T.newState(), mode: 'apprentice', at: 'yard', route: 'yard', trail: ['luna'] });
  const args = { visit: ['flight'], exploreFreely: ['flight'], reachStop: ['qa'] };
  for (const [name, act] of Object.entries(T.actions)) assert.doesNotThrow(() => act(state, ...(args[name] ?? [])), name);
});

const { arriveAtStage, INSPECTION_LABELS, experimentAfter, habitatPlacesSeen, inspectionStepsDone, placeAboard, shipSession, stageToResume, takeOverSession } = await import(new URL('./trainee-route.mjs', pathToFileURL(process.env.TRAINEE_STATE_MODULE)));
const trainee = () => { const t = visitBy(memoryStorage()); t.followRoute(); return t; };
const sessionWith = (...steps) => ({ inspection: { steps: Object.fromEntries(steps.map(s => [s, 1])) } });
const memoryStorageOf = (key, text) => ({ getItem: k => (k === key ? text : null) });

test('riding from the Moon to the airlock leaves the lunar parts done and the inspection next', () => {
  const t = trainee();
  for (const stage of ['surface', 'lift', 'freight', 'harbor', 'yard', 'qa', 'install', 'service']) arriveAtStage(t, stage);
  assert.equal(t.state.at, 'inspection');
  assert.deepEqual(t.state.outcomes, { luna: 'done', lift: 'done', harbor: 'done', yard: 'done' });
  assert.equal(stageToResume(t), null);
});

test('a visit picks up at the stage the trainee left, and jumping ahead marks nothing done', () => {
  const t = trainee();
  arriveAtStage(t, 'qa');
  assert.equal(stageToResume(t), 'qa');
  assert.deepEqual(t.state.outcomes, {});
});

test('looking back at Luna later does not move the route, and a visitor who has not joined stores nothing', () => {
  const t = trainee();
  t.visit('experiments');
  arriveAtStage(t, 'surface');
  assert.equal(t.state.at, 'experiments');
  const storage = memoryStorage(), visitor = visitBy(storage);
  arriveAtStage(visitor, 'yard');
  assert.equal(storage.kept.size, 0);
  assert.equal(stageToResume(visitor), null);
});

test('an inspection saved before the handrail step keeps its place and its end', () => {
  const steps = Object.keys(INSPECTION_LABELS), before = steps.filter(step => step !== 'handrail');
  assert.deepEqual(inspectionStepsDone(sessionWith('select', 'suit', 'exit', 'handoff')), ['select', 'suit', 'exit', 'handrail', 'handoff']);
  assert.deepEqual(inspectionStepsDone(sessionWith(...before)), steps);
});

test('the inspection of the ship session moves the route on, and a finished one completes it', () => {
  const t = trainee();
  t.visit('inspection');
  takeOverSession(t, sessionWith('select', 'suit', 'exit'));
  assert.equal(t.state.at, 'inspection');
  assert.equal(t.state.stops.inspection, 'exit');
  takeOverSession(t, sessionWith(...Object.keys(INSPECTION_LABELS)));
  assert.equal(t.state.at, 'flight');
  assert.equal(t.state.outcomes.inspection, 'done');
});

test('an unreadable or missing ship session reads as an empty one', () => {
  for (const open of [() => { throw new Error('refused'); }, () => memoryStorageOf('wayfarerSession', '{broken'), () => memoryStorageOf('wayfarerSession', '7'), () => memoryStorage()]) {
    const session = shipSession(open);
    assert.deepEqual([inspectionStepsDone(session), habitatPlacesSeen(session), placeAboard(session)], [[], [], null]);
  }
});

test('while a short assignment runs, the pages read the visit set aside for it', () => {
  const own = { flight_kind: 'voyage', flight: { texts: { phase: 'CLEAR' } } };
  const stored = JSON.stringify({ ...sessionWith('select', 'suit'), assignments: { under_way: 'fixture', free: own } });
  assert.deepEqual(shipSession(() => memoryStorageOf('wayfarerSession', stored)), own);
});

test('the habitat tour and the ship leaving the Yard move the route on; a moored ship and the training flight do not', () => {
  const t = trainee(), places = T.CHECKPOINTS.find(c => c.id === 'habitats').stops;
  const seen = stops => ({ habitat: { tour: { done: Object.fromEntries(stops.map(s => [s, 1])) } } });
  t.visit('habitats');
  takeOverSession(t, seen(places.slice(1)));
  assert.equal(t.state.at, 'habitats');
  takeOverSession(t, seen(places));
  assert.deepEqual([t.state.at, t.state.outcomes.habitats], ['luna', 'done']);
  t.visit('flight');
  const flight = (flight_kind, phase) => ({ flight_kind, flight: { texts: { phase } } });
  takeOverSession(t, flight('voyage', 'MOORED'));
  takeOverSession(t, { flight_kind: 'training', flight: { mode: 'COAST' } });
  assert.equal(t.state.outcomes.flight, undefined);
  takeOverSession(t, flight('voyage', 'TOW'));
  assert.equal(t.state.outcomes.flight, undefined);
  takeOverSession(t, flight('voyage', 'CLEAR'));
  assert.equal(t.state.outcomes.flight, 'done');
  const straight = trainee();
  straight.visit('inspection');
  takeOverSession(straight, flight('voyage', 'BURN'));
  assert.deepEqual([straight.state.at, straight.state.outcomes], ['flight', { inspection: 'skipped', flight: 'done' }]);
});

test('the place left aboard is found again, and the ship session does nothing for a visitor who has not joined', () => {
  assert.deepEqual(placeAboard({ perspective: 'interior', walk: { on: 'RING_B' }, on_shift: false }), { href: 'interior/', start: '', where: 'in living ring B' });
  assert.equal(placeAboard({ perspective: 'interior', on_shift: true }).start, '#interior-shift');
  assert.deepEqual([placeAboard({ perspective: 'helm' }).href, placeAboard({ perspective: 'helm' }).start], ['helm/', '']);
  assert.equal(placeAboard({ perspective: 'constructor' }), null);
  const storage = memoryStorage();
  takeOverSession(visitBy(storage), sessionWith(...Object.keys(INSPECTION_LABELS)));
  assert.equal(storage.kept.size, 0);
});

test('the suggested experiments follow one another and the last one ends the trip', () => {
  const { stops, suggests } = T.CHECKPOINTS.find(c => c.id === 'experiments');
  assert.ok(suggests.every(slug => stops.includes(slug)));
  assert.deepEqual([...suggests.map(experimentAfter), experimentAfter('burn')], [...suggests.slice(1), null, suggests[0]]);
  const t = trainee();
  t.visit('experiments');
  assert.equal(T.destination(t.state).href, `engineering/${suggests[0]}/`);
});
