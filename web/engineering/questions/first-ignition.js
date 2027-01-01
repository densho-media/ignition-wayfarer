// Can you stop the drive? The steps of engineering/first-ignition/; first-ignition.js flies the ship and knows when the fuel still stops it.
import { askQuestion, until, viewMenu } from '../question.js';

const sim = () => window.__ignite;
const picture = document.getElementById('ig-stage');
const FICTION = { fiction: true };
const HOUR = 1 / 24, A_DAY_TOO_LATE = 1, PULLED_ON_DAY = 3;
const lastDay = () => Math.floor(sim().data.study.latest_stop_day);
const light = { day: 0, order: Z => sim().act(Z, 'light') };
const orderStop = day => ({ day, order: Z => sim().act(Z, 'shutdown') });
const pull = (day, pair) => ({ day, order: Z => sim().act(Z, 'force', pair) });

askQuestion({
  controls: '#ig-actions', below: 'ship log and time',
  steps: [
    { where: 'engines', say: 'The four engines at the back will burn for the first time. You have to start them, and to stop them again.' },
    { ...FICTION, go: 'Take the couch', say: 'You lie in the pilot’s couch, just before the very first start of the drive. The screen shows the four engines.', show: () => sim().tell({}) },
    { ...FICTION, go: 'Light the drive', say: 'All four engines push harder than planned, and they do not calm down. The computer says that all is well.',
      show: () => sim().tell({ to: 4 * HOUR, plan: [light] }) },
    { ...FICTION, ask: 'What if you tell the computer to stop?', go: 'Order the stop', say: 'Nothing happens. The order runs through the same broken part that says all is well.',
      show: () => sim().tell({ from: 4 * HOUR, to: PULLED_ON_DAY, seconds: 4, plan: [light, orderStop(5 * HOUR)] }) },
    { ...FICTION, ask: 'What if nobody does anything else?', go: 'Wait', say: () => `The ship gets faster and faster. After ${lastDay()} days the fuel that is left cannot stop it any more.`,
      show: () => sim().tell({ from: PULLED_ON_DAY, to: lastDay() + A_DAY_TOO_LATE, seconds: 7, plan: [light, orderStop(5 * HOUR)] }) },
    { ...FICTION, ask: 'What if you switch the engines off by hand?', go: 'Pull the two lines', say: 'Now they stop, two at a time. No computer sits between these lines and the engines.',
      show: () => sim().tell({ from: PULLED_ON_DAY - 0.5, to: PULLED_ON_DAY + 0.5, seconds: 6, plan: [light, orderStop(5 * HOUR), pull(PULLED_ON_DAY - 0.2, 0), pull(PULLED_ON_DAY + 0.2, 1)] }) },
    { ...FICTION, say: () => `Yes, you can stop the drive, but only by hand and within ${lastDay()} days, so now every engine checks itself.`,
      show: () => sim().tell({ from: PULLED_ON_DAY, to: lastDay(), seconds: 6, plan: [light, orderStop(5 * HOUR), pull(lastDay() - 0.9, 0), pull(lastDay() - 0.5, 1)] }) },
  ],
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
  lab: () => { sim().look(false); sim().tellFreely(); },
});
until(() => sim()?.ready, Infinity).then(() => viewMenu(picture, { whole: () => sim().look(false), close: () => sim().look(true), reset: () => sim().look(false) }));
