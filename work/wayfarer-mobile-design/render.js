const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const here = __dirname;
const figures = path.join(here, 'figures');
const boardNames = ['discover', 'explore', 'science', 'landscape', 'tokens-states'];
const screenNames = [
  'discover-opening', 'discover-drive', 'discover-habitat', 'discover-handover',
  'explore-rest', 'explore-sheet', 'explore-reach',
  'science-questions', 'science-question', 'science-evidence', 'science-ship-state',
  'landscape-explore', 'landscape-science', 'tokens', 'states',
];
const jpeg = { type: 'jpeg', quality: 84 };

(async () => {
  fs.mkdirSync(figures, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1900, height: 1000 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.join(here, 'study.html'));
  await page.waitForLoadState('networkidle');
  const boards = await page.$$('section.board');
  for (const [i, board] of boards.entries()) {
    await board.screenshot({ ...jpeg, path: path.join(figures, `board-${i + 1}-${boardNames[i]}.jpg`) });
  }
  const phones = await page.$$('.frame > .phone');
  for (const [i, phone] of phones.entries()) {
    const n = String(i + 1).padStart(2, '0');
    await phone.screenshot({ ...jpeg, path: path.join(figures, `${n}-${screenNames[i]}.jpg`) });
  }
  await browser.close();
})();
