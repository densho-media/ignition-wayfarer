"""Human acceleration envelope and the Burn Stack: a reduced-order physiological model. Standard library only.

    python3 lab/studies/human-acceleration/model.py            writes results/human_g.json (the page's data and the mirror checks)

Two layers, kept apart everywhere (Project FORTRESS, Science Baseline / Fiction Delta):

  BASELINE  the unmodified human, with today's equipment as an option. Fast part: a hydrostatic column between heart and eye, a
            baroreflex, venous pooling, a brain oxygen reserve, and lung shunt under chest load. Slow part: seven endurance
            channels, one per body system, each T(g) = A / (g_eff - g0)^n. Only the breath channel is fitted to human centrifuge
            endpoints; the other six natural channels are ESTIMATES beyond the measured range and are labelled so.
  DELTA     the seven Burnmods (IGNITION canon: Wild Zones 08_BURN_SOURCE_MAP, Culture 40_BODY_BIOMOD). Each replaces named
            parameters of its own channel; missing partners cost something (COUPLINGS). Mod values are adopted fiction with a
            stated biological analogue, never a measurement.

The page script (web/engineering/human-g.js) mirrors step() and envelope(); results/human_g.json carries check points for both.
"""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
G0, RHO_BLOOD, MMHG = 9.80665, 1060.0, 133.322

# --- the body (BASELINE). class: MEASURED (human data), DERIVED (physics from measured inputs), FITTED (to MEASURED endpoints),
# ESTIMATE (reasoned, outside the measured range). 'checked' says whether this session re-read a source for the number.
BODY = {
    'h_heart_eye_m': 0.30,      # heart to eye along the body's long axis, seated adult (MEASURED anthropometry)
    'h_heart_eye_ap_m': 0.06,   # eye above heart when lying on the back, head on a pad (ESTIMATE from body depth)
    'map_rest': 93.0,           # mean arterial pressure at heart level, mmHg
    'pulse_half': 27.0,         # systolic minus mean, mmHg (120/80)
    'p_blackout': 20.0,         # eye-level systolic pressure at which the retina stops being perfused (about intraocular pressure)
    'p_greyout': 48.0,          # eye-level systolic pressure where the visual field starts to close (FITTED to the 1 G gap between grey-out and blackout)
    'siphon_max': 30.0,         # venous-side help to brain flow while the jugular column still pulls, mmHg (ESTIMATE)
    'cpp_full': 50.0,           # brain flow is autoregulated down to this perfusion pressure
    'baro_tau_s': 15.0, 'baro_max': 50.0,      # baroreflex: lag and the pressure it can add (FITTED 2026-12-05, FX-M4: relaxed tolerance sitting up 4.9 G at 0.1 G/s, 3.9 G at 1 G/s; search excerpts give about 3.6-3.7 G rapid and 4.5-5.4 G gradual)
    'pool_tau_s': 15.0, 'pool_k': 0.03,        # venous pooling along the long axis: lag and loss of output per G (FITTED)
    'q_crit': 0.40,             # fraction of normal brain flow below which the reserve drains (EEG fails near 35-40 % flow)
    'reserve_s': 5.5,           # brain oxygen reserve at zero flow, seconds (MEASURED: no G-LOC earlier than 5 s in 888 episodes)
    'reserve_recover_s': 4.0,
    'sat_rest': 97.5, 'sat_a': 1.03, 'sat_n': 1.5, 'sat_tau_s': 35.0,   # arterial saturation under chest load (FITTED: 86 % at +6 Gx breathing air, 2 min)
    'vc_k': 13.0,               # chest load at which nothing can be inhaled: (g-1)/vc_k = 1 (ESTIMATE; reported near 12-15 Gx)
    'sat_loc': 55.0, 'sat_cog': 85.0,           # saturation where consciousness fails and where thinking starts to slow
    'hr_rest': 62.0, 'hr_max': 190.0, 'rr_rest': 13.0,
    'motor_g0': 3.0, 'motor_g1': 14.0,          # arms usable below g0; only wrist and fingers at g1 (ESTIMATE from centrifuge control studies)
    'acute_g': 20.0,            # sustained load at which soft tissue and skeleton are injured within seconds, well supported (ESTIMATE)
}
# The seven endurance channels: T(g) = A / (g_eff - g0)^n seconds to the voluntary endpoint. g_eff = 1 + (g - 1)(wx sin(theta) + wz cos(theta)):
# wx weighs the load through the chest (lying), wz the load along the spine (upright); 1 G is 1 in every posture.
CHANNELS = {
    'breath':    {'A': 50658.0, 'g0': 1.6, 'n': 2.8, 'wx': 1.0, 'wz': 0.6, 'recover_s': 600.0, 'cls': 'FITTED',
                  'limit': 'Chest pain, shortness of breath and failing gas exchange',
                  'basis': 'Fitted (threshold kept at 1.6 G) to the average +Gx voluntary tolerance curve after Chambers 1963 as printed in the NASA Bioastronautics Data Book (1973, fig. 4-25): about 12 G for 1 min, 10 G for 2 min, 8 G for 5.6 min, 6 G for 18 min; and +4 Gx withstood for up to an hour (Bondurant 1958; Miller 1959). Log rms error 0.19. Ames pilots in a less favourable seat held 6 G for about 6 min (NASA TN D-337, 1960), so the fit sits inside the measured spread.'},
    'heart':     {'A': 8.0e4, 'g0': 1.5, 'n': 2.0, 'wx': 1.0, 'wz': 2.5, 'recover_s': 3600.0, 'cls': 'ESTIMATE',
                  'limit': 'The heart tires: hours of fast, high-pressure pumping',
                  'basis': 'No human data past about an hour. Scaled from heart fatigue after endurance exercise of 3 to 10 h at a comparable heart rate.'},
    'vascular':  {'A': 1.2e5, 'g0': 1.5, 'n': 2.2, 'wx': 1.0, 'wz': 2.0, 'recover_s': 7200.0, 'cls': 'ESTIMATE',
                  'limit': 'Blood settles on the low side: burst capillaries, swelling, wet lungs',
                  'basis': 'Skin capillaries burst within one run above about 5 Gz; the time scale at lower loads is extrapolated.'},
    'web':       {'A': 2.0e5, 'g0': 1.3, 'n': 2.0, 'wx': 1.0, 'wz': 1.3, 'recover_s': 7200.0, 'cls': 'ESTIMATE',
                  'limit': 'Organs sag on their attachments; skin and muscle are crushed where the body rests',
                  'basis': 'At 1 G skin starves of blood above about 32 mmHg contact pressure held for 2 h; contact pressure scales with G.'},
    'bone':      {'A': 3000.0, 'g0': 1.2, 'n': 2.0, 'wx': 0.0, 'wz': 1.0, 'recover_s': 1800.0, 'cls': 'ESTIMATE',
                  'limit': 'Standing and moving: muscles, joints and spine carry several body weights',
                  'basis': 'Standing at 3 G equals carrying twice your own weight. Human centrifuge walking studies stop near 2 to 3 G.'},
    'metabolic': {'A': 4.0e5, 'g0': 1.25, 'n': 1.5, 'wx': 1.0, 'wz': 1.2, 'recover_s': 28800.0, 'cls': 'ESTIMATE',
                  'limit': 'Living costs more than the body can pay: eating, sleeping, heat, oxygen debt',
                  'basis': 'Animals kept at 2 G for months lose weight and eat more per kilogram; no human has spent more than a day above 1.5 G.'},
    'neural':    {'A': 3.0e5, 'g0': 1.3, 'n': 1.6, 'wx': 1.0, 'wz': 1.4, 'recover_s': 28800.0, 'cls': 'ESTIMATE',
                  'limit': 'Brain and senses: pressure in the skull, the balance organ, lost sleep',
                  'basis': 'No data. Estimated from sleep loss and motion sickness limits.'},
}
ORDER = list(CHANNELS)

