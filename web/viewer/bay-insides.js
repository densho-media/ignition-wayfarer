// The insides of the habitat rings' bays: a model file of its own, fetched once, when a visitor comes near a ring or looks into one.
// `insides` is build.json's record of it: { file, rings: { x_m, radius_m, near_m } }.

export function isNearARing({ x, y, z }, { x_m, radius_m, near_m }) {
  return x_m.some(ring => Math.hypot(Math.hypot(y, z) - radius_m, x - ring) < near_m);
}

// Puts the rooms' groups into the ship's groups of the same name.
export function moveIn(rooms, ship) {
  for (const group of [...rooms.children]) {
    const own = ship.children.find(o => o.name === group.name);
    if (own) own.add(...group.children);
    else ship.add(group);
  }
}

// near(position) and ask() fetch the file; take(gltf) then puts it into the page's ship. A failed fetch may be tried again.
export function createInsides({ insides, fetchModel, take }) {
  let asked = null, here = !insides;
  function ask() {
    asked ??= fetchModel(insides.file).then(gltf => { take(gltf); here = true; return true; })
      .catch(error => { console.warn(`The insides of the ring bays could not be loaded: ${error}`); setTimeout(() => { asked = null; }, 5000); return false; });
    return asked;
  }
  return {
    here: () => here,
    ask: () => here ? Promise.resolve(true) : ask(),
    near: position => { if (!here && isNearARing(position, insides.rings)) ask(); },
  };
}
