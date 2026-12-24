const reveal = () => {
  const id = decodeURIComponent(location.hash.slice(1));
  if (!id) return;
  const moved = [...document.querySelectorAll('[data-anchors]')].find(a => a.dataset.anchors.split(' ').includes(id));
  if (moved) { location.replace(`${moved.href.split('#')[0]}#${id}`); return; }
  const target = document.getElementById(id);
  if (!target) return;
  const own = target.matches('details') ? target : target.querySelector(':scope > details.fold');
  for (let fold = own || target.closest('details'); fold; fold = fold.parentElement.closest('details')) fold.open = true;
  target.scrollIntoView();
};
addEventListener('hashchange', reveal);
reveal();
