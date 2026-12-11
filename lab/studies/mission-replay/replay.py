"""DPA-4 (issue #49, program #45): one deterministic mission timeline at 0.016 c for G.U. WAYFARER 001. Standard library only.

    python3 lab/studies/mission-replay/replay.py        writes results/dpa4.json and results/dpa4_film.json, prints the headline (~5 s)

One clock drives everything: the ship's speed, distance, mass, thrust and power; the attitude (body axis against the velocity); the
engine-end pose of every Fiji engine (DPA-2); the EYE turrets and the stern Dust Lance (DPA-3); and the dust the ship meets (the
dust-impacts environment through the DPA-1 faces). Every scenario is a single leg from rest to 0.016 c and back to rest: depart,
accelerate bow first, coast if the leg is long enough, flip with the engines off, brake engine first, arrive and stow.

Kept apart on purpose:
- three directions: the body axis (+X, the bow), the thrust on the ship (always body +X) and the velocity (the incoming dust comes from
  the velocity direction). Before the flip the velocity points along +X, after it along -X;
- the verified structural rating (21.77 MN, #22) and the drive's 0.25 g rating (46.1 MN at departure, structurally unverified, SR-22-1):
  the reference scenarios fly at the verified rating, and one comparison scenario flies the drive rating and says so;
- the single-leg demonstration and the unadopted 0.0157 c four-burn full return: nothing here is a full-return or reserve claim;
- the Science Baseline (every protective field and plume credited zero) and the proposed Fiction Delta FD-DPA-P (effectiveness OPEN):
  the dust counts are Science Baseline only; the page may draw the Fiction Delta, labelled, never counted.

Reused, read only: DPA-1 (lab/studies/directional-protection: ship geometry, plume divergence, the leading faces and the dust-impacts
rules), DPA-2 (lab/variants/fiji-exhaust-modes: the L4 sequence timing), DPA-3 (lab/variants/eye-lance-modes: turret and Lance timing,
states and interlocks), data/architecture/fiji_crown.json (the released ledger). Nothing here changes the production model.

Every number carries a class: SOURCE (owner or released value), MODEL (read from the model or an accepted study), THEORY (a formula),
CANDIDATE (this study's choice) or OPEN.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DPA1_DIR = ROOT / 'lab' / 'studies' / 'directional-protection'
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
sys.path.insert(0, str(DPA1_DIR))

import model as D1  # noqa: E402  (DPA-1: fiji_ship, divergence, faces, single_leg; it brings the dust-impacts rules as D1.P)

P = D1.P
DPA1 = DPA1_DIR / 'results' / 'dpa1.json'
DPA2 = ROOT / 'lab' / 'variants' / 'fiji-exhaust-modes' / 'results' / 'dpa2.json'
DPA3 = ROOT / 'lab' / 'variants' / 'eye-lance-modes' / 'results' / 'dpa3.json'
FIJI = ROOT / 'data' / 'architecture' / 'fiji_crown.json'
C = 299792458.0
G0 = 9.80665
AU = P.AU
DAY = 86400.0
V_TARGET = 0.016 * C
E_DHE3 = 18.353e6 * 1.602176634e-19 / ((2.01410178 + 3.01602932) * 1.66053907e-27)   # J per kg of D + 3He burned (THEORY)
ENGINES = ('N1', 'N2', 'N3', 'N4')
TURRETS = ('F1', 'F2', 'F3', 'F4')

# ---------- SOURCE values (released or accepted; not chosen here) ------------------------------------------------------------------------
SRC = {
    'v_target_c': (0.016, 'mission target speed (LOCKED canon); 0.016 c is the intended maximum'),
    'thrust_cap_MN': (21.77, 'verified structural rating of the primary structure (#22, SR-22-1); the hard-wired structural trip R8-1 '
                             'enforces it; flight above about 22 MN needs Fortress-F or a re-sized structure'),
    'design_accel_g': (0.25, 'production sizing of the Fiji district (FT-P3-02, economy mode): 46.1 MN at departure mass, above the verified '
                             'structural rating'),
    'hot_ceiling_K': (2400.0, 'HOT radiator ceiling (FT-15); this replay changes no thermal value'),
    't_flip_s': (300.0, 'engines-off flip at cruise, counted broadside throughout: a candidate timing assumption carried from the '
                        'dust-impacts study and DPA-1, not a verified attitude-control performance'),
    'charge_h_per_engine': (2.0, 'seed field charge per engine from its own hub bank, one engine at a time (fiji_crown.json operations)'),
}

# ---------- CANDIDATE choices of this study (none is canon; each is listed in results['assumptions']) -----------------------------------
CAND = {
    'frame': ('departure frame', 'non-rotating frame of the departure point; velocities, distances and "rest" are relative to it'),
    'start_au': (1.0, 'outbound legs depart at 1 AU and fly radially outward (DPA-1 / T02 path assumption)'),
    'reference_end_au': (324.33, 'reference end point of the outbound and inbound legs: the dust-impacts turn-around, a comparison '
                                 'distance and not a destination (no destination canon)'),
    'cap_rule': ('constant flow', 'at the verified rating the throttle holds the engine flow and exhaust velocity constant; the wide '
                                  'mode keeps the same flow and power and gives 0.940 of the thrust (DPA-1, DPA-2)'),
    'rating_rule': ('constant 0.25 g', 'the drive-rating comparison follows the economy mode: 0.25 g held by throttling the flow'),
    'survey_at_coast_frac': (0.5, 'the forward survey window of turret F1 starts this far into the coast'),
    'survey_window_h': (6.0, 'forward survey with the F1 lid open (a budgeted window, DPA-3 section 7)'),
    'lid_after_ignition_s': (60.0, 'braking-survey lids open this long after the engines are lit (plume established)'),
    'engine_out_after_d': (3.0, 'engine-out scenario: N1 and N4 trip this many days into braking; the N2+N3 pair takes up the flow at once '
                                '(the throttle ramp is not modelled)'),
    'power_loss_after_d': (2.0, 'power-loss scenario: ship-wide power is lost this many days into braking'),
    'power_loss_h': (1.0, 'power-loss duration before the buses come back'),
    'field_decay_s': (600.0, 'display duration of a decaying Lance field after power loss (stored energy OPEN, OD-018)'),
    'eye_fail_J': (100.0, 'grain energy that ruins an open EYE window (dust-impacts optics class, DPA-1)'),
    'skin_m': (0.005, 'leading faces bare 5 mm (dust-impacts PROTOTYPE skin, DPA-1); passive stern protection (D5) is not modelled'),
    'display_s': ({'DEPARTURE': 3, 'ACCELERATION': 16, 'COAST': 5, 'SURVEY': 7, 'FLIP': 22, 'BRAKING': 16, 'FAULT': 9, 'ARRIVAL': 9},
                  'display seconds per span: the replay compresses time by span and shows the factor'),
}


def cv(k):
    return CAND[k][0]


def sv(k):
    return SRC[k][0]


def _r(x, n=5):
    if isinstance(x, bool) or x is None or isinstance(x, (int, str)):
        return x
    if isinstance(x, float):
        return 0.0 if x == 0 else float(f'{x:.{n}g}')
    if isinstance(x, (list, tuple)):
        return [_r(v, n) for v in x]
    if isinstance(x, dict):
        return {k: _r(v, n) for k, v in x.items()}
    return x


def _span(sp):
    """A display span with its mission times kept to 0.1 s (5 significant digits would move a 300 s flip by 100 s at day 80)."""
    return {**_r(dict(sp)), 't0': round(sp['t0'], 1), 't1': round(sp['t1'], 1)}


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


# ---------- 1. the ship and the drive (SOURCE, MODEL) -------------------------------------------------------------------------------------
def ship():
    f = D1.fiji_ship()
    d = json.loads(FIJI.read_text())
    c = d['configurations'][d['selected']]
    lam_n, lam_w = D1.divergence(D1.cv('theta_narrow_deg')), D1.divergence(D1.cv('theta_wide_deg'))
    return dict(config=f['config'], inputs_hash=f['inputs_hash'], ve=f['ve'], departure_t=f['departure_t'], dry_t=f['dry_t'],
                ledger_end_t=c['ship']['end_t'], rating_MN=f['thrust_MN'], jet_TW=f['jet_TW'], fusion_TW=c['ship']['fusion_TW'],
                flow_rated=f['flow_kg_s'], wide_ratio=lam_w / lam_n, four_burn_v_c=f['four_burn_v_c'], margin_t=f['margin_t'])


# ---------- 2. burn laws (THEORY: rocket equation; constant exhaust velocity in each burn) -------------------------------------------------
def law_flow(mdot, ve):
    return dict(kind='flow', mdot=mdot, ve=ve)


def law_acc(a, ve):
    return dict(kind='acc', a=a, ve=ve)


def burn_at(law, m0, v0, x0, sign, t):
    """State t seconds into a burn: mass kg, speed m/s, distance m (along the velocity), thrust N, propellant flow kg/s."""
    ve = law['ve']
    if law['kind'] == 'flow':
        md = law['mdot']; m = m0 - md * t
        dv = ve * math.log(m0 / m)
        x = x0 + v0 * t + sign * ve * (t - (m / md) * math.log(m0 / m)) if t > 0 else x0
        return m, v0 + sign * dv, x, md * ve, md
    a = law['a']; m = m0 * math.exp(-a * t / ve)
    return m, v0 + sign * a * t, x0 + v0 * t + sign * 0.5 * a * t * t, a * m, a * m / ve


def burn_time(law, m0, dv):
    if law['kind'] == 'flow':
        return m0 * (1 - math.exp(-dv / law['ve'])) / law['mdot']
    return dv / law['a']


# ---------- 3. scenarios -----------------------------------------------------------------------------------------------------------------
SCENARIOS = [
    dict(id='ref', title='Reference leg', profile='CAP', brake='WIDE', leg='outbound', fault=None,
         line='Out from 1 AU at the verified 21.77 MN, coast, flip, brake engine first with the wide protective plume, stop at 324 AU.'),
    dict(id='narrow', title='No protective mode', profile='CAP', brake='NARROW', leg='outbound', fault=None,
         line='The same leg braking with the narrow propulsion plume: no L4 move, the Science Baseline exactly as without DPA.'),
    dict(id='engine_out', title='Engine out in braking', profile='CAP', brake='WIDE', leg='outbound', fault='engine_out',
         line='N1 and N4 trip three days into braking; the N2+N3 pair takes the whole flow and the plume cover halves.'),
    dict(id='power_loss', title='Power loss in braking', profile='CAP', brake='WIDE', leg='outbound', fault='power_loss',
         line='Ship-wide power fails two days into braking: turrets spring-stow, the Lance field decays, the ship falls engine first unlit.'),
    dict(id='short', title='Shortest leg, no coast', profile='CAP', brake='WIDE', leg='short', fault=None,
         line='Flip as soon as 0.016 c is reached: no coast, the shortest stop from rest to rest.'),
    dict(id='inbound', title='Inbound through the Kuiper belt', profile='CAP', brake='WIDE', leg='inbound', fault=None,
         line='From rest at 324 AU in to rest at 1 AU: the braking burn crosses the Kuiper belt and the dense inner dust.'),
    dict(id='rating', title='Drive rating 0.25 g (unverified load path)', profile='RATING', brake='WIDE', leg='outbound', fault=None,
         line='The same leg at the drive\'s 0.25 g sizing: 46.1 MN at departure, more than twice the verified structural rating.'),
]


def laws(s, sc):
    """(accelerate law, brake law) and the power share of each, for one scenario."""
    ve_n = s['ve']; ve_b = ve_n * (s['wide_ratio'] if sc['brake'] == 'WIDE' else 1.0)
    if sc['profile'] == 'DPA1':                                         # validation only: DPA-1's unthrottled rated flow
        return law_flow(s['flow_rated'], ve_n), law_flow(s['flow_rated'], ve_b)
    if sc['profile'] == 'CAP':
        md = sv('thrust_cap_MN') * 1e6 / ve_n                          # the throttle holds the verified thrust at the narrow exhaust speed
        return law_flow(md, ve_n), law_flow(md, ve_b)                  # wide: same flow and power, thrust x 0.940
    a = sv('design_accel_g') * G0
    return law_acc(a, ve_n), law_acc(a, ve_b)


class Timeline:
    """Piecewise kinematics (rest, burn, coast) plus subsystem actuation events, all on one mission clock t (s, 0 = ignition)."""

    def __init__(self, s, sc):
        self.s, self.sc = s, sc
        self.segs = []          # kinematic segments: dict(kind, t0, t1, m0, v0, x0, law, sign, phase)
        self.spans = []         # display spans: dict(phase, t0, t1, display_s, caption)
        self.ev = []            # actuation events: dict(sub, t0, dur, frm, to)
        self.marks = []         # named instants (ignition, cut-off, flip, faults)

    def seg_at(self, t):
        """Half-open segments [t0, t1): at a boundary the later segment holds (an engine is off at its cut-off instant)."""
        for g in self.segs:
            if g['t0'] <= t < g['t1']:
                return g
        return self.segs[-1] if t >= self.segs[-1]['t1'] else self.segs[0]

    def kin(self, t):
        g = self.seg_at(t)
        return seg_state(g, min(max(t - g['t0'], 0.0), g['t1'] - g['t0']))


def seg_state(g, dt):
    if g['kind'] == 'burn':
        m, v, x, F, md = burn_at(g['law'], g['m0'], g['v0'], g['x0'], g['sign'], dt)
        return dict(m=m, v=max(v, 0.0), x=x, F=F, mdot=md, burning=True, law=g['law'], seg=g)
    return dict(m=g['m0'], v=g['v0'], x=g['x0'] + g['v0'] * dt, F=0.0, mdot=0.0, burning=False, law=None, seg=g)


def build_timeline(s, sc):
    T = Timeline(s, sc)
    acc, brk = laws(s, sc)
    disp = cv('display_s')
    m0 = s['departure_t'] * 1e3
    # departure: at rest, seed fields charged (the 8 h charge happens before the clock starts)
    T.segs.append(dict(kind='rest', t0=-600.0, t1=0.0, m0=m0, v0=0.0, x0=0.0, phase='DEPARTURE'))
    T.spans.append(dict(phase='DEPARTURE', t0=-600.0, t1=0.0, display_s=disp['DEPARTURE'],
                        caption='At rest in the departure frame. Seed fields charged, L4 NARROW and latched, turrets and stern Lance stowed.'))
    ta = burn_time(acc, m0, V_TARGET)
    T.segs.append(dict(kind='burn', t0=0.0, t1=ta, m0=m0, v0=0.0, x0=0.0, law=acc, sign=+1, phase='ACCELERATION'))
    T.marks.append(('ignition', 0.0))
    T.spans.append(dict(phase='ACCELERATION', t0=0.0, t1=ta, display_s=disp['ACCELERATION'],
                        caption='ACCELERATION, bow first: thrust and velocity both along the bow. The Brow leads; the narrow white plume trails.'))
    k = seg_state(T.segs[-1], ta); m1, xa = k['m'], k['x']
    tb_nom = burn_time(brk, m1, V_TARGET)
    xb_nom = burn_at(brk, m1, V_TARGET, 0.0, -1, tb_nom)[2]
    start = cv('start_au'); end = cv('reference_end_au')
    if sc['leg'] == 'short':
        L = 0.0
    else:
        L = max(0.0, (end - start) * AU - xa - xb_nom - V_TARGET * sv('t_flip_s'))
    tc0 = ta; tf0 = ta + L / V_TARGET; tf1 = tf0 + sv('t_flip_s')
    T.segs.append(dict(kind='coast', t0=ta, t1=tf1, m0=m1, v0=V_TARGET, x0=xa, phase='COAST'))
    T.marks += [('cutoff_accel', ta), ('flip_start', tf0), ('flip_end', tf1)]
    if L > 0:
        tsv = tc0 + cv('survey_at_coast_frac') * (tf0 - tc0)
        sw = 90.0 + 15.0 + cv('survey_window_h') * 3600 + 15.0 + 90.0
        T.spans.append(dict(phase='COAST', t0=ta, t1=tsv, display_s=disp['COAST'],
                            caption='COAST, engines off at 0.016 c. L4 free of load; turrets stowed behind the Brow rim; the Brow still leads.'))
        T.spans.append(dict(phase='SURVEY', t0=tsv, t1=tsv + sw + 60, display_s=disp['SURVEY'],
                            caption='FORWARD SURVEY: turret F1 swings out past the rim (90 s) and opens its lid for a budgeted window along the velocity.'))
        T.spans.append(dict(phase='COAST', t0=tsv + sw + 60, t1=tf0, display_s=disp['COAST'],
                            caption='COAST: F1 back in its cradle. Every turret is stowed before the flip.'))
        _turret(T, 'F1', tsv, 'FORWARD', open_s=cv('survey_window_h') * 3600)
    T.spans.append(dict(phase='FLIP', t0=tf0, t1=tf1, display_s=disp['FLIP'],
                        caption='FLIP, engines off (300 s, assumed timing): the ship turns end over end while the velocity stays put. Stern Lance runs out, '
                                'L4 to WIDE, F1 and F2 swing out last.' if sc['brake'] == 'WIDE' else
                                'FLIP, engines off (300 s, assumed timing): the ship turns end over end while the velocity stays put. Stern Lance runs out; '
                                'L4 stays NARROW (no protective mode); F1 and F2 swing out last.'))
    # inside the flip (DPA-2 and DPA-3 timings, engines off)
    if sc['brake'] == 'WIDE':
        T.ev.append(dict(sub='L4', t0=tf0, dur=20.0, frm='NARROW_LATCHED', to='UNLATCHING'))
        T.ev.append(dict(sub='L4', t0=tf0 + 20, dur=120.0, frm='UNLATCHING', to='TRANSIT_TO_WIDE'))
        T.ev.append(dict(sub='L4', t0=tf0 + 140, dur=50.0, frm='TRANSIT_TO_WIDE', to='WIDE_LATCHED'))
    T.ev.append(dict(sub='LANCE', t0=tf0 + 10, dur=120.0, frm='STOWED', to='DEPLOYED'))
    for j in ('F1', 'F2'):
        _turret(T, j, tf0 + 200, 'OFF_AXIS', open_after=tf1 + cv('lid_after_ignition_s') - (tf0 + 200))
    # braking, with the faults
    tb0 = tf1
    T.marks.append(('ignition_brake', tb0))
    if sc['fault'] == 'power_loss':
        tp = tb0 + cv('power_loss_after_d') * DAY
        k1 = burn_at(brk, m1, V_TARGET, 0, -1, tp - tb0)
        T.segs.append(dict(kind='burn', t0=tb0, t1=tp, m0=m1, v0=V_TARGET, x0=None, law=brk, sign=-1, phase='BRAKING'))
        out = cv('power_loss_h') * 3600; charge = 2 * sv('charge_h_per_engine') * 3600    # the first diagonal pair recharges, one engine at a time
        tr = tp + out + charge
        T.segs.append(dict(kind='coast', t0=tp, t1=tr, m0=k1[0], v0=k1[1], x0=None, phase='FAULT'))
        tb_rest = burn_time(brk, k1[0], k1[1])
        T.segs.append(dict(kind='burn', t0=tr, t1=tr + tb_rest, m0=k1[0], v0=k1[1], x0=None, law=brk, sign=-1, phase='BRAKING'))
        tend = tr + tb_rest
        T.marks += [('power_loss', tp), ('power_back', tp + out), ('relight', tr)]
        T.spans.append(dict(phase='BRAKING', t0=tb0, t1=tp, display_s=disp['BRAKING'] * 0.4,
                            caption='BRAKING, engine first: thrust on the ship along the bow, velocity along the stern. The four wide plumes lead into the dust.'))
        T.spans.append(dict(phase='FAULT', t0=tp, t1=tr, display_s=disp['FAULT'],
                            caption=f'FAULT: ship-wide power lost for {cv("power_loss_h"):g} h. Engines down, turrets spring-stow, Lance braked, its field decays. '
                                    f'Power returns, then the first pair recharges ({2 * sv("charge_h_per_engine"):g} h) while the ship falls engine first, unlit: '
                                    f'{cv("power_loss_h") + 2 * sv("charge_h_per_engine"):g} h from the loss to the relight.'))
        T.spans.append(dict(phase='BRAKING', t0=tr, t1=tend, display_s=disp['BRAKING'] * 0.6,
                            caption='BRAKING resumes on the recharged pair at the same thrust, then on all four. Turrets back out, Lance field on.'))
        for j in ('F1', 'F2'):
            T.ev.append(dict(sub=j, t0=tp, dur=15.0, frm='OPEN', to='LID_CLOSED'))
            T.ev.append(dict(sub=j, t0=tp, dur=90.0, frm='OFF_AXIS', to='POWER_LOSS'))
            _turret(T, j, tp + out + 600, 'OFF_AXIS', open_after=tr + cv('lid_after_ignition_s') - (tp + out + 600))
        T.ev.append(dict(sub='LANCE_FIELD', t0=tp, dur=cv('field_decay_s'), frm='ON', to='DECAYING'))
    else:
        T.segs.append(dict(kind='burn', t0=tb0, t1=tb0 + tb_nom, m0=m1, v0=V_TARGET, x0=None, law=brk, sign=-1, phase='BRAKING'))
        tend = tb0 + tb_nom
        if sc['fault'] == 'engine_out':
            te = tb0 + cv('engine_out_after_d') * DAY
            T.marks.append(('engine_out', te))
            T.spans.append(dict(phase='BRAKING', t0=tb0, t1=te, display_s=disp['BRAKING'] * 0.35,
                                caption='BRAKING, engine first on all four engines, wide plumes leading.'))
            T.spans.append(dict(phase='ENGINE-OUT', t0=te, t1=tend, display_s=disp['BRAKING'] * 0.65,
                                caption='ENGINE-OUT: N1 trips and takes its diagonal partner N4 with it. N2+N3 carry the whole flow at the '
                                        'same thrust; two plumes cover the stern instead of four.'))
        else:
            T.spans.append(dict(phase='BRAKING', t0=tb0, t1=tend, display_s=disp['BRAKING'],
                                caption='BRAKING, engine first: thrust on the ship along the bow, velocity along the stern. The four wide plumes lead into the dust.'
                                if sc['brake'] == 'WIDE' else 'BRAKING, engine first with the narrow plumes: nothing leads the stern into the dust.'))
    # fill x0 of the braking segments
    for i, g in enumerate(T.segs):
        if g['x0'] is None:
            p = T.segs[i - 1]
            g['x0'] = seg_state(p, p['t1'] - p['t0'])['x']
    T.marks.append(('cutoff_brake', tend))
    kf = seg_state(T.segs[-1], T.segs[-1]['t1'] - T.segs[-1]['t0'])
    T.segs.append(dict(kind='rest', t0=tend, t1=tend + 400.0, m0=kf['m'], v0=0.0, x0=kf['x'], phase='ARRIVAL'))
    T.spans.append(dict(phase='ARRIVAL', t0=tend, t1=tend + 400.0, display_s=disp['ARRIVAL'],
                        caption='ARRIVAL at rest in the departure frame. Field off, lids close, turrets swing home, the Lance retracts, '
                                'L4 returns to NARROW: the safe state for docking, EVA and service.'))
    # arrival: back to the safe state (engines off)
    T.ev.append(dict(sub='LANCE_FIELD', t0=tend, dur=1.0, frm='ON', to='OFF'))
    T.ev.append(dict(sub='LANCE', t0=tend + 30, dur=120.0, frm='DEPLOYED', to='STOWED'))
    for j in ('F1', 'F2'):
        T.ev.append(dict(sub=j, t0=tend, dur=15.0, frm='OPEN', to='LID_CLOSED'))
        T.ev.append(dict(sub=j, t0=tend + 20, dur=90.0, frm='OFF_AXIS', to='STOWED'))
    if sc['brake'] == 'WIDE':
        T.ev.append(dict(sub='L4', t0=tend + 30, dur=20.0, frm='WIDE_LATCHED', to='UNLATCHING_W'))
        T.ev.append(dict(sub='L4', t0=tend + 50, dur=120.0, frm='UNLATCHING_W', to='TRANSIT_TO_NARROW'))
        T.ev.append(dict(sub='L4', t0=tend + 170, dur=50.0, frm='TRANSIT_TO_NARROW', to='NARROW_LATCHED'))
    T.ev.sort(key=lambda e: e['t0'])
    T.t_end = tend + 400.0
    T.laws = dict(accelerate=acc, brake=brk)
    return T


def _turret(T, j, t0, target, open_s=None, open_after=None):
    """Deploy a turret (90 s swing, engines off), slew the gimbal (60 s, overlapping), open the lid (15 s); optionally close and stow."""
    T.ev.append(dict(sub=j, t0=t0, dur=90.0, frm='STOWED', to=target))
    t_open = t0 + 90.0 if open_after is None else t0 + open_after
    T.ev.append(dict(sub=j, t0=t_open, dur=15.0, frm='LID_CLOSED', to='OPEN'))
    if open_s is not None:
        tc = t_open + 15.0 + open_s
        T.ev.append(dict(sub=j, t0=tc, dur=15.0, frm='OPEN', to='LID_CLOSED'))
        T.ev.append(dict(sub=j, t0=tc + 15.0, dur=90.0, frm=target, to='STOWED'))


# ---------- 4. the state at any instant -----------------------------------------------------------------------------------------------
POLAR = {'STOWED': 180.0, 'FORWARD': 0.0, 'AFT': 180.0, 'OFF_AXIS': 145.0, 'POWER_LOSS': 180.0}


def flip_angle(T, t):
    """Angle between the body axis (+X) and the velocity, deg: 0 bow first, 180 engine first. Bang-bang 180 deg turn in the flip."""
    tf0 = dict(T.marks)['flip_start']; tf1 = dict(T.marks)['flip_end']
    if t <= tf0:
        return 0.0
    if t >= tf1:
        return 180.0
    u = (t - tf0) / (tf1 - tf0)
    return 180.0 * (2 * u * u if u < 0.5 else 1 - 2 * (1 - u) ** 2)


def l4_at(T, t):
    """(stroke fraction 0 NARROW .. 1 WIDE, state)."""
    st, frac = 'NARROW_LATCHED', 0.0
    for e in (x for x in T.ev if x['sub'] == 'L4'):
        if t < e['t0']:
            break
        u = (t - e['t0']) / e['dur']
        if e['to'] == 'TRANSIT_TO_WIDE':
            frac = ease(u); st = 'TRANSIT_TO_WIDE' if u < 1 else 'TRANSIT_TO_WIDE'
        elif e['to'] == 'TRANSIT_TO_NARROW':
            frac = 1 - ease(u); st = 'TRANSIT_TO_NARROW'
        elif e['to'] == 'WIDE_LATCHED':
            frac = 1.0; st = 'LATCHING' if u < 0.4 else ('VERIFY' if u < 1 else 'WIDE_LATCHED')
        elif e['to'] == 'NARROW_LATCHED':
            frac = 0.0; st = 'LATCHING' if u < 0.4 else ('VERIFY' if u < 1 else 'NARROW_LATCHED')
        elif e['to'] in ('UNLATCHING', 'UNLATCHING_W'):
            st = 'UNLATCHING'; frac = 0.0 if e['to'] == 'UNLATCHING' else 1.0
    return frac, st


def turret_at(T, j, t):
    """(hinge_deg, polar_deg, lid, state) of turret j."""
    hinge, polar, lid, st = 0.0, 180.0, 'CLOSED', 'STOWED'
    for e in (x for x in T.ev if x['sub'] == j):
        if t < e['t0']:
            break
        u = (t - e['t0']) / e['dur']
        if e['to'] in ('FORWARD', 'OFF_AXIS', 'AFT'):
            hinge = 180.0 * ease(u); polar = 180.0 + (POLAR[e['to']] - 180.0) * ease((t - e['t0'] - 30.0) / 60.0)
            st = 'DEPLOYING' if u < 1 else e['to']
        elif e['to'] in ('STOWED', 'POWER_LOSS'):
            h0, p0 = hinge, polar
            hinge = h0 * (1 - ease(u)); polar = p0 + (180.0 - p0) * ease(u * 1.5)
            st = ('STOWING' if e['to'] == 'STOWED' else 'POWER_LOSS') if u < 1 else 'STOWED'
            if u >= 1:
                hinge, polar = 0.0, 180.0
        elif e['to'] == 'OPEN':
            lid = 'OPENING' if u < 1 else 'OPEN'
        elif e['to'] == 'LID_CLOSED':
            lid = 'CLOSING' if u < 1 else 'CLOSED'
    return hinge, polar, lid, st


def lance_at(T, t, k):
    frac, st, field = 0.0, 'STOWED', 'OFF'
    for e in (x for x in T.ev if x['sub'] == 'LANCE'):
        if t < e['t0']:
            break
        u = (t - e['t0']) / e['dur']
        if e['to'] == 'DEPLOYED':
            frac = ease(u); st = 'DEPLOYING' if u < 1 else 'DEPLOYED'
        else:
            frac = 1 - ease(u); st = 'RETRACTING' if u < 1 else 'STOWED'
    if st == 'DEPLOYED':
        field = 'STANDBY'
        if k['burning']:
            field = 'ON'
    marks = dict(T.marks)
    if 'power_loss' in marks and marks['power_loss'] <= t < marks['relight']:
        field = 'DECAYING' if t < marks['power_loss'] + cv('field_decay_s') else 'OFF'
        st = 'POWER_LOSS'
    return frac, st, field


def plumes_at(T, t, k):
    if not k['burning']:
        return {e: 'OFF' for e in ENGINES}
    mode = 'WIDE' if k['seg']['phase'] == 'BRAKING' and T.sc['brake'] == 'WIDE' else 'NARROW'
    marks = dict(T.marks)
    if 'engine_out' in marks and t >= marks['engine_out']:
        return {e: (mode if e in ('N2', 'N3') else 'OFF') for e in ENGINES}
    if 'relight' in marks and marks['relight'] <= t < marks['relight'] + 2 * sv('charge_h_per_engine') * 3600:
        return {e: (mode if e in ('N1', 'N4') else 'OFF') for e in ENGINES}      # the recharged pair first, the second pair charging
    return {e: mode for e in ENGINES}


def phase_at(T, t):
    for sp in T.spans:
        if sp['t0'] <= t <= sp['t1']:
            return sp['phase']
    return T.spans[-1]['phase']


def protection_mode(T, t, k, ang, eyes, plumes):
    marks = dict(T.marks)
    if 'power_loss' in marks and marks['power_loss'] <= t < marks['relight']:
        return 'FAULT_POWER_LOSS'
    if marks['flip_start'] <= t < marks['flip_end']:
        return 'FLIP'
    if k['v'] <= 0 or t < 0:
        return 'STOWED'
    if k['burning'] and ang > 90:
        return 'ENGINE_OUT' if sum(p != 'OFF' for p in plumes.values()) == 2 and 'engine_out' in marks else 'BRAKING'
    if k['burning']:
        return 'ACCELERATION'
    if any(e[3] in ('FORWARD', 'DEPLOYING', 'STOWING') or e[2] != 'CLOSED' for e in eyes.values()):
        return 'OFF_AXIS_OBSERVATION' if ang > 90 else 'COAST_SURVEY'
    return 'COAST'


def state(T, t):
    s = T.s
    k = T.kin(t)
    ang = flip_angle(T, t)
    a = math.radians(ang)
    plumes = plumes_at(T, t, k)
    l4, l4s = l4_at(T, t)
    eyes = {j: turret_at(T, j, t) for j in TURRETS}
    lf, ls, field = lance_at(T, t, k)
    marks = dict(T.marks)
    fwd = 'OFF' if (t < 0 or (k['v'] <= 0 and t > marks['cutoff_brake'])) else 'ON'
    if 'power_loss' in marks and marks['power_loss'] <= t < marks['power_back']:
        fwd = 'DECAYING'
    wells = 'OPEN' if (0 <= t < marks['flip_start']) else 'CLOSED'
    sign = -1 if T.sc['leg'] == 'inbound' else +1
    r0 = cv('reference_end_au') if T.sc['leg'] == 'inbound' else cv('start_au')
    flow = k['mdot']
    return dict(
        t=t, phase=phase_at(T, t), mode=protection_mode(T, t, k, ang, eyes, plumes),
        attitude='BOW_FIRST' if ang < 45 else ('ENGINE_FIRST' if ang > 135 else 'BROADSIDE'), body_deg=ang,
        velocity_body=[math.cos(a), math.sin(a), 0.0], incoming_dust_body=[-math.cos(a), -math.sin(a), 0.0],
        thrust_on_ship=[1.0, 0.0, 0.0] if k['burning'] else None,
        v=k['v'], a=k['F'] / k['m'], x=k['x'], r=r0 + sign * k['x'] / AU, m=k['m'], F=k['F'], flow=flow,
        power_share=flow / s['flow_rated'] if k['burning'] else 0.0, plumes=plumes, l4=l4, l4_state=l4s,
        eye={j: dict(hinge_deg=e[0], polar_deg=e[1], lid=e[2], state=e[3]) for j, e in eyes.items()},
        lance=dict(extension_frac=lf, state=ls, field=field), fwd_lance=fwd, wells=wells)


# ---------- 5. dust (Science Baseline, no protective credit) -----------------------------------------------------------------------
def dust_items(dpa1):
    geo = dpa1['ship']
    F = D1.faces(geo)
    side = dict(radiator_faces=2 * 30.5 * 182.149 * 2 / math.pi, hull=(13.0 * 289.5 + 2 * 60 * 10) * 2 / math.pi, shield_edge=90 * 6 * 2 / math.pi)
    return F, side


def dust_step(items, case, st0, st1, open_windows):
    """Expected grains above each face's failure energy between two states (Science Baseline). Returns a dict of increments."""
    F, side = items
    k = P.K_CRATER[case]; cs = P.E.CASE[case]
    dt = st1['t'] - st0['t']
    if dt <= 0 or st0['t'] < 0:
        return {}
    v = max(0.5 * (st0['v'] + st1['v']), 1.0)
    r = max(0.5 * (st0['r'] + st1['r']), 0.05)
    ds = v * dt
    flip = st0['attitude'] == 'BROADSIDE' or st1['attitude'] == 'BROADSIDE' or st0['mode'] == 'FLIP'
    orient = 'BROADSIDE' if flip else ('ENGINE_FIRST' if st0['body_deg'] > 90 else 'BOW_FIRST')
    seg = dict(phase=st0['phase'], orient=orient, r=r, v=v, ds=ds, dt=dt)
    E_bare = P.perforation_energy(cv('skin_m'), k)
    E_brow = P.bumper_defeat_energy(2.0, case)
    out = {}
    if orient == 'BROADSIDE':
        for name, A in side.items():
            Ef = P.perforation_energy(0.001, k) if name == 'radiator_faces' else E_bare
            out['flip_side'] = out.get('flip_side', 0.0) + A * sum(P.N_pop(2 * Ef / (v * v + P.VG[p] ** 2), r, cs)[p] for p in P.POPS) * ds
    else:
        out['brow'] = P.events(F['brow'], [seg], E_brow, case)
        out['engine_fronts'] = P.events(F['engine_fronts'], [seg], E_bare, case)
        out['stern_disc'] = P.events(F['stern_disc'], [seg], E_bare, case)
    if open_windows:
        m = 2 * cv('eye_fail_J') / (v * v)
        n = sum(P.N_pop(m, r, cs)[p] for p in P.POPS)
        out['eye_windows'] = sum(math.pi * (1.25 ** 2) * max(0.0, c) for c in open_windows) * n * ds
    return out


