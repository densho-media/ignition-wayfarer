"""SYS-005 refuge life: twelve people in the sealed storm refuge, the ship dark, and what runs out first. Standard library only.

One well-mixed room behind a shut door. Nothing comes in and nothing goes out, heat included: the water of the radiation shield around the
room takes up what people, machines and cartridges give off, so the cold of that wall is a store like the oxygen. Rates and laws shared with the rings come
from cabin_air, ring_services and life_support; the room from hull_geometry and pressure_volumes; the rest and its sources from data/refuge_life.toml.

State: room temperature, water vapour, oxygen and carbon dioxide in the air, the wall's temperature in layers, and what is left of the oxygen in
bottles, the cartridges, the energy in two modules, the drinking water and the food. Nitrogen is fixed.
    C dT/dt     = sensible heat of people + machines + cartridges - A h (T - wall surface)
    dm_w/dt     = sweat and breath + 0.41 kg per kg of CO2 taken up - what the wall condenses
    dm_O2/dt    = valve - breathed                 dm_CO2/dt = breathed out - k m / V while the fan runs and a cartridge is fresh
    wall        = one-dimensional conduction through the water, stirred or still; condensed vapour leaves its heat on the surface; damp beyond saturation turns to fog
At a warm skin people give off all their heat as vapour: sensible and latent heat trade places, their sum stays.

Steps. Which machines run and what the stores can still give are settled at the step's start; then one classical Runge-Kutta step. A store never gives
more than it holds. Godot (godot/scripts/systems/refuge_life.gd) repeats `step` and must reproduce `proof` within TOLERANCE.
People keep breathing in the model after a limit is passed; `outlook` says where the stay has ended.

    python3 src/wayfarer/refuge_life.py            # the stores for 72 h, what runs out first, six people, a day more, one failure at a time
    python3 src/wayfarer/refuge_life.py <out.json> # the runtime package
"""
import copy
import json
import math
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cabin_air   # noqa: E402
import life_support   # noqa: E402
import ring_services as rs   # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = 'data/refuge_life.toml'
FILE = 'wf_refuge_life.json'
SCHEMA = 'WF_REFUGE_LIFE'
TOLERANCE = {'rel': 1e-9, 'abs': 1e-9}
DAY_S = 86400.0
HOUR_S = 3600.0
STEP_S = 60.0
M_O2 = 0.031998
M_N2 = 0.028014
M_LIOH = 0.02395
M_H2O = 0.018015
WATER_KG_M3 = 1000.0
WATER_W_MK = 0.60
LEWIS_TO_TWO_THIRDS = 0.90
PSYCHROMETER_PER_K = 6.62e-4
FOG_SETTLES_S = 600.0
LOOK_AHEAD_S = 120.0
STORES = ('oxygen', 'co2_room', 'water', 'food')
GASES = ('T', 'm_w', 'm_o2', 'm_c')
COUNTED = ('heat_people', 'heat_machines', 'heat_cartridges', 'heat_out', 'vapour_people', 'vapour_cartridges', 'condensed', 'breathed_o2', 'valve_o2',
           'breathed_co2', 'taken_co2')
SUPPLIES = ('FAN', 'OXYGEN', 'MODULE_1', 'MODULE_2', 'PUMP')
LIMITS = ('co2', 'oxygen', 'feels_like', 'wet_bulb')


def load(root=ROOT):
    return tomllib.loads((Path(root)/DATA).read_text())


def co2_per_lioh():
    return rs.M_CO2/(2.0*M_LIOH)


def room(s):
    """The free air and the water wall that faces it: the outer wall and both ends. The side towards the spine has no water."""
    import hull_geometry
    import pressure_volumes
    shell = hull_geometry.refuge(s)
    length = shell['cavity_x1']-shell['cavity_x0']
    wall_m2 = 2*math.pi*shell['pressure']*length+2*math.pi*(shell['pressure']**2-shell['inner']**2)
    return {'air_m3': pressure_volumes.rooms(s)['Refuge_Storm_Shelter']['net_m3'], 'wall_m2': wall_m2, 'wall_kg': shell['shield_volume_m3']*WATER_KG_M3}


