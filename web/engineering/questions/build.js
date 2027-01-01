// How is the ship built? The chapters of engineering/build/: the thirty steps of the assembly study, grouped by their phases.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const sim = () => window.buildSeq;
const picture = document.getElementById('stage');
const tonnes = t => (Math.round(t / 100) * 100).toLocaleString('en');

askQuestion({
  controls: '.btools, .vtools', below: 'all building steps',
  steps: [
    { where: 'ship', say: 'This ship is far too big to launch from the ground. It is put together in space, near the Moon.' },
    { go: 'Start with the frame', say: 'First comes the frame, a long backbone with beams around it. Every other part hangs on it.', show: () => sim().tell(['P1']) },
    { go: 'Add the engines', say: 'The engines go on while the back is still open. Later nobody could get them in.', show: () => sim().tell(['P2', 'P3']) },
    { go: 'Add the radiators', say: 'The large blades are radiators. They send the heat of the engines away into space.', show: () => sim().tell(['P4', 'P5']) },
    { go: 'Add the crew rings', say: 'The crew lives in these rings. They turn, so that people inside can stand and walk.', show: () => sim().tell(['P6']) },
    { go: 'Add the tanks', say: 'The tanks come late, because they would block the way to everything behind them. They are still empty.', show: () => sim().tell(['P7']) },
    { go: 'Finish the ship', say: () => `The shield closes the front, and the ship is built. Empty it weighs ${tonnes(sim().ledger.dry_t)} tonnes, with full tanks ${tonnes(sim().ledger.departure_t)}.`,
      show: () => sim().tell(['P8', 'P9', 'P10']) },
  ],
  open: async () => {
    await until(() => sim()?.listed || sim()?.ready);
    if (!sim().ready) await sim().start();
    if (!sim().ready) throw new Error('the 3D ship did not load');
  },
  lab: () => sim()?.tellFreely?.(),
});
until(() => sim()?.look, Infinity).then(({ look } = sim()) => {
  const names = partNames(picture);
  look.named(names.place);
  viewMenu(picture, { whole: look.whole, close: look.close, drag: look.drag(), names: names.button, reset: look.whole });
});
