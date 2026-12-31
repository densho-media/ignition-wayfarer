// One set of controls for every 3D view: drag turns, right drag or two fingers move, wheel or pinch zooms, a double click goes to a spot,
// arrow keys turn, Shift with an arrow key moves, + and - zoom, Esc lets go, Home shows the whole subject. The page supplies the subject.
const TURN_STEP_RAD = Math.PI / 30;
const MOVE_STEP_OF_VIEW = 0.08;
const ZOOM_STEP = 1.15;
const SURFACE_CLEARANCE_M = 0.5;
const SAME_SPOT_PX = 24;
const TAP_MOVE_PX = 8;
const TAP_MS = 500;
const SECOND_TAP_MS = 400;
const FLIGHT_MS = 700;
const SAME_APPROACH_MS = 600;
const SAME_APPROACH_PX = 4;
const ARROWS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

export function showHelp(element, { pick = false } = {}) {
  const line = (kind, words) => Object.assign(document.createElement('span'), { className: kind, textContent: words.filter(Boolean).join(' · ') });
  element.replaceChildren(
    line('fine', ['Drag to turn', 'right-drag to move', 'scroll to zoom', pick && 'click a part']),
    line('coarse', ['Drag to turn', 'two fingers to move and zoom', pick && 'tap a part']));
}

// A picture split into two panes with one camera: side by side, or one above the other on an upright phone.
export function paneUnder(canvas, isSplit, x, y) {
  const whole = canvas.getBoundingClientRect();
  if (!isSplit) return whole;
  const stacked = matchMedia('(max-width: 760px)').matches && whole.height > whole.width * 0.8;
  const width = stacked ? whole.width : whole.width / 2, height = stacked ? whole.height / 2 : whole.height;
  return new DOMRect(whole.left + (!stacked && x > whole.left + width ? width : 0), whole.top + (stacked && y > whole.top + height ? height : 0), width, height);
}

