import { flag, openPhone, option } from './phone.mjs';

const base = option('base'), only = option('only', 'web,aboard,helm').split(',');
const phone = await openPhone({ base, shape: option('shape', 'portrait'), reducedMotion: flag('reduced-motion'), folder: option('out') });
const { page, wait, until, press, scene, picture } = phone;
const seconds = {}, visited = [];
const settle = () => wait(3500);
const stop = () => page.evaluate(() => window.buildSeq?.visit()?.stop);
const tapNamed = async name => {
  const target = page.getByRole('button', { name, exact: true }).first();
  await target.scrollIntoViewIfNeeded();
  await target.tap();
};
const PICTURED_STOPS = { surface: '03_hand_moon_joined', reveal: '04_yard_first_sight', inspection: '05_hand_inspection', airlock: '06_yard_airlock' };

const parts = {
  async web() {
    await page.goto(base);
    await page.getByText('I want to come aboard').first().scrollIntoViewIfNeeded();
    await picture('01_discover');
    await page.getByText('I want to come aboard').first().tap();
    await until('the visit', stop, 60);
    await wait(1500);
    await picture('02_yard_arrival');
    await tapNamed('Join as a trainee');
    const load = page.getByRole('button', { name: 'Visit Luna Yard in 3D' });
    if (await load.isVisible()) await load.tap();
    await until('the yard in 3D', () => page.evaluate(() => document.querySelector('#build-view').offsetWidth > 100 && !document.querySelector('#cstatus')?.offsetParent));
    for (let i = 0; i < 30 && visited.at(-1) !== 'airlock'; i++) {
      const at = await stop();
      if (!visited.includes(at)) {
        visited.push(at);
        await page.evaluate(() => document.getElementById('stage').scrollIntoView());
        await settle();
        if (PICTURED_STOPS[at]) await picture(PICTURED_STOPS[at]);
      }
      if (at !== 'airlock') await tapNamed('Next stop');
      await wait(300);
    }
    await page.locator('#vscan a.button').tap();
    await page.waitForSelector('#route .route-at');
    await picture('07_start_page');
    await page.goBack();
    await until('the airlock again', async () => await stop() === 'airlock', 60);
    await page.goForward();
    await page.waitForSelector('#route .route-at');
  },
  async aboard() {
    const { width, height } = phone.size;
    await phone.openGame('#interior');
    await scene('excursion');
    await phone.answerWelcome();
    await settle();
    await picture('08_hand_ring');
    await phone.drag([width * 0.75, height * 0.5], [width * 0.5, height * 0.5]);
    await phone.drag([80, height - 90], [80, height - 150], 5000);
    await wait(1500);
    await picture('09_hand_walked');
    await press('exc.map');
    await wait(2500);
    await picture('10_ship_map');
    await press('exc.map');
    await press('exc.eva');
    await scene('eva_ops');
    await phone.answerWelcome();
    await settle();
    await picture('11_ship_outside');
    await press('evaops.go');
    await wait(12000);
    await picture('12_ship_flying');
    await press('evaops.exit');
    await scene('excursion');
    await settle();
    await picture('13_hand_inside_again');
  },
  async helm() {
    await phone.openGame('#helm');
    await scene('helm');
    await wait(1500);
    await picture('14_helm_welcome');
    await phone.answerWelcome();
    await settle();
    await picture('15_orbital_helm');
    await press('helm.clear');
    await wait(2000);
    await picture('16_orbital_clear');
    await press('helm.clear');
    await press('helm.go');
    await wait(2500);
    await picture('17_helm_go_to');
  },
};

let failure = null;
for (const name of only) {
  const began = Date.now();
  try {
    await parts[name]();
    seconds[name] = Math.round((Date.now() - began) / 1000);
  } catch (error) {
    failure = `${name}: ${String(error).slice(0, 300)}`;
    await picture('failed_' + name).catch(() => {});
    break;
  }
}
await phone.finish({ seconds, visited, failure, switches: (await phone.shipSession().catch(() => null))?.switches });
process.exitCode = failure ? 1 : 0;
