// Words that stay beside a point of the model: `items` are { text, at: Vector3, below, press }; one with `press` is a button, `holder` is the element that carries them.
import * as THREE from 'three';

export function createCaptions(holder, items) {
  const projected = new THREE.Vector3();
  const captions = items.map(item => {
    const element = document.createElement(item.press ? 'button' : 'span');
    element.className = 'caption';
    if (item.press) element.addEventListener('click', item.press);
    element.textContent = item.text;
    element.hidden = true;
    holder.append(element);
    return { ...item, element };
  });
  return {
    remove() { for (const { element } of captions) element.remove(); },
    show(on) { for (const { element } of captions) element.hidden = !on; },
    place(camera, width, height) {
      for (const { at, below, element } of captions) {
        projected.copy(at).project(camera);
        const inView = projected.z < 1 && Math.abs(projected.x) < 1.05 && Math.abs(projected.y) < 1.05;
        element.style.visibility = inView ? 'visible' : 'hidden';
        const x = (projected.x + 1) / 2 * width, y = (1 - projected.y) / 2 * height;
        element.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(${below ? '-50%, 14px' : '12px, -50%'})`;
      }
    },
  };
}