# --- today's equipment (BASELINE, MEASURED effect): the anti-G suit with the straining manoeuvre, for loads along the spine
EQUIPMENT = {
    'none': {'label': 'No equipment'},
    'gsuit': {'label': 'Anti-G suit and straining', 'passive': 25.0, 'pool_k': 0.01, 'strain_max': 90.0, 'strain_s': 25.0, 'strain_recover_s': 60.0,
              'basis': 'Fighter pilots hold 9 Gz for 15 s with the suit and the straining manoeuvre; relaxed pilots lose vision near 4 to 5 Gz.'},
}
POSTURES = {
    'couch': {'label': 'Lying on a couch, load through the chest', 'theta_deg': 90.0},
    'upright': {'label': 'Upright, load down the spine', 'theta_deg': 0.0},
}

# --- the Burn Stack (FICTION DELTA). Canon order, source Wild Zone and milestone: Wild Zones 08_BURN_SOURCE_MAP A5:G12.
# 'set' replaces BODY values, 'ch' replaces values of the mod's own channel. Every number is adopted fiction; 'analogue' names the
# real biology it leans on and 'ask' the smallest change the targets need, where it can be calculated (deltas()).
MODS = {
    'breath': {'name': 'Breath', 'canon': 'Breath / Lung Mod', 'source': 'Arnhem', 'year': 25, 'channel': 'breath',
               'solves': 'Breathing against a loaded chest; blood and air no longer meeting in the lung',
               'how': 'The lung is rebuilt in many small, stiffened compartments, each with its own blood supply and valves, and the diaphragm gets a second, slow-twitch muscle layer. Blood is sent only to the compartments that still hold air.',
               'analogue': 'Bird lungs (rigid, with air sacs doing the pumping) and the strong lung capillaries of racehorses.',
               'set': {'vc_k': 40.0, 'sat_a': 0.16}, 'ch': {'A': 1.9e5, 'g0': 4.5},
               'cost': 'About a tenth more resting oxygen use; coughing is weak, so lung infections are dangerous.'},
    'heart': {'name': 'Burn Heart', 'canon': 'Burn Heart', 'source': 'East Africa', 'year': 35, 'channel': 'heart',
              'solves': 'Too little pressure to lift blood to the head; a heart that tires',
              'how': 'A thicker left ventricle with a denser capillary bed and a pressure sensor loop that answers in under a second. It can more than double its pressure for minutes and hold a raised pressure for days.',
              'analogue': 'The giraffe: about twice human blood pressure at the heart, for life, with a thick but healthy ventricle.',
              'set': {'baro_max': 150.0, 'baro_tau_s': 1.5, 'hr_max': 210.0}, 'ch': {'A': 8.0e5, 'g0': 4.5},
              'cost': 'High pressure in ordinary vessels: without Vascular Flow it bleeds the eyes, gut and brain.'},
    'vascular': {'name': 'Vascular Flow', 'canon': 'Vascular Lattice / Flow', 'source': 'Azores', 'year': 45, 'channel': 'vascular',
                 'solves': 'Blood pooling on the low side; vessels that cannot take the pressure',
                 'how': 'Vein walls gain a muscular lattice that squeezes in waves, capillaries get a tight sleeve, and the neck arteries a pressure-levelling network.',
                 'analogue': 'Giraffe legs (tight skin and thick-walled vessels act as a natural G-suit) and the rete mirabile at the giraffe brain.',
                 'set': {'pool_k': 0.004, 'siphon_max': 45.0}, 'ch': {'A': 1.2e6, 'g0': 4.5},
                 'cost': 'Stiffer vessels: cold hands and feet at rest, slow wound bleeding control.'},
    'web': {'name': 'The Web', 'canon': 'The Web', 'source': 'Guiana', 'year': 60, 'channel': 'web',
            'solves': 'Organs hanging from soft attachments; flesh crushed where the body rests',
            'how': 'A second connective-tissue net with silk-like fibres slings every organ to the skeleton and spreads contact load through the skin. It also stores energy like a tendon, so standing costs less muscle.',
            'analogue': 'Spider silk toughness and the kangaroo tendon, which returns most of the energy of each hop.',
            'set': {'motor_g0': 4.5, 'motor_g1': 20.0}, 'ch': {'A': 2.0e6, 'g0': 5.0},
            'cost': 'Less flexibility; abdominal surgery becomes difficult.'},
    'bone': {'name': 'Bone', 'canon': 'Bone Mod', 'source': 'Gobi', 'year': 75, 'channel': 'bone',
             'solves': 'Bones, discs and joints that break or wear under several body weights',
             'how': 'Denser bone with a fibre-wound outer layer, thicker discs and joint cartilage that is kept wet under pressure.',
             'analogue': 'Bone grows to its load in every athlete; the fibre winding is the engineered step.',
             'set': {'acute_g': 34.0, 'motor_g0': 6.0, 'motor_g1': 26.0}, 'ch': {'A': 3.0e5, 'g0': 3.6},
             'cost': 'Four to six kilograms more body mass and a higher calcium and protein need.'},
    'metabolic': {'name': 'Deep Blood', 'canon': 'Blood / Metabolic Mod', 'source': 'Mariana', 'year': 95, 'channel': 'metabolic',
                  'solves': 'Seconds of oxygen in the brain; the cost of living under load',
                  'how': 'Oxygen-binding globins inside brain, heart and muscle cells, more buffering against carbon dioxide and acid, and a commanded low-power state for rest under load.',
                  'analogue': 'Seals and whales: muscle myoglobin ten to twenty times ours, and dives of an hour on one breath.',
                  'set': {'reserve_s': 95.0, 'sat_loc': 35.0, 'sat_cog': 70.0}, 'ch': {'A': 4.0e6, 'g0': 3.4},
                  'cost': 'Dark, dense muscle; iron need rises; the low-power state dulls judgment.'},
    'neural': {'name': 'Neural Cradle', 'canon': 'Neural Cradle', 'source': 'Composite: Tibet, Atacama, Iceland (favoured, not locked)', 'year': 120, 'channel': 'neural',
               'solves': 'Brain and retina: the last organs to be protected and the first to stop working',
               'how': 'A stiffer, baffled fluid cushion around the brain and inner ear with a stabilised head and neck, an eye that lowers its own inner pressure under load, and peripheral reflexes that keep breathing, straining and posture going when the brain is short of blood.',
               'analogue': 'The woodpecker skull and the pressure regulation of diving mammals\' eyes.',
               'set': {'p_blackout': 6.0, 'p_greyout': 22.0, 'q_crit': 0.24}, 'ch': {'A': 3.0e6, 'g0': 3.4},
               'cost': 'Slower reflex eye movements; headaches for months after fitting.'},
}
MOD_ORDER = list(MODS)
# What a mod costs when its partner is missing: (mod present, partner absent) -> the channel loaded, how much, and why.
COUPLINGS = [
    {'has': 'heart', 'lacks': 'vascular', 'channel': 'vascular', 'gain': 1.6, 'why': 'Burn Heart pressure in ordinary vessels'},
    {'has': 'bone', 'lacks': 'web', 'channel': 'web', 'gain': 1.3, 'why': 'A stiff skeleton passes the load into unsupported organs'},
    {'has': 'breath', 'lacks': 'heart', 'channel': 'breath', 'gain': 1.25, 'why': 'The rebuilt lung needs more pressure than a natural right heart gives'},
    {'has': 'web', 'lacks': 'bone', 'channel': 'bone', 'gain': 1.15, 'why': 'The Web hangs its load on a natural skeleton'},
]
METABOLIC_LOAD = 0.04   # g_eff added to the metabolic channel per fitted mod other than Deep Blood (each one burns more at rest)


