// Cut-away of habitat ring A, seen from the stern: the aft face of the ring is not drawn and its three rooms stand open without their aft wall and ceiling.
// The furnished rooms are the files of the Sets page (tools/room_files.py), loaded when the cut-away opens; without them the ship model's own parts stay.
// Everything aft of ring A turns faint, because the radiators, the drive and the Stern Shield stand right in front of it.
// Display only: the meshes stay as exported; the skins wear copies of their materials that carry a clipping plane.
import * as THREE from 'three';
import { createCaptions } from './captions.js';
import { buildPerson } from './scale.js';

const PRESSURE_SHELL = 'sector_pressure';
const SKIN_KINDS = new Set([PRESSURE_SHELL, 'ring_fill', 'ring_frame', 'circulation_corridor', 'sector_interior_overhead', 'crew_vestibule', 'crew_passage']);
const ROOMS = [
  { set: 'berths', sector: 'a1', part: /(^|\.)Bunk_1$/, text: 'Berths' },
  { set: 'workshop', sector: 'a2', part: /(^|\.)Workbench$/, text: 'Workshop and medical' },
  { set: 'garden', sector: 'a3', part: /(^|\.)Mess$/, text: 'Garden and mess' },
];
const ROOM_FILE = set => `../sets/wayfarer-${set}.glb`;
const WALK_IN = sector => `../interior/#interior-room-${sector}`;
const OPEN_GROUPS = ['Wall_Aft', 'Ceiling'];
const SKIN_SHADE = 0.32;                 // the opened skins are drawn darker, so the rooms stand out
const ROOM_DIRECTION = { stern: 0.62, up: 0.76, along: 0.14 };
const VIEW_DIRECTION = [-0.86, 0.3, 0.42];
const HEADROOM_M = 2.9, DOWN_ARROW_M = 1.1, IN_ROOM_M = 45, ARROW_Y_M = 1.9, LABEL_ROOM_M = 4, ROOM_VIEW_M = 4.4;

async function loadRooms(loader) {
  return Promise.all(ROOMS.map(({ set }) => loader.loadAsync(ROOM_FILE(set)).then(gltf => gltf.scene, () => null)));
}

function downArrow() {
  const arrow = new THREE.ArrowHelper(new THREE.Vector3(0, 0, -1), new THREE.Vector3(0, 0, 0.7 + DOWN_ARROW_M), DOWN_ARROW_M, 0x74d7e8, 0.3, 0.18);
  for (const part of [arrow.line, arrow.cone]) { part.material.toneMapped = false; part.material.depthTest = false; part.renderOrder = 4; }
  return arrow;
}

