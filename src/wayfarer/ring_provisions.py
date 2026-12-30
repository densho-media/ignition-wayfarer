"""SYS-004 ring provisions: the water, waste and food of both habitat rings, coupled to their people, air and power. Standard library only.

ring_services (SYS-003) stays the only model of the rings' air, heat and electricity. This module adds machines to its equipment list and
passes it three flows per ring: vapour, CO2 taken by plants, and the lamp and heater power that leaves as vapour or plant matter instead
of cabin heat. It reads back the people, the CO2, the humidity, which machines have power and the water the cooling coil condenses.
Rates and their sources: data/ring_provisions.toml, data/life_support.toml (owner study rows). Unknown values are listed there as OPEN.

Per ring, in kg:
    potable -> crew (drink, wash) -> grey -> membranes -> potable + brine;   condensate -> plants' solution, the rest -> grey
    slime s on the membranes doubles until it covers them: ds/dt = mu s (1 - s); flow = clean flow / (1 + s (1/f_full - 1))
    brine and trash -> dryer -> vapour (back through the coil) + pressed bricks
    plants: CO2 + H2O + light -> sugar + O2; sugar -> growth (carbon use efficiency) + breathing (all day and night)
    harvest -> fresh food + wet trash; crew eat fresh food up to a serving, the packaged store covers the rest of the day's energy
A person's drink is what closes the day's mass balance: out (vapour, urine, stool, CO2) less O2 and food.
What a short supply leaves uncovered is taken from the body and counted.

Steps. ring_services settles the switchboard; the flows are worked out from the state at the step's start and held over the step, during which
ring_services' own Runge-Kutta equations run with them added. `run_ahead` plays weeks without the air model: humidity steady, all vapour
condensed, all machines powered. Godot (godot/scripts/systems/ring_provisions.gd) repeats both and must reproduce `proof`.

    python3 src/wayfarer/ring_provisions.py             # what the rings give and need, today and with the farm bays
    python3 src/wayfarer/ring_provisions.py <out.json>  # the runtime package, and beside it the cases a check replays
"""
import json
import math
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import life_support   # noqa: E402
import ring_services as rs   # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = 'data/ring_provisions.toml'
FILE = 'wf_ring_provisions.json'
CASES_FILE = 'wf_ring_provisions_cases.json'
SCHEMA = 'WF_RING_PROVISIONS'
TOLERANCE = {'rel': 1e-9, 'abs': 1e-9}
DAY_S = 86400.0
HOUR_S = 3600.0
KCAL_J = 4184.0
M_C = 0.012011
M_O2 = 0.031998
M_H2O = 0.018015
CO2_PER_C = rs.M_CO2/M_C
O2_PER_C = M_O2/M_C
H2O_PER_C = M_H2O/M_C
SUGAR_PER_C = CO2_PER_C + H2O_PER_C - O2_PER_C
STOCKS = ('potable', 'solution', 'grey_w', 'grey_s', 'brine_w', 'brine_s', 'trash_w', 'trash_s', 'brick_w', 'brick_s', 'body')
MASS_IN = ('packaged', 'goods', 'makeup', 'o2_used', 'co2_taken', 'condensate')
MASS_OUT = ('o2_given', 'co2_made', 'vapour_crew', 'vapour_plants', 'vapour_dryer')
COUNTED = ('turnover', 'cleaned', 'won_back', 'harvested', 'harvested_c', 'need_J', 'fresh_J', 'short_J', 'short_water', 'lamp_J')
VALID_TO_C = 35.0
SURVIVAL_OFF = dict(survival=False, shed=True, slots=[])


def load(root=ROOT):
    return tomllib.loads((Path(root)/DATA).read_text())


def lamp_power_W(doc, crop, area_m2):
    plants = doc['plants']
    photons_umol_s = crop['light_mol_m2_d']*1e6/(crop['photoperiod_h']*HOUR_S)*area_m2
    return photons_umol_s/(plants['led_efficacy']['value']*plants['light_delivery']['value'])


def machines(doc, layout):
    """The equipment entries this model adds to ring_services: the membranes, the dryer and the farm lamps' groups."""
    out = [dict(id='WATER', W=doc['water']['machine_W']['value'], bus='A', **SURVIVAL_OFF),
           dict(id='DRYER', W=doc['waste']['dryer_W']['value'], bus='A', **SURVIVAL_OFF)]
    known = {'GARDEN', 'WATER', 'DRYER'}
    for bed in doc['layout'][layout]['beds']:
        if bed['lamp'] not in known:
            known.add(bed['lamp'])
            power_W = lamp_power_W(doc, doc['crop'][bed['crop']], bed['area_m2'])
            out += [dict(id=f"{bed['lamp']}.{k + 1}", W=power_W*share, bus='B', **SURVIVAL_OFF)
                    for k, share in enumerate(doc['lamps']['group_shares'])]
    return out


def services_params(p_services, doc, layout):
    """ring_services' parameters with the added machines; its own published package is untouched."""
    return dict(p_services, equipment=[*p_services['equipment'], *machines(doc, layout)])


def mean_canopy(crop):
    share = crop['closure_days']/crop['cycle_days']
    return 1.0 - share*crop['closure_exponent']/(crop['closure_exponent'] + 1.0)