def value_of(doc, choices):
    """Reads `table.name` from the data, or from `choices` where a study tries another value."""
    def read(path):
        if path in choices:
            return float(choices[path])
        node = doc
        for key in path.split('.'):
            node = node[key]
        return float(node['value'])
    return read


def params(s=None, doc=None, choices=None, sized_for=None):
    """Everything `step` needs. The stores are sized for `sized_for` = (people, hours), by default the twelve and the 72 hours of the stay."""
    if s is None:
        import spec
        s = spec.load()[0]
    doc = doc or load()
    get = value_of(doc, choices or {})
    rates = life_support.rates(life_support.load())
    air = s['habitat']['atmosphere']
    cabin = cabin_air.params(s, with_bays=False)
    place = room(s)
    people, hours = sized_for or (get('stay.people'), get('stay.hours'))
    person_days = people*hours/24.0
    modules = int(get('store.modules'))
    depth = place['wall_kg']/WATER_KG_M3/place['wall_m2']
    return {
        'people': int(get('stay.people')), 'hours': get('stay.hours'), 'effort': get('people.effort'), 'V_m3': place['air_m3'],
        'P_Pa': air['cabin_pressure_kpa']*1000.0, 'oxygen_Pa': air['cabin_pressure_kpa']*1000.0*air['o2_fraction'],
        'o2_kg_s': rates['O2']/DAY_S, 'co2_kg_s': rates['CO2_REMOVED']/DAY_S, 'water_kg_s': rates['POTABLE_REFUGE']/DAY_S, 'food_kg_s': rates['FOOD']/DAY_S,
        'sensible_W': rs.BVAD['sensible_W'], 'vapour_kg_s': rs.BVAD['vapour_kg_s'], 'cabin_K': rs.PROTOTYPE['T0_K']['value'], 'skin_K': get('people.skin_K'),
        'valve_kg_s': get('oxygen.valve_kg_h')/HOUR_S, 'settles_s': get('oxygen.settles_s'),
        'cleaned_m3_s': cabin['k_m3_s'], 'cartridge_J_kg': get('cartridge.heat_J_kg'), 'cartridge_vapour': M_H2O/rs.M_CO2,
        'co2_per_lioh': co2_per_lioh()*get('cartridge.used_share'),
        'wall_m2': place['wall_m2'], 'wall_depth_m': depth, 'layers': int(get('wall.layers')), 'wall_start_K': get('wall.start_K'),
        'radiant_W_m2K': get('wall.room_to_wall_radiant_W_m2K'), 'blown_W_m2K': get('wall.room_to_wall_blown_W_m2K'),
        'still_air_share': get('wall.still_air_share'), 'stirred': get('wall.stirred'), 'outside_W_m2K': get('wall.outside_W_m2K'), 'outside_K': get('wall.outside_K'),
        'room_start_K': get('room.start_K'), 'start_humidity': get('room.start_humidity'), 'co2_start_share': cabin['co2_target'],
        'furnishings_J_K': get('room.furnishings_J_K'), 'warm_to_K': get('room.warm_to_K'),
        'loads_W': {q['id']: float(q['W']) for q in doc['load']},
        'limits': {'co2_kPa': get('limits.co2_kPa'), 'co2_mean_kPa': get('limits.co2_mean_kPa'), 'oxygen_kPa': get('limits.oxygen_kPa'),
                   'feels_like_K': get('limits.feels_like_K'), 'wet_bulb_K': get('limits.wet_bulb_K')},
        'stores': {'oxygen': person_days*rates['O2'], 'co2_room': person_days*rates['CO2_REMOVED'], 'water': person_days*rates['POTABLE_REFUGE'],
                   'food': person_days*rates['FOOD'],
                   'energy': [get('store.capacity_kWh')*3.6e6/modules*get('store.depth_of_discharge')]*modules}}


