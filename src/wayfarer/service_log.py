"""Event-ordered time for the ring services (SYS-003). Standard library only.

A log of what people and faults do to the equipment, played on ring_services without changing any of its equations. ring_services.step
settles changes and limits only at whole steps; here every step ends exactly where something happens.

Order. An entry is (ship time in seconds, order number, operation, arguments). Entries at one moment act in the order they were logged,
and all of them before the switchboard answers at that moment. What the equipment does by itself (a breaker trip, a limit crossed, a store
running empty) is worked out again on every play and never logged.

Steps. One classical Runge-Kutta step of at most STEP_S is tried from the last boundary as if no entry were coming, and ends at the first
crossing. An entry inside it cuts it. Live play cannot know the next entry either, so live play, replay, reload and any time warp take the
same steps and end in the same bits.

Marks. Every MARK_EVERY steps the state is kept. A late entry drops the marks after its moment and the rest is played again.

    python3 src/wayfarer/service_log.py <out.json>      # the cases the Godot copy (service_log.gd) must reproduce
"""
import copy
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ring_services as rs   # noqa: E402

CASES_FILE = 'wf_service_log_cases.json'
STEP_S = 300.0
CROSSING_S = 1e-3
MARK_EVERY = 16
MARKS_KEPT = 64
OVERLOAD_MARGIN_W = 1e-6      # the crossing is placed this far past the breaker's own threshold, so that the breaker does open there
Y = rs.Y_RING
STORES = Y*len(rs.RINGS)
LIMITS = ('T_max', 'rh_max', 'co2_max', 'rh_limit', 'T_min', 'co2_target', 'T_above_range', 'T_below_range')
TIMED_LIMITS = 4              # the first four are the model's t_hot, t_rh, t_co2 and t_wet, rows 13 to 16 of a ring
RANGE_K = 8.0
GUARDS = [f'{r}.{limit}' for r in rs.RINGS for limit in LIMITS] + ['overload', 'battery', 'pack.A', 'pack.B']


def _repair(p, st, part):
    st['parts'][part]['ok'] = True


def _restart(p, st):
    if not rs.charge_pulse(st, p):
        return 'the battery holds less than the pulse bank needs'
    rs.set_fusion(st, True)


OPERATIONS = {
    'fail': lambda p, st, part: rs.fail_part(st, part),
    'repair': _repair,
    'move': lambda p, st, part, to: rs.move_part(st, part, to),
    'switch': lambda p, st, ring, machine, on: rs.set_on(st, ring, machine, on),
    'isolate': lambda p, st, ring, machine, isolated: rs.set_isolated(st, ring, machine, isolated),
    'shed': lambda p, st, ring: rs.apply(st, (st['t_s'], 'shed', ring)),
    'economy': lambda p, st, ring, on: rs.set_economy(st, ring, on),
    'occupants': lambda p, st, in_a, in_b: rs.set_occupants(st, {'A': in_a, 'B': in_b}),
    'fusion': lambda p, st, on: rs.set_fusion(st, on),
    'restart': _restart,
    'tie': lambda p, st, closed: rs.set_tie(st, closed),
    'reset': lambda p, st, bus: rs.reset_breaker(st, bus),
    'open': lambda p, st, bus: rs.open_breaker(st, bus),
    'converter': lambda p, st, bus, on: rs.set_converter(st, bus, on),
}


def copy_state(st):
    """The state without the held plan and the model's own diary: the plan is settled again and the log is the diary."""
    return dict(copy.deepcopy({k: v for k, v in st.items() if k not in ('plan', 'log')}), log=[])


def _changed(before, after):
    return any((a > 0.0) != (b > 0.0) for a, b in zip(before, after))


