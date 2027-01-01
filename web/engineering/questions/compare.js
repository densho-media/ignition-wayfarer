// What is still missing? One problem at a time: our ship beside the parts that a careful study of its engine asks for, at one scale.
import { askQuestion, until, viewMenu } from '../question.js';

const sim = () => window.compare;
const FICTION = { fiction: true };
const show = id => () => sim().tell(id);
const across = (...groups) => Math.round(2 * sim().reachM(groups) / 10) * 10;
const kilometres = (...groups) => (sim().reachM(groups) / 1000).toFixed(1);

askQuestion({
  controls: '.ctools', below: 'the problem in words',
  steps: [
    { where: 'engines', say: 'We drew the ship first. Then we calculated what its engine would really need, and some of it is still missing.' },
    { ...FICTION, go: 'See the magnets', say: () => `The engine needs huge magnets to hold its fire. The largest ring is ${across('fdp1_nozzle')} metres wide, and nobody has built one like it.`, show: show('P04') },
    { ...FICTION, go: 'See the radiators', say: () => `At the same scale our ship is now tiny. The radiators would have to reach ${kilometres('fdp1_thermal', 'radiators')} kilometres to each side.`, show: show('P07') },
    { ...FICTION, go: 'See the tanks', say: 'So much fuel no longer fits in our tanks. The ship has to grow longer to hold it all.', show: show('P08') },
    { ...FICTION, ask: 'What if dust hits the engine?', go: 'See the shield',
      say: () => `The shield protects only what is inside the green tube, ${2 * sim().shadowM} metres wide. The magnets stick out of it.`, show: show('P11') },
    { ...FICTION, say: 'The big gap is the engine: its magnets, radiators, tanks and shield would all have to be much larger than ours, or far better.', show: show('P03') },
  ],
  open: async () => {
    await until(() => sim()?.listed || sim()?.ready);
    if (!sim().ready) await sim().start();
    if (!sim().ready) throw new Error('this browser cannot draw 3D');
  },
  lab: () => sim()?.tellFreely?.(),
});
until(() => sim()?.look, Infinity).then(({ look } = sim()) =>
  viewMenu(document.getElementById('stage'), { whole: look.whole, close: look.close, drag: look.drag(), reset: look.whole }));
