"""EVA-OPS-001 physical invariants of the runtime package (data/simulations/wf_eva_ops.json, src/wayfarer/eva_ops.py): the masses and
tanks the Godot runtime integrates reproduce the canonical EVA delta-v budget, every flight configuration flies on the canonical
nozzle set, the allocation tables never ask a valve for more than it has, and resupply is finite."""
import itertools
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import eva_ops
import ring_crossing

PKG = json.loads((ROOT/'data/simulations/wf_eva_ops.json').read_text())


class Package(unittest.TestCase):
    def test_delta_v_matches_the_canonical_budget(self):
        for k, (got, canon) in eva_ops.parity(PKG).items():
            self.assertAlmostEqual(got, canon, delta=0.005*canon + 0.01, msg=k)

    def test_configurations_use_the_canonical_nozzles(self):
        a = PKG['allocation']
        self.assertEqual(len(a['suit_reserve']['nozzles']), 16)
        self.assertEqual(len(a['drone_free']['nozzles']), 26)
        self.assertEqual(len(a['drone_near_suit']['nozzles']), 22)
        self.assertEqual(set(a['docked']['nozzles']), set(a['drone_near_suit']['nozzles']))
        self.assertEqual(a['suit_reserve']['thrust_n'], 8.0)
        self.assertEqual(a['drone_free']['thrust_n'], 4.0)

    def test_the_airlock_rail_stays_inside_its_openings_and_joins_the_outside_rail(self):
        way = PKG['passage']; rows = [[float(v) for v in row.split()] for row in way['rail']]
        for _, radius_m, forward_m, _ in itertools.takewhile(lambda row: row[1] < way['shell_r_m'][1], rows):
            self.assertLess(forward_m, way['clear_radius_m'] if radius_m < way['outer_bulkhead_r_m'] else way['outer_opening_radius_m'])
        for (u0, r0, f0, _), (u1, r1, f1, _) in zip(rows, rows[1:]):
            self.assertAlmostEqual(u1 - u0, ((r1 - r0)**2 + (f1 - f0)**2)**0.5, delta=0.002)
        self.assertAlmostEqual(rows[-1][0], way['joins_u'], places=3)
        self.assertAlmostEqual(way['x'] + rows[-1][2], way['joins_u'], places=3)

    def test_allocation_is_physical(self):
        for key, t in PKG['allocation'].items():
            for ax, v in t['axes'].items():
                duty = v['duty_per_unit']
                self.assertTrue(all(d >= 0.0 for d in duty), (key, ax))
                if v['ok']:
                    # the largest pure value keeps every valve at or under full duty, and costs at least |F| / thrust of valve time
                    self.assertLessEqual(max(duty)*v['max'], 1.0 + 1e-4, (key, ax))     # 5-digit rounding
                    if ax[1] == 'F':
                        self.assertGreaterEqual(sum(duty)*t['thrust_n'], 1.0 - 1e-6, (key, ax))
                    self.assertLess(v['residual'], 1e-3, (key, ax))
            self.assertTrue(all(t['axes'][ax]['ok'] for ax in t['axes']), key)

    def test_resupply_is_finite(self):
        c = PKG['cartridge']; st = PKG['station']
        self.assertGreater(c['usable_kg'], 0.0)
        self.assertLess(c['usable_kg'], c['n2_kg'])
        self.assertLess(c['n2_kg'], PKG['drone']['vessels']['n2_kg'])
        self.assertIsInstance(st['cartridges'], int)
        self.assertEqual(st['drone_refill_kg'], 0)
        # the cartridge regulator wins over the suit reserve at the check valves, so the reserve is spent last
        self.assertGreater(c['regulator_pa'], PKG['suit']['reserve']['feed_pa'])

    def test_burn_presets_cannot_be_flown_off_on_cold_gas(self):
        g0 = PKG['standard_gravity_m_s2']
        pair = PKG['budget']['docked_kg']
        for k, m in PKG['modes'].items():
            if m['accel_g'] > 0.0:
                self.assertEqual(m['kind'], 'TRAINING_SIMULATION', k)
                self.assertGreater(pair*m['accel_g']*g0, 10*PKG['allocation']['docked']['axes']['+Fz']['max'], k)


