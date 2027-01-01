// One radiator blade as a working part (#247): in its place, alone or cut open, with the lithium's route, the places a robot works on and
// one section that can be shut off and opened again. Loaded only when asked for. The numbers and routes come from blade_inspection.py
// (build.json blade_file); this module draws them and decides nothing about the ship.
import * as THREE from 'three';
import { createCaptions } from './captions.js';
import { START, bladeLink, readBladeLink, sectionAt, shutOutcome } from './blade-state.js';

const NOT_HARDWARE = new Set(['radiator_thermal_glow', 'radiator_health_marker']);
const ROOT_SIDE_M = 4.2, NEAREST_R_M = 5.9;
const DOT_GAP_M = 7, DOT_SPEED_M_S = 14, DOT_PIXELS = 3.2;
const BAND_M = 10, BAND_SPEED = 0.45;
const OUT_COLOR = 0xffb066, BACK_COLOR = 0x6fb7e8, SERVICE_COLOR = 0xe9b85a, SECTION_COLOR = 0xeef4f8;
const SERVICES = {
  valves: ['Section valves', 'Four valves close this section on both lithium loops, in about 8 seconds.'],
  cross_feed: ['Cross-feed valve', 'Lets one loop feed the other, so one lost loop need not lose the section.'],
  port: ['Inspection port', 'A robot comes along the blade root and works through here.'],
  unions: ['Capped service unions', 'One in every bay: places to join a line without cutting pipe.'],
  pumps: ['Pumps', 'One for each loop, at the aft end. They are made to come out.'],
};
const FLOW_STEPS = ['Hot lithium comes in from the drive.', 'A branch feeds it into each section.', 'The sheet glows the heat into space.', 'Cooler lithium goes back to the pumps.'];

const element = (tag, text = '', props = {}) => Object.assign(document.createElement(tag), text && { textContent: text }, props);

const HEAT_VERTEX = ['varying vec3 vBladeWorld;\n', '#include <fog_vertex>', '#include <fog_vertex>\n  vBladeWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;'];
const HEAT_HEAD = `varying vec3 vBladeWorld;
uniform vec3 bladeOutward;
uniform vec2 bladeShut;
uniform vec2 bladeRadii;
uniform float bladeWave;
`;
const HEAT_BODY = `#include <emissivemap_fragment>
  float bladeR = dot(vBladeWorld, bladeOutward);
  float bladeOff = step(bladeShut.x, vBladeWorld.x) * step(vBladeWorld.x, bladeShut.y);
  float bladeBand = pow(0.5 + 0.5 * cos(6.2832 * (bladeR / ${BAND_M.toFixed(1)} - bladeWave)), 3.0);
  float bladeFade = mix(1.0, 0.55, (bladeR - bladeRadii.x) / (bladeRadii.y - bladeRadii.x));
  totalEmissiveRadiance = mix(vec3(1.0, 0.27, 0.05) * (0.45 * bladeFade + 0.75 * bladeBand), vec3(0.0), bladeOff);
  diffuseColor.rgb = mix(diffuseColor.rgb * 0.12, vec3(0.05, 0.08, 0.13), bladeOff);`;