def params(mods=(), health=None):
    """The body and channel parameters of a configuration. health[mod] in 0..1 fades a mod toward natural (1 = works, 0 = failed)."""
    body, ch = dict(BODY), {k: dict(v) for k, v in CHANNELS.items()}
    health = health or {}
    mods = [m for m in MOD_ORDER if m in mods]
    for m in mods:
        h = max(0.0, min(1.0, health.get(m, 1.0)))
        for k, v in MODS[m]['set'].items():
            body[k] = body[k] + (v - body[k]) * h if k not in ('motor_g0', 'motor_g1', 'acute_g') else max(body[k], BODY[k] + (v - BODY[k]) * h)
        c = ch[MODS[m]['channel']]
        for k, v in MODS[m]['ch'].items():
            c[k] = math.exp(math.log(c[k]) + (math.log(v) - math.log(c[k])) * h) if k == 'A' else c[k] + (v - c[k]) * h
    # couplings and the metabolic load follow how well each fitted mod works: a failed mod (health 0) is the body without it (FX-M4)
    hs = {m: max(0.0, min(1.0, health.get(m, 1.0))) for m in mods}
    gain = {k: 1.0 for k in ORDER}
    for cp in COUPLINGS:
        w = hs.get(cp['has'], 0.0) * (1.0 - hs.get(cp['lacks'], 0.0))
        if w > 0.0:
            gain[cp['channel']] *= cp['gain'] if w == 1.0 else 1.0 + (cp['gain'] - 1.0) * w
    extra = METABOLIC_LOAD * sum(hs[m] for m in mods if m != 'metabolic') * (1.0 - 0.75 * hs.get('metabolic', 0.0))
    return {'body': body, 'ch': ch, 'gain': gain, 'meta_extra': extra, 'mods': mods}