# ---------- the air and the wall ---------------------------------------------------------------------------------------------------------

def gas_kg(p, T, pressure_Pa, molar_kg):
    return pressure_Pa*p['V_m3']/(rs.R*T)*molar_kg


def partial_kPa(p, T, kg, molar_kg):
    return kg/molar_kg*rs.R*T/p['V_m3']/1000.0


def air_J_K(p):
    return gas_kg(p, p['room_start_K'], p['P_Pa'], rs.M_AIR)*rs.CP_AIR


def film_W_m2K(p, fan):
    blown = p['blown_W_m2K']*(1.0 if fan else p['still_air_share'])
    return p['radiant_W_m2K']+blown, blown


def layer_J_K(p, i):
    inner = p['wall_m2']*p['wall_depth_m']/p['layers']*WATER_KG_M3*rs.CP_W
    return inner*(0.5 if i in (0, p['layers']) else 1.0)


def person(p, T):
    """Sensible heat (W) and vapour (kg/s) of one person: what the warm room no longer takes as heat leaves as vapour."""
    share = min(max((p['skin_K']-T)/(p['skin_K']-p['cabin_K']), 0.0), 2.0)
    sensible = p['sensible_W']*share
    vapour = p['vapour_kg_s']+(p['sensible_W']-sensible)/rs.H_FG
    return p['effort']*sensible, p['effort']*max(vapour, 0.0)


# ---------- state and operations ----------------------------------------------------------------------------------------------------------

def start(p, people=None, filled=1.0):
    """The door has just shut. filled: the share of every store that is there."""
    T = p['room_start_K']
    vapour_Pa = p['start_humidity']*rs.p_sat(T)
    st = {'t_s': 0.0, 'people': p['people'] if people is None else people, 'T': T, 'm_w': vapour_Pa*p['V_m3']/(rs.R_V*T),
          'm_o2': gas_kg(p, T, p['oxygen_Pa'], M_O2), 'm_c': gas_kg(p, T, p['co2_start_share']*p['P_Pa'], rs.M_CO2),
          'n2_kg': gas_kg(p, T, p['P_Pa']-p['oxygen_Pa'], M_N2), 'wall': [p['wall_start_K']]*(p['layers']+1),
          'left': {k: p['stores'][k]*filled for k in STORES}, 'energy': [e*filled for e in p['stores']['energy']],
          'on': {k: True for k in p['loads_W']}, 'failed': {k: False for k in SUPPLIES}, 'short': {'water': 0.0, 'food': 0.0},
          'used_J': 0.0, 'co2_kPa_s': 0.0, 'counted': {k: 0.0 for k in COUNTED}}
    st['began'] = {**{k: st[k] for k in GASES}, 'left': dict(st['left']), 'energy': sum(st['energy'])}
    return st


def switch(st, load_id, on):
    st['on'][load_id] = bool(on)


def set_failed(st, supply, failed):
    """A failed module keeps its energy and gives none."""
    st['failed'][supply] = bool(failed)


def set_people(st, people):
    st['people'] = people


def usable_J(st):
    return sum(e for i, e in enumerate(st['energy']) if not st['failed'][f'MODULE_{i+1}'])


def running(p, st):
    """The machines that run now. With less left than a step needs the room goes dark."""
    wanted = [k for k in p['loads_W'] if st['on'][k] and not st['failed'].get(k, False) and (k != 'HEATER' or st['T'] < p['warm_to_K'])]
    return wanted if sum(p['loads_W'][k] for k in wanted)*STEP_S <= usable_J(st) else []


# ---------- the step ------------------------------------------------------------------------------------------------------------------------

