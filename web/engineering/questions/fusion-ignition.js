// How does fusion push the ship? The steps of engineering/fusion-ignition/; fusion-ignition.js draws them from the study's numbers.
import { askQuestion, until, viewMenu } from '../question.js';

const picture = document.getElementById('stage');
const sim = () => window.__fi;
const pushReached = () => `${Math.round(100 * sim().data.thrust_N / sim().data.needed_N)} % of what the ship needs`;

askQuestion({
  below: 'numbers and layers',
  steps: [
    { where: 'engines', say: 'Four engines at the back push the ship. In each one, tiny grains of fuel burn like small stars.' },
    { go: 'Look into the fire', say: 'Two light atoms meet and join. Two new pieces fly off, faster than anything we can launch today.',
      show: () => sim().tell('nucleus', 0.38, 0.72, { seconds: 7 }),
      facts: () => [['Speed of the fast piece', `${sim().kilometresPerSecond(sim().data.products.p.v_c).toLocaleString('en-US')} km/s`]] },
    { say: 'The pieces carry electric charge, so strong magnets can turn them. Here they all leave to the back.',
      show: () => sim().tell('nozzle', 0, 0.32) },
    { ask: 'What if the magnets do not aim the jet?', go: 'Magnets off',
      say: 'The pieces fly off in every direction. Their pushes cancel, and the ship does not move.',
      show: () => sim().tell('nozzle', 0, 0.32, { aim: false }) },
    { say: 'With the magnets on, the pieces leave as one jet. The jet goes back, so the ship goes forward.',
      show: () => sim().tell('nozzle', 0.6, 0.95, { seconds: 4 }) },
    { ask: 'What if we build it with today’s knowledge?', go: 'Build it today',
      say: 'Most pieces hit the engine instead of leaving it; their paths are red. The push is far too small, and the engine overheats.',
      show: () => sim().tell('nozzle', 0, 0.32, { model: true }), facts: () => [['Push', pushReached()]] },
    { say: 'Fusion pushes a ship when magnets turn the fast pieces into one jet, but nobody can build such an engine yet.',
      show: () => sim().tell('ship', 0.2, 0.6) },
  ],
  open: async () => {
    await until(() => sim()?.data);
    if (!sim().ready) await sim().load();
    if (!sim().ready) throw new Error('this browser cannot draw 3D');
  },
  lab: () => sim().plainly(false),
});
until(() => sim()?.ready, Infinity).then(() => viewMenu(picture, { whole: sim().wholeView, drag: sim().drag(), reset: sim().wholeView }));
