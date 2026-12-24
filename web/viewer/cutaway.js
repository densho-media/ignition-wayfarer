// Cut-away of the habitat rings: the half of each ring's skin that faces the bow is not drawn, so the rooms show in place inside the ship.
// Everything ahead of the rings turns faint, because the tank farm and the Bow Shield stand right in front of them.
// Display only: the meshes stay as exported; the skins wear copies of their materials that carry a clipping plane at the ring's mid-plane.
import * as THREE from 'three';
import { createCaptions } from './captions.js';

const PRESSURE_SHELL = 'sector_pressure';
const SKIN_KINDS = new Set([PRESSURE_SHELL, 'ring_fill', 'ring_frame', 'circulation_corridor', 'sector_interior_overhead', 'crew_vestibule', 'crew_passage']);
const ROOMS = [[/(^|\.)Bunk_1$/, 'Berths'], [/(^|\.)Workbench$/, 'Workshop and medical'], [/(^|\.)Mess$/, 'Garden and mess']];
const SKIN_SHADE = 0.32;                 // the opened skins are drawn darker, so the rooms stand out
const ROOM_VIEW_M = 9, ROOM_DIRECTION = [0.93, 0.2, 0.3];
const VIEW_DIRECTION = [0.86, 0.3, 0.42];

export function createCutaway({ renderer, records, labels, holder, visit }) {
  const boxOf = r => r.meshes.reduce((b, mesh) => b.expandByObject(mesh), new THREE.Box3());
  const kindOf = r => labels[r.id]?.[1];
  const rings = [];
  for (const r of records.filter(r => kindOf(r) === PRESSURE_SHELL)) {
    const b = boxOf(r), x = (b.min.x + b.max.x) / 2;
    const ring = rings.find(q => Math.abs(q.middle - x) < 3);
    if (ring) ring.box.union(b); else rings.push({ middle: x, box: b });
  }
  rings.sort((a, b) => b.middle - a.middle);
  const inner = Math.min(...rings.map(({ box }) => 0.6 * box.max.y));
  for (const ring of rings) ring.plane = new THREE.Plane(new THREE.Vector3(-1, 0, 0), ring.middle);

  const ringOf = new Map();
  for (const r of records) {
    const kind = kindOf(r), outside = kind === 'production_detail' || kind === 'geometry';
    if (!SKIN_KINDS.has(kind) && !outside) continue;
    const b = boxOf(r), centre = b.getCenter(new THREE.Vector3());
    const ring = rings.find(q => b.min.x >= q.box.min.x - 1.5 && b.max.x <= q.box.max.x + 1.5);
    const reach = Math.max(Math.abs(b.max.y), Math.abs(b.min.y), Math.abs(b.max.z), Math.abs(b.min.z));
    if (ring && reach > inner && (!outside || Math.abs(centre.x - ring.middle) < 3)) ringOf.set(r, ring);
  }

  const ringFront = Math.max(...rings.map(({ box }) => box.max.x));
  const ahead = new Set(records.filter(r => !ringOf.has(r) && (boxOf(r).max.x > ringFront + 1 || boxOf(r).min.x > ringFront - 1)));

  const opened = new Map();
  function openMaterial(material, ring) {
    if (Array.isArray(material)) return material.map(m => openMaterial(m, ring));
    const key = `${material.uuid}|${ring.middle}`;
    if (!opened.has(key)) {
      const copy = material.clone();
      copy.onBeforeCompile = material.onBeforeCompile;
      copy.customProgramCacheKey = material.customProgramCacheKey;
      copy.clippingPlanes = [ring.plane];
      copy.color?.multiplyScalar(SKIN_SHADE);
      opened.set(key, copy);
    }
    return opened.get(key);
  }

  const front = rings[0];
  const rooms = ROOMS.map(([pattern, text]) => {
    const r = records.find(q => pattern.test(labels[q.id]?.[0] || '') && Math.abs(boxOf(q).getCenter(new THREE.Vector3()).x - front.middle) < 8);
    if (!r) return null;
    const at = boxOf(r).getCenter(new THREE.Vector3());
    const room = new THREE.Box3().setFromCenterAndSize(at, new THREE.Vector3(1, ROOM_VIEW_M, ROOM_VIEW_M));
    return { text, at, below: true, press: () => visit(room, ROOM_DIRECTION) };
  }).filter(Boolean);
  const captions = createCaptions(holder, rooms);
  renderer.localClippingEnabled = true;

  return {
    direction: VIEW_DIRECTION,
    box: rings.reduce((b, ring) => b.union(ring.box), new THREE.Box3()),
    rings, captions,
    material: (r, material) => ringOf.has(r) ? openMaterial(material, ringOf.get(r)) : material,
    cutsAway: (r, point) => ringOf.has(r) && ringOf.get(r).plane.distanceToPoint(point) < 0,
    isAhead: r => ahead.has(r),
  };
}
