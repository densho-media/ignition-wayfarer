// One Bow Shield fixture in service (#246): the piece a visitor followed through Luna Yard, found again on the finished ship by its number and
// place, with the history it left the Yard with, what it connects to and why it counts as the same piece. Loaded only when a link or a
// picked fixture asks for it. The number, places and connections come from the Build page's data, the history from the Yard's own pure
// inspection state; when either does not fit this model the panel says so and names nothing.
import * as THREE from 'three';
import { createCaptions } from './captions.js';
import { inspectionAt } from '../engineering/yard-inspection.js';
import { pieceNumbered, readInServiceLink, RELEASED, separateFixtures } from '../engineering/fixture-identity.js';

const DATA = '../engineering/build/sequence.json', YARD = '../engineering/build/#visit-airlock', SHIFT = '../interior/';
const FROM_AFT = [-0.86, 0.22, -0.46], AROUND_M = 9, CLOSE_M = 0.75;
const RING = { radius: 0.21, tube: 0.012 }, JOINT = { radius: 0.092, tube: 0.011 };
const OUTCOMES = { done: 'done', recorded: 'recorded', fail: 'failed: a crack', pass: 'passed' };
const LINE_COLOR = 0x74d7e8, REPAIR_COLOR = 0xe9b85a;

const element = (tag, text = '', props = {}) => Object.assign(document.createElement(tag), text && { textContent: text }, props);
const matching = pattern => new RegExp(`^${pattern.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*')}$`);