class Attempt:
    """The step tried from the state `st`, up to `end_s`; it leaves `st` alone."""

    def __init__(self, p, st, step_s):
        self.p = p
        self.start_s = st['t_s']
        self.st = dict(st, breaker=dict(st['breaker']), trips=[], log=[])
        self.plan = rs.settle(p, self.st)
        self.y0 = rs.pack_y(st)
        self.k0 = rs.derivs(p, self.st, self.plan, self.y0)
        self._prepare_overload()
        self.guards0 = self._guards(self.y0)
        self._integrate(step_s)
        self.ends_in_crossing = self._stop_at_first_crossing()
        self.end_s = self.start_s + self.h

    def cut(self, at_s):
        """The same step ending at an earlier moment."""
        out = copy.copy(self)
        out._integrate(at_s - self.start_s)
        out.end_s = at_s
        out.ends_in_crossing = False
        return out

    def between(self, t_s, row):
        """A quick look at one row inside the step, on the cubic through both ends."""
        return self._cubic((t_s - self.start_s)/self.h, row)

    def write_to(self, st):
        """The end of the step as the model's state; returns the limits crossed at the end."""
        y = list(self.y1)
        for k in range(len(rs.RINGS)):
            for j in range(TIMED_LIMITS):
                row = k*Y + 13 + j
                y[row] = self.y0[row] + (self.h if self.guards0[k*len(LIMITS) + j] > 0.0 else 0.0)
        guards1 = self._guards(y)
        for j in range(3):
            if y[STORES + j] < 0.0:
                short = -y[STORES + j]
                y[STORES + j] = 0.0
                y[STORES + 3 + (0 if j == 0 else 1 + j)] -= short
                y[STORES + 7] -= short
                y[STORES + 8] += short
        rs.unpack_y(st, y)
        st['breaker'] = dict(self.st['breaker'])
        st['t_s'] = self.end_s
        return [(GUARDS[i], b > 0.0) for i, (a, b) in enumerate(zip(self.guards0, guards1)) if (a > 0.0) != (b > 0.0)]

    def _integrate(self, h):
        p, st, plan, y, k1 = self.p, self.st, self.plan, self.y0, self.k0
        n = range(len(y))
        k2 = rs.derivs(p, st, plan, [y[i] + 0.5*h*k1[i] for i in n])
        k3 = rs.derivs(p, st, plan, [y[i] + 0.5*h*k2[i] for i in n])
        k4 = rs.derivs(p, st, plan, [y[i] + h*k3[i] for i in n])
        self.h = h
        self.y1 = [y[i] + h/6.0*(k1[i] + 2.0*k2[i] + 2.0*k3[i] + k4[i]) for i in n]
        self.k1 = rs.derivs(p, st, plan, self.y1)

    def _cubic(self, u, row):
        y0, y1 = self.y0[row], self.y1[row]
        return y0 + u*u*(3.0 - 2.0*u)*(y1 - y0) + self.h*u*(1.0 - u)*((1.0 - u)*self.k0[row] - u*self.k1[row])

    def _prepare_overload(self):
        """Only the heat pumps' draw moves within a step, so only the group that carries them can overload."""
        p, st = self.p, self.st
        ready = lambda r, i: rs.equipment_ready(p, st, r, rs.eq(p, i))
        self.coil_inputs = [(ready(r, 'CHX'), sum(ready(r, i) for i in ('P1', 'P2')), ready(r, 'HP'), rs.supply(p, st, r)) for r in rs.RINGS]
        steady = rs.demand(p, st, {r: dict(W_hp=0.0) for r in rs.RINGS})
        self.spare_W = None
        for group in self.plan['groups']:
            capacity = sum(self.plan['src'][b]['gen'] + self.plan['src'][b]['conv'] for b in group if st['breaker'][b])
            if rs.eq(p, 'HP')['bus'] in group and capacity > 0.0:
                self.spare_W = capacity + OVERLOAD_MARGIN_W - sum(steady[b] for b in group)

    def _guards(self, y, u=None):
        """What must not change sign inside a step: at the state y, or on the cubic at the share u of the step."""
        at = y.__getitem__ if u is None else lambda row: self._cubic(u, row)
        p = self.p
        out = []
        draw_W = 0.0
        for k in range(len(rs.RINGS)):
            T, m_w, m_c = at(k*Y), at(k*Y + 1), at(k*Y + 2)
            humidity, co2 = rs.rh(p, T, m_w), rs.x_co2(p, T, m_c)
            out += [T - p['T_max'], humidity - p['rh_max'], co2 - p['co2_max'], humidity - p['rh_limit'], T - p['T_min'],
                    co2 - p['co2_target'], T - p['T_max'] - RANGE_K, T - p['T_min'] + RANGE_K]
            if self.spare_W is not None:
                fan, pumps, heat_pump, supply_K = self.coil_inputs[k]
                draw_W += rs.coil(p, T, m_w, fan, pumps, heat_pump, supply_K)['W_hp']
        out.append(1.0 if self.spare_W is None else self.spare_W - draw_W)
        return out + [at(STORES + j) for j in range(3)]

    def _stop_at_first_crossing(self):
        """Finds the crossing on the cubic, then ends the step just past it, where the step itself has crossed."""
        whole_s = self.h
        end_s, past_s = self._first_crossing(), CROSSING_S
        while end_s < whole_s:
            self._integrate(end_s)
            if _changed(self.guards0, self._guards(self.y1)):
                return True
            end_s, past_s = end_s + past_s, 2.0*past_s
        if self.h < whole_s:
            self._integrate(whole_s)
        return _changed(self.guards0, self._guards(self.y1))

    def _first_crossing(self):
        low, before = 0.0, self.guards0
        for quarter in range(1, 5):
            high = 0.25*quarter
            after = self._guards(None, high) if quarter < 4 else self._guards(self.y1)
            if _changed(before, after):
                while (high - low)*self.h > CROSSING_S:
                    middle = 0.5*(low + high)
                    if _changed(before, self._guards(None, middle)):
                        high = middle
                    else:
                        low = middle
                return high*self.h
            low, before = high, after
        return math.inf


