"""#440: the joined ship state. The calm voyage is the game's own flight to the step; a blade that stops costs thrust, time, power and ring
temperature; every ledger closes; the speed of the clock and a saved state change nothing; ship time stops before people come to harm.

ship_state_flown_in_the_game.json was flown by the game's own scripts (tests/fly_reference_voyage.gd) and carries the numbers it was flown
with, so it stays a proof of the twin when the ship's numbers change."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'tools')]
import ring_services as rs
import ship_state
import voyage_flight as vf

FLOWN = json.loads((ROOT/'tests/ship_state_flown_in_the_game.json').read_text())
PARTS = ship_state.joined_parts()
SAMPLES = json.loads(ship_state.OUTPUT.read_text())
CALM, BLADE = SAMPLES['voyages']['calm'], SAMPLES['voyages']['blade']
HOUR_S = 3600.0
SAME_PLACE_M = 1000.0
SAME_SPEED_M_S = 0.01
COLUMN = {name: i for i, name in enumerate(CALM['columns'])}


def ship_at(voyage, state):
    return ship_state.Ship.restored(PARTS, voyage['states'][state])


def rows_between(voyage, from_h, to_h):
    return [row for row in voyage['rows'] if from_h <= row[0] <= to_h]


def mean(rows, column):
    return sum(row[COLUMN[column]] for row in rows)/len(rows)


class TwinOfTheGame(unittest.TestCase):
    def fly(self, name, blade_stops_s):
        flight = vf.VoyageFlight(FLOWN['voyage'], PARTS['catalogue'], vf.HotLoop(FLOWN['heat'], FLOWN['blades']))
        seen = {}
        for place in ('MARS', 'LUNA_YARD'):
            self.assertEqual(flight.go(place), '')
            while flight.phase not in ('PORT', 'LOST'):
                flight.step()
                if flight.prev_t < blade_stops_s <= flight.t:
                    flight.cut_step(blade_stops_s)
                    flight.hot_loop.stop_a_blade()
                seen[flight.t] = [*flight.s, flight.hot_loop.loop_K, flight.engine_limit]
            leaves_s = flight.t + FLOWN['stay_s']
            while place == 'MARS' and flight.t < leaves_s:
                flight.step()
                seen[flight.t] = [*flight.s, flight.hot_loop.loop_K, flight.engine_limit]
        game = FLOWN['flown'][name]
        self.assertEqual([[t, phase] for t, phase in flight.log], [[t, value] for t, what, value in game['phases'] if what == 'phase'])
        self.assertEqual(flight.steps, game['steps'])
        for t_s, phase, *state in game['rows']:
            here = seen[t_s]
            self.assertLess(math.dist(here[:3], state[:3]), SAME_PLACE_M, (name, t_s))
            self.assertLess(math.dist(here[3:6], state[3:6]), SAME_SPEED_M_S, (name, t_s))
            self.assertAlmostEqual(here[6], state[6], delta=1e-3)
            if len(state) > 9:
                self.assertAlmostEqual(here[9], state[9], delta=1e-3, msg=(t_s, phase))
                self.assertAlmostEqual(here[10], state[10], delta=1e-12)

    def test_calm_voyage_is_the_games_flight(self):
        self.fly('calm', math.inf)

    def test_voyage_that_loses_a_blade_is_the_games_flight(self):
        self.fly('blade', FLOWN['blade_stops_s'])


class ReferenceVoyages(unittest.TestCase):
    def test_samples_match_their_sources(self):
        self.assertEqual(SAMPLES['source'], PARTS['source'])
        again = json.loads(json.dumps(ship_state.samples(PARTS)))
        for name, kept in SAMPLES['voyages'].items():
            flown = again['voyages'][name]
            self.assertEqual((flown['phases'], flown['happened'], flown['arrivals_s']), (kept['phases'], kept['happened'], kept['arrivals_s']))
            self.assertEqual(list(flown['states']), list(kept['states']))
            for now, before in zip(flown['rows'], kept['rows'], strict=True):
                self.assertEqual(now[:2], before[:2])
                for a, b in zip(now[2:], before[2:]):
                    self.assertTrue(math.isclose(a, b, rel_tol=1e-4), (name, now[0], a, b))
        for what in ('links', 'open', 'clock', 'people_wait', 'spares', 'plant', 'switch_off'):
            self.assertEqual(again[what], SAMPLES[what])

    def test_joined_flight_is_the_flight_alone(self):
        flight = vf.VoyageFlight(PARTS['voyage'], PARTS['catalogue'], vf.HotLoop(PARTS['cooling']['heat'], 3))
        flight.go('MARS')
        while flight.phase != 'PORT':
            flight.step()
        joined = CALM['states']['arrived_mars']['flight']
        self.assertEqual((flight.t, [list(x) for x in flight.log]), (joined['t'], CALM['phases'][:len(flight.log)]))
        self.assertLess(math.dist(flight.s[:3], joined['s'][:3]), SAME_PLACE_M)
        self.assertAlmostEqual(flight.s[6], joined['s'][6], delta=1e-3)

    def test_ledgers_close_on_both_voyages(self):
        for voyage in (CALM, BLADE):
            for name, (error, scale) in voyage['ledgers'].items():
                self.assertLess(abs(error), 1e-9*scale, name)

    def test_the_loop_gets_the_heat_of_the_propellant_burnt(self):
        for voyage in (CALM, BLADE):
            full_thrust_s = voyage['burnt_kg']/PARTS['voyage']['ship']['mdot_kg_s']
            self.assertAlmostEqual(voyage['heat_J']['given_J']/(full_thrust_s*PARTS['cooling']['heat']['drive_W']), 1.0, delta=1e-9)

    def test_a_lost_blade_costs_thrust_arrival_power_and_ring_warmth(self):
        calm, before, after = ship_at(CALM, 'in_the_burn').glance(), ship_at(BLADE, 'before_blade_stops').glance(), ship_at(BLADE, 'after_blade_stops').glance()
        answered = ship_at(BLADE, 'before_crew_answers').glance()
        allowed = 2*PARTS['cooling']['heat']['limit_W']/3/PARTS['cooling']['heat']['drive_W']
        self.assertEqual(calm['engine']['limit_share'], 1.0)
        self.assertAlmostEqual(answered['engine']['limit_share'], allowed, delta=1e-12)
        self.assertLessEqual(answered['engine']['thrust_N'], allowed*PARTS['voyage']['ship']['thrust_n']*(1 + 1e-12))
        self.assertGreater(BLADE['arrivals_s']['MARS'] - CALM['arrivals_s']['MARS'], 24*HOUR_S)
        self.assertLess(after['power']['available_W'], before['power']['needed_W'])
        self.assertLessEqual(after['power']['needed_W'], after['power']['available_W'])
        hours = ship_state.half_way_s(CALM['arrivals_s'], PARTS['doc'])/HOUR_S
        for ring in ('ring_a_C', 'ring_b_C'):
            self.assertLess(mean(rows_between(BLADE, hours + 2, hours + 23), ring), mean(rows_between(CALM, hours + 2, hours + 23), ring) - 0.5)


class OneClock(unittest.TestCase):
    def test_slow_and_fast_clocks_end_in_the_same_state(self):
        fast, slow = ship_at(BLADE, 'before_blade_stops'), ship_at(BLADE, 'before_blade_stops')
        begins_s = fast.now_s
        for ship, tick_s in ((fast, 1e6/60), (slow, 77.7)):
            ship.operate('blade_stops')
            while ship.now_s < begins_s + 12*HOUR_S:
                ship.advance(min(ship.now_s + tick_s, begins_s + 12*HOUR_S))
        self.assertEqual(fast.record(), slow.record())

    def test_looking_changes_nothing(self):
        ship = ship_at(CALM, 'in_the_burn')
        ship.advance(ship.now_s + 1234.0)
        before = ship.record()
        ship.glance()
        self.assertEqual(ship.record(), before)

    def test_a_saved_state_goes_on_as_if_nothing_had_happened(self):
        ship = ship_at(BLADE, 'after_blade_stops')
        ship.advance(ship.now_s + 4321.0)
        again = ship_state.Ship.restored(PARTS, json.loads(json.dumps(ship.record())))
        for each in (ship, again):
            each.advance(each.now_s + 6*HOUR_S)
        self.assertEqual(ship.record(), again.record())

    def test_a_state_of_another_ship_is_refused(self):
        with self.assertRaises(ValueError):
            ship_state.Ship.restored(PARTS, dict(CALM['states']['at_the_yard'], source='another'))

    def test_hour_strides_keep_the_stocks_of_short_steps(self):
        strides, steps = ship_at(CALM, 'arrived_mars'), ship_at(CALM, 'arrived_mars')
        steps.careful_until_s = math.inf
        for ship in (strides, steps):
            ship.advance(ship.now_s + 3*ship_state.DAY_S)
            self.assertLess(ship.worst_ledger(), 1e-9)
        for ring in rs.RINGS:
            a, b = strides.glance()['rings'][ring], steps.glance()['rings'][ring]
            self.assertAlmostEqual(a['temperature_C'], b['temperature_C'], delta=0.5)
            self.assertAlmostEqual(a['water_kg'], b['water_kg'], delta=0.02*b['water_kg'])


class People(unittest.TestCase):
    def test_ship_time_stops_before_the_air_harms_anyone_and_goes_on_after_repair(self):
        ship = ship_at(CALM, 'arrived_mars')
        failed = [name for name, part in ship.rings['parts'].items() if part['lru'] == 'FAN_ECLSS' and part['at'].startswith('A.')]
        for part in failed:
            self.assertEqual(ship.operate('part_fails', part), '')
        ship.advance(ship.now_s + 10*ship_state.DAY_S)
        self.assertIn(ship.waits_for, ('AIR.A', 'COOLING.A'))
        stopped_s = ship.now_s
        ship.advance(stopped_s + HOUR_S)
        self.assertEqual(ship.now_s, stopped_s)
        self.assertLess(ship.rings_now()[0]['ring']['A']['T'], PARTS['services']['T_max'] + PARTS['doc']['people_wait']['over_warm_limit_K'] + 2.0)
        for slot in {ship.rings['parts'][part]['at'] for part in failed}:
            self.assertEqual(ship.operate('part_replaced', slot), '')
        ship.advance(stopped_s + 12*HOUR_S)
        self.assertEqual(ship.waits_for, '')
        self.assertEqual(ship.now_s, stopped_s + 12*HOUR_S)
        self.assertLess(ship.worst_ledger(), 1e-9)

    def test_the_last_port_can_be_taken_up_again(self):
        ship = ship_at(CALM, 'at_the_yard')
        ship.operate('go', 'MARS')
        ship.advance(2*ship_state.DAY_S)
        self.assertEqual(ship.operate('back_to_port'), '')
        self.assertEqual((ship.now_s, ship.flight.phase, ship.flight.s[6]), (0.0, 'MOORED', PARTS['voyage']['ship']['m0_kg']))

    def test_the_last_blade_cannot_be_stopped(self):
        ship = ship_at(BLADE, 'after_blade_stops')
        self.assertEqual(ship.operate('blade_stops'), '')
        self.assertEqual(ship.operate('blade_stops'), 'LAST_BLADE')


if __name__ == '__main__':
    unittest.main()
