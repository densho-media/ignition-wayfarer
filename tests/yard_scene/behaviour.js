// What the assembled yard has to do whatever ship it is built around. Runs in node with a stand-in ship and in the browser with the real one.
import { createClearance } from './clearance.js';

const ORDER = ['surface', 'lift', 'freight', 'harbor', 'yard', 'qa', 'install', 'proving', 'service'];
const steps = (n, from = 0, to = 1) => Array.from({ length: n + 1 }, (_, i) => from + (to - from) * i / n);

export function examine(THREE, yard, { ship, scenarios, materialsBefore }) {
  const failures = [], note = {}, expect = (ok, message) => { if (!ok && failures.length < 40) failures.push(message); };
  const { group } = yard, set = group.getObjectByName('TRACKED_FIXTURES'), followed = [...materialsBefore.keys()];
  const view = { aspect: 16 / 9 }, seek = (p, scenario = 'pass', more) => yard.seek(p, { ...view, scenario, ...more });
  const { start: inspectionFrom } = yard.stops.find(s => s.id === 'inspection'), installationAt = yard.stops.find(s => s.id === 'installation').start;
  const yardFrom = yard.stops.find(s => s.id === 'approach').start;

  const fixture = new THREE.Matrix4();
  const fixtures = () => { set.updateWorldMatrix(true, false); return Array.from({ length: set.count }, (_, i) => { set.getMatrixAt(i, fixture); return new THREE.Vector3().setFromMatrixPosition(fixture.premultiply(set.matrixWorld)); }); };
  const picture = () => {
    let sum = 0, total = 0;
    const add = n => { sum = Math.imul(sum ^ Math.round(n * 1000), 16777619) >>> 0; };
    group.updateMatrixWorld(true);
    group.traverseVisible(o => { sum = 7; add(o.id); o.matrixWorld.elements.forEach(add); if (o.isInstancedMesh) o.instanceMatrix.array.forEach(add); if (o.isMesh) [].concat(o.material).forEach(m => { add(m.id); add(m.opacity); add(m.color?.getHex() ?? 0); }); if (o.isLight) add(o.intensity); total = (total + sum) >>> 0; });
    return `${total}:${followed[0].visible}:${JSON.stringify(yard.state())}`;
  };

  for (const scenario of scenarios) {
    const fits = ['pass', 'repair'].includes(scenario);
    let stage = 0, seen = new Set(), place = '';
    for (const p of steps(400)) {
      const s = seek(p, scenario), now = ORDER.indexOf(s.stage);
      expect(now >= stage, `${scenario}: the stage goes back from ${ORDER[stage]} to ${s.stage} at ${p}`);
      stage = now; seen.add(s.inspection.phase); place = s.place;
      expect(ship.visible === (place === 'yard'), `${scenario}: the ship is ${ship.visible ? 'shown' : 'hidden'} at ${place}`);
      expect(set.visible !== followed[0].visible, `${scenario}: the followed set is drawn twice or not at all at ${p}`);
      expect(fits || (!s.installed && s.set.placed === 0), `${scenario}: a set that did not pass is fitted at ${p}`);
      expect(s.caption.title && s.caption.text && s.caption.basis, `${scenario}: no caption at ${p}`);
      expect(s.camera.eye.every(Number.isFinite) && [s.camera.yaw, s.camera.pitch, s.camera.fov].every(Number.isFinite), `${scenario}: no camera at ${p}`);
    }
    const end = seek(1, scenario);
    expect(end.complete === fits, `${scenario}: ends ${end.complete ? 'complete' : 'incomplete'}`);
    expect(!fits || end.set.holder === 'ship', `${scenario}: the ship does not hold the set at the end`);
    expect(scenario !== 'repair' || ['quarantine', 'remove', 'refill', 'dress', 'rescan'].every(k => seen.has(k)), 'the repair path misses a phase');
    let clock = 0, p = 0;
    while (p < 1 && clock < 2000) { const next = yard.advance(p, 0.5, scenario); expect(next > p, `${scenario}: the clock stops at ${p}`); if (next <= p) break; p = next; clock += 0.5; }
    note[`${scenario}_s`] = +yard.durationOf(scenario).toFixed(1);
    expect(Math.abs(clock - yard.durationOf(scenario)) <= 0.5, `${scenario}: plays ${clock} s instead of ${yard.durationOf(scenario)} s`);

    let before = null, fastest = 0;
    for (let q = scenario === 'pass' ? yardFrom : installationAt - 0.0025; q < 1 && fits; q = yard.advance(q, 0.02, scenario)) {
      if (q > inspectionFrom && q < installationAt - 0.002) { before = null; q = Math.max(q, installationAt - 0.0025); continue; }
      const installed = seek(q, scenario).installed, now = installed ? null : fixtures();
      if (before && now) now.forEach((v, i) => { const moved = v.distanceTo(before[i]); fastest = Math.max(fastest, moved); expect(moved < 1.2, `${scenario}: fixture ${i} jumps ${moved.toFixed(2)} m at ${q.toFixed(4)}`); });
      before = now;
    }
    if (fits) note[`${scenario}_fastest_m_per_s`] = +(fastest / 0.02).toFixed(1);
  }

  const random = steps(40).map((_, k) => { const s = Math.sin(k * 91.7) * 9973.3; return { p: s - Math.floor(s), scenario: scenarios[k % scenarios.length] }; });
  const first = random.map(({ p, scenario }) => { seek(p, scenario); return picture(); });
  [...random.keys()].reverse().forEach(k => { seek(random[k].p, random[k].scenario); expect(picture() === first[k], `the picture at ${random[k].p.toFixed(3)} (${random[k].scenario}) depends on where the visitor came from`); });
  random.forEach(({ p, scenario }, k) => { seek(p, scenario); seek(p, scenario); expect(picture() === first[k], `a paused picture changes at ${p.toFixed(3)}`); });

  for (const p of steps(12, inspectionFrom + 0.001, 0.999)) for (const from of scenarios) for (const to of scenarios) {
    const q = yard.changeScenario(p, from, to), a = seek(p, from), b = seek(q, to);
    expect(q >= 0 && q <= 1, `changing ${from} to ${to} leaves the journey`);
    const backToRepair = a.held && ['pass', 'repair'].includes(to);
    expect(backToRepair ? b.stop === 'inspection' : a.stop === b.stop, `changing ${from} to ${to} moves the visitor from ${a.stop} to ${b.stop}`);
    if (from === to) expect(q === p, `changing ${from} to itself moves the clock`);
  }

  seek(0.999999, 'pass');
  const home = seek(installationAt + 0.95 * (yard.stops.at(-1).start - installationAt), 'pass');
  note.placed = home.set.placed;
  return { failures, note };
}

