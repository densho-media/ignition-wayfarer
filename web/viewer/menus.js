// The button column of More views: each group button opens one small menu beside it, and only one menu is open at a time.
export function icon(name) {
  return document.querySelector(`template[data-icon-of="${name}"]`)?.content.cloneNode(true) ?? '';
}

export function createMenus(column) {
  const menus = [...column.querySelectorAll('.tool-menu')].map(menu => ({ menu, toggle: column.querySelector(`[aria-controls="${menu.id}"]`) }));
  const opened = () => menus.find(({ menu }) => !menu.hidden) ?? null;
  function open(wanted) {
    for (const { menu, toggle } of menus) {
      menu.hidden = menu !== wanted;
      toggle.setAttribute('aria-expanded', String(menu === wanted));
    }
  }
  for (const { menu, toggle } of menus) toggle.addEventListener('click', () => open(menu.hidden ? menu : null));

  return {
    close({ refocus = false } = {}) {
      const was = opened();
      open(null);
      if (was && refocus) was.toggle.focus();
      return !!was;
    },
    closeUnusable() {
      const now = opened();
      if (now?.menu.closest('.tool-group').hidden) open(null);
    },
  };
}
