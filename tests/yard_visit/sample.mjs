// Stand-in places for the isolated Luna Yard visit checks and preview (#178). Only the ship's outline and its boarding port follow the
// approved model (viewer axes: +x bow, +y dorsal); every other position is a sample, not canon.
const box = (x0, x1, y0, y1, z0, z1) => ({ min: [x0, y0, z0], max: [x1, y1, z1] });
const volume = (id, ...b) => ({ id, ...box(...b) });

const MOON = {
  surface: { trainee: [0, 0, 60], liftBase: [0, 0, 0], climber: t => [0, 8 + 110 * t, 0], floor: 0 },
  lift: { window: t => [4, 2000 + 60000 * t, 6], outlook: t => [0, -20000, -(90000 + 260000 * t)] },
  harbor: { transfer: box(-25, 25, -10, 10, -8, 8), dock: { position: [60, 0, 12], outward: [0, 0, 1] },
    volumes: [volume('cargo_arm', -30, 30, -14, 14, -12, 12)] },
};

export const SAMPLES = {
  wayfarer: { ...MOON, yard: {
    ship: box(-210, 181, -45, 45, -45, 45), envelope: box(-235, 200, -62, 62, -62, 62),
    berth: { position: [40, 30, 74], outward: [0, 0, 1] },
    fabrication: box(-210, -170, -14, 14, 70, 92), handling: box(-110, -70, -12, 12, 66, 88), inspection: box(-30, -8, -8, 8, 66, 82),
    installation: { ...box(175.4, 177.4, 8.5, 31.3, -27.7, -6.5), outward: [-1, 0, 0] },
    airlock: { position: [131.65, -1.55, 5.77], outward: [0, -0.2588, 0.9659] },
    solids: [box(177.4, 181, -44, 44, -44, 44)],
    volumes: [volume('fabrication', -216, -164, -18, 18, 66, 96), volume('handling', -116, -64, -16, 16, 62, 92), volume('inspection', -34, -4, -12, 12, 62, 86)] } },
  // A short, fat ship seen from above, its fabrication cell behind another work volume and its airlock boxed in.
  crowded: { ...MOON, yard: {
    ship: box(-40, 40, -18, 18, -18, 18), envelope: box(-52, 52, -30, 30, -30, 30), outward: [0, 1, 0],
    berth: { position: [30, 34, 20], outward: [0, 1, 0] },
    fabrication: box(-44, -28, 32, 42, -10, 10), handling: box(-20, -6, 32, 42, -10, 10), inspection: box(2, 10, 32, 40, -8, 8),
    installation: { ...box(-2, 6, 18, 20, -14, -6), outward: [0, 1, 0] },
    airlock: { position: [36, 4, 0], outward: [0, 1, 0] },
    volumes: [volume('gantry_over_fabrication', -60, -24, 50, 56, -40, 40), volume('handling', -22, -4, 31, 44, -12, 12), volume('airlock_crane', 24, 48, 24, 30, -12, 12)] } },
};
