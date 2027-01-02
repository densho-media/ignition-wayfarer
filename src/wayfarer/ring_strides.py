"""Both rings in strides of an hour: ring_provisions' coupled step for the quiet weeks of a voyage. Standard library only.

ring_services and ring_provisions stay the only equations of the rings. Their Runge-Kutta step follows every minute of the air and needs steps of
300 s; this one asks for the state at the end of the hour at which the same equations balance (backward Euler), so a cabin that settles within
minutes cannot run away. Every total grows by the same rates as the state itself, which is why the ledgers close as they do in short steps.
What it gives up is the way to the new balance after a change; ship_state.py takes the short steps there.
"""
import math

import ring_provisions as rp
import ring_services as rs

TOLERANCE_K = 1e-9
TOLERANCE_KG = 1e-10
NUDGE_K = 1e-4
NUDGE_KG = 1e-5
ROUNDS = 40
HALVINGS = 12


def _balance(p, st, plan, given, ring, seconds):
    """The cabin's temperature and vapour at the end of the stride, or None when no balance is found."""
    run, rr, n = plan['run'][ring], st['ring'][ring], st['occ'][ring]
    powered = {machine: source in ('BUS', 'PACK') for machine, source in run.items()}
    pumps = powered['P1'] + powered['P2']
    supply_K = rs.supply(p, st, ring)
    heat_W = n*p['q_sens'] - given['heat_W'] + sum(e['W'] for e in p['equipment'] if e['id'] != 'HP' and powered[e['id']])
    vapour_kg_s = n*p['g_w'] + given['vapour']
    cooled = powered['CHX'] and powered['HP'] and pumps > 0

    def missing(T, m_w):
        c = rs.coil(p, T, m_w, powered['CHX'], pumps, powered['HP'], supply_K)
        return (T - rr['T'] - seconds*(heat_W - c['Q_s'])/p['C'], m_w - rr['m_w'] - seconds*(vapour_kg_s - c['cond']))

    if not cooled:
        return rr['T'] + seconds*heat_W/p['C'], rr['m_w'] + seconds*vapour_kg_s

    def size(off):
        return abs(off[0]) + abs(off[1])

    T, m_w = rr['T'], rr['m_w']
    off = missing(T, m_w)
    for _ in range(ROUNDS):
        by_T, by_w = missing(T + NUDGE_K, m_w), missing(T, m_w + NUDGE_KG)
        a, c = (by_T[0] - off[0])/NUDGE_K, (by_T[1] - off[1])/NUDGE_K
        b, d = (by_w[0] - off[0])/NUDGE_KG, (by_w[1] - off[1])/NUDGE_KG
        determinant = a*d - b*c
        if determinant == 0.0:
            return None
        step_K, step_kg = (b*off[1] - d*off[0])/determinant, (c*off[0] - a*off[1])/determinant
        for _ in range(HALVINGS):
            tried = missing(T + step_K, m_w + step_kg) if m_w + step_kg > 0.0 else None
            if tried is not None and size(tried) < size(off):
                break
            step_K *= 0.5
            step_kg *= 0.5
        else:
            return (T, m_w) if abs(off[0]) < TOLERANCE_K and abs(off[1]) < TOLERANCE_KG else None
        T, m_w, off = T + step_K, m_w + step_kg, tried
        if abs(off[0]) < TOLERANCE_K and abs(off[1]) < TOLERANCE_KG:
            return T, m_w
    return None


def _co2_kg(p, st, plan, given, ring, seconds):
    rr = st['ring'][ring]
    removal_s = p['k_m3_s']/p['V_m3'] if plan['run'][ring]['CO2'] in ('BUS', 'PACK') else 0.0
    return (rr['m_c'] + seconds*(st['occ'][ring]*p['g_c'] - given['co2']))/(1.0 + seconds*removal_s)


def stride(p, st, q, pv, seconds):
    """Advances the services' state and the provisions together; returns False and changes nothing when the short steps are needed: no balance
    was found, a store would run empty or the plants would take more carbon dioxide than the air holds."""
    tried_st, tried_pv = _copied(st), _copied(pv)
    rp.switch_lamps(q, tried_pv, tried_st)
    plan = rs.settle(p, tried_st)
    given = {}
    for r in rs.RINGS:
        rr = tried_st['ring'][r]
        given[r] = rp.flows(q, tried_pv, r, tried_st['occ'][r], rs.x_co2(p, rr['T'], rr['m_c']), rs.rh(p, rr['T'], rr['m_w']),
                            lambda machine, run=plan['run'][r]: run[machine] in ('BUS', 'PACK'), seconds)
    before = rs.pack_y(tried_st)
    ends = list(before)
    for k, r in enumerate(rs.RINGS):
        balance = _balance(p, tried_st, plan, given[r], r, seconds)
        co2_kg = _co2_kg(p, tried_st, plan, given[r], r, seconds)
        if balance is None or co2_kg <= 0.0:
            return False
        ends[k*rs.Y_RING:k*rs.Y_RING + 3] = [*balance, co2_kg]
    rates = rp._derivs(p, tried_st, plan, ends, given)
    after = [y + seconds*rate for y, rate in zip(before, rates)]
    if min(after[rs.Y_RING*len(rs.RINGS):][:3]) < 0.0 or not all(map(math.isfinite, after)):
        return False
    condensed = {r: tried_st['acc'][f'{r}.w_cond'] for r in rs.RINGS}
    rs.unpack_y(tried_st, after)
    tried_st['t_s'] += seconds
    for r in rs.RINGS:
        rp.take_condensate(q, tried_pv, r, tried_st['acc'][f'{r}.w_cond'] - condensed[r])
    tried_pv['t_s'] += seconds
    st.clear()
    st.update(tried_st)
    pv.clear()
    pv.update(tried_pv)
    return True


def _copied(value):
    if isinstance(value, dict):
        return {k: _copied(v) for k, v in value.items() if k not in ('plan', 'log')} | ({'log': []} if 'log' in value else {})
    return [_copied(v) for v in value] if isinstance(value, list) else value