def new_state(strain=None):
    s = {'t': 0.0, 'baro': 0.0, 'pool': 0.0, 'reserve': 1.0, 'sat': BODY['sat_rest'], 'effort': 0.0, 'conscious': True, 'alive': True}
    s['F'] = {k: (strain or {}).get(k, 0.0) for k in ORDER}
    return s


def column_mmhg(body, g, theta_deg):
    """Pressure lost between heart and eye: rho g h, with the heart-eye distance taken along the load."""
    th = math.radians(theta_deg)
    return RHO_BLOOD * G0 * g * (body['h_heart_eye_m'] * math.cos(th) + body['h_heart_eye_ap_m'] * math.sin(th)) / MMHG


def step(p, s, g, theta_deg, dt, equipment='none'):
    """Advance the state by dt seconds at load g (in G) and posture theta (0 upright, 90 lying). Returns the read-outs."""
    b, eq = p['body'], EQUIPMENT[equipment]
    th = math.radians(theta_deg)
    gz, gx = g * math.cos(th), g * math.sin(th)
    col = column_mmhg(b, g, theta_deg)
    col_rest = column_mmhg(b, 1.0, 0.0)
    need = max(0.0, col - col_rest)                       # pressure the reflex wants to add to keep the 1 G eye-level pressure
    pool_k = eq.get('pool_k', b['pool_k']) if b['pool_k'] > eq.get('pool_k', 0.0) else b['pool_k']
    s['baro'] += (min(b['baro_max'], need) - s['baro']) * min(1.0, dt / b['baro_tau_s'])
    s['pool'] += (pool_k * max(0.0, gz - 1.0) - s['pool']) * min(1.0, dt / b['pool_tau_s'])
    passive = eq.get('passive', 0.0) * min(1.0, max(0.0, gz - 1.0))
    strain = 0.0
    if 'strain_max' in eq:                                # the straining manoeuvre: as much as is still needed, while it lasts
        want = max(0.0, need - s['baro'] - passive + 10.0)
        u = min(1.0, want / eq['strain_max']) * (1.0 - s['effort'])
        strain = u * eq['strain_max']
        s['effort'] = max(0.0, min(1.0, s['effort'] + (u ** 2.5 / eq['strain_s'] - (1.0 - u) * s['effort'] / eq['strain_recover_s']) * dt))
    fp = 1.0 / (1.0 + s['pool'])
    map_h = (b['map_rest'] + s['baro']) * fp + passive + strain
    p_vis = map_h + b['pulse_half'] * fp - col            # systolic pressure at the eye
    cpp = map_h - col + min(col, b['siphon_max'])
    flow = max(0.0, min(1.0, cpp / b['cpp_full']))
    # lungs: the load through the chest, most of it front to back
    g_ch = math.hypot(gx, 0.5 * gz)
    vc = max(0.0, min(1.0, 1.0 - (g_ch - 1.0) / b['vc_k']))
    sat_ss = max(20.0, b['sat_rest'] - b['sat_a'] * p['gain']['breath'] * max(0.0, g_ch - 1.0) ** b['sat_n']) if vc > 0.02 else 20.0
    s['sat'] += (sat_ss - s['sat']) * min(1.0, dt / b['sat_tau_s'])
    supply = flow * min(1.0, s['sat'] / 90.0)
    if supply >= b['q_crit']:
        s['reserve'] = min(1.0, s['reserve'] + dt / b['reserve_recover_s'])
    else:
        s['reserve'] -= (b['q_crit'] - supply) / b['q_crit'] * dt / b['reserve_s']
    # the seven slow channels
    worst, worst_k = 0.0, None
    for k in ORDER:
        c = p['ch'][k]
        ge = 1.0 + (g - 1.0) * (c['wx'] * math.sin(th) + c['wz'] * math.cos(th)) if g > 1.0 else g
        ge = (1.0 + (ge - 1.0) * p['gain'][k] if ge > 1.0 else ge) + (p['meta_extra'] if k == 'metabolic' else 0.0)
        if ge > c['g0']:
            s['F'][k] += dt * (ge - c['g0']) ** c['n'] / c['A']
        else:
            s['F'][k] = max(0.0, s['F'][k] - dt / c['recover_s'] * (1.0 - ge / c['g0']))
        if s['F'][k] > worst:
            worst, worst_k = s['F'][k], k
    vision = max(0.0, min(1.0, (p_vis - b['p_blackout']) / (b['p_greyout'] - b['p_blackout'])))
    think = max(0.0, min(1.0, s['reserve'] * 2.0)) * max(0.0, min(1.0, (s['sat'] - b['sat_loc']) / (b['sat_cog'] - b['sat_loc'])))
    motor = max(0.0, min(1.0, 1.0 - (g - b['motor_g0']) / (b['motor_g1'] - b['motor_g0'])))
    hands = 0.35 + 0.65 * motor                           # wrist and finger controls stay when the arms are pinned
    capability = min(vision, think, hands) * max(0.0, 1.0 - 0.5 * worst)
    drive = max(s['baro'] / b['baro_max'], min(1.0, s['pool'] * 4.0), min(1.0, (b['sat_rest'] - s['sat']) / 25.0), min(1.0, worst), strain / 90.0)
    cause = None
    if s['conscious'] and (s['reserve'] <= 0.0 or s['sat'] <= b['sat_loc'] or worst >= 1.0):
        s['conscious'] = False
        cause = 'brain' if s['reserve'] <= 0.0 else 'breath' if s['sat'] <= b['sat_loc'] else worst_k
    if s['alive'] and (worst >= SURVIVAL_F or g > b['acute_g'] * 1.5):
        s['alive'] = False
    s['t'] += dt
    return {'gz': gz, 'gx': gx, 'column': col, 'map': map_h, 'p_eye': p_vis, 'cpp': cpp, 'flow': flow, 'sat': s['sat'], 'vc': vc,
            'hr': b['hr_rest'] + (b['hr_max'] - b['hr_rest']) * min(1.0, 0.15 * (g - 1.0) / 2.0 + 0.85 * drive) if g > 1 else b['hr_rest'],
            'rr': b['rr_rest'] + 3.2 * max(0.0, g_ch - 1.0) * (1.0 if vc > 0.02 else 0.0), 'vision': vision, 'think': think, 'motor': motor,
            'capability': capability, 'reserve': max(0.0, s['reserve']), 'worst': worst, 'worst_channel': worst_k, 'cause': cause,
            'strain_effort': s['effort'], 'injury': g > b['acute_g']}