def flows(p, st, dt):
    runs = running(p, st)
    n = st['people']
    breathed_o2 = min(n*p['effort']*p['o2_kg_s'], st['m_o2']/dt)
    wanted_o2 = gas_kg(p, st['T'], p['oxygen_Pa'], M_O2)
    valve = 0.0 if st['failed']['OXYGEN'] else min(max(breathed_o2+(wanted_o2-st['m_o2'])/p['settles_s'], 0.0), p['valve_kg_s'], st['left']['oxygen']/dt)
    per_s = p['cleaned_m3_s']/p['V_m3'] if 'FAN' in runs else 0.0
    last_of_cartridges = per_s*st['m_c']*dt >= st['left']['co2_room']
    return {'runs': runs, 'machines_W': sum(p['loads_W'][k] for k in runs), 'breathed_o2': breathed_o2, 'valve_o2': valve, 'breathed_co2': n*p['effort']*p['co2_kg_s'],
            'cleaning_per_s': 0.0 if last_of_cartridges else per_s, 'cleaning_kg_s': st['left']['co2_room']/dt if last_of_cartridges else 0.0,
            'film': film_W_m2K(p, 'FAN' in runs), 'water_W_mK': WATER_W_MK*(p['stirred'] if 'PUMP' in runs else 1.0)}


def derivs(p, st, f, y):
    T, m_w, _m_o2, m_c = y[:4]
    wall = y[4:5+p['layers']]
    film, blown = f['film']
    sensible, vapour = (st['people']*q for q in person(p, T))
    taken = f['cleaning_kg_s']+f['cleaning_per_s']*m_c
    to_wall = p['wall_m2']*film*(T-wall[0])
    wets_m_s = blown/(rs.rho_air(p, T)*rs.CP_AIR*LEWIS_TO_TWO_THIRDS)
    on_the_wall = p['wall_m2']*wets_m_s*max(m_w/p['V_m3']-rs.rho_sat(wall[0]), 0.0)
    fog = max(m_w-rs.rho_sat(T)*p['V_m3'], 0.0)/FOG_SETTLES_S
    condensed = on_the_wall+fog
    conductance = f['water_W_mK']*p['wall_m2']*p['layers']/p['wall_depth_m']
    inward = [conductance*(wall[i]-wall[i+1]) for i in range(p['layers'])]
    out = p['outside_W_m2K']*p['wall_m2']*(wall[-1]-p['outside_K'])
    gains = [to_wall+rs.H_FG*on_the_wall]+inward+[out]
    cartridge_W = p['cartridge_J_kg']*taken
    return [(sensible+f['machines_W']+cartridge_W+rs.H_FG*fog-to_wall)/(air_J_K(p)+p['furnishings_J_K']), vapour+p['cartridge_vapour']*taken-condensed,
            f['valve_o2']-f['breathed_o2'], f['breathed_co2']-taken,
            *((gains[i]-gains[i+1])/layer_J_K(p, i) for i in range(p['layers']+1)),
            sensible, f['machines_W'], cartridge_W, out, vapour, p['cartridge_vapour']*taken, condensed, f['breathed_o2'], f['valve_o2'], f['breathed_co2'], taken]


def spend(st, energy_J):
    for i, held in enumerate(st['energy']):
        if not st['failed'][f'MODULE_{i+1}']:
            given = min(held, energy_J)
            st['energy'][i] = held-given
            energy_J -= given


