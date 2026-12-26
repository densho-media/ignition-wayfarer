"""Service log: the ring services played event by event. The end depends on the log alone: not on time warp, frame length, reloads, looks
or the moment an entry was written; entries at one moment act in their order; trips are worked out again; inventories close."""
from pathlib import Path
import json
import random
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
import life_support   # noqa: E402
import ring_services as rs   # noqa: E402
import service_log as sl   # noqa: E402
import spec   # noqa: E402

END_S = 8*3600.0


def bits(log):
    return json.dumps([log.state(), log.events])


class ServiceLogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = rs.params(spec.load(ROOT)[0], life_support.load(ROOT))

    def played(self, entries, frame_s=END_S, end_s=END_S):
        log = sl.ServiceLog(self.p)
        for entry in entries:
            log.add(*entry)
        while log.now_s < end_s:
            log.advance_to(min(end_s, log.now_s + (frame_s() if callable(frame_s) else frame_s)))
        return log

    def test_the_end_does_not_depend_on_the_time_warp(self):
        for seed in range(4):
            day = sl.busy_day(seed)
            uneven = random.Random(seed)
            whole = bits(self.played(day))
            for frame_s in (7.3, 60.0, 1666.7, lambda: uneven.uniform(0.01, 900.0)):
                self.assertEqual(bits(self.played(day, frame_s)), whole, (seed, frame_s))

    def test_live_play_equals_replay(self):
        for seed in range(4):
            day = sl.busy_day(seed)
            live = sl.ServiceLog(self.p)
            for entry in day:
                live.advance_to(entry[0])
                live.add(*entry)
                live.next_event_s()
            live.advance_to(END_S)
            self.assertEqual(bits(live), bits(self.played(day)), seed)

    def test_a_reload_at_any_moment_changes_nothing(self):
        for seed in range(4):
            day = sl.busy_day(seed)
            whole = bits(self.played(day))
            g = random.Random(seed)
            log = sl.ServiceLog(self.p)
            for entry in day:
                log.advance_to(g.uniform(log.now_s, entry[0]))
                log = sl.ServiceLog.load(self.p, json.loads(json.dumps(log.save())))
                log.advance_to(entry[0])
                log.add(*entry)
                log = sl.ServiceLog.load(self.p, json.loads(json.dumps(log.save())))
            log.advance_to(END_S)
            self.assertEqual(json.loads(bits(log)), json.loads(whole), seed)

    def test_a_late_entry_gives_the_end_of_the_complete_log(self):
        for seed in range(4):
            day = sl.busy_day(seed)
            late = day[len(day)//3]
            log = self.played([e for e in day if e[0] != late[0]])
            for entry in day:
                if entry[0] == late[0]:
                    log.add(*entry)
            self.assertEqual(json.dumps(log.state()), json.dumps(self.played(day).state()), seed)

    def test_entries_at_one_moment_act_in_their_order(self):
        out_then_in = [(1000.0, 'move', 'A.CO2.FAN', 'STORE.A'), (1000.0, 'move', 'A.CHX.FAN', 'A.CO2.FAN')]
        moved = self.played(out_then_in)
        self.assertEqual(moved.state()['parts']['A.CHX.FAN']['at'], 'A.CO2.FAN')
        refused = self.played(out_then_in[::-1])
        self.assertEqual(refused.state()['parts']['A.CHX.FAN']['at'], 'A.CHX.FAN')
        self.assertEqual(refused.events[0], (1000.0, 'refused', 0))

    def test_an_entry_at_the_moment_of_an_overload_comes_before_the_breaker(self):
        script = [e for e in sl.slow_overload() if e[0] < 5000.0]
        log = self.played(script, end_s=3990.0)
        overload_s = log.next_event_s()
        while overload_s == float('inf'):
            log.advance_to(log.now_s + 60.0)
            overload_s = log.next_event_s()
        log.advance_to(overload_s)
        self.assertEqual(log.events[-1][1:], ('below', 'overload'))
        saved = json.loads(json.dumps(log.save()))
        log.advance_to(overload_s + 60.0)
        self.assertEqual([e[:2] for e in log.events[-2:]], [(overload_s, 'trip')]*2)
        prevented = sl.ServiceLog.load(self.p, saved)
        prevented.add(overload_s, 'switch', 'A', 'LAB', False)
        prevented.advance_to(overload_s + 60.0)
        self.assertFalse([e for e in prevented.events if e[1] == 'trip'])
        log.add(overload_s, 'switch', 'A', 'LAB', False)
        self.assertEqual(json.loads(bits(log)), json.loads(bits(prevented)))

    def test_a_trip_cannot_be_logged(self):
        with self.assertRaises(ValueError):
            sl.ServiceLog(self.p).add(0.0, 'trip', 'A')

    def test_looks_leave_the_clock_and_the_end_alone(self):
        day = sl.busy_day(3)
        log = sl.ServiceLog(self.p)
        for entry in day:
            log.add(*entry)
        for hour in range(1, 9):
            log.advance_to(hour*3600.0)
            past = json.dumps(log.state_at(0.37*log.now_s))
            self.assertEqual(past, json.dumps(self.played(day, end_s=0.37*log.now_s).state()))
            log.state_at(log.now_s + 5000.0)
        self.assertEqual(bits(log), bits(self.played(day)))

    def test_work_in_pieces_reaches_the_same_end_and_reports_the_time_reached(self):
        day = sl.busy_day(5)
        log = sl.ServiceLog(self.p)
        for entry in day:
            log.add(*entry)
        pieces = 1
        while not log.advance_to(END_S, max_steps=3):
            self.assertLess(log.now_s, END_S)
            pieces += 1
        self.assertGreater(pieces, 10)
        self.assertEqual(bits(log), bits(self.played(day)))

    def test_inventories_close(self):
        for seed in range(12):
            for name, error in rs.ledgers(self.played(sl.busy_day(seed)).state(), self.p).items():
                self.assertLess(abs(error), 1e3 if name.endswith('_J') else 1e-9, (seed, name))

    def test_agrees_with_short_steps_of_the_model(self):
        """ring_services.step at 5 s, with every change on a whole step, converges to the log."""
        script = [(1800.0, 'fail', 'A.P1.PUMP'), (3600.0, 'occupants', 9, 3), (7200.0, 'fusion', False), (10800.0, 'fail', 'BC-B'),
                  (18000.0, 'fusion', True)]
        st = rs.start(self.p)
        todo = list(script)
        for _ in range(int(END_S/5.0)):
            while todo and todo[0][0] <= st['t_s']:
                _, operation, *arguments = todo.pop(0)
                sl.OPERATIONS[operation](self.p, st, *arguments)
            rs.step(st, self.p, 5.0)
        end = self.played(script).state()
        for r in rs.RINGS:
            self.assertLess(abs(end['ring'][r]['T'] - st['ring'][r]['T']), 1e-3)
        self.assertLess(abs(end['E'] - st['E']), 1e3)


if __name__ == '__main__':
    unittest.main()
