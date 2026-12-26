import { flag, openPhone, option } from '../apprenticeship-acceptance/phone.mjs';

const base = option('base');
const phone = await openPhone({ base, shape: option('shape', 'portrait'), reducedMotion: flag('reduced-motion'), folder: option('out') });
const { page, wait, until, press, scene, picture, shipSession, touchLayer, button } = phone;
const timeline = [], began = Date.now(), said = {};
let hatch = '';
const mark = what => { timeline.push([Math.round((Date.now() - began) / 1000), what]); console.log(...timeline.at(-1)); };
const settle = () => wait(2500);
const tap = async (name, within = page) => {
  const target = within.getByRole('button', { name, exact: true }).first();
  await target.scrollIntoViewIfNeeded();
  await target.tap();
};
const stop = () => page.evaluate(() => window.buildSeq?.visit()?.stop);
const trainee = () => page.evaluate(() => JSON.parse(localStorage.getItem('wayfarer-trainee')));
const holding = async () => (await shipSession())?.inspection?.outside?.hold;
const inspected = async step => (await shipSession())?.inspection?.steps?.[step] !== undefined;
const stored = () => page.evaluate(() => JSON.parse(sessionStorage.getItem('wayfarerSession')));
const phaseWord = async () => (await stored())?.flight?.texts?.phase;
const probe = async () => (await touchLayer())?.scene ?? {};
const lit = text => until(`the words "${text}"`, () => page.evaluate(t => document.body.innerText.includes(t), text), 60);

async function withTheTouchProbe() {
  await page.route(/\/play\/walk-[0-9a-f]+\.html$/, route => route.fulfill({ status: 302, headers: { location: route.request().url() + '?arg=--&arg=--touch-probe&arg=--graphics=' + option('graphics', 'low') } }));
}

async function luna() {
  await page.goto(base);
  await picture('01_discover');
  await page.locator('#go-yard').tap();
  await until('the visit', stop, 60);
  await settle();
  await picture('02_moon');
  await tap('Join as a trainee');
  const load = page.getByRole('button', { name: 'Visit Luna Yard in 3D' });
  if (await load.isVisible()) await load.tap();
  await until('the yard in 3D', () => page.evaluate(() => document.querySelector('#build-view').offsetWidth > 100 && !document.querySelector('#cstatus')?.offsetParent));
  mark('the Yard stands in 3D');
  for (let i = 0; i < 40 && await stop() !== 'inspection'; i++) { await tap('Next stop'); await wait(300); }
  await tap('A set with a crack');
  await settle();
  await picture('03_yard_choice');
  for (let i = 0; i < 40 && !await page.getByRole('button', { name: 'Repair it and scan again' }).isVisible(); i++) { await tap('Next stop'); await wait(300); }
  said.held = await page.locator('#vscan').innerText();
  await picture('04_yard_held');
  await tap('Repair it and scan again');
  if (await page.locator('#vplay').innerText().then(t => t.includes('Pause'))) await page.locator('#vplay').tap();
  for (let i = 0; i < 20 && await stop() !== 'airlock'; i++) { await tap('Next stop'); await wait(400); }
  await until('the Yard record', async () => (await trainee()).yard, 20);
  said.witnessed = (await trainee()).yard;
  await picture('05_yard_airlock');
  await page.locator('#vscan a.button').tap();
  await page.waitForSelector('#route .route-at');
  said.start_page = await page.locator('#route').innerText();
  await picture('06_start_page');
  mark('the start page of the shift aboard');
}

async function aboard() {
  await page.getByRole('button', { name: /^First shift/ }).tap();
  await scene('excursion');
  mark('aboard, the first controls');
  await phone.answerWelcome();
  await settle();
  await picture('07_ring_a');
  await press('exc.view');
  await settle();
  await picture('08_other_view');
  await until('the engineer', () => button('exc.ops'), 60);
  said.engineer = [];
  for (const [answer, name] of [['exc.use', '09_lesson'], ['exc.use', '09_lesson_goes_on'], ['exc.ops', '09_lesson_again']]) {
    said.engineer.push((await until('a word for the engineer', () => button(answer), 60))[1]);
    await press(answer);
    await settle();
    await picture(name);
  }
}