def open_windows(st):
    """Projected window areas facing the stream: cos of the angle between each open window's axis and the incoming-dust source."""
    out = []
    for e in st['eye'].values():
        if e['lid'] == 'OPEN' and e['state'] in ('FORWARD', 'OFF_AXIS', 'AFT'):
            # window axis in the body frame at polar angle from +X; the dust comes from the velocity direction (body angle body_deg)
            out.append(math.cos(math.radians(e['polar_deg'] - st['body_deg'])))
    return out


def hazard_per_h(items, st, case='NOMINAL'):
    """Breaching grains per hour on whatever leads right now (Science Baseline): the particle density of the replay follows it."""
    if st['v'] <= 0 or st['t'] < 0:
        return 0.0
    s1 = dict(st, t=st['t'] + 3600.0, x=st['x'] + st['v'] * 3600.0)
    return sum(v for k, v in dust_step(items, case, st, s1, []).items() if k != 'eye_windows')


# ---------- 6. sampling, rows and summaries ---------------------------------------------------------------------------------------
def sample_times(T):
    ts = set()
    for sp in T.spans:
        n = {'ACCELERATION': 40, 'BRAKING': 40, 'ENGINE-OUT': 26, 'COAST': 8, 'SURVEY': 6, 'FLIP': 31, 'FAULT': 16, 'DEPARTURE': 2, 'ARRIVAL': 2}[sp['phase']]
        if sp['phase'] == 'BRAKING' and sp['display_s'] < cv('display_s')['BRAKING']:
            n = max(16, int(40 * sp['display_s'] / cv('display_s')['BRAKING']))
        for i in range(n + 1):
            ts.add(sp['t0'] + (sp['t1'] - sp['t0']) * i / n)
    for e in T.ev:
        for i in range(5):
            ts.add(e['t0'] + e['dur'] * i / 4)
    for _, t in T.marks:
        ts.add(t)
    return sorted({round(t, 1) for t in ts if T.spans[0]['t0'] <= t <= T.t_end})