class MagneticWalkway(unittest.TestCase):
    """LOCO-002 interfaces of the PROTOTYPE magnetic-boot walkway: it lies on the hull collar, a walker on it stays clear of the airlock
    fitting, the Brow truss and every keep-out, the gait always keeps a boot down, and the start is on the plate within tether reach."""
    M = PKG['mag_boots']
    R = PKG['ship']['route']

    def test_walkway_on_the_collar_clear_of_the_fitting_and_truss(self):
        import math
        m, r = self.M, self.R
        xs = [x for x, _ in r['collider']['samples']]
        self.assertTrue(min(xs) <= m['walkway_x_m'][0] < m['walkway_x_m'][1] <= max(xs))
        f = r['collider']['fitting']
        phi_rail = math.atan2(r['rail_up'][2], r['rail_up'][1])
        arc = min(abs(p - phi_rail) for p in m['walkway_phi_rad']) * m['surface_r_m']
        body = 0.32                                          # the suit capsule radius in the runtime (eva_ops.gd)
        self.assertGreater(arc - body, f['radius_m'])        # a walker at the walkway's near edge clears the hatch fitting
        truss = min(min(a[0], b[0]) for a, b in PKG['ship']['shield']['truss_segments'])
        self.assertLess(m['walkway_x_m'][1] + body, truss)   # the walkway ends before the Brow truss

    def test_walkway_outside_every_keep_out(self):
        import math
        m = self.M
        for x in m['walkway_x_m']:
            for phi in m['walkway_phi_rad']:
                p = (x, m['surface_r_m'] * math.cos(phi), m['surface_r_m'] * math.sin(phi))
                for h in PKG['hazards']:
                    if h['kind'] == 'annulus':
                        self.assertFalse(h['x0'] <= p[0] <= h['x1'], h['id'])
                    elif h['kind'] == 'sphere':
                        self.assertGreater(math.dist(p, h['centre']), h['r'] + 2.0, h['id'])
                    elif h['kind'] == 'cylinder_x':
                        self.assertLess(p[0], h['x0'], h['id'])

    def test_gait_keeps_one_boot_down_and_limits_are_bounded(self):
        m = self.M
        self.assertGreater(m['gait']['stance_fraction'], 0.5)
        self.assertLess(m['capture_gap_m'], m['release_gap_m'])
        self.assertGreater(m['attach_force_n'], 0.0)
        self.assertGreater(m['sole_friction'], 0.0)
        # the suit's own thrusters cannot pull one attached boot off the plate (no thruster "lift-off" through the magnets)
        self.assertLess(PKG['allocation']['suit_reserve']['thrust_n'] * 4, m['attach_force_n'])
        self.assertEqual(m['flight'], 'HOLD')

    def test_start_on_the_plate_within_tether_reach(self):
        import math
        m = self.M
        self.assertTrue(m['walkway_x_m'][0] < m['start_x_m'] < m['walkway_x_m'][1])
        self.assertTrue(m['walkway_phi_rad'][0] < m['start_phi_rad'] < m['walkway_phi_rad'][1])
        a = next(a for a in self.R['anchors'] if a['id'] == m['tether_anchor'])
        p = (m['start_x_m'], m['surface_r_m'] * math.cos(m['start_phi_rad']), m['surface_r_m'] * math.sin(m['start_phi_rad']))
        self.assertLess(math.dist(p, a['p']), PKG['rules']['tether_length_m'])


class Backpack(unittest.TestCase):
    """The MMU-class backpack against NASA's published figures: gas, thrusters, delta-v and acceleration."""
    B = PKG['backpack']

    def test_delta_v_and_thrust_match_the_flown_mmu(self):
        b = self.B
        self.assertEqual(len(b['nozzle_layout']), 24)
        self.assertEqual(b['allocation']['thrust_n'], 7.5)
        self.assertAlmostEqual(b['gas']['n2_kg'], 11.8, places=6)
        shuttle_pair_kg = 340.0                                           # astronaut and shuttle suit about 190 kg, MMU 148 kg
        flown = eva_ops.dv(shuttle_pair_kg, b['gas']['usable_kg'], PKG['gas']['ve_m_s'])
        self.assertAlmostEqual(flown, 20.1, delta=1.0)                    # NTRS 19910009290: 66 ft/s on one flight
        acceleration = b['allocation']['axes']['+Fz']['max']/b['worn_kg']
        self.assertAlmostEqual(acceleration, 0.09, delta=0.03)            # 0.3 ft/s2
        self.assertTrue(all(a['ok'] for a in b['allocation']['axes'].values()))

    def test_the_whole_tour_fits_in_the_gas(self):
        t = PKG['tour']
        speed = t['speeds_m_s'][t['start_speed']]
        self.assertLess(2*speed*len(t['stops']), 0.8*self.B['dv_m_s'])    # start and stop at every stop, a fifth in hand


class Refill(unittest.TestCase):
    """The personal drone brings what the backpack holds, and can fly to the ship's far end and back on its own gas."""
    R = PKG['refill']

    def test_the_pair_is_the_backpacks_own(self):
        self.assertAlmostEqual(self.R['full_pair_kg'] - self.R['empty_pair_kg'], PKG['backpack']['gas']['n2_kg'], places=6)
        self.assertLess(self.R['empty_pair_kg'], PKG['backpack']['dry_kg'])

    def test_out_and_back_fit_the_drones_own_gas(self):
        usable = PKG['drone']['vessels']['usable_kg'] + self.R['flight_usable_kg']
        self.assertGreater(eva_ops.dv(self.R['loaded_drone_kg'], usable, PKG['gas']['ve_m_s']), 4*max(self.R['speeds_m_s']))


