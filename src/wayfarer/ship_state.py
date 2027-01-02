"""One clock and one state for the whole ship on a voyage: flight, hot loop and blades, power, both rings with their provisions, spare parts
and faults. Standard library only; docs/SHIP_STATE.md says how to build on it.

No equation of its own where a model exists: voyage_flight flies and heats the loop, ring_services and ring_provisions run the rings (in whole
hours through ring_strides), power_loads names the loads. This module holds the clock, the links between them (data/ship_state.toml), the
operations and the saved record.

Clock. The flight's mission time is the ship's time. Every part steps on its own grid, and how long a step is depends on the state alone, never
on how fast the clock runs, so a voyage watched hour by hour and one flown at the highest speed end in the same numbers. The flight may stand
one step ahead of the clock; the rings stand at their last whole step and follow once the flight has shown what power they have. An operation
acts at the next whole second: the flight's step is taken back to it, the rings step up to it.

    python3 src/wayfarer/ship_state.py            # flies both reference voyages and writes data/simulations/wf_ship_state_v1.json
    python3 src/wayfarer/ship_state.py --year     # what a year in orbit costs, and whether its ledgers close
"""
import copy
import hashlib
import json
import math
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT/'tools')]
import cabin_air   # noqa: E402
import power_loads   # noqa: E402
import ring_provisions as rp   # noqa: E402
import ring_services as rs   # noqa: E402
import ring_strides   # noqa: E402
import solar_catalogue   # noqa: E402
import spec   # noqa: E402
import voyage_flight as vf   # noqa: E402

DATA = ROOT/'data/ship_state.toml'
STOREROOM = ROOT/'data/detail/spine_storeroom.toml'
VOYAGE = ROOT/'data/simulations/wf_voyage_v1.json'
COOLING = ROOT/'data/simulations/wf_cooling_exercise_v1.json'
OUTPUT = ROOT/'data/simulations/wf_ship_state_v1.json'
SCHEMA = 'WF_SHIP_STATE'
VERSION = 1
DAY_S = 86400.0
HOUR_S = 3600.0
NOMINAL = 1
STORE = 'STORE'
HEAT_TOTALS = ('plant_J', 'lost_J', 'ship_J', 'rings_J')