def display_clock(T):
    """Knots (mission t, display s): linear inside each span."""
    knots = [(T.spans[0]['t0'], 0.0)]
    d = 0.0
    for sp in T.spans:
        d += sp['display_s']
        knots.append((sp['t1'], d))
    return knots


def to_display(knots, t):
    for (t0, d0), (t1, d1) in zip(knots, knots[1:]):
        if t <= t1:
            return d0 + (d1 - d0) * (t - t0) / (t1 - t0) if t1 > t0 else d1
    return knots[-1][1]


def run(s, sc, items, dpa1, case='NOMINAL', fine=6):
    T = build_timeline(s, sc)
    ts = sample_times(T)
    rows, cum = [], {}
    prev = state(T, ts[0])
    tau_lag = 0.0
    for i, t in enumerate(ts):
        st = state(T, t) if i else prev
        if i:
            # integrate dust and proper time on a finer grid between rows
            t0 = ts[i - 1]
            a = prev
            for kk in range(1, fine + 1):
                b = state(T, t0 + (t - t0) * kk / fine) if kk < fine else st
                for key, val in dust_step(items, case, a, b, open_windows(a)).items():
                    cum[key] = cum.get(key, 0.0) + val
                vm = 0.5 * (a['v'] + b['v'])
                tau_lag += (b['t'] - a['t']) * (1 - math.sqrt(1 - (vm / C) ** 2))
                a = b
        st['cum'] = dict(cum)
        st['tau_lag_s'] = tau_lag
        st['haz_per_h'] = hazard_per_h(items, st, case)
        rows.append(st)
        prev = st
    return T, rows


