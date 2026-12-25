const TANK_CONTENTS = { H2: 'Hydrogen', D2: 'Deuterium', He3: 'Helium-3' };
const TANK_ID = /^Fuel_Tank_([OI])(\d+)_(\w+)$/;

export function partName(componentId = '') {
  const tank = TANK_ID.exec(componentId);
  if (!tank) return null;
  const [, ring, number, species] = tank;
  return `${TANK_CONTENTS[species]} tank ${number}${ring === 'I' ? ' (inner ring)' : ''}`;
}
