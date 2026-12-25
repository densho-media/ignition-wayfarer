import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import { pathToFileURL } from 'node:url';

const folder = pathToFileURL(`${process.env.MENTOR_FOLDER}/`);
const L = await import(new URL('mentor-lessons.js', folder));
const T = await import(new URL('trainee-state.js', folder));
const record = JSON.parse(fs.readFileSync(new URL('mentor-facts.json', folder)));
const facts = L.factValues(record);

const settings = ({ min, max, step }) => Array.from({ length: Math.round((max - min) / step) + 1 }, (_, i) => Number((min + i * step).toFixed(6)));

test('every checkpoint has a lesson, and every lesson a real place', () => {
  for (const { id, stops } of T.CHECKPOINTS) {
    const here = L.lessonsAt(id);
    assert.ok(here.length, id);
    for (const l of here) assert.ok(stops.length ? stops.includes(l.stop) : l.stop === null, l.id);
  }
  assert.ok(L.LESSONS.every(l => T.CHECKPOINTS.some(c => c.id === l.checkpoint)));
});

test('the asked-for subjects are taught', () => {
  const topics = new Set(L.LESSONS.map(l => l.topic));
  for (const topic of ['drone inspection', 'rotation', 'heat', 'propulsion', 'navigation']) assert.ok(topics.has(topic), topic);
});

for (const l of L.LESSONS) {
  test(`${l.id}: the goal is open at the start, can be reached by hand and "Show me" reaches it`, () => {
    assert.equal(L.attempt(l, l.control.start, facts).reached, false);
    assert.equal(L.attempt(l, L.nearestSetting(l.control, l.answer(facts)), facts).reached, true);
    assert.ok(settings(l.control).includes(l.control.start));
  });
  test(`${l.id}: every setting gives a readable result`, () => {
    for (const x of settings(l.control)) {
      const text = `${L.attempt(l, x, facts).result} ${L.settingText(l.control, x)}`;
      assert.doesNotMatch(text, /NaN|undefined|Infinity|null|∞/, `${x}: ${text}`);
    }
    assert.doesNotMatch(l.learned(facts), /NaN|undefined|Infinity|null/);
  });
  test(`${l.id}: every fact exists and every claim carries a public mark`, () => {
    for (const key of l.facts) assert.ok(key in record.facts, key);
    assert.ok(l.claims.some(([mark]) => mark === 'phys'));
    for (const [mark] of l.claims) assert.ok(mark in record.marks, mark);
    assert.ok(l.part in record.parts);
  });
  test(`${l.id}: every number it calculates with is listed for the visitor`, () => {
    const read = new Set();
    const watched = new Proxy(facts, { get: (target, key) => { read.add(key); return target[key]; } });
    L.attempt(l, l.control.start, watched); l.answer(watched); l.learned(watched); L.goalText(l, watched); l.claims.forEach(c => L.claimText(c, watched));
    assert.deepEqual([...read].filter(key => !l.facts.includes(key)), []);
  });
}

test('the lesson about the current stop comes first', () => {
  assert.equal(L.lessonsAt('habitats', 'TUBE_A')[0].id, 'climbing-to-the-axis');
  assert.equal(L.lessonsAt('habitats', 'TUBE_A').length, L.lessonsAt('habitats').length);
  assert.deepEqual(L.lessonsAt('nowhere'), []);
});
