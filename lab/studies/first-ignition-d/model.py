"""Project FORTRESS, FX-E12: First Ignition reconciled over the whole mission on the owner-selected Concept D drive (owner mandate
2026-12-05 14:18Z item 4; Distributed Fiji Crown, four local Fiji engines and a service hub).

FX-E4 (lab/studies/first-ignition) found the preferred candidate Csat on the single-core FDA Phase III ship: a power runaway held at lattice
saturation, (150/132)^4 = 1.67 times the jet power, days of rising acceleration, a failed shutdown by a common-cause failure of fuel gating
and field dump in the hot lattice district. Concept D changes the plant: four engines, each with its own lattice, gating and dump, and a
hardwired partner trip (0.05 s, FX-S8 / FDA 82115ad). FDA Phase V (a262613, item 4): each lattice saturates on its own; a single-engine
runaway trips itself and its diagonal partner and the ship flies on the other pair; a symmetric runaway needs a cause through the hub
(shared fuel, master clock, charging store, supervisor); a four-engine failed shutdown needs an upstream common mode plus four failed
local dumps. This study runs the candidates through the whole chain (acceleration, structure, heat, saturation, reaction mass, crew,
interventions, braking and return) and names the preferred Concept D candidate. CANDIDATE, not canon: the story owner decides.

Drive inputs: FDA Phase V adopted fictional design (fda5.json, ledger_fictional_design, envelope_fictional, closure; branch
claude/cloud/fiji-drive-architecture a262613), IMPORTED as constants. The hot-loop capacity keeps the Phase III margin (ESTIMATE).
The FX-E4 functions are reused with the D values swapped in. Standard library only.
"""
import hashlib, importlib.util, json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
G0, C = 9.80665, 299792458.0


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


fi = _load('first_ignition_e4', 'lab/studies/first-ignition/model.py')
week = fi.week
P3 = dict(fi.FDA)                     # the Phase III single-core values, kept for the comparison

D = {
    'source': 'FDA Phase V adopted fictional design, claude/cloud/fiji-drive-architecture a262613 (fda5.json), partner link 82115ad (IMPORTED)',
    'engines': 4, 'departure_t': 18574.6, 'dry_t': 8041.5, 'jet_W': 1075.756e12, 've_m_s': 23622.925e3, 'thrust_N': 91.077e6,
    'hot_T_K': 2606.1, 'engine_t': 192.7, 'hub_t': 34.6, 'reserve_emergency_t': 125.6,
    'partner_lag_s': 0.05, 'pair_trip_turn_deg': 0.05,
}
# the hot loop: absorbed heat scales with jet power (4e-5 of fusion, FDA); the loop keeps the Phase III margin over its design load
_absorbed = P3['absorbed_W'] * D['jet_W'] / P3['jet_W']
_margin = P3['hot_capacity_W'] / (P3['absorbed_W'] + P3['other_hot_W'])
D.update({'absorbed_W': _absorbed, 'other_hot_W': P3['other_hot_W'], 'hot_capacity_W': _margin * (_absorbed + P3['other_hot_W'])})
QUAL = ROOT / 'lab/studies/fortress-qualification/results/qualification.json'


def use_d():
    """Swap the Concept D plant into the FX-E4 functions (they read the module-level FDA table)."""
    for k in ('departure_t', 'dry_t', 'jet_W', 've_m_s', 'thrust_N', 'hot_T_K', 'absorbed_W', 'other_hot_W', 'hot_capacity_W'):
        fi.FDA[k] = D[k]
    fi.FDA['propellant_t'] = D['departure_t'] - D['dry_t']


def burn(power, dt=600.0, stop_v_c=None, until_s=None):
    """A burn whose jet power is power(t) times the design (the engines' share already in it), at canon exhaust velocity, until the
    tank is empty, the speed reaches stop_v_c or the time until_s. Constant ve: F = 2 P / ve, mdot = F / ve."""
    ve = D['ve_m_s']; m, v, t, rows = D['departure_t'] * 1e3, 0.0, 0.0, []; m_end = D['dry_t'] * 1e3
    while m > m_end + 1e-6:
        F = 2 * power(t) * D['jet_W'] / ve; mdot = F / ve
        rows.append((t, F / m / G0, v / C, power(t)))
        if (stop_v_c and v / C >= stop_v_c) or (until_s and t >= until_s) or F <= 0:
            break
        step = min(dt, (m - m_end) / mdot)
        v += ve * math.log(m / (m - mdot * step)); m -= mdot * step; t += step
    rows.append((t, 2 * power(t) * D['jet_W'] / ve / m / G0, v / C, power(t)))
    return {'g_start': rows[0][1], 'g_peak': max(r[1] for r in rows), 'duration_d': t / 86400, 'v_c': v / C,
            'propellant_left_t': m / 1e3 - D['dry_t'], 'rows': rows, 'm_end_t': m / 1e3}