SURVIVAL_F = 2.5        # strain at which the model calls the exposure unsurvivable: 2.5 times the voluntary endpoint (ESTIMATE)
OPERATE_CAP = 0.5       # capability needed for essential operations
FAST_S, FAST_DT = 240.0, 0.1


def hold(p, g, theta_deg, equipment='none', onset_g_s=1.0, strain=None):
    """Ramp from 1 G at onset_g_s and hold g. Returns the times (s) at which essential operations, consciousness and survival end
    (None = not reached within 60 days) and what ended consciousness. The fast part is integrated; after FAST_S the channel
    rates are constant, so the slow endpoints follow in closed form from the same step()."""
    s = new_state(strain)
    t_op = t_loc = t_die = cause = None
    n, r = int(FAST_S / FAST_DT), None
    for i in range(n):
        gi = min(g, 1.0 + onset_g_s * i * FAST_DT)
        r = step(p, s, gi, theta_deg, FAST_DT, equipment)
        if t_op is None and r['capability'] < OPERATE_CAP:
            t_op = s['t']
        if t_loc is None and not s['conscious']:
            t_loc, cause = s['t'], r['cause']
            t_op = t_op if t_op is not None else t_loc
        if t_die is None and not s['alive']:
            t_die = s['t']
        if t_loc is not None and t_die is not None:
            break
    if r['injury'] and t_op is None:
        t_op = 0.0
    if t_loc is None or t_die is None or t_op is None:
        F0 = dict(s['F'])
        step(p, s, g, theta_deg, FAST_DT, equipment)
        rates = {k: (s['F'][k] - F0[k]) / FAST_DT for k in ORDER}
        base = min(r['vision'], r['think'], 0.35 + 0.65 * r['motor'])

        def reach(level):
            best = None
            for k in ORDER:
                if rates[k] > 1e-15:
                    t = s['t'] + max(0.0, level - s['F'][k]) / rates[k]
                    if best is None or t < best[0]:
                        best = (t, k)
            return best
        if t_loc is None and reach(1.0):
            t_loc, cause = reach(1.0)
        if t_die is None and reach(SURVIVAL_F):
            t_die = reach(SURVIVAL_F)[0]
        if t_op is None and base > OPERATE_CAP and reach(2.0 * (1.0 - OPERATE_CAP / base)):
            t_op = reach(2.0 * (1.0 - OPERATE_CAP / base))[0]
    lim = 60 * 86400.0
    cut = lambda t: None if t is None or t > lim else round(t, 2)
    return {'operate': cut(t_op), 'conscious': cut(t_loc), 'survive': cut(t_die), 'cause': cause if cut(t_loc) is not None else None}


G_GRID = [round(1.25 * (40 / 1.25) ** (i / 47), 3) for i in range(48)]


def envelope(mods=(), posture='couch', equipment='none', onset_g_s=1.0, health=None):
    p = params(mods, health)
    return [dict(hold(p, g, POSTURES[posture]['theta_deg'], equipment, onset_g_s), g=g) for g in G_GRID]


def longest_g(env, key, seconds):
    """The highest load on the grid that can be held for at least `seconds` (log-interpolated between grid points)."""
    best = None
    for a, b in zip(env, env[1:]):
        ta, tb = (a[key] if a[key] is not None else 1e12), (b[key] if b[key] is not None else 1e12)
        if ta >= seconds:
            best = a['g']
            if tb < seconds and tb > 0:
                f = (math.log(ta) - math.log(seconds)) / (math.log(ta) - math.log(tb))
                best = a['g'] * (b['g'] / a['g']) ** f
            elif tb >= seconds:
                best = b['g']          # the top of the grid holds too: the answer is the grid's edge (40 G or more), not the point below it
    return None if best is None else round(best, 2)


def run_profile(mods, posture, profile, equipment='none', dt=0.1, sample_s=1.0, health=None):
    """A flown profile [(t_s, g), ...] (linear between points): sampled read-outs for the page mirror check."""
    p, s = params(mods, health), new_state()
    th, out, i, nxt = POSTURES[posture]['theta_deg'], [], 0, 0.0
    while s['t'] < profile[-1][0] - 1e-9:
        while i + 1 < len(profile) - 1 and profile[i + 1][0] <= s['t']:
            i += 1
        (t0, g0), (t1, g1) = profile[i], profile[i + 1]
        g = g0 + (g1 - g0) * (s['t'] - t0) / (t1 - t0)
        r = step(p, s, g, th, dt, equipment)
        if s['t'] >= nxt - 1e-9:
            out.append([round(s['t'], 1), round(g, 3)] + [round(r[k], 3) for k in ('p_eye', 'sat', 'reserve', 'capability', 'hr', 'worst')] + [int(s['conscious'])])
            nxt += sample_s
    return out


def duty(mods, g, upright_h, days, dt=20.0):
    """Living under a steady load: upright_h hours a day working upright, the rest lying down. Returns the day on which a channel
    reaches its endpoint (None = the whole period is lived through), the highest strain reached and its channel."""
    p, s = params(mods), new_state()
    peak, peak_k, t_end = 0.0, None, None
    n = int(days * 86400 / dt)
    for i in range(n):
        th = 0.0 if (i * dt) % 86400.0 < upright_h * 3600.0 else 90.0
        r = step(p, s, g, th, dt)
        if r['worst'] > peak:
            peak, peak_k = r['worst'], r['worst_channel']
        if not s['conscious']:
            t_end = s['t'] / 86400.0
            break
    return {'g': g, 'upright_h': upright_h, 'days': days, 'ends_day': None if t_end is None else round(t_end, 2), 'peak': round(peak, 3), 'channel': peak_k}


