// Where does the heat go? The steps of engineering/fusion/; every share comes from the energy model in fusion.js.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const picture = document.getElementById('stage');
const sim = () => window.__fusion;
const percent = share => `${Math.round(100 * share)} %`;
const atLeast = times => { const step = 10 ** Math.floor(Math.log10(times)); return (Math.floor(times / step) * step).toLocaleString('en-US'); };
const MOST_PASS = 0.1;
const heatNow = () => [['Heat in the ship', percent(sim().shares().heat)]];

const missTheShip = () => percent(1 - sim().shares().push - sim().shares().heat);

askQuestion({
  below: 'settings and energy budget',
  steps: [
    { where: 'engines', say: 'The four engines at the back make the push. Most of the ship’s heat starts there too.' },
    { go: 'Look inside one engine', say: 'The fire in the engine sends its energy out in every direction. Yellow waves are X-rays, and red flashes are heat.',
      show: () => sim().tell() },
    { say: () => `The magnets turn ${percent(sim().shares().push)} of the energy into push. ${missTheShip()} misses the ship and is lost, and ${percent(sim().shares().heat)} stays in the ship as heat.`,
      show: () => sim().tell({ view: 'budget' }) },
    { ask: 'What if more X-rays hit the ship?', go: 'More X-rays', say: 'X-rays heat everything they hit. When all of them hit, the engine glows red.',
      show: () => sim().tell({ hitting: 1 }), facts: heatNow },
    { ask: 'What if most X-rays fly past?', go: 'Let them pass', say: 'If the engine parts turn only their thin edge to the fire, most X-rays miss. The ship stays much cooler.',
      show: () => sim().tell({ hitting: MOST_PASS }), facts: heatNow },
    { ask: 'Is that cool enough?', go: 'Check', show: () => sim().tell({ view: 'budget', hitting: MOST_PASS }),
      say: () => `No. The ship can lose heat only by glowing, and this is still more than ${atLeast(sim().result.radiator_multiple)} times too much for its panels.` },
    { say: 'Energy that does not push the ship can turn into heat, so a good engine keeps that heat out from the start.',
      show: () => sim().tell({ hitting: MOST_PASS }) },
  ],
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
  lab: () => sim().plainly(false),
});
until(() => sim()?.ready, Infinity).then(() => {
  const names = partNames(picture);
  sim().named(names.place);
  viewMenu(picture, { names: names.button });
});