K = fi.FDA['k_self_max']


def scenarios():
    """S0 the planned burn; S1 one engine runs away; S2 the hub common mode drives all four; S3 = S2 with the crew's pair cut."""
    sat = K
    out = []
    s0 = burn(lambda t: 1.0, stop_v_c=0.016)
    out.append({'id': 'S0', 'name': 'Planned departure burn', 'burn': s0, 'verdict': 'REFERENCE', 'engines': 4,
                'why': 'the designed burn: four engines at rated power to 0.016 c'})
    # S1: one lattice saturates and its local protection trips it within 0.1 s; the hardwired link takes the diagonal partner 0.05 s later
    s1 = burn(lambda t: 0.5, stop_v_c=0.016)
    out.append({'id': 'S1', 'name': 'One engine runs away (local cause)', 'burn': s1, 'verdict': 'REJECTED as the event', 'engines': 2,
                'why': 'the engine trips itself and its diagonal partner (0.05 s, a %.2f degree turn): the ship flies on the other pair at half '
                       'thrust and %.2f G. A fault, not a runaway: it cannot give days of rising acceleration.' % (D['pair_trip_turn_deg'], s1['g_start'])})
    # S2: the hub's clock and set point, the reference of every local trip limit, drift; all four lattices saturate and read as on plan
    s2 = burn(lambda t: sat)
    s2v = burn(lambda t: sat, stop_v_c=0.016)
    out.append({'id': 'S2', 'name': 'Hub common mode: all four lattices held at saturation', 'burn': s2, 'to_mission_v': s2v, 'verdict': 'PREFERRED', 'engines': 4,
                'why': 'the Csat physics per engine (%.2fx), made symmetric by one drifted protection reference upstream of all four: %.2f to %.2f G, %.1f days to 0.016 c, '
                       '%.1f days to an empty tank' % (sat, s2['g_start'], s2['g_peak'], s2v['duration_d'], s2['duration_d'])})
    return out


def common_mode():
    """Reviewed with FDA (Phase V f786957, 2026-12-05 15:06Z): every engine has its own field-dump resistor ring and the hub has one
    charging bank per engine (charging only), so no hub store can block a dump. The common mode is the protection reference."""
    return {
        'chain': ['the hub master clock and set point that the local trip limits of every engine (power, lattice temperature, flow) are referenced '
                  'to drift with the hub temperature',
                  'all four lattices go hot together and each settles at its own 1.67x saturation (FDA: each saturates on its own)',
                  'against the drifted reference, all four engines read 1.67x as on plan: no local trip fires, the four local gates stay open',
                  'the four field dumps are healthy but never called; the shutdown command of the operators goes through the same supervisor and '
                  'reference, which reports it complete against a set point that has moved',
                  'the hardwired partner links stay healthy, because they bypass the hub by design (FX-S8)'],
        'physics': 'nothing is suspended: each lattice is held by its own field-temperature balance at saturation; the power is fusion at '
                   'fixed exhaust velocity; the heat goes to the hot loop',
        'fda_condition': 'FDA Phase V item 4: a symmetric runaway needs a cause through the hub; a four-engine failed shutdown needs an upstream '
                         'common mode. Here one drifting reference silences four sets of local protection at once (FDA review 15:06Z).',
        'lesson': 'after First Ignition the trip limits of each engine get an independent absolute reference inside the engine; the hub may command a '
                  'shutdown but never set the protection reference (a design change the event teaches)'}


def interventions(s2):
    """What the crew can do against S2: the manual pair cut (a local trip at one engine; its partner follows over the hardwired link)."""
    sat = K; rows = []
    for day in (0.5, 2.0, 4.0, 6.0, 8.0):
        b = burn(lambda t, d=day: sat if t < d * 86400 else sat / 2)
        bv = burn(lambda t, d=day: sat if t < d * 86400 else sat / 2, stop_v_c=0.016)
        rows.append({'cut_pair_day': day, 'g_peak': b['g_peak'], 'days_to_empty': b['duration_d'], 'days_to_0016c': bv['duration_d'] if bv['v_c'] >= 0.016 else None})
    return {'pair_cut': rows,
            'how': 'From the hub deck, inside the crew shadow, an engineer pulls the hardwired manual trip line to the gating block of one engine '
                   '(independent of the supervisor software, FDA review); the diagonal partner follows within 0.05 s over its own hardwired link. '
                   'The ship flies on one saturated pair: half the power and half the heat, the acceleration halves and the tank lasts twice as '
                   'long. The second pair needs a second line pulled, which the story can make the cost (the hub deck is the hottest place '
                   'a person can still reach).',
            'note': 'the pair cut does not stop the event: it buys time and lowers the load; stopping needs both pairs or the turn'}