class Play:
    """The entries played from a mark: the state at the last boundary, and the step tried from it."""

    def __init__(self, p, step_s, st, applied, events):
        self.p, self.step_s = p, step_s
        self.st, self.applied, self.events = copy_state(st), applied, events
        self.attempt = None
        self.answered = False         # the switchboard's answer at the last boundary is already among the events
        self.steps = 0

    def advance(self, entries, to_s, max_steps=None, on_boundary=None):
        """Up to to_s; False when max_steps ran out first, with the state at the last boundary."""
        while True:
            self._apply_due(entries)
            if self.st['t_s'] >= to_s:
                return True
            if self.attempt is None:
                if max_steps is not None and self.steps >= max_steps:
                    return False
                self.attempt = Attempt(self.p, self.st, self.step_s)
            entry_s = entries[self.applied][0] if self.applied < len(entries) else math.inf
            self._answer()
            if to_s < min(entry_s, self.attempt.end_s):
                return True
            step = self.attempt if self.attempt.end_s <= entry_s else self.attempt.cut(entry_s)
            for name, above in step.write_to(self.st):
                self.events.append((step.end_s, 'above' if above else 'below', name))
            self.attempt = None
            self.answered = False
            self.steps += 1
            if on_boundary:
                on_boundary(step)

    def state(self, now_s):
        st = copy_state(self.st)
        if now_s > st['t_s']:
            self.attempt.cut(now_s).write_to(st)
        return st

    def _answer(self):
        if self.answered:
            return
        self.answered = True
        self.st['trips'] += self.attempt.st['trips']
        self.events += [(t, 'trip', bus) for t, bus, _, _ in self.attempt.st['trips']]

    def _apply_due(self, entries):
        while self.applied < len(entries) and entries[self.applied][0] <= self.st['t_s']:
            t_s, order, operation, *arguments = entries[self.applied]
            refusal = OPERATIONS[operation](self.p, self.st, *arguments)
            self.st['log'].clear()
            if refusal:
                self.events.append((t_s, 'refused', order))
            self.applied += 1
            self.attempt = None