def crop_params(name, crop):
    mean = mean_canopy(crop)
    edible = crop['harvest_index']
    return dict(id=name, title=crop['title'], photoperiod_h=crop['photoperiod_h'], cycle_days=crop['cycle_days'], edible=edible,
                edible_water=crop['edible_water'], carbon=crop['carbon'], carbon_use=crop['carbon_use'], closure_days=crop['closure_days'],
                closure_exponent=crop['closure_exponent'], energy_J_kg=crop['energy_kcal_kg']*KCAL_J, serving_kg_s=crop['serving_kg']/DAY_S,
                grown_kg_m2=crop['dry_kg_m2_d']*crop['cycle_days'],
                gross_c_kg_m2_s=crop['dry_kg_m2_d']/mean*crop['carbon']/crop['carbon_use']/DAY_S,
                transpiration_kg_m2_s=crop['transpiration_kg_m2_d']/mean/DAY_S,
                tissue_water=edible*crop['edible_water']/(1.0 - crop['edible_water'])
                + (1.0 - edible)*crop['inedible_water']/(1.0 - crop['inedible_water']))


def params(p_services, doc=None, reg=None, layout='today'):
    """Everything the step needs beyond ring_services' own parameters."""
    doc = doc or load()
    reg = reg or life_support.load()
    owner = life_support.rates(reg)
    crew = {k: v['value'] for k, v in doc['crew'].items()}
    water = {k: v['value'] for k, v in doc['water'].items()}
    waste = {k: v['value'] for k, v in doc['waste'].items()}
    plants = {k: v['value'] for k, v in doc['plants'].items()}
    o2 = owner['O2']/DAY_S
    urine_w, fecal_w = crew['urine_water']/DAY_S, crew['fecal_water']/DAY_S
    wash_s, fecal_s = (crew['urine_solids'] + crew['sweat_solids'])/DAY_S, crew['fecal_solids']/DAY_S
    eaten = (owner['FOOD'] - crew['packaging'] - crew['adhered_food'])/DAY_S
    energy_W = p_services['q_sens'] + rs.BVAD['latent_W']
    body_out = p_services['g_w'] + p_services['g_c'] + urine_w + wash_s + fecal_w + fecal_s
    drink = body_out - o2 - eaten
    turnover = owner['WATER_TURNOVER']/DAY_S
    ratio = waste['brick_moisture']/(1.0 - waste['brick_moisture'])
    goods = owner['WASTE'] - crew['packaging'] - crew['adhered_food'] - crew['fecal_water'] - crew['fecal_solids']
    return dict(
        layout=layout, o2=o2, vapour=p_services['g_w'], co2=p_services['g_c'], urine_w=urine_w, wash_s=wash_s, fecal_w=fecal_w, fecal_s=fecal_s,
        body_out=body_out, energy_W=energy_W, packaged_J_kg=energy_W/eaten, gross_per_eaten=owner['FOOD']/DAY_S/eaten,
        packaging_share=crew['packaging']/owner['FOOD'], adhered_share=crew['adhered_food']/owner['FOOD'],
        adhered_moisture=crew['adhered_food_moisture'], goods=goods/DAY_S, goods_moisture=crew['goods_moisture'],
        drink_nominal=drink, wash=turnover - drink, food_kg_d=owner['FOOD'], food_store_kg=life_support.stores(reg)['FOOD'],
        recovery=float(reg['process']['water_recovery']['default']),
        potable_start=turnover*DAY_S*water['stock_days']*reg['consumers']['stress'], crop_reserve=water['crop_reserve'],
        membrane_kg_s=turnover*water['strings_people'], slime_rate=math.log(2.0)/(water['slime_doubling_days']*DAY_S),
        slime_start=water['slime_start'], slime_drag=1.0/water['slime_full_flow'] - 1.0, swap_flush_kg=water['swap_flush_kg'],
        dryer_kg_s=waste['dryer_W']*waste['dryer_efficiency']/rs.H_FG, brick_ratio=ratio,
        co2_zero=plants['co2_zero_ppm']*1e-6, co2_full=plants['co2_full_ppm']*1e-6, humid_full=plants['humid_full_rh'],
        sugar_s=plants['sugar_days']*DAY_S, sugar_J_kg_c=plants['sugar_J_per_kg_C'], solution_kg_m2=plants['solution_kg_m2'],
        lamp_shares=list(doc['lamps']['group_shares']), lamp_W={m['id']: m['W'] for m in machines(doc, layout) if m['id'].startswith('LAMP_')},
        crops=[crop_params(name, crop) for name, crop in doc['crop'].items()], beds=[dict(b) for b in doc['layout'][layout]['beds']])


# ---------- state ------------------------------------------------------------------------------------------------------------------------

def crop_of(q, bed):
    return next(c for c in q['crops'] if c['id'] == bed['crop'])


def canopy(crop, age_days):
    return min(1.0, math.pow(age_days/crop['closure_days'], crop['closure_exponent']))


def grown_share(crop, age_days):
    """The part of a planting's final growth that stands at this age under full light."""
    close, n = crop['closure_days'], crop['closure_exponent']
    lit_days = age_days*canopy(crop, age_days)/(n + 1.0) if age_days < close else age_days - close*n/(n + 1.0)
    return lit_days/(crop['cycle_days'] - close*n/(n + 1.0))


def ring_beds(q, ring):
    return [b for b in q['beds'] if b['ring'] == ring]


def solution_full(q, ring):
    return q['solution_kg_m2']*sum(b['area_m2'] for b in ring_beds(q, ring))


