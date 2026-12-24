// The formulas of the systems engineer's lessons (mentor-lessons.js), one per idea, in SI units. The ship's own numbers come in as
// arguments from mentor-facts.json; tests/test_mentor_lessons.py compares the results with the ship's formulas.

const RAD_S_PER_RPM = 2 * Math.PI / 60;

export const kineticEnergy_J = (mass_kg, speed_m_s) => mass_kg * speed_m_s ** 2 / 2;
export const gravityAt_m_s2 = (gm_m3_s2, distance_m) => gm_m3_s2 / distance_m ** 2;
export const escapeSpeed_m_s = (gm_m3_s2, radius_m) => Math.sqrt(2 * gm_m3_s2 / radius_m);
export function throwHeight_m(gm_m3_s2, radius_m, speed_m_s) {
  const share = (speed_m_s / escapeSpeed_m_s(gm_m3_s2, radius_m)) ** 2;
  return share >= 1 ? Infinity : radius_m * share / (1 - share);
}
export const speedAfterPush_m_s = (force_N, time_s, mass_kg) => force_N * time_s / mass_kg;
export const expansion_m = (coefficient_1_K, length_m, warmer_K) => coefficient_1_K * length_m * warmer_K;
export const stoppingDistance_m = (speed_m_s, braking_m_s2) => speed_m_s ** 2 / (2 * braking_m_s2);
export const fastestStop_m_s = (distance_m, braking_m_s2) => Math.sqrt(2 * braking_m_s2 * distance_m);
export const rimSpeed_m_s = (rate_rpm, radius_m) => rate_rpm * RAD_S_PER_RPM * radius_m;
export const spinGravity_m_s2 = (rate_rpm, radius_m, walking_m_s = 0) => (radius_m > 0 ? (rimSpeed_m_s(rate_rpm, radius_m) + walking_m_s) ** 2 / radius_m : 0);
export const radiatedHeat_W = (constant_W_m2K4, emissivity, area_m2, temperature_K) => constant_W_m2K4 * emissivity * area_m2 * temperature_K ** 4;
export const thrust_N = (jetPower_W, exhaustSpeed_m_s) => 2 * jetPower_W / exhaustSpeed_m_s;
export const propellantFor_kg = (startMass_kg, speedChange_m_s, exhaustSpeed_m_s) => startMass_kg * -Math.expm1(-speedChange_m_s / exhaustSpeed_m_s);
