// How much push can a body take? The steps of engineering/human-g/; every limit comes from the body model in human-model.js.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const picture = document.getElementById('stage');
const sim = () => window.__humang;
const MINUTE = 60, DAY = 86400, CLOSE = 1.5;
const times = g => `${g.toFixed(g < 10 ? 1 : 0)} times`;
const gentlest = () => sim().data.regimes.at(-1);

function hold(lasting_s, lastingWords, body = {}) {
  const g = () => sim().longest(lasting_s, body);
  return { show: () => sim().tell({ g: g(), lasting_s, ...body }), facts: () => [['Lasts', lastingWords]] };
}

askQuestion({
  controls: '.who', below: 'Burnmods and limits',
  steps: [
    { where: 'rings', say: 'The crew lives in these two rings. When the engines push, the push goes through every body on board.' },
    { go: 'Look at one person', say: 'Everybody gets heavier. Lying on a couch is the best way to bear it.',
      show: () => sim().tell({ g: 1, lasting_s: 0 }) },
    { ...hold(MINUTE, '1 minute'), say: () => `A healthy person on a couch can still work at ${times(sim().longest(MINUTE))} their weight. But only for about a minute.` },
    { ...hold(DAY, '1 day'), ask: 'What if the push lasts a day?', go: 'Hold it for a day',
      say: () => `Then the body tires, and the red spots show where. For a whole day it can take only ${times(sim().longest(DAY))} its weight.` },
    { ...hold(MINUTE, '1 minute', { lying: false }), ask: 'What if the person stands?', go: 'Stand up',
      say: () => `Blood sinks into the legs and the brain gets too little. Even for one minute, ${times(sim().longest(MINUTE, { lying: false }))} is the limit.` },
    { ...hold(DAY, '1 day', { rebuilt: true }), ask: 'What if the body itself is changed?', go: 'Change the body', fiction: true,
      say: () => `Seven invented changes to the body, taken together, allow ${times(sim().longest(DAY, { rebuilt: true }))} the weight for a day.` },
    { show: () => sim().tell({ g: gentlest().g, lasting_s: DAY }), facts: () => [['Push of the ship', `${gentlest().g.toFixed(2)} times Earth weight`]],
      say: 'The longer a push lasts, the gentler it must be, so our ship pushes softly for weeks.' },
  ],
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
  lab: () => sim().leaveSteps(),
});
until(() => sim()?.ready, Infinity).then(() => {
  const names = partNames(picture);
  sim().named(names.place);
  viewMenu(picture, { whole: () => sim().look(1), close: () => sim().look(CLOSE), names: names.button, reset: () => sim().look(1) });
});