def summary(s, T, rows):
    m = dict(T.marks)
    k_end = rows[-1]
    acc = [g for g in T.segs if g['kind'] == 'burn' and g['phase'] == 'ACCELERATION'][0]
    brakes = [g for g in T.segs if g['kind'] == 'burn' and g['phase'] == 'BRAKING']
    acc_end = seg_state(acc, acc['t1'] - acc['t0'])
    prop_a = (acc['m0'] - acc_end['m']) / 1e3
    prop_b = (acc_end['m'] - k_end['m']) / 1e3
    b0 = seg_state(brakes[0], 0.0); b1 = seg_state(brakes[-1], brakes[-1]['t1'] - brakes[-1]['t0'])
    ta = acc['t1'] - acc['t0']
    tb = sum(g['t1'] - g['t0'] for g in brakes)
    vmax = max(r['v'] for r in rows)
    amax = max(r['a'] for r in rows)
    Fmax = max(r['F'] for r in rows)
    jet_J = 0.5 * s['ve'] ** 2 * (prop_a + prop_b) * 1e3                     # every kg leaves at the jet speed; divergence wastes, never adds
    fusion_J = jet_J * s['fusion_TW'] / s['jet_TW']
    d_m = k_end['x']
    return dict(
        v_max_c=vmax / C, v_end_m_s=k_end['v'], reaches_target=abs(vmax - V_TARGET) < 1e-6 * V_TARGET,
        accelerate=dict(days=ta / DAY, propellant_t=prop_a, thrust_start_MN=T.kin(0.0)['F'] / 1e6,
                        a_start_g=T.kin(0.0)['F'] / T.kin(0.0)['m'] / G0, a_end_g=acc_end['F'] / acc_end['m'] / G0,
                        distance_AU=acc_end['x'] / AU),
        coast=dict(days=(m['flip_start'] - m['cutoff_accel']) / DAY, distance_AU=(m['flip_start'] - m['cutoff_accel']) * V_TARGET / AU),
        flip_s=m['flip_end'] - m['flip_start'],
        brake=dict(days=tb / DAY, propellant_t=prop_b, thrust_start_MN=b0['F'] / 1e6, a_start_g=b0['F'] / b0['m'] / G0, a_end_g=b1['F'] / b1['m'] / G0,
                   distance_AU=(d_m - b0['x']) / AU),
        unlit_fault_h=((m['relight'] - m['power_loss']) / 3600) if 'power_loss' in m else 0.0,
        trip_days=(m['cutoff_brake']) / DAY, distance_AU=d_m / AU, r_end_AU=k_end['r'],
        departure_t=s['departure_t'], end_t=k_end['m'] / 1e3, propellant_t=prop_a + prop_b,
        propellant_left_t=k_end['m'] / 1e3 - s['dry_t'], max_thrust_MN=Fmax / 1e6, max_accel_g=amax / G0,
        within_verified_rating=Fmax / 1e6 <= sv('thrust_cap_MN') + 1e-6, within_design_g=amax / G0 <= sv('design_accel_g') + 1e-9,
        jet_energy_EJ=jet_J / 1e18, fusion_energy_EJ=fusion_J / 1e18, dhe3_burned_t=fusion_J / E_DHE3 / 1e3,
        ship_clock_behind_min=rows[-1]['tau_lag_s'] / 60.0, exposure=rows[-1]['cum'])