class Transport(unittest.TestCase):
    """The transport drone holds its rider and load inside the ball its ways keep clear, and flies on nitrogen it carries."""
    T = PKG['transport']

    def test_rider_and_deck_stay_inside_the_ball(self):
        t = self.T
        middle = (0.0, t['centre_above_deck_m'], 0.0)
        helmet_and_backpack = [(x, t['feet_m'][1]+y, t['feet_m'][2]+z) for x in (-0.42, 0.42) for y in (0.0, 2.0) for z in (-0.72, 0.30)]
        half = [q/2 for q in t['deck_m']]
        deck = [(x*half[0], -t['deck_m'][1], z*half[2]) for x in (-1, 1) for z in (-1, 1)]
        self.assertLess(max(math.dist(middle, q) for q in helmet_and_backpack+deck), t['body_radius_m'])
        self.assertGreater(t['clearance_m'], t['body_radius_m'])

    def test_the_nitrogen_covers_a_round_trip_at_top_speed(self):
        usable = self.T['vessels']['usable_kg']
        self.assertGreater(eva_ops.dv(self.T['loaded_kg'], usable, PKG['gas']['ve_m_s']), 3*2*self.T['top_speed_m_s'])

    def test_the_push_stays_balanced_within_four_thrusters(self):
        self.assertLess(self.T['thrust_n'], 4*self.T['thruster_n'])


class WholeShip(unittest.TestCase):
    """The package describes the ship as it is now, and the flight lanes stay clear of it."""

    def test_the_hull_profile_spans_the_body(self):
        import spec
        import hull_geometry
        spans = hull_geometry.intervals(spec.load()[0])
        xs = [x for x, _ in PKG['ship']['route']['collider']['samples']]
        self.assertAlmostEqual(min(xs), min(a for _, a, _ in spans), places=3)
        self.assertAlmostEqual(max(xs), max(b for _, _, b in spans), places=3)

    def test_the_hatch_is_where_the_ship_has_it(self):
        import math
        import spec
        import hull_geometry
        lock = next(f for f in hull_geometry.service_fittings(spec.load()[0]) if f['name'] == 'Airlock_EVA')
        hatch = PKG['ship']['route']['hatch']
        self.assertAlmostEqual(hatch[0], lock['x'], places=3)
        self.assertAlmostEqual(math.hypot(hatch[1], hatch[2]), lock['r1'], places=3)

    def test_every_stop_is_reached_from_the_hatch(self):
        t = PKG['tour']
        links = {}
        for e in t['edges']:
            a, b = map(int, e.split())
            links.setdefault(a, set()).add(b)
            links.setdefault(b, set()).add(a)
        home = next(q['node'] for q in t['stops'] if q['id'] == 'HOME')
        seen, todo = {home}, [home]
        while todo:
            for j in links.get(todo.pop(), ()):
                if j not in seen:
                    seen.add(j)
                    todo.append(j)
        self.assertTrue(all(q['node'] in seen for q in t['stops']))


class RingExit(unittest.TestCase):
    """#382: the way out of a turning ring and the flights of somebody who lets go, against the ring exit numbers of #376."""
    WAY = PKG['ring_exit']

    def test_nothing_on_the_way_reaches_the_suit(self):
        s = eva_ops.spec.load(ROOT)[0]; c = ring_crossing.settings()
        anchor = next(a for a in PKG['ship']['route']['anchors'] if a['id'] == self.WAY['ends_at'])
        plan = ring_crossing.plan(s, c, eva_ops.ship_axes(anchor['p']))
        for kind, (gap_m, name) in ring_crossing.still_clearances(s, c, plan['still']).items():
            self.assertGreater(gap_m, c['body_half_depth_m'], f'{kind}: {name}')

    def test_speed_and_weight_come_from_the_turn_alone(self):
        w = self.WAY['rate_rad_s']; g = PKG['standard_gravity_m_s2']
        for place in self.WAY['let_go']['places']:
            self.assertAlmostEqual(place['speed_m_s'], abs(w)*place['r_m'], places=2)
            self.assertAlmostEqual(place['weight_g'], w*w*place['r_m']/g, places=3)
            self.assertAlmostEqual(place['stay_m_s2'], w*w*place['r_m'], places=2)

    def test_the_free_flights_meet_the_roof_or_leave_the_shadow_as_stated(self):
        by_id = {p['id']: p for p in self.WAY['let_go']['places']}
        self.assertAlmostEqual(by_id['RIM']['after_s'], 2.7, delta=.05)
        self.assertAlmostEqual(by_id['SPOKE']['after_s'], 4.2, delta=.05)
        self.assertAlmostEqual(by_id['SPOKE']['onto_the_ring_m_s'], 8.9, delta=.05)

    def test_nobody_can_hold_beside_the_rim_or_the_roof(self):
        strongest = max(aid['push_m_s2'] for aid in self.WAY['aids'])
        for place in self.WAY['let_go']['places']:
            if place['id'] in ('RIM', 'ROOF_EDGE'):
                self.assertGreater(place['stay_m_s2'], 10*strongest)


if __name__ == '__main__':
    unittest.main()