export function createBlade({ renderer, scene, records, labels, panel, holder, visit, setFocus, wake, changed, reducedMotion }) {
  const body = panel.querySelector('.blade-body'), heading = panel.querySelector('.blade-name'), said = panel.querySelector('.blade-said');
  const componentOf = r => labels[r.id]?.[0] ?? '';
  let data = null, now = { ...START }, active = false, captions = null, marks = null, dots = null, paths = [], clock = 0;
  const members = new Map(), looks = new Map();
  const cutPlane = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
  const uniforms = { bladeOutward: { value: new THREE.Vector3() }, bladeShut: { value: new THREE.Vector2(1, 0) }, bladeRadii: { value: new THREE.Vector2() }, bladeWave: { value: 0 } };

  const axesOf = number => {
    const a = THREE.MathUtils.degToRad(data.blades[number - 1].azimuth_deg);
    return { outward: new THREE.Vector3(0, Math.sin(a), -Math.cos(a)), across: new THREE.Vector3(0, Math.cos(a), Math.sin(a)) };
  };
  const at = (x, radius, side, axes = axesOf(now.blade)) => new THREE.Vector3(x, 0, 0).addScaledVector(axes.outward, radius).addScaledVector(axes.across, side);
  const boxOf = r => r.meshes.reduce((b, mesh) => b.expandByObject(mesh), new THREE.Box3());

  function findMembers() {
    const ends = [data.hot_x[0] - 1, data.hot_x[1] + 1], centre = new THREE.Vector3();
    for (const { number } of data.blades) members.set(number, new Set());
    for (const r of records) {
      const box = boxOf(r);
      if (box.isEmpty() || NOT_HARDWARE.has(labels[r.id]?.[1])) continue;
      box.getCenter(centre);
      if (centre.x < ends[0] || centre.x > ends[1]) continue;
      for (const { number } of data.blades) {
        const { outward, across } = axesOf(number), radius = centre.dot(outward);
        if (r.sid === 'S09' && radius > NEAREST_R_M && radius < data.outer_r + 1 && Math.abs(centre.dot(across)) < ROOT_SIDE_M) members.get(number).add(r);
      }
    }
  }
  const bladeOf = record => data.blades.find(({ number }) => members.get(number).has(record))?.number ?? null;
  const partsOf = (what, section = now.section) => {
    const names = new Set(data.parts[what].map(p => p.replace('{az}', data.blades[now.blade - 1].azimuth_deg).replace('{section}', data.sections[section].id)));
    return [...members.get(now.blade)].filter(r => names.has(componentOf(r)));
  };
  const boxAround = parts => parts.reduce((b, r) => b.union(boxOf(r)), new THREE.Box3());

  const section = () => data.sections[now.section];
  const cutX = () => section().branch_x + 0.35;

  // ---- looks: a copy of the part's own material, cut at the plane, glowing by the heat route or marked as a service place ---------------
  function lookOf(material, { cut, heat, mark }) {
    const key = [material.uuid, cut, heat, mark].join();
    if (!looks.has(key)) {
      const copy = material.clone();
      copy.onBeforeCompile = material.onBeforeCompile;
      copy.customProgramCacheKey = material.customProgramCacheKey;
      if (cut) copy.clippingPlanes = [cutPlane];
      if (mark) { copy.color?.set(SERVICE_COLOR); copy.emissive?.set(SERVICE_COLOR); copy.emissiveIntensity = 0.55; }
      if (heat) {
        copy.customProgramCacheKey = () => 'blade-heat';
        copy.onBeforeCompile = shader => {
          Object.assign(shader.uniforms, uniforms);
          shader.vertexShader = HEAT_VERTEX[0] + shader.vertexShader.replace(HEAT_VERTEX[1], HEAT_VERTEX[2]);
          shader.fragmentShader = HEAT_HEAD + shader.fragmentShader.replace('#include <emissivemap_fragment>', HEAT_BODY);
        };
      }
      looks.set(key, copy);
    }
    return looks.get(key);
  }
  let marked = new Set();
  function material(r, own) {
    if (!active || Array.isArray(own) || !members.get(now.blade).has(r)) return own;
    const look = { cut: now.view === 'cut', heat: labels[r.id]?.[1] === 'radiator_cell' && (now.show === 'heat' || now.shut !== null), mark: marked.has(r) };
    return look.cut || look.heat || look.mark ? lookOf(own, look) : own;
  }
  const cutsAway = (r, point) => active && now.view === 'cut' && members.get(now.blade).has(r) && cutPlane.distanceToPoint(point) < 0;

  // ---- the section's outline and the lithium's route ------------------------------------------------------------------------------------
  const pipeEnds = () => { const b = boxAround(partsOf('column')); return [b.min.x, b.max.x]; };
  function pathsNow() {
    const [aft, front] = pipeEnds(), found = [];
    for (const { supply, back, branch } of data.route) {
      found.push({ out: true, points: [at(aft, ...supply), at(front, ...supply)] }, { out: false, points: [at(front, ...back), at(aft, ...back)] });
      data.sections.forEach(({ x, branch_x }, k) => {
        if (k === now.shut) return;
        const [from, into] = branch.map(([radius, side]) => at(branch_x, radius, side));
        for (const end of x) found.push({ out: true, points: [from, into, at(end, ...branch[1])] });
      });
    }
    for (const p of found) p.lengths = p.points.slice(1).map((q, i) => q.distanceTo(p.points[i]));
    return found;
  }
  function clearMarks() {
    captions?.remove();
    marks?.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); });
    marks?.removeFromParent();
    dots?.dispose();
    captions = marks = dots = null;
    paths = [];
  }
  const tipRadius = x => Math.min(data.outer_r, data.root_r + (x - data.hot_x[0]) / data.cut_m * (data.outer_r - data.root_r));
  function outline() {
    const [aft, front] = section().x, slope = r => data.hot_x[0] + data.cut_m * (r - data.root_r) / (data.outer_r - data.root_r);
    const top = tipRadius(front), corner = tipRadius(aft);
    const points = [[aft, data.root_r], [aft, corner], [Math.max(aft, slope(top)), top], [front, top], [front, data.root_r]].map(([x, r]) => at(x, r, 0));
    return new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(points), new THREE.LineBasicMaterial({ color: SECTION_COLOR, transparent: true, depthTest: false, toneMapped: false }));
  }
  function drawRoute() {
    paths = pathsNow();
    const count = paths.reduce((n, p) => { p.dots = Math.max(1, Math.floor(p.lengths.reduce((a, b) => a + b) / DOT_GAP_M)); return n + p.dots; }, 0);
    dots = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 10, 8), new THREE.MeshBasicMaterial({ toneMapped: false, transparent: true, depthTest: false }), count);
    dots.frustumCulled = false;
    let i = 0;
    const color = new THREE.Color();
    for (const p of paths) for (let k = 0; k < p.dots; k++) dots.setColorAt(i++, color.set(p.out ? OUT_COLOR : BACK_COLOR));
    marks.add(dots);
  }
  const onSheet = share => { const middle = (section().x[0] + section().x[1]) / 2; return at(middle, data.root_r + share * (tipRadius(middle) - data.root_r), 0); };
  function captionItems() {
    if (now.view === 'cut') return [
      ...data.route.flatMap(({ pair, supply, back }) => [{ text: `Loop ${pair} out`, at: at(cutX(), ...supply) }, { text: `Loop ${pair} back`, at: at(cutX(), ...back) }]),
      { text: 'Glowing sheet', at: at(cutX(), data.root_r + 6, 0) }];
    if (now.show === 'heat') {
      const [aft] = pipeEnds(), [{ supply }] = data.route, { branch_x } = section();
      return [...(now.section === 0 ? [] : [{ text: `2 Into ${section().id}`, at: at(branch_x, data.root_r - 6, 0) }]), { text: '1 Hot in', at: at(aft, ...supply) },
        { text: now.shut === now.section ? 'Shut off' : '3 Glows', at: onSheet(0.6) },
        { text: '4 Back', at: at(now.section < 5 ? data.hot_x[1] - 20 : data.hot_x[0] + 80, data.root_r - 6, 0) }];
    }
    if (now.show === 'service') return ['port', 'cross_feed', 'valves'].map(what => ({ text: SERVICES[what][0],
      at: boxOf(partsOf(what)[0]).getCenter(new THREE.Vector3()) }));
    return [{ text: section().id, at: onSheet(0.4) }];
  }
  function mark() {
    clearMarks();
    marks = new THREE.Group();
    marks.name = 'BLADE_MARKS';
    if (now.view !== 'cut') marks.add(outline());
    if (now.show === 'heat') drawRoute();
    marks.traverse(o => { o.raycast = () => {}; o.renderOrder = 5; });
    scene.add(marks);
    captions = createCaptions(holder, captionItems());
    captions.show(true);
  }
  const placed = new THREE.Matrix4(), spot = new THREE.Vector3(), size = new THREE.Vector3(), upright = new THREE.Quaternion();
  function placeDots(camera, height) {
    if (!dots) return;
    const perPixel = 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) / height;
    let i = 0;
    for (const { points, lengths, dots: count } of paths) {
      const total = lengths.reduce((a, b) => a + b);
      for (let k = 0; k < count; k++) {
        let along = ((k / count) * total + clock * DOT_SPEED_M_S) % total, leg = 0;
        while (leg < lengths.length - 1 && along > lengths[leg]) along -= lengths[leg++];
        spot.lerpVectors(points[leg], points[leg + 1], lengths[leg] ? along / lengths[leg] : 0);
        const away = now.view === 'cut' && cutPlane.distanceToPoint(spot) < 0;
        size.setScalar(away ? 0 : Math.min(1.1, DOT_PIXELS * perPixel * spot.distanceTo(camera.position)));
        dots.setMatrixAt(i++, placed.compose(spot, upright, size));
      }
    }
    dots.instanceMatrix.needsUpdate = true;
  }
  function tick(seconds) {
    if (!active || now.show !== 'heat' || reducedMotion.matches) return false;
    clock += seconds;
    uniforms.bladeWave.value = clock * BAND_SPEED;
    return true;
  }

  // ---- what the visitor asks for ---------------------------------------------------------------------------------------------------------
  const facing = (side, bow, out) => { const { outward, across } = axesOf(now.blade); return new THREE.Vector3(bow, 0, 0).addScaledVector(across, side).addScaledVector(outward, out).toArray(); };
  const sheetBox = (x0, x1, r0, r1) => new THREE.Box3().setFromPoints([at(x0, r0, 0), at(x1, r1, 0), at(x0, r0, -2.5), at(x1, r0, 1.5)]);
  function look() {
    if (now.view === 'cut') visit(sheetBox(cutX() - 2, cutX(), data.root_r - 0.8, data.root_r + 7), facing(-0.5, 0.95, 0.1));
    else if (now.show === 'service') visit(boxAround(partsOf('valves')).union(boxAround(partsOf('port'))).expandByScalar(2.5), facing(-1, 0.25, 0.35));
    else visit(sheetBox(...data.hot_x, data.root_r - 1, data.outer_r), facing(-1, now.view === 'ship' ? 0.45 : 0.12, now.view === 'ship' ? 0.3 : 0.08));
  }
  const lookAt = what => { visit(boxAround(partsOf(what)).expandByScalar(0.6), facing(-1, 0.25, 0.5)); wake(); };
  async function show(change, { move = false } = {}) {
    Object.assign(now, change);
    cutPlane.constant = cutX();
    uniforms.bladeOutward.value.copy(axesOf(now.blade).outward);
    uniforms.bladeRadii.value.set(data.root_r, data.outer_r);
    uniforms.bladeShut.value.set(...(now.shut === null ? [1, 0] : data.sections[now.shut].x));
    marked = new Set(now.show === 'service' ? Object.keys(SERVICES).flatMap(what => partsOf(what)) : []);
    active = true;
    await setFocus({ name: `Radiator blade ${now.blade}`, ids: new Set([...members.get(now.blade)].map(r => r.id)), alone: now.view !== 'ship' });
    if (!active) return;
    mark();
    render();
    changed();
    if (move) look();
    if (Number.isInteger(change.shut)) body.querySelector('.blade-result').scrollIntoView({ block: 'nearest' });
    wake();
  }
  const shut = k => show({ shut: k, section: k ?? now.section, show: 'heat', view: now.view === 'cut' ? 'alone' : now.view }, { move: now.view === 'cut' || now.show === 'service' });
  const isAtStart = () => Object.keys(START).every(k => now[k] === START[k]);
  const reset = () => show({ ...START }, { move: true });

  // ---- the panel ---------------------------------------------------------------------------------------------------------------------------
  const button = (text, run, { pressed, name, primary } = {}) => {
    const b = element('button', text, { type: 'button', onclick: run, className: primary ? 'blade-primary' : '' });
    if (pressed !== undefined) b.setAttribute('aria-pressed', String(pressed));
    if (name) b.dataset.blade = name;
    return b;
  };
  const row = (name, ...children) => { const div = element('div', '', { className: 'chips' }); div.setAttribute('role', 'group'); div.setAttribute('aria-label', name); div.append(element('span', name, { className: 'chip-label' }), ...children); if (name === 'Section') div.classList.add('blade-sections'); return div; };
  const link = (text, href, onclick) => element('a', text, { href, onclick });
  const evidence = (word, text) => { const li = element('li'); li.append(element('span', word, { className: `st st-${word}` }), ` ${text}`); return li; };

  // Back to the page the visitor came from when it is one step back in this tab.
  const cameFrom = document.referrer && new URL(document.referrer).origin === location.origin && !/\/viewer\/$/.test(new URL(document.referrer).pathname) && history.length > 1;
  const backLink = () => link(cameFrom ? 'Back to where you were' : 'Back to Science', '../engineering/problems/#P06', e => { if (cameFrom) { e.preventDefault(); history.back(); } });

  function shutResult() {
    const o = shutOutcome(data, data.sections[now.shut]), id = data.sections[now.shut].id, box = element('div', '', { className: 'blade-result' });
    box.append(element('p', `${id} is cold. The ship lost ${o.lost_percent.toFixed(0)} % of its hot radiator area.`),
      element('p', o.fits
        ? `The rest can take ${o.limit_GW} GW. The drive makes ${o.drive_GW} GW at full power, so it can keep going.`
        : `The rest can take ${o.limit_GW} GW. The drive makes ${o.drive_GW} GW at full power. So the drive eases to about ${o.drive_percent} %, or the sheet runs about ${o.hotter_K} K hotter.`));
    return box;
  }
  function restsOn() {
    const fold = element('details'), list = element('ul');
    fold.append(element('summary', 'What this rests on'), list);
    const { heat } = data;
    list.append(
      evidence('KNOWN', 'A hot surface radiates with the fourth power of its temperature. That is why a few kelvin make up for a lost section.'),
      evidence('CALCULATED', `The heat split by area: ${(heat.limit_W / 1e9).toFixed(1)} GW is the drive’s part of what all three blades reject at ${heat.sheet_K.toLocaleString('en-US')} K. It ignores how a cold section changes its neighbours.`),
      evidence('PROTOTYPE', 'Shape and places of the pipes, valves and ports are the ship model’s own first choice.'),
      evidence('OPEN', 'Flow rates, loop temperatures and how the ship should run with a section shut. The return pipes between sheet and trunk are not drawn yet.'),
      evidence('FICTION', 'Pipes that hold liquid lithium near 2,000 K for years do not exist today.'));
    const more = element('p', '', { className: 'note' });
    more.append(link('How does the heat travel?', '../engineering/problems/#P06'), ' · ', link('Are the radiators big enough?', '../engineering/problems/#P07'), ' · ', link('What the labels mean', '../labels/'));
    fold.append(more);
    return fold;
  }
  function render() {
    const opened = body.querySelector('details')?.open, held = document.activeElement?.dataset?.blade;
    heading.textContent = `Radiator blade ${now.blade}`;
    const id = section().id, isShut = now.shut === now.section;
    body.replaceChildren(
      element('p', 'One of three. Hot lithium from the drive runs along its root, and the sheet glows the heat into space.'),
      row('View', ...[['ship', 'In place'], ['alone', 'Alone'], ['cut', 'Cut open']].map(([view, text]) =>
        button(text, () => show({ view, show: view === 'cut' && now.show === 'service' ? null : now.show }, { move: true }), { pressed: now.view === view, name: view }))),
      row('Show', button('Heat path', () => show({ show: now.show === 'heat' ? null : 'heat' }, { move: now.show === 'service' }), { pressed: now.show === 'heat', name: 'heat' }),
        button('Service places', () => show({ show: now.show === 'service' ? null : 'service', view: now.view === 'cut' ? 'alone' : now.view }, { move: true }), { pressed: now.show === 'service', name: 'service' })),
      row('Section', ...data.sections.map((s, k) => button(s.id, () => show({ section: k }, { move: now.view === 'cut' || now.show === 'service' }), { pressed: k === now.section, name: s.id }))));
    const actions = element('div', '', { className: 'chips' });
    actions.append(isShut ? button(`Open ${id} again`, () => shut(null), { name: 'valve', primary: true }) : button(`Shut off ${id}`, () => shut(now.section), { name: 'valve', primary: true }),
      ...(isAtStart() ? [] : [button('Start over', reset, { name: 'reset' })]));
    body.append(actions);
    const result = now.shut === null ? null : shutResult();
    if (result) body.append(result);
    if (said.textContent !== (result?.textContent ?? '')) said.textContent = result?.textContent ?? '';
    if (now.show === 'heat') { const steps = element('ol', '', { className: 'blade-steps' }); steps.append(...FLOW_STEPS.map(t => element('li', t))); body.append(steps, element('p', 'Dots and glow show the way, not speed or temperature.', { className: 'note' })); }
    if (now.show === 'service') {
      const list = element('ul', '', { className: 'blade-services' });
      for (const [what, [name, line]] of Object.entries(SERVICES)) { const li = element('li'); li.append(button(name, () => lookAt(what), { name: `see-${what}` }), element('p', line)); list.append(li); }
      body.append(list);
    }
    const which = row('Blade', ...data.blades.map(({ number }) => button(String(number), () => show({ blade: number }, { move: true }), { pressed: number === now.blade, name: `blade-${number}` })));
    const ways = element('div', '', { className: 'chips' });
    ways.append(backLink());
    body.append(restsOn(), which, ways);
    if (opened) body.querySelector('details').open = true;
    if (held) body.querySelector(`[data-blade="${held}"]`)?.focus();
  }

  async function open(asked = {}, { move = true } = {}) {
    if (!data) { heading.textContent = 'Radiator blade'; body.replaceChildren(element('p', 'The blade data could not be loaded.')); return; }
    await show({ ...START, ...asked }, { move });
  }
  return {
    async load(file) {
      if (data || !file) return !!data;
      data = await fetch(file).then(r => r.ok ? r.json() : null).catch(() => null);
      if (data) { renderer.localClippingEnabled = true; findMembers(); }
      return !!data;
    },
    open,
    openFrom: hash => open(readBladeLink(hash), { move: !/(?:^|[#&])cam=/.test(hash) }),
    openPart: record => open({ blade: bladeOf(record) ?? START.blade }),
    belongs: record => !!data && bladeOf(record) !== null,
    pick(record, point) {
      const blade = record && bladeOf(record);
      if (!blade) return;
      const k = sectionAt(point.x, data.sections);
      show({ blade, section: k < 0 ? now.section : k }, { move: blade !== now.blade });
    },
    async close() {
      if (!active) return;
      active = false;
      clearMarks();
      await setFocus(null);
    },
    active: () => active,
    material, cutsAway, tick,
    place(camera, width, height) { if (active) { captions?.place(camera, width, height); placeDots(camera, height); } },
    hash: () => active ? bladeLink(now) : '',
    state: () => ({ ...now, active, parts: active ? members.get(now.blade).size : 0, marked: marked.size, dots: dots?.count ?? 0, clock, outcome: now.shut === null ? null : shutOutcome(data, data.sections[now.shut]) }),
  };
}
