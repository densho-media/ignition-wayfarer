// Every direct way into the game, EMU+SW: node routes.mjs <site> <folder> <names|all> [portrait] [reduced]
import fs from 'node:fs'; import path from 'node:path'; import { open, sleep } from './lib.mjs';
const ALL = ['interior', 'interior-tour', 'interior-excursion', 'interior-shift', 'interior-shared-air', 'interior-borrowed-air', 'interior-dark-bus', 'interior-deadship', 'interior-airflow', 'interior-systems', 'interior-room-a1', 'interior-room-a2', 'interior-room-a3', 'interior-sets', 'interior-assignment-ball', 'interior-assignment-air', 'exterior', 'exterior-tour', 'exterior-walkway', 'exterior-hatch', 'exterior-first-flight', 'exterior-assignment-drone', 'exterior-assignment-fixture', 'helm', 'helm-lookout', 'helm-assignment-burn', 'helm-assignment-return', 'helm-assignment-dust', 'helm-assignment-delay', 'helm-assignment-cooling', 'helm-assignment-sunlight'];
const POSES = { airlock: { on: 'AIRLOCK' } };
const [site, folder, names, shape = 'landscape', reduced] = process.argv.slice(2); fs.mkdirSync(folder, { recursive: true });
const out = {};
for (const name of names === 'all' ? ALL : names.split(',')) {
  const view = name.split('-')[0], g = await open({ site, shape, reduced: !!reduced, ledger: false, start: POSES[name] ? 'interior' : view });
  if (POSES[name]) await g.page.addInitScript(walk => { try { if (!sessionStorage.wayfarerSession) sessionStorage.wayfarerSession = JSON.stringify({ schema: 1, clock_s: 60, walk }); } catch {} }, POSES[name]);
  try { const cold = await g.go(POSES[name] ? 'interior' : name); await g.welcomed(); await sleep(5000); await g.shot(path.join(folder, `r_${name}.png`));
    out[name] = { ok: true, ready: cold?.ready, scene: await g.ask(() => window.wayfarerTouch?.scene), hash: await g.ask(() => location.hash) }; }
  catch (e) { out[name] = { ok: false, why: String(e.message).slice(0, 300) }; await g.shot(path.join(folder, `r_${name}_failed.png`)).catch(() => {}); }
  Object.assign(out[name], { errors: await g.errors().catch(() => null), refused: g.refused, missing: g.sent.filter(s => s[1] === 404) });
  console.log(name, JSON.stringify(out[name]).slice(0, 500)); await g.close();
  fs.writeFileSync(path.join(folder, 'routes.json'), JSON.stringify(out, null, 1));
}
