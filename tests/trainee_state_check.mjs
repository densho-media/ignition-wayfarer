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

test('the route runs from Luna to flight and stops there', () => {
  const t = visitBy(memoryStorage());
  t.followRoute();
  for (const id of ids) { assert.equal(t.state.at, id); t.complete(); }
  assert.equal(t.state.at, 'flight');
  assert.equal(T.nextUnvisited(t.state), null);
  assert.deepEqual(t.state.outcomes, Object.fromEntries(ids.map(id => [id, 'done'])));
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
  assert.equal(T.destination(after.state).href, 'engineering/build/#trace-qa');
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
