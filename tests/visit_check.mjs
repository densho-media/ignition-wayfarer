// Node's half of tests/test_visit.py: the kept visit over a closed browser, damage, a full store and two tabs, with stand-in storages.
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';

const page = {};
new Function('globalThis', readFileSync(new URL('../web/play/visit.js', import.meta.url), 'utf8'))(page);
const { openVisit } = page.wayfarerVisit;

function storage(room = Infinity) {
  const kept = new Map();
  return { kept, room,
    getItem: key => kept.get(key) ?? null,
    removeItem: key => void kept.delete(key),
    setItem(key, text) {
      const used = [...kept].reduce((sum, [k, t]) => sum + (k === key ? 0 : k.length + t.length), 0);
      if (used + key.length + text.length > this.room) throw new Error('QuotaExceededError');
      kept.set(key, text);
    } };
}
const refused = () => { throw new Error('SecurityError'); };
const record = (saved_at, more = {}) => JSON.stringify({ schema: 1, saved_at, perspective: 'interior', ...more });
const tabOf = (device, tab = storage()) => ({ tab, visit: openVisit({ device: typeof device === 'function' ? device : () => device, tab: () => tab }) });

test('the visit is there after the browser was closed, and leaves no second copy', () => {
  const device = storage(), { visit, tab } = tabOf(device);
  visit.play({});
  visit.keep(record(1));
  assert.equal(tabOf(device).visit.text(), record(1));
  assert.equal(tab.kept.size, 0);
});

test('a visit from before the device kept one goes on in its tab and then moves to the device', () => {
  const device = storage(), old = JSON.stringify({ schema: 1, perspective: 'helm' }), { visit, tab } = tabOf(device);
  tab.setItem('wayfarerSession', old);
  assert.equal(visit.read().visit.perspective, 'helm');
  visit.play({});
  visit.keep(record(5));
  assert.deepEqual([device.getItem('wayfarerSession'), tab.getItem('wayfarerSession')], [record(5), null]);
});

test('a damaged or foreign record is no visit, and says so', () => {
  for (const text of ['{broken', '7', 'null', JSON.stringify({ schema: 99 })]) {
    const device = storage();
    device.setItem('wayfarerSession', text);
    assert.deepEqual(tabOf(device).visit.read(), { visit: null, isDamaged: true }, text);
  }
  assert.deepEqual(tabOf(storage()).visit.read(), { visit: null, isDamaged: false });
});

test('a full or refused store keeps the visit in the tab, says it once, and the newer copy is read', () => {
  for (const device of [storage(200), refused]) {
    let told = 0;
    const { visit, tab } = tabOf(device);
    visit.play({ onNoRoom: () => told++ });
    if (device !== refused) visit.keep(record(1));
    const long = record(2, { log: 'x'.repeat(200) });
    visit.keep(long);
    visit.keep(long);
    assert.deepEqual([told, tab.getItem('wayfarerSession'), visit.text()], [1, long, long]);
    assert.match(visit.where(), /no room/);
  }
});

test('a game opened in a second tab takes the visit over, and the first one writes no more', () => {
  const device = storage(), first = tabOf(device).visit, second = tabOf(device).visit;
  let stopped = 0;
  first.play({ onElsewhere: () => stopped++ });
  first.keep(record(1));
  second.play({});
  first.heard({ key: 'wayfarerVisitHolder', newValue: device.getItem('wayfarerVisitHolder') });
  first.keep(record(2));
  assert.deepEqual([stopped, device.getItem('wayfarerSession')], [1, record(1)]);
  second.keep(record(3));
  assert.equal(device.getItem('wayfarerSession'), record(3));
});

test('without a word from the browser the first tab still sees that the visit was taken', () => {
  const device = storage(), first = tabOf(device).visit;
  let stopped = 0;
  first.play({ onElsewhere: () => stopped++ });
  tabOf(device).visit.startAnew();
  first.keep(record(2));
  assert.deepEqual([stopped, device.getItem('wayfarerSession')], [1, null]);
});

test('a page opened for a check never touches the kept visit', () => {
  const device = storage(), check = tabOf(device).visit;
  device.setItem('wayfarerSession', record(1));
  check.play({ onlyThisTab: true });
  assert.equal(check.text(), '');
  check.keep(record(9));
  assert.equal(check.text(), record(9));
  assert.deepEqual([...device.kept], [['wayfarerSession', record(1)]]);
});

test('a private window is named where the browser tells, and covered by the words where it does not', async () => {
  const look = async (getDirectory, device = storage()) => openVisit({ device: () => device, tab: () => storage(), storage: getDirectory && { getDirectory } }).look();
  assert.match(await look(async () => { throw new Error('private'); }), /This is a private window/);
  assert.doesNotMatch(await look(async () => ({})), /private/);
  assert.match(await look(null), /A private window forgets it/);
});