def step(st, p, dt=STEP_S):
    f = flows(p, st, dt)
    y = [st[k] for k in GASES]+st['wall']+[st['counted'][k] for k in COUNTED]
    k1 = derivs(p, st, f, y)
    k2 = derivs(p, st, f, [a+0.5*dt*b for a, b in zip(y, k1)])
    k3 = derivs(p, st, f, [a+0.5*dt*b for a, b in zip(y, k2)])
    k4 = derivs(p, st, f, [a+dt*b for a, b in zip(y, k3)])
    y = [a+dt/6.0*(b+2.0*c+2.0*d+e) for a, b, c, d, e in zip(y, k1, k2, k3, k4)]
    taken_before = st['counted']['taken_co2']
    st.update(zip(GASES, y))
    st['wall'] = y[4:5+p['layers']]
    st['counted'] = dict(zip(COUNTED, y[5+p['layers']:]))
    st['left']['oxygen'] = max(st['left']['oxygen']-f['valve_o2']*dt, 0.0)
    st['left']['co2_room'] = max(st['left']['co2_room']-(st['counted']['taken_co2']-taken_before), 0.0)
    for store, rate in (('water', p['water_kg_s']), ('food', p['food_kg_s'])):
        need = st['people']*rate*dt
        given = min(need, st['left'][store])
        st['left'][store] -= given
        st['short'][store] += need-given
    spend(st, f['machines_W']*dt)
    st['used_J'] += f['machines_W']*dt
    st['co2_kPa_s'] += partial_kPa(p, st['T'], st['m_c'], rs.M_CO2)*dt
    st['t_s'] += dt
    return st


# ---------- what the room is like ---------------------------------------------------------------------------------------------------------

def feels_like_K(T, humidity):
    """Apparent temperature: the heat index of the US National Weather Service (wpc.ncep.noaa.gov/html/heatindex_equation.shtml)."""
    F = (T-273.15)*1.8+32.0
    H = min(humidity, 1.0)*100.0
    mild = 0.5*(F+61.0+(F-68.0)*1.2+H*0.094)
    index = 0.5*(mild+F)
    if index >= 80.0:
        index = (-42.379+2.04901523*F+10.14333127*H-0.22475541*F*H-6.83783e-3*F*F-5.481717e-2*H*H+1.22874e-3*F*F*H+8.5282e-4*F*H*H-1.99e-6*F*F*H*H)
        if H > 85.0 and F <= 87.0:
            index += (H-85.0)/10.0*(87.0-F)/5.0
    return (index-32.0)/1.8+273.15


def wet_bulb_K(T, vapour_Pa, pressure_Pa):
    low, high = T-60.0, T
    for _ in range(40):
        middle = 0.5*(low+high)
        if rs.p_sat(middle)-PSYCHROMETER_PER_K*pressure_Pa*(T-middle) > vapour_Pa:
            high = middle
        else:
            low = middle
    return 0.5*(low+high)


def readout(p, st):
    T = st['T']
    vapour_Pa = partial_kPa(p, T, st['m_w'], rs.R/rs.R_V)*1000.0
    humidity = vapour_Pa/rs.p_sat(T)
    oxygen = partial_kPa(p, T, st['m_o2'], M_O2)
    co2 = partial_kPa(p, T, st['m_c'], rs.M_CO2)
    pressure = oxygen+co2+vapour_Pa/1000.0+partial_kPa(p, T, st['n2_kg'], M_N2)
    return {'T_K': T, 'humidity': humidity, 'oxygen_kPa': oxygen, 'co2_kPa': co2, 'pressure_kPa': pressure, 'feels_like_K': feels_like_K(T, humidity),
            'wet_bulb_K': wet_bulb_K(T, vapour_Pa, pressure*1000.0), 'wall_K': st['wall'][0], 'runs': running(p, st), 'energy_J': usable_J(st)}


def passed(p, seen):
    """The limits the room has passed."""
    over = {'co2': seen['co2_kPa'] > p['limits']['co2_kPa'], 'oxygen': seen['oxygen_kPa'] < p['limits']['oxygen_kPa'],
            'feels_like': seen['feels_like_K'] > p['limits']['feels_like_K'], 'wet_bulb': seen['wet_bulb_K'] > p['limits']['wet_bulb_K']}
    return [k for k in LIMITS if over[k]]


