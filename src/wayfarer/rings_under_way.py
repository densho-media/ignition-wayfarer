"""Both rings on a voyage, without the flight: what the game's rings (godot/scripts/machines/rings_under_way.gd) must reproduce. Standard library only.

ship_state.Ship steps the rings and says who would come to harm; this module only sets it a script of deeds and days and writes what comes out. Time
stops before the step that would harm people, so a deed meets a ring in which nobody has been harmed.

    python3 src/wayfarer/rings_under_way.py <folder>      # the game's package and the cases of its native check
"""
import copy
import json
import math
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT/'tools')]
import ring_provisions as rp   # noqa: E402
import ring_services as rs   # noqa: E402
import service_log   # noqa: E402
import ship_state   # noqa: E402
import spec   # noqa: E402

DATA = ROOT/'data/rings_under_way.toml'
FILE = 'wf_rings_under_way.json'
CASES_FILE = 'wf_rings_under_way_cases.json'
SCHEMA = 'WF_RINGS_UNDER_WAY'
DAY_S = ship_state.DAY_S
HOUR_S = ship_state.HOUR_S
HALF_A_YEAR_DAYS = 180
EVERY_DAYS = 5
MODULE_LOOKS_EVERY_S = 300.0   # a careful step: the module sees harm at its end, the game also at an event within it
SWAP_BOTH = (('provide', ['swap', 'A']), ('provide', ['swap', 'B']))
TOLERANCE = dict(stocks_share=2e-4, temperature_K=1e-3, stop_s=MODULE_LOOKS_EVERY_S)


class Rings(ship_state.Ship):
    """The rings of the joined ship, driven by their own time."""

    def do(self, operation, *arguments):
        """An operation of the service log, or 'provide' with an event of ring_provisions.apply, now."""
        if operation == 'provide':
            self._ring_event(*arguments[0])
        else:
            service_log.OPERATIONS[operation](self.parts['services'], self.rings, *arguments)
        self.waits_for = ''
        self._be_careful()

    def pass_time(self, to_s):
        """Up to to_s, or to the last moment before people come to harm."""
        while self.rings['t_s'] < to_s:
            before = copy.deepcopy((self.rings, self.provisions, self.lamps_rest, self.careful_until_s))
            self._step_rings(min(to_s, self._ring_step_ends_s()))
            harm = self._who_would_come_to_harm()
            if harm:
                self.rings, self.provisions, self.lamps_rest, self.careful_until_s = before
                self.waits_for = harm
                return


def parts(s=None):
    """ship_state's parts with the ring services as the game packages them: the rings' own share of the ship's loads hangs on their buses."""
    s = s or spec.load()[0]
    joined = ship_state.joined_parts(s)
    return dict(joined, services=rp.services_params(rs.params(s), rp.load(), joined['doc']['farms']['layout']))


def deeds():
    """Half a year to Saturn with a crew that minds the rings, and one voyage for each way people could come to harm."""
    half_a_year = [(12.3, 'switch', 'A', 'DRYER', False), (14.0, 'switch', 'A', 'DRYER', True), (20.0, 'provide', ['lamps', 'B', 'farm_leaf', 1]),
                   (60.01, 'fail', 'A.CO2.FAN'), (60.05, 'repair', 'A.CO2.FAN'), (90.0, 'provide', ['wash', 'B', 50.0]),
                   *((day, *swap) for day in (40.0, 80.0, 120.0, 160.0) for swap in SWAP_BOTH)]
    return [dict(name='half_a_year', days=HALF_A_YEAR_DAYS, deeds=sorted(half_a_year, key=lambda deed: deed[0]), at_a_stop=[]),
            dict(name='clogged_water', days=90, deeds=[], at_a_stop=SWAP_BOTH),
            dict(name='stale_air', days=4, deeds=[(1.0, 'switch', 'A', 'CO2', False)], at_a_stop=[('switch', 'A', 'CO2', True)]),
            dict(name='warm_ring', days=4, deeds=[(1.0, 'switch', 'B', 'HP', False)], at_a_stop=[('switch', 'B', 'HP', True)]),
            dict(name='empty_pantry', days=30, deeds=[], at_a_stop=[], food_store_kg=400.0)]


def _look(rings):
    st, pv = rings.rings, rings.provisions
    return dict(t_s=st['t_s'], food_store=pv['food_store'],
                ring={r: dict({k: pv['ring'][r][k] for k in (*rp.STOCKS, 'slime')}, **{k: st['ring'][r][k] for k in ('T', 'm_w', 'm_c')},
                              plants=sum(x['dry'] for bed in pv['ring'][r]['beds'].values() for x in bed['plantings'])) for r in rs.RINGS})


def fly(joined, case):
    """The case with what its rings held every EVERY_DAYS days and where its time stopped."""
    rings = Rings(joined)
    if 'food_store_kg' in case:
        rings.provisions['food_store'] = case['food_store_kg']
    waiting = [(day*DAY_S, *deed) for day, *deed in case['deeds']]
    looks, stops = [], []
    for to_s in [day*DAY_S for day in range(EVERY_DAYS, case['days'] + 1, EVERY_DAYS)] or [case['days']*DAY_S]:
        while rings.rings['t_s'] < to_s:
            deed_s = waiting[0][0] if waiting else math.inf
            rings.pass_time(min(to_s, deed_s))
            if rings.waits_for:
                stops.append([rings.rings['t_s'], rings.waits_for])
                if not case['at_a_stop']:
                    return dict(case, looks=looks, stops=stops)
                for deed in case['at_a_stop']:
                    rings.do(*deed)
            while waiting and waiting[0][0] <= rings.rings['t_s']:
                rings.do(*waiting.pop(0)[1:])
        looks.append(_look(rings))
    return dict(case, looks=looks, stops=stops)


def package():
    own = tomllib.loads(DATA.read_text())
    ship = tomllib.loads(ship_state.DATA.read_text())
    about = own['rings_under_way']
    return dict(schema=SCHEMA, version=about['version'], status=about['status'], notice=about['notice'], clock=ship['clock'],
                people_wait=ship['people_wait'], slow_down=own['slow_down'])


def cases(joined):
    return dict(schema=SCHEMA + '_CASES', tolerance=TOLERANCE, every_days=EVERY_DAYS, people=joined['doc']['people'], farms=joined['doc']['farms'],
                cases=[fly(joined, case) for case in deeds()])


def write(folder):
    for name, content in ((FILE, package()), (CASES_FILE, cases(parts()))):
        (Path(folder)/name).write_text(json.dumps(content, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    write(sys.argv[1])
