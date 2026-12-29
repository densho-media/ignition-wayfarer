// What happens when dust comes? The steps of engineering/protection/; front-watch.js draws them, and its case table gives every number.
// Each step names the piece that comes and the part of the story to play: [stage, share of the stage]. The stages are front-watch.js's own.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const [QUIET, WARNING, DECISION, ACTION, IMPACT, AFTER] = [0, 1, 2, 3, 4, 5];
const sim = window.__watch, picture = document.getElementById('fw-stage');
const play = (size, warning, from, to, rate = 2) => () => sim.tell({ size, warning, speed: 'cruise' }, from, to, rate);
const timeLeft = () => [['Time left', sim.inWords.seconds(sim.situation().time)]];

const steps = [
  { say: 'Space is not quite empty: fine dust drifts between the planets. At the speed of this ship, even a small piece hits like a bomb.' },
  { say: () => `A piece as heavy as a paper clip is on its way. The telescope finds it ${sim.inWords.distance(sim.situation().seenKm)} ahead.`,
    show: play('gram', '30000', [WARNING, 0], [WARNING, 0.95]), facts: timeLeft, fiction: true },
  { say: () => `The ship needs ${sim.inWords.seconds(sim.situation().c.sidestep_s)} to step aside, so it cannot dodge. But this piece is small enough to turn into vapour.`,
    show: play('gram', '30000', [DECISION, 0], [DECISION, 0.95]), facts: timeLeft, fiction: true },
  { say: 'The dust guns come out and fire together. Their light turns the piece into vapour.',
    show: play('gram', '30000', [ACTION, 0], [ACTION, 0.98], 2.5), fiction: true },
  { say: 'The vapour still flies on, but it spreads out far wider than the ship. Only thin gas reaches the front.',
    show: play('gram', '30000', [IMPACT, 0], [IMPACT, 0.6]), fiction: true },
  { ask: 'What if it is a rock of 1 kg?', go: 'Send the rock',
    say: 'The rock is too heavy for the guns, and there is no time to dodge. It breaks through the shield.',
    show: play('kilogram', '30000', [IMPACT, 0], [IMPACT, 0.9]) },
  { ask: 'What if the telescope sees the rock earlier?', go: 'See it earlier',
    say: () => `Seen ${sim.inWords.distance(sim.situation().seenKm)} ahead, there is time to move. The ship steps aside, and the rock misses.`,
    show: play('kilogram', '300000', [ACTION, 0.1], [IMPACT, 0.6], 3.2), facts: timeLeft, fiction: true },
  { ask: 'What if nobody sees it coming?', go: 'Close the eyes',
    say: () => `Then even the small piece breaks through. It hits with the energy of ${sim.inWords.energy(sim.situation().energy)}.`,
    show: play('gram', 'none', [IMPACT, 0], [IMPACT, 0.9]) },
  { say: 'So seeing early matters most: small pieces turn into vapour, big ones miss, and grains too small to see burst on the thin front layer.',
    show: play('milligram', 'none', [IMPACT, 0], [IMPACT, 0.62]) },
];

askQuestion({
  steps,
  open: async () => {
    if (!sim.ready) await sim.begin();
    await until(() => sim.ready);
  },
  lab: () => sim.ready && sim.tellFreely(),
});
until(() => sim.ready, Infinity).then(() => {
  const names = partNames(picture);
  sim.name(names.place);
  viewMenu(picture, { whole: sim.showWhole, close: sim.showClose, drag: sim.turn(), names: names.button, reset: sim.follow });
});