class ServiceLog:
    def __init__(self, p, st=None, step_s=STEP_S):
        self.p, self.step_s = p, step_s
        first = copy_state(st if st is not None else rs.start(p))
        self.entries = []
        self.orders_given = 0
        self.now_s = first['t_s']
        self.marks = [dict(applied=0, events=0, st=first)]
        self._play_from(self.marks[0], [])

    @property
    def events(self):
        """What happened by itself or was refused, up to now: (ship time, 'trip' | 'above' | 'below' | 'refused', what)."""
        return self.play.events

    def add(self, t_s, operation, *arguments):
        """Logs an operation at a ship time, which may lie in the past or ahead; returns its order number."""
        if operation not in OPERATIONS:
            raise ValueError(f'{operation} is not something people or faults do: {", ".join(OPERATIONS)}')
        if t_s < self.marks[0]['st']['t_s']:
            raise ValueError(f'{t_s} s lies before the start of the log')
        order = self.orders_given
        self.orders_given += 1
        at = len(self.entries)
        while at > 0 and self.entries[at - 1][0] > t_s:
            at -= 1
        self.entries.insert(at, (float(t_s), order, operation, *arguments))
        if t_s < self.now_s:
            while self.marks[-1]['st']['t_s'] > t_s:
                self.marks.pop()
            self._play_from(self.marks[-1], self.play.events[:self.marks[-1]['events']])
        self.play.advance(self.entries, self.now_s, on_boundary=self._keep_mark)
        return order

    def advance_to(self, t_s, max_steps=None):
        """Moves the clock. With max_steps it may stop early: False, and now_s is the moment really reached."""
        self.play.steps = 0
        done = self.play.advance(self.entries, max(t_s, self.now_s), max_steps, self._keep_mark)
        self.now_s = max(t_s, self.now_s) if done else self.play.st['t_s']
        return done

    def next_event_s(self):
        """The next moment something happens by itself, as far as the step ahead shows; infinity while it is quiet."""
        if self.play.attempt is None:
            self.play.attempt = Attempt(self.p, self.play.st, self.step_s)
        return self.play.attempt.end_s if self.play.attempt.ends_in_crossing else math.inf

    def state(self):
        """The model's state now, a copy: exactly what an entry at this moment would meet."""
        return self.play.state(self.now_s)

    def state_at(self, t_s):
        """The state at any moment, past or ahead (as the log stands), without moving the clock."""
        mark = next((m for m in reversed(self.marks) if m['st']['t_s'] <= t_s), self.marks[0])
        play = Play(self.p, self.step_s, mark['st'], mark['applied'], [])
        play.advance(self.entries, t_s)
        return play.state(t_s)

    def save(self):
        """Everything a reload needs, in JSON types: the log, the first and the newest mark, and the clock."""
        newest = self.marks[-1]
        return dict(step_s=self.step_s, now_s=self.now_s, orders_given=self.orders_given, entries=[list(e) for e in self.entries],
                    events=[list(e) for e in self.play.events[:newest['events']]],
                    marks=copy.deepcopy(self.marks[:1] + ([newest] if len(self.marks) > 1 else [])))

    @classmethod
    def load(cls, p, saved):
        log = cls(p, saved['marks'][0]['st'], saved['step_s'])
        log.entries = [tuple(e) for e in saved['entries']]
        log.orders_given = saved['orders_given']
        log.marks = copy.deepcopy(saved['marks'])
        log.now_s = saved['now_s']
        log._play_from(log.marks[-1], [tuple(e) for e in saved['events']])
        log.play.advance(log.entries, log.now_s, on_boundary=log._keep_mark)
        return log

    def _play_from(self, mark, events):
        self.play = Play(self.p, self.step_s, mark['st'], mark['applied'], events)
        self.since_mark = 0

    def _keep_mark(self, _step):
        self.since_mark += 1
        if self.since_mark < MARK_EVERY:
            return
        self.since_mark = 0
        self.marks.append(dict(applied=self.play.applied, events=len(self.play.events), st=copy_state(self.play.st)))
        if len(self.marks) > MARKS_KEPT:
            del self.marks[1]