# ---------- 7. compact export for the page and the film --------------------------------------------------------------------------
ENUMS = dict(phase=['DEPARTURE', 'ACCELERATION', 'COAST', 'SURVEY', 'FLIP', 'BRAKING', 'ENGINE-OUT', 'FAULT', 'ARRIVAL'],
             mode=['STOWED', 'ACCELERATION', 'COAST', 'COAST_SURVEY', 'FLIP', 'BRAKING', 'OFF_AXIS_OBSERVATION', 'ENGINE_OUT', 'FAULT_POWER_LOSS'],
             attitude=['BOW_FIRST', 'BROADSIDE', 'ENGINE_FIRST'], plume=['OFF', 'NARROW', 'WIDE'],
             l4_state=['NARROW_LATCHED', 'UNLATCHING', 'TRANSIT_TO_WIDE', 'LATCHING', 'VERIFY', 'WIDE_LATCHED', 'TRANSIT_TO_NARROW'],
             eye_state=['STOWED', 'DEPLOYING', 'FORWARD', 'AFT', 'OFF_AXIS', 'STOWING', 'POWER_LOSS'], lid=['CLOSED', 'OPENING', 'OPEN', 'CLOSING'],
             lance_state=['STOWED', 'DEPLOYING', 'DEPLOYED', 'RETRACTING', 'POWER_LOSS'], field=['OFF', 'STANDBY', 'ON', 'DECAYING'],
             fwd=['OFF', 'ON', 'DECAYING'], wells=['CLOSED', 'OPEN'])
