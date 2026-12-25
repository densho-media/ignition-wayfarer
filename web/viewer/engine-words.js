// The one word for each engine state, shared by the drive panel, the fuel panel and the running chip.
export const ENGINE_WORDS = { OFF: 'Off', PRE_IGNITION: 'Prepare', IGNITION_PULSE: 'Ignition', SUSTAINED: 'Running', SHUTDOWN: 'Shut down' };

// The fuel state that belongs to each engine state when the engines lead.
export const FUEL_STATE_OF = { OFF: 'STANDBY', PRE_IGNITION: 'PREP', IGNITION_PULSE: 'IGNITION', SUSTAINED: 'ACTIVE', SHUTDOWN: 'SHUTDOWN' };

export const FUEL_WORDS = {
  STANDBY: { name: ENGINE_WORDS.OFF, text: 'The tanks are closed and kept cold. Every feed valve is shut.' },
  PREP: { name: ENGINE_WORDS.PRE_IGNITION, text: 'Helium rinses and cools the hydrogen lines. The tank outlets open; the engine valves stay shut until pressure and temperature are right.' },
  IGNITION: { name: ENGINE_WORDS.IGNITION_PULSE, text: 'A tenth of the full fuel flow goes to the engines. Hydrogen waits, so the burn starts on fuel alone.' },
  FEED: { name: 'Add hydrogen', text: 'The pumps start and hydrogen reaches the four engines at half its full flow.' },
  ACTIVE: { name: ENGINE_WORDS.SUSTAINED, text: 'Full flow: all the fuel, with hydrogen added behind the burn to push the ship.' },
  THROTTLE: { name: 'Change thrust', text: 'The same power with more or less hydrogen: more hydrogen gives more thrust and a slower exhaust. Choose the amount below.' },
  SHUTDOWN: { name: ENGINE_WORDS.SHUTDOWN, text: 'Hydrogen stops first, then the fuel. The valves close and helium clears the lines.' },
  REFUEL: { name: 'Refuel', text: 'A tanker is connected and fills the tanks, one line for each kind of fuel. The engine feed stays closed.' },
};

const STRONGEST_FIRST = ['SUSTAINED', 'IGNITION_PULSE', 'PRE_IGNITION', 'SHUTDOWN', 'OFF'];

export function leadingState(engines) {
  const states = Object.values(engines);
  const name = STRONGEST_FIRST.find(s => states.includes(s)) ?? 'OFF';
  return { name, count: states.filter(s => s === name).length, of: states.length };
}

export const VIEW_WORDS = { h2: 'Hydrogen flow', fab: 'Making fuel pellets' };

const OPEN_END_WORDS = {
  REFUEL: 'The coupling a tanker connects to',
  TARGET: 'Fuel pellets into each engine',
  H2_INJECT: 'Hydrogen into each burn',
  FAB_FILL: 'Filling and freezing the fuel pellets',
};
export function openEndWords(interfaceName) {
  const known = Object.keys(OPEN_END_WORDS).find(k => interfaceName.startsWith(`IF_FPS_${k}`));
  return known ? OPEN_END_WORDS[known] : interfaceName;
}