async function inspection() {
  await press('exc.eva');
  await scene('eva_ops');
  mark('outside');
  await phone.answerWelcome();
  await until('the way to the fixture', () => button('evaops.go'), 60);
  hatch = await until('the rail beside the hatch', holding, 60);
  await picture('10_outside');
  const offer = { observe: 0 };
  for (const [act, done, limit_s] of [
    ['evaops.go', () => inspected('handrail'), 120],
    ['evaops.drone', async () => (await probe()).active === 'drone', 30],
    ['evaops.dock', async () => (await probe()).docked === false, 30],
    ['evaops.go', () => inspected('observe').then(async seen => seen || (await pressIfOffered('evaops.interact', offer), await inspected('observe'))), 400],
  ]) {
    await press(act);
    await until(`the result of ${act}`, done, limit_s);
    mark(`outside: ${act}`);
  }
  await settle();
  await picture('11_observed');
}
async function speedUp() {
  if ((await button('evaops.fast'))?.[1] === 'Fast time') await press('evaops.fast');
}
async function pressIfOffered(id, offer) {
  await speedUp();
  if (Date.now() - offer.observe < 5000) return;
  offer.observe = Date.now();
  if (await button(id)) await press(id);
}

async function reloaded() {
  const before = (await shipSession()).inspection.steps;
  await page.reload({ waitUntil: 'commit' });
  await scene('eva_ops');
  await phone.answerWelcome();
  await settle();
  const after = (await shipSession()).inspection.steps;
  said.kept_over_reload = Object.keys(before).every(step => step in after);
  if (!said.kept_over_reload) throw new Error('the reload lost steps of the inspection');
  await picture('12_after_reload');
  mark('reloaded outside, the inspection goes on');
}

async function homeward() {
  if ((await probe()).active === 'drone') { await press('evaops.astronaut'); await until('the astronaut', async () => (await probe()).active === 'suit', 30); }
  if (!(await probe()).docked) { await press('evaops.dock'); await until('the drone on the suit', async () => { await speedUp(); return (await probe()).docked; }, 400); }
  mark('the drone is back on the suit');
  await press('evaops.go');
  await until('the astronaut at the hatch', async () => { await speedUp(); return await holding() === hatch; }, 300);
  await press('evaops.exit');
  await scene('excursion');
  await settle();
  await picture('13_inside_again');
  said.inspection = Object.keys((await shipSession()).inspection.steps);
  mark('inside again');
}

async function departure() {
  await press('exc.helm');
  await scene('helm');
  await phone.answerWelcome();
  await settle();
  await picture('14_helm');
  await press('helm.go');
  await settle();
  await picture('15_where_to');
  const set = await until('Set course', () => whereItSays('Set course'), 30).catch(() => null);
  if (!set) throw new Error('no place for Set course');
  await phone.tapRect(set);
  await until('the tow', async () => await phaseWord() === 'TOW', 90);
  mark('tugs pull the ship out');
  await settle();
  await picture('16_tow');
  await press('helm.view');
  await settle();
  await picture('17_tow_other_view');
  await press('helm.skip');
  await until('free flight', async () => { return (await shipSession()).first_shift?.ended_s !== undefined && await phaseWord() !== 'TOW'; }, 90);
  await wait(1500);
  await picture('18_shift_complete');
  said.shift = (await shipSession()).first_shift;
  said.phase = await phaseWord();
  mark('the ship flies free');
}
// The desk draws its buttons itself: three equal ones along the foot of a panel centred in the picture.
async function whereItSays() {
  const { width, height } = phone.size, given = option('set-course');
  const [x, y] = given ? given.split(',').map(Number) : option('shape', 'portrait') === 'portrait' ? [width * 0.2, height * 0.9] : [width * 0.29, height * 0.81];
  return [x - 5, y - 5, 10, 10];
}

async function afterwards() {
  await page.locator('#exit').tap();
  await page.waitForSelector('#route .route-at');
  await lit('First shift complete');
  said.end_page = await page.locator('#route').innerText();
  await picture('19_start_page_after');
  mark('the start page says the shift is complete');
}

let failure = null;
await withTheTouchProbe();
const straightToTheHelm = [luna, aboard, departure, afterwards];
for (const part of flag('straight-to-the-helm') ? straightToTheHelm : [luna, aboard, inspection, reloaded, homeward, departure, afterwards]) {
  try { await part(); } catch (error) {
    failure = `${part.name}: ${String(error).slice(0, 400)}`;
    said.at_failure = { layer: await touchLayer().catch(() => null), session: await shipSession().catch(() => null) };
    await picture('failed_' + part.name).catch(() => {});
    break;
  }
}
await phone.finish({ failure, timeline, ...said });
process.exitCode = failure ? 1 : 0;
