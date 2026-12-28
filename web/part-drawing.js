// The small drawing of a ship part (tools/part_drawings.py) in the Ship page's side sheet and on engineering/parts/: plays once, then rests as a still.
export function play(holder) {
  holder.classList.remove('play');
  void holder.offsetWidth;
  holder.classList.add('play');
}

function footer(holder) {
  const row = document.createElement('p');
  row.className = 'pd-foot';
  const again = Object.assign(document.createElement('button'), { type: 'button', className: 'pd-again', textContent: 'Play again' });
  again.addEventListener('click', () => play(holder));
  row.append(Object.assign(document.createElement('span'), { textContent: 'Drawing, not to scale' }), again);
  return row;
}

export function showDrawing(holder, drawing) {
  const steps = document.createElement('ol');
  steps.className = 'pd-steps';
  steps.style.setProperty('--steps', drawing.steps.length);
  steps.append(...drawing.steps.map((step, i) => {
    const item = document.createElement('li');
    item.className = 'pd-show';
    item.style.setProperty('--at', `${step.at}s`);
    item.append(Object.assign(document.createElement('b'), { textContent: `${i + 1} ${step.name}` }), Object.assign(document.createElement('span'), { textContent: step.words }));
    return item;
  }));
  holder.innerHTML = drawing.svg;
  holder.append(steps, footer(holder));
  play(holder);
}

export function playWhenSeen(holders) {
  const seen = new IntersectionObserver((entries) => entries.filter((entry) => entry.isIntersecting).forEach(({ target }) => {
    seen.unobserve(target);
    play(target);
  }), { threshold: 0.5 });
  holders.forEach((holder) => {
    holder.append(footer(holder));
    seen.observe(holder);
  });
}
