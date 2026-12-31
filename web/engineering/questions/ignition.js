// What breaks first? The steps of engineering/ignition/; ignition.js works out every failure and its moment.
import { askQuestion, until, viewMenu } from '../question.js';

const picture = document.getElementById('stage');
const sim = () => window.__ign;
const after = seconds => seconds < 1e-3 ? 'less than a thousandth of a second' : seconds < 1 ? `${Math.round(1000 * seconds)} thousandths of a second` : `${seconds.toFixed(1)} seconds`;

askQuestion({
  below: 'what happens when',
  steps: [
    { where: 'engines', say: 'Imagine we build the four engines with what we know today and start them at full power. Something breaks almost at once.' },
    { go: 'Start them', say: () => `Case 1: the electricity runs out. Lighting the fire empties the ship’s store in ${after(sim().moment('overload', 'POWER'))}.`,
      show: () => sim().tell({ scenario: 'overload', event: 'POWER', seconds: 3 }) },
    { ask: 'Now imagine there is enough electricity.', go: 'See case 2',
      say: () => `Case 2: the magnets fail. Particles from the fire ruin the first one after ${after(sim().moment('overload', 'QUENCH'))}, and it bursts.`,
      show: () => sim().tell({ scenario: 'overload', event: 'QUENCH', seconds: 7 }) },
    { ask: 'Now imagine the magnets hold, but the heat stays in.', go: 'See case 3',
      say: () => `Case 3: the whole engine becomes 1,000 degrees hotter in ${after(sim().moment('meltdown', 'MELT'))}. Then its parts soften and flow away.`,
      show: () => sim().tell({ scenario: 'meltdown', event: 'SLUMP' }) },
    { ask: 'Now imagine a fire that gives off almost no heat.', go: 'See case 4', fiction: true,
      say: 'Case 4: every part holds. But nobody knows how to make such a clean fire.',
      show: () => sim().tell({ scenario: 'design', preset: 'breakthrough', event: 'HOLDS', seconds: 4 }) },
    { say: 'The electricity breaks first. Mend it and the magnets break, mend them and the heat wins. Only a cleaner fire would spare them all.',
      show: () => sim().tell({ scenario: 'meltdown', event: 'SLUMP', seconds: 3, after: 5 }) },
  ],
  open: async () => {
    await until(() => sim()?.data);
    if (!sim().ready) await sim().load();
    if (!sim().ready) throw new Error('this browser cannot draw 3D');
  },
});
until(() => sim()?.ready, Infinity).then(() => viewMenu(picture, { whole: sim().reset, drag: sim().drag(), reset: sim().reset }));
