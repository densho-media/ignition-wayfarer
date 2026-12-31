// What is inside one engine? The steps of engineering/fiji-drive/; fiji.js marks the parts and works out what a stopped engine leaves.
import { askQuestion, until, viewButton, viewMenu } from '../question.js';

const sim = () => window.__fiji;
const picture = document.querySelector('[data-q="picture"]');
const engine = document.querySelector('.fj-engine'), crown = document.querySelector('.fj-crown'), crownPlace = crown.parentElement;
const drawings = [engine, crown].map(svg => ({ svg, whole: svg.getAttribute('viewBox') }));
const CLOSE = 0.6;
const FICTION = { fiction: true };

const choices = [...document.querySelectorAll('.fj-engine [tabindex], .fj-crown [tabindex]')];
function chooseParts(on) {
  for (const choice of choices) { choice.setAttribute('tabindex', on ? '0' : '-1'); choice.style.pointerEvents = on ? '' : 'none'; }
}
function look(share) {
  for (const { svg, whole } of drawings) {
    const [x, y, w, h] = whole.split(' ').map(Number);
    svg.setAttribute('viewBox', [x + w * (1 - share) / 2, y + h * (1 - share) / 2, w * share, h * share].join(' '));
  }
}
function showEngine(part, flow = null) {
  chooseParts(false);
  if (crown.parentElement === picture) crownPlace.prepend(crown);
  engine.style.display = '';
  sim().part(part);
  if (sim().state().flow !== flow) sim().flow(flow ?? sim().state().flow);
}
function showCrown() {
  engine.style.display = 'none';
  picture.prepend(crown);
  sim().setEngines(['N1', 'N2', 'N3', 'N4']);
}

askQuestion({
  controls: '', below: 'parts and energy flow',
  steps: [
    { where: 'engines', say: 'Four engines sit at the back of the ship. They push it, and they also stop it.' },
    { ...FICTION, go: 'Open one engine', say: 'This is one of the ship’s four engines, cut open from the side. The ship is on the right, and the jet leaves to the left.', show: () => showEngine(null) },
    { ...FICTION, say: 'The fuel burns in the pink middle. It is hotter than the inside of the Sun, so it must not touch anything.', show: () => showEngine('reaction') },
    { ...FICTION, say: 'Magnets around it hold the fire in place without touching it. We call them the Fiji lattice.', show: () => showEngine('lattice') },
    { ...FICTION, say: 'More magnets open the back of the engine. Fire and hydrogen rush out as a jet, and that pushes the ship.', show: () => showEngine('nozzle', 'mass') },
    { ...FICTION, say: 'The ship has four of these engines, seen here from behind.', show: showCrown },
    { ...FICTION, ask: 'What if one of the four stops?', go: 'Stop one engine',
      say: 'The engine across from it stops too, so the ship flies straight. The other two go on, and they can push harder when it is needed.',
      show: () => { showCrown(); sim().trip('N1'); } },
    { ...FICTION, say: 'Inside one engine, magnets hold a small star and let it out on one side only.', show: () => showEngine(null, 'mass') },
  ],
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
  lab: () => { showEngine(null); chooseParts(true); look(1); picture.classList.remove('no-names'); },
});
picture.classList.add('no-names');
const names = viewButton('Names', b => { const off = picture.classList.toggle('no-names'); b.setAttribute('aria-pressed', String(!off)); }, false);
viewMenu(picture, { whole: () => look(1), close: () => look(CLOSE), names, reset: () => look(1) });
