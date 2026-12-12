"""DUST-4 (issue #65, program #61): the integrated dust protection architecture of G.U. WAYFARER 001. Standard library only.

    python3 lab/studies/dust-protection-system/architecture.py     writes results/architecture.json and figures/*.svg (about 5 s)

The synthesis of the three DUST records under evidence/ (physics #62, inventory #63, visual explanation #64). It reads them and the DPA
results they pin, and computes only what a recommendation needs and no earlier record had:

1. the passive stern protection that DPA-1 left unsized (decision D5): a stand-off annulus over the stern disc and sacrificial armour
   on the engine fronts, sized with the same dust-impacts rules on the same DPA-4 timeline the earlier counts came from (the counts are
   reproduced first, and the run stops if they differ);
2. the bow-first stand-off the Brow would need, the flip's exposure per hour if it hangs, the out-of-ecliptic lever (NOMINAL_HILAT), and
   the momentum an early sideways push needs at a given detection range (THEORY);
3. the mass, mission, power and heat lines of the recommended architecture against the released and candidate budgets.

Everything else in results/architecture.json (layers, roles, state matrix, emergencies, alternatives, decisions) is the authored
architecture contract of this study (CANDIDATE), written here so the page and DUST-5/6 read one file.

Classes: SOURCE (parameter file, released), MODEL (read from a DPA result), THEORY, ESTIMATE (a calculation here on the extrapolated
dust-impacts rules; ranking, not capability), CANDIDATE (a choice of this study), FICTIONAL (a proposed Fiction Delta, zero credit),
OPEN. Nothing here is canon or credited protection; no geometry, parameter, register or Drive value changes.
"""
import hashlib
import json
import math
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'lab' / 'studies' / 'mission-replay'))
import replay as R  # noqa: E402  (DPA-4: timeline, faces and the dust-impacts rules as R.P)

P = R.P
EVID = HERE / 'evidence'
PHYS = EVID / 'physics' / 'examples.json'
INV = EVID / 'inventory' / 'inventory.json'
VIS = EVID / 'visual-explanation' / 'figures' / 'sources.json'
DPA1 = ROOT / 'lab' / 'studies' / 'directional-protection' / 'results' / 'dpa1.json'
DPA4 = ROOT / 'lab' / 'studies' / 'mission-replay' / 'results' / 'dpa4.json'
DPA6 = ROOT / 'lab' / 'studies' / 'dpa-integration' / 'results' / 'dpa6.json'
SPEC = ROOT / 'data' / 'wayfarer_3d.toml'
PIN_DPA4 = 'd9f05f0d9d3053e4'
CASES = ('LOW', 'NOMINAL', 'HIGH')
C = 299792458.0
V = 0.016 * C
RULE = P.TARGET

# ---------- colours and roles (DUST-3 visual language, docs/WEB_IDENTITY.md tokens) -------------------------------------------------------
BG, PANEL, PANEL2, LINE = '#0A0F15', '#121A24', '#1B2633', '#2A3747'
INK, MUTED, BRIGHT = '#DCE5EF', '#9AA9BA', '#D8EAFF'
ROLE = {'PASSIVE': ('#E7C876', 'Passive interception'), 'SENSING': ('#59E7EF', 'Environmental sensing'),
        'CHARGED': ('#8C83C5', 'Charged matter'), 'NEUTRAL': ('#C5C5C8', 'Neutral material'),
        'FICTION': ('#D99AC9', 'Fictional active mitigation'), 'OPS': ('#8FD18B', 'Operations and leg geometry')}
RED, YELLOW, GREEN = '#E06C6C', '#E7C876', '#8FD18B'
FONT = 'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"'


