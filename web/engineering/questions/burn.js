// What does a hard burn feel like? The steps of engineering/burn/; burn.js runs the body and shows the couch or the chest.
import { askQuestion, partNames, until, viewMenu } from '../question.js';

const sim = () => window.__burn;
const picture = document.getElementById('b-stage');
const minutes = rebuilt => Math.floor(sim().workTime(rebuilt) / 60);
const load = () => sim().RUN.g;
const IN_WORDS = { 6: 'six' };
const heavy = () => IN_WORDS[load()] ?? load();

askQuestion({
  controls: '#b-actions', below: 'body readings and settings',
  steps: [
    { where: 'rings', say: 'The crew lives in these two rings. When the engines push hard, everybody lies down there on a couch.' },
    { go: 'Lie down', say: 'You lie in a couch while the engines push gently. The screen shows how heavy you feel.', show: () => sim().tell({ to: 2, seconds: 2 }) },
    { go: 'Push hard', say: () => `Now you weigh ${heavy()} times as much as on Earth. You can see and think, but you cannot lift your arm.`, show: () => sim().tell({ from: 3, to: 20, seconds: 5 }) },
    { say: () => `Every breath gets harder. After ${minutes()} minutes you are too tired to do your job.`, show: () => sim().tell({ from: 20, to: sim().workTime() + 15, seconds: 7 }) },
    { go: 'Look inside', say: 'This is your chest, lying down. The push presses the back of the lungs shut, so less air gets into your blood.', show: () => sim().tellInside({ load: load() }) },
    { ask: 'What if the body has a Burnmod?', go: 'Add a Burnmod', fiction: true,
      say: 'A Burnmod is living tissue that grows into the body. This one makes the lungs stiff, so the push cannot press them shut.', show: () => sim().tellInside({ load: load(), rebuilt: true }) },
    { go: 'Push hard again', fiction: true, say: () => `The same push, but now you can work for ${minutes(true)} minutes. Then it is the heart that gets tired.`,
      show: () => sim().tell({ from: 20, to: sim().workTime(true) - 30, seconds: 7, rebuilt: true }) },
    { say: 'A hard burn feels like a great weight on your chest, and your breath gives out first.', show: () => { sim().tellInside({ load: load() }); sim().look(true); } },
  ].map(step => ({ ...step, show: step.show && (() => { sim().look(false); step.show(); }) })),
  open: () => until(() => sim()?.ready),
  opensAtOnce: true,
  lab: () => sim().tellFreely(),
});
until(() => sim()?.ready && !sim().failed, Infinity).then(() => {
  const names = partNames(picture);
  sim().named(names.place);
  viewMenu(picture, { whole: () => sim().look(false), close: () => sim().look(true), drag: sim().drag(), names: names.button, reset: () => sim().look(false) });
});