def start(q):
    """Fresh membranes, full loop, empty waste, plantings of staggered age, no fresh food; the food store holds the owner's category."""
    ring = {}
    for r in rs.RINGS:
        rr = {k: 0.0 for k in STOCKS}
        rr.update(potable=q['potable_start'], solution=solution_full(q, r), slime=q['slime_start'], makeup_open=False, pick_when_ripe=True,
                  fresh={c['id']: 0.0 for c in q['crops']}, beds={})
        for b in ring_beds(q, r):
            c = crop_of(q, b)
            n = b['plantings']
            plantings = []
            for k in range(n):
                age = (k + 0.5)/n*c['cycle_days']
                dry = c['grown_kg_m2']*b['area_m2']/n*grown_share(c, age)
                plantings.append(dict(age_days=age, dry=dry, water=dry*c['tissue_water'], sugar_c=0.0))
            rr['beds'][b['id']] = dict(level=len(q['lamp_shares']) + 1, plantings=plantings)
        ring[r] = rr
    pv = dict(t_s=0.0, ring=ring, food_store=q['food_store_kg'], acc={r: {k: 0.0 for k in (*MASS_IN, *MASS_OUT, *COUNTED)} for r in rs.RINGS})
    pv['init'] = dict(food_store=pv['food_store'], ring={r: dict(mass=ring_mass(q, pv, r), carbon=plant_carbon(q, pv, r)) for r in rs.RINGS})
    return pv


def plant_carbon(q, pv, ring):
    total = 0.0
    for b in ring_beds(q, ring):
        carbon = crop_of(q, b)['carbon']
        for x in pv['ring'][ring]['beds'][b['id']]['plantings']:
            total += x['dry']*carbon + x['sugar_c']
    return total


def ring_mass(q, pv, ring):
    rr = pv['ring'][ring]
    total = 0.0
    for k in STOCKS:
        total += rr[k]
    for c in q['crops']:
        total += rr['fresh'][c['id']]
    for b in ring_beds(q, ring):
        for x in rr['beds'][b['id']]['plantings']:
            total += x['dry'] + x['water'] + x['sugar_c']*SUGAR_PER_C
    return total


# ---------- what people do -----------------------------------------------------------------------------------------------------------------

def swap_membranes(q, pv, ring):
    rr = pv['ring'][ring]
    flush = min(q['swap_flush_kg'], rr['potable'])
    rr['potable'] -= flush
    rr['brine_w'] += flush
    rr['slime'] = q['slime_start']


def wash_more(q, pv, ring, kg):
    """A shower or a load of laundry on top of the daily turnover; returns the water it got."""
    rr = pv['ring'][ring]
    got = min(kg, rr['potable'])
    rr['potable'] -= got
    rr['grey_w'] += got
    pv['acc'][ring]['turnover'] += got
    return got


def set_makeup(q, pv, ring, is_open):
    pv['ring'][ring]['makeup_open'] = bool(is_open)


def set_lamps(q, pv, ring, bed, level):
    """0 dark ... number of groups + 1 full; the levels between burn the groups in order of power."""
    pv['ring'][ring]['beds'][bed]['level'] = int(level)


def set_pick_when_ripe(q, pv, ring, on):
    pv['ring'][ring]['pick_when_ripe'] = bool(on)


def is_ripe(q, pv, bed, planting):
    return pv['ring'][bed['ring']]['beds'][bed['id']]['plantings'][planting]['age_days'] >= crop_of(q, bed)['cycle_days'] - 1e-9


def harvest(q, pv, ring, bed_id, planting):
    """Picks one planting at any age and sows it again; returns the fresh food in kg."""
    bed = next(b for b in ring_beds(q, ring) if b['id'] == bed_id)
    c = crop_of(q, bed)
    rr = pv['ring'][ring]
    x = rr['beds'][bed_id]['plantings'][planting]
    food_dry = x['dry']*c['edible']
    food_water = food_dry*c['edible_water']/(1.0 - c['edible_water'])
    food = food_dry + food_water
    rr['fresh'][c['id']] += food
    rr['trash_s'] += x['dry'] - food_dry + x['sugar_c']*SUGAR_PER_C
    rr['trash_w'] += x['water'] - food_water
    pv['acc'][ring]['harvested'] += food
    pv['acc'][ring]['harvested_c'] += x['dry']*c['carbon'] + x['sugar_c']
    x.update(age_days=0.0, dry=0.0, water=0.0, sugar_c=0.0)
    return food


# ---------- the flows of one step ------------------------------------------------------------------------------------------------------------

def in_photoperiod(crop, bed, t_s):
    hour = math.fmod(t_s/HOUR_S - bed['start_h'] + 24.0 + 1e-9, 24.0)
    return hour < crop['photoperiod_h']


def group_wanted(q, pv, bed, group):
    """Level 1 burns the smaller group, 2 the larger, 3 both."""
    level = pv['ring'][bed['ring']]['beds'][bed['id']]['level']
    return in_photoperiod(crop_of(q, bed), bed, pv['t_s']) and (level == group + 1 or level > len(q['lamp_shares']))


def switch_lamps(q, pv, st):
    for r in rs.RINGS:
        wanted = {}
        for b in ring_beds(q, r):
            if b['lamp'] != 'GARDEN':
                for k in range(len(q['lamp_shares'])):
                    wanted[f"{b['lamp']}.{k + 1}"] = group_wanted(q, pv, b, k)
        for lamp in q['lamp_W']:
            on = wanted.get(lamp, False)
            if st['ring'][r]['on'][lamp] != on:
                rs.set_on(st, r, lamp, on)