export function createViewControls({
  THREE, camera, controls, canvas, bounds, whole, letGo = () => {}, goTo = null, surfaceAt = null, changed = () => {},
  keysOn = canvas, wheelNeedsFocus = false, meshes = () => [], paneAt = () => canvas.getBoundingClientRect(),
}) {
  goTo ??= flyToMesh;
  let nearest = controls.minDistance;
  let approach = null;
  controls.enablePan = true;
  if (canvas.tabIndex < 0) canvas.tabIndex = 0;
  controls.screenSpacePanning = true;

  function applyNow() {
    const damping = controls.enableDamping;
    controls.enableDamping = false;
    controls.update();
    controls.enableDamping = damping;
    changed();
  }

  function keepTargetInside() {
    const box = bounds();
    if (!box || box.isEmpty()) return;
    const shift = box.clampPoint(controls.target, new THREE.Vector3()).sub(controls.target);
    if (shift.lengthSq() < 1e-12) return;
    controls.target.add(shift);
    camera.position.add(shift);
    camera.updateMatrixWorld();
  }
  controls.addEventListener('change', keepTargetInside);

  function turn(azimuthRad, polarRad) {
    const around = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target).applyQuaternion(controls._quat));
    around.theta += azimuthRad;
    around.phi = THREE.MathUtils.clamp(around.phi + polarRad, 0.01, Math.PI - 0.01);
    camera.position.setFromSpherical(around).applyQuaternion(controls._quatInverse).add(controls.target);
    applyNow();
  }

  function visibleHeight() {
    if (camera.isOrthographicCamera) return (camera.top - camera.bottom) / camera.zoom;
    return 2 * camera.position.distanceTo(controls.target) * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
  }

  function move(right, down) {
    const step = MOVE_STEP_OF_VIEW * visibleHeight();
    const shift = new THREE.Vector3(right * step, -down * step, 0).applyQuaternion(camera.quaternion);
    controls.target.add(shift);
    camera.position.add(shift);
    applyNow();
  }

  function zoom(factor) {
    if (camera.isOrthographicCamera) {
      camera.zoom = THREE.MathUtils.clamp(camera.zoom / factor, controls.minZoom, controls.maxZoom);
      camera.updateProjectionMatrix();
    } else {
      const reach = camera.position.clone().sub(controls.target);
      reach.setLength(THREE.MathUtils.clamp(reach.length() * factor, nearest, controls.maxDistance));
      camera.position.copy(controls.target).add(reach);
    }
    applyNow();
  }

  function setMode(mode) {
    const moves = mode === 'move';
    controls.mouseButtons.LEFT = moves ? THREE.MOUSE.PAN : THREE.MOUSE.ROTATE;
    controls.mouseButtons.RIGHT = moves ? THREE.MOUSE.ROTATE : THREE.MOUSE.PAN;
    controls.touches.ONE = moves ? THREE.TOUCH.PAN : THREE.TOUCH.ROTATE;
  }

  function modeButtons() {
    const group = document.createElement('span');
    group.className = 'view-modes';
    group.setAttribute('role', 'group');
    group.setAttribute('aria-label', 'What a drag does');
    const buttons = [['turn', 'Turn'], ['move', 'Move']].map(([mode, name]) => {
      const button = Object.assign(document.createElement('button'), { type: 'button', textContent: name, title: `A drag ${mode}s the view` });
      button.dataset.mode = mode;
      const icon = document.querySelector(`template[data-icon-of="${mode}"]`);
      if (icon) button.prepend(icon.content.cloneNode(true));
      button.setAttribute('aria-pressed', String(mode === 'turn'));
      button.addEventListener('click', () => {
        setMode(mode);
        for (const b of buttons) b.setAttribute('aria-pressed', String(b === button));
      });
      return button;
    });
    group.append(...buttons);
    return group;
  }

  // The row a simulation page puts under its picture: what a drag does, the way back to the whole subject, and the help line.
  function controlRow(options) {
    const row = Object.assign(document.createElement('div'), { className: 'view-bar' });
    const reset = Object.assign(document.createElement('button'), { type: 'button', textContent: 'Reset', title: 'Show the whole again (Home)' });
    reset.dataset.view = 'reset';
    reset.addEventListener('click', () => { cancelFlight(); whole(); changed(); });
    const help = document.createElement('p');
    showHelp(help, options);
    row.append(modeButtons(), reset, help);
    return row;
  }

  let flight = 0;
  function cancelFlight() {
    cancelAnimationFrame(flight);
    flight = 0;
  }
  controls.addEventListener('start', cancelFlight);

  // Glides to the spot a double click met, from the same side, twice as close.
  function flyToMesh(ray) {
    const caster = new THREE.Raycaster(ray.origin, ray.direction, 0, Infinity);
    const [hit] = caster.intersectObjects(meshes(), true).filter(({ object }) => object.visible && object.isMesh);
    if (!hit) return;
    const from = { target: controls.target.clone(), eye: camera.position.clone(), zoom: camera.zoom };
    const offset = from.eye.clone().sub(from.target);
    const close = camera.isOrthographicCamera ? 1 : Math.max(controls.minDistance / offset.length(), 0.5);
    const to = { target: hit.point.clone(), eye: hit.point.clone().addScaledVector(offset, close),
                 zoom: camera.isOrthographicCamera ? Math.min(controls.maxZoom, camera.zoom * 2) : camera.zoom };
    const durationMs = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : FLIGHT_MS;
    const startedAt = performance.now();
    cancelFlight();
    const step = now => {
      const share = Math.min(1, Math.max(0, now - startedAt) / durationMs), eased = share * share * (3 - 2 * share);
      controls.target.lerpVectors(from.target, to.target, eased);
      camera.position.lerpVectors(from.eye, to.eye, eased);
      camera.zoom = from.zoom + (to.zoom - from.zoom) * eased;
      if (camera.isOrthographicCamera) camera.updateProjectionMatrix();
      applyNow();
      flight = share < 1 ? requestAnimationFrame(step) : 0;
    };
    flight = requestAnimationFrame(step);
  }

  function actionFor({ key, shiftKey }) {
    const arrow = ARROWS[key];
    if (arrow) return () => shiftKey ? move(...arrow) : turn(arrow[0] * TURN_STEP_RAD, arrow[1] * TURN_STEP_RAD);
    if (key === '+' || key === '=') return () => zoom(1 / ZOOM_STEP);
    if (key === '-') return () => zoom(ZOOM_STEP);
    return null;
  }

  function onKey(event) {
    if (!controls.enabled || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.target.closest?.('input, select, textarea, [role="tablist"], .panel')) return;
    if (event.key === 'Escape') { letGo(); return; }
    if (event.key === 'Home') { event.preventDefault(); cancelFlight(); whole(); return; }
    const act = actionFor(event);
    if (!act) return;
    event.preventDefault();
    approach = null;
    controls.dispatchEvent({ type: 'start' });
    act();
    controls.dispatchEvent({ type: 'end' });
  }
  keysOn.addEventListener('keydown', onKey);

  // A zoom toward the pointer stops just outside the surface under it, and the view then turns around that surface.
  function surfaceUnder(x, y) {
    const now = performance.now();
    if (approach && now - approach.at < SAME_APPROACH_MS && Math.hypot(x - approach.x, y - approach.y) < SAME_APPROACH_PX) {
      approach.at = now;
      return approach.point;
    }
    approach = { x, y, at: now, point: surfaceAt(x, y) };
    if (approach.point) {
      const forward = camera.getWorldDirection(new THREE.Vector3());
      const facing = camera.position.clone().addScaledVector(forward, approach.point.clone().sub(camera.position).dot(forward));
      if (bounds()?.containsPoint(facing)) controls.target.copy(facing);
    }
    return approach.point;
  }

  function limitApproach(point) {
    const reach = camera.position.distanceTo(controls.target);
    const free = point ? Math.max(0, camera.position.distanceTo(point) - SURFACE_CLEARANCE_M) : Infinity;
    controls.minDistance = Math.max(nearest, reach - free);
  }

  const fingers = new Map();
  let backingAway = false;
  const canApproach = () => surfaceAt && controls.enabled && controls.zoomToCursor;
  window.addEventListener('wheel', event => {
    if (event.target !== canvas) return;
    if (wheelNeedsFocus) controls.enableZoom = document.activeElement === canvas;
    if (event.deltaY < 0 && canApproach()) limitApproach(surfaceUnder(event.clientX, event.clientY));
    if (event.deltaY > 0 && controls.zoomToCursor) {      // backing away keeps the turning point in the middle
      controls.zoomToCursor = false;
      backingAway = true;
    }
  }, { capture: true, passive: true });
  window.addEventListener('wheel', () => {
    controls.minDistance = nearest;
    if (backingAway) controls.zoomToCursor = true;
    backingAway = false;
    if (wheelNeedsFocus) controls.enableZoom = true;
  }, { passive: true });

  window.addEventListener('pointermove', event => {
    if (!fingers.has(event.pointerId)) return;
    fingers.set(event.pointerId, event);
    if (fingers.size !== 2 || !canApproach()) return;
    approach ??= { point: null };
    if (!approach.pinch) {
      const [a, b] = [...fingers.values()];
      surfaceUnder((a.clientX + b.clientX) / 2, (a.clientY + b.clientY) / 2);
      approach.pinch = true;
    }
    limitApproach(approach.point);
  }, { capture: true, passive: true });
  window.addEventListener('pointermove', () => { if (fingers.size) controls.minDistance = nearest; }, { passive: true });

  // A second tap on the same spot goes to what the first one met: the first may already have moved the view.
  let press = null, lastTap = null, doubled = false;
  canvas.addEventListener('pointerdown', event => {
    approach = null;
    if (event.pointerType === 'touch') fingers.set(event.pointerId, event);
    if (event.button || fingers.size > 1) { press = lastTap = null; return; }
    press = { x: event.clientX, y: event.clientY, at: event.timeStamp, ray: rayThrough(event.clientX, event.clientY) };
  });
  for (const type of ['pointerup', 'pointercancel']) window.addEventListener(type, event => fingers.delete(event.pointerId), true);
  canvas.addEventListener('pointerup', event => {
    const tap = press;
    press = null;
    doubled = false;
    if (!tap || !controls.enabled || event.timeStamp - tap.at > TAP_MS || Math.hypot(event.clientX - tap.x, event.clientY - tap.y) > TAP_MOVE_PX) return;
    const second = lastTap && tap.at - lastTap.at < SECOND_TAP_MS && Math.hypot(tap.x - lastTap.x, tap.y - lastTap.y) < SAME_SPOT_PX;
    const first = lastTap;
    lastTap = second ? null : tap;
    doubled = !!second;
    if (doubled) goTo(first.ray);
  });

  function rayThrough(x, y) {
    const r = paneAt(x, y);
    const caster = new THREE.Raycaster();
    caster.setFromCamera(new THREE.Vector2(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1), camera);
    return caster.ray;
  }

  return {
    modeButtons,
    controlRow,
    cancelFlight,
    wasDoubleTap: () => doubled,
    setNearest(metres) { nearest = controls.minDistance = metres; },
  };
}