def duty_limit(mods, upright_h, days):
    """The highest steady load (to 0.05 G) lived through for `days` with upright_h hours a day upright."""
    lo, hi = 1.0, 12.0
    while hi - lo > 0.05:
        mid = (lo + hi) / 2
        if duty(mods, mid, upright_h, days, dt=60.0)['ends_day'] is None:
            lo = mid
        else:
            hi = mid
    return round(lo, 2)


# --- FX-M3 operational capability: living under load, accounted separately (not one "lived through" verdict) -----------------------
# What the model computes, per day: consciousness, the hours of the working day with capability above OPERATE_CAP (operational),
# physical and cognitive performance while working, and the strain still carried when the next working day starts (fatigue and
# recovery). What it states but does not model: sleep under load, injury accumulation, nutrition and Burnmod maintenance.
DAY_ENERGY = {   # ESTIMATE: resting and activity energy of a 75 kg adult; weight-bearing activity costs in proportion to body weight
    'rest_kcal': 1650.0, 'activity_kcal_1g': 900.0,
    'basis': 'Resting energy about 1,650 kcal/day; about 900 kcal/day of light work on the feet at 1 G. The cost of moving on the feet '
             'rises roughly in proportion to the weight carried (load-carriage studies), so the upright share scales with the load. '
             'The extra resting energy of each Burnmod is not quantified (OPEN).'}
NOT_MODELLED = {
    'sleep': 'Sleep under load is not modelled. The only record above 1.5 G for a day (2 G, Clark 1960) reports discomfort and rotational illusions.',
    'injury': 'Injury accumulation (discs, joints, vessels, bone remodelling) is not modelled: no data for days above 2 G.',
    'nutrition': 'Food, water and gut function under load are not modelled beyond the energy estimate.',
    'maintenance': 'Burnmod maintenance (rest, medication, check-ups) is not modelled; a Burnmod that is not maintained is modelled only as fading toward the natural body.',
}


def day_ledger(mods, g, upright_h, days, dt=20.0):
    """Living under a steady load day by day: upright_h working hours on the feet, the rest lying. Each quantity is kept apart."""
    p, s = params(mods), new_state()
    per_day, rows = int(86400 / dt), []
    for d in range(int(math.ceil(days))):
        work_s, cap_sum, cog_sum, phys_sum, peak = 0.0, 0.0, 0.0, 0.0, 0.0
        for i in range(per_day):
            if s['t'] >= days * 86400.0:
                break
            up = (i * dt) < upright_h * 3600.0
            r = step(p, s, g, 0.0 if up else 90.0, dt)
            peak = max(peak, r['worst'])
            if up and s['conscious']:
                cap_sum += r['capability'] * dt; cog_sum += min(r['vision'], r['think']) * dt; phys_sum += r['motor'] * dt     # arm use against the load
                if r['capability'] >= OPERATE_CAP:
                    work_s += dt
            if not s['conscious']:
                break
        up_s = upright_h * 3600.0
        rows.append({'day': d + 1, 'conscious': s['conscious'], 'worked_h': round(work_s / 3600.0, 2), 'of_h': upright_h,
                     'capability': round(cap_sum / up_s, 3) if up_s else None, 'cognitive': round(cog_sum / up_s, 3) if up_s else None,
                     'physical': round(phys_sum / up_s, 3) if up_s else None, 'peak_strain': round(peak, 3),
                     'carried_strain': round(max(s['F'].values()), 3), 'carried_channel': max(s['F'], key=s['F'].get),
                     'energy_kcal': round(DAY_ENERGY['rest_kcal'] + DAY_ENERGY['activity_kcal_1g'] * g * min(upright_h, 16) / 16.0)})
        if not s['conscious']:
            break
    return rows


# --- Fiction Deltas: the smallest change each target asks for, where physics gives it (DERIVED), next to what was adopted
TARGETS = {'sustained_g': 3.0, 'sustained_days': 7.55, 'emergency_g': 10.0, 'emergency_s': 60.0}


