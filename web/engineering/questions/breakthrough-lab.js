// Which inventions does the ship need? Every answer is a case that lab.js looks up in the calculated record of the page.
import { askQuestion, until, viewButton, viewMenu } from '../question.js';

const lab = () => window.__lab;
const FICTION = { fiction: true };
const SQUEEZE = 'BT-001', DELIVER = 'BT-005';
const oneDecimal = x => x.toFixed(1);
const tonnes = t => (Math.round(t / 100) * 100).toLocaleString('en');
const NONE = {}, BEST_ALONE = { [SQUEEZE]: 'L2', [DELIVER]: 'L2' };

askQuestion({
  controls: '',
  steps: [
    { where: 'engines', say: 'The engines of this ship need inventions that nobody has made yet. Which ones, and how many?' },
    { go: 'Make the ship heavier', say: () => `Without inventions, every extra tonne of ship needs ${oneDecimal(lab().extraPerTonne(NONE))} more tonnes of engine and fuel. Six inventions could help.`, show: () => lab().draw(NONE, { rounds: 2 }) },
    { go: 'Add those tonnes', say: 'But the new tonnes need more tonnes too. The ship never stops growing, so nobody can build it.', show: () => lab().draw(NONE) },
    { ...FICTION, ask: 'What if only one works?', go: 'Try the best one',
      say: () => `Squeezing the fuel harder helps most. Even if the fuel always arrives in time, each tonne still needs ${oneDecimal(lab().extraPerTonne(BEST_ALONE))} more.`, show: () => lab().draw(BEST_ALONE) },
    { ...FICTION, ask: 'What if all six work?', go: 'Switch on all six',
      say: () => `Now the growing stops. The ship weighs ${tonnes(lab().ship(lab().all).departure_t)} tonnes, and most of it is fuel.`, show: () => lab().draw(lab().all) },
    { ...FICTION, say: () => `Every ship that works can ${lab().names(lab().needed())}. At least one of the others has to help too.`, show: () => lab().drawNeeded() },
  ],
  open: () => until(() => lab()),
  opensAtOnce: true,
  lab: () => lab()?.render(),
});
until(() => lab(), Infinity).then(() => {
  if (document.getElementById('q').dataset.mode === 'lab') lab().render();
  const picture = document.getElementById('lab-stage');
  viewMenu(picture, { names: viewButton('Names', button => button.setAttribute('aria-pressed', String(!picture.classList.toggle('no-names'))), true) });
});