def _crew(q, pv, ring, n, dt):
    if n == 0:
        return
    rr, acc = pv['ring'][ring], pv['acc'][ring]
    need_J = n*q['energy_W']*dt
    left_J = need_J
    food = 0.0
    for c in q['crops']:
        take = min(rr['fresh'][c['id']], n*c['serving_kg_s']*dt, left_J/c['energy_J_kg'])
        rr['fresh'][c['id']] -= take
        left_J -= take*c['energy_J_kg']
        food += take
    acc['fresh_J'] += need_J - left_J
    wanted = left_J/q['packaged_J_kg']
    in_store = pv['food_store']/q['gross_per_eaten']
    eaten = min(wanted, in_store)
    gross = min(eaten*q['gross_per_eaten'], pv['food_store'])
    pv['food_store'] -= gross
    acc['packaged'] += gross
    acc['need_J'] += need_J
    acc['short_J'] += (wanted - eaten)*q['packaged_J_kg']
    adhered = gross*q['adhered_share']
    goods = n*q['goods']*dt
    acc['goods'] += goods
    rr['trash_w'] += adhered*q['adhered_moisture'] + goods*q['goods_moisture'] + n*q['fecal_w']*dt
    rr['trash_s'] += gross*q['packaging_share'] + adhered*(1.0 - q['adhered_moisture']) + goods*(1.0 - q['goods_moisture']) + n*q['fecal_s']*dt
    o2 = n*q['o2']*dt
    thirst = n*q['body_out']*dt - o2 - food - wanted
    drink = min(max(thirst, 0.0), rr['potable'])
    rr['potable'] -= drink
    wash = min(n*q['wash']*dt, rr['potable'])
    rr['potable'] -= wash
    extra_urine = max(-thirst, 0.0)
    rr['grey_w'] += wash + n*q['urine_w']*dt + extra_urine
    rr['grey_s'] += n*q['wash_s']*dt
    acc['turnover'] += drink + wash
    acc['short_water'] += max(thirst, 0.0) - drink + n*q['wash']*dt - wash
    acc['o2_used'] += o2
    acc['co2_made'] += n*q['co2']*dt
    acc['vapour_crew'] += n*q['vapour']*dt
    rr['body'] += food + eaten + drink + o2 - n*q['body_out']*dt - extra_urine


def _air_factor(q, x_co2):
    return min(max((x_co2 - q['co2_zero'])/(q['co2_full'] - q['co2_zero']), 0.0), 1.0)


def _humid_factor(q, rh):
    return min(max((1.0 - rh)/(1.0 - q['humid_full']), 0.0), 1.0)


def _lit_share(q, pv, bed, has_power, dt):
    """Light now against the light of the photoperiod averaged over the day."""
    if bed['lamp'] == 'GARDEN':
        return 1.0 if has_power('GARDEN') else 0.0
    share = 0.0
    for k, s in enumerate(q['lamp_shares']):
        lamp = f"{bed['lamp']}.{k + 1}"
        if group_wanted(q, pv, bed, k) and has_power(lamp):
            share += s
            pv['acc'][bed['ring']]['lamp_J'] += q['lamp_W'][lamp]*dt
    return share*24.0/crop_of(q, bed)['photoperiod_h']


def _plants(q, pv, ring, x_co2, rh, has_power, dt):
    """Growth of every planting; returns (vapour kg, CO2 taken kg, heat bound J)."""
    rr, acc = pv['ring'][ring], pv['acc'][ring]
    air = _air_factor(q, x_co2)
    humid = _humid_factor(q, rh)
    lit = []
    asked = 0.0
    for b in ring_beds(q, ring):
        c = crop_of(q, b)
        light = _lit_share(q, pv, b, has_power, dt)
        for x in rr['beds'][b['id']]['plantings']:
            leaves = 0.0 if x['age_days'] >= c['cycle_days'] - 1e-9 else canopy(c, x['age_days'])*light*b['area_m2']/b['plantings']*dt
            gross_c = c['gross_c_kg_m2_s']*leaves*air
            vapour = c['transpiration_kg_m2_s']*leaves*humid
            asked += vapour + gross_c*(H2O_PER_C + c['tissue_water']*c['carbon_use']/c['carbon'])
            lit.append((c, x, gross_c, vapour))
    watered = min(1.0, rr['solution']/asked) if asked > 0.0 else 1.0
    keep = math.exp(-dt/q['sugar_s'])
    vapour_sum = 0.0
    net_c = 0.0
    for c, x, gross_c, vapour in lit:
        gross_c *= watered
        vapour *= watered
        sugar_c = x['sugar_c']*keep + gross_c/dt*q['sugar_s']*(1.0 - keep)
        used_c = x['sugar_c'] + gross_c - sugar_c
        grown_c = c['carbon_use']*used_c
        breathed_c = used_c - grown_c
        dry = grown_c/c['carbon']
        tissue = min(dry*c['tissue_water'], max(rr['solution'], 0.0))
        x['sugar_c'] = sugar_c
        x['dry'] += dry
        x['water'] += tissue
        x['age_days'] = min(x['age_days'] + dt/DAY_S, c['cycle_days'])
        rr['solution'] += breathed_c*H2O_PER_C - gross_c*H2O_PER_C + grown_c*SUGAR_PER_C - dry - tissue - vapour
        vapour_sum += vapour
        net_c += gross_c - breathed_c
    if rr['pick_when_ripe']:
        for b in ring_beds(q, ring):
            for k in range(b['plantings']):
                if is_ripe(q, pv, b, k):
                    harvest(q, pv, ring, b['id'], k)
    acc['vapour_plants'] += vapour_sum
    acc['co2_taken'] += net_c*CO2_PER_C
    acc['o2_given'] += net_c*O2_PER_C
    return vapour_sum, net_c*CO2_PER_C, vapour_sum*rs.H_FG + net_c*q['sugar_J_kg_c']