def _h(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def _r(x, n=4):
    if isinstance(x, float):
        return float(f'{x:.{n}g}') if x else 0.0
    if isinstance(x, dict):
        return {k: _r(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_r(v, n) for v in x]
    return x


# ---------- 1. the DPA-4 timeline as dust segments (same sampling as replay.run) ---------------------------------------------------------
def segments(s, sc, fine=6):
    T = R.build_timeline(s, sc)
    ts = R.sample_times(T)
    out, prev = [], R.state(T, ts[0])
    for i in range(1, len(ts)):
        for kk in range(1, fine + 1):
            b = R.state(T, ts[i - 1] + (ts[i] - ts[i - 1]) * kk / fine)
            a, dt = prev, b['t'] - prev['t']
            if dt > 0 and a['t'] >= 0:
                v = max(0.5 * (a['v'] + b['v']), 1.0)
                r = max(0.5 * (a['r'] + b['r']), 0.05)
                flip = a['attitude'] == 'BROADSIDE' or b['attitude'] == 'BROADSIDE' or a['mode'] == 'FLIP'
                o = 'BROADSIDE' if flip else ('ENGINE_FIRST' if a['body_deg'] > 90 else 'BOW_FIRST')
                out.append(dict(phase=a['phase'], orient=o, r=r, v=v, ds=v * dt, dt=dt))
            prev = b
    return out


def stern_and_bow(F, segs, case, stern_S=None, armour_t=None):
    """Expected breaching grains on the three leading faces. Without arguments: the DPA-4 bare faces (5 mm skin) and the 2 m Brow.
    With a stand-off for the stern disc and an armour thickness for the engine fronts: the same faces behind that protection."""
    k = P.K_CRATER[case]
    E_bare = P.perforation_energy(0.005, k)
    E_disc = P.bumper_defeat_energy(stern_S, case) if stern_S else E_bare
    E_eng = P.perforation_energy(armour_t, k) if armour_t else E_bare
    return dict(brow=P.events(F['brow'], segs, P.bumper_defeat_energy(2.0, case), case),
                engine_fronts=P.events(F['engine_fronts'], segs, E_eng, case),
                stern_disc=P.events(F['stern_disc'], segs, E_disc, case))


def passive_stern(F, segs, geo):
    """D5 sized for one leg: the smallest stern-disc stand-off and engine-front armour that meet the 0.1 rule, per dust case."""
    room = geo['blades']['hot_aft_x'] - max(e['exit'][0] for e in geo['engines'])     # hull/blade aft end to the engine exit plane
    out = {}
    for case in CASES:
        S = P.required_standoff(F['stern_disc'], segs, case)
        bump, wall = P.bumper_kg_m2(S, case) if S else (None, None)
        arm = P.armour_thickness(F['engine_fronts'], segs, case)
        mono = P.armour_thickness(F['stern_disc'], segs, case)
        disc_t = F['stern_disc']['area_m2'] * (bump + wall) / 1e3 if S else None
        out[case] = dict(
            standoff_m=S, fits_before_exit_plane=(S is not None and S <= room), room_m=room,
            bumper_kg_m2=bump, wall_kg_m2=wall, annulus_panel_t=disc_t,
            engine_armour_m=arm.get('t_m'), engine_armour_t=arm.get('mass_t'),
            disc_monolithic_m=mono.get('t_m'), disc_monolithic_t=mono.get('mass_t'),
            total_panel_t=(disc_t + arm['mass_t']) if (S and arm.get('mass_t')) else None)
    return out


def required_brow(F, segs):
    out = {}
    for case in CASES:
        S = P.required_standoff(F['brow'], segs, case)
        out[case] = dict(standoff_m=S, fits_in_envelope=None if S is None else S <= 12.0,
                         note='the forward Lance (12 m) is the only structure ahead of the Brow inside the 390 m envelope')
    return out


def deflection():
    """THEORY: sideways speed a grain needs to miss the 45 m Brow disc, by detection range; the momentum share, never an effector."""
    rows = []
    for L in (1e3, 1e5, 1e6, 1e7):
        t = L / V
        dv = 45.0 / t
        rows.append(dict(range_km=L / 1e3, warning_s=t, sideways_m_s=dv, share_of_momentum=dv / V,
                         impulse_56um_N_s=2.299e-10 * dv))
    return dict(rows=rows, note='A push early enough needs little momentum (45 m over the range); the gate is detection at that range, '
                                'which no reviewed source demonstrates for grains of 50 µm (DUST-1 section 4). Momentum goes into whatever '
                                'pushes (ablation vapour or a field source); this sets no effector value.')


# ---------- 2. the authored architecture (CANDIDATE) ---------------------------------------------------------------------------------------
THREATS = [
    dict(id='T1', name='Gas and fine dust', size='interstellar gas; grains below about 1e-12 kg (10 µm)', hazard='erosion, sputtering and window '
         'pitting summed over the leg; no single breach', evidence='MEASURED density, THEORY consequence; gas erosion uncounted (DUST-1 C9)',
         response=['L01', 'L06', 'L12'], residual='uncounted surface erosion (gas 0.018 W/m2 at cruise)'),
    dict(id='T2', name='Breaching grains', size='56 µm (0.23 µg) up to the 2 m stand-off limit, about 7 µg at cruise', hazard='perforates '
         'a bare 5 mm face; thousands on a leg, untrackable', evidence='EXTRAPOLATION (damage rules 40-480x above tests)',
         response=['L01', 'L02', 'L03', 'L04', 'L12'], residual='bow first above the 2 m Brow limit; stern by D5 sizing'),
    dict(id='T3', name='Grains beyond the stand-off', size='about 7 µg to 1 mg', hazard='defeat the 2 m Brow stand-off; rare; no detection '
         'evidence at useful range', evidence='EXTRAPOLATION; Kuiper-belt tail slope moves counts about 30x (DUST-1 C4)',
         response=['L05', 'L12', 'L13'], residual='GAP-BOW: 6,714 on the reference leg; no credited response exists'),
    dict(id='T4', name='Resolvable objects', size='large enough to be tracked in time (detection range OPEN)', hazard='structural loss',
         evidence='THEORY for avoidance; detection range and close-in mitigation OPEN (OD-021)', response=['L07', 'L08', 'L09'],
         residual='forward only: nothing tracks or acts aft while braking under thrust'),
    dict(id='T5', name='Charged and ionised matter', size='impact residue, plume residue, natural plasma', hazard='the part of T2-T4 after a '
         'disruption; still carries the grain momentum', evidence='THEORY (rigidity about 1 T m for a 20 u ion); field OPEN (OD-018)',
         response=['L10', 'L11', 'L14'], residual='credited zero everywhere'),
    dict(id='T6', name='Unknowns and faults', size='sensor loss, power loss, hung flip, damage beyond repair', hazard='protection or '
         'awareness lost when it is needed', evidence='MODEL (DPA-4 fault scenarios)', response=['L06', 'L12', 'L13', 'L15'],
         residual='awareness after the Brow closure rests on L06 alone when the turrets are stowed or unpowered'),
]

LAYERS = [
    # id, name, role, standing, acts on, elements (DUST-2), where, in which states
    dict(id='L01', name='Brow stand-off stack (disruptor layer, bumper plates, regenerative Brow)', role='PASSIVE', standing='SCIENCE_BASELINE',
         elements=['E04', 'E05', 'E06'], acts_on='neutral and charged grains, bow first', states='DEPARTURE ACCELERATION COAST COAST_SURVEY',
         note='stops grains to about 7 µg at cruise; stack OD-014; credited by the extrapolated rules only (MODEL)'),
    dict(id='L02', name='Stern annulus (new, CANDIDATE)', role='PASSIVE', standing='SCIENCE_BASELINE', elements=['E17'],
         acts_on='neutral and charged grains, engine first', states='BRAKING ENGINE_OUT FAULT_POWER_LOSS',
         note='segmented bumper petals over the stern disc outside the plume cones, a stand-off ahead of the blade and hull aft ends, '
              'sized here (D5)'),
    dict(id='L03', name='Engine-front sacrificial armour (new, CANDIDATE)', role='PASSIVE', standing='SCIENCE_BASELINE', elements=['E17'],
         acts_on='grains on the L4 loops, seats and cowls', states='BRAKING ENGINE_OUT FAULT_POWER_LOSS',
         note='no stand-off is possible: the volume ahead of the engine fronts is the plume; replaceable plates, sized here (D5)'),
    dict(id='L04', name='Protected shadow and attitude', role='PASSIVE', standing='SCIENCE_BASELINE', elements=['E13'],
         acts_on='geometry: keeps everything else behind L01 or L02', states='all but FLIP', note='0.2 deg attitude; OD-015'),
    dict(id='L05', name='Dustbreak Veil (far stand-off cloud)', role='FICTION', standing='FICTION_DELTA_ZERO_CREDIT', elements=['E02'],
         acts_on='neutral grains, bow first, far ahead', states='ACCELERATION COAST (where the mission state permits)',
         note='physically a Whipple stand-off of kilometres; its parameters are OPEN (Eye 40!E34); never aft: the braking plume fills '
              'the volume ahead of the stern'),
    dict(id='L06', name='Strike Net: fixed passive impact sensing (new, CANDIDATE)', role='SENSING', standing='SCIENCE_BASELINE',
         elements=['E10 (replaces its flux counters)', 'E18'], acts_on='information: impact rate, location and size class on the leading face',
         states='all', note='PVDF and impact-plasma tiles on the disruptor layer, the Brow rim, the stern annulus and the cowls (the '
              'principle of the New Horizons Student Dust Counter); self-powered signal, battery-backed logging; measures, never warns'),
    dict(id='L07', name='EYE/Seraph cue and avoidance', role='SENSING', standing='SCIENCE_BASELINE', elements=['E01', 'E11'],
         acts_on='resolvable objects; course and attitude decisions', states='ACCELERATION COAST COAST_SURVEY (turrets deployed)',
         note='with the closure the EYE lives in the turrets (B3): forward watch needs a deployed turret'),
    dict(id='L08', name='Aegis Dustbreak Crown: the "dust gun" role', role='FICTION', standing='FICTION_DELTA_ZERO_CREDIT', elements=['E03'],
         acts_on='tracked small threats, bow first, close in; seeds L05', states='ACCELERATION COAST (cued by a deployed turret)',
         note='canon LOCKED engagement: local pulsed ablation/ionisation; its effect needs detection in time (OPEN) and a sideways '
              'impulse source (ablation recoil): proposed Fiction Delta FD-DUST-D, zero credit'),
    dict(id='L09', name='Course and leg geometry', role='OPS', standing='SCIENCE_BASELINE', elements=[],
         acts_on='all populations: where and how the ship meets dust', states='planning; flip timing',
         note='brake beyond the Kuiper-belt dust peak and away from the ecliptic where the destination allows; shortest flip'),
    dict(id='L10', name='Forward Lance field', role='CHARGED', standing='FICTION_DELTA_ZERO_CREDIT', elements=['E07', 'E08'],
         acts_on='charged and ionised matter only (LOCKED boundary)', states='per field_states: COAST, LOW_THRUST, HIGH_POWER',
         note='OD-018; the Lance tip is also a sacrificial first contact on the axis'),
    dict(id='L11', name='Stern Lance field', role='CHARGED', standing='FICTION_DELTA_ZERO_CREDIT', elements=['E16'],
         acts_on='charged and ionised residue ahead of the stern', states='BRAKING ENGINE_OUT', note='DPA-3 candidate; no power line yet'),
    dict(id='L12', name='Repair escalation and spares', role='PASSIVE', standing='SCIENCE_BASELINE', elements=['E19'],
         acts_on='accumulated damage', states='after the fact; no ram-face work under drive', note='OD-019; turret heads and stern petals '
              'need service items'),
    dict(id='L13', name='Emergency rules', role='OPS', standing='CANDIDATE', elements=[],
         acts_on='faults: hung flip, power loss, sensor loss, damage', states='FAULT', note='section 6 of the report'),
    dict(id='L14', name='Protective plume FD-DPA-P (selectable WIDE braking)', role='FICTION', standing='FICTION_DELTA_ZERO_CREDIT',
         elements=['E14', 'E15'], acts_on='claimed: ionised residue ahead of the stern', states='BRAKING (selected at the flip)',
         note='selectable per leg; vaporising is not removal (DUST-1 section 6); costs 6 % thrust and four-burn speed'),
    dict(id='L15', name='Protection-state interlocks', role='OPS', standing='CANDIDATE', elements=['PROTECTION_STATE'],
         acts_on='coordination', states='all', note='engines-off reconfiguration only (the flip); latched before a burn; fail-safe stow'),
]

STATE_ORDER = ['STOWED', 'ACCELERATION', 'COAST', 'COAST_SURVEY', 'FLIP', 'BRAKING', 'ENGINE_OUT', 'FAULT_POWER_LOSS']
# A = acts (leads), S = standby or ready, T = trails or blind, F = drawn as fiction (zero credit), X = not present, P = passive at rest
MATRIX = {
    'L01': 'P A A A T T T T', 'L02': 'P T T T T A A A', 'L03': 'P T T T T A A A', 'L04': 'X A A A T A A A',
    'L05': 'X F F F X X X X', 'L06': 'S A A A A A A A', 'L07': 'S A S A T T T T', 'L08': 'S F F S X X X X',
    'L09': 'X A A A A A A A', 'L10': 'X F F F F T T T', 'L11': 'X X X X S F F T', 'L12': 'A S A A A S S S',
    'L13': 'S S S S S S A A', 'L14': 'X X X X S F F X', 'L15': 'A A A A A A A A'}
SHORT = {'L01': 'Brow stand-off stack', 'L02': 'Stern annulus', 'L03': 'Engine-front armour', 'L04': 'Protected shadow, attitude',
         'L05': 'Dustbreak Veil', 'L06': 'Strike Net (fixed impact sensing)', 'L07': 'EYE/Seraph cue and avoidance',
         'L08': 'Crown: the "dust gun" role', 'L09': 'Course and leg geometry', 'L10': 'Forward Lance field', 'L11': 'Stern Lance field',
         'L12': 'Repair escalation, spares', 'L13': 'Emergency rules', 'L14': 'Protective plume FD-DPA-P (WIDE)', 'L15': 'Protection-state interlocks'}
CELL = {'A': 'acts', 'S': 'standby', 'T': 'trails or blind', 'F': 'fiction, zero credit', 'X': 'absent', 'P': 'passive, at rest'}

EMERGENCIES = [
    dict(id='M1', event='Tracked object ahead, bow first', response='EYE cue, Crown engagement if cued (FD, zero credit), attitude or course '
         'change if the warning allows; Strike Net logs', safe='Crown shuttered without a cue; turrets latched', gap='no cue with turrets stowed'),
    dict(id='M2', event='Tracked object ahead while braking', response='none can act along the velocity under thrust; cut the engines only if a '
         'turret look and a course change could follow in time', safe='stay latched; no switching under thrust', gap='GAP-VELOCITY'),
    dict(id='M3', event='Flip hangs broadside', response='finish the turn on the attitude reserve; the side has no stand-off', safe='engines '
         'stay off; L4 and the Lance complete or latch where they are', gap='exposure per hour in section 5'),
    dict(id='M4', event='Engine out in braking', response='diagonal pair lit, safed pair latched; braking time unchanged under the cap',
         safe='DPA-2 interlocks', gap='half the plume cover (fiction only); passive layers unchanged'),
    dict(id='M5', event='Power loss', response='passive layers L01-L04 unchanged; Strike Net logs on its battery; fields decay', safe='turrets '
         'spring-stow, lids close, L4 latched, Lance braked', gap='blind forward; fields gone (no credit lost: none was given)'),
    dict(id='M6', event='Sensor loss (turrets)', response='Strike Net gives rate and location; Crown stays shuttered (no cue)',
         safe='turret stows, lid closes', gap='no forward view until a turret returns'),
    dict(id='M7', event='Damage beyond repair rate', response='repair escalation; if a leading face loses its stand-off, re-plan the leg '
         '(thinner dust, different braking point)', safe='no ram-face work under drive', gap='OD-019 repair rate OPEN'),
]

ALTERNATIVES = [
    dict(id='A0', name='Released forward chain only', verdict='not enough', why='every engine-first state has no stand-off; leaves GAP-STERN '
         '(21 and 61 on the reference leg, thousands inbound)'),
    dict(id='A1', name='Passive-first layered (recommended)', verdict='RECOMMENDED', why='keeps the forward chain, adds the stern annulus, '
         'engine-front armour and the Strike Net, uses leg geometry, and draws every active effect as fiction with zero credit; the only '
         'option whose protection rests on the Science Baseline'),
    dict(id='A2', name='Active-heavy (fields and plume umbrella carry the stern)', verdict='rejected as a baseline', why='zero credit by '
         'rule; FD-DPA-P must remove 99 % to 99.998 %; fails at power loss; costs four-burn speed and Heat Debt'),
    dict(id='A3', name='Detect and deflect everywhere ("dust guns" fore and aft)', verdict='rejected', why='breaching grains are untrackable '
         '(no detection evidence for 50 µm grains); aft the plume blinds 12-32 deg around the velocity and fills the volume where an '
         'effector would act'),
    dict(id='A4', name='Veil everywhere', verdict='forward only', why='a released cloud ahead of the braking stern lies in the exhaust'),
    dict(id='A5', name='Operations only (leg geometry, short flip)', verdict='part of A1', why='the cheapest lever, but bow first it cannot '
         'reach 0.1 without a far stand-off'),
    dict(id='A6', name='Monolithic armour, no stand-off', verdict='rejected for the disc', why='several times the stand-off annulus mass on '
         'the same disc (section 4)'),
]

DECISIONS = [
    dict(id='K1', decision='Adopt the passive-first layered architecture A1 as the DUST program direction for DUST-5 and DUST-6',
         recommended='yes', owner='author', blocks='DUST-5 geometry'),
    dict(id='K2', decision='Passive stern protection (D5): stern annulus plus engine-front armour, sized on the reference leg, NOMINAL dust',
         recommended='yes, as a CANDIDATE band; inbound Kuiper-belt braking stays a residual handled by K3', owner='author', blocks='DUST-5'),
    dict(id='K3', decision='Brake beyond the Kuiper-belt dust peak and away from the ecliptic where a destination allows (leg-geometry rule)',
         recommended='yes, as a mission rule; the destination is OPEN in canon', owner='author / canon', blocks='none'),
    dict(id='K4', decision='"Dust guns" are the Crown role: forward, close in, cued, fiction with zero credit (FD-DUST-D); no stern effector',
         recommended='yes', owner='author', blocks='DUST-6 wording'),
    dict(id='K5', decision='Strike Net: fixed passive impact sensors replace the retired EYE-lance flux counters; not an EYE optic, so not a fifth '
         'sensor under the LOCKED four-facet rule', recommended='yes; confirm the reading of the rule', owner='author', blocks='DUST-5'),
    dict(id='K6', decision='Wide braking plume selectable per leg: NARROW default for four-burn accounting, WIDE allowed on the single leg, '
         'FD-DPA-P drawn and never counted', recommended='yes', owner='author', blocks='none'),
    dict(id='K7', decision='Design dust case: size to NOMINAL, report LOW and HIGH as the band, HIGH as a conditional stress test',
         recommended='yes (as dust-impacts and DUST-1 C2/C3)', owner='author', blocks='DUST-5 sizing'),
    dict(id='K8', decision='Engine-front armour on the moving L4 carriage or on a fixed cowl ring', recommended='fixed cowl ring for DUST-5 '
         'to study (keeps the carriage load unchanged); OPEN', owner='DUST-5', blocks='DUST-5'),
    dict(id='K9', decision='Register the proposed rows (GAP-DUST-BOW, FD-DUST-D, FD-DUST-V) with the DPA rows of option I5',
         recommended='later, as its own protected-path change', owner='author', blocks='nothing physical'),
]

FD_ROWS = [
    dict(id='FD-DUST-D', title='Crown close-in deflection: a tracked grain is pushed aside early by ablation recoil', principle='ablation '
         'recoil (laser-ablation propulsion is demonstrated on small targets at low speed)', today='no detection of 50 µm grains at range; '
         'no coupling data at these energies', needs='detection range and a sideways impulse of about 45 m over the range (section 5)',
         failure='no cue, no effect; power and Heat Debt', evidence='SPECULATIVE', maturity='M0'),
    dict(id='FD-DUST-V', title='Dustbreak Veil: a released cloud kilometres ahead acts as a far stand-off', principle='Whipple stand-off',
         today='stand-off bumpers tested to about 10 km/s at centimetres to metres', needs='cloud density, size and placement (OPEN, Eye 40!E34)',
         failure='bow first only; consumable; interferes with the EYE (OPEN)', evidence='EXTRAPOLATION', maturity='M0'),
]


# ---------- 3. budgets -----------------------------------------------------------------------------------------------------------------
def budgets(spec, dpa4, dpa6, d5):
    fd = spec['forward_defense']
    pw = fd['power']
    nom = d5['NOMINAL']
    dvt = dpa6['budgets']['mass']['four_burn_dv_c_per_t']['value']
    lo, hi = d5['LOW']['total_panel_t'], nom['total_panel_t']
    dep = dpa4['drive']['departure_t']
    return dict(
        mass=dict(
            passive_stern_panels_t=dict(value=[lo, hi, d5['HIGH']['total_panel_t']], cls='ESTIMATE',
                                        note='LOW / NOMINAL / HIGH; panels and armour only, support structure OPEN'),
            dpa_mechanisms_t=dict(value=dpa6['budgets']['mass']['all_mechanisms_band_t']['value'], cls='CANDIDATE', src='DPA-1'),
            brow_closure_t=dict(value=dpa6['budgets']['mass']['brow_closure_and_turrets_t']['value'], cls='CANDIDATE', src='closure'),
            crown_share_t=dict(value=fd['crown_mass']['suballocation_kg'] / 1e3, cls='SOURCE', note='inside the 100 t forward envelope'),
            strike_net_t=dict(value='OPEN', cls='OPEN', note='sensor tiles cover a small share of the faces; mass not sized here'),
            four_burn_dv_c_per_t=dict(value=dvt, cls='THEORY', src='DPA-1 via DPA-6'),
            four_burn_change_c=dict(value=[dvt * lo, dvt * hi], cls='THEORY', note='passive stern panels LOW and NOMINAL; the four-burn '
                                    'compromise is unadopted and already 215 t short'),
            single_leg_share_of_departure=dict(value=hi / dep, cls='THEORY', note=f'of the {dep:.0f} t departure mass; burns lengthen by about '
                                               'this share at the verified cap; the single leg keeps its propellant margin')),
        power=dict(
            passive_layers_W=dict(value=0.0, cls='THEORY'),
            strike_net=dict(value='OPEN (instrument class, far below the defence bands)', cls='OPEN'),
            defence_bands_W={k: pw['bands_W'][k] for k in ('proactive', 'normal_active', 'severe', 'extreme_burst')},
            field_services_W=dict(value=pw['field_services_W']['range'], cls='OPEN'),
            stern_lance_field=dict(value='OPEN: no power line in either record', cls='OPEN'),
            root_thermal_margin_W=dict(value=pw['root_thermal_margin_W']['value'], cls='SOURCE (DIAGNOSTIC)',
                                       note='before any defence load: every active watt is Heat Debt to the warm loop')),
        heat=dict(note='the dust itself brings little heat: NOMINAL mean flux at most about 5 W/m2 at 1 AU (34 kW on the Brow disc), '
                       'HIGH 106 W/m2 at the Kuiper-belt peak (0.67 MW); the stern annulus sits beside the plumes, so plume radiation and '
                       'backflow onto it are OPEN with the L4 armour flux (x1.11 in WIDE)', cls='MODEL / OPEN',
                  hot_ceiling_K=2400.0),
        envelope=dict(room_aft_m=nom['room_m'], standoff_nominal_m=nom['standoff_m'], fits=nom['fits_before_exit_plane'],
                      note='the annulus stands between the hull and blade aft end and the engine exit plane, inside the 390 m envelope; '
                           'the stern Lance margin (0.01 m) and the engine removal passages are untouched'),
    )


# ---------- 4. figures --------------------------------------------------------------------------------------------------------------------
def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def svg(w, h, body, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d" {FONT}>'
            f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc><rect width="{w}" height="{h}" fill="{BG}"/>{body}</svg>\n')


def text(x, y, s, size=12, fill=INK, anchor='start', bold=False):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{"bold" if bold else "normal"}">{esc(s)}</text>')


def wrap(s, n):
    out, line = [], ''
    for w in s.split():
        if len(line) + len(w) + 1 > n and line:
            out.append(line)
            line = w
        else:
            line = (line + ' ' + w).strip()
    return out + ([line] if line else [])


def fig_threats(res):
    W, H = 1440, 760
    b = [text(40, 38, 'Threat to response: which layer meets which dust', 22, BRIGHT, bold=True),
         text(40, 62, 'Solid boxes rest on the Science Baseline. Dashed boxes are declared fiction with zero protection credit. Red notes are the '
                      'residual gaps.', 13, MUTED)]
    lay = {L['id']: L for L in LAYERS}
    used = []
    for t in THREATS:
        for lid in t['response']:
            if lid not in used:
                used.append(lid)
    order = sorted(used, key=lambda i: int(i[1:]))
    ty = {t['id']: 104 + i * 104 for i, t in enumerate(THREATS)}
    ly = {lid: 96 + i * (620 / len(order)) for i, lid in enumerate(order)}
    for t in THREATS:
        for lid in t['response']:
            col = ROLE[lay[lid]['role']][0]
            dash = ' stroke-dasharray="6 5"' if lay[lid]['standing'].startswith('FICTION') else ''
            b.append(f'<path d="M 470 {ty[t["id"]] + 34} C 600 {ty[t["id"]] + 34}, 640 {ly[lid] + 18}, 780 {ly[lid] + 18}" '
                     f'fill="none" stroke="{col}" stroke-width="1.6" opacity="0.8"{dash}/>')
    for t in THREATS:
        y = ty[t['id']]
        b.append(f'<rect x="40" y="{y}" width="430" height="88" rx="8" fill="{PANEL}" stroke="{ROLE["NEUTRAL"][0]}" stroke-width="1.2"/>')
        b.append(text(54, y + 22, f'{t["id"]}  {t["name"]}', 14.5, BRIGHT, bold=True))
        b.append(text(54, y + 42, wrap(t['size'], 70)[0] + ('…' if len(wrap(t['size'], 70)) > 1 else ''), 11.5, INK))
        for i, ln in enumerate(wrap(t['residual'], 70)[:2]):
            b.append(text(54, y + 66 + i * 14, ln, 11.5, RED))
    for lid in order:
        L = lay[lid]
        y = ly[lid]
        col = ROLE[L['role']][0]
        dash = ' stroke-dasharray="6 5"' if L['standing'].startswith('FICTION') else ''
        b.append(f'<rect x="780" y="{y}" width="620" height="36" rx="6" fill="{PANEL}" stroke="{col}" stroke-width="1.6"{dash}/>')
        tag = 'FICTION, zero credit' if L['standing'].startswith('FICTION') else ('NEW, CANDIDATE' if 'new' in L['name'] else ('CANDIDATE' if L['standing'] == 'CANDIDATE' else 'SCIENCE BASELINE'))
        b.append(text(794, y + 23, f'{lid}  {SHORT[lid]}', 12.5, col, bold=True))
        b.append(text(1388, y + 23, tag, 11, MUTED, 'end'))
    b.append(text(40, H - 18, f'Rule: 0.1 expected breaching grains per leg. Reference leg today: Brow {res["reference"]["brow"]:,.0f}, engine fronts '
                              f'{res["reference"]["engine_fronts"]:.1f}, stern disc {res["reference"]["stern_disc"]:.1f} (DPA-4, NOMINAL, zero credit).',
                  12, MUTED))
    return svg(W, H, ''.join(b), 'Threat to response map', 'Six threat classes on the left, linked to the protection layers that meet them '
               'on the right; dashed layers are declared fiction with zero credit; red notes are the residual gaps.')


def fig_states():
    W = 1440
    cols = STATE_ORDER
    rows = [L for L in LAYERS if L['id'] in MATRIX]
    cw, rh, x0, y0 = 118, 34, 470, 110
    H = y0 + rh * len(rows) + 110
    colour = {'A': GREEN, 'S': '#4A6A8A', 'T': '#5A4040', 'F': ROLE['FICTION'][0], 'X': PANEL2, 'P': ROLE['PASSIVE'][0]}
    b = [text(40, 38, 'Operating states: what each layer does in each flight state', 22, BRIGHT, bold=True),
         text(40, 62, 'Reconfiguration happens only with the engines off (the flip). Pink cells are drawn as fiction and never counted.', 13, MUTED)]
    for j, c in enumerate(cols):
        b.append(text(x0 + j * cw + cw / 2, y0 - 14, c.replace('_', ' ').replace('FAULT POWER LOSS', 'POWER LOSS*'), 11, MUTED, 'middle', True))
    for i, L in enumerate(rows):
        y = y0 + i * rh
        b.append(text(40, y + 22, f'{L["id"]}  {SHORT[L["id"]]}', 12.5, ROLE[L['role']][0]))
        for j, c in enumerate(MATRIX[L['id']].split()):
            fill = colour[c]
            dash = ' stroke-dasharray="4 3"' if c == 'F' else ''
            op = '0.35' if c in ('F', 'P') else '1'
            b.append(f'<rect x="{x0 + j * cw + 3}" y="{y + 3}" width="{cw - 6}" height="{rh - 6}" rx="4" fill="{fill}" fill-opacity="{op}" '
                     f'stroke="{fill}"{dash}/>')
            b.append(text(x0 + j * cw + cw / 2, y + 22, CELL[c] if c not in ('X',) else '-', 10, BRIGHT if c != 'X' else MUTED, 'middle'))
    yk = y0 + rh * len(rows) + 30
    for k, (c, lab) in enumerate(CELL.items()):
        b.append(f'<rect x="{40 + k * 220}" y="{yk}" width="16" height="16" fill="{colour[c]}" fill-opacity="{0.35 if c in "FP" else 1}" stroke="{colour[c]}"/>')
        b.append(text(62 + k * 220, yk + 13, lab, 12, INK))
    b.append(text(40, yk + 50, 'Leading face: Brow bow first (acceleration, coast); whole side in the flip; engine fronts and stern disc engine first. '
                              '* power loss during braking, as DPA-4 models it.', 12, MUTED))
    return svg(W, H, ''.join(b), 'Operating-state matrix', 'Each protection layer against eight flight states: acts, standby, trails or '
               'blind, fiction with zero credit, absent, or passive at rest.')


def fig_layout(geo, d5):
    W, H = 1440, 640
    x_min, x_max = -245.0, 200.0
    sx = (W - 120) / (x_max - x_min)

    def X(x):
        return 60 + (x - x_min) * sx

    def Y(r):
        return 330 - r * 4.2
    b = [text(40, 38, 'Where the layers sit (side schematic, engine-first braking shown)', 22, BRIGHT, bold=True),
         text(40, 62, 'DPA-1 proportions, not geometry. In braking the velocity points aft: the stern meets the dust. Schematic, not to scale '
                      'radially.', 13, MUTED)]
    br = geo['brow']
    # hull and blades
    b.append(f'<rect x="{X(-166.5):.1f}" y="{Y(6.5):.1f}" width="{X(br["rim_aft_x"]) - X(-166.5):.1f}" height="{Y(-6.5) - Y(6.5):.1f}" '
             f'fill="{PANEL2}" stroke="{LINE}"/>')
    b.append(f'<rect x="{X(-166.5):.1f}" y="{Y(37):.1f}" width="{X(40) - X(-166.5):.1f}" height="{Y(6.5) - Y(37):.1f}" fill="none" '
             f'stroke="#E39B5B" stroke-opacity="0.6"/>')
    b.append(text(X(-60), Y(24), 'radiator blades', 11, '#E39B5B', 'middle'))
    rg = geo['rings']
    b.append(f'<rect x="{X(rg["x"][0]):.1f}" y="{Y(30):.1f}" width="{X(rg["x"][1]) - X(rg["x"][0]):.1f}" height="{Y(-30) - Y(30):.1f}" '
             f'fill="none" stroke="{GREEN}" stroke-opacity="0.7"/>')
    b.append(text(X(67), Y(32), 'habitat rings', 11, GREEN, 'middle'))
    # Brow (L01), Lance, Crown, turrets
    b.append(f'<rect x="{X(br["rim_aft_x"]):.1f}" y="{Y(45):.1f}" width="{X(br["face_x"]) - X(br["rim_aft_x"]):.1f}" '
             f'height="{Y(-45) - Y(45):.1f}" fill="{ROLE["PASSIVE"][0]}" fill-opacity="0.35" stroke="{ROLE["PASSIVE"][0]}"/>')
    b.append(f'<line x1="{X(br["face_x"] + 2):.1f}" y1="{Y(45):.1f}" x2="{X(br["face_x"] + 2):.1f}" y2="{Y(-45):.1f}" stroke="{ROLE["PASSIVE"][0]}" stroke-dasharray="3 3"/>')
    b.append(text(X(br['face_x']) - 4, Y(50), 'L01 Brow + 2 m disruptor', 11, ROLE['PASSIVE'][0], 'end'))
    ln = geo['lance']
    b.append(f'<line x1="{X(ln["root_x"]):.1f}" y1="{Y(0):.1f}" x2="{X(ln["tip_x"]):.1f}" y2="{Y(0):.1f}" stroke="{ROLE["CHARGED"][0]}" stroke-width="4"/>')
    b.append(text(X(ln['tip_x']), Y(5), 'L10 Lance', 11, ROLE['CHARGED'][0], 'end'))
    b.append(f'<rect x="{X(br["crown_x"][0]):.1f}" y="{Y(44.5):.1f}" width="{X(br["crown_x"][1]) - X(br["crown_x"][0]):.1f}" height="{Y(41) - Y(44.5):.1f}" '
             f'fill="none" stroke="{ROLE["FICTION"][0]}" stroke-dasharray="4 3"/>')
    b.append(text(X(br['crown_x'][0]) - 6, Y(47), 'L08 Crown', 11, ROLE['FICTION'][0], 'end'))
    b.append(f'<circle cx="{X(169):.1f}" cy="{Y(39):.1f}" r="5" fill="none" stroke="{ROLE["SENSING"][0]}" stroke-width="2"/>')
    b.append(text(X(160), Y(36), 'L07 EYE turret', 11, ROLE['SENSING'][0], 'end'))
    # engines (L03) and plumes
    for e in geo['engines'][:2]:
        r = e['exit_r'] if e['exit'][2] > 0 else -e['exit_r']
        r = e['exit_r'] * (1 if e['azimuth_deg'] == 45.0 else -1)
        b.append(f'<rect x="{X(-199.7):.1f}" y="{Y(r + 6):.1f}" width="{X(-150) - X(-199.7):.1f}" height="{Y(r - 6) - Y(r + 6):.1f}" '
                 f'fill="{PANEL2}" stroke="#E06C6C" stroke-opacity="0.8"/>')
        b.append(f'<rect x="{X(-201.5):.1f}" y="{Y(r + 7):.1f}" width="{X(-199.7) - X(-201.5):.1f}" height="{Y(r - 7) - Y(r + 7):.1f}" fill="{ROLE["PASSIVE"][0]}"/>')
        b.append(f'<path d="M {X(-201.5):.1f} {Y(r + 3):.1f} L {X(-215):.1f} {Y(r + 9):.1f} L {X(-215):.1f} {Y(r - 9):.1f} L {X(-201.5):.1f} {Y(r - 3):.1f} Z" '
                 f'fill="#FFFFFF" fill-opacity="0.12"/>')
    b.append(text(X(-199), Y(36), 'L03 engine-front armour', 11, ROLE['PASSIVE'][0], 'start'))
    b.append(text(X(-212), Y(-40), 'plumes (L14 drawn wide, zero credit)', 11, ROLE['FICTION'][0], 'start'))
    # stern annulus (L02)
    S = d5['NOMINAL']['standoff_m']
    xa = -166.5 - S
    for r0, r1 in ((45, 35.5), (12.6, -12.6), (-35.5, -45)):
        b.append(f'<line x1="{X(xa):.1f}" y1="{Y(r0):.1f}" x2="{X(xa):.1f}" y2="{Y(r1):.1f}" stroke="{ROLE["PASSIVE"][0]}" stroke-width="4"/>')
    b.append(text(X(xa) + 6, Y(52), f'L02 stern annulus, {S:.1f} m stand-off (CANDIDATE)', 11.5, ROLE['PASSIVE'][0], 'start', True))
    b.append(f'<line x1="{X(-130):.1f}" y1="{Y(-52):.1f}" x2="{X(-30):.1f}" y2="{Y(-52):.1f}" stroke="{YELLOW}" stroke-width="2.5"/>'
             f'<path d="M {X(-130):.1f} {Y(-52):.1f} l 12 -6 l 0 12 Z" fill="{YELLOW}"/>')
    b.append(text(X(-80), Y(-56), 'velocity (braking)', 11, YELLOW, 'middle'))
    b.append(f'<line x1="{X(20):.1f}" y1="{Y(-52):.1f}" x2="{X(120):.1f}" y2="{Y(-52):.1f}" stroke="{GREEN}" stroke-width="2.5"/>'
             f'<path d="M {X(120):.1f} {Y(-52):.1f} l -12 -6 l 0 12 Z" fill="{GREEN}"/>')
    b.append(text(X(70), Y(-56), 'thrust on the ship', 11, GREEN, 'middle'))
    for k, rr in enumerate((40, 30, 18, 4, -10, -22, -34, -42)):
        x1 = -243 + (k % 3) * 4
        b.append(f'<line x1="{X(x1):.1f}" y1="{Y(rr):.1f}" x2="{X(x1 + 9):.1f}" y2="{Y(rr):.1f}" stroke="{ROLE["NEUTRAL"][0]}" stroke-width="1.5"/>'
                 f'<circle cx="{X(x1 + 9):.1f}" cy="{Y(rr):.1f}" r="2" fill="{ROLE["NEUTRAL"][0]}"/>')
    b.append(text(X(-243), Y(48), 'dust, ship frame', 11, ROLE['NEUTRAL'][0]))
    b.append(text(40, H - 46, 'L06 Strike Net tiles sit on the disruptor layer, the Brow rim, the stern annulus and the cowls (not drawn: '
                              'flush, small).', 12, ROLE['SENSING'][0]))
    b.append(text(40, H - 24, f'Room between the hull and blade aft end and the engine exit plane: {d5["NOMINAL"]["room_m"]:.1f} m. '
                              'The 390 m envelope and the stern Lance margin are unchanged.', 12, MUTED))
    return svg(W, H, ''.join(b), 'Layer placement, side schematic', 'Side schematic of the ship with the Brow stack, Lance, Crown, EYE '
               'turret, engine-front armour, plumes and the candidate stern annulus; velocity aft and thrust forward in braking.')


def fig_residuals(res):
    W, H = 1440, 560
    rows = [('Brow, bow first', res['reference']['brow'], res['reference']['brow'], res['inbound']['brow']),
            ('Engine fronts, braking', res['reference']['engine_fronts'], res['with_d5']['ref']['engine_fronts'], res['with_d5']['inbound']['engine_fronts']),
            ('Stern disc, braking', res['reference']['stern_disc'], res['with_d5']['ref']['stern_disc'], res['with_d5']['inbound']['stern_disc']),
            ('Whole side, flip', res['reference']['flip_side'], res['reference']['flip_side'], res['inbound']['flip_side'])]
    x0, x1 = 360, 1380
    lo, hi = -2.0, 5.0

    def X(v):
        return x0 + (min(max(math.log10(max(v, 1e-2)), lo), hi) - lo) / (hi - lo) * (x1 - x0)
    b = [text(40, 38, 'Expected breaching grains per leg: today and with the passive stern layers', 22, BRIGHT, bold=True),
         text(40, 62, 'NOMINAL dust, zero credit for every field, plume, Crown or Veil. Log axis. The rule is 0.1. ESTIMATE on extrapolated '
                      'damage rules: a ranking, not a prediction.', 13, MUTED)]
    for p in range(int(lo), int(hi) + 1):
        b.append(f'<line x1="{X(10 ** p):.1f}" y1="90" x2="{X(10 ** p):.1f}" y2="{H - 70}" stroke="{LINE}"/>')
        b.append(text(X(10 ** p), H - 52, f'1e{p}' if p not in (0, 1, 2, 3) else f'{10 ** p:g}', 11, MUTED, 'middle'))
    b.append(f'<line x1="{X(0.1):.1f}" y1="84" x2="{X(0.1):.1f}" y2="{H - 70}" stroke="{GREEN}" stroke-width="2"/>')
    b.append(text(X(0.1) + 6, 98, 'rule 0.1', 12, GREEN))
    leg = [('today, reference leg', RED), ('with L02 + L03, reference leg', ROLE['PASSIVE'][0]), ('same hardware, inbound through the Kuiper belt', '#B98A5B')]
    for i, (name, a, bb, c) in enumerate(rows):
        y = 120 + i * 96
        b.append(text(40, y + 30, name, 14, BRIGHT, bold=True))
        for k, (val, (lab, col)) in enumerate(zip((a, bb, c), leg)):
            yy = y + k * 24
            b.append(f'<rect x="{x0}" y="{yy + 6}" width="{X(val) - x0:.1f}" height="16" fill="{col}" fill-opacity="0.85"/>')
            b.append(text(X(val) + 6, yy + 19, f'{val:,.0f}' if val >= 100 else f'{val:.3g}', 11, INK))
    for k, (lab, col) in enumerate(leg):
        b.append(f'<rect x="{40 + k * 420}" y="{H - 30}" width="14" height="14" fill="{col}"/>')
        b.append(text(60 + k * 420, H - 18, lab, 12, INK))
    return svg(W, H, ''.join(b), 'Residual exposure by leading face', 'Log bars of expected breaching grains per leg for the Brow, engine '
               'fronts, stern disc and flip side: today, with the candidate stern annulus and armour on the reference leg, and the same '
               'hardware inbound through the Kuiper belt, against the 0.1 rule.')


# ---------- 5. build ------------------------------------------------------------------------------------------------------------------------
def build():
    dpa4 = json.loads(DPA4.read_text())
    if dpa4['inputs_hash'] != PIN_DPA4:
        raise SystemExit(f'DPA-4 inputs_hash {dpa4["inputs_hash"]} != pinned {PIN_DPA4}: re-read the replay before quoting it')
    dpa1 = json.loads(DPA1.read_text())
    dpa6 = json.loads(DPA6.read_text())
    inv = json.loads(INV.read_text())
    phys = json.loads(PHYS.read_text())
    spec = tomllib.loads(SPEC.read_text())
    geo = dpa1['ship']
    s = R.ship()
    F, _side = R.dust_items(dpa1)
    sc = {x['id']: x for x in R.SCENARIOS}
    segs = {k: segments(s, sc[k]) for k in ('ref', 'inbound', 'short')}

    # reproduce DPA-4 before computing anything new
    ref = dict(stern_and_bow(F, segs['ref'], 'NOMINAL'))
    ref['flip_side'] = next(x for x in dpa4['scenarios'] if x['id'] == 'ref')['summary']['exposure']['flip_side']
    inbound = dict(stern_and_bow(F, segs['inbound'], 'NOMINAL'))
    inbound['flip_side'] = next(x for x in dpa4['scenarios'] if x['id'] == 'inbound')['summary']['exposure']['flip_side']
    for sid, got in (('ref', ref), ('inbound', inbound)):
        want = next(x for x in dpa4['scenarios'] if x['id'] == sid)['summary']['exposure']
        for k in ('brow', 'engine_fronts', 'stern_disc'):
            if abs(got[k] - want[k]) > 2e-3 * max(1.0, want[k]):
                raise SystemExit(f'reproduction failed: {sid} {k} {got[k]} vs DPA-4 {want[k]}')

    d5 = passive_stern(F, segs['ref'], geo)
    nom = d5['NOMINAL']
    with_d5 = {}
    for sid in ('ref', 'inbound', 'short'):
        with_d5[sid] = stern_and_bow(F, segs[sid], 'NOMINAL', nom['standoff_m'], nom['engine_armour_m'])
    band = {case: stern_and_bow(F, segs['ref'], case, nom['standoff_m'], nom['engine_armour_m']) for case in ('LOW', 'HIGH')}
    d5_inbound = passive_stern(F, segs['inbound'], geo)['NOMINAL']

    # out-of-ecliptic lever (T02 NOMINAL_HILAT: Kuiper-belt dust x0.1, zodiacal x0.3, NOMINAL damage)
    hilat = stern_and_bow(F, segs['ref'], 'NOMINAL_HILAT')
    hilat_inbound = stern_and_bow(F, segs['inbound'], 'NOMINAL_HILAT')

    flip_h = {sid: next(x for x in dpa4['scenarios'] if x['id'] == sid)['summary']['exposure']['flip_side'] / 300.0 * 3600.0
              for sid in ('ref', 'inbound')}

    out = dict(
        study='lab/studies/dust-protection-system (DUST-4, issue #65, program #61)', contract='WF_DUST_PROTECTION_ARCHITECTURE',
        status='CANDIDATE architecture; nothing promoted; zero protection credit for every field, plume, Crown or Veil',
        model_base=dict(main='35b21ef', dpa1=dpa1['inputs_hash'], dpa4=dpa4['inputs_hash'], dpa6=dpa6['inputs_hash'],
                        evidence=dict(physics=_h(PHYS), inventory=_h(INV), visual=_h(VIS)),
                        evidence_model_base=dict(physics=phys['model_base'], inventory=inv['model_base'])),
        rule_expected_breaches=RULE,
        threats=THREATS, roles={k: v[1] for k, v in ROLE.items()}, layers=LAYERS,
        states=dict(order=STATE_ORDER, cells=CELL, matrix={k: v.split() for k, v in MATRIX.items()}),
        emergencies=EMERGENCIES, alternatives=ALTERNATIVES, decisions=DECISIONS, proposed_fiction_delta_rows=FD_ROWS,
        exposure=dict(cls='MODEL (DPA-4 reproduced) and ESTIMATE', reference=ref, inbound=inbound, with_d5=with_d5,
                      with_d5_band_reference=band, out_of_ecliptic_reference=hilat, out_of_ecliptic_inbound=hilat_inbound,
                      flip_per_hour=dict(reference=flip_h['ref'], inbound=flip_h['inbound'],
                                         note='if the 300 s flip hangs broadside at cruise (DPA-4 flip counts per hour)')),
        passive_stern=dict(cls='ESTIMATE on the dust-impacts rules (EXTRAPOLATION)', design_leg='DPA-4 reference leg', by_case=d5,
                           inbound_nominal=d5_inbound,
                           note='stand-off annulus over the stern disc (r 45 m less the four engine envelopes) and monolithic armour on the '
                                'engine fronts; bumper density for the design grain, wall 5 kg/m2 (NOMINAL band); support structure OPEN'),
        brow_standoff=dict(cls='ESTIMATE', reference=required_brow(F, segs['ref'])),
        deflection=deflection(),
        budgets=budgets(spec, dpa4, dpa6, d5),
    )
    out['inputs_hash'] = hashlib.sha256(json.dumps(out['model_base'], sort_keys=True).encode()
                                        + Path(__file__).read_bytes()).hexdigest()[:16]
    return _r(out), dict(ref=ref, inbound=inbound, with_d5=with_d5, reference=ref), geo, d5


def main():
    out, res, geo, d5 = build()
    (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'architecture.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    figs = HERE / 'figures'
    figs.mkdir(exist_ok=True)
    (figs / 'a1_threat_response.svg').write_text(fig_threats(res))
    (figs / 'a2_state_matrix.svg').write_text(fig_states())
    (figs / 'a3_layer_placement.svg').write_text(fig_layout(geo, d5))
    (figs / 'a4_residual_exposure.svg').write_text(fig_residuals(res))
    n = out['passive_stern']['by_case']['NOMINAL']
    print(f"reference leg today: Brow {res['ref']['brow']:.0f}, engine fronts {res['ref']['engine_fronts']:.2f}, stern disc {res['ref']['stern_disc']:.2f}")
    print(f"D5 NOMINAL: stern stand-off {n['standoff_m']} m ({n['annulus_panel_t']} t), engine armour {n['engine_armour_m']} m ({n['engine_armour_t']} t)")
    print(f"with D5 inbound: {out['exposure']['with_d5']['inbound']}")


if __name__ == '__main__':
    main()
