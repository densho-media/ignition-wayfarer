// What the systems engineer offers at each checkpoint of the apprenticeship (trainee-state.js): a question, one thing to try, what it
// shows, where to see it on the ship, and the reasoning behind it. Every lesson is optional and none unlocks anything. The engineer has
// no name and no story here. A lesson names the ship part it is about by the IDs of the first look (tools/explore_parts.py) and of the
// model, and takes every number from mentor-facts.json (tools/mentor_facts.py). mentor.js shows them.
import * as P from './mentor-physics.js';

const freeze = o => { Object.values(o).forEach(v => v && typeof v === 'object' && freeze(v)); return Object.freeze(o); };
export const number = (value, digits = 0) => (Math.abs(value) < 0.5 * 10 ** -digits ? 0 : value)
  .toLocaleString('en-GB', { minimumFractionDigits: digits, maximumFractionDigits: digits }).replace('-', '−');

const CRATE_PUSH_N = 100;
const CRATE_PUSH_S = 3;
const SAFE_CRATE_SPEED_M_S = 0.3;
const SECTION_LENGTH_M = 10;
const FIT_LIMIT_M = 0.001;
const LIGHTER_SHARE = 0.9;
const CAR_MASS_KG = 1000;
const CAR_SPEED_M_S = 50 / 3.6;
const DAY_S = 86400;
const MILLION_KM_M = 1e9;
const AIM_TOLERANCE_M = 1e9;
const CLOSE_TO_MARS_KM = 60000;

const droneBraking_m_s2 = f => f.droneBrakingForce_N / f.droneMass_kg;
const weightShare = (f, radius_m, walking_m_s) => P.spinGravity_m_s2(f.ringRate_rpm, radius_m, walking_m_s) / P.spinGravity_m_s2(f.ringRate_rpm, f.floorRadius_m);
const inEarthG = (f, acceleration_m_s2) => acceleration_m_s2 / f.standardGravity_m_s2;
const whichShip = f => `These numbers belong to an earlier flight study: a ship of ${number(f.studyDepartureMass_kg / 1000)} t at departure, ${number(f.flightTime_s / DAY_S)} days to Mars. `
  + `The helm flies today’s ship, ${number(f.departureMass_kg / 1000)} t, and flies faster: about ${number(f.helmFlightTime_s / DAY_S)} days.`;
const grainMass_kg = micrograms_log10 => 10 ** micrograms_log10 * 1e-9;