export async function createCutaway({ renderer, scene, loader, records, labels, holder, visit, changed }) {
  const boxOf = r => r.meshes.reduce((b, mesh) => b.expandByObject(mesh), new THREE.Box3());
  const kindOf = r => labels[r.id]?.[1];
  const shells = records.filter(r => kindOf(r) === PRESSURE_SHELL).map(r => ({ r, box: boxOf(r) }));
  const middleOf = ({ box }) => (box.min.x + box.max.x) / 2;
  const ringA = Math.min(...shells.map(middleOf));
  const own = shells.filter(shell => middleOf(shell) - ringA < 3);
  const ring = own.reduce((b, { box }) => b.union(box), new THREE.Box3());
  const plane = new THREE.Plane(new THREE.Vector3(1, 0, 0), -ringA);
  const inner = 0.6 * ring.max.y;

  const files = await loadRooms(loader);
  const furnished = new THREE.Group();
  furnished.name = 'cutaway_rooms';
  furnished.visible = false;
  scene.add(furnished);
  const rooms = ROOMS.map(({ sector, part, text }, i) => {
    const key = records.find(r => part.test(labels[r.id]?.[0] || '') && Math.abs(boxOf(r).getCenter(new THREE.Vector3()).x - ringA) < 3);
    if (!key) return null;
    const frame = key.meshes[0].matrixWorld.clone();
    const at = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(frame);
    const along = v => new THREE.Vector3(...v).transformDirection(frame);
    const half = own[0].r.meshes[0].geometry.boundingBox?.max ?? new THREE.Vector3(1.75, 2.98, 0);
    const inside = new THREE.Box3(new THREE.Vector3(-half.x - 0.1, -half.y - 0.1, -0.9), new THREE.Vector3(half.x + 0.1, half.y + 0.1, HEADROOM_M + 0.4));
    const extent = new THREE.Box3().setFromCenterAndSize(at(0, 0, 0.9), new THREE.Vector3().setScalar(ROOM_VIEW_M));
    if (files[i]) {
      const room = new THREE.Group();
      files[i].children[0].rotation.set(0, 0, 0);
      for (const name of OPEN_GROUPS) { const group = files[i].getObjectByName(name); if (group) group.visible = false; }
      const person = new THREE.Group(), figure = buildPerson(), arrow = downArrow();
      figure.rotation.x = Math.PI / 2;
      person.add(figure);
      person.position.set(-half.x + 0.45, 0, 0);
      arrow.position.set(-half.x, ARROW_Y_M, 0);
      room.add(files[i], person, arrow);
      room.applyMatrix4(frame);
      furnished.add(room);
    }
    const { stern, up, along: side } = ROOM_DIRECTION;
    return { sector, text, furnished: !!files[i], intoRoom: frame.clone().invert(), inside, extent,
             up: along([0, 0, 1]), direction: along([-stern, side, up]), edge: at(-half.x, 0, -0.7), beyond: at(-half.x, 0, -3), arrowTip: at(-half.x, ARROW_Y_M, 0.7) };
  }).filter(Boolean);
  furnished.updateMatrixWorld(true);

  const inFurnishedRoom = centre => rooms.some(room => room.furnished && room.inside.containsPoint(centre.clone().applyMatrix4(room.intoRoom)));
  const skins = new Set(), replaced = new Set(), inFront = new Set();
  for (const r of records) {
    if (!r.meshes.length) continue;
    const kind = kindOf(r), outside = kind === 'production_detail' || kind === 'geometry';
    const b = boxOf(r), centre = b.getCenter(new THREE.Vector3()), size = b.getSize(new THREE.Vector3());
    const reach = Math.max(Math.abs(b.max.y), Math.abs(b.min.y), Math.abs(b.max.z), Math.abs(b.min.z));
    const onRing = b.min.x >= ring.min.x - 1.5 && b.max.x <= ring.max.x + 1.5 && reach > inner;
    if (onRing && Math.max(size.x, size.y, size.z) < 9 && inFurnishedRoom(centre)) replaced.add(r);
    else if (onRing && (SKIN_KINDS.has(kind) || outside)) skins.add(r);
    else if (b.min.x < ring.min.x - 1 || b.max.x < ring.min.x + 1) inFront.add(r);
  }

  const opened = new Map();
  function openMaterial(material) {
    if (Array.isArray(material)) return material.map(openMaterial);
    if (!opened.has(material)) {
      const copy = material.clone();
      copy.onBeforeCompile = material.onBeforeCompile;
      copy.customProgramCacheKey = material.customProgramCacheKey;
      copy.clippingPlanes = [plane];
      copy.color?.multiplyScalar(SKIN_SHADE);
      opened.set(material, copy);
    }
    return opened.get(material);
  }

  const captions = createCaptions(holder, rooms.flatMap(({ sector, text, extent, direction, up, edge, beyond, arrowTip }) => [
    { text, at: edge, beyond, from_m: IN_ROOM_M, press: () => { visit(extent, direction.toArray(), up); changed(); } },
    { text: `${text}: walk inside here`, at: edge, beyond, within_m: IN_ROOM_M, press: () => { location.href = WALK_IN(sector); } },
    { text: 'Down', at: arrowTip, within_m: IN_ROOM_M },
  ]));
  renderer.localClippingEnabled = true;

  return {
    direction: VIEW_DIRECTION,
    box: ring.clone().expandByScalar(LABEL_ROOM_M),
    rooms, captions,
    show(on) { furnished.visible = on; captions.show(on); },
    material: (r, material) => skins.has(r) ? openMaterial(material) : material,
    cutsAway: (r, point) => replaced.has(r) || skins.has(r) && plane.distanceToPoint(point) < 0,
    isInFront: r => inFront.has(r),
    isReplaced: r => replaced.has(r),
  };
}
