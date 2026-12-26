// Paired pictures of fixed places in the site and the game, EMU+SW: node stills.mjs <site> <folder> [names,...]
import fs from 'node:fs'; import path from 'node:path';
import { open, sleep } from './lib.mjs';
const [site, folder, only] = process.argv.slice(2); fs.mkdirSync(folder, { recursive: true });
const pick = name => !only || only.split(',').includes(name), notes = {};
const GAME = { habitat: ['interior-room-a1', 'interior'], corridor: ['interior', 'interior'], trunk: ['interior-shift', 'interior'], suit: ['exterior-hatch', 'exterior'], tour: ['exterior', 'exterior'], helm: ['helm', 'helm'] };
const VIEWER = { brow: [[172.5, 9.6, 0.4], [177.5, 9.4, 0]], brow_ship: [[150, 45, 60], [175, 25, 10]], shield: [[230, 25, 60], [180, 0, 0]], radiator: [[-10, 45, 60], [-60, 25, 0]], ship: [[0, 120, 520], [0, 0, 0]], engine: [[-240, 30, 50], [-185, 0, 0]] };
for (const [name, [hash]] of Object.entries(GAME)) if (pick(name)) {
  const g = await open({ site, args: ['--graphics=high'], ledger: false });
  try { await g.go(hash); await g.welcomed(); await sleep(9000); await g.shot(path.join(folder, name + '.png')); notes[name] = { scene: await g.ask(() => window.wayfarerTouch.scene), errors: await g.errors() }; }
  catch (e) { notes[name] = String(e).slice(0, 300); await g.shot(path.join(folder, name + '_failed.png')); }
  await g.close();
}
if (Object.keys(VIEWER).some(pick)) {
  const g = await open({ site, ledger: false });
  await g.page.setViewportSize({ width: 1280, height: 720 });
  for (const [name, [p, t]] of Object.entries(VIEWER)) if (pick(name)) {
    await g.page.goto(g.base + 'viewer/#cam=' + [...p, ...t].join(',')); await g.page.reload();
    try { const load = g.page.getByRole('button', { name: /Load|Open|Start/ }).first(); if (await load.isVisible({ timeout: 3000 }).catch(() => false)) await load.click();
      await g.page.waitForFunction(() => window.wayfarer?.model || window.wayfarer?.records?.length, null, { timeout: 90000 }); await sleep(6000); } catch (e) { notes[name] = String(e).slice(0, 200); }
    await g.shot(path.join(folder, 'v_' + name + '.png'));
  }
  notes.viewer_errors = await g.errors(); notes.viewer_refused = g.refused;
  await g.close();
}
fs.writeFileSync(path.join(folder, 'notes.json'), JSON.stringify(notes, null, 1)); console.log(JSON.stringify(notes).slice(0, 1500));
