"""One ring keeping people alive on its own: the other stands empty and without any equipment running, both power lines feed the one, and the six or all
twelve people live on its air unit, cooling, water and waste bays. Its membranes are sized for ten (ring_provisions strings_people). Then one machine after another stops and the readings that all panels share say what
its people notice first. Ring B has no waste bay of its own, so
alone it keeps its waste wet, and no staple farm. With its farm bays lit it also counts the food picked there and the oxygen the plants give. It holds no value: rates come from ring_services and ring_provisions, limits from them and from cabin_air. Standard library only.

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
FARM_LAMPS = {'farm_leaf': 3, 'farm_fruit': 3, 'farm_potato': 2, 'farm_wheat': 1}      # as WfFoodBeds.LAMPS_AT_FIRST; the Garden's lamps rest
LAMPS_BACK_BELOW_K = 1.0         # as WfProvisionedServices
OTHER = {'A': 'B', 'B': 'A'}
NOT_IN_THE_RING = {'A': (), 'B': ('DRYER',)}      # the waste bay stands in ring A alone (habitat.ring_bays)
STOPS = {'power line A': [('open', 'A')], 'both power lines': [('open', 'A'), ('open', 'B')], 'cooling (both loops)': [('switch', 'P1'), ('switch', 'P2')],
         'air unit': [('switch', 'CO2')], 'water membranes': [('switch', 'WATER')], 'waste dryer': [('switch', 'DRYER')]}


def alone(people, with_farms=False, ring='A'):
    base = rs.params()
    doc = rp.load()
    layout = 'farms' if with_farms else 'today'
    q, p = rp.params(base, doc, layout=layout), rp.services_params(base, doc, layout)
    empty = OTHER[ring]
    st, pv = rs.start(p, {ring: people, empty: 0}), rp.start(q)
    for equipment in st['ring'][empty]['on']:
        rs.set_on(st, empty, equipment, False)
    for equipment in NOT_IN_THE_RING[ring]:
        rs.set_on(st, ring, equipment, False)
    if with_farms:
        rs.set_on(st, ring, 'GARDEN', False)
        for bed, level in farm_lamps(pv, ring).items():
            light_the_bed(q, pv, ring, bed, level)
        pv['init']['ring'][ring] = dict(mass=rp.ring_mass(q, pv, ring), carbon=rp.plant_carbon(q, pv, ring))
    return p, st, q, pv


def farm_lamps(pv, ring):
    return {bed: level for bed, level in FARM_LAMPS.items() if bed in pv['ring'][ring]['beds']}


def light_the_bed(q, pv, ring, bed, level):
    """The bed's lamps at a level, and its plants as much smaller as that light has let them grow."""
    share = 1.0 if level > len(q['lamp_shares']) else q['lamp_shares'][level-1]
    rp.set_lamps(q, pv, ring, bed, level)
    for planting in pv['ring'][ring]['beds'][bed]['plantings']:
        planting['dry'] *= share
        planting['water'] *= share


def readings(p, st, pv, ring='A'):
    air, held = st['ring'][ring], pv['ring'][ring]
    return dict(celsius=air['T']-273.15, humidity=rs.rh(p, air['T'], air['m_w']), co2_share=rs.x_co2(p, air['T'], air['m_c']), clean_water_kg=held['potable'],
                wet_waste_kg=sum(held[k] for k in ('brine_w', 'brine_s', 'trash_w', 'trash_s')))


def limits(p):
    headache_share = next(b['kpa'] for b in cabin_air.BANDS if b['id'] == 'DEGRADED')*1000.0/p['P_Pa']
    return dict(warmest_c=p['T_max']-273.15, hottest_borne_c=p['T_max']-273.15+BORNE_ABOVE_WARMEST_K, co2_share=p['co2_max'], headache_co2_share=headache_share)


def live(p, st, q, pv, days, ring='A'):
    """Days in steps of STEP_S: the first and the last reading, and the highest and the lowest on the way."""
    seen = [readings(p, st, pv, ring)]
    for _ in range(int(days*rp.DAY_S/STEP_S)):
        if 'farm_leaf' in pv['ring'][ring]['beds']:
            rest_the_lamps_in_the_heat(p, st, q, pv, ring)
        rp.step(p, st, q, pv, STEP_S)
        seen.append(readings(p, st, pv, ring))
    return seen


def rest_the_lamps_in_the_heat(p, st, q, pv, ring):
    resting = pv['ring'][ring]['beds']['farm_leaf']['level'] == 0
    rests = st['ring'][ring]['T'] > p['T_max']-(LAMPS_BACK_BELOW_K if resting else 0.0)
    if rests != resting:
        for bed, level in farm_lamps(pv, ring).items():
            rp.set_lamps(q, pv, ring, bed, 0 if rests else level)


def swap_and_live(people, days, with_farms=False, ring='A'):
    p, st, q, pv = alone(people, with_farms, ring)
    seen = []
    while days > 0:
        seen += live(p, st, q, pv, min(days, SWAP_EVERY_DAYS), ring)
        rp.swap_membranes(q, pv, ring)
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


def from_the_farms(q, pv, people, days, ring='A'):
    """What the lit farm bays gave over those days, beside what the people used."""
    counted = pv['acc'][ring]
    picked_J = sum(pv['ring'][ring]['fresh'][c['id']]*c['energy_J_kg'] for c in q['crops'])+counted['fresh_J']
    return dict(calories_picked_share=float(f"{picked_J/(people*q['energy_W']*rp.DAY_S*days):.2g}"), oxygen_share=float(f"{counted['o2_given']/counted['o2_used']:.2g}"),
                carbon_dioxide_taken_share=float(f"{counted['co2_taken']/counted['co2_made']:.2g}"))


def first_h(seen, crossed):
    return next((round(i*STEP_S/3600.0, 1) for i, reading in enumerate(seen) if crossed(reading)), None)


def clean_tank_empty_after_days(seen):
    empty_h = first_h(seen, lambda r: r['clean_water_kg'] < 0.01*seen[0]['clean_water_kg'])
    return empty_h and round(empty_h/24, 1)


def _span(seen, reading):
    values = [r[reading] for r in seen]
    return [float(f'{v:.4g}') for v in (min(values), max(values))]


def evidence(days=30, settle_days=2, stopped_days=3):
    out = {'schema': 'WF_RING_ALONE', 'status': 'SIMULATION, PROTOTYPE values', 'question': 'Can either ring keep its people alive on its own, and what do the others show when one machine of ring A stops?'}
    for ring, prefix in (('A', ''), ('B', 'ring B, ')):
        for people in (6, 12):
            _, q, pv, seen = swap_and_live(people, days, ring=ring)
            out[f'{prefix}{people} people'] = dict({k: _span(seen, k) for k in seen[0]}, days=days, clean_tank_empty_after_days=clean_tank_empty_after_days(seen), worst_ledger_kg=max(abs(v) for v in rp.ledgers(q, pv).values()))
        for people in (6, 12):
            p, q, pv, seen = swap_and_live(people, days, with_farms=True, ring=ring)
            out[f'{prefix}{people} people, farms lit'] = dict({k: _span(seen, k) for k in seen[0]}, days=days, clean_tank_empty_after_days=clean_tank_empty_after_days(seen), **from_the_farms(q, pv, people, days, ring), worst_ledger_kg=max(abs(v) for v in rp.ledgers(q, pv).values()))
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