# ---------- the cases the Godot copy reproduces ------------------------------------------------------------------------------------------

def busy_day(seed, hours=8.0):
    """A made-up day of faults, repairs, switches and moves, many of them at one moment."""
    g = random.Random(seed)
    entries = []
    t = 0.0
    while True:
        t += g.uniform(120.0, 2400.0)
        if t > (hours - 0.5)*3600.0:
            return entries
        moment = t if g.random() < 0.7 else float(round(t/STEP_S)*STEP_S)
        for _ in range(g.choice((1, 1, 2, 3))):
            ring, part = g.choice('AB'), g.choice(('A.CHX.FAN', 'A.P1.PUMP', 'A.P2.PUMP', 'B.CHX.FAN', 'BC-A', 'BC-B', 'A.CO2.FAN'))
            in_a = g.randint(0, 12)
            entries.append((moment, *g.choice((
                ('fail', part), ('repair', part), ('repair', part), ('switch', ring, g.choice(('GARDEN', 'GALLEY', 'LAB', 'HP')), g.random() < 0.6),
                ('occupants', in_a, 12 - in_a), ('fusion', g.random() < 0.6), ('tie', g.random() < 0.5), ('reset', ring),
                ('economy', ring, g.random() < 0.5), ('move', 'A.CO2.FAN', g.choice(('STORE.A', 'A.CO2.FAN'))),
                ('move', 'A.CHX.FAN', g.choice(('A.CO2.FAN', 'A.CHX.FAN'))), ('shed', ring), ('restart',)))))


def slow_overload():
    """One converter carries both buses; the cabin warms until the heat pumps' draw opens both breakers; everything is put right later."""
    return [(0.0, 'shed', 'A'), (0.0, 'shed', 'B'), (0.0, 'switch', 'B', 'LIGHT', False), (0.0, 'switch', 'B', 'HP', False), (0.0, 'occupants', 3, 0),
            (600.0, 'fusion', False), (600.0, 'fail', 'BC-B'), (600.0, 'tie', True), (3981.0, 'switch', 'A', 'LAB', True),
            (3981.0, 'switch', 'A', 'GALLEY', True), (3981.0, 'occupants', 12, 0), (14781.0, 'fusion', True), (14781.0, 'repair', 'BC-B'),
            (14781.0, 'reset', 'A'), (14781.0, 'reset', 'B')]


def lines_cut():
    """Line A is cut by hand and the tie joins it to line B; then both are cut, and the breakers of the ring decide how long its pack lasts."""
    return [(0.0, 'open', 'A'), (1800.0, 'tie', True), (5400.0, 'open', 'B'), (5400.0, 'switch', 'A', 'TCC', False), (9000.0, 'reset', 'B'),
            (12600.0, 'reset', 'A'), (12600.0, 'tie', False)]


def cases(p):
    scripts = {'slow_overload': slow_overload(), 'lines_cut': lines_cut(), 'proof': rs.PROOF_EVENTS, **{f'busy_{seed}': busy_day(seed) for seed in range(12)}}
    out = []
    for name, script in scripts.items():
        log = ServiceLog(p)
        for entry in script:
            log.add(*entry)
        states = []
        for hour in range(1, 9):
            log.advance_to(hour*3600.0)
            states.append(rs.snapshot(log.state()))
        out.append(dict(name=name, entries=[list(e) for e in script], states=states, events=[list(e) for e in log.events]))
    return out


def write(path):
    Path(path).write_text(json.dumps(dict(step_s=STEP_S, tolerance=rs.TOLERANCE, crossing_s=CROSSING_S, cases=cases(rs.params()))) + '\n')


if __name__ == '__main__':
    write(sys.argv[1])