class Ship:
    """The joined state. `parts` is what joined_parts() gives: every number the models need, shared and never changed."""

    def __init__(self, parts):
        self.parts = parts
        doc = parts['doc']
        self.flight = vf.VoyageFlight(parts['voyage'], parts['catalogue'], vf.HotLoop(parts['cooling']['heat'], len(parts['cooling']['blades'])))
        self.rings = rs.start(parts['services'], {'A': doc['people']['ring_a'], 'B': doc['people']['ring_b']})
        self.provisions = rp.start(parts['provisions'])
        for ring, levels in (('A', doc['farms']['ring_a']), ('B', doc['farms']['ring_b'])):
            rs.set_on(self.rings, ring, 'GARDEN', False)
            for bed, level in levels.items():
                rp.set_lamps(parts['provisions'], self.provisions, ring, bed, level)
        for family in rs.LRU:
            for k in range(parts['spares'][family]):
                self.rings['parts'][f'SPARE.{family}.{k + 1}'] = dict(lru=family, at=STORE, ok=True)
        self.now_s = 0.0
        self.membranes_left = parts['spares']['MEMBRANES']
        self.closed_by_crew = {r: [] for r in rs.RINGS}
        self.lamps_rest = {r: False for r in rs.RINGS}
        self.careful_until_s = 0.0
        self.load_state = self.load_state_ahead = self._load_state_of(self.flight.phase)
        self.load_states_coming = []
        self.switched_off = []
        self.coolers_rested_s = 0.0
        self.energy = dict.fromkeys(HEAT_TOTALS, 0.0)
        self.faults = []
        self.waits_for = ''
        self.last_port = None
        self.log = []

    # ------------------------------------------------------------------------------------------------------------------------- record

    KEPT = ('now_s', 'membranes_left', 'closed_by_crew', 'lamps_rest', 'careful_until_s', 'load_state', 'load_state_ahead', 'load_states_coming',
            'switched_off', 'coolers_rested_s', 'energy', 'faults', 'waits_for', 'last_port', 'log')

    def record(self):
        """The whole state as plain values; Ship.restored() goes on from it to the bit."""
        rings = {k: v for k, v in self.rings.items() if k not in ('plan', 'log')}
        kept = {k: getattr(self, k) for k in self.KEPT}
        return json.loads(json.dumps(dict(schema=SCHEMA, version=VERSION, source=self.parts['source'], **kept, flight=self.flight.record(),
                                          rings=rings, provisions=self.provisions)))

    @classmethod
    def restored(cls, parts, record):
        if (record['schema'], record['version'], record['source']) != (SCHEMA, VERSION, parts['source']):
            raise ValueError('this state was saved by another version of the ship')
        ship = cls(parts)
        ship._put_back(record)
        return ship

    def _put_back(self, record):
        record = copy.deepcopy(record)
        for k in self.KEPT:
            setattr(self, k, record[k])
        self.flight.put_back(record['flight'])
        self.rings = dict(record['rings'], log=[])
        self.provisions = record['provisions']

    # -------------------------------------------------------------------------------------------------------------------------- clock

    def advance(self, to_s):
        """Moves the clock. It stops early where people would come to harm (waits_for says why) and where a flight ends."""
        while self.flight.t < to_s and not self.waits_for:
            before = self.flight.phase
            self.flight.step()
            if self.flight.t == self.flight.prev_t:
                break
            self._announce_load_state(self.flight.prev_t)
            self._rings_follow()
            if self.flight.phase == 'PORT' != before and not self.waits_for:
                self.now_s = self.flight.prev_t
                return
        if not self.waits_for:
            self.now_s = max(self.now_s, min(to_s, self.flight.t))

    def _rings_follow(self):
        while not self.waits_for:
            self._apply_load_states()
            ends_s = self._ring_step_ends_s()
            if ends_s > self.flight.t:
                return
            self._step_rings(ends_s)
            self.waits_for = self._who_would_come_to_harm()
            if self.waits_for:
                self.now_s = self.rings['t_s']
                self.log.append([self.now_s, 'waits', self.waits_for])

    def _ring_step_ends_s(self):
        clock = self.parts['doc']['clock']
        at_s = self.rings['t_s']
        ends_s = vf.grid_after(at_s, clock['careful_step_s' if self._must_be_careful() else 'quiet_stride_s'])
        return min(ends_s, self.load_states_coming[0][0]) if self.load_states_coming else ends_s

    def _must_be_careful(self):
        p, st, clock = self.parts['services'], self.rings, self.parts['doc']['clock']
        if st['t_s'] < self.careful_until_s or not all(st['breaker'].values()) or not st['fusion']:
            return True
        return any(st['ring'][r]['T'] > p['T_max'] - clock['careful_within_K']
                   or rs.x_co2(p, st['ring'][r]['T'], st['ring'][r]['m_c']) > clock['careful_co2_share']*self.parts['headache_co2'] for r in rs.RINGS)

    def _step_rings(self, ends_s):
        p, q, st, pv, clock = self.parts['services'], self.parts['provisions'], self.rings, self.provisions, self.parts['doc']['clock']
        self._close_machines()
        self._before_step = self._watched()
        generated_J = st['acc']['E_gen']
        seconds = ends_s - st['t_s']
        quiet = seconds > clock['careful_step_s'] and ring_strides.stride(p, st, q, pv, seconds)
        if not quiet:
            if seconds > clock['careful_step_s']:
                self.careful_until_s = ends_s
                seconds = vf.grid_after(st['t_s'], clock['careful_step_s']) - st['t_s']
            rp.step(p, st, q, pv, seconds)
        st['log'] = []
        st.pop('plan', None)
        self._count_energy(seconds, st['acc']['E_gen'] - generated_J)

    def _close_machines(self):
        """A machine stands still when the crew closed it, when its load is switched off, or when a cabin too warm for people rests its lamps."""
        p, st = self.parts['services'], self.rings
        unpowered = [pattern for step in self._steps_off() for pattern in step.get('ring_machines', [])]
        for r in rs.RINGS:
            rests_above_K = p['T_max'] - (self.parts['doc']['farms']['lamps_back_below_K'] if self.lamps_rest[r] else 0.0)
            self.lamps_rest[r] = st['ring'][r]['T'] > rests_above_K
            for machine in st['ring'][r]['isolated']:
                off = any(machine.startswith(pattern[:-1]) if pattern.endswith('*') else machine == pattern for pattern in unpowered)
                st['ring'][r]['isolated'][machine] = (off or machine in self.closed_by_crew[r]
                                                      or self.lamps_rest[r] and machine in self.parts['provisions']['lamp_W'])

    def rings_now(self):
        """(services, provisions) at the ship's time: what an operation at this moment would meet."""
        look = copy.copy(self)
        look.rings, look.provisions = copy.deepcopy(self.rings), copy.deepcopy(self.provisions)
        look.energy, look.lamps_rest = dict(self.energy), dict(self.lamps_rest)
        if look.rings['t_s'] < self.now_s:
            look._step_rings_up_to(self.now_s)
        return look.rings, look.provisions

    def _step_rings_up_to(self, at_s):
        while self.rings['t_s'] < at_s:
            self._apply_load_states()
            self._step_rings(min(at_s, self._ring_step_ends_s()))

    # ------------------------------------------------------------------------------------------------------------------------- people

    def _watched(self):
        return [[self.rings['ring'][r]['T'], self.rings['ring'][r]['m_c'], self.provisions['ring'][r]['potable']] for r in rs.RINGS]

    def _who_would_come_to_harm(self):
        p, q, limits = self.parts['services'], self.parts['provisions'], self.parts['doc']['people_wait']
        people = self.rings['occ']
        for r, before, now in zip(rs.RINGS, self._before_step, self._watched()):
            if not people[r]:
                continue
            (T, co2_kg, potable_kg), (T_before, co2_before_kg, potable_before_kg) = now, before
            if co2_kg > co2_before_kg and rs.x_co2(p, T, co2_kg) >= self.parts['headache_co2']:
                return f'AIR.{r}'
            if T > T_before and T >= p['T_max'] + limits['over_warm_limit_K']:
                return f'COOLING.{r}'
            if potable_kg < potable_before_kg and potable_kg < limits['water_left_days']*DAY_S*people[r]*q['drink_nominal']:
                return f'WATER.{r}'
        food_kg_d = sum(people.values())*q['food_kg_d']
        return 'FOOD' if food_kg_d and self.provisions['food_store'] < limits['food_left_days']*food_kg_d else ''

    # -------------------------------------------------------------------------------------------------------------------------- power

    def _load_state_of(self, phase):
        plant = self.parts['doc']['plant']
        return plant['load_state'].get(phase, plant['load_state_otherwise'])

    def _announce_load_state(self, at_s):
        state = self._load_state_of(self.flight.phase)
        if state != self.load_state_ahead:
            self.load_state_ahead = state
            self.load_states_coming.append([at_s, state])

    def _apply_load_states(self):
        while self.load_states_coming and self.load_states_coming[0][0] <= self.rings['t_s']:
            self.load_state = self.load_states_coming.pop(0)[1]
            self._switch_off_what_does_not_fit()

    def _steps_off(self):
        return [step for step in self.parts['doc']['switch_off'] if step['id'] in self.switched_off]

    def _loads_on(self):
        steps = self._steps_off()
        return [x for x in self.parts['loads'][self.load_state]
                if not any(x['priority'] in step.get('priorities', ()) or x['id'] in step.get('loads', ()) for step in steps)]

    def power_needed_W(self):
        return sum(x['W'] for x in self._loads_on())*(1.0 + self.parts['loss_share'])

    def power_available_W(self):
        """What the running units give, or less when the strips on the blades that are fed cannot carry their waste heat."""
        plant, loop = self.parts['doc']['plant'], self.flight.hot_loop
        burning = self.load_state == self._load_state_of('BURN')
        carried_W = (plant['strip_W'] - (plant['strip_leak_in_burn_W'] if burning else 0.0))*loop.blades_fed/loop.blade_count
        return min(plant['units_running']*plant['unit_W'], carried_W/plant['unit_reject_W']*plant['unit_W'])

    def _switch_off_what_does_not_fit(self):
        for step in self.parts['doc']['switch_off']:
            if self.power_needed_W() <= self.power_available_W():
                return
            if step['id'] not in self.switched_off:
                self.switched_off.append(step['id'])
                self.log.append([self.rings['t_s'], 'switched_off', step['id']])
                self._be_careful()

    def _count_energy(self, seconds, rings_J):
        ship_J = seconds*sum(x['W'] for x in self._loads_on() if not x['in_rings'])
        lost_J = (ship_J + rings_J)*self.parts['loss_share']
        for name, joules in (('ship_J', ship_J), ('rings_J', rings_J), ('lost_J', lost_J), ('plant_J', ship_J + rings_J + lost_J)):
            self.energy[name] += joules
        self.coolers_rested_s = self.coolers_rested_s + seconds if 'COOLERS' in self.switched_off else 0.0

    # --------------------------------------------------------------------------------------------------------------------- operations

    def _be_careful(self):
        self.careful_until_s = self.rings['t_s'] + self.parts['doc']['clock']['careful_after_change_s']

    def operate(self, name, *arguments):
        """Does something aboard at the next whole second; returns why it cannot be done, or ''."""
        if name == 'back_to_port':
            return self._back_to_port()
        self._come_to_the_next_second()
        refused = {'go': self._go, 'berth': self._berth, 'blade_stops': self._blade_stops, 'blades_start': self._blades_start,
                   'loads_off': self._loads_off, 'loads_back': self._loads_back, 'part_fails': self._part_fails, 'part_replaced': self._part_replaced,
                   'membranes_replaced': self._membranes_replaced, 'machine_closed': self._machine_closed, 'rings': self._ring_event}[name](*arguments)
        self.log.append([self.now_s, name, *arguments] + ([f'refused: {refused}'] if refused else []))
        self.waits_for = ''
        self._be_careful()
        return refused

    def _come_to_the_next_second(self):
        at_s = math.ceil(self.now_s/vf.COMMAND_GRID_S)*vf.COMMAND_GRID_S
        if at_s <= self.flight.prev_t:
            at_s = self.flight.t
        self.flight.cut_step(at_s)
        self._step_rings_up_to(at_s)
        self.now_s = float(at_s)

    def _go(self, place):
        port = self.record() if self.flight.phase in vf.STANDING else None
        refused = self.flight.go(place)
        if not refused and port:
            self.last_port = dict(port, last_port=None)
        return refused

    def _berth(self):
        refused = self.flight.berth()
        if not refused:
            self._announce_load_state(self.now_s)
            self._rings_follow()
            self.now_s = self.rings['t_s'] if self.waits_for else self.flight.t
        return refused

    def _back_to_port(self):
        if self.last_port is None:
            return 'NO_PORT'
        port = self.last_port
        self._put_back(port)
        self.last_port = port
        return ''

    def _blade_stops(self):
        if self.flight.hot_loop.blades_fed <= 1:
            return 'LAST_BLADE'
        self.flight.hot_loop.stop_a_blade()
        self._add_fault('BLADE_PUMPS', f'BLADE.{self.flight.hot_loop.blades_fed + 1}')
        self._apply_load_states()
        self._switch_off_what_does_not_fit()
        return ''

    def _blades_start(self):
        loop = self.flight.hot_loop
        if loop.frozen:
            return 'FROZEN'
        loop.start_all_blades()
        self.flight.engine_limit = 1.0
        self._end_faults(lambda fault: fault['kind'] == 'BLADE_PUMPS')
        return ''

    def _loads_off(self, step):
        if step not in self.switched_off:
            self.switched_off.append(step)
        return ''

    def _loads_back(self, step):
        before = list(self.switched_off)
        self.switched_off = [x for x in before if x != step]
        if self.power_needed_W() > self.power_available_W():
            self.switched_off = before
            return 'POWER'
        return ''

    def _add_fault(self, kind, what):
        self.faults.append(dict(kind=kind, what=what, since_s=self.now_s, ended_s=None))

    def _end_faults(self, ends):
        for fault in self.faults:
            if fault['ended_s'] is None and ends(fault):
                fault['ended_s'] = self.now_s

    def _part_fails(self, part):
        rs.fail_part(self.rings, part)
        self._add_fault('PART', part)
        return ''

    def _part_replaced(self, slot):
        parts, family = self.rings['parts'], rs.SLOTS_ALL()[slot]
        spare = next((name for name, x in parts.items() if x['at'] == STORE and x['ok'] and x['lru'] == family), None)
        if spare is None:
            return 'NO_SPARE'
        for name, x in parts.items():
            if x['at'] == slot:
                rs.move_part(self.rings, name, STORE)
                self._end_faults(lambda fault, removed=name: fault['what'] == removed)
        return rs.move_part(self.rings, spare, slot)

    def _membranes_replaced(self, ring):
        if not self.membranes_left:
            return 'NO_SPARE'
        self.membranes_left -= 1
        rp.swap_membranes(self.parts['provisions'], self.provisions, ring)
        return ''

    def _machine_closed(self, ring, machine, closed):
        self.closed_by_crew[ring] = [m for m in self.closed_by_crew[ring] if m != machine] + ([machine] if closed else [])
        return ''

    def _ring_event(self, *event):
        """Any other event of ring_provisions.apply, without its time: ('lamps', 'A', 'farm_leaf', 1), ('services', 'tie', True) ..."""
        rp.apply(self.parts['provisions'], self.provisions, [self.now_s, *event], self.rings)
        return ''

    # ------------------------------------------------------------------------------------------------------------------------ readouts

    def ledgers(self):
        """{name: [what is missing, the scale it is measured against]}: nothing may be lost or made in any part, nor between them."""
        flight, loop = self.flight, self.flight.hot_loop
        out = dict(propellant_kg=[flight.unaccounted_kg(), flight.ship['m0_kg']], hot_loop_J=[loop.unaccounted_J(), max(loop.given_J, loop.stored_J())],
                   power_J=[self.energy['plant_J'] - sum(self.energy[k] for k in ('lost_J', 'ship_J', 'rings_J')), max(self.energy['plant_J'], 1.0)],
                   power_to_rings_J=[self.energy['rings_J'] - self.rings['acc']['E_gen'], max(self.rings['acc']['E_gen'], 1.0)])
        acc = self.rings['acc']
        scale = dict(water_kg=lambda r: acc[f'{r}.w_gen'], co2_kg=lambda r: acc[f'{r}.c_gen'], heat_J=lambda r: acc[f'{r}.q_elec'],
                     coolant_J=lambda r: acc[f'{r}.rejected'])
        for name, error in rs.ledgers(self.rings, self.parts['services']).items():
            ring, _, quantity = name.partition('.')
            out[f'air.{name}'] = [error, max(scale[quantity](ring), 1.0) if quantity in scale else max(acc['E_served'], 1.0)]
        for name, error in rp.ledgers(self.parts['provisions'], self.provisions).items():
            out[f'stocks.{name}'] = [error, self.parts['provisions']['potable_start']]
        return out

    def worst_ledger(self):
        return max(abs(error)/scale for error, scale in self.ledgers().values())

    def glance(self):
        """What a panel can show of the whole ship now. None is a value nobody knows."""
        p, flight, loop = self.parts['services'], self.flight, self.flight.hot_loop
        services, provisions = self.rings_now()
        people = services['occ']
        rings = {}
        for r in rs.RINGS:
            air, stocks = services['ring'][r], provisions['ring'][r]
            rings[r] = dict(people=people[r], temperature_C=air['T'] - 273.15, humidity=rs.rh(p, air['T'], air['m_w']),
                            co2=rs.x_co2(p, air['T'], air['m_c']), water_kg=stocks['potable'],
                            water_days=stocks['potable']/(people[r]*self.parts['provisions']['drink_nominal']*DAY_S) if people[r] else None)
        return dict(
            now_s=self.now_s, phase=flight.phase, target=flight.target, port=flight.port, waits_for=self.waits_for,
            engine=dict(thrust_N=flight.ship['thrust_n']*flight.engine_share(), limit_share=flight.engine_limit,
                        mass_kg=flight.s[6], propellant_kg=flight.s[6] - flight.ship['dry_kg'], arrives_s=flight.arrives_s()),
            hot_loop=dict(temperature_K=loop.loop_K, blades_fed=loop.blades_fed, blades=loop.blade_count, highest_K=loop.heat['highest_K'],
                          shut_blade_K=loop.shut_K if loop.blades_fed < loop.blade_count else None, frozen=loop.frozen),
            power=dict(needed_W=self.power_needed_W(), available_W=self.power_available_W(), rating_W=None, switched_off=list(self.switched_off),
                       coolers_rested_h=self.coolers_rested_s/HOUR_S),
            rings=rings, food_days=provisions['food_store']/(sum(people.values())*self.parts['provisions']['food_kg_d']) if sum(people.values()) else None,
            spares={**{family: sum(x['at'] == STORE and x['ok'] and x['lru'] == family for x in services['parts'].values()) for family in rs.LRU},
                    'MEMBRANES': self.membranes_left, 'LITHIUM_PUMPS': None},
            faults=[fault for fault in self.faults if fault['ended_s'] is None])