def ledgers(p, st):
    """What the books are off by; rounding only."""
    c, was = st['counted'], st['began']
    wall_J = sum(layer_J_K(p, i)*(T-p['wall_start_K']) for i, T in enumerate(st['wall']))
    return {'heat_J': (air_J_K(p)+p['furnishings_J_K'])*(st['T']-was['T'])+wall_J+c['heat_out']-c['heat_people']-c['heat_machines']-c['heat_cartridges']-rs.H_FG*c['condensed'],
            'vapour_kg': st['m_w']-was['m_w']+c['condensed']-c['vapour_people']-c['vapour_cartridges'],
            'oxygen_kg': st['m_o2']-was['m_o2']+c['breathed_o2']-c['valve_o2'], 'bottles_kg': was['left']['oxygen']-st['left']['oxygen']-c['valve_o2'],
            'co2_kg': st['m_c']-was['m_c']+c['taken_co2']-c['breathed_co2'], 'cartridges_kg': was['left']['co2_room']-st['left']['co2_room']-c['taken_co2'],
            'energy_J': was['energy']-sum(st['energy'])-st['used_J']}


# ---------- how long ------------------------------------------------------------------------------------------------------------------------

def outlook(p, st, events=(), until_h=120.0, dt=STEP_S):
    """From this state on: the hour of every limit passed and every store emptied, and the one that ends the stay. events: [hour, what, which, value]."""
    st = copy.deepcopy(st)
    due = sorted((list(e) for e in events), key=lambda e: e[0])
    limits, stores, at_end = {}, {}, None
    while st['t_s'] < until_h*HOUR_S-1e-6:
        while due and due[0][0]*HOUR_S <= st['t_s']+1e-6:
            apply(st, due.pop(0))
        step(st, p, dt)
        hour = st['t_s']/HOUR_S
        seen = readout(p, st)
        for k in passed(p, seen):
            limits.setdefault(k, hour)
        for k in STORES:
            if st['left'][k] <= 0.0:
                stores.setdefault(k, hour)
        if not seen['runs'] and any(st['on'].values()):
            stores.setdefault('energy', hour)
        if at_end is None and hour >= p['hours']-1e-6:
            at_end = dict(seen, co2_mean_kPa=st['co2_kPa_s']/st['t_s'])
    first = min(limits, key=limits.get) if limits else None
    return {'ends_by': first, 'lasts_h': limits.get(first), 'limits_h': limits, 'stores_h': stores, 'at_end': at_end, 'state': st}


def apply(st, event):
    _hour, what, which, value = event
    if what == 'switch':
        switch(st, which, value)
    elif what == 'failed':
        set_failed(st, which, value)
    elif what == 'people':
        set_people(st, value)


CASES = [
    {'id': 'TWELVE', 'title': 'Twelve people, everything works', 'people': 12, 'events': []},
    {'id': 'SIX', 'title': 'Six people with the stores of twelve', 'people': 6, 'events': []},
    {'id': 'SIX_SPARING', 'title': 'Six people, heater and lights off', 'people': 6, 'events': [[0, 'switch', 'HEATER', False], [0, 'switch', 'LIGHT', False]]},
    {'id': 'FAN', 'title': 'The fan fails after a day', 'people': 12, 'events': [[24, 'failed', 'FAN', True]]},
    {'id': 'OXYGEN', 'title': 'The oxygen valve sticks shut after a day', 'people': 12, 'events': [[24, 'failed', 'OXYGEN', True]]},
    {'id': 'MODULE', 'title': 'One of the two stores of power fails', 'people': 12, 'events': [[0, 'failed', 'MODULE_1', True]]},
    {'id': 'MODULE_SPARING', 'title': 'One store of power fails and only fan, air watch and wall pump run', 'people': 12,
     'events': [[0, 'failed', 'MODULE_1', True], [0, 'switch', 'HEATER', False], [0, 'switch', 'LIGHT', False], [0, 'switch', 'RADIO', False]]},
    {'id': 'POWER', 'title': 'All power fails after a day', 'people': 12, 'events': [[24, 'failed', 'MODULE_1', True], [24, 'failed', 'MODULE_2', True]]},
    {'id': 'PUMP', 'title': 'The wall pump fails at once', 'people': 12, 'events': [[0, 'failed', 'PUMP', True]]},
]
RANGES = ['people.effort', 'wall.start_K', 'wall.room_to_wall_radiant_W_m2K', 'wall.room_to_wall_blown_W_m2K', 'wall.outside_W_m2K']


