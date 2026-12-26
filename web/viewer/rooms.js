// The three rooms of habitat ring A: where they stand in the ship model, which of them a point lies in, and the way into each on foot.
import * as THREE from 'three';

const PRESSURE_SHELL = 'sector_pressure';
const HEADROOM_M = 2.9, SAME_RING_M = 3;
export const ROOMS = [
  { set: 'berths', sector: 'a1', part: /(^|\.)Bunk_1$/, text: 'Berths' },
  { set: 'workshop', sector: 'a2', part: /(^|\.)Workbench$/, text: 'Workshop and medical' },
  { set: 'garden', sector: 'a3', part: /(^|\.)Mess$/, text: 'Garden and mess' },
];
export const walkInto = sector => `../interior/#interior-room-${sector}`;
export const boxOf = record => record.meshes.reduce((box, mesh) => box.expandByObject(mesh), new THREE.Box3());

export function findRooms({ records, labels }) {
  const shells = records.filter(r => labels[r.id]?.[1] === PRESSURE_SHELL).map(r => ({ r, box: boxOf(r) }));
  const middleOf = ({ box }) => (box.min.x + box.max.x) / 2;
  const ringA = Math.min(...shells.map(middleOf));
  const own = shells.filter(shell => middleOf(shell) - ringA < SAME_RING_M);
  const ring = own.reduce((b, { box }) => b.union(box), new THREE.Box3());
  const half = own[0]?.r.meshes[0].geometry.boundingBox?.max ?? new THREE.Vector3(1.75, 2.98, 0);
  const inside = new THREE.Box3(new THREE.Vector3(-half.x - 0.1, -half.y - 0.1, -0.9), new THREE.Vector3(half.x + 0.1, half.y + 0.1, HEADROOM_M + 0.4));
  const places = ROOMS.flatMap(({ set, sector, part, text }) => {
    const key = records.find(r => part.test(labels[r.id]?.[0] || '') && Math.abs(boxOf(r).getCenter(new THREE.Vector3()).x - ringA) < SAME_RING_M);
    if (!key) return [];
    const frame = key.meshes[0].matrixWorld.clone();
    return [{ set, sector, text, frame, half, inside, intoRoom: frame.clone().invert() }];
  });
  return { ringA, ring, places };
}

export function roomAround(places, record) {
  const centre = boxOf(record).getCenter(new THREE.Vector3());
  return places.find(({ inside, intoRoom }) => inside.containsPoint(centre.clone().applyMatrix4(intoRoom)));
}
