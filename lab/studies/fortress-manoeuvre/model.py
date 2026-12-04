"""Project FORTRESS, FX-S4: manoeuvring a 290 m ship at 0.016 c, and what the crew feels.

A study: numbers only. It answers four questions with closed-form kinematics:
  turn      how fast the ship can change where it points, with the lateral load at its ends held to the blade limit
  dodge     how far a point-then-push emergency moves the ship, and how much warning it needs at cruise speed
  steer     what a velocity change buys at cruise speed (angle, turn radius)
  crew      the emergency profile flown through the human model, natural and full Burn Stack
Ship and drive come from lab/studies/fortress-envelopes, the lateral limits from lab/studies/fortress-architecture, the crew from
lab/studies/human-acceleration. Standard library only.
"""
import hashlib, importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


env = _load('fortress_envelopes', 'lab/studies/fortress-envelopes/model.py')
hum = _load('human_acceleration', 'lab/studies/human-acceleration/model.py')
G0, C = env.G0, env.C
AU = 1.495978707e11

ASSUME = {   # PROTOTYPE study assumptions
    'length_m': env.ship(env.spec())['length_m'], 'lateral_end_g': 0.1,     # length: the approved ship's (envelopes ship())
        # the blade and ring lateral proof load (fortress-architecture REQ-S2)
    'engine_arm_m': 120.0,                       # thrust point to the centre of mass
    'first_mode_Hz': 0.1,                        # lowest structural mode (WSI-1.1 PSA f1 0.105 Hz full); a stiffer keel only helps
    'ramp_periods': 3.0,                         # thrust ramp of three periods of that mode keeps the dynamic overshoot small
    'cruise_c': 0.016, 'cruise_g': 0.6,          # a typical cruise-burn acceleration before the emergency
}
EMERGENCY = {'g': 10.0, 'hold_s': 60.0}
SURGES = [(3.0, 600.0), (3.0, 3600.0), (5.0, 600.0), (10.0, 60.0)]


def turn(mass_kg, angle_deg, thrust_N):
    """Bang-bang rotation about a transverse axis, the ship as a uniform rod, the tangential acceleration at its ends held to the
    lateral limit. Gives the time, the peak rate, the centripetal load at the ends and the thrust-vector angle that supplies the torque."""
    L = ASSUME['length_m']; th = math.radians(angle_deg)
    alpha = ASSUME['lateral_end_g'] * G0 / (L / 2)
    t = 2 * math.sqrt(th / alpha); w = alpha * t / 2
    I = mass_kg * L ** 2 / 12; torque = I * alpha
    s = torque / (thrust_N * ASSUME['engine_arm_m'])
    return {'angle_deg': angle_deg, 'seconds': t, 'peak_rate_deg_s': math.degrees(w), 'end_axial_g': w * w * L / 2 / G0,
            'torque_MNm': torque / 1e6, 'vector_angle_deg': math.degrees(math.asin(s)) if s <= 1 else None}


def ramp_s(): return ASSUME['ramp_periods'] / ASSUME['first_mode_Hz']


def push(g, hold_s, base_g=0.0):
    """Displacement and velocity gained over ramp up, hold and ramp down (linear ramps), beyond what base_g alone would give."""
    r = ramp_s(); a = (g - base_g) * G0
    dv = a * (r + hold_s)                                            # two half-ramps and the hold
    T = 2 * r + hold_s
    x = a * (r * r / 6 + r / 2 * (hold_s + r) + hold_s * hold_s / 2 + hold_s * r + r * r / 3)   # integrated twice, piecewise
    return {'g': g, 'hold_s': hold_s, 'ramp_s': r, 'total_s': T, 'dv_km_s': dv / 1e3, 'displacement_km': x / 1e3, 'onset_g_s': (g - base_g) / r}


