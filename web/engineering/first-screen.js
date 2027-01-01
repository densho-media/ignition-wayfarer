// The first screen of a full lab (docs/WOS.md section 10): the picture and the controls that run it stand on one screen, and a button says
// what lies below when something does.
const PICTURE_GAP_PX = 12, CUE_ROOM_PX = 56, SMALLEST_PICTURE_PX = 170, SCROLLED_PX = 24;
const GOOD_PICTURE_SHARE = 0.6, LARGEST_PHONE_PICTURE_SHARE = 0.55;
const wide = matchMedia('(min-width: 1100px)'), phone = matchMedia('(max-width: 699px)');
const box = element => element.getBoundingClientRect();
const isShown = element => element.checkVisibility({ visibilityProperty: true }) && box(element).height > 0;

/** Height between the ship line and the edge of the screen or the destinations bar at its bottom. */
function workspace() {
  const bar = document.querySelector('.wos-bar'), destinations = document.querySelector('.wos-nav');
  const top = bar ? bar.offsetHeight : 0, below = destinations && box(destinations).top > innerHeight / 2 ? box(destinations).top : innerHeight;
  return { bottom: below, height: below - top };
}

/** A button at the lower edge of `scope` that says `words` while something of `scope` lies below `edge()`. */
function belowCue(scope, className, { words, edge, scrolled, go, elsewhere = () => null }) {
  const cue = document.createElement('button');
  cue.type = 'button'; cue.className = `q-below ${className}`; cue.hidden = true;
  cue.textContent = `More below: ${words}`;
  scope.append(cue);
  cue.addEventListener('click', go);
  return {
    update(active) {
      const other = elsewhere(), limit = edge() - 4;
      cue.hidden = !active || scrolled() || ![...scope.querySelectorAll('*')].some(e => e !== cue && !e.children.length && !other?.contains(e) && box(e).top >= limit && isShown(e));
    },
  };
}

/** Keeps the picture of the lab as large as the screen allows after the controls that belong to it. `controls` names the last thing that has to
    stand on the first screen; what follows it joins while the picture keeps a good size. `below` says what the visitor finds further down. */
export function fitFirstScreen(page, picture, { controls, below }) {
  const panel = page.querySelector('.ign-side');
  const pageCue = below && belowCue(page, 'q-below-page', { words: below, elsewhere: () => wide.matches ? panel : null, edge: () => workspace().bottom, scrolled: () => scrollY > SCROLLED_PX,
    go: () => scrollBy({ top: workspace().height * 0.7, behavior: 'smooth' }) });
  const panelCue = panel && below && belowCue(panel, 'q-below-panel', { words: below, edge: () => box(panel).bottom - 40,
    scrolled: () => panel.scrollTop + panel.clientHeight >= panel.scrollHeight - SCROLLED_PX,
    go: () => panel.scrollBy({ top: panel.clientHeight * 0.7, behavior: 'smooth' }) });
  const inLab = () => page.dataset.mode === 'lab';

  function afterThePicture() {
    const last = [...page.querySelectorAll(controls)].filter(isShown).at(-1), { right, bottom } = box(picture);
    if (!last || box(last).left >= right) return [0];
    const captions = box(last).top >= bottom ? box(picture).height - SMALLEST_PICTURE_PX : 0;
    const ends = [Math.max(0, box(last).bottom - bottom) + captions];
    for (let next = last.nextElementSibling; next; next = next.nextElementSibling) {
      if (isShown(next) && next !== panel) ends.push(Math.max(ends.at(-1), box(next).bottom - bottom + captions));
    }
    return ends;
  }
  function fit() {
    if (!inLab()) return;
    const room = workspace().height - PICTURE_GAP_PX - CUE_ROOM_PX;
    page.classList.add('q-measuring');
    page.classList.toggle('q-fitted', !!controls);
    if (controls) {
      page.style.setProperty('--lab-picture', `${SMALLEST_PICTURE_PX}px`);
      const above = box(picture).top - box(page).top, heights = afterThePicture().map(after => room - above - after);
      const height = phone.matches ? Math.min(heights[0], LARGEST_PHONE_PICTURE_SHARE * room) : heights.findLast(h => h >= GOOD_PICTURE_SHARE * room) ?? heights[0];
      page.style.setProperty('--lab-picture', `${Math.round(Math.max(SMALLEST_PICTURE_PX, height))}px`);
    }
    if (panel) page.style.setProperty('--lab-panel', `${Math.round(room + CUE_ROOM_PX - (box(panel).top - box(page).top))}px`);
    page.classList.remove('q-measuring');
    tell();
  }
  function tell() { pageCue?.update(inLab()); panelCue?.update(inLab() && wide.matches); }

  addEventListener('resize', fit);
  addEventListener('scroll', tell, { passive: true });
  panel?.addEventListener('scroll', tell, { passive: true });
  new ResizeObserver(fit).observe(picture);
  page.addEventListener('click', () => requestAnimationFrame(fit));
  return fit;
}