def whole_mission(s2):
    q = json.loads(QUAL.read_text())
    sus_g = 1.5
    over = next((r[0] / 86400 for r in s2['rows'] if r[1] > sus_g), None)
    h = fi.heat(K)
    struct = {'g_peak': s2['g_peak'], 'fortress_f': 'braced core qualified for 10 G for a minute and 1.5 G for days (fortress-qualification, %d t added)' % round(q['added_total_t']),
              'day_above_sustained_case': over,
              'verdict': 'strength holds (%.2f G against 10 G); from day %.1f the event spends fatigue life above the 1.5 G sustained case' % (s2['g_peak'], over) if over else 'inside the sustained case',
              'wsi_1_1': 'the released WSI-1.1 structure (0.19 G) would be loaded about %.0f times over: First Ignition needs Fortress-F' % (s2['g_peak'] / 0.19),
              'slosh': 'the event climbs through the 1.02 G slosh crossing slowly (fortress-qualification): the control notch and the 5 % baffles hold it'}
    return {'acceleration': {'g_start': s2['g_start'], 'g_peak': s2['g_peak'], 'days_to_empty': s2['duration_d']}, 'structure': struct,
            'thermal': {'T_needed_K': h['T_needed_K'], 'design_K': D['hot_T_K'], 'ceiling_K': fi.FDA['hot_T_ceiling_K'], 'over_capacity': h['over_capacity'],
                        'area_loss_to_ceiling': h['area_loss_to_ceiling']},
            'saturation': {'k': K, 'field_T': 150.0, 'note': 'each lattice is held at saturation by its own field-temperature balance: hotter, field and power fall; cooler, they rise'}}


def result():
    use_d()
    sc = scenarios(); s2 = next(s for s in sc if s['id'] == 'S2')
    iv = interventions(s2['burn']); wm = whole_mission(s2['burn'])
    crew = fi.crew(profile_k=K)                         # the FX-E4 crew run on the D plant (burn() there reads the swapped table)
    dl = fi.deadline(k=K); brk = [fi.braking(k=K, cut_v_c=v) for v in (0.016, 0.02, 0.03)]
    slim = lambda b: {k: (round(v, 5) if isinstance(v, float) else v) for k, v in b.items() if k != 'rows'} | {'rows': [[round(t / 3600, 2), round(g, 4), round(v, 6), round(p, 3)] for t, g, v, p in b['rows'][::12]]}
    for s in sc:
        s['burn'] = slim(s['burn'])
        if 'to_mission_v' in s:
            s['to_mission_v'] = slim(s['to_mission_v'])
    e4 = json.loads((ROOT / 'lab/studies/first-ignition/results/first_ignition.json').read_text())
    c4 = next(c for c in e4['candidates'] if c['id'] == 'Csat')
    return {'study': 'first-ignition-d', 'task': 'FX-E12', 'status': 'CANDIDATE (not canon; the story owner decides)', 'd': D, 'phase3': {k: P3[k] for k in ('departure_t', 'dry_t', 'jet_W', 've_m_s')},
            'scenarios': sc, 'common_mode': common_mode(), 'interventions': iv, 'whole_mission': wm, 'crew': crew, 'braking': brk, 'deadline': dl,
            'shutdown': fi.shutdown(), 'compare_e4': {'e4_g': [c4['burn']['g_start'], c4['burn']['g_end']], 'e4_days_to_empty': c4['burn']['duration_h'] / 24,
                                                   'd_g': [s2['burn']['g_start'], s2['burn']['g_peak']], 'd_days_to_empty': s2['burn']['duration_d']},
            'preferred': 'S2', 'fda_review': 'FDA 2026-12-05 15:06Z (Phase V f786957): S2 adopted with the drifted protection reference as the common mode (not a shared dump store); manual trip as a hardwired line from the hub deck', 'inputs_hash': inputs_hash()}


def inputs_hash():
    h = hashlib.sha256()
    for p in (Path(__file__), ROOT / 'lab/studies/first-ignition/model.py', ROOT / 'lab/studies/first-ignition/results/first_ignition.json', QUAL):
        h.update(p.read_bytes())
    h.update(fi.inputs_hash().encode())
    return h.hexdigest()[:16]


if __name__ == '__main__':
    r = result(); (HERE / 'results').mkdir(exist_ok=True)
    (HERE / 'results' / 'first_ignition_d.json').write_text(json.dumps(r, indent=1) + '\n')
    for s in r['scenarios']:
        b = s['burn']; print(f"{s['id']} {s['verdict']:22s} {b['g_start']:.2f}->{b['g_peak']:.2f} G {b['duration_d']:6.2f} d v {b['v_c']:.4f} c | {s['why']}")
    for x in r['interventions']['pair_cut']:
        print(x)
    print(json.dumps(r['whole_mission'], indent=1))
    print(r['crew']['limit_crossing']); print({k: (v['verdict'], v['days_operational']) for k, v in r['crew']['bodies'].items()})
    print(r['deadline']['cut_at_canon_days']); print(r['deadline']['latest_cut_to_stop']); print(r['compare_e4'])