EXPOSURE_KEYS = ('brow', 'engine_fronts', 'stern_disc', 'flip_side', 'eye_windows')


def columns(rows, knots):
    E = {k: {v: i for i, v in enumerate(vals)} for k, vals in ENUMS.items()}
    col = {k: [] for k in ('t', 'disp', 'phase', 'mode', 'attitude', 'body_deg', 'v', 'a', 'x', 'r', 'm', 'F', 'power', 'l4', 'l4_state', 'fwd',
                           'wells', 'lance', 'lance_state', 'field', 'haz', 'lag')}
    for e in ENGINES:
        col['p_' + e] = []
    for j in TURRETS:
        for f in ('h', 'p', 'lid', 's'):
            col[f'{j}_{f}'] = []
    for key in EXPOSURE_KEYS:
        col['x_' + key] = []
    for r in rows:
        col['t'].append(round(r['t'], 1)); col['disp'].append(round(to_display(knots, r['t']), 3))
        for k in ('phase', 'mode', 'attitude'):
            col[k].append(E[k][r[k]])
        col['body_deg'].append(round(r['body_deg'], 2)); col['v'].append(round(r['v'], 1)); col['a'].append(_r(r['a'], 5))
        col['x'].append(_r(r['x'] / AU, 7)); col['r'].append(_r(r['r'], 7)); col['m'].append(round(r['m'] / 1e3, 2)); col['F'].append(round(r['F'] / 1e6, 4))
        col['power'].append(round(r['power_share'], 4)); col['l4'].append(round(r['l4'], 4)); col['l4_state'].append(E['l4_state'][r['l4_state']])
        col['fwd'].append(E['fwd'][r['fwd_lance']]); col['wells'].append(E['wells'][r['wells']])
        col['lance'].append(round(r['lance']['extension_frac'], 4)); col['lance_state'].append(E['lance_state'][r['lance']['state']])
        col['field'].append(E['field'][r['lance']['field']]); col['haz'].append(_r(r['haz_per_h'], 4)); col['lag'].append(round(r['tau_lag_s'], 1))
        for e in ENGINES:
            col['p_' + e].append(E['plume'][r['plumes'][e]])
        for j in TURRETS:
            ey = r['eye'][j]
            col[f'{j}_h'].append(round(ey['hinge_deg'], 2)); col[f'{j}_p'].append(round(ey['polar_deg'], 2))
            col[f'{j}_lid'].append(E['lid'][ey['lid']]); col[f'{j}_s'].append(E['eye_state'][ey['state']])
        for key in EXPOSURE_KEYS:
            col['x_' + key].append(_r(r['cum'].get(key, 0.0), 4))
    return col