def deltas():
    b = BODY
    col_up = lambda g: column_mmhg(b, g, 0.0)
    need = lambda g, th: b['p_greyout'] + column_mmhg(b, g, th) - b['pulse_half']
    lung_h = 0.20                                         # front-to-back depth of the lung lying down, m
    lung = lambda g: RHO_BLOOD * G0 * g * lung_h / MMHG
    o2_brain = 49.0                                       # mL O2 per minute, 1.4 kg brain at 3.5 mL/100 g/min
    seal_mb = 54.0 * 1.34                                 # mL O2 per kg tissue at Weddell-seal myoglobin (54 g/kg, 1.34 mL/g)
    return [
        {'id': 'FD-B02', 'mod': 'heart', 'quantity': 'Mean pressure at the heart to keep full vision, upright',
         'baseline': f'{b["map_rest"] + b["baro_max"]:.0f} mmHg at most (natural reflex)',
         'required': f'{need(TARGETS["sustained_g"], 0):.0f} mmHg at 3 G; {need(TARGETS["emergency_g"], 0):.0f} mmHg at 10 G',
         'adopted': f'{b["map_rest"] + MODS["heart"]["set"]["baro_max"]:.0f} mmHg for minutes',
         'note': f'rho g h: each G costs {col_up(1):.1f} mmHg between heart and eye. 3 G upright is inside giraffe pressure; 10 G upright is not reachable by pressure alone, so emergency burns are flown lying down, where the column is {column_mmhg(b, 10, 90):.0f} mmHg.'},
        {'id': 'FD-B01', 'mod': 'breath', 'quantity': 'Blood-pressure difference between the top and bottom of the lung, lying down',
         'baseline': f'{lung(1):.0f} mmHg at 1 G against a lung artery pressure of about 15 mmHg',
         'required': f'{lung(TARGETS["emergency_g"]):.0f} mmHg at 10 G', 'adopted': 'Compartments about 2 cm deep, each perfused on its own',
         'note': f'A natural lung artery cannot lift blood through a {lung(10):.0f} mmHg column, so the upper lung gets air but no blood and the lower lung blood but no air. Cutting the lung into 2 cm cells brings the column in each back to {lung(10) / 10:.0f} mmHg.'},
        {'id': 'FD-B06', 'mod': 'metabolic', 'quantity': 'Oxygen stored inside the brain',
         'baseline': f'{b["reserve_s"]:.1f} s of consciousness without blood flow',
         'required': f'{o2_brain * TARGETS["emergency_s"] / 60 / 1.4:.0f} mL O2 per kg of brain for 60 s',
         'adopted': f'{MODS["metabolic"]["set"]["reserve_s"]:.0f} s, about {o2_brain * MODS["metabolic"]["set"]["reserve_s"] / 60 / 1.4:.0f} mL/kg',
         'note': f'Seal muscle stores about {seal_mb:.0f} mL/kg in myoglobin. The same loading in brain tissue would give {seal_mb * 1.4 / o2_brain * 60:.0f} s; the adopted value stays below it.'},
        {'id': 'FD-B05', 'mod': 'bone', 'quantity': 'Load on the legs and spine when standing',
         'baseline': '1 body weight; trained people squat about 1.5 to 2 extra body weights once',
         'required': f'{TARGETS["sustained_g"]:.0f} body weights for hours of each day', 'adopted': f'Working threshold raised from {CHANNELS["bone"]["g0"]} G to {MODS["bone"]["ch"]["g0"]} G',
         'note': 'The stack has no muscle mod. The Web carries the standing load elastically, the way a tendon does, so muscle only has to steer.'},
    ]


STACKS = [MOD_ORDER[:i] for i in range(len(MOD_ORDER) + 1)]     # natural, then the canon fitting order


def result():
    out = {'study': 'human-acceleration', 'version': 1, 'body': BODY, 'channels': CHANNELS, 'order': ORDER, 'mods': MODS, 'mod_order': MOD_ORDER,
           'couplings': COUPLINGS, 'metabolic_load': METABOLIC_LOAD, 'equipment': EQUIPMENT, 'postures': POSTURES, 'g_grid': G_GRID,
           'const': {'G0': G0, 'RHO_BLOOD': RHO_BLOOD, 'MMHG': MMHG, 'SURVIVAL_F': SURVIVAL_F, 'OPERATE_CAP': OPERATE_CAP, 'FAST_S': FAST_S, 'FAST_DT': FAST_DT},
           'targets': TARGETS, 'deltas': deltas(), 'anchors': ANCHORS}
    env = {}
    for posture in POSTURES:
        for i, st in enumerate(STACKS):
            env[f'{posture}:{i}'] = envelope(st, posture)
        for m in MOD_ORDER:
            env[f'{posture}:only-{m}'] = envelope([m], posture)
    env['upright:gsuit'] = envelope((), 'upright', 'gsuit')
    env['upright:gradual'] = envelope((), 'upright', onset_g_s=0.1)
    out['envelopes'] = env
    day = 86400.0
    head = {}
    for posture in POSTURES:
        for name, key in (('natural', f'{posture}:0'), ('stack', f'{posture}:{len(MOD_ORDER)}')):
            e = env[key]
            head[f'{posture}:{name}'] = {'op_60s': longest_g(e, 'operate', 60), 'conscious_60s': longest_g(e, 'conscious', 60), 'op_1h': longest_g(e, 'operate', 3600),
                                         'op_1d': longest_g(e, 'operate', day), 'op_7d': longest_g(e, 'operate', TARGETS['sustained_days'] * day), 'op_30d': longest_g(e, 'operate', 30 * day)}
    out['headline'] = head
    out['ladder'] = [{'mods': st, 'couch_60s': longest_g(env[f'couch:{i}'], 'operate', 60), 'couch_7d': longest_g(env[f'couch:{i}'], 'operate', TARGETS['sustained_days'] * day),
                      'upright_1h': longest_g(env[f'upright:{i}'], 'operate', 3600), 'upright_7d': longest_g(env[f'upright:{i}'], 'operate', TARGETS['sustained_days'] * day),
                      'first_limit_3g': hold(params(st), 3.0, 90.0)['cause'], 'first_limit_10g': hold(params(st), 10.0, 90.0)['cause']} for i, st in enumerate(STACKS)]
    D = TARGETS['sustained_days']
    out['duty'] = {'days': D, 'rows': [{'who': who, 'upright_h': h, 'limit_g': duty_limit(st, h, D)} for who, st in (('natural', []), ('stack', MOD_ORDER)) for h in (0, 4, 8, 12, 16)],
                   'target': [duty(st, TARGETS['sustained_g'], 10, D) for st in ([], MOD_ORDER)]}
    prof = [(0, 1), (9, 10), (69, 10), (75, 1), (120, 1)]
    out['living'] = {'cases': [{'who': who, 'g': g, 'upright_h': h, 'days': D, 'rows': day_ledger(st, g, h, D)}
                               for who, st, g, h in (('natural', [], 1.3, 10), ('natural', [], 1.4, 8), ('stack', MOD_ORDER, 3.0, 10), ('stack', MOD_ORDER, 4.0, 10))],
                     'operate_cap': OPERATE_CAP, 'energy': DAY_ENERGY, 'not_modelled': NOT_MODELLED}
    out['checks'] = {'profile': prof, 'runs': [{'mods': st, 'posture': po, 'rows': run_profile(st, po, prof, sample_s=5.0)}
                                               for st, po in (((), 'couch'), ((), 'upright'), (MOD_ORDER[:3], 'upright'), (MOD_ORDER, 'couch'))],
                     'holds': [{'mods': st, 'posture': po, 'g': g, **hold(params(st), g, POSTURES[po]['theta_deg'])}
                               for st, po, g in (((), 'couch', 6.0), ((), 'couch', 3.0), ((), 'upright', 5.0), (MOD_ORDER, 'couch', 12.0), (MOD_ORDER, 'upright', 3.0), (['heart'], 'upright', 6.0))]}
    return out