export const LESSONS = freeze([
  {
    id: 'leaving-the-moon', checkpoint: 'luna', stop: 'surface', topic: 'gravity', part: 'S01', component: 'Brow_Panel_Fixtures_02',
    title: 'Why the ship starts on the Moon',
    prompt: 'The metal of one small bracket on the Bow Shield starts here. How fast would you have to throw it so that it never falls back?',
    control: { label: 'Throwing speed', unit: 'km/s', min: 0.5, max: 4, step: 0.05, start: 1, digits: 2 },
    goal: 'Find the slowest throw that never comes back.',
    measure: (x, f) => ({ height_m: P.throwHeight_m(f.moonGm_m3_s2, f.moonRadius_m, x * 1000), escape_m_s: P.escapeSpeed_m_s(f.moonGm_m3_s2, f.moonRadius_m) }),
    reached: (m, x) => m.height_m === Infinity && x * 1000 - m.escape_m_s < 130,
    answer: f => Math.ceil(P.escapeSpeed_m_s(f.moonGm_m3_s2, f.moonRadius_m) / 50) * 0.05,
    result: m => (m.height_m === Infinity ? 'It leaves the Moon for good.' : `It rises ${number(m.height_m / 1000)} km, then falls back.`),
    learned: f => `From the Moon it takes about ${number(P.escapeSpeed_m_s(f.moonGm_m3_s2, f.moonRadius_m) / 1000, 1)} km/s, from the Earth ${number(P.escapeSpeed_m_s(f.earthGm_m3_s2, f.earthRadius_m) / 1000, 1)} km/s. `
      + `Each kilogram needs ${number((P.escapeSpeed_m_s(f.earthGm_m3_s2, f.earthRadius_m) / P.escapeSpeed_m_s(f.moonGm_m3_s2, f.moonRadius_m)) ** 2)} times less energy here.`,
    onShip: 'Follow this bracket from the lunar surface to the finished ship.',
    why: 'Gravity gets weaker with distance. Throw fast enough and it can no longer turn the bracket round. The Moon is small and light, so that speed is low.',
    maths: 'Escape speed: v = √(2 GM / r). Energy per kilogram: v² / 2.',
    claims: [['phys', 'The Moon’s pull and size are measured. The Moon has almost no air, so nothing slows the bracket.'],
      ['fic', 'Mines and foundries on the Moon belong to the setting. The bracket’s alloy is not chosen yet.']],
    facts: ['moonGm_m3_s2', 'moonRadius_m', 'earthGm_m3_s2', 'earthRadius_m'],
  },
  {
    id: 'riding-the-lift', checkpoint: 'lift', stop: 'lift', topic: 'gravity', part: 'S01', component: 'Brow_Panel_Fixtures_02',
    title: 'Losing weight on the way up',
    prompt: 'Luna Lift climbs a cable instead of burning fuel. Your weight fades as you rise. Where is half of it gone?',
    control: { label: 'Height above the Moon', unit: 'km', min: 0, max: 3000, step: 20, start: 100, digits: 0 },
    goal: 'Find the height at which you weigh half as much as on the ground.',
    measure: (x, f) => ({ share: P.gravityAt_m_s2(f.moonGm_m3_s2, f.moonRadius_m + x * 1000) / P.gravityAt_m_s2(f.moonGm_m3_s2, f.moonRadius_m) }),
    reached: m => Math.abs(m.share - 0.5) < 0.02,
    answer: f => f.moonRadius_m * (Math.SQRT2 - 1) / 1000,
    result: m => `You weigh ${number(m.share * 100)} % of your weight on the lunar ground.`,
    learned: f => `Half your weight is gone at about ${number(f.moonRadius_m * (Math.SQRT2 - 1) / 1000)} km. Weight follows the distance to the Moon’s centre, not to the ground.`,
    onShip: 'See what rides the lift and where it goes next.',
    why: 'Gravity spreads out like light from a lamp: 1.4 times farther from the centre, half as strong. A lift can climb slowly because the cable carries it.',
    maths: 'g(h) = GM / (r + h)². Half of it at h = (√2 − 1) r.',
    claims: [['phys', 'The Moon’s gravity is measured. This leaves out the Earth’s pull and the Moon’s slow turning, both small at these heights.'],
      ['fic', 'Luna Lift is part of the setting. Real studies have proposed lunar elevators; none has been built.'], ['open', 'What one climber can carry is not decided yet.']],
    facts: ['moonGm_m3_s2', 'moonRadius_m'],
    sources: ['https://arxiv.org/abs/1609.00709'],
  },
  {
    id: 'weightless-is-not-massless', checkpoint: 'harbor', stop: 'harbor', topic: 'motion', part: 'S01', component: 'Brow_Panel_Fixtures_02',
    title: 'Weightless, but still heavy to stop',
    prompt: `At Luna Harbor a crate floats. You push it firmly for ${CRATE_PUSH_S} seconds. How heavy may it be so that it still leaves at a careful ${number(SAFE_CRATE_SPEED_M_S, 1)} m/s?`,
    control: { label: 'Mass of the crate', unit: 'kg', min: 100, max: 4000, step: 50, start: 300, digits: 0 },
    goal: `Find the crate that leaves at ${number(SAFE_CRATE_SPEED_M_S, 1)} m/s.`,
    measure: x => ({ speed_m_s: P.speedAfterPush_m_s(CRATE_PUSH_N, CRATE_PUSH_S, x) }),
    reached: m => Math.abs(m.speed_m_s - SAFE_CRATE_SPEED_M_S) < 0.017,
    answer: () => CRATE_PUSH_N * CRATE_PUSH_S / SAFE_CRATE_SPEED_M_S,
    result: m => `It drifts away at ${number(m.speed_m_s, 2)} m/s. Stopping it takes the same push again, ${CRATE_PUSH_S} seconds long.`,
    learned: () => 'Weight is gone, mass is not. A tonne moves slowly when you push it and needs just as much effort to stop. So cargo is moved slowly and caught gently.',
    onShip: 'See the freight that comes through the harbor.',
    why: 'Mass is how hard a thing resists a change of speed. That holds everywhere, with or without weight.',
    maths: 'Speed = force × time / mass.',
    claims: [['phys', 'Newton’s second law.'], ['model', `The push, ${CRATE_PUSH_N} N, is an example: about the weight of a 10 kg bag on Earth.`],
      ['fic', 'Luna Harbor is part of the setting.']],
    facts: [],
  },
  {
    id: 'warm-parts-grow', checkpoint: 'yard', stop: 'qa', topic: 'heat', part: 'S01', component: 'Brow_Panel_Fixtures_02',
    title: 'Measure it at the right temperature',
    prompt: `Two parts meet at the yard, one from the sunny side, one from the shade. How much warmer may a ${SECTION_LENGTH_M} m aluminium section be before it is ${number(FIT_LIMIT_M * 1000)} mm too long?`,
    control: { label: 'Warmer by', unit: '°C', min: 0, max: 40, step: 0.2, start: 30, digits: 1 },
    goal: `Find the difference that makes it ${number(FIT_LIMIT_M * 1000)} mm longer.`,
    measure: (x, f) => ({ longer_m: P.expansion_m(f.aluminiumExpansion_1_K, SECTION_LENGTH_M, x) }),
    reached: m => Math.abs(m.longer_m - FIT_LIMIT_M) < 0.00007,
    answer: f => FIT_LIMIT_M / (f.aluminiumExpansion_1_K * SECTION_LENGTH_M),
    result: m => `The section is ${number(m.longer_m * 1000, 1)} mm longer than its drawing.`,
    learned: () => 'Only about 4 °C. That is why a part is measured and fitted at one agreed temperature, and why long hot parts, such as the radiators, need joints that can slide.',
    onShip: 'See the inspection that decides whether a part may go on the ship.',
    why: 'Warm atoms take a little more room. Over ten metres that little adds up to more than a fitting can hide.',
    maths: 'Extra length = expansion × length × temperature difference.',
    claims: [['phys', 'The expansion of aluminium is measured.'],
      ['model', `Aluminium, ${SECTION_LENGTH_M} m and ${number(FIT_LIMIT_M * 1000)} mm are an example. The yard’s real limits are not written yet.`], ['fic', 'Luna Yard is part of the setting.']],
    facts: ['aluminiumExpansion_1_K'],
  },
  {
    id: 'stopping-the-drone', checkpoint: 'inspection', stop: 'observe', topic: 'drone inspection', part: 'S01', component: 'Brow_Panel_Fixtures_02',
    title: 'Bring the drone in, and stop it',
    prompt: 'Nothing slows a drone in space except its own gas jets. How fast may it come in and still stop at the fixture behind the Bow Shield?',
    control: { label: 'Speed when braking starts', unit: 'm/s', min: 0.1, max: 3, step: 0.05, start: 2.5, digits: 2 },
    goal: f => `The brakes come on ${number(f.inspectionStandoff_m, 1)} m before the fixture. Find the fastest approach that still stops in time.`,
    measure: (x, f) => ({ stopping_m: P.stoppingDistance_m(x, droneBraking_m_s2(f)), room_m: f.inspectionStandoff_m, gas_kg: f.droneMass_kg * x / f.droneGasSpeed_m_s }),
    reached: m => m.stopping_m <= m.room_m && m.stopping_m > 0.8 * m.room_m,
    answer: f => Math.floor(P.fastestStop_m_s(f.inspectionStandoff_m, droneBraking_m_s2(f)) * 20) / 20,
    result: m => (m.stopping_m <= m.room_m ? `It stops after ${number(m.stopping_m, 2)} m and uses ${number(m.gas_kg * 1000)} g of gas.`
      : `It needs ${number(m.stopping_m, 2)} m to stop and hits the fixture.`),
    learned: () => 'Twice the speed needs four times the distance. That is the limit with full jets; in real work you come in far slower, because a late or weak jet must not cost you the drone.',
    onShip: 'Go aboard on your first shift: suit up, release the drone and look at the same fixture behind the Bow Shield.',
    why: 'The jets take away the same speed every second. A faster drone needs more seconds, and covers more ground in each of them.',
    maths: 'Stopping distance = speed² / (2 × braking). Braking = force / mass.',
    claims: [['phys', 'The motion follows Newton’s laws, also in the spacewalk itself.'], ['target', 'The drone’s mass, jets and stand-off are design values of this project.'],
      ['open', 'Real spacewalks from the ship are not cleared yet. This is training.']],
    facts: ['droneMass_kg', 'droneBrakingForce_N', 'droneGasSpeed_m_s', 'inspectionStandoff_m'],
  },
  {
    id: 'spin-makes-weight', checkpoint: 'habitats', stop: 'SECTOR_A1', topic: 'rotation', part: 'S03', component: 'Habitat_Ring_1',
    title: 'Turning makes weight',
    prompt: 'The floor under you moves in a circle and keeps pushing you inward. You feel that push as weight. How fast must the ring turn for half of Earth’s gravity?',
    control: { label: 'Turns per minute', unit: 'rpm', min: 0, max: 8, step: 0.1, start: 1.5, digits: 1 },
    goal: 'Find half of Earth’s gravity at the floor.',
    measure: (x, f) => ({ weight_g: inEarthG(f, P.spinGravity_m_s2(x, f.floorRadius_m)), rim_m_s: P.rimSpeed_m_s(x, f.floorRadius_m) }),
    reached: m => Math.abs(m.weight_g - 0.5) < 0.027,
    answer: f => f.ringRate_rpm,
    result: m => `You feel ${number(m.weight_g, 2)} g. The floor moves at ${number(m.rim_m_s, 1)} m/s.`,
    learned: f => `The ship’s rings turn at ${number(f.ringRate_rpm)} rpm. Twice the rate would give four times the weight, but turning your head could soon make you sick.`,
    onShip: 'Walk the ring and jump: you land a little beside the spot you left.',
    why: 'Your body wants to go straight on. The floor bends your path into a circle, and that takes a steady push.',
    maths: 'Weight = ω² r, with ω the turning rate and r the distance from the axis to the floor.',
    claims: [['phys', 'Spin gravity is ordinary mechanics.'], ['target', 'Ring rate and floor radius are the ship’s design values.'],
      ['open', 'How fast people can turn for months without trouble is not settled. Studies on the ground had few people.']],
    facts: ['ringRate_rpm', 'floorRadius_m', 'standardGravity_m_s2'],
    sources: ['https://ntrs.nasa.gov/citations/20070001008'],
  },
  {
    id: 'walking-changes-weight', checkpoint: 'habitats', stop: 'LAP_A', topic: 'rotation', part: 'S03', component: 'Habitat_Ring_1',
    title: 'Walk against the spin and get lighter',
    prompt: 'The floor carries you round. Walking adds to that speed or takes some away. Can you lose a tenth of your weight just by walking?',
    control: { label: 'Walking speed, minus is against the spin', unit: 'm/s', min: -2.4, max: 2.4, step: 0.1, start: 1, digits: 1 },
    goal: 'Find the walk that takes away a tenth of your weight.',
    measure: (x, f) => ({ share: weightShare(f, f.floorRadius_m, x), weight_g: inEarthG(f, P.spinGravity_m_s2(f.ringRate_rpm, f.floorRadius_m, x)) }),
    reached: m => Math.abs(m.share - LIGHTER_SHARE) < 0.018,
    answer: f => P.rimSpeed_m_s(f.ringRate_rpm, f.floorRadius_m) * (Math.sqrt(LIGHTER_SHARE) - 1),
    result: m => `You feel ${number(m.weight_g, 2)} g, ${number(m.share * 100)} % of your weight standing still.`,
    learned: () => 'A slow walk against the spin is enough. With the spin you get heavier. On Earth this happens too, but far too little to notice.',
    onShip: 'Walk once round ring A, then turn and walk back the other way.',
    why: 'Your weight comes from your whole speed round the axis: the floor’s speed and yours together.',
    maths: 'Weight = (ω r + v)² / r.',
    claims: [['phys', 'Ordinary mechanics in a turning room; the extra part is called the Coriolis effect.'], ['target', 'Ring rate and floor radius are design values.']],
    facts: ['ringRate_rpm', 'floorRadius_m', 'standardGravity_m_s2'],
  },
  {
    id: 'climbing-to-the-axis', checkpoint: 'habitats', stop: 'TUBE_A', topic: 'rotation', part: 'S12', component: 'Crew_Tube_1_1',
    title: 'The ladder that takes your weight away',
    prompt: 'The crew tube leads from the ring’s floor to its axis. Where on the way have you lost half of your weight?',
    control: { label: 'Distance from the axis', unit: 'm', min: 0, max: 28, step: 0.5, start: 28, digits: 1 },
    goal: 'Find the place where half of your weight is left.',
    measure: (x, f) => ({ share: weightShare(f, x, 0), weight_g: inEarthG(f, P.spinGravity_m_s2(f.ringRate_rpm, x)) }),
    reached: m => Math.abs(m.share - 0.5) < 0.02,
    answer: f => f.floorRadius_m / 2,
    result: m => (m.weight_g === 0 ? 'At the axis you float.' : `You feel ${number(m.weight_g, 2)} g, ${number(m.share * 100)} % of your weight at the floor.`),
    learned: () => 'Exactly half way. The Moon’s gravity fades with the square of the distance; here weight simply follows the distance from the axis.',
    onShip: 'Climb ring A’s crew tube into the trunk and feel the rungs get easier.',
    why: 'Closer to the axis you go round in a smaller circle at the same rate, so you move slower and need less push.',
    maths: 'Weight = ω² r: half the radius, half the weight.',
    claims: [['phys', 'Ordinary mechanics.'], ['target', 'Ring rate and floor radius are design values. Even standing, your head is a little lighter than your feet.']],
    facts: ['ringRate_rpm', 'floorRadius_m', 'standardGravity_m_s2'],
  },
  {
    id: 'heat-leaves-as-light', checkpoint: 'experiments', stop: 'fusion', topic: 'heat', part: 'S09', component: 'Radiator_01',
    title: 'Heat can only leave as light',
    prompt: 'No air, no water: the ship loses heat only by glowing. How hot must the radiators be to keep up with the drive?',
    control: { label: 'Radiator temperature', unit: 'K', min: 600, max: 2200, step: 25, start: 1000, digits: 0 },
    goal: 'Find the coolest radiators that still get rid of the drive’s planned heat.',
    measure: (x, f) => ({ radiated_W: P.radiatedHeat_W(f.stefanBoltzmann_W_m2K4, f.radiatorEmissivity, f.radiatorArea_m2, x), needed_W: f.driveHeat_W }),
    reached: m => m.radiated_W >= m.needed_W && m.radiated_W < 1.06 * m.needed_W,
    answer: f => Math.ceil((f.driveHeat_W / P.radiatedHeat_W(f.stefanBoltzmann_W_m2K4, f.radiatorEmissivity, f.radiatorArea_m2, 1)) ** 0.25 / 25) * 25,
    result: m => `They radiate ${number(m.radiated_W / 1e9, 1)} GW. The drive’s planned share is ${number(m.needed_W / 1e9, 1)} GW. ${m.radiated_W >= m.needed_W ? 'They keep up.' : 'The ship heats up.'}`,
    learned: f => `The design runs them at ${number(f.radiatorTemperature_K)} K, bright orange, and keeps the rest for other hot machinery. A little hotter helps a lot: twice the temperature radiates sixteen times the heat.`,
    onShip: 'See where the energy of a fusion burn goes, and how little of it may become heat.',
    why: 'Everything warm gives off light, mostly infrared. Hotter things give off far more of it. Without that glow every radiator would have to be huge.',
    maths: 'Heat = ε σ A T⁴.',
    claims: [['phys', 'The radiation law is measured and exact enough here.'], ['target', 'Temperature, area and the drive’s share of heat are what the design asks for.'],
      ['open', 'Our own engine studies find far more heat than this planned share. That problem is not solved.']],
    facts: ['stefanBoltzmann_W_m2K4', 'radiatorEmissivity', 'radiatorArea_m2', 'radiatorTemperature_K', 'driveHeat_W'],
  },
  {
    id: 'push-or-save', checkpoint: 'experiments', stop: 'fiji-drive', topic: 'propulsion', part: 'S10', component: 'Nozzle_01',
    title: 'Push hard or save propellant',
    prompt: 'The drive has a fixed amount of power. It can throw a lot of gas slowly or a little gas very fast. What does twice the push cost?',
    control: { label: 'Exhaust speed', unit: 'km/s', min: 6000, max: 30000, step: 100, start: 19200, digits: 0 },
    goal: 'Get twice the push of today’s ship with the same power.',
    measure: (x, f) => ({ push: P.thrust_N(f.jetPower_W, x * 1000) / P.thrust_N(f.jetPower_W, f.exhaustSpeed_m_s), propellant_kg: P.propellantFor_kg(f.departureMass_kg, f.cruiseSpeed_m_s, x * 1000),
      start_g: inEarthG(f, P.thrust_N(f.jetPower_W, x * 1000) / f.departureMass_kg) }),
    reached: m => Math.abs(m.push - 2) < 0.03,
    answer: f => f.exhaustSpeed_m_s / 2000,
    result: m => `${number(m.push, 2)} times today’s push, ${number(m.start_g, 2)} g at departure. One burn to 0.016 c uses ${number(m.propellant_kg / 1000)} t of propellant.`,
    learned: f => `Half the exhaust speed gives twice the push but takes ${number(P.propellantFor_kg(f.departureMass_kg, f.cruiseSpeed_m_s, f.exhaustSpeed_m_s / 2) / 1000)} t instead of `
      + `${number(P.propellantFor_kg(f.departureMass_kg, f.cruiseSpeed_m_s, f.exhaustSpeed_m_s) / 1000)} t. A long trip prefers a gentle push and fast exhaust.`,
    onShip: 'Open one of the four engines and see what a harder push asks of it.',
    why: 'Push comes from how much you throw times how fast. Power goes with the square of the speed, so fast exhaust is dear in power and cheap in mass.',
    maths: 'Push = 2 × power / exhaust speed. Propellant = m (1 − e^(−Δv / exhaust speed)).',
    claims: [['phys', 'The rocket equation and conservation of energy.'], ['target', '0.016 c is the ship’s target speed.'],
      ['fic', 'No drive has shown this power or exhaust speed. The ship assumes them. The page about the engine uses an earlier design with slightly different numbers.']],
    facts: ['jetPower_W', 'exhaustSpeed_m_s', 'departureMass_kg', 'cruiseSpeed_m_s', 'standardGravity_m_s2'],
  },
  {
    id: 'a-grain-like-a-car', checkpoint: 'experiments', stop: 'dust', topic: 'dust', part: 'S01', component: 'SN_Bow_Shield_front',
    title: 'A grain with the energy of a car',
    prompt: 'At the ship’s target speed even dust matters. How heavy is a grain that carries the energy of a small car at 50 km/h?',
    control: { label: 'Mass of the grain', unit: 'µg', min: -3, max: 2, step: 0.05, start: -1, digits: 2, shown: Object.freeze(x => 10 ** x) },
    goal: 'Match the energy of the car, roughly.',
    measure: (x, f) => ({ energy_J: P.kineticEnergy_J(grainMass_kg(x), f.cruiseSpeed_m_s), car_J: P.kineticEnergy_J(CAR_MASS_KG, CAR_SPEED_M_S),
      pushShare: CAR_MASS_KG * CAR_SPEED_M_S / (grainMass_kg(x) * f.cruiseSpeed_m_s) }),
    reached: m => Math.abs(m.energy_J / m.car_J - 1) < 0.15,
    answer: f => Math.log10(P.kineticEnergy_J(CAR_MASS_KG, CAR_SPEED_M_S) / P.kineticEnergy_J(1e-9, f.cruiseSpeed_m_s)),
    result: m => `The grain carries ${number(m.energy_J / 1000, m.energy_J < 10000 ? 2 : 0)} kJ. The car carries ${number(m.car_J / 1000)} kJ.`,
    learned: f => `About ${number(P.kineticEnergy_J(CAR_MASS_KG, CAR_SPEED_M_S) / P.kineticEnergy_J(1e-9, f.cruiseSpeed_m_s), 1)} millionths of a gram. It would not push the ship like a car: its momentum is hundreds of thousands of times smaller. `
      + 'It puts that energy into one tiny spot, and that is what the shield must spread out.',
    onShip: 'Fire a grain at the shield, first at the speed of laboratory tests, then at the ship’s speed.',
    why: 'Energy grows with the square of speed. A very light thing can carry a lot of it if it is fast enough.',
    maths: 'Energy = m v² / 2. Momentum = m v. The dust’s own drift, about 26 km/s, changes the energy by about 1 %.',
    claims: [['phys', 'The energy is exact. The drift of dust between the stars was measured by the Ulysses probe.'], ['target', '0.016 c is the ship’s target speed.'],
      ['open', 'What such a hit does to a shield is not known. Shields are tested to about 10 km/s; everything beyond is carried over from there.']],
    facts: ['cruiseSpeed_m_s'],
    sources: ['https://ntrs.nasa.gov/citations/20030068423', 'https://arxiv.org/abs/1510.06180'],
  },
  {
    id: 'aim-ahead-of-mars', checkpoint: 'flight', stop: null, topic: 'navigation', part: 'S11', component: 'EYE_Aperture_01',
    title: 'Aim where Mars will be',
    prompt: 'You see Mars ahead, but it is moving. How many days ahead of it must you aim?',
    control: { label: 'Aim ahead by', unit: 'days', min: 0, max: 20, step: 0.25, start: 0, digits: 2 },
    goal: 'Make the ship and Mars arrive at the same place.',
    measure: (x, f) => ({ miss_m: Math.abs(f.flightTime_s - x * DAY_S) * f.marsSpeed_m_s, ahead: x * DAY_S > f.flightTime_s }),
    reached: m => m.miss_m < AIM_TOLERANCE_M,
    answer: f => f.flightTime_s / DAY_S,
    result: m => (m.miss_m < AIM_TOLERANCE_M ? 'You meet Mars.' : `You pass ${number(m.miss_m / MILLION_KM_M, 1)} million km ${m.ahead ? 'ahead of' : 'behind'} it.`),
    learned: f => `The flight takes ${number(f.flightTime_s / DAY_S)} days, and in that time Mars moves ${number(f.flightTime_s * f.marsSpeed_m_s / MILLION_KM_M)} million km. Aim at the place, not at the light you see.`,
    onShip: 'Take the helm and choose Mars. The ring on the map marks where Mars will be on arrival day.',
    why: 'Both the ship and the planet keep moving. Navigation means choosing a time and a place at once.',
    maths: 'Miss = speed of Mars × (flight time − lead).',
    claims: [['phys', 'The planets’ orbits are known far better than this needs.'],
      ['model', 'The path of Mars is drawn straight here. The helm uses its real curve, and the pull of the Sun.'],
      ['model', whichShip]],
    facts: ['flightTime_s', 'marsSpeed_m_s', 'studyDepartureMass_kg', 'departureMass_kg', 'helmFlightTime_s'],
  },
  {
    id: 'brake-in-time', checkpoint: 'flight', stop: null, topic: 'navigation', part: 'S10', component: 'Nozzle_01',
    title: 'Turn round and brake in time',
    prompt: 'The ship has no brakes. It turns round and pushes backward. How far before Mars must the braking burn begin?',
    control: { label: 'Start braking before Mars', unit: 'million km', min: 0.2, max: 6, step: 0.05, start: 1, digits: 2 },
    goal: 'Arrive slowly enough to stay at Mars.',
    measure: (x, f) => ({ left_m_s: Math.sign(x * MILLION_KM_M - P.stoppingDistance_m(f.brakingSpeed_m_s, f.brakingRate_m_s2))
      * Math.sqrt(Math.abs(f.brakingSpeed_m_s ** 2 - 2 * f.brakingRate_m_s2 * x * MILLION_KM_M)), spare_km: x * 1e6 - P.stoppingDistance_m(f.brakingSpeed_m_s, f.brakingRate_m_s2) / 1000 }),
    reached: m => Math.abs(m.spare_km) < CLOSE_TO_MARS_KM,
    answer: f => P.stoppingDistance_m(f.brakingSpeed_m_s, f.brakingRate_m_s2) / MILLION_KM_M,
    result: m => (Math.abs(m.spare_km) < CLOSE_TO_MARS_KM ? `Within ${number(Math.max(10000, Math.ceil(Math.abs(m.spare_km) / 10000) * 10000))} km. A small change of push on the way settles the rest.`
      : m.spare_km < 0 ? `Too late: it rushes past at ${number(-m.left_m_s / 1000)} km/s.` : `Too early: it stops ${number(m.spare_km / 1e6, 2)} million km short.`),
    learned: f => `About ${number(P.stoppingDistance_m(f.brakingSpeed_m_s, f.brakingRate_m_s2) / MILLION_KM_M, 1)} million km, seven times the distance from the Earth to the Moon, `
      + `and ${number(f.brakingSpeed_m_s / f.brakingRate_m_s2 / 3600)} hours of burning. The same rule stops a small drone beside the hull.`,
    onShip: 'Speed up time at the helm and watch the ship turn round before the second burn.',
    why: 'Losing speed takes the same time and push as gaining it. In space you plan the stop before you start.',
    maths: 'Stopping distance = speed² / (2 × braking).',
    claims: [['phys', 'Newton’s laws.'], ['model', 'Braking is taken as steady and the pull of Mars and the Sun is left out. The helm includes both.'],
      ['fic', 'The drive that makes this flight possible is assumed.'], ['model', whichShip]],
    facts: ['brakingSpeed_m_s', 'brakingRate_m_s2', 'flightTime_s', 'studyDepartureMass_kg', 'departureMass_kg', 'helmFlightTime_s'],
  },
]);

// The lessons of a checkpoint, the one about the visitor's current stop first.
export function lessonsAt(checkpoint, stop = null) {
  const here = LESSONS.filter(l => l.checkpoint === checkpoint);
  return [...here.filter(l => l.stop === stop), ...here.filter(l => l.stop !== stop)];
}

export const lesson = id => LESSONS.find(l => l.id === id) || null;

// The nearest position the control can take, so that "Show me" lands on it.
export function nearestSetting({ min, max, step }, value) {
  const steps = Math.round((Math.min(max, Math.max(min, value)) - min) / step);
  return Number((min + steps * step).toFixed(6));
}

export function attempt(l, x, facts) {
  const measured = l.measure(x, facts);
  return { measured, reached: l.reached(measured, x), result: l.result(measured, x) };
}

export const goalText = (l, facts) => (typeof l.goal === 'function' ? l.goal(facts) : l.goal);
export const claimText = ([, text], facts) => (typeof text === 'function' ? text(facts) : text);
export const settingText = ({ digits, unit, shown }, x) => `${number(shown ? shown(x) : x, digits)} ${unit}`;
export const factValues = document => Object.fromEntries(Object.entries(document.facts).map(([key, fact]) => [key, fact.value]));
