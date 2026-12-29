// Which side meets the dust? The steps of engineering/leading-side/; protection.js draws them from protection.json.
import { askQuestion, until, viewButton, viewMenu } from '../question.js';

const picture = document.getElementById('stage');
const page = () => window.__protection;
const STERN = ['stern', 'armour'];
function pose(state, frame = 'ship', missing = []) {
  page().plainly(true);
  page().view('baseline');
  for (const part of page().parts) page().layer(part, !missing.includes(part));
  page().frame(frame);
  page().select(state);
}
const grains = count => Math.round(count).toLocaleString('en-US');

askQuestion({
  steps: [
    { say: 'The ship speeds up with its bow in front. It flies into the dust, so the bow meets all of it.', show: () => pose('ACCELERATION') },
    { say: 'Thin front layers fly ahead of the Bow Shield. A grain bursts on them, and the shield takes the rest.', show: () => pose('COAST', 'bow') },
    { say: 'To slow down, the ship turns around. For a few minutes its long side faces the dust, with nothing in front of it.', show: () => pose('FLIP') },
    { say: 'Then the engines fly first and push against the flight. Now the Stern Shield and the Engine Armour take the dust.', show: () => pose('BRAKING') },
    { ask: 'What if the ship gets stuck while turning?', go: 'Stop the turn',
      say: () => `Then the bare side stays in the dust. About ${grains(page().data.exposure.flip_per_hour.reference)} grains break through every hour.`,
      show: () => { pose('FLIP', 'ship', ['front', 'net', 'eye', 'lance']); }, facts: () => [['Break through', `about ${grains(page().data.exposure.flip_per_hour.reference)} an hour`]] },
    { ask: 'What if the engines had no shield?', go: 'Take it off',
      say: () => `Then about ${grains(page().data.exposure.reference.stern_disc + page().data.exposure.reference.engine_fronts)} grains break into the stern on one flight. With the shield it is far less than one, apart from the open engine exits.`,
      show: () => pose('BRAKING', 'stern', STERN) },
    { say: 'So the ship needs a shield at both ends, and it must turn quickly in between.', show: () => pose('COAST') },
  ],
  open: () => until(() => page()?.ready),
  opensAtOnce: true,
  lab: () => page()?.plainly(false),
});

until(() => page()?.ready).then(() => {
  const names = viewButton('Names', button => { const on = button.getAttribute('aria-pressed') !== 'true'; button.setAttribute('aria-pressed', String(on)); page().names(on); }, true);
  viewMenu(picture, { whole: () => page().frame('ship'), more: [viewButton('Close: bow', () => page().frame('bow')), viewButton('Close: stern', () => page().frame('stern'))], names, reset: () => page().frame('ship') });
});