def membrane_flow(q, rr):
    """What the membranes can pass now, kg/s."""
    return q['membrane_kg_s']/(1.0 + rr['slime']*q['slime_drag'])


def _membranes(q, pv, ring, has_power, dt):
    rr, acc = pv['ring'][ring], pv['acc'][ring]
    if has_power('WATER') and rr['grey_w'] > 0.0:
        passed = min(membrane_flow(q, rr)*dt, rr['grey_w'])
        solids = rr['grey_s']*passed/rr['grey_w']
        clean = passed*q['recovery']
        rr['grey_w'] -= passed
        rr['grey_s'] -= solids
        rr['potable'] += clean
        rr['brine_w'] += passed - clean
        rr['brine_s'] += solids
        acc['cleaned'] += clean
    rr['slime'] = 1.0/(1.0 + (1.0/rr['slime'] - 1.0)*math.exp(-q['slime_rate']*dt))


def _dryer(q, pv, ring, has_power, dt):
    rr, acc = pv['ring'][ring], pv['acc'][ring]
    if not has_power('DRYER'):
        return 0.0
    wet = [max(rr[k + '_w'] - q['brick_ratio']*rr[k + '_s'], 0.0) for k in ('brine', 'trash')]
    free = wet[0] + wet[1]
    if free <= 0.0:
        return 0.0
    vapour = min(q['dryer_kg_s']*dt, free)
    share = vapour/free
    for k, w in zip(('brine', 'trash'), wet):
        solids = rr[k + '_s']*share
        left = (rr[k + '_w'] - w)*share
        rr[k + '_s'] -= solids
        rr[k + '_w'] -= w*share + left
        rr['brick_s'] += solids
        rr['brick_w'] += left
    acc['vapour_dryer'] += vapour
    acc['won_back'] += vapour
    return vapour


def _refill(q, pv, ring):
    rr = pv['ring'][ring]
    if rr['makeup_open'] and rr['potable'] < q['potable_start']:
        pv['acc'][ring]['makeup'] += q['potable_start'] - rr['potable']
        rr['potable'] = q['potable_start']
    missing = solution_full(q, ring) - rr['solution']
    spare = rr['potable'] - q['crop_reserve']*q['potable_start']
    if missing > 0.0 and spare > 0.0:
        given = min(missing, spare)
        rr['potable'] -= given
        rr['solution'] += given


def flows(q, pv, ring, n, x_co2, rh, has_power, dt):
    """One ring's crew, plants, membranes and dryer over dt: what the cabin gets besides the crew's own breath, as rates."""
    _refill(q, pv, ring)
    _crew(q, pv, ring, n, dt)
    plant_vapour, co2, bound_J = _plants(q, pv, ring, x_co2, rh, has_power, dt)
    _membranes(q, pv, ring, has_power, dt)
    dried = _dryer(q, pv, ring, has_power, dt)
    return dict(vapour=(plant_vapour + dried)/dt, co2=co2/dt, heat_W=(bound_J + dried*rs.H_FG)/dt)


def take_condensate(q, pv, ring, kg):
    rr = pv['ring'][ring]
    to_plants = min(max(solution_full(q, ring) - rr['solution'], 0.0), kg)
    rr['solution'] += to_plants
    rr['grey_w'] += kg - to_plants
    pv['acc'][ring]['condensate'] += kg


# ---------- the coupled step -----------------------------------------------------------------------------------------------------------------

def _derivs(p, st, plan, y, given):
    dy = rs.derivs(p, st, plan, y)
    for k, r in enumerate(rs.RINGS):
        o = k*rs.Y_RING
        g = given[r]
        dy[o] -= g['heat_W']/p['C']
        dy[o + 1] += g['vapour']
        dy[o + 2] -= g['co2']
        dy[o + 3] += g['vapour']
        dy[o + 6] += g['co2']
        dy[o + 8] -= g['heat_W']
    return dy


def _services_step(p, st, plan, given, dt):
    """ring_services.step with the plan already settled and the given flows added to its equations."""
    y = rs.pack_y(st)
    span = range(len(y))
    k1 = _derivs(p, st, plan, y, given)
    k2 = _derivs(p, st, plan, [y[i] + 0.5*dt*k1[i] for i in span], given)
    k3 = _derivs(p, st, plan, [y[i] + 0.5*dt*k2[i] for i in span], given)
    k4 = _derivs(p, st, plan, [y[i] + dt*k3[i] for i in span], given)
    out = [y[i] + dt/6.0*(k1[i] + 2.0*k2[i] + 2.0*k3[i] + k4[i]) for i in span]
    o = rs.Y_RING*len(rs.RINGS)
    for j in range(3):
        if out[o + j] < 0.0:
            short = -out[o + j]
            out[o + j] = 0.0
            out[o + 3 + (0 if j == 0 else 1 + j)] -= short
            out[o + 7] -= short
            out[o + 8] += short
    rs.unpack_y(st, out)
    st['t_s'] += dt
    st['plan'] = plan