export function createFixture({ scene, records, labels, panel, holder, visit, showOnly, wake, changed }) {
  const body = panel.querySelector('.fixture-body'), heading = panel.querySelector('.fixture-name');
  const componentOf = r => labels[r.id]?.[0];
  let trace = null, asked = null, found = null, scenario = null, single = null, marks = null, captions = null;

  function find(component) {
    const set = records.filter(r => componentOf(r) === trace.component);
    if (component && component !== trace.component) return { problem: 'other' };
    const pieces = set.length ? separateFixtures(THREE, set.flatMap(r => r.meshes)) : { centres: [], boxes: [], geometry: null };
    pieces.geometry?.dispose();
    const number = asked ?? trace.fixtures?.followed ?? null, piece = pieceNumbered(number, pieces.centres, trace.fixtures);
    return piece ? { number, set, count: pieces.centres.length, apart_m: piece.apart_m, centre: pieces.centres[piece.index], box: pieces.boxes[piece.index] } : { problem: 'missing', number };
  }

  function ring({ radius, tube }, color, x) {
    const mesh = new THREE.Mesh(new THREE.TorusGeometry(radius, tube, 10, 48).rotateY(Math.PI / 2), new THREE.MeshBasicMaterial({ color, toneMapped: false, depthTest: color !== REPAIR_COLOR, transparent: color === REPAIR_COLOR }));
    mesh.position.set(x, found.centre.y, found.centre.z);
    mesh.raycast = () => {};
    mesh.renderOrder = 4;
    return mesh;
  }
  function clearMarks() {
    marks?.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); });
    marks?.removeFromParent();
    captions?.remove();
    marks = captions = null;
  }
  function mark() {
    clearMarks();
    marks = new THREE.Group();
    marks.name = 'FOLLOWED_FIXTURE';
    const { min, max } = found.box, flange = min.x + 0.025;
    marks.add(ring(RING, LINE_COLOR, flange));
    const items = [{ text: `Fixture ${found.number}`, at: new THREE.Vector3(min.x, max.y + 0.06, found.centre.z) }];
    if (scenario === 'repair') marks.add(ring(JOINT, REPAIR_COLOR, flange + JOINT.tube));
    scene.add(marks);
    captions = createCaptions(holder, items);
    captions.show(true);
  }

  const around = size => new THREE.Box3().setFromCenterAndSize(found.centre, new THREE.Vector3(size, size, size));
  const views = { find: () => visit(around(AROUND_M), FROM_AFT), close: () => visit(around(CLOSE_M), FROM_AFT) };
  async function single_out(name, ids) {
    single = single === name ? null : name;
    await showOnly(single && { name, ids: new Set(ids) });
    render();
  }

  const button = (text, run, pressed) => {
    const b = element('button', text, { type: 'button', onclick: run });
    if (pressed !== undefined) b.setAttribute('aria-pressed', String(pressed));
    return b;
  };
  const row = (...children) => { const div = element('div', '', { className: 'chips' }); div.append(...children); return div; };
  const fold = (title, ...children) => { const d = element('details'); d.append(element('summary', title), ...children); return d; };
  const link = (text, href, onclick) => element('a', text, { href, onclick });

  // Back to the very moment of the visit when it is one step back in this tab; otherwise the visit's last stop.
  function backToYard(e) {
    const from = document.referrer && new URL(document.referrer);
    if (!from || from.origin !== location.origin || !from.pathname.endsWith('/engineering/build/') || history.length < 2) return;
    e.preventDefault();
    history.back();
  }

  function history_fold() {
    const { records: steps } = inspectionAt(1, scenario);
    const list = element('ol');
    for (const s of steps) list.append(element('li', `${s.process}, ${s.tool.toLowerCase()}: ${OUTCOMES[s.outcome] ?? s.outcome}`));
    return fold('Its record from the Yard', list, element('p', `The whole set of ${found.count} travels and is scanned as one lot. ${scenario === 'repair'
      ? 'The crack was in this piece, where the post meets the flange; the amber ring marks that joint, seen through the flange. ' : ''}The Yard and its faults are a simulation.`, { className: 'note' }));
  }
  function connections_fold() {
    const items = (trace.connects ?? []).map(c => ({ ...c, ids: records.filter(r => c.parts.some(p => matching(p).test(componentOf(r) ?? ''))).map(r => r.id) })).filter(c => c.ids.length);
    const list = element('ul');
    for (const c of items) {
      const li = element('li');
      li.append(button(c.name, () => single_out(c.name, [...found.set.map(r => r.id), ...c.ids]).then(views.find), single === c.name), element('p', c.line));
      list.append(li);
    }
    return fold('What it connects to', list, element('p', 'The model gives it no power, fluid or data line.', { className: 'note' }));
  }
  function evidence_fold() {
    const p = element('p');
    p.append(element('code', trace.component), `, fixture ${found.number}. The Build page, the Yard and this view load the same ship file; the spacewalk's data gives the same number and place. Here its centre is ${Math.round(found.apart_m * 100)} cm from that place, which is the middle of its outer face.`);
    const sources = element('p', '', { className: 'note' });
    sources.append('Shape and place are a PROTOTYPE of the ship model. ', link('Ship state', '../status/'), ' · ', link('How the ship is built', '../engineering/build/#trace-service'));
    return fold('Why it is the same piece', p, sources);
  }

  function render() {
    const opened = new Set([...body.querySelectorAll('details[open] > summary')].map(s => s.textContent));
    body.replaceChildren();
    if (!found || found.problem) {
      heading.textContent = 'Shield fixture';
      body.append(element('p', !trace ? 'The part data could not be loaded, so no fixture is named here.'
        : found.problem === 'other' ? 'This set did not come through the Yard visit, so it has no record.'
          : `${found.number === null ? 'That fixture' : `Fixture ${found.number}`} is not in the set followed through the Yard, or this ship does not have it. No other piece is shown in its place.`, { className: 'fixture-missing' }));
      if (trace?.fixtures) body.append(row(button(`Show fixture ${trace.fixtures.followed}`, () => open({ number: trace.fixtures.followed }))));
      body.append(row(link('Visit Luna Yard', '../engineering/build/#visit-inspection')));
      return;
    }
    heading.textContent = `Fixture ${found.number} in service`;
    body.append(element('p', `A grip behind the Bow Shield. A crew member or a crawler holds it to lift a shield panel out.`));
    const record = element('p', scenario ? `${RELEASED[scenario]}.` : 'You came here without a Yard record. ', { className: scenario ? 'fixture-record' : '' });
    if (!scenario) record.append(link('See it made and scanned', '../engineering/build/#visit-inspection'));
    body.append(record, row(button('Find it', views.find), button('Close up', views.close), button('Single out its set', () => single_out('set', found.set.map(r => r.id)), single === 'set')));
    if (scenario) body.append(history_fold());
    body.append(connections_fold(), evidence_fold());
    body.append(row(link('Back to the Yard', YARD, backToYard), link('Inspect it on a spacewalk', SHIFT)));
    for (const d of body.querySelectorAll('details')) d.open = opened.has(d.firstChild.textContent);
  }

  async function open({ number = null, yard = null, component = null, look = true }) {
    trace ??= await fetch(DATA).then(r => r.ok ? r.json() : null).then(d => d?.trace ?? null).catch(() => null);
    asked = number;
    scenario = yard;
    found = trace && find(component);
    if (found?.problem || !found) { clearMarks(); scenario = null; }
    else mark();
    render();
    changed();
    if (look && marks) views.find();
    wake();
  }
  return {
    open,
    openFrom: hash => { const { number, scenario: yard } = readInServiceLink(hash); return open({ number: number ?? NaN, yard, look: !/(?:^|[#&])cam=/.test(hash) }); },
    async close() { clearMarks(); if (single) { single = null; await showOnly(null); } },
    place: (...view) => captions?.place(...view),
    hash: () => panel.hidden || !found ? '' : found.problem ? (Number.isFinite(asked) ? `fixture=${asked}` : '') : `fixture=${found.number}${scenario ? `&yard=${scenario}` : ''}`,
    state: () => ({ number: found?.number ?? null, problem: found ? found.problem ?? null : 'data', scenario, single, apart_m: found?.apart_m ?? null, marked: marks?.children.length ?? 0 }),
  };
}
