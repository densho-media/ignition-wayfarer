"""Project FORTRESS: the Wayfarer acceleration couch as a complete human system (owner mandate 2026-12-05 14:18Z, item 2).

The couch is where the human limits of lab/studies/human-acceleration meet the ship's load cases of lab/studies/fortress-qualification. This
study sizes it item by item, each against the ship's doctrine levels (1.5 G cruise for days, 3 G surge for an hour, 10 G emergency for a
minute, the Concept D pair trip): body orientation (a back-angle sweep through the human model), load distribution and skin pressure, head,
spine and limbs, restraints and breathing freedom, Burn Stack compatibility, medical access and monitoring, controls usable at high G,
entry, evacuation and recovery. It ends in a verdict per item and one shared part list (couch frame, metres) that the Blender variant
(lab/variants/acceleration-couch) and the first-person station on engineering/burn/ both draw, so the couch looks the same everywhere.

Evidence: the posture sweep uses the human model (its own classes: breathing FITTED, the rest ESTIMATE; Burnmods are FICTION). Body segment
shares are Dempster's (MEASURED, recalled). The skin pressure-time limit is a fit to the Reswick and Rogers curve (recalled, ESTIMATE).
Strengths of neck, shoulder, elbow and wrist are recalled population values (ESTIMATE). Nothing here is medically validated.
Couch frame: x across (right +), y out of the back toward the bow when lying, z along the body from the head (-) to the feet (+); the eye
sits at (0, 0.30, -0.50), the same frame as the burn station. Standard library only.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HUMAN = ROOT / 'lab/studies/human-acceleration'
QUAL = ROOT / 'lab/studies/fortress-qualification/results/qualification.json'
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location('human_acceleration_model', HUMAN / 'model.py')
hm = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(hm)      # the human model, loaded under its own name

G0 = 9.80665
MMHG = 133.322
STACK = list(hm.MODS)

LEVELS = [
    {'id': 'cruise', 'g': 1.5, 's': 3 * 86400.0, 'what': 'cruise, 1.5 G for days'},
    {'id': 'surge', 'g': 3.0, 's': 3600.0, 'what': 'surge, 3 G for an hour'},
    {'id': 'hard', 'g': 6.0, 's': 600.0, 'what': 'hard manoeuvre, 6 G for ten minutes'},
    {'id': 'emergency', 'g': 10.0, 's': 60.0, 'what': 'emergency, 10 G for a minute'},
]

ASSUME = {
    'occupant_kg': [50.0, 100.0],          # crew range the couch is adjusted for (ESTIMATE, 5th to 95th percentile of a mixed crew)
    'stature_m': [1.55, 1.95],
    'helmet_kg': 1.0,                      # light comms and sensor shell, no visor mass up front (PROTOTYPE)
    # Dempster segment mass shares (MEASURED, recalled) and the moulded couch contact area under each (ESTIMATE)
    'segments': {
        'head':       {'share': 0.081, 'area_m2': 0.040},
        'trunk':      {'share': 0.497, 'area_m2': 0.170},
        'upper_arms': {'share': 0.056, 'area_m2': 0.030},
        'forearms':   {'share': 0.044, 'area_m2': 0.034},
        'thighs':     {'share': 0.200, 'area_m2': 0.080},
        'shanks':     {'share': 0.122, 'area_m2': 0.060},
    },
    'peak_over_mean': {'flat pad': 3.0, 'moulded shell': 1.6, 'moulded shell with gel bladders': 1.3},
    'capillary_closure_mmHg': 32.0,        # skin capillary pressure (Landis, MEASURED, recalled)
    'pressure_time_ref': [300.0, 1.0],     # Reswick and Rogers fit: allowable hours = (300 mmHg / p)^2 (ESTIMATE)
    'relief_cycle_min': 10.0,              # alternating bladders unload each zone for 2 of every 10 min (clinical practice, ESTIMATE)
    'neck_sustained_Nm': 25.0,             # sustained lateral neck torque (ESTIMATE; maximum about 40 N m)
    'head_cg_offset_m': 0.10,
    'shoulder_Nm': 60.0, 'elbow_Nm': 50.0, 'wrist_Nm': 8.0,     # maximum voluntary torques (ESTIMATE)
    'arm_kg_share': 0.050, 'forearm_hand_share': 0.022, 'hand_share': 0.006,
    'arm_lever_m': 0.33, 'forearm_lever_m': 0.18, 'hand_lever_m': 0.08,
    'useful_fraction': 0.5,                # a movement is usable while it needs at most half of the maximum torque
    'trim_head_down_max_gz': 1.05,         # head-down trim bound: no more than about -1 Gz at the head (hanging upside down) (ESTIMATE)
    'couch_moving_kg': 35.0,
    'ultimate': 1.4,
    'walk_m_s': 1.2, 'farthest_couch_m': 14.0, 'strap_in_s': 40.0, 'release_s': 2.0, 'swing_s': 6.0,
    'chest_excursion_m': 0.04,             # free chest rise at rest tidal breathing (MEASURED order, recalled)
}


def angle_sweep():
    """Useful-work time against the back angle (90 = load straight through the chest; above 90 = head-down trim) at the doctrine levels."""
    rows = []
    for name, mods in (('natural', ()), ('stack', tuple(STACK))):
        p = hm.params(mods)
        for th in (75, 80, 85, 90, 93, 96):
            gz_head = max(L['g'] * math.cos(math.radians(th)) for L in LEVELS)
            r = {'body': name, 'theta_deg': th, 'gz_at_10g': 10 * math.cos(math.radians(th))}
            for L in LEVELS:
                h = hm.hold(p, L['g'], th)
                r[L['id']] = h['operate']
            rows.append(r)
    return rows


def orientation(sweep):
    lim = ASSUME['trim_head_down_max_gz']
    trim = 90 + math.degrees(math.asin(min(1.0, lim / 10.0)))
    pick = lambda body, th: next(r for r in sweep if r['body'] == body and r['theta_deg'] == th)
    n90, n96 = pick('natural', 90), pick('natural', 96)
    return {'nominal_deg': 90.0, 'emergency_trim_deg': round(trim, 1), 'hip_deg': 95.0, 'knee_deg': 95.0,
            'natural_10g_operate_s': [n90['emergency'], n96['emergency']],
            'rule': 'The load goes straight through the chest (90 degrees) for cruise and surge. For a 10 G emergency the couch trims %.0f '
                    'degrees head-down: the heart-eye column turns from a loss into a small gain and the natural crew works %.0f s instead '
                    'of %.0f s of the minute. Head-down is bounded at about -1 Gz (hanging upside down), because the model has no '
                    'head-down harm (venous congestion, redout) and the bound stays inside ordinary experience. Hips and knees are bent '
                    'about 95 degrees so the legs sit at heart level and the thighs carry their own weight.' % (trim - 90, n96['emergency'], n90['emergency'])}


def pressure():
    A = ASSUME; out = []
    hrs = lambda p: (A['pressure_time_ref'][0] / p) ** 2
    for L in LEVELS:
        for surf, k in A['peak_over_mean'].items():
            worst = None
            for seg, v in A['segments'].items():
                m = A['occupant_kg'][1] * v['share'] + (A['helmet_kg'] if seg == 'head' else 0)
                p = m * G0 * L['g'] / v['area_m2'] * k / MMHG
                if worst is None or p > worst[1]:
                    worst = (seg, p)
            allow = hrs(worst[1])
            out.append({'level': L['id'], 'g': L['g'], 'surface': surf, 'worst_segment': worst[0], 'peak_mmHg': worst[1],
                        'allowable_h': allow, 'needed_h': L['s'] / 3600, 'ok_without_relief': allow * 3600 >= L['s']})
    chosen = [r for r in out if r['surface'] == 'moulded shell with gel bladders']
    return {'rows': out, 'chosen': 'moulded shell with gel bladders', 'chosen_rows': chosen,
            'relief': 'alternating bladders unload each zone for 2 of every %.0f min; the clock of each zone runs only while it is loaded, so '
                      'the cruise exposure becomes %.0f %% of the time at the peak pressure' % (A['relief_cycle_min'], 80),
            'finding': 'Only the cruise case needs relief: at 1.5 G for days even the best surface passes the capillary closure pressure under '
                       'the %s (%.0f mmHg against %.0f), and the pressure-time curve allows %.0f h, so the bladders cycle and the crew turn every few '
                       'hours. 3 G for an hour and 10 G for a minute stay inside the curve on a moulded shell with gel.' % (
                           chosen[0]['worst_segment'], chosen[0]['peak_mmHg'], A['capillary_closure_mmHg'], chosen[0]['allowable_h'])}


def head_and_limbs():
    A = ASSUME; m = A['occupant_kg'][1]
    head = (m * A['segments']['head']['share'] + A['helmet_kg']) * G0
    turn = lambda deg: A['neck_sustained_Nm'] * A['useful_fraction'] / (head * A['head_cg_offset_m'] * math.sin(math.radians(deg)))
    lift = lambda Nm, share, lever: A['useful_fraction'] * Nm / (m * share * G0 * lever)
    bands = [{'up_to_g': round(lift(A['shoulder_Nm'], A['arm_kg_share'], A['arm_lever_m']), 1), 'what': 'whole-arm reach: touch panels, hatches, the medical kit'},
             {'up_to_g': round(lift(A['elbow_Nm'], A['forearm_hand_share'], A['forearm_lever_m']), 1), 'what': 'forearm on the rest: side sticks, keys under the hand'},
             {'up_to_g': round(lift(A['wrist_Nm'], A['hand_share'], A['hand_lever_m']), 1), 'what': 'wrist lifts the hand: stick moves, thumb keys'},
             {'up_to_g': 'any', 'what': 'the hand resting on the grip: isometric force stick (under 15 N), thumb keys, voice and gaze select; nothing is lifted'}]
    spine = {'gx_g': 10.0, 'axial_N_at_trim': m * 0.6 * G0 * 10 * math.sin(math.radians(6)),
             'note': 'with the load through the chest the shell carries the spine along its whole length; the head-down trim puts the spine in '
                     'light traction (%.0f N), far from the kN loads that injure it' % (m * 0.6 * G0 * 10 * math.sin(math.radians(6)))}
    return {'head_weight_N_per_g': head, 'turn_30deg_max_g': turn(30), 'turn_10deg_max_g': turn(10), 'bands': bands, 'spine': spine,
            'gaze_cone_deg': 15,
            'rule': 'The head lies in a cradle with side bolsters; above %.1f G a 30 degree head turn costs more than half the sustained neck '
                    'strength, so every display a crew member needs sits inside a 15 degree gaze cone straight ahead.' % turn(30)}


def restraints_and_breathing(qual):
    A = ASSUME; pt = qual['pair_trip']
    lateral = pt['end_lateral_g']
    return {'harness': 'five-point, single rotary buckle, shoulder straps over the clavicles to the hips, sternum and belly free',
            'chest_free_m': A['chest_excursion_m'] * 1.5,
            'pair_trip_lateral_g': lateral,
            'rebound': 'thrust falls over 1.4 s (FDA R8) against a cushion period near 0.15 s, so the body follows the cushion out without a '
                       'rebound; the harness is snug only at 0 G and in the pair trip (%.3f G sideways at the ends)' % lateral,
            'rule': 'Under thrust the body lies in the shell and the harness carries almost nothing; it exists for 0 G, turns and shutdown. It '
                    'leaves %.0f mm of free chest rise, half again a resting breath, because breathing is the first limit on a couch.' % (A['chest_excursion_m'] * 1.5e3)}


def stack_and_medical():
    return {
        'stack': ['every Burnmod is fitted inside the same couch; only the trim and the bladder schedule change',
                  'Breath Mod: no strap over the chest, so the stiffened lung compartments are not loaded from the front',
                  'Burn Heart and Vascular Flow: wrist and ear sensors read the pressure the stack is raising',
                  'the Web: bladders cycle faster, because the organs that hang on it are heavier for longer',
                  'stack crews outlast the ship: 18 G for a minute in the model, so the couch, not the body, sets the structural load'],
        'monitoring': ['ECG electrodes in the back shell', 'pulse oximeter and temperature in the head cradle (ear and forehead)',
                       'breathing from strain gauges in the harness', 'wrist tonometry for arterial pressure',
                       'eye-level pressure, breathing reserve and capability from the human model running on these signals'],
        'access': 'the side rails fold down: the physician reaches both forearms (intravenous and arterial lines through the arm rests), the '
                  'chest and the airway without unstrapping; a crash cart docks at the foot',
        'rule': 'Dr. Laisa Tawake sets every crew member a trim, a bladder schedule and an alarm threshold from their own fitted model.'}


def controls():
    hl = head_and_limbs()
    return {'stations': [
        {'g': '<= %.1f' % hl['bands'][0]['up_to_g'], 'how': 'whole arm: the arch display is a touch panel, every control in reach'},
        {'g': '<= %.1f' % hl['bands'][1]['up_to_g'], 'how': 'forearms down: two side sticks and eight thumb keys at the ends of the arm rests'},
        {'g': '<= %.1f' % hl['bands'][2]['up_to_g'], 'how': 'wrist: the sticks move, the thumb keys press'},
        {'g': 'above %.1f' % hl['bands'][2]['up_to_g'], 'how': 'the sticks become force sticks under a resting hand (under 15 N), gaze select inside the 15 degree cone, voice'},
    ], 'rule': 'The same three controls work at every level, so nothing has to be learned at the moment the load rises.'}


def entry_and_recovery():
    A = ASSUME
    walk = A['farthest_couch_m'] / A['walk_m_s']
    warn = walk + A['strap_in_s']
    out = {'warning_needed_s': warn, 'walk_s': walk, 'strap_in_s': A['strap_in_s'], 'release_s': A['release_s'], 'swing_s': A['swing_s']}
    rec = []
    for name, mods in (('natural', ()), ('stack', tuple(STACK))):
        p = hm.params(mods)
        for L in LEVELS[1:]:
            s = hm.new_state(); dt = 5.0; t = 0.0
            while t < L['s']:
                hm.step(p, s, L['g'], 90, dt); t += dt
            worst0 = max(s['F'].values()); t = 0.0
            while max(s['F'].values()) > 0.1 * max(worst0, 1e-9) and t < 3 * 86400:
                hm.step(p, s, 1.0, 0, 60.0); t += 60.0
            rec.append({'body': name, 'level': L['id'], 'strain_after': worst0, 'recover_h': t / 3600})
    out['recovery'] = rec
    nat = [r['recover_h'] * 60 for r in rec if r['body'] == 'natural']
    out['recovery_note'] = ('Recovery: the couch stays reclined while the ring spins up; in the model an unmodified crew member sheds nine tenths of '
                            'the strain of a surge, a hard manoeuvre or an emergency minute in %.0f to %.0f min, a stack crew in about a minute.' % (min(nat), max(nat)))
    out['rule'] = ('Entry: the couch stands upright under ring gravity like a seat; sit, legs in, one buckle, umbilical clicks in the rest '
                   '(%.0f s trained). The ship needs %.0f s of warning before an emergency burn, from the farthest berth. Exit: one turn of the '
                   'buckle, the couch swings upright in %.0f s. Under thrust the ring is stopped and the aft bulkhead is the floor, so leaving '
                   'a couch is possible up to cruise only; above it the crew stays down.' % (A['strap_in_s'], warn, A['swing_s']))
    return out


def structure():
    A = ASSUME
    F = (A['occupant_kg'][1] + A['couch_moving_kg']) * G0 * 10 * A['ultimate']
    return {'design_load_kN': F / 1e3, 'basis': '100 kg occupant and 35 kg of moving couch at 10 G (the ship limit) times 1.4',
            'note': 'the body with the full stack outlasts the ship, so the ship limit sets the couch load; mounts follow fortress-qualification'}


# --- the shared part list: one couch, drawn by Blender and by the burn station (x across, y out of the back, z head to feet) ---
# kinds: box (size = full extents), cyl (size = radius, length, radius; axis along local y before the rotation), sph (size = radii);
# rotations in degrees about x, then y, then z. Materials name an appearance role, not a PMDS material.
def parts():
    P = []
    add = lambda name, kind, pos, size, rot=(0, 0, 0), mat='pad': P.append({'name': name, 'kind': kind, 'pos': [round(v, 3) for v in pos],
                                                                         'size': [round(v, 3) for v in size], 'rot_deg': list(rot), 'mat': mat})
    # moulded shell: back, seat, thigh and calf pans (hip and knee near 95 degrees put the thighs up and the calves level)
    add('shell_back', 'box', (0, -0.07, -0.08), (0.60, 0.08, 0.95), mat='shell')
    add('shell_seat', 'box', (0, -0.03, 0.42), (0.50, 0.08, 0.20), (-20, 0, 0), 'shell')
    add('shell_thigh', 'box', (0, 0.23, 0.57), (0.48, 0.07, 0.58), (-45, 0, 0), 'shell')
    add('shell_calf', 'box', (0, 0.40, 1.00), (0.44, 0.07, 0.52), (0, 0, 0), 'shell')
    add('gel_back', 'box', (0, -0.015, -0.08), (0.52, 0.035, 0.88), mat='gel')
    add('gel_thigh', 'box', (0, 0.265, 0.535), (0.42, 0.03, 0.50), (-45, 0, 0), 'gel')
    add('gel_calf', 'box', (0, 0.445, 1.00), (0.38, 0.03, 0.46), mat='gel')
    # head cradle with side bolsters, sensor pads at ear height
    add('head_cradle', 'box', (0, -0.04, -0.66), (0.30, 0.06, 0.30), mat='shell')
    for sx in (-1, 1):
        add('head_bolster_%s' % ('l' if sx < 0 else 'r'), 'box', (sx * 0.14, 0.05, -0.64), (0.05, 0.16, 0.26), mat='gel')
        add('ear_sensor_%s' % ('l' if sx < 0 else 'r'), 'cyl', (sx * 0.115, 0.07, -0.60), (0.022, 0.012, 0.022), (0, 0, 90), 'sensor')
    # side rails that fold down for the physician, arm rests with the sticks and thumb keys at their ends
    for sx in (-1, 1):
        s = 'l' if sx < 0 else 'r'
        add('rail_' + s, 'box', (sx * 0.34, 0.00, 0.10), (0.04, 0.10, 1.30), mat='frame')
        add('armrest_' + s, 'box', (sx * 0.30, 0.05, 0.16), (0.12, 0.06, 0.50), mat='pad')
        add('stick_' + s, 'cyl', (sx * 0.31, 0.14, 0.43), (0.018, 0.12, 0.018), mat='frame')
        add('stick_grip_' + s, 'sph', (sx * 0.31, 0.21, 0.43), (0.03, 0.03, 0.03), mat='accent')
        add('keys_' + s, 'box', (sx * 0.31, 0.085, 0.36), (0.07, 0.012, 0.07), mat='accent')
        add('arm_line_' + s, 'cyl', (sx * 0.30, 0.085, 0.05), (0.012, 0.10, 0.012), (90, 0, 0), 'sensor')
    # five-point harness: shoulder straps, lap belt, crotch strap, the rotary buckle on the belly
    for sx in (-1, 1):
        add('strap_shoulder_%s' % ('l' if sx < 0 else 'r'), 'box', (sx * 0.09, 0.14, -0.16), (0.045, 0.01, 0.48), (8, sx * -6, 0), 'strap')
    add('strap_lap', 'box', (0, 0.16, 0.18), (0.42, 0.01, 0.05), mat='strap')
    add('strap_crotch', 'box', (0, 0.12, 0.30), (0.045, 0.01, 0.18), (-30, 0, 0), 'strap')
    add('buckle', 'cyl', (0, 0.235, 0.10), (0.045, 0.02, 0.045), (0, 0, 0), 'frame')
    # pivot frame: a yoke on two trunnions so the couch swings upright for entry and trims head-down for a 10 G emergency
    add('yoke', 'box', (0, -0.20, 0.25), (0.72, 0.08, 1.60), mat='frame')
    for sx in (-1, 1):                     # leg-rest struts from the yoke to the calf pan
        add('legrest_strut_%s' % ('l' if sx < 0 else 'r'), 'box', (sx * 0.17, 0.10, 1.02), (0.04, 0.56, 0.05), mat='frame')
    for sx in (-1, 1):
        add('trunnion_%s' % ('l' if sx < 0 else 'r'), 'cyl', (sx * 0.38, -0.18, 0.25), (0.06, 0.05, 0.06), (0, 0, 90), 'frame')
    add('umbilical', 'cyl', (0.28, -0.14, 0.62), (0.025, 0.40, 0.025), (90, 0, 0), 'sensor')
    # the display arch over the chest, inside the 15 degree gaze cone
    add('arch_panel', 'box', (0, 0.74, 0.30), (0.70, 0.36, 0.04), (-70, 0, 0), 'screen')
    for sx in (-1, 1):
        add('arch_leg_%s' % ('l' if sx < 0 else 'r'), 'box', (sx * 0.375, 0.37, 0.40), (0.03, 0.76, 0.05), (-12, 0, 0), 'frame')
    return P


def result():
    qual = json.loads(QUAL.read_text())
    sw = angle_sweep(); ori = orientation(sw); pr = pressure(); hl = head_and_limbs(); rb = restraints_and_breathing(qual)
    sm = stack_and_medical(); ct = controls(); er = entry_and_recovery(); st = structure()
    pc = {r['level']: r for r in pr['chosen_rows']}
    items = [
        {'item': 'Body orientation', 'verdict': 'QUALIFIED', 'basis': ori['rule']},
        {'item': 'Load distribution and skin', 'verdict': 'QUALIFIED with a requirement' if not pc['cruise']['ok_without_relief'] else 'QUALIFIED',
         'basis': '%s Peak under the %s: %.0f mmHg at 1.5 G, %.0f at 3 G, %.0f at 10 G.' % (pr['finding'], pc['cruise']['worst_segment'], pc['cruise']['peak_mmHg'], pc['surge']['peak_mmHg'], pc['emergency']['peak_mmHg'])},
        {'item': 'Head and neck', 'verdict': 'QUALIFIED', 'basis': hl['rule']},
        {'item': 'Spine', 'verdict': 'QUALIFIED', 'basis': hl['spine']['note']},
        {'item': 'Limbs and reach', 'verdict': 'QUALIFIED', 'basis': '; '.join('%s up to %s G' % (b['what'], b['up_to_g']) for b in hl['bands'])},
        {'item': 'Restraints and breathing freedom', 'verdict': 'QUALIFIED', 'basis': rb['rule'] + ' ' + rb['rebound']},
        {'item': 'Burn Stack compatibility', 'verdict': 'QUALIFIED', 'basis': '; '.join(sm['stack'])},
        {'item': 'Medical access and monitoring', 'verdict': 'QUALIFIED', 'basis': sm['access'] + '; ' + ', '.join(sm['monitoring'])},
        {'item': 'Controls at high G', 'verdict': 'QUALIFIED', 'basis': '; '.join('%s G: %s' % (s['g'], s['how']) for s in ct['stations'])},
        {'item': 'Entry, evacuation, recovery', 'verdict': 'QUALIFIED with a requirement', 'basis': er['rule'] + ' ' + er['recovery_note'],
         'requirement': 'the burn warning gives at least %.0f s before an emergency burn' % er['warning_needed_s']},
        {'item': 'Couch structure', 'verdict': 'QUALIFIED', 'basis': '%.1f kN design load; %s' % (st['design_load_kN'], st['note'])},
        {'item': 'Medical validation', 'verdict': 'OPEN (Track R)', 'basis': 'the clocks are model outputs; no part of this couch has been tested on people'},
    ]
    return {'study': 'acceleration-couch', 'task': 'FX-C1', 'version': 1, 'track': 'F (research configuration Fortress-F)',
            'levels': LEVELS, 'assume': ASSUME, 'sweep': sw, 'orientation': ori, 'pressure': pr, 'head_limbs': hl, 'restraints': rb,
            'stack_medical': sm, 'controls': ct, 'entry_recovery': er, 'structure': st, 'parts': parts(), 'eye': [0, 0.30, -0.50],
            'items': items, 'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), HUMAN / 'model.py', QUAL):
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'couch.json').write_text(json.dumps(r, indent=1) + '\n')
    for s in r['sweep']:
        print(s)
    for x in r['pressure']['chosen_rows']:
        print(x)
    print(r['head_limbs']['bands'], round(r['head_limbs']['turn_30deg_max_g'], 2))
    print(r['entry_recovery']['recovery'])
    for i in r['items']:
        print(f"  {i['verdict']:32s} {i['item']}")