# Measured human anchors the baseline is held against. checked says what was actually read for the number (FX-M1 evidence ledger):
#   'original'  the report itself was read;   'secondary' a review or handbook that prints the number with its source was read;
#   'abstract'  only the original's abstract was read;   'search' only a search-engine excerpt was seen;
#   'recalled'  from the literature as remembered, nothing re-read.
# read: what was read and where (page, figure). Values from a printed curve were read off the figure, not from a table.
ANCHORS = [
    {'id': 'A1', 'axis': '+Gz', 'g': 4.7, 't_s': None, 'what': 'Lowest load at which relaxed people lost consciousness; never earlier than 5 s at any load', 'source': 'Whinnery and Forster 2013, 888 G-LOC episodes', 'checked': 'search', 'read': 'seen 2026-12-02'},
    {'id': 'A2', 'axis': '+Gz', 'g': 4.2, 't_s': None, 'what': 'Relaxed, rapid onset, no equipment: vision lost', 'source': 'FAA/CAMI tolerance table', 'checked': 'search', 'read': 'seen 2026-12-02'},
    {'id': 'A3', 'axis': '+Gz', 'g': 9.0, 't_s': 15, 'what': 'Trained aircrew with anti-G suit and straining', 'source': 'Fighter centrifuge training standard', 'checked': 'search', 'read': 'seen 2026-12-02'},
    {'id': 'A4', 'axis': '+Gx', 'g': 6.0, 't_s': 120, 'what': 'Oxygen saturation 86 % breathing air; breathing effort rises with load', 'source': 'Pollock et al. 2021, 11 subjects', 'checked': 'search', 'read': 'seen 2026-12-02'},
    {'id': 'A5', 'axis': '+Gx', 'g': 2.0, 't_s': 86400, 'what': 'One subject, 24 h in a reclining seat; rotational illusions and discomfort, no limit reached', 'source': 'Clark 1960, as cited in the Bioastronautics Data Book (1973)', 'checked': 'secondary', 'read': 'NASA SP-3006 (1973) ch. 4, Very Prolonged Acceleration, p. 175'},
    {'id': 'A6', 'axis': '+Gx', 'g': 4.0, 't_s': 3600, 'what': 'Withstood for up to an hour (also +3 Gx); few instances on record', 'source': 'Bondurant et al. 1958; Miller et al. 1959', 'checked': 'secondary', 'read': 'NASA SP-3006 (1973) ch. 4, Very Prolonged Acceleration, p. 175'},
    {'id': 'A7', 'axis': '+Gx', 'g': 6.0, 't_s': 1060, 'what': 'Average voluntary tolerance, read off the curve', 'source': 'Chambers 1963, average +Gx tolerance curve', 'checked': 'secondary', 'read': 'NASA SP-3006 (1973) fig. 4-25, p. 173, read off the printed line'},
    {'id': 'A8', 'axis': '+Gx', 'g': 8.0, 't_s': 335, 'what': 'Average voluntary tolerance, read off the curve', 'source': 'Chambers 1963', 'checked': 'secondary', 'read': 'NASA SP-3006 (1973) fig. 4-25, p. 173'},
    {'id': 'A9', 'axis': '+Gx', 'g': 10.0, 't_s': 120, 'what': 'Average voluntary tolerance, read off the curve; some subjects held 10 G for 2 min', 'source': 'Chambers 1963; NASA TN D-337 (1960) for the 2 min subjects', 'checked': 'secondary', 'read': 'NASA SP-3006 (1973) fig. 4-25; NASA TN D-337 (1960) p. 13'},
    {'id': 'A10', 'axis': '+Gx', 'g': 12.0, 't_s': 60, 'what': 'Average voluntary tolerance, read off the curve', 'source': 'Chambers 1963', 'checked': 'secondary', 'read': 'NASA SP-3006 (1973) fig. 4-25, p. 173'},
    {'id': 'A13', 'axis': '+Gx', 'g': 6.0, 't_s': 360, 'what': 'Test pilots, not seated for best tolerance: about 6 min', 'source': 'Creer, Smedal and Wingrove 1960, NASA TN D-337', 'checked': 'original', 'read': 'NASA TN D-337 (1960), Results, p. 13 (NTRS 19980223621)'},
    {'id': 'A11', 'axis': 'immersed', 'g': 31.0, 't_s': 5, 'what': 'One subject under water, breath held: a different method (the body floats in its load), not the couch', 'source': 'Webb and Gray 1959', 'checked': 'search', 'read': 'seen 2026-12-02; related 16 G immersion study abstract in FAA AM 63-30 part 10'},
    {'id': 'A12', 'axis': '-Gx', 'g': 46.2, 't_s': 0.2, 'what': 'Rocket-sled stop: an impact, shown for scale only', 'source': 'Stapp 1954', 'checked': 'recalled', 'read': ''},
]


def inputs_hash():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]


if __name__ == '__main__':
    d = result()
    d['inputs_hash'] = inputs_hash()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results/human_g.json').write_text(json.dumps(d, separators=(',', ':')))
    print(json.dumps({'headline': d['headline'], 'ladder': d['ladder'], 'duty': d['duty']}, indent=1))
