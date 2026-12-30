"""Ring provisions: water, waste, food and plant carbon close; the ring services stay the only model of the air and keep their results; the
owner's supply rates and the published crop yields come back out; plants, lamps, membranes and dryer act the way the physics says."""
from pathlib import Path
import json
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/wayfarer'))
import life_support   # noqa: E402
import ring_provisions as rp   # noqa: E402
import ring_services as rs   # noqa: E402

LEDGER_KG = 1e-6
CREW = {'A': 6, 'B': 6}
NOBODY = {'A': 0, 'B': 0}


def powered(machine):
    return True


def without_dryer(machine):
    return machine != 'DRYER'


class RingProvisionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = rp.load(ROOT)
        cls.reg = life_support.load(ROOT)
        cls.base = rs.params()
        cls.q = {name: rp.params(cls.base, cls.doc, cls.reg, name) for name in cls.doc['layout']}
        cls.p = {name: rp.services_params(cls.base, cls.doc, name) for name in cls.doc['layout']}

    def closed(self, q, pv):
        for name, error in rp.ledgers(q, pv).items():
            self.assertLess(abs(error), LEDGER_KG, name)

    def no_crops(self):
        return dict(self.q['today'], beds=[])

    def test_every_inventory_closes_through_the_proof(self):
        for case in (rp.WATCH, rp.SEASON):
            q = self.q[case['layout']]
            _, st, pv = rp.played(case, self.p[case['layout']], q)
            self.closed(q, pv)
            for r in rs.RINGS:
                for stock in set(rp.STOCKS) - {'body'}:
                    self.assertGreater(pv['ring'][r][stock], -1e-9, stock)
            if case is rp.WATCH:
                for name, error in rs.ledgers(st, self.p[case['layout']]).items():
                    self.assertLess(abs(error), 1.0 if name.endswith('_J') else LEDGER_KG, name)

    def test_without_exchange_the_air_is_the_ring_services_own(self):
        p, q = self.p['today'], self.q['today']
        plain, coupled, pv = rs.start(p), rs.start(p), rp.start(q)
        for st in (plain, coupled):
            for r in rs.RINGS:
                for machine in ('GARDEN', 'WATER', 'DRYER'):
                    rs.set_on(st, r, machine, False)
        for _ in range(48):
            rs.step(plain, p, 300.0)
            rp.step(p, coupled, q, pv, 300.0)
        self.assertEqual(rs.snapshot(plain), rs.snapshot(coupled))

    def test_the_published_ring_services_are_untouched(self):
        self.assertEqual(self.base, rs.params())
        self.assertFalse({'WATER', 'DRYER'} & {e['id'] for e in self.base['equipment']})

    def test_without_crops_the_store_lasts_the_owners_days(self):
        q = self.no_crops()
        pv = rp.start(q)
        rp.run_ahead(q, pv, CREW, 10)
        owner = life_support.rates(self.reg)
        self.assertAlmostEqual(q['food_store_kg'] - pv['food_store'], 12*owner['FOOD']*10, places=6)
        self.assertAlmostEqual(rp.readout(q, pv, CREW)['days_as_now'], pv['food_store']/(12*owner['FOOD']), places=6)
        turnover = sum(pv['acc'][r]['turnover'] for r in rs.RINGS)
        self.assertAlmostEqual(turnover, 12*owner['WATER_TURNOVER']*10, places=6)
        self.assertAlmostEqual(sum(pv['acc'][r]['o2_used'] for r in rs.RINGS), 12*owner['O2']*10, places=6)
        self.assertAlmostEqual(sum(abs(pv['ring'][r]['body']) for r in rs.RINGS), 0.0, places=6)

    def test_membranes_give_back_the_owners_share_and_the_dryer_the_rest(self):
        q = self.no_crops()
        ends = {}
        for has_power in (without_dryer, powered):
            pv = rp.start(q)
            for _ in range(240):
                g = rp.flows(q, pv, 'A', 6, 0.003, 0.45, has_power, rp.HOUR_S)
                rp.take_condensate(q, pv, 'A', (g['vapour'] + 6*q['vapour'])*rp.HOUR_S)
            ends[has_power] = pv
            self.closed(q, pv)
        wet = ends[without_dryer]
        self.assertAlmostEqual(wet['ring']['A']['brine_w']/wet['acc']['A']['cleaned'], (1 - q['recovery'])/q['recovery'], places=9)
        self.assertLess(ends[powered]['ring']['A']['brine_w'], 0.05*wet['ring']['A']['brine_w'])
        self.assertGreater(ends[powered]['ring']['A']['brick_s'], 0.9*(wet['ring']['A']['brine_s'] + wet['ring']['A']['trash_s']))

    def test_a_bed_of_every_age_gives_the_published_yield_and_gases(self):
        for name, crop in self.doc['crop'].items():
            bed = dict(ring='A', id='bed', crop=name, area_m2=10.0, plantings=12, lamp='GARDEN')
            q = dict(self.q['today'], beds=[bed])
            pv = rp.start(q)
            for x in pv['ring']['A']['beds']['bed']['plantings']:
                x['sugar_c'] = 0.0
            days = crop['cycle_days']
            for _ in range(int(days*24)):
                rp.flows(q, pv, 'A', 0, 0.001, 0.5, powered, rp.HOUR_S)
                pv['ring']['A']['solution'] = rp.solution_full(q, 'A')
            fresh = crop['dry_kg_m2_d']*crop['harvest_index']/(1 - crop['edible_water'])*10.0*days
            self.assertAlmostEqual(pv['acc']['A']['harvested']/fresh, 1.0, delta=0.04, msg=name)
            carbon = crop['dry_kg_m2_d']*crop['carbon']*10.0*days
            self.assertAlmostEqual(pv['acc']['A']['co2_taken']/(carbon*rp.CO2_PER_C), 1.0, delta=0.04, msg=name)
            self.assertAlmostEqual(pv['acc']['A']['o2_given']/(carbon*rp.O2_PER_C), 1.0, delta=0.04, msg=name)

    def test_dark_plants_breathe_out_and_dimmed_lamps_grow_less(self):
        q = self.q['farms']
        grown = {}
        for level in (0, 1, 2, 3):
            pv = rp.start(q)
            for b in rp.ring_beds(q, 'A'):
                rp.set_lamps(q, pv, 'A', b['id'], level)
            for _ in range(24):
                rp.flows(q, pv, 'A', 0, 0.003, 0.45, lambda m: m != 'GARDEN', rp.HOUR_S)
                pv['t_s'] += rp.HOUR_S
            grown[level] = pv['acc']['A']['co2_taken']
        self.assertEqual(grown[0], 0.0)
        self.assertAlmostEqual(grown[1]/grown[3], 1/3, places=9)
        self.assertAlmostEqual(grown[2]/grown[3], 2/3, places=9)
        for _ in range(3):
            before = pv['acc']['A']['co2_taken']
            rp.flows(q, pv, 'A', 0, 0.003, 0.45, lambda m: False, rp.HOUR_S)
            self.assertLess(pv['acc']['A']['co2_taken'], before)

    def test_plants_take_no_more_carbon_than_the_air_holds(self):
        p, q = self.p['farms'], self.q['farms']
        st, pv = rs.start(p, NOBODY), rp.start(q)
        for _ in range(288):
            rp.step(p, st, q, pv, 300.0)
            for r in rs.RINGS:
                self.assertGreaterEqual(st['ring'][r]['m_c'], 0.0)
        self.closed(q, pv)

    def test_slime_doubles_slows_the_membranes_and_goes_with_a_swap(self):
        q = self.no_crops()
        pv = rp.start(q)
        days = self.doc['water']['slime_doubling_days']['value']
        rp.run_ahead(q, pv, NOBODY, 1)
        first = pv['ring']['A']['slime']
        self.assertAlmostEqual((first/(1 - first))/(q['slime_start']/(1 - q['slime_start'])), 2**(1/days), places=9)
        rp.run_ahead(q, pv, NOBODY, 90)
        self.assertAlmostEqual(rp.membrane_flow(q, pv['ring']['A'])/q['membrane_kg_s'], self.doc['water']['slime_full_flow']['value'], places=3)
        rp.swap_membranes(q, pv, 'A')
        self.assertEqual(pv['ring']['A']['slime'], q['slime_start'])
        self.closed(q, pv)

    def test_machines_without_power_do_nothing(self):
        q = self.q['farms']
        pv = rp.start(q)
        for _ in range(48):
            rp.flows(q, pv, 'A', 6, 0.003, 0.45, lambda m: False, rp.HOUR_S)
        a = pv['acc']['A']
        self.assertEqual((a['cleaned'], a['vapour_dryer'], a['lamp_J'], a['vapour_plants'], a['harvested']), (0.0, 0.0, 0.0, 0.0, 0.0))
        self.assertGreater(pv['ring']['A']['grey_w'], 0.0)
        self.closed(q, pv)

    def test_an_empty_store_and_a_dry_tank_are_counted_not_invented(self):
        q = self.no_crops()
        pv = rp.start(q)
        pv['food_store'] = pv['init']['food_store'] = 5.0
        for _ in range(24*20):
            rp.flows(q, pv, 'A', 6, 0.003, 0.45, lambda m: False, rp.HOUR_S)
        self.assertEqual(pv['food_store'], 0.0)
        self.assertAlmostEqual(pv['ring']['A']['potable'], 0.0, places=9)
        self.assertGreater(pv['acc']['A']['short_J'], 0.0)
        self.assertGreater(pv['acc']['A']['short_water'], 0.0)
        self.assertLess(pv['ring']['A']['body'], 0.0)
        self.closed(q, pv)

    def test_halving_the_step_keeps_the_answer(self):
        p, q = self.p['farms'], self.q['farms']
        ends = []
        for dt in (300.0, 150.0):
            st, pv = rs.start(p, CREW), rp.start(q)
            for r in rs.RINGS:
                rs.set_on(st, r, 'GARDEN', False)
                rp.set_lamps(q, pv, r, 'farm_leaf', 1)
            for b in ('farm_potato', 'farm_wheat'):
                rp.set_lamps(q, pv, 'A', b, 0)
            for _ in range(int(12*rp.HOUR_S/dt)):
                rp.step(p, st, q, pv, dt)
            ends.append([x for r in rs.RINGS for x in (st['ring'][r]['T'], st['ring'][r]['m_w'], st['ring'][r]['m_c'], pv['ring'][r]['potable'],
                                                       pv['acc'][r]['o2_given'], pv['acc'][r]['vapour_plants'])])
        for a, b in zip(*ends):
            self.assertAlmostEqual(a/b, 1.0, delta=0.01)

    def test_every_rate_names_its_source_and_every_gap_is_open(self):
        for section in ('crew', 'water', 'waste', 'plants'):
            for name, row in self.doc[section].items():
                self.assertTrue(row['source'] and row['unit'] and row['status'] in ('NASA', 'LITERATURE', 'DERIVED', 'PROTOTYPE'), name)
        for row in self.doc['open']:
            self.assertEqual(set(row), {'id', 'what'})

    def test_the_package_reads_back_as_it_was_written(self):
        package = rp.contract(reg=self.reg, doc=self.doc)
        self.assertEqual(json.loads(json.dumps(package)), package)


if __name__ == '__main__':
    unittest.main()