def step(p, st, q, pv, dt):
    """Advance ring_services' state st and the provisions pv together by dt seconds. p comes from services_params."""
    switch_lamps(q, pv, st)
    plan = rs.settle(p, st)
    given = {}
    for r in rs.RINGS:
        rr = st['ring'][r]
        given[r] = flows(q, pv, r, st['occ'][r], rs.x_co2(p, rr['T'], rr['m_c']), rs.rh(p, rr['T'], rr['m_w']),
                         lambda m, run=plan['run'][r]: run[m] in ('BUS', 'PACK'), dt)
    before = {r: st['acc'][f'{r}.w_cond'] for r in rs.RINGS}
    _services_step(p, st, plan, given, dt)
    for r in rs.RINGS:
        take_condensate(q, pv, r, st['acc'][f'{r}.w_cond'] - before[r])
    pv['t_s'] += dt


def run_ahead(q, pv, occupants, days, dt=HOUR_S, x_co2=0.003, rh=0.45):
    """Weeks and months without the air model: every machine powered, the cabin's CO2 and humidity steady, all vapour condensed."""
    for _ in range(int(round(days*DAY_S/dt))):
        for r in rs.RINGS:
            g = flows(q, pv, r, occupants[r], x_co2, rh, lambda m: True, dt)
            take_condensate(q, pv, r, g['vapour']*dt + occupants[r]*q['vapour']*dt)
        pv['t_s'] += dt


# ---------- ledgers and readouts ---------------------------------------------------------------------------------------------------------------

def ledgers(q, pv):
    """Every inventory's error in kg (0 to rounding)."""
    out = {}
    packaged = 0.0
    for r in rs.RINGS:
        a, i0 = pv['acc'][r], pv['init']['ring'][r]
        moved = sum(a[k] for k in MASS_IN) - sum(a[k] for k in MASS_OUT)
        out[f'{r}.mass_kg'] = ring_mass(q, pv, r) - i0['mass'] - moved
        out[f'{r}.plant_carbon_kg'] = plant_carbon(q, pv, r) - i0['carbon'] + a['harvested_c'] - a['co2_taken']/CO2_PER_C
        packaged += a['packaged']
    out['food_store_kg'] = pv['init']['food_store'] - pv['food_store'] - packaged
    return out


def readout(q, pv, occupants):
    """What a panel can show. Days are None while nobody eats."""
    people = sum(occupants[r] for r in rs.RINGS)
    need = sum(pv['acc'][r]['need_J'] for r in rs.RINGS)
    share = sum(pv['acc'][r]['fresh_J'] for r in rs.RINGS)/need if need > 0.0 else 0.0
    a_day = people*q['food_kg_d']
    out = dict(t_s=pv['t_s'], food_store_kg=pv['food_store'], fresh_share=share, days_on_packages=pv['food_store']/a_day if people else None,
               days_as_now=pv['food_store']/(a_day*(1.0 - share)) if people and share < 1.0 else None, rings={})
    for r in rs.RINGS:
        rr, a = pv['ring'][r], pv['acc'][r]
        fresh_J = sum(rr['fresh'][c['id']]*c['energy_J_kg'] for c in q['crops'])
        out['rings'][r] = dict({k: rr[k] for k in STOCKS}, slime=rr['slime'], flow_share=membrane_flow(q, rr)/q['membrane_kg_s'],
                               fresh_kg=sum(rr['fresh'].values()), fresh_person_days=fresh_J/(q['energy_W']*DAY_S),
                               o2_share=a['o2_given']/a['o2_used'] if a['o2_used'] > 0.0 else None,
                               co2_share=a['co2_taken']/a['co2_made'] if a['co2_made'] > 0.0 else None,
                               beds={b['id']: dict(level=rr['beds'][b['id']]['level'],
                                                   ripe=[min(x['age_days']/crop_of(q, b)['cycle_days'], 1.0) for x in rr['beds'][b['id']]['plantings']])
                                     for b in ring_beds(q, r)})
    return out


def crop_facts(doc, q):
    """Each crop against one person's day at nominal light: a table for panels, not part of the step."""
    out = []
    for c in q['crops']:
        raw = doc['crop'][c['id']]
        fresh = raw['dry_kg_m2_d']*c['edible']/(1.0 - c['edible_water'])
        food_J = fresh*c['energy_J_kg']
        o2 = raw['dry_kg_m2_d']*c['carbon']*O2_PER_C
        out.append(dict(id=c['id'], title=c['title'], fresh_kg_m2_d=fresh, food_J_m2_d=food_J, o2_kg_m2_d=o2, lamp_W_m2=lamp_power_W(doc, raw, 1.0),
                        lamp_W_m2_mean=lamp_power_W(doc, raw, 1.0)*c['photoperiod_h']/24.0,
                        food_m2_per_person=q['energy_W']*DAY_S/food_J, o2_m2_per_person=q['o2']*DAY_S/o2))
    return out


# ---------- proof --------------------------------------------------------------------------------------------------------------------------------