export function clearances(THREE, yard, { ship, idOf, from, to, samples, scenario = 'pass' }) {
  const { solids, contacts } = createClearance(THREE), { group } = yard, factory = group.getObjectByName('LUNA_YARD_FACTORY'), found = {};
  const skip = new Set(['LUNA_YARD_FACTORY', 'YARD_SKY', 'YARD_LIGHT', 'YARD_CREW', 'YARD_WORK_ZONES', 'LIFT_WINDOW', factory.children[0].name]);
  yard.seek(from, { aspect: 16 / 9, scenario });
  const hull = solids(ship, idOf), fixed = solids(group.getObjectByName('YARD_WORK_ZONES')).concat(solids(factory.children[0]), solids(group.getObjectByName('YARD_CREW')));
  const add = (map, p) => { for (const [pair, at] of map) (found[pair] ??= { from: +p.toFixed(3), at }).to = +p.toFixed(3); };
  if (from <= 0.31) add(contacts(fixed, hull), from);
  const eye = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.5, 0.5));
  for (const p of steps(samples, from, to)) for (const aspect of [16 / 9, 390 / 844]) {
    const state = yard.seek(p, { aspect, scenario }), movers = group.children.concat(factory.children).filter(c => !skip.has(c.name)).map(c => solids(c));
    eye.position.set(...state.camera.eye); eye.name = `camera ${aspect > 1 ? 'desktop' : 'phone'} ${state.stop}`; eye.visible = true;
    const camera = solids(eye);
    for (const other of [hull, fixed, ...movers]) add(contacts(camera, other, 0), p);
    if (aspect < 1) continue;
    movers.forEach((mover, i) => [hull, fixed, ...movers.slice(i + 1)].forEach(other => add(contacts(mover, other), p)));
  }
  eye.geometry.dispose();
  return found;
}
