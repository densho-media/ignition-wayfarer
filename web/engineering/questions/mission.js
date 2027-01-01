// How does the ship travel and stop? The steps of engineering/mission/; mission.js replays the calculated flight on its display clock.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const sim = () => window.__mission;
const picture = document.getElementById('stage');
const FICTION = { fiction: true };
// Places on the display clock of the replay, in seconds.
const START = 1, OFF = 19, GLIDE = 23, TURN = 36, TURNED = 41, BRAKE = 45, STOP = 74.5, BEFORE_THE_FAILURE = 62, FAILED = 66;
const days = phase => Math.round(sim().days('ref', phase));

askQuestion({
  below: 'flight phases and options',
  steps: [
    { ...FICTION, say: () => `First the engines push for ${days('ACCELERATION')} days. The ship gets faster and faster.`, show: () => sim().tell({ from: START, to: OFF - 1, seconds: 8 }) },
    { ...FICTION, go: 'Switch the engines off', say: 'Now the ship just glides. In space there is no air, so nothing slows it down.', show: () => sim().tell({ from: OFF - 0.5, to: GLIDE, seconds: 4 }) },
    { ...FICTION, go: 'Turn around', say: 'The ship has no other brake than its engines. So it turns around and flies on backwards.', show: () => sim().tell({ from: TURN, to: TURNED + 12, seconds: 8 }) },
    { ...FICTION, go: 'Brake', say: () => `The engines push again, now against the flight. After ${days('BRAKING')} more days the ship stands still.`, show: () => sim().tell({ from: BRAKE + 10, to: STOP, seconds: 8 }) },
    { ...FICTION, ask: 'What if an engine fails while braking?', go: 'Stop one engine', say: 'The engine across from it stops too, so the ship flies straight. The other two go on, and here they push twice as hard, so the ship still stops in time.',
      show: () => sim().tell({ scenario: 'engine_out', from: BEFORE_THE_FAILURE, to: FAILED, seconds: 5, engines: true }) },
    { ...FICTION, say: 'The ship pushes, glides, turns around and then brakes with the same engines.', show: () => sim().tell({ from: START, to: STOP, seconds: 14 }) },
  ],
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
  lab: () => sim().tellFreely(),
});
until(() => sim()?.ready, Infinity).then(() => {
  const names = partNames(picture);
  sim().named(names.place);
  viewMenu(picture, { whole: () => sim().look(false), close: () => sim().look(true), names: names.button, reset: () => sim().look(false) });
});