def dodge(v, mass_kg, g, hold_s):
    """Point-then-push: quarter turn, surge across the track, at cruise speed. The warning distance is what the ship covers meanwhile."""
    F = env.drive_thrust(v); t = turn(mass_kg, 90.0, F); p = push(g, hold_s)
    total = t['seconds'] + p['total_s']; speed = ASSUME['cruise_c'] * C
    return {'turn_s': t['seconds'], 'push': p, 'total_s': total, 'sidestep_km': p['displacement_km'],
            'warning_km': speed * total / 1e3, 'warning_light_s': speed * total / C,
            'sidestep_over_warning': p['displacement_km'] / (speed * total / 1e3)}


def steer(dv_m_s):
    speed = ASSUME['cruise_c'] * C
    return {'dv_km_s': dv_m_s / 1e3, 'angle_deg': math.degrees(math.atan2(dv_m_s, speed))}


def crew_emergency(mods, posture='couch'):
    """The emergency profile through the human model: cruise, ramp, hold, ramp down, cruise."""
    r = ramp_s(); g, h, b = EMERGENCY['g'], EMERGENCY['hold_s'], ASSUME['cruise_g']
    prof = [(0.0, b), (10.0, b), (10.0 + r, g), (10.0 + r + h, g), (10.0 + 2 * r + h, b), (10.0 + 2 * r + h + 60.0, b)]
    out = hum.run_profile(list(mods), posture, prof, dt=0.1, sample_s=1.0)
    cap = [row[5] for row in out]; awake = [row[-1] for row in out]
    lost = next((row[0] for row in out if not row[-1]), None)
    return {'posture': posture, 'mods': len(mods), 'min_capability': min(cap), 'stays_conscious': all(awake), 'lost_at_s': lost,
            'min_eye_pressure': min(row[2] for row in out), 'min_saturation': min(row[3] for row in out), 'peak_hr': max(row[6] for row in out)}


def result():
    v = env.ship(env.spec()); F = env.drive_thrust(v); stack = list(hum.MODS)
    speed = ASSUME['cruise_c'] * C
    out = {'study': 'fortress-manoeuvre', 'version': 1, 'assume': ASSUME, 'emergency': EMERGENCY,
           'turn': {f'{m}:{a}': turn(mass, a, F) for m, mass in (('departure', v['departure_kg']), ('end', v['burnout_kg']))
                    for a in (10, 90, 180)},
           'ramp_s': ramp_s(),
           'push': [push(g, s) for g, s in SURGES],
           'dodge': dodge(v, v['departure_kg'], EMERGENCY['g'], EMERGENCY['hold_s']),
           'steer': [steer(p['dv_km_s'] * 1e3) for p in (push(g, s) for g, s in SURGES)],
           'turn_radius_AU': {f'{g:g}': speed ** 2 / (g * G0) / AU for g in (1.0, 3.0, 10.0)},
           'cruise_speed_km_s': speed / 1e3,
           'crew': {'natural_couch': crew_emergency(()), 'stack_couch': crew_emergency(stack), 'natural_upright': crew_emergency((), 'upright'),
                    'stack_upright': crew_emergency(stack, 'upright')}}
    out['inputs_hash'] = inputs_hash()
    return out


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'data' / 'wayfarer_3d.toml', ROOT / 'data' / 'architecture' / 'wsi_1_0.json', ROOT / 'lab/studies/fortress-envelopes/model.py', ROOT / 'lab/studies/human-acceleration/model.py'):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'manoeuvre.json').write_text(json.dumps(r, indent=1) + '\n')
    for k, t in r['turn'].items(): print('turn', k, {a: (round(b, 2) if b is not None else None) for a, b in t.items()})
    for p in r['push']: print('push', {a: round(b, 2) for a, b in p.items()})
    d = r['dodge']; print('dodge', round(d['total_s'], 1), 's sidestep', round(d['sidestep_km']), 'km warning', round(d['warning_km']), 'km =', round(d['warning_light_s'], 2), 'light-s')
    print('steer', r['steer']); print('turn radius AU', r['turn_radius_AU'])
    for k, c in r['crew'].items(): print(k, c)
