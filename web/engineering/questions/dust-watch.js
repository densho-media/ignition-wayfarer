// How does the ship see dust? The steps of engineering/dust-watch/; front-watch.js draws them, and its case table gives every number.
// Each step names the piece that comes and the part of the story to play: [stage, share of the stage]. The stages are front-watch.js's own.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const [QUIET, WARNING, DECISION, ACTION, IMPACT, AFTER] = [0, 1, 2, 3, 4, 5];
const sim = window.__watch, picture = document.getElementById('fw-stage');
const play = (size, warning, from, to, rate = 2) => () => sim.tell({ size, warning, speed: 'cruise' }, from, to, rate);
const timeLeft = () => [['Time left', sim.inWords.seconds(sim.situation().time)]];

const steps = [
  { where: 'shield', say: 'Dust and small rocks drift between the planets. Four telescopes behind the front of the ship look out for them.' },
  { go: 'Look ahead', say: () => `A piece as heavy as a paper clip is on its way. The telescope finds it ${sim.inWords.distance(sim.situation().seenKm)} ahead.`,
    show: play('gram', '30000', [WARNING, 0], [WARNING, 0.95]), facts: timeLeft, fiction: true },
  { say: () => `The ship needs ${sim.inWords.seconds(sim.situation().c.sidestep_s)} to step aside, so it cannot dodge. But the dust guns still have time to turn it into vapour.`,
    show: play('gram', '30000', [DECISION, 0], [DECISION, 0.95]), facts: timeLeft, fiction: true },
  { ask: 'What if a rock of 1 kg comes, and it is seen early?', go: 'Send the rock',
    say: () => `Seen ${sim.inWords.distance(sim.situation().seenKm)} ahead, there is time to move. The ship steps aside, and the rock misses.`,
    show: play('kilogram', '300000', [ACTION, 0.1], [IMPACT, 0.6], 3.2), facts: timeLeft, fiction: true },
  { ask: 'What if the same rock is seen late?', go: 'See it late',
    say: 'Then the ship cannot move away in time. The guns break the rock, but its pieces still go through the shield.',
    show: play('kilogram', '30000', [IMPACT, 0], [IMPACT, 0.9]), facts: timeLeft },
  { ask: 'What if nobody sees it coming?', go: 'Close the eyes',
    say: () => `Then even a piece as light as a paper clip breaks through. It hits with the energy of ${sim.inWords.energy(sim.situation().energy)}.`,
    show: play('gram', 'none', [IMPACT, 0], [IMPACT, 0.9]) },
  { say: 'The ship sees dust with telescopes, and seeing early matters most: far away it can still move or shoot, close up it cannot.',
    show: play('gram', '30000', [WARNING, 0], [WARNING, 0.95]) },
];

askQuestion({
  controls: '.fw-bar', below: 'switch parts off',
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
