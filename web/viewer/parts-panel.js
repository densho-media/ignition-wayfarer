// The Parts panel: the ship's main systems first, then the subsystems inside the chosen one, then one subsystem to look at closely.
// It draws what is singled out on the ship (`focus`), so the panel and the ship always show the same thing.
import { icon } from './menus.js';

const element = (tag, className, ...content) => {
  const e = Object.assign(document.createElement(tag), { className });
  e.append(...content);
  return e;
};
const cssColor = ([r, g, b]) => `rgb(${[r, g, b].map(v => Math.round(255 * v)).join(',')})`;
const dot = subsystem => {
  const mark = element('i', 'dot');
  mark.style.background = cssColor(subsystem.color);
  mark.setAttribute('aria-hidden', 'true');
  return mark;
};

export function createPartsPanel({ body, catalogue, choose, zoom, toolsFor }) {
  let drawn = null;

  const subsystem = id => catalogue().subsystems.find(s => s.id === id);
  const systemOf = id => catalogue().systems.find(s => s.parts.includes(id));
  const row = (data, onClick, ...content) => {
    const button = element('button', 'part-row', ...content, icon('next'));
    Object.assign(button.dataset, data);
    button.addEventListener('click', onClick);
    return element('li', '', button);
  };
  const backTo = (name, focus) => {
    const button = element('button', 'parts-back', icon('back'), name);
    button.addEventListener('click', () => choose(focus));
    return button;
  };
  const heading = (...content) => Object.assign(element('h2', '', ...content), { tabIndex: -1 });

  function allSystems() {
    const rows = catalogue().systems.map(system => row({ system: system.id }, () => choose({ kind: 'system', id: system.id }), icon(system.icon),
      element('span', 'part-name', system.name, element('span', 'dots', ...system.parts.map(subsystem).filter(Boolean).map(dot)))));
    return [heading('Parts of the ship'), element('p', '', 'The ship has six main systems. Choose one to light it up.'), element('ul', 'part-rows', ...rows)];
  }
  function oneSystem(system) {
    const inside = system.parts.map(subsystem).filter(Boolean);
    const rows = inside.map(s => row({ sid: s.id }, () => choose({ kind: 'subsystem', id: s.id }), dot(s), element('span', 'part-name', s.plain || s.name)));
    return [backTo('All systems', null), heading(icon(system.icon), system.name), element('p', '', system.line),
            element('h3', '', 'Look closer'), element('ul', 'part-rows', ...rows)];
  }
  function oneSubsystem(s) {
    const system = systemOf(s.id);
    const actions = element('div', 'chips actions');
    for (const { name, iconName, open } of toolsFor(s.id)) {
      const button = element('button', 'primary', icon(iconName), name);
      button.addEventListener('click', open);
      actions.append(button);
    }
    const closer = element('button', '', icon('zoom'), 'Zoom to it');
    closer.addEventListener('click', zoom);
    actions.append(closer);
    const pages = element('p', 'pick-ways', ...(s.pages || []).map(({ label, href }) => Object.assign(document.createElement('a'), { href: `../${href}`, textContent: label })));
    pages.hidden = !pages.childElementCount;
    return [backTo(system?.name ?? 'All systems', system ? { kind: 'system', id: system.id } : null), heading(dot(s), s.plain || s.name),
            element('p', '', s.line || ''), actions, pages];
  }

  return {
    render(focus) {
      if (!catalogue()) { body.replaceChildren(heading('Parts of the ship'), element('p', 'note', 'Loading the systems…')); drawn = null; return; }
      const level = focus && ['system', 'subsystem'].includes(focus.kind) ? `${focus.kind}:${focus.id}` : 'all';
      if (level === drawn) return;
      const hadKeyboard = body.contains(document.activeElement);
      const content = level === 'all' ? allSystems() : focus.kind === 'system' ? oneSystem(catalogue().systems.find(s => s.id === focus.id)) : oneSubsystem(subsystem(focus.id));
      body.replaceChildren(...content);
      body.closest('.panel').scrollTop = 0;
      drawn = level;
      if (hadKeyboard) body.querySelector('h2').focus({ preventScroll: true });
    },
    systemOf,
  };
}