WATCH = dict(layout='farms', occupants={'A': 6, 'B': 6}, dt_s=300.0, end_s=36*HOUR_S, every_s=3*HOUR_S, events=[
    [0.0, 'services', 'switch', 'A', 'GARDEN', False], [0.0, 'services', 'switch', 'B', 'GARDEN', False], [0.0, 'services', 'switch', 'A', 'LAB', False],
    [6*HOUR_S, 'lamps', 'A', 'farm_potato', 1], [9*HOUR_S, 'swap', 'A'], [12*HOUR_S, 'services', 'switch', 'B', 'DRYER', False],
    [15*HOUR_S, 'wash', 'B', 60.0], [18*HOUR_S, 'services', 'fail', 'A.CO2.FAN'], [21*HOUR_S, 'services', 'fusion', False],
    [24*HOUR_S, 'services', 'fusion', True], [24*HOUR_S, 'services', 'reset', 'A'], [24*HOUR_S, 'services', 'reset', 'B'],
    [27*HOUR_S, 'pick', 'A', 'farm_leaf', 3], [30*HOUR_S, 'lamps', 'A', 'farm_wheat', 0]])
SEASON = dict(layout='farms', occupants={'A': 6, 'B': 6}, dt_s=HOUR_S, end_s=60*DAY_S, every_s=5*DAY_S, x_co2=0.003, rh=0.45, events=[
    [10*DAY_S, 'pick_when_ripe', 'B', False], [15*DAY_S, 'lamps', 'A', 'farm_potato', 2], [30*DAY_S, 'swap', 'A'], [35*DAY_S, 'makeup', 'B', True],
    [45*DAY_S, 'pick_when_ripe', 'B', True]])


def apply(q, pv, event, st=None):
    kind, args = event[1], event[2:]
    if kind == 'services':
        rs.apply(st, [event[0], *args])
    else:
        {'lamps': set_lamps, 'swap': swap_membranes, 'wash': wash_more, 'pick': harvest, 'makeup': set_makeup,
         'pick_when_ripe': set_pick_when_ripe}[kind](q, pv, *args)


def snapshot(pv):
    return json.loads(json.dumps({k: pv[k] for k in ('t_s', 'food_store', 'ring', 'acc')}))


def played(case, p, q):
    """A case from its start to its end: (checkpoints, services state, provisions)."""
    pv = start(q)
    st = rs.start(p, case['occupants'])
    points = [snapshot(pv)]
    todo = list(case['events'])
    in_air = 'x_co2' not in case
    while pv['t_s'] < case['end_s'] - 1e-6:
        while todo and todo[0][0] <= pv['t_s'] + 1e-6:
            apply(q, pv, todo.pop(0), st)
        if in_air:
            step(p, st, q, pv, case['dt_s'])
        else:
            run_ahead(q, pv, case['occupants'], case['dt_s']/DAY_S, case['dt_s'], case['x_co2'], case['rh'])
        if abs(pv['t_s']/case['every_s'] - round(pv['t_s']/case['every_s'])) < 1e-9:
            points.append(dict(snapshot(pv), services=rs.snapshot(st)) if in_air else snapshot(pv))
    return points, st, pv


def contract(s=None, reg=None, doc=None):
    doc = doc or load()
    reg = reg or life_support.load()
    base = rs.params(s, reg)
    layouts = {}
    for name in doc['layout']:
        q = params(base, doc, reg, name)
        layouts[name] = dict(title=doc['layout'][name]['title'], machines=machines(doc, name), params=q)
    proof = {}
    for name, case in (('watch', WATCH), ('season', SEASON)):
        q = layouts[case['layout']]['params']
        proof[name] = dict(case, checkpoints=played(case, services_params(base, doc, case['layout']), q)[0])
    return dict(schema=SCHEMA, version=doc['ring_provisions']['version'], notice=doc['ring_provisions']['notice'], tolerance=TOLERANCE,
                constants=dict(M_C=M_C, M_O2=M_O2, M_H2O=M_H2O), layouts=layouts, open=doc['open'],
                facts=crop_facts(doc, layouts['farms']['params']), proof=proof,
                sources=dict(bvad=doc['ring_provisions']['bvad'], **{k: doc[k] for k in ('crew', 'water', 'waste', 'plants', 'crop')}))


def write(root, out):
    package = contract(doc=load(root), reg=life_support.load(root))
    cases = dict(schema=SCHEMA + '_CASES', version=package['version'], proof=package.pop('proof'))
    for path, content in ((Path(out), package), (Path(out).with_name(CASES_FILE), cases)):
        path.write_text(json.dumps(content, separators=(',', ':')) + '\n')


def loop_water(pv):
    return sum(pv['ring'][r][k] for r in rs.RINGS for k in ('potable', 'solution', 'grey_w', 'brine_w', 'trash_w'))


def kept_up(q, pv, occupants, days, swap_days=30):
    """run_ahead with a membrane swap every swap_days."""
    for k in range(int(days/swap_days)):
        for r in rs.RINGS:
            swap_membranes(q, pv, r)
        run_ahead(q, pv, occupants, swap_days)


