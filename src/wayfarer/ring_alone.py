"""Ring A keeping people alive on its own: ring B stands empty and without any equipment running, both power lines feed ring A, and the six or all
twelve people live on its air unit, cooling, water and waste bays. Its membranes are sized for ten (ring_provisions strings_people). Then one machine after another stops and the readings that all panels share say what
its people notice first. It holds no value: rates come from ring_services and ring_provisions, limits from them and from cabin_air. Standard library only.

    python3 src/wayfarer/ring_alone.py references/evidence/stay_alive_model.json
"""
import json
from pathlib import Path
import sys

import cabin_air
import ring_provisions as rp
import ring_services as rs

STEP_S = 300.0
SWAP_EVERY_DAYS = 30
BORNE_ABOVE_WARMEST_K = 8.0      # as WfServiceLog.RANGE_K: hotter, the ring's time waits in the game and the air model is not valid
STOPS = {'power line A': [('open', 'A')], 'both power lines': [('open', 'A'), ('open', 'B')], 'cooling (both loops)': [('switch', 'P1'), ('switch', 'P2')],
         'air unit': [('switch', 'CO2')], 'water membranes': [('switch', 'WATER')], 'waste dryer': [('switch', 'DRYER')]}


def alone(people):
    base = rs.params()
    doc = rp.load()
    q, p = rp.params(base, doc, layout='today'), rp.services_params(base, doc, 'today')
    st, pv = rs.start(p, {'A': people, 'B': 0}), rp.start(q)
    for equipment in st['ring']['B']['on']:
        rs.set_on(st, 'B', equipment, False)
    return p, st, q, pv


def readings(p, st, q, pv):
    air, held = st['ring']['A'], pv['ring']['A']
    return dict(celsius=air['T']-273.15, humidity=rs.rh(p, air['T'], air['m_w']), co2_share=rs.x_co2(p, air['T'], air['m_c']), clean_water_kg=held['potable'],
                wet_waste_kg=sum(held[k] for k in ('brine_w', 'brine_s', 'trash_w', 'trash_s')))


def limits(p):
    headache_share = next(b['kpa'] for b in cabin_air.BANDS if b['id'] == 'DEGRADED')*1000.0/p['P_Pa']
    return dict(warmest_c=p['T_max']-273.15, hottest_borne_c=p['T_max']-273.15+BORNE_ABOVE_WARMEST_K, co2_share=p['co2_max'], headache_co2_share=headache_share)


def live(p, st, q, pv, days):
    """Days in steps of STEP_S: the first and the last reading, and the highest and the lowest on the way."""
    seen = [readings(p, st, q, pv)]
    for _ in range(int(days*rp.DAY_S/STEP_S)):
        rp.step(p, st, q, pv, STEP_S)
        seen.append(readings(p, st, q, pv))
    return seen


def swap_and_live(people, days):
    p, st, q, pv = alone(people)
    seen = []
    while days > 0:
        seen += live(p, st, q, pv, min(days, SWAP_EVERY_DAYS))
        rp.swap_membranes(q, pv, 'A')
        days -= SWAP_EVERY_DAYS
    return p, q, pv, seen


def stop(st, how):
    for operation, what in how:
        if operation == 'open':
            rs.open_breaker(st, what)
        else:
            rs.set_on(st, 'A', what, False)


def after_a_stop(people, how, settle_days, days):
    p, st, q, pv = alone(people)
    before = live(p, st, q, pv, settle_days)[-1]
    stop(st, how)
    seen = live(p, st, q, pv, days)
    hottest = limits(p)['hottest_borne_c']
    return p, before, seen[:next((i+1 for i, reading in enumerate(seen) if reading['celsius'] > hottest), len(seen))]


def first_h(seen, crossed):
    return next((round(i*STEP_S/3600.0, 1) for i, reading in enumerate(seen) if crossed(reading)), None)


def _span(seen, reading):
    values = [r[reading] for r in seen]
    return [float(f'{v:.4g}') for v in (min(values), max(values))]


def evidence(days=30, settle_days=2, stopped_days=3):
    out = {'schema': 'WF_RING_ALONE', 'status': 'SIMULATION, PROTOTYPE values', 'question': 'Can ring A keep its people alive on its own, and what do the others show when one machine stops?'}
    p = None
    for people in (6, 12):
        p, q, pv, seen = swap_and_live(people, days)
        dry_h = first_h(seen, lambda r: r['clean_water_kg'] < 0.01*seen[0]['clean_water_kg'])
        out[f'{people} people'] = dict({k: _span(seen, k) for k in seen[0]}, days=days, clean_tank_empty_after_days=dry_h and round(dry_h/24, 1), worst_ledger_kg=max(abs(v) for v in rp.ledgers(q, pv).values()))
    out['limits'] = limits(p)
    out['one machine stopped, 6 people'] = {}
    for name, how in STOPS.items():
        p, before, seen = after_a_stop(6, how, settle_days, stopped_days)
        out['one machine stopped, 6 people'][name] = dict(
            hours_to_the_co2_limit=first_h(seen, lambda r: r['co2_share'] > out['limits']['co2_share']), hours_to_headaches=first_h(seen, lambda r: r['co2_share'] > out['limits']['headache_co2_share']),
            hours_shown=round((len(seen)-1)*STEP_S/3600.0, 1), hours_to_too_warm=first_h(seen, lambda r: r['celsius'] > out['limits']['warmest_c']), hours_to_unbearable_heat=first_h(seen, lambda r: r['celsius'] > out['limits']['hottest_borne_c']),
            clean_water_kg=[round(before['clean_water_kg'], 1), round(seen[-1]['clean_water_kg'], 1)], wet_waste_kg=[round(before['wet_waste_kg'], 1), round(seen[-1]['wet_waste_kg'], 1)])
    return out


if __name__ == '__main__':
    found = json.dumps(evidence(), indent=1)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(found+'\n')
    print(found)