def film_rows(T, rows, knots, fps=4):
    """PROTECTION_STATE rows on the display clock (DPA-3 field names plus the mission telemetry), for DPA-5."""
    total = knots[-1][1]
    ts = [r['t'] for r in rows]; ds = [to_display(knots, t) for t in ts]
    out = []
    n = int(total * fps) + 1
    for i in range(n):
        d = i / fps
        t = next((t0 + (t1 - t0) * (d - d0) / (d1 - d0) for (t0, d0), (t1, d1) in zip(knots, knots[1:]) if d <= d1 and d1 > d0), knots[-1][0])
        st = state(T, t)
        j = max(0, min(len(ds) - 2, next((k for k in range(len(ds) - 1) if ds[k + 1] >= d), len(ds) - 2)))
        u = (d - ds[j]) / (ds[j + 1] - ds[j]) if ds[j + 1] > ds[j] else 0.0
        cum = {k: rows[j]['cum'].get(k, 0.0) + u * (rows[j + 1]['cum'].get(k, 0.0) - rows[j]['cum'].get(k, 0.0)) for k in EXPOSURE_KEYS}
        out.append(_r(dict(display_s=d, frame_24fps=int(round(d * 24)) + 1, t_s=t, phase=st['phase'], mode=st['mode'], attitude=st['attitude'],
                           velocity_body=st['velocity_body'], incoming_dust_body=st['incoming_dust_body'], thrust_on_ship=st['thrust_on_ship'],
                           l4_stroke_frac=st['l4'], plumes=st['plumes'],
                           eye={j_: dict(hinge_deg=e['hinge_deg'], polar_deg=e['polar_deg'], lid=e['lid'], state=e['state']) for j_, e in st['eye'].items()},
                           lance=st['lance'], speed_c=st['v'] / C, accel_g=st['a'] / G0, distance_AU=st['x'] / AU, r_AU=st['r'], mass_t=st['m'] / 1e3,
                           thrust_MN=st['F'] / 1e6, exposure_nominal=cum), 5) | dict(t_s=round(t, 1)))
    return out


# ---------- 8. checks (state transitions and interlocks) --------------------------------------------------------------------------
def interlocks(T, rows):
    """Every DPA-2 and DPA-3 interlock on every row; returns a list of violations (empty when clean)."""
    bad = []
    for r in rows:
        burning = r['F'] > 0
        if burning and r['l4_state'] not in ('NARROW_LATCHED', 'WIDE_LATCHED'):
            bad.append((r['t'], 'L4 not latched under thrust'))
        if burning and any(p == 'WIDE' for p in r['plumes'].values()) and r['l4'] < 1 - 1e-9:
            bad.append((r['t'], 'WIDE plume without L4 at WIDE'))
        if burning and any(p == 'NARROW' for p in r['plumes'].values()) and r['l4'] > 1e-9:
            bad.append((r['t'], 'NARROW plume with L4 moved'))
        for j, e in r['eye'].items():
            if burning and e['state'] in ('DEPLOYING', 'STOWING'):
                bad.append((r['t'], f'{j} arm swings under thrust'))
            if e['lid'] != 'CLOSED' and e['state'] not in ('FORWARD', 'OFF_AXIS', 'AFT', 'POWER_LOSS'):   # power loss: spring-closes while stowing
                bad.append((r['t'], f'{j} lid open with the arm not latched deployed'))
            if burning and e['lid'] == 'OPEN' and e['state'] == 'OFF_AXIS' and r['body_deg'] > 135:
                off = abs(180.0 - e['polar_deg'])            # angle off the braking velocity (body -X)
                excl = (D1.cv('theta_wide_deg') if any(p == 'WIDE' for p in r['plumes'].values()) else D1.cv('theta_narrow_deg')) + 2.0
                if off < excl:
                    bad.append((r['t'], f'{j} looks into the plume exclusion cone'))
        deployed = sum(e['state'] != 'STOWED' for e in r['eye'].values())
        if deployed > 2:
            bad.append((r['t'], 'more than two turrets out'))
        if burning and r['lance']['state'] in ('DEPLOYING', 'RETRACTING'):
            bad.append((r['t'], 'Lance moves under thrust'))
        if r['lance']['field'] == 'ON' and r['lance']['state'] != 'DEPLOYED':
            bad.append((r['t'], 'Lance field ON while not deployed'))
        if not burning and r['v'] <= 0 and r['t'] > 0 and r['lance']['field'] == 'ON':
            bad.append((r['t'], 'Lance field ON at rest (docking and EVA rule)'))
    return bad


def continuity(rows, dpa3):
    """The first and last rows match DPA-3's replay start (acceleration, all stowed) and safe end state."""
    kf = dpa3['replay']['keyframes']
    first, last = kf[0], kf[-1]
    def same(r, k):
        return (all(r['plumes'][e] in ('OFF', k['plumes'][e]) for e in ENGINES) and abs(r['l4'] - k['l4_stroke_frac']) < 1e-6
                and all(abs(r['eye'][j]['hinge_deg'] - k['eye'][j]['hinge_deg']) < 1e-6 and r['eye'][j]['lid'] == k['eye'][j]['lid'] for j in TURRETS)
                and abs(r['lance']['extension_frac'] - k['lance']['extension_frac']) < 1e-6)
    return dict(start_matches_dpa3_frame_1=same(rows[0], first), end_matches_dpa3_safe=same(rows[-1], last))


# ---------- 9. build -----------------------------------------------------------------------------------------------------------------
def inputs_hash():
    h = hashlib.sha256()
    for p in [Path(__file__), DPA1_DIR / 'model.py', DPA1, DPA2, DPA3, FIJI, *sorted((ROOT / 'lab/studies/dust-impacts/imports/vertex_2_6_874dca7').glob('*.py'))]:
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def drawing(dpa1, dpa2, dpa3):
    """What the page draws, all MODEL from the accepted studies (metres, ship frame, +X bow)."""
    g = dpa1['ship']
    return dict(overall=g['overall'], brow=g['brow'], eye_wells=g['eye'], fwd_lance=g['lance'], blades=g['blades'], rings=g['rings'],
                engines=[dict(id=e['engine'], az=e['azimuth_deg'], l4_aft_x=e['l4_aft_x'], exit_x=e['exit'][0], exit_r=e['exit_r']) for e in g['engines']],
                engine_r=g['engine_envelope_r'], pitch_r=g['pitch_radius_m'], cant_deg=g['cant_deg'], hub_aft_x=dpa3['lance']['root_x'],
                l4_wide_m=dpa2['stroke']['wide_m'], theta_deg=dict(NARROW=D1.cv('theta_narrow_deg'), WIDE=D1.cv('theta_wide_deg')),
                plume_r0=D1.cv('plume_r0_m'),
                turret=dict(hinge_x=dpa3['turret']['base']['hinge_x'], hinge_r=dpa3['turret']['base']['hinge_r'], arm=5.0, head_r=1.6, head_len=4.0),
                stern_lance=dict(root_x=dpa3['lance']['root_x'], stowed_tip_x=dpa3['lance']['stowed_tip_x'], deployed_tip_x=dpa3['lance']['deployed_tip_x']),
                hull=dict(radius=6.5, fwd_x=g['brow']['rim_aft_x'], aft_x=dpa3['lance']['root_x']))


