// Words that stay beside a point of the model: `items` are { text, at: Vector3, below, beyond, press }; one with `press` is a button, one with
// `beyond` (a second point) stands LEADER_PX away from `at` in that direction, joined to it by a thin line, `within_m` and `from_m` limit the camera distance it shows at; `holder` is the element that carries them.
import * as THREE from 'three';

const LEADER_PX = 46, EDGE_PX = 8;

export function createCaptions(holder, items) {
  const projected = new THREE.Vector3(), further = new THREE.Vector3();
  const widths = new Map();
  const widthOf = element => { if (!widths.get(element)) widths.set(element, element.offsetWidth); return widths.get(element); };
  const captions = items.map(item => {
    const element = document.createElement(item.press ? 'button' : 'span');
    element.className = 'caption';
    if (item.press) element.addEventListener('click', item.press);
    element.textContent = item.text;
    element.hidden = true;
    const leader = item.beyond ? document.createElement('span') : null;
    if (leader) { leader.className = 'caption-leader'; leader.hidden = true; holder.append(leader); }
    holder.append(element);
    return { ...item, element, leader };
  });
  return {
    remove() { for (const { element, leader } of captions) { element.remove(); leader?.remove(); } },
    show(on) { for (const { element, leader } of captions) { element.hidden = !on; if (leader) leader.hidden = !on; } },
    place(camera, width, height) {
      for (const { at, below, beyond, within_m = Infinity, from_m = 0, element, leader } of captions) {
        const distance = camera.position.distanceTo(at), near = distance < within_m && distance >= from_m;
        projected.copy(at).project(camera);
        const inView = near && projected.z < 1 && Math.abs(projected.x) < 1.05 && Math.abs(projected.y) < 1.05;
        element.style.visibility = inView ? 'visible' : 'hidden';
        const x = (projected.x + 1) / 2 * width, y = (1 - projected.y) / 2 * height;
        if (leader) {
          further.copy(beyond).project(camera);
          const dx = (further.x - projected.x) * width, dy = (projected.y - further.y) * height, away = Math.hypot(dx, dy) || 1;
          const endX = x + LEADER_PX * dx / away, endY = y + LEADER_PX * dy / away;
          leader.style.visibility = element.style.visibility;
          leader.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) rotate(${Math.atan2(dy, dx).toFixed(3)}rad)`;
          const wide = widthOf(element), left = Math.max(EDGE_PX, Math.min(width - wide - EDGE_PX, endX + wide * (dx / away - 1) / 2));
          element.style.transform = `translate(${left.toFixed(1)}px, ${endY.toFixed(1)}px) translate(0, ${(-50 + 50 * dy / away).toFixed(0)}%)`;
          continue;
        }
        element.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(${below ? '-50%, 14px' : '12px, -50%'})`;
      }
    },
  };
}
