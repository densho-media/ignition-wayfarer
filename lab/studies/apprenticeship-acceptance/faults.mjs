import { flag, openPhone, option } from './phone.mjs';

const base = option('base'), fault = option('fault');
const phone = await openPhone({ base, shape: option('shape', 'portrait'), reducedMotion: flag('reduced-motion'), folder: option('out') });
const { page, context, wait, until, press, scene, picture } = phone;
const seen = {};
const EVA_PACK = /exterior.*\.pck|eva.*\.pck/;
page.on('dialog', dialog => { seen.browser_alert = dialog.message(); dialog.dismiss(); });

const status = () => page.evaluate(() => ({ shown: !document.getElementById('status').hidden, text: document.getElementById('detail').textContent,
  button: document.getElementById('retry').hidden ? null : document.getElementById('retry').textContent, state: window.wayfarerPlay?.state }));
const running = () => until('the running game', async () => (await status()).state === 'running', 200);
async function walk() {
  await phone.openGame('#interior');
  await scene('excursion');
  await phone.answerWelcome();
  await wait(1500);
}
const throttle = (latency, bitsPerS) => phone.devtools.send('Network.enable').then(() => phone.devtools.send('Network.emulateNetworkConditions',
  { offline: false, latency, downloadThroughput: bitsPerS / 8, uploadThroughput: -1 }));

const faults = {
  async offline_start() {
    await page.goto(base + 'interior/');
    await page.waitForLoadState('networkidle');
    await context.setOffline(true);
    await page.locator('#start').tap();
    await wait(2500);
    seen.said = await page.locator('#size').textContent();
    await picture('offline');
    await context.setOffline(false);
    await page.locator('#start').tap();
    await page.waitForURL(/play\//);
  },
  async slow_and_back() {
    await throttle(300, 10e6);
    await page.goto(base + 'interior/');
    await wait(3000);
    await page.locator('#start').tap();
    await page.waitForURL(/play\//);
    await wait(4000);
    seen.said = (await status()).text;
    await picture('slow_loading');
    await page.goBack();
    await until('the start page', () => page.evaluate(() => location.pathname.endsWith('/interior/')), 20);
    await throttle(0, -8);
    await page.locator('#start').tap();
    await page.waitForURL(/play\//);
    await running();
  },
  async engine_cut() {
    await page.route(/\.pck$/, route => route.abort());
    await phone.openGame('#interior');
    await until('the message', async () => (await status()).state === 'failed', 60);
    seen.message = await status();
    await picture('engine_cut');
    await page.unroute(/\.pck$/);
    await page.locator('#retry').tap();
    await running();
  },
  async view_cut() {
    await page.route(EVA_PACK, route => route.abort());
    await walk();
    await press('exc.eva');
    await until('the message', async () => (await status()).shown, 60);
    seen.message = await status();
    await picture('view_cut');
    await page.unroute(EVA_PACK);
    await page.locator('#retry').tap();
    await scene('eva_ops', 100);
  },
  async graphics_lost() {
    await walk();
    const before = await phone.shipSession();
    await page.evaluate(() => document.getElementById('canvas').getContext('webgl2').getExtension('WEBGL_lose_context').loseContext());
    await wait(2500);
    seen.message = await status();
    await picture('graphics_lost');
    await page.locator('#retry').tap({ timeout: 10000 });
    await scene('excursion');
    await wait(2500);
    seen.clock_s = [before.clock_s, (await phone.shipSession()).clock_s];
  },
  async double_taps() {
    await walk();
    const changes = [['exc.eva', 3, 'eva_ops'], ['evaops.exit', 2, 'excursion'], ['exc.helm', 3, 'helm'], ['helm.outside', 2, 'eva_ops'], ['evaops.exit', 2, 'excursion'],
      ['exc.helm', 2, 'helm'], ['helm.inside', 3, 'excursion']];
    for (const [id, taps, next] of changes) {
      const [, , rect] = await until('button ' + id, () => phone.button(id), 60);
      await phone.rapidTaps(rect, taps);
      await scene(next, 60);
      await phone.answerWelcome();
      await wait(2500);
    }
    seen.switches = (await phone.shipSession()).switches.map(({ from, to }) => `${from} > ${to}`);
    if (seen.switches.length !== changes.length) throw new Error('a second tap changed the view again');
  },
};

let failure = null;
try {
  await faults[fault]();
} catch (error) {
  failure = String(error).slice(0, 300);
  await picture('failed').catch(() => {});
}
await phone.finish({ fault, failure, ...seen });
process.exitCode = failure ? 1 : 0;
