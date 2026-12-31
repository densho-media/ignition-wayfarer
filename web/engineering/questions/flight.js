// Can you still fly under a heavy load? The steps of engineering/flight/; flight.js flies the ship and the body in it together.
import { askQuestion, until, viewMenu } from '../question.js';

const sim = () => window.__flight;
const picture = document.getElementById('b-stage');
const FICTION = { fiction: true };
// The moments of the approach in seconds: the alarm, the turn, the push, and the cloud.
const TURN = 11, PUSH = 46, WIDER = 105, PUSHED = 128, LATE_PUSH = 63, FAINT = 78, CROSS = 150;
const length = () => Math.round(sim().data.configs.fortress_f.length_m);
const times = () => sim().data.scenario.plans.emergency;

askQuestion({
  controls: '.f-setup, #b-actions', below: 'instruments and settings',
  steps: [
    { ...FICTION, say: () => `A cloud of broken metal, shown in red, drifts into your way. The ship reaches it in ${CROSS} seconds.`, show: () => sim().tell({ outside: true, to: TURN - 1, seconds: 8 }) },
    { ...FICTION, go: 'Turn the ship', say: () => `First the ship turns sideways. It is ${length()} metres long, so that takes half a minute.`, show: () => sim().tell({ outside: true, from: TURN, to: PUSH, seconds: 6 }) },
    { ...FICTION, go: 'Push hard', say: () => `The engines push the ship aside. In your couch you now weigh ${times()} times as much as on Earth.`, show: () => sim().tell({ from: PUSH, to: PUSH + 30, seconds: 6 }) },
    { ...FICTION, say: 'The cloud is wider than it looked, so you should push longer. But your hands are too heavy for the controls, and the ship flies into the cloud.',
      show: () => sim().tell({ from: WIDER - 15, to: PUSHED, seconds: 7 }) },
    { ...FICTION, ask: 'What if you are not lying in the couch?', go: 'Sit upright', say: 'Then the blood sinks out of your head. You see less and less, and after a few seconds you faint.',
      show: () => sim().tell({ posture: 'upright', from: LATE_PUSH, to: FAINT, seconds: 7 }) },
    { ...FICTION, ask: 'What if your body is built for it?', go: 'Fly with Burnmods', say: 'Burnmods make heart, lungs and bones stronger. Your hands still work, you push longer, and the ship gets past the cloud.',
      show: () => sim().tell({ rebuilt: true, from: WIDER - 15, to: PUSHED, seconds: 7 }) },
    { ...FICTION, say: 'Lying down you stay awake under a heavy load, but to fly the ship you need a body that is built for it.',
      show: () => sim().tell({ rebuilt: true, outside: true, from: PUSH + 20, to: WIDER, seconds: 8 }) },
  ],
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
  lab: () => sim().tellFreely(),
});
until(() => sim()?.ready && !sim().failed, Infinity).then(() => viewMenu(picture, { whole: () => sim().look(false), close: () => sim().look(true), reset: () => sim().look(false) }));