def report_supplies(base, doc, layout, crew, settle_days=90, mean_days=330):
    q = params(base, doc, layout=layout)
    pv = start(q)
    for r in rs.RINGS:
        set_makeup(q, pv, r, True)
    kept_up(q, pv, crew, settle_days)
    begin = json.loads(json.dumps(pv['acc']))
    store = pv['food_store']
    water = loop_water(pv)
    kept_up(q, pv, crew, mean_days)
    gained = (loop_water(pv) - water)/mean_days
    used = {k: sum(pv['acc'][r][k] - begin[r][k] for r in rs.RINGS)/mean_days for k in pv['acc']['A']}
    packaged = (store - pv['food_store'])/mean_days
    print(f"{layout}: {doc['layout'][layout]['title']}; crew {crew}, mean of {mean_days} days, membranes swapped every 30 days")
    print(f"  fresh food {used['harvested']:.2f} kg/d picked, {100*used['fresh_J']/used['need_J']:.1f} % of the calories; packaged {packaged:.2f} kg/d; "
          f"a full store lasts {q['food_store_kg']/packaged:.0f} d")
    print(f"  O2 given {used['o2_given']:.2f} of {used['o2_used']:.2f} kg/d; CO2 taken {used['co2_taken']:.2f} of {used['co2_made']:.2f} kg/d")
    print(f"  water used by people {used['turnover']:.1f}, membranes give {used['cleaned']:.1f}, dryer {used['won_back']:.2f}, plants breathe out "
          f"{used['vapour_plants']:.0f}, makeup {used['makeup']:.2f} kg/d; farm lamps {used['lamp_J']/DAY_S/1e3:.1f} kW mean")
    print(f"  the loop's water changes by {gained:+.2f} kg/d; making the oxygen the plants do not give would take "
          f"{(used['o2_used'] - used['o2_given'])*2*M_H2O/M_O2:.2f} kg/d of water (OPEN, not drawn)")
    print(f"  worst ledger {max(abs(v) for v in ledgers(q, pv).values()):.1e} kg")


def report_air(base, doc, layout, crew, off, lamps=(), days=3):
    q = params(base, doc, layout=layout)
    p = services_params(base, doc, layout)
    pv, st = start(q), rs.start(p, crew)
    for r, e in off:
        rs.set_on(st, r, e, False)
    for bed, level in lamps:
        set_lamps(q, pv, 'A', bed, level)
    warmest = dict.fromkeys(rs.RINGS, 0.0)
    dampest = dict.fromkeys(rs.RINGS, 0.0)
    thinnest = dict.fromkeys(rs.RINGS, 1.0)
    for _ in range(int(days*DAY_S/300.0)):
        step(p, st, q, pv, 300.0)
        for r in rs.RINGS:
            x = st['ring'][r]
            warmest[r] = max(warmest[r], x['T'] - 273.15)
            dampest[r] = max(dampest[r], rs.rh(p, x['T'], x['m_w']))
            thinnest[r] = min(thinnest[r], rs.x_co2(p, x['T'], x['m_c']))
    def ring_line(r):
        if warmest[r] > VALID_TO_C:
            return f'{r} beyond its cooler (over {VALID_TO_C:.0f} C, outside the air model)'
        return f'{r} up to {warmest[r]:.1f} C, {100*dampest[r]:.0f} % RH, CO2 down to {1e6*thinnest[r]:.0f} ppm'
    print(f"  {layout}, crew {crew}, off {[f'{r}.{e}' for r, e in off]}, ring A lamps {dict(lamps)}: {days} days, " + '; '.join(map(ring_line, rs.RINGS))
        + f"; breakers {st['breaker']}; O2 given {[round(pv['acc'][r]['o2_given']/days, 2) for r in rs.RINGS]} kg/d")


def main(argv):
    if argv:
        write(ROOT, argv[0])
        return
    doc = load()
    base = rs.params()
    crew = {'A': 6, 'B': 6}
    for layout in doc['layout']:
        report_supplies(base, doc, layout, crew)
    bay_m2 = sum(b['area_m2'] for b in doc['layout']['farms']['beds'] if b['ring'] == 'B' and b['lamp'] != 'GARDEN')
    for f in crop_facts(doc, params(base, doc, layout='farms')):
        print(f"  {f['title']}: {1e3*f['fresh_kg_m2_d']:.0f} g/m2 d, {f['food_J_m2_d']/1e3:.0f} kJ/m2 d, lamps {f['lamp_W_m2']:.0f} W/m2 lit, "
              f"{f['lamp_W_m2_mean']:.0f} mean; one person {f['food_m2_per_person']:.0f} m2 for calories, {f['o2_m2_per_person']:.0f} m2 for oxygen; "
              f"twelve {12*f['food_m2_per_person']/bay_m2:.0f} and {12*f['o2_m2_per_person']/bay_m2:.0f} bays of {bay_m2:.0f} m2")
    print('with the cabin air:')
    lab_and_garden = [('A', 'GARDEN'), ('B', 'GARDEN'), ('A', 'LAB'), ('B', 'LAB')]
    report_air(base, doc, 'today', {'A': 6, 'B': 0}, [])
    report_air(base, doc, 'farms', crew, [])
    report_air(base, doc, 'farms', crew, lab_and_garden)
    report_air(base, doc, 'farms', crew, lab_and_garden, [('farm_wheat', 0)])
    report_air(base, doc, 'farms', crew, lab_and_garden, [('farm_wheat', 0), ('farm_potato', 1)])
    report_air(base, doc, 'farms', {'A': 6, 'B': 0}, lab_and_garden, [('farm_wheat', 0), ('farm_potato', 0)])


if __name__ == '__main__':
    main(sys.argv[1:])