def build():
    s = ship()
    dpa1 = json.loads(DPA1.read_text()); dpa2 = json.loads(DPA2.read_text()); dpa3 = json.loads(DPA3.read_text())
    items = dust_items(dpa1)
    scen, checks, film, cols = [], {}, None, {}
    for sc in SCENARIOS:
        T, rows = run(s, sc, items, dpa1)
        knots = display_clock(T)
        sm = summary(s, T, rows)
        # LOW and HIGH brackets of the totals (same timeline, other dust environments)
        bracket = {}
        for case in ('LOW', 'HIGH'):
            _, rr = run(s, sc, items, dpa1, case=case, fine=3)
            bracket[case] = rr[-1]['cum']
        sm['exposure_low'], sm['exposure_high'] = bracket['LOW'], bracket['HIGH']
        bad = interlocks(T, rows)
        checks[sc['id']] = dict(interlock_violations=len(bad), first=bad[:3], **continuity(rows, dpa3),
                                monotonic_mass=all(b['m'] <= a['m'] + 1e-6 for a, b in zip(rows, rows[1:])),
                                v_end_zero=abs(rows[-1]['v']) < 1e-3, reaches_target=sm['reaches_target'])
        scen.append(dict(id=sc['id'], title=sc['title'], line=sc['line'], profile=sc['profile'], brake=sc['brake'], leg=sc['leg'], fault=sc['fault'],
                         spans=[_span(sp) for sp in T.spans], marks={k: round(v, 1) for k, v in T.marks},
                         clock=[[round(t, 1), round(d, 3)] for t, d in knots], summary=_r(sm), rows=None))
        cols[sc['id']] = columns(rows, knots)
        if sc['id'] == 'ref':
            film = dict(scenario='ref', fps_keys=4, film_fps=24, knots=[[round(t, 1), round(d, 3)] for t, d in knots],
                        spans=[_span(sp) for sp in T.spans], rows=film_rows(T, rows, knots))
    ref = next(x for x in scen if x['id'] == 'ref')['summary']
    dpa1_leg = dpa1['plume']
    out = dict(
        study='lab/studies/mission-replay (DPA-4, issue #49, program #45)', status='CANDIDATE (nothing promoted; Science Baseline dust only)',
        contract='WF_MISSION_REPLAY', inputs_hash=inputs_hash(),
        model_base=dict(fiji_crown_json=s['inputs_hash'], configuration=s['config'], dpa1=dpa1['inputs_hash'], dpa2=dpa2['inputs_hash'],
                        dpa3=dpa3['inputs_hash'], baseline=json.loads((ROOT / 'references' / 'baselines.json').read_text())['current']),
        sources={k: dict(value=v[0], why=v[1]) for k, v in SRC.items()},
        assumptions={k: dict(value=v[0], why=v[1]) for k, v in CAND.items()},
        drive=_r(dict(ve_m_s=s['ve'], wide_ratio=s['wide_ratio'], rating_MN=s['rating_MN'], flow_rated_kg_s=s['flow_rated'], jet_TW=s['jet_TW'],
                      fusion_TW=s['fusion_TW'], departure_t=s['departure_t'], dry_t=s['dry_t'], cap_MN=sv('thrust_cap_MN'),
                      cap_flow_kg_s=sv('thrust_cap_MN') * 1e6 / s['ve'], cap_power_share=sv('thrust_cap_MN') * 1e6 / s['ve'] / s['flow_rated'],
                      four_burn_v_c=s['four_burn_v_c'], four_burn_margin_t=s['margin_t'], dhe3_J_kg=E_DHE3)),
        dpa1_comparison=_r(dict(note='DPA-1 flew the single leg at the unthrottled rated flow (1.952 kg/s): 0.25 g at departure rising to 0.306 g at '
                                     'the braking start, 46.1 MN throughout. Both exceed the verified structural rating; DPA-4 holds 21.77 MN.',
                                accelerate_days=dpa1_leg['accelerate']['days'], brake_days_wide=dpa1_leg['braking']['WIDE']['braking_days'],
                                brake_start_g_wide=dpa1_leg['braking']['WIDE']['accel_start_g'], propellant_t=dpa1_leg['accelerate']['propellant_t']
                                + dpa1_leg['braking']['WIDE']['braking_propellant_t'])),
        ship=_r(drawing(dpa1, dpa2, dpa3)), enums=ENUMS, exposure_keys=list(EXPOSURE_KEYS),
        exposure_labels=dict(brow='Brow (2 m stand-off), bow first', engine_fronts='engine fronts (L4 loops lead), engine first',
                             stern_disc='rest of the stern disc, engine first', flip_side='whole side in the flip (blades, hull, Brow edge)',
                             eye_windows='open EYE windows (grains above 100 J)'),
        target_events=P.TARGET, scenarios=scen, checks=checks,
        headline=_r(dict(v_c=ref['v_max_c'], trip_days=ref['trip_days'], accelerate_days=ref['accelerate']['days'], brake_days=ref['brake']['days'],
                         propellant_t=ref['propellant_t'], end_t=ref['end_t'], engine_fronts=ref['exposure'].get('engine_fronts', 0.0),
                         stern_disc=ref['exposure'].get('stern_disc', 0.0), max_thrust_MN=ref['max_thrust_MN'], max_accel_g=ref['max_accel_g'])))
    keep = {x['id']: {k: x[k] for k in ('spans', 'marks', 'clock')} for x in scen}
    out = _r(out)
    for x in out['scenarios']:
        x['rows'] = cols[x['id']]                 # rounded per column in columns(); the 5-digit rounding would merge mission times
        for k, v in keep[x['id']].items():        # mission times stay at 0.1 s for the same reason (a 300 s flip at day 80)
            x[k] = v
    return out, film


def main():
    out, film = build()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'dpa4.json').write_text(json.dumps(out, separators=(',', ':')) + '\n')
    (HERE / 'results' / 'dpa4_film.json').write_text(json.dumps(dict(study=out['study'], inputs_hash=out['inputs_hash'], note=(
        'PROTECTION_STATE rows of the reference scenario on the display clock (4 keyframes per display second; the film runs at 24 fps and '
        'interpolates). Same field names as DPA-3 replay.keyframes plus mission telemetry. Time is compressed by span (knots: mission s, '
        'display s); every frame must say so.'), **film), separators=(',', ':')) + '\n')
    h = out['headline']
    print(json.dumps(dict(headline=h, checks={k: {kk: vv for kk, vv in v.items() if kk != 'first'} for k, v in out['checks'].items()},
                          scenarios={x['id']: dict(trip_d=x['summary']['trip_days'], acc_d=x['summary']['accelerate']['days'],
                                                   brk_d=x['summary']['brake']['days'], prop=x['summary']['propellant_t'],
                                                   maxF=x['summary']['max_thrust_MN'], maxg=x['summary']['max_accel_g'],
                                                   ef=x['summary']['exposure'].get('engine_fronts'), sd=x['summary']['exposure'].get('stern_disc'),
                                                   brow=x['summary']['exposure'].get('brow'), flip=x['summary']['exposure'].get('flip_side'),
                                                   eye=x['summary']['exposure'].get('eye_windows'), rows=len(x['rows']['t'])) for x in out['scenarios']}),
                     indent=1))
    print('bytes', (HERE / 'results' / 'dpa4.json').stat().st_size, (HERE / 'results' / 'dpa4_film.json').stat().st_size)


if __name__ == '__main__':
    main()
