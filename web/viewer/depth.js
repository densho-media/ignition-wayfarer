// The depth range of a frame. Close to the ship the logarithmic depth of the renderer holds arm's length and kilometres at once, but every
// fragment writes its own depth, so hidden surfaces are shaded in full. From a distance that takes in the whole ship an ordinary depth
// buffer fitted around it is at least as fine, and hidden surfaces are rejected before they are shaded.
import * as THREE from 'three';

const FITTED = 'FITTED_DEPTH';
for (const chunk of ['logdepthbuf_pars_vertex', 'logdepthbuf_vertex', 'logdepthbuf_pars_fragment', 'logdepthbuf_fragment'])
  THREE.ShaderChunk[chunk] = `#ifndef ${FITTED}\n${THREE.ShaderChunk[chunk]}\n#endif`;

// Far over near. A fitted buffer's step is d²/near, a logarithmic one's d·ln(camera.far), so the fitted step is the finer one everywhere
// up to a ratio of ln(camera.far), about 8 here. The gap between the two keeps a view that rests at the limit from switching to and fro.
export const RATIO = { enter: 6, leave: 7.5 };
// How near the nearest part in the picture may come: the views compared pixel by pixel in motion (#347) begin here.
export const NEAREST_M = { enter: 55, leave: 50 };
const MARGIN = 0.02;

const view = new THREE.Frustum(), clipFromWorld = new THREE.Matrix4(), forward = new THREE.Vector3();
// The near and far of everything in the picture; `parts` are { box, sphere } in the world. Null with a part at or behind the camera.
export function rangeOf(parts, camera) {
  view.setFromProjectionMatrix(clipFromWorld.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  camera.getWorldDirection(forward);
  const { x, y, z } = forward, eye = forward.dot(camera.position);
  let near = Infinity, far = 0;
  for (const { box: { min, max }, sphere } of parts) {
    if (!view.intersectsSphere(sphere)) continue;
    const middle = (x * (min.x + max.x) + y * (min.y + max.y) + z * (min.z + max.z)) / 2 - eye;
    const half = (Math.abs(x) * (max.x - min.x) + Math.abs(y) * (max.y - min.y) + Math.abs(z) * (max.z - min.z)) / 2;
    near = Math.min(near, middle - half);
    far = Math.max(far, middle + half);
  }
  return near > 0 && far > near ? { near: near * (1 - MARGIN), far: far * (1 + MARGIN) } : null;
}

// render(parts): one frame of `scene` with the depth that suits it. `parts` hold everything drawn, or are null where the logarithmic
// depth has to stay. The camera keeps its own near and far outside the frame, so picking, captions and controls never notice.
// Returns whether the picture rests: a page that draws on demand draws one resting frame after a move, which makes the other depth ready.
export function createDepth({ renderer, scene, camera, sky }) {
  let fitted = null, held = null, range = null, preparing = [], switches = 0;
  const prepared = { fitted: new WeakSet(), logarithmic: new WeakSet() };
  const drawnFrom = new THREE.Matrix4(), dressed = new Set();

  function materialsDrawn() {
    const drawn = new Set();
    scene.traverseVisible(o => { if (o.material && o !== sky) for (const m of [].concat(o.material)) drawn.add(m); });
    return drawn;
  }
  function dress(materials, on) {
    for (const m of materials) {
      if ((m.defines?.[FITTED] !== undefined) === on) continue;
      if (on) { m.defines = { ...m.defines, [FITTED]: '' }; dressed.add(m); }
      else { dressed.delete(m); const { [FITTED]: _, ...rest } = m.defines; m.defines = Object.keys(rest).length ? rest : undefined; }
      m.needsUpdate = true;
    }
  }
  const ready = () => { preparing = preparing.filter(p => !p.isReady()); return !preparing.length; };
  // Near content always gets the logarithmic depth at once. The way back waits until its shaders are there and the camera moves, so that
  // a resting picture never changes by itself.
  function choose(parts, materials, still) {
    range = parts && rangeOf(parts, camera);
    if (!range) return false;
    if (held !== null) return held;
    const limit = fitted ? 'leave' : 'enter';
    if (range.near < NEAREST_M[limit] || range.far / range.near > RATIO[limit]) return false;
    return fitted !== false || (!still && ready() && [...materials].every(m => prepared.fitted.has(m)));
  }

  // The shaders of the other depth are compiled beside the frame, so that the switch waits for nothing.
  function prepareOther(materials) {
    const other = fitted ? prepared.logarithmic : prepared.fitted;
    const missing = [...materials].filter(m => !other.has(m));
    if (!missing.length) return;
    const before = new Set(renderer.info.programs);
    dress(materials, !fitted);
    renderer.compile(scene, camera);
    dress(materials, fitted);
    for (const m of missing) other.add(m);
    preparing.push(...renderer.info.programs.filter(p => !before.has(p)));
  }

  function render(parts) {
    camera.updateMatrixWorld();
    const still = camera.matrixWorld.equals(drawnFrom), materials = materialsDrawn();
    drawnFrom.copy(camera.matrixWorld);
    const next = choose(parts, materials, still);
    if (fitted !== null && next !== fitted) switches++;
    fitted = next;
    dress(materials, fitted);
    for (const m of materials) (fitted ? prepared.fitted : prepared.logarithmic).add(m);
    const { near, far } = camera, { renderOrder } = sky ?? {};
    if (fitted) {
      Object.assign(camera, range);
      camera.updateProjectionMatrix();
      if (sky) { sky.renderOrder = -renderOrder; sky.material.depthTest = true; }     // the sky last, only where no ship covers it
    }
    try { renderer.render(scene, camera); } finally {
      if (fitted) {
        Object.assign(camera, { near, far });
        camera.updateProjectionMatrix();
        if (sky) { sky.renderOrder = renderOrder; sky.material.depthTest = false; }
      }
    }
    if (still) prepareOther(materials);
    return still;
  }
  return {
    render,
    letGo() { dress([...dressed], false); fitted = null; },       // every material draws with the renderer's own depth again, for a frame drawn without render()
    hold(value) { held = value; },          // true: fitted, false: logarithmic, null: as the distance asks (checks and comparisons)
    state: () => ({ fitted, switches, ready: ready(), ...(fitted ? range : { near: camera.near, far: camera.far }) }),
  };
}
