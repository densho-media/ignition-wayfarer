// What breaks first? The steps of engineering/ignition/; ignition.js works out every failure and its moment.
import { askQuestion, until, viewMenu } from '../question.js';

const picture = document.getElementById('stage');
const sim = () => window.__ign;
const after = seconds => seconds < 1e-3 ? 'less than a thousandth of a second' : seconds < 1 ? `${Math.round(1000 * seconds)} thousandths of a second` : `${seconds.toFixed(1)} seconds`;

askQuestion({
  steps: [
    { say: 'The four engines start at full power, built with what we know today. Something breaks almost at once.' },
    { say: () => `First the electricity runs out. Lighting the fire empties the ship’s store in ${after(sim().moment('overload', 'POWER'))}.`,
      show: () => sim().tell({ scenario: 'overload', event: 'POWER', seconds: 3 }) },
    { ask: 'What if there is enough electricity?', go: 'Give it more',
      say: () => `Then the magnets fail. Particles from the fire ruin the first one after ${after(sim().moment('overload', 'QUENCH'))}, and it bursts.`,
      show: () => sim().tell({ scenario: 'overload', event: 'QUENCH', seconds: 7 }) },
    { ask: 'What if the heat has nowhere to go?', go: 'Keep the heat in',
      say: () => `The whole engine becomes 1,000 degrees hotter in ${after(sim().moment('meltdown', 'MELT'))}. Then its parts soften and flow away.`,
      show: () => sim().tell({ scenario: 'meltdown', event: 'SLUMP' }) },
    { ask: 'What if the fire gives off almost no heat?', go: 'Try a cleaner fire', fiction: true,
      say: 'Then every part holds. But nobody knows how to make such a clean fire.',
      show: () => sim().tell({ scenario: 'design', preset: 'breakthrough', event: 'HOLDS', seconds: 4 }) },
    { say: 'The electricity runs out first, and then heat destroys the engine in less than the blink of an eye.',
      show: () => sim().tell({ scenario: 'meltdown', event: 'SLUMP', seconds: 3, after: 5 }) },
  ],
  open: async () => {
    await until(() => sim()?.data);
    if (!sim().ready) await sim().load();
    if (!sim().ready) throw new Error('this browser cannot draw 3D');
  },
});
until(() => sim()?.ready, Infinity).then(() => viewMenu(picture, { whole: sim().reset, drag: sim().drag(), reset: sim().reset }));