# ---------- the parts ------------------------------------------------------------------------------------------------------------------------

def electric_loads(s, doc):
    """What the plant carries in each state of power_loads, in W; loads on the engine's own bus are left out, unsettled ones are planned."""
    plant = doc['plant']
    items = power_loads.items(s)
    out = {}
    for state in {*plant['load_state'].values(), plant['load_state_otherwise']}:
        ledger = power_loads.ledger(s, state, I=items)
        running = [(x['id'], x['W'][NOMINAL], x['priority']) for x in ledger['loads'] if x['bus'] != plant['engine_bus'] and x['role'] == 'CONT']
        planned = [(x['id'], x['planning_W'][NOMINAL], items[x['id']]['priority']) for x in ledger['open'] if x['id'] in plant['open_loads']]
        out[state] = [dict(id=i, W=W, priority=priority, in_rings=i in plant['in_rings']) for i, W, priority in running + planned]
    return out


def _told_apart(value):
    """The same numbers on every computer: mathematics libraries differ in the last digits."""
    if isinstance(value, dict):
        return {str(k): _told_apart(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_told_apart(v) for v in value]
    return f'{value:.9g}' if isinstance(value, float) else value


def spares_aboard(doc):
    stored = {x['id']: len(x['places']) for x in tomllib.loads(STOREROOM.read_text())['params']['spares']}
    return {part: stored[spare] for part, spare in doc['spares'].items()}


def joined_parts(s=None):
    s = s or spec.load()[0]
    doc = tomllib.loads(DATA.read_text())
    ring_doc = rp.load()
    layout = doc['farms']['layout']
    services = rp.services_params(rs.params(s), ring_doc, layout)
    services['ship_W'] = dict.fromkeys(rs.BUSES, 0.0)
    band = next(b for b in cabin_air.BANDS if b['id'] == doc['people_wait']['co2_band'])
    parts = dict(doc=doc, voyage=json.loads(VOYAGE.read_text()), cooling=json.loads(COOLING.read_text()), services=services,
                 provisions=rp.params(rs.params(s), ring_doc, layout=layout), loads=electric_loads(s, doc), spares=spares_aboard(doc),
                 loss_share=s['power']['loads']['pmad_loss_fraction'][NOMINAL], headache_co2=band['kpa']*1000.0/services['P_Pa'])
    parts['source'] = hashlib.sha256(json.dumps(_told_apart(parts), sort_keys=True).encode()).hexdigest()[:16]
    parts['catalogue'] = solar_catalogue.Catalogue(json.loads(solar_catalogue.CATALOGUE.read_text()))
    return parts


# ---------- the reference voyages ---------------------------------------------------------------------------------------------------------------

class Voyage:
    """A ship flown by a plan, with the record of its states and of what happened."""

    def __init__(self, parts, operations=()):
        self.ship = Ship(parts)
        self.plan = parts['doc']['voyage']
        self.operations = [list(x) for x in operations]
        self.states = {}
        self.rows = []
        self.arrivals = {}

    def keep(self, name):
        self.states[name] = self.ship.record()

    def _look(self):
        seen = self.ship.glance()
        ring_a, ring_b = seen['rings']['A'], seen['rings']['B']
        self.rows.append([round(seen['now_s']/HOUR_S, 3), seen['phase'], *(float(f'{x:.6g}') for x in (
            seen['engine']['thrust_N'], seen['engine']['mass_kg']/1e3, seen['hot_loop']['temperature_K'], seen['power']['needed_W'], seen['power']['available_W'],
            ring_a['temperature_C'], ring_b['temperature_C'], ring_a['co2'], ring_b['co2'], ring_a['humidity'], ring_b['humidity'],
            ring_a['water_kg'] + ring_b['water_kg'], seen['food_days']))])

    ROWS = ('hours', 'phase', 'thrust_N', 'mass_t', 'loop_K', 'power_needed_W', 'power_available_W', 'ring_a_C', 'ring_b_C', 'ring_a_co2', 'ring_b_co2',
            'ring_a_humidity', 'ring_b_humidity', 'water_kg', 'food_days')

    def pass_time(self, to_s=math.inf, until_port=False):
        ship, every_s = self.ship, self.plan['sample_every_s']
        while ship.now_s < to_s:
            operation_s = self.operations[0][0] if self.operations else math.inf
            look_s = vf.grid_after(ship.now_s, every_s)
            ship.advance(min(to_s, operation_s, look_s))
            if ship.waits_for or ship.flight.phase == 'LOST':
                raise RuntimeError(f'{ship.now_s} s: {ship.waits_for or "the ship is lost"}')
            if ship.now_s == look_s:
                self._look()
            if ship.now_s == operation_s:
                self._operate(*self.operations.pop(0)[1:])
            if until_port and ship.flight.phase == 'PORT':
                return

    def _operate(self, state_name, *steps):
        if not steps:
            self.keep(state_name)
            return
        if state_name:
            self.keep(f'before_{state_name}')
        for step in steps:
            refused = self.ship.operate(*step)
            if refused:
                raise RuntimeError(f'{step}: {refused}')
        self._look()
        if state_name:
            self.keep(f'after_{state_name}')

    def fly(self, place):
        self._look()
        self._operate('', ['go', place])
        self.pass_time(until_port=True)
        self.arrivals[place] = self.ship.now_s
        self._look()
        self.keep(f'arrived_{place.lower()}')

    def there_and_back(self):
        self.keep('at_the_yard')
        self.fly(self.plan['destination'])
        self.pass_time(self.ship.now_s + self.plan['stay_s'])
        self.fly(self.plan['home'])
        self._operate('', ['berth'])
        self.keep('back_at_the_yard')
        return self

    def told(self):
        ship = self.ship
        return dict(arrivals_s=self.arrivals, ends_s=ship.now_s, burnt_kg=ship.flight.burnt_kg, refilled_kg=ship.flight.refilled_kg,
                    heat_J={k: getattr(ship.flight.hot_loop, k) for k in ('given_J', 'radiated_J', 'held_J')}, energy=ship.energy,
                    worst_ledger_share=ship.worst_ledger(), ledgers=ship.ledgers(), phases=[list(x) for x in ship.flight.log],
                    happened=ship.log, columns=self.ROWS, rows=self.rows, states=self.states)


def half_way_s(arrivals_s, doc):
    return math.ceil(arrivals_s[doc['voyage']['destination']]*doc['voyage']['blade']['stops_at_share_of_calm_flight'])


def voyages(parts):
    calm = Voyage(parts, [[DAY_S, 'in_the_burn']]).there_and_back()
    stops_s = half_way_s(calm.arrivals, parts['doc'])
    answers_s = stops_s + parts['doc']['voyage']['blade']['crew_answers_after_s']
    blade = Voyage(parts, [[stops_s, 'blade_stops', ['blade_stops']],
                           [answers_s, 'crew_answers', ['loads_off', 'DUST_FIELD'], ['loads_back', 'COOLERS'], ['loads_back', 'COMFORT']]]).there_and_back()
    return calm, blade


def samples(parts):
    calm, blade = voyages(parts)
    doc = parts['doc']
    return dict(schema=SCHEMA + '_SAMPLES', version=VERSION, source=parts['source'], notice=doc['ship_state']['notice'], links=doc['link'],
                open=doc['open'], clock=doc['clock'], people_wait=doc['people_wait'], spares=parts['spares'], plant=doc['plant'],
                switch_off=doc['switch_off'], loads=parts['loads'], voyages=dict(calm=calm.told(), blade=blade.told()))


def report_year(parts):
    voyage = Voyage(parts)
    voyage.fly(voyage.plan['destination'])
    ship = voyage.ship
    for ring in rs.RINGS:
        ship.operate('rings', 'makeup', ring, True)
    flight_steps, began, begins_s = ship.flight.steps, time.perf_counter(), ship.now_s
    while ship.now_s < begins_s + 365*DAY_S and not ship.waits_for:
        ship.advance(min(ship.now_s + 30*DAY_S, begins_s + 365*DAY_S))
        for ring in rs.RINGS if ship.membranes_left >= 2 else ():
            ship.operate('membranes_replaced', ring)
    passed = time.perf_counter() - began
    print(f'{(ship.now_s - begins_s)/DAY_S:.0f} days in orbit in {passed:.1f} s: {ship.flight.steps - flight_steps} steps of the flight; '
          f'waits for {ship.waits_for or "nothing"}; worst ledger {ship.worst_ledger():.1e} of its scale')


def main(arguments):
    parts = joined_parts()
    if '--year' in arguments:
        report_year(parts)
        return
    made = samples(parts)
    OUTPUT.write_text(json.dumps(made, separators=(',', ':')) + '\n')
    for name, told in made['voyages'].items():
        days = {place: round(at_s/DAY_S, 2) for place, at_s in told['arrivals_s'].items()}
        print(f"{name}: arrives {days}, burns {told['burnt_kg']/1e3:,.1f} t, worst ledger {told['worst_ledger_share']:.1e} of its scale")
        for entry in told['happened']:
            print('   ', f'{entry[0]/HOUR_S:7.1f} h', *entry[1:])
    print(f'wrote {OUTPUT.relative_to(ROOT)}, {OUTPUT.stat().st_size/1e3:.0f} kB')


if __name__ == '__main__':
    main(sys.argv[1:])
