// Why is a tiny grain so dangerous? The steps of engineering/dust/; dust.js works out every hit from the study's own rules.
import { askQuestion, until, viewMenu } from '../question.js';

const picture = document.getElementById('stage');
const sim = () => window.__dust;
const TEST_SPEED = 7e3, SAND = 1e-9, HEAVY = 1e-6;
const cruise = () => sim().data.constants.v_cruise;
const round = times => Number(times.toPrecision(2)).toLocaleString('en-US');
const speedAndEnergy = () => [['Speed', sim().inWords.speed(sim().grain.v)], ['Energy', sim().inWords.tnt(sim().grain.r.tnt_kg)]];

askQuestion({
  below: 'speed, grain and results',
  steps: [
    { where: 'shield', say: 'A grain of the finest sand is too light to feel. Watch what it does to the front of a fast ship.' },
    { go: 'Send a grain', say: 'This is the speed of shield tests on Earth. A thin layer breaks the grain, and the wall behind it stays whole.',
      show: () => sim().tell({ speed: TEST_SPEED, mass: SAND }), facts: () => [['Speed', sim().inWords.speed(TEST_SPEED)]] },
    { say: () => `Now at the speed of our ship. The same grain hits with about ${round((cruise() / TEST_SPEED) ** 2)} times the energy.`,
      show: () => sim().tell({ mass: SAND }), facts: speedAndEnergy },
    { ask: 'What if the ship flies half as fast?', go: 'Slow down', say: 'Half the speed leaves only a quarter of the energy.',
      show: () => sim().tell({ speed: cruise() / 2, mass: SAND }), facts: speedAndEnergy },
    { ask: 'What if the grain is bigger?', go: 'Send a bigger grain',
      say: () => `A grain of ${sim().inWords.mass(HEAVY)}, still tiny, hits like ${sim().inWords.tnt(sim().grain.r.tnt_kg)}. The wall ${sim().grain.r.breach ? 'breaks' : 'is scorched, but it holds'}.`,
      show: () => sim().tell({ mass: HEAVY }), facts: () => speedAndEnergy().slice(0, 1) },
    { say: 'The speed makes a tiny grain so dangerous: twice as fast means four times the energy.',
      show: () => sim().tell({ mass: SAND, both: true }), facts: () => [['Left', sim().inWords.speed(TEST_SPEED)], ['Right', sim().inWords.speed(cruise())]] },
  ],
  open: async () => {
    await until(() => sim()?.data);
    if (!sim().ready) await sim().load();
    if (!sim().ready) throw new Error('this browser cannot draw 3D');
  },
});
until(() => sim()?.ready, Infinity).then(() => viewMenu(picture, { whole: sim().reset, drag: sim().drag(), reset: sim().reset }));
