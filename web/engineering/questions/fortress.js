// What bends first when the ship pushes harder? The steps of engineering/fortress/; fortress.js colours each part by how close it is to its limit.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const sim = () => window.__fortress;
const picture = document.getElementById('fx-stage');
const FICTION = { fiction: true };
const TOO_HOT_G = 0.2, TOO_WEAK_G = 0.5, BRACED_G = 3;
const normal = () => sim().data.ships.wsi.design_g;
const timesHarder = g => Math.round(g / normal());
const braced = () => sim().assess('fortress_f', BRACED_G);

askQuestion({
  controls: '.fx-view-col > .fx-controls', below: 'what gives way',
  steps: [
    { ...FICTION, say: 'This is the ship at its normal push. Green means that a part has no trouble.', show: () => sim().set('wsi', normal() * 0.8) },
    { ...FICTION, go: 'Push harder', say: 'A stronger engine makes more heat. The radiators, now red, cannot get rid of it any more.', show: () => sim().set('wsi', TOO_HOT_G, true) },
    { ...FICTION, go: 'Push harder still', say: () => `At ${timesHarder(TOO_WEAK_G)} times the normal push the long beams bend too. They have to push all the heavy tanks in front of them.`, show: () => sim().set('wsi', TOO_WEAK_G, true) },
    { ...FICTION, ask: 'What if the frame is braced?', go: 'Brace the frame',
      say: () => `New braces through the whole ship hold ${timesHarder(BRACED_G)} times the normal push. But the extra fuel for it lasts only ${Math.round(braced().reaction.reserve_min)} minutes.`, show: () => sim().set('fortress_f', BRACED_G) },
    { ...FICTION, say: 'A stronger engine first overheats the radiators and then bends the long beams, so an engine alone is not enough.', show: () => sim().set('wsi', TOO_WEAK_G, true) },
  ],
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
});
until(() => sim()?.look, Infinity).then(({ look } = sim()) => {
  const names = partNames(picture);
  look.named(names.place);
  viewMenu(picture, { whole: look.whole, close: look.close, drag: look.drag(), names: names.button, reset: look.whole });
});