def summary(result):
    return {k: result[k] for k in ('ends_by', 'lasts_h', 'limits_h', 'stores_h', 'at_end')}


def case_result(p, case):
    return summary(outlook(p, start(p, case['people']), case['events']))


def range_results(s, doc):
    """How long twelve people last when a value of the design, or of the people, lies at the edge of its range."""
    out = []
    for path in RANGES:
        table, key = path.split('.')
        for edge in ('low', 'high'):
            value = doc[table][key][edge]
            if value != doc[table][key]['value']:
                p = params(s, doc, {path: value})
                out.append({'value': path, 'at': value, 'unit': doc[table][key]['unit'], **summary(outlook(p, start(p), dt=LOOK_AHEAD_S))})
    return out


def warmest_wall_K(s, doc, hours, choices=None):
    """The warmest water the wall may start with if the room is to stay below every limit of heat for `hours`, to a tenth of a degree."""
    base = params(s, doc, choices, sized_for=(12, hours+24.0))

    def holds(wall_K):
        p = {**base, 'wall_start_K': wall_K}
        limits = outlook(p, start(p), until_h=hours, dt=LOOK_AHEAD_S)['limits_h']
        return 'feels_like' not in limits and 'wet_bulb' not in limits
    low, high = 274.15, 308.15
    if not holds(low):
        return None
    while high-low > 0.1:
        middle = 0.5*(low+high)
        low, high = (middle, high) if holds(middle) else (low, middle)
    return low


def stores_for(p, people, hours):
    """The stores as they are carried: kg, and the lithium hydroxide that takes up the carbon dioxide."""
    days = people*hours/24.0*DAY_S
    co2 = days*p['co2_kg_s']
    return {'people': people, 'hours': hours, 'oxygen_kg': days*p['o2_kg_s'], 'co2_kg': co2, 'lithium_hydroxide_kg': co2/p['co2_per_lioh'],
            'water_kg': days*p['water_kg_s'], 'food_kg': days*p['food_kg_s']}


# ---------- the proof -----------------------------------------------------------------------------------------------------------------------

PROOF = {'people': 12, 'filled': 0.16, 'end_h': 20.0, 'every_h': 1.0, 'step_s': STEP_S, 'events': [
    [1.0, 'switch', 'HEATER', False], [2.0, 'failed', 'FAN', True], [3.0, 'failed', 'FAN', False], [4.0, 'failed', 'PUMP', True], [5.0, 'people', '', 7],
    [6.0, 'failed', 'OXYGEN', True], [7.0, 'failed', 'OXYGEN', False], [8.0, 'people', '', 12], [9.0, 'failed', 'MODULE_1', True],
    [10.0, 'failed', 'PUMP', False], [11.0, 'switch', 'HEATER', True]]}


def numbers(p, st):
    """Every number of the state and of its readout, in one row."""
    seen = readout(p, st)
    return ([st[k] for k in GASES]+st['wall']+[st['left'][k] for k in STORES]+st['energy']+[st['short']['water'], st['short']['food'], st['used_J'], st['co2_kPa_s']]
            + [st['counted'][k] for k in COUNTED]+[seen[k] for k in ('humidity', 'oxygen_kPa', 'co2_kPa', 'pressure_kPa', 'feels_like_K', 'wet_bulb_K')])


