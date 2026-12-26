// The self-playing measuring visit of issue #144, loaded only with ?phone-test in the address. One tap starts it; it goes through the views
// by the game's own touch buttons, opens the page again between its parts and ends with one text to copy or photograph.
(() => {
  const P = window.wfProbe, KEPT_IN = 'wfPhoneTest';
  const WAY = { interior: { exterior: 'exc.eva', helm: 'exc.helm' }, exterior: { interior: 'evaops.exit' }, helm: { interior: 'helm.inside' } };
  const READY = { interior: 'WF_EXCURSION ready', exterior: 'WF_EVA_OPS ready', helm: 'WF_HELM ready' };
  const NAMES = { interior: 'walk', exterior: 'spacewalk', helm: 'helm' };
  const HOLD_S = +(new URLSearchParams(location.search).get('hold') || 6), SETTLE_S = 1.2, WELCOME_S = 20, EXTRA_WORK_MS = 12, TINY_SCALE = 0.1;
  const LIMITS = [['as it is'], ['tiny picture', () => set('scale', TINY_SCALE)], ['+12 ms work', () => { P.extraWorkMs = EXTRA_WORK_MS; }], ['drawing skipped', () => { P.holdDrawing = true; }], ['as it is again']];
  const SETTINGS = [['as it is'], ['no occlusion', () => set('occlusion', 0)], ['smoothing 2x', () => set('smoothing', 2)], ['smoothing off', () => set('smoothing', 0)], ['smoothing 4x', () => set('smoothing', 4)], ['all parts drawn', () => set('lists', 0)], ['as it is again']];
  const PLAIN = [['as it is'], ['drawing skipped', () => { P.holdDrawing = true; }]];
  const PARTS = [
    { name: 'new', args: ['--with-kept-views'], visit: [['interior', LIMITS], ['exterior', LIMITS], ['interior', []], ['helm', LIMITS], ['interior', PLAIN], ['exterior', PLAIN]],
      ask: 'You are outside. Is the hull even in colour, without grey patches or flicker?' },
    { name: 'before', args: ['--parts=none'], visit: [['interior', PLAIN], ['exterior', PLAIN], ['interior', PLAIN], ['helm', PLAIN], ['interior', []], ['exterior', []]] },
    { name: 'settings', args: ['--graphics=high'], visit: [['interior', SETTINGS], ['exterior', SETTINGS.filter(([name]) => !/occlusion|parts/.test(name))]], ask: 'Did the edges look clearly worse at any time in the last minute?' },
    { name: 'kept picture', args: ['--with-kept-picture'], visit: [['interior', []], ['helm', PLAIN]], ask: 'Drag to turn the view. Does the ship start to turn smoothly?' },
  ];
  const sleep = s => new Promise(go => setTimeout(go, s * 1000));
  const now = () => performance.now();
  const set = (what, value) => window.wayfarerTrial?.(what, value);
  const read = () => { try { return JSON.parse(localStorage.getItem(KEPT_IN)) || null; } catch { return null; } };
  const keep = kept => { try { localStorage.setItem(KEPT_IN, JSON.stringify(kept)); } catch { kept.unkept = true; } };
  let kept = read();
  if (kept?.doing) {
    kept.lines.push(`PAGE DIED during: ${PARTS[kept.part].name}, ${kept.doing}`);
    kept.part++;
    kept.doing = '';
    keep(kept);
  }
  const part = PARTS[Math.min(kept?.part ?? 0, PARTS.length - 1)];
  const hold = new URLSearchParams(location.search).get('hold');
  const args = ['--', '--touch-probe', '--probe', ...(part.args.some(a => a.startsWith('--graphics')) ? [] : ['--graphics=low']), ...part.args];
  history.replaceState(null, '', `${location.pathname}?phone-test${hold ? `&hold=${hold}` : ''}${args.map(a => '&arg=' + a).join('')}#interior`);

  const sheet = document.createElement('div');
  sheet.id = 'phone-test';
  sheet.innerHTML = `<style>#phone-test{position:fixed;inset:0;z-index:99;display:grid;place-content:center;justify-items:center;gap:14px;padding:16px;background:#0b1016;color:#eef2f6;font:17px/1.45 system-ui;text-align:center}
#phone-test[data-small]{inset:0 auto auto 50%;translate:-50%;padding:4px 12px;font-size:13px;pointer-events:none}#phone-test[data-ask]{inset:auto 0 0 0;padding:12px;background:#0b1016d8}#phone-test p{margin:0;max-width:34em}#phone-test button{font:inherit;min-height:44px;padding:12px 26px;border:0;border-radius:8px;background:#f0a12c;color:#101418}
#phone-test pre{margin:0;max-height:66vh;overflow:auto;text-align:left;font:11px/1.35 ui-monospace,monospace;white-space:pre-wrap}</style><p></p><pre hidden></pre><div></div>`;
  const [words, result, buttons] = [sheet.querySelector('p'), sheet.querySelector('pre'), sheet.querySelector('div')];
  const small = text => { sheet.dataset.small = ''; sheet.removeAttribute('data-ask'); words.textContent = text; buttons.replaceChildren(); };
  const choose = (text, labels, overThePicture = false) => new Promise(chosen => {
    delete sheet.dataset.small;
    sheet.toggleAttribute('data-ask', overThePicture);
    words.textContent = text;
    buttons.replaceChildren(...labels.map(label => { const b = document.createElement('button'); b.textContent = label; b.style.margin = '0 6px'; b.onclick = () => chosen(label); return b; }));
  });
  async function until(find, seconds, what) {
    for (const end = now() + seconds * 1000; now() < end; await sleep(0.05)) { const got = find(); if (got) return got; }
    throw new Error('waited in vain for ' + what);
  }
  const say = line => { kept.lines.push(line); keep(kept); };
  const doing = what => { kept.doing = what; keep(kept); small(`Part ${kept.part + 1} of ${PARTS.length}: ${what}`); };

  async function welcomed() {
    for (const end = now() + WELCOME_S * 1000; now() < end && !window.wayfarerTouch?.buttons.length; await sleep(1.2)) {
      const start = P.panel('Start');
      if (start) P.tap(start);
    }
  }
  const ms = v => v == null ? '-' : v.toFixed(v < 100 ? 1 : 0);
  async function measure(place, tests) {
    const got = {};
    for (const [name, change] of tests) {
      doing(`${NAMES[place]}, ${name}`);
      change?.();
      await sleep(SETTLE_S);
      const from = now();
      await sleep(HOLD_S);
      const r = got[name] = P.spread(from);
      set('as-it-was', 1);
      set('lists', 1);
      P.extraWorkMs = 0;
      P.holdDrawing = false;
      say(`  ${name}: ${ms(r.gap.p50)} / ${ms(r.gap.p95)} / ${ms(r.gap.longest)} | ${ms(r.step.p50)} | ${r.draws}`);
    }
    if (tests === LIMITS) say(`  >> ${NAMES[place]}, limited by: ${verdict(got)}`);
  }
  function verdict(got) {
    const gap = name => got[name].gap.p50, plain = Math.min(gap('as it is'), gap('as it is again'));
    const quickest = Math.min(...Object.values(got).map(r => r.gap.p50));
    if (plain - quickest < 0.08 * plain && gap('+12 ms work') < plain + 0.3 * EXTRA_WORK_MS) return 'NOTHING, it runs at the display\'s own pace';
    const main = Math.min(1, got['as it is again'].step.p50 / plain), pixels = Math.max(0, (plain - gap('tiny picture')) / plain);
    const shares = `(main thread busy ${Math.round(main * 100)} % of the time, a tiny picture saves ${Math.round(pixels * 100)} %, 12 ms more work cost ${ms(gap('+12 ms work') - plain)} ms)`;
    return `${main > 0.7 ? 'MAIN THREAD' : pixels > 0.4 ? 'PIXELS' : 'GRAPHICS, NOT ITS PIXELS: number of parts, shadows'} ${shares}`;
  }
  async function change(at, to) {
    doing(`${NAMES[at]} to ${NAMES[to]}`);
    const button = await until(() => P.button(WAY[at][to]), 60, 'the way to the ' + NAMES[to]);
    const programs = P.programs, pressed = now();
    P.tap(button);
    const opened = await until(() => P.said(READY[to], pressed), 120, 'the ' + NAMES[to]);
    P.drag(innerWidth * 0.6, innerHeight * 0.35, 60, 0, 200);
    const handled = await until(() => P.answered.find(a => a[0] > opened)?.[1], 60, 'a touch');
    await sleep(1.5);
    const r = P.spread(pressed);
    say(`${NAMES[at]} > ${NAMES[to]}: first touch ${ms(handled - pressed)}, longest gap ${ms(r.gap.longest)}, longest step ${ms(r.step.longest)}, ${P.programs - programs} shaders`);
    await welcomed();
    await sleep(1.5);
  }
  async function play() {
    say(`== ${part.name.toUpperCase()} (gap p50 / p95 / longest | main thread | draws, ms)`);
    doing('opening');
    const ready = await until(() => P.said(READY.interior), 180, 'the walk');
    await until(() => window.wayfarerTouch?.buttons.length || window.wayfarerTouch?.panel.length, 60, 'the buttons');
    P.drag(innerWidth * 0.6, innerHeight * 0.35, 60, 0, 200);
    const control = await until(() => P.answered.find(a => a[0] > ready)?.[1], 60, 'a touch');
    say(`opened: ready ${ms(ready)}, first touch ${ms(control)}`);
    if (kept.part === 0) say(`chip: ${window.wayfarerTrialState?.chip}, scale ${window.wayfarerTrialState?.scale}, smoothing ${window.wayfarerTrialState?.smoothing}, occlusion ${window.wayfarerTrialState?.occlusion}`);
    await welcomed();
    await sleep(8);
    let at = '';
    for (const [place, tests] of part.visit) {
      if (at) await change(at, place);
      at = place;
      if (tests.length) { say(NAMES[place] + ':'); await measure(place, tests); }
    }
    if (P.errors.length) say('errors: ' + P.errors.slice(0, 3).map(e => e[1].slice(0, 120)).join(' | '));
    if (part.ask) say(`"${part.ask}" ${await choose(part.ask, ['Yes', 'No'], true)}`);
  }
  async function session() {
    if (!kept || kept.part >= PARTS.length) {
      if (kept) await showResult();
      await choose('Phone test of the Wayfarer. Hold the phone sideways, turn low power mode off and tap once. It plays by itself for about 12 minutes; please leave the phone alone until it asks you something.', ['Start']);
      kept = { part: 0, doing: '', lines: [`Wayfarer phone test, ${new Date().toISOString().slice(0, 16)}`, navigator.userAgent, `screen ${innerWidth}x${innerHeight} at ${devicePixelRatio}, page ${location.pathname.split('/').pop()}`] };
      keep(kept);
      if (!kept.unkept) return location.reload();
    }
    navigator.wakeLock?.request('screen').catch(() => {});
    if (innerHeight > innerWidth) { small('Please turn the phone sideways.'); await until(() => innerWidth > innerHeight, 600, 'the phone held sideways'); }
    await play().catch(e => say('STOPPED: ' + e.message));
    kept.part++;
    kept.doing = '';
    keep(kept);
    if (kept.unkept || kept.part >= PARTS.length) return showResult();
    location.reload();
  }
  async function showResult() {
    result.hidden = false;
    result.textContent = kept.lines.join('\n');
    while (await choose('Done, thank you. Copy this text or photograph it.', ['Copy', 'Start again']) === 'Copy')
      await navigator.clipboard?.writeText(result.textContent).catch(() => getSelection().selectAllChildren(result));
    result.hidden = true;
  }
  addEventListener('DOMContentLoaded', () => { document.body.append(sheet); session(); });
})();