def proof_rows(p):
    st = start(p, PROOF['people'], PROOF['filled'])
    due = [list(e) for e in PROOF['events']]
    rows = [numbers(p, st)]
    per_row = round(PROOF['every_h']*HOUR_S/PROOF['step_s'])
    for i in range(round(PROOF['end_h']/PROOF['every_h'])*per_row):
        while due and due[0][0]*HOUR_S <= st['t_s']+1e-6:
            apply(st, due.pop(0))
        step(st, p, PROOF['step_s'])
        if (i+1) % per_row == 0:
            rows.append(numbers(p, st))
    return rows


def contract(root=ROOT):
    import spec
    s = spec.load(Path(root))[0]
    doc = load(root)
    p = params(s, doc)
    return {'schema': SCHEMA, 'version': doc['refuge_life']['version'], 'status': doc['refuge_life']['status'], 'notice': doc['refuge_life']['notice'],
            'params': p, 'constants': {'R': rs.R, 'R_V': rs.R_V, 'M_CO2': rs.M_CO2, 'M_O2': M_O2, 'M_N2': M_N2, 'M_AIR': rs.M_AIR, 'H_FG': rs.H_FG, 'CP_AIR': rs.CP_AIR,
                                       'CP_W': rs.CP_W, 'WATER_KG_M3': WATER_KG_M3, 'WATER_W_MK': WATER_W_MK, 'LEWIS_TO_TWO_THIRDS': LEWIS_TO_TWO_THIRDS,
                                       'PSYCHROMETER_PER_K': PSYCHROMETER_PER_K, 'FOG_SETTLES_S': FOG_SETTLES_S},
            'loads': doc['load'], 'stops': doc['stop'], 'open': doc['open'], 'stores': stores_for(p, p['people'], p['hours']),
            'tolerance': TOLERANCE, 'proof': {**PROOF, 'rows': proof_rows(p)}, 'cases': [{**c, 'result': case_result(p, c)} for c in CASES]}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


def told(result):
    over = ', '.join(f'{k} {h:.1f} h' for k, h in sorted(result['limits_h'].items(), key=lambda q: q[1]))
    gone = ', '.join(f'{k} {h:.1f} h' for k, h in sorted(result['stores_h'].items(), key=lambda q: q[1]))
    ends = f"{result['lasts_h']:.1f} h, by {result['ends_by']}" if result['ends_by'] else 'over 120 h'
    return f'{ends} | limits: {over or "none"} | empty: {gone or "none"}'


def main(argv):
    if argv:
        write(ROOT, argv[0])
        return
    import spec
    s = spec.load()[0]
    doc = load()
    p = params(s, doc)
    print(f"Room {p['V_m3']:.1f} m3; water wall {p['wall_m2']:.1f} m2, {p['wall_m2']*p['wall_depth_m']:.1f} t; cartridges {p['co2_per_lioh']:.2f} kg CO2 per kg")
    for people, hours in ((12, 72), (12, 96), (6, 72)):
        print('stores', {k: round(v, 1) for k, v in stores_for(p, people, hours).items()})
    for case in CASES:
        print(f"{case['title']}: {told(case_result(p, case))}")
    longer = params(s, doc, sized_for=(12, 96))
    print('Twelve people, stores for 96 h:', told(outlook(longer, start(longer), until_h=130)))
    for row in range_results(s, doc):
        print(f"{row['value']} = {row['at']} {row['unit']}: {told(row)}")
    timid = {'wall.room_to_wall_radiant_W_m2K': 2.0, 'wall.room_to_wall_blown_W_m2K': 2.0, 'wall.stirred': 1.0}
    for hours in (72, 96):
        for name, choices in (('as set', {}), ('poor contact and still water', timid)):
            print(f'warmest wall at the start for {hours} h, {name}: {warmest_wall_K(s, doc, hours, choices)-273.15:.1f} C')


if __name__ == '__main__':
    main(sys.argv[1:])
