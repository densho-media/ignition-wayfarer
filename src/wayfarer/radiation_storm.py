"""A great solar storm, place by place: what a person gets in the refuge, in a ring, in the spine, at the helm and outside, and how much time the
flare's light leaves. Standard library only. data/radiation_storm.toml holds the storms, the shielding and the limits with their sources; Godot
repeats `dose_share` and `stay` (godot/scripts/systems/radiation_storm.gd) and must reproduce `checkpoints` before it shows anything.

Physics. Protons come evenly from all sides and slow down in water by the Bethe formula along a straight line; some are lost to nuclei on the
way. Dose is fluence times stopping power at the depth of the organ. The range from least to most spans the published spectra with their
uncertainty, the undecided shielding, a real body against a slab of water, and the nuclei: at least the lost protons leave no dose at all, at most
their fragments do as much as they would have done. Neutrons are not followed further. `against_published` sets the range beside published doses.

    python3 src/wayfarer/radiation_storm.py
"""
from bisect import bisect_left
from datetime import datetime
from functools import lru_cache
import json
import math
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
FILE = 'wf_radiation_storm.json'
TOLERANCE = 1e-9
PROTON_MEV = 938.272
ELECTRON_MEV = 0.510999
BETHE_MEV_CM2_G = 0.307075
GRAY_PER_MEV_G = 1.602177e-10
MINUTES_PER_AU_AT_LIGHT_SPEED = 8.31675
KM_PER_AU = 1.495979e8
SUN_TURNS_RAD_S = 2.7e-6
ENERGIES_MEV = [10**(i/100) for i in range(0, 401)]
ORGANS = ('marrow', 'skin')
REHEARSAL = (('outside', 2.0), ('spine', 0.25), ('refuge', 12.0), ('ring', 30.0), ('helm', 200.0))


def load(root=ROOT):
    return tomllib.loads((Path(root)/'data/radiation_storm.toml').read_text())


def beta(energy_mev):
    gamma = 1+energy_mev/PROTON_MEV
    return math.sqrt(1-1/gamma**2)


def rigidity_gv(energy_mev):
    return math.sqrt(energy_mev*(energy_mev+2*PROTON_MEV))/1e3


def stopping_mev_cm2_g(water, energy_mev):
    b2 = beta(energy_mev)**2; g2 = 1/(1-b2); ratio = ELECTRON_MEV/PROTON_MEV
    knock_mev = 2*ELECTRON_MEV*b2*g2/(1+2*math.sqrt(g2)*ratio+ratio**2)
    mean_mev = water['mean_excitation_ev']/1e6
    return BETHE_MEV_CM2_G*water['electrons_per_nucleon']/b2*(0.5*math.log(2*ELECTRON_MEV*b2*g2*knock_mev/mean_mev**2)-b2)


class Water:
    """Range and energy of protons in water, integrated once over ENERGIES_MEV."""

    def __init__(self, water):
        self.inelastic_path = water['inelastic_path_g_cm2']
        self.stopping = [stopping_mev_cm2_g(water, e) for e in ENERGIES_MEV]
        ranges = [0.5*ENERGIES_MEV[0]/self.stopping[0]]
        for i in range(1, len(ENERGIES_MEV)):
            slowed = 0.5*(ENERGIES_MEV[i]/self.stopping[i]+ENERGIES_MEV[i-1]/self.stopping[i-1])
            ranges.append(ranges[-1]+slowed*math.log(ENERGIES_MEV[i]/ENERGIES_MEV[i-1]))
        self.ranges = ranges

    def _between(self, x, xs, ys):
        i = min(max(bisect_left(xs, x), 1), len(xs)-1)
        part = math.log(x/xs[i-1])/math.log(xs[i]/xs[i-1])
        return ys[i-1]*(ys[i]/ys[i-1])**part

    def range_g_cm2(self, energy_mev):
        return self._between(energy_mev, ENERGIES_MEV, self.ranges)

    def energy_mev(self, range_g_cm2):
        return self._between(range_g_cm2, self.ranges, ENERGIES_MEV)


def fluence_above_cm2(form, burst, energy_mev):
    if form == 'energy':
        return burst['fluence_cm2']*math.exp((burst['from_mev']-energy_mev)/burst['scale_mev'])
    r, bend = rigidity_gv(energy_mev), burst['gamma2']-burst['gamma1']
    if r >= burst['rb_gv']:
        return burst['j2_cm2']*r**-burst['gamma2']*(math.exp(-r/burst['r2_gv']) if 'r2_gv' in burst else 1.0)
    j1 = burst['j2_cm2']*burst['rb_gv']**-bend*math.exp(bend)
    return j1*r**-burst['gamma1']*math.exp(-r/burst['r1_gv'])


def gray_behind(water, form, burst, depth_g_cm2, fragments_count=False):
    """Dose at one depth of water: each band of protons arrives with the energy it has left, in steps of the energy left. Protons that arrive
    with less than the table's first energy hardly add to the dose."""
    left = [(stopping, water.energy_mev(water.ranges[i]+depth_g_cm2)) for i, stopping in enumerate(water.stopping)
            if water.ranges[i]+depth_g_cm2 < water.ranges[-1]]
    mev_g = sum((fluence_above_cm2(form, burst, started0)-fluence_above_cm2(form, burst, started1))*math.sqrt(stopping0*stopping1)
                for (stopping0, started0), (stopping1, started1) in zip(left, left[1:]))
    return mev_g*GRAY_PER_MEV_G*(1.0 if fragments_count else math.exp(-depth_g_cm2/water.inelastic_path))


def refuge_sky(s, sides=48, heights=48):
    """Share of all directions that leave the refuge through the ends of the spine bore, seen from the middle of the room, where no water of the
    refuge stands in the way."""
    import hull_geometry
    room = hull_geometry.refuge(s)
    middle_r, half_length = (room['inner']+room['pressure'])/2, (room['x1']-room['x0'])/2
    open_share = 0.0
    for i in range(heights):
        along = (i+0.5)/heights
        across = math.sqrt(1-along**2)
        for j in range(sides):
            turn = math.tau*(j+0.5)/sides
            reach = half_length/along*across
            if math.hypot(middle_r+reach*math.cos(turn), reach*math.sin(turn)) < room['inner']:
                open_share += 1/(heights*sides)
    return open_share


def _at(tree, dotted):
    for key in dotted.split('.'):
        tree = tree[key]
    return tree


def shielding(s, choices, root=ROOT):
    """For every place the thinnest and the thickest case, each as [share of the sky, g/cm2 of water]."""
    places, aluminium = choices['places'], choices['water']['aluminium_as_water']
    water_wall = s['shielding']['refuge']['areal_density_g_cm2']
    spine_wall = places['spine']['aluminium_g_cm2']*aluminium
    open_share = refuge_sky(s)
    trade = json.loads((Path(root)/places['ring']['evidence']).read_text())
    ring = sorted(_at(trade, where)['g_cm2'] for where in places['ring']['water_g_cm2'].values())
    out = {'refuge': [[[1-open_share, water_wall], [open_share, spine_wall]], [[1.0, water_wall]]],
           'ring': [[[1.0, ring[0]]], [[1.0, ring[1]]]]}
    for place in ('spine', 'helm', 'outside'):
        only = [[1.0, places[place]['aluminium_g_cm2']*aluminium]]
        out[place] = [only, only]
    return out


@lru_cache(maxsize=1)
def _water_of(constants):
    return Water(dict(constants))


def water_from(choices):
    return _water_of(tuple((k, v) for k, v in choices['water'].items() if not isinstance(v, str)))


def dose_range_msv(choices, spectrum, i, thin, thick, organ):
    """Least and most dose of burst `i` of one spectrum, behind the thickest and the thinnest sky."""
    water, body, burst = water_from(choices), choices['body'], spectrum['bursts'][i]
    ends = []
    for sky, body_share, fit, fragments_count in ((thick, body['real_body_share'][0], 1-burst['unsure'], False),
                                                  (thin, body['real_body_share'][1], 1+burst['unsure'], True)):
        gray = sum(share*gray_behind(water, spectrum['form'], burst, g_cm2+body[f'{organ}_depth_cm'], fragments_count) for share, g_cm2 in sky)
        ends.append(gray*body['proton_rbe']*1e3*body_share*fit)
    return ends


def storm_doses(choices, storm, skies):
    """Least and most a person gets from each burst at the Earth's distance, over the published spectra."""
    def over_spectra(i, thin, thick, organ):
        ranges = [dose_range_msv(choices, spectrum, i, thin, thick, organ) for spectrum in storm['spectra'].values()]
        return [min(least for least, _ in ranges), max(most for _, most in ranges)]
    return {place: {organ: [over_spectra(i, thin, thick, organ) for i in range(len(storm['course']['bursts']))] for organ in ORGANS}
            for place, (thin, thick) in skies.items()}


def light_h(au):
    return au*MINUTES_PER_AU_AT_LIGHT_SPEED/60


def spiral_path_au(distance, au):
    """Length of the Sun's wound-up field line from the Sun to `au`."""
    winds = SUN_TURNS_RAD_S*KM_PER_AU/distance['solar_wind_km_s']
    x = winds*au
    return (x*math.sqrt(1+x*x)+math.asinh(x))/(2*winds)


def first_protons_after_light_h(distance, au):
    return light_h(spiral_path_au(distance, au))/beta(distance['first_protons_mev'])-light_h(au)


def fitted_course(choices, storm):
    course = storm['course']
    if 'known_points' not in course:
        return [dict(burst) for burst in course['bursts']]
    spectrum = storm['spectra']['king']
    whole_gray = gray_behind(water_from(choices), spectrum['form'], spectrum['bursts'][0], 1.0)
    flare = datetime.fromisoformat(storm['flare_utc'])
    start_h = first_protons_after_light_h(choices['distance'], 1.0)
    (h0, y0), (h1, y1) = [((datetime.fromisoformat(point['utc'])-flare).total_seconds()/3600-start_h,
                           -math.log(1-point['gray_at_1_cm']/whole_gray)) for point in course['known_points']]
    shape = math.log(y1/y0)/math.log(h1/h0)
    return [dict(course['bursts'][0], shape=shape, scale_h=h1/y1**(1/shape))]


def params(s, choices):
    distance, sky = choices['distance'], shielding(s, choices)
    storms = {code: {'name': storm['name'], 'course_status': storm['course']['status'], 'bursts': fitted_course(choices, storm),
                     'msv': storm_doses(choices, storm, sky)} for code, storm in choices['storms'].items()}
    places = {code: {'name': place['name'], 'open': place['open'], 'shield_g_cm2_water': sky[code]} for code, place in choices['places'].items()}
    return {'storms': storms, 'places': places,
            'distance': {'valid_au': distance['valid_au'], 'fluence_falls_as_power': distance['fluence_falls_as_power'],
                         'course_stretches_as_power': distance['course_stretches_as_power'],
                         'places': {code: dict(place, light_h=light_h(place['au']), first_protons_after_light_h=first_protons_after_light_h(distance, place['au']))
                                    for code, place in distance['places'].items()}},
            'limits': {name: limit['value'] for name, limit in choices['limits'].items()}, 'not_counted': choices['not_counted']}


def dose_share(p, burst, where, hours_after_light):
    """Share of one burst that has arrived so many hours after the first flare was seen."""
    at = p['distance']['places'][where]
    arrived_for_h = hours_after_light-burst['after_h']-at['first_protons_after_light_h']
    if arrived_for_h <= 0:
        return 0.0
    return 1-math.exp(-(arrived_for_h/(burst['scale_h']*at['au']**p['distance']['course_stretches_as_power']))**burst['shape'])


def stay(p, storm_code, where, place, organ, from_h, to_h):
    """Least and most mSv of a stay in one place. Stays add up, in whatever pieces the time is cut."""
    storm = p['storms'][storm_code]
    slow, fast = p['distance']['fluence_falls_as_power']
    weaker = [p['distance']['places'][where]['au']**-fast, p['distance']['places'][where]['au']**-slow]
    shares = [dose_share(p, burst, where, to_h)-dose_share(p, burst, where, from_h) for burst in storm['bursts']]
    return [weaker[end]*sum(share*msv[end] for share, msv in zip(shares, storm['msv'][place][organ])) for end in (0, 1)]


def whole_storm(p, storm_code, where, place, organ='marrow'):
    return stay(p, storm_code, where, place, organ, 0.0, math.inf)


def hours_to(p, storm_code, where, place, msv):
    """Earliest time after the light at which a person may have got so much, or None."""
    if whole_storm(p, storm_code, where, place)[1] <= msv:
        return None
    low, high = 0.0, 1e4
    for _ in range(60):
        middle = (low+high)/2
        low, high = (low, middle) if stay(p, storm_code, where, place, 'marrow', 0.0, middle)[1] > msv else (middle, high)
    return high


def rehearse(p, storm_code, where):
    now_h, got, out = 0.0, {organ: [0.0, 0.0] for organ in ORGANS}, []
    for place, hours in REHEARSAL:
        for organ in ORGANS:
            got[organ] = [a+b for a, b in zip(got[organ], stay(p, storm_code, where, place, organ, now_h, now_h+hours))]
        now_h += hours
        out.append({'place': place, 'hours': hours, **{organ: list(got[organ]) for organ in ORGANS}})
    return out


def contract(root=ROOT):
    import spec
    p = params(spec.load(Path(root))[0], load(root))
    return {'schema': 'WF_RADIATION_STORM', 'version': 1, 'status': 'PROTOTYPE', 'params': p, 'tolerance': TOLERANCE,
            'checkpoints': {code: {where: rehearse(p, code, where) for where in p['distance']['places']} for code in p['storms']}}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


def against_published(choices):
    """[what, this model's least and most in Sv, published Sv, source]; the published values are never used by the model."""
    def ours(storm_code, organ, g_cm2):
        sky = [[[1.0, g_cm2]], [[1.0, g_cm2]]]
        bursts = storm_doses(choices, choices['storms'][storm_code], {'there': sky})['there'][organ]
        return [sum(burst[end] for burst in bursts)/1e3 for end in (0, 1)]
    aluminium = choices['water']['aluminium_as_water']
    return [
        ['August 1972, marrow, no shield', ours('1972-08', 'marrow', 0.0), 4.11, 'NASA TP-3079'],
        ['August 1972, marrow, suit (1 g/cm2 aluminium)', ours('1972-08', 'marrow', aluminium), 2.8, 'Wilson and Anderson 2006'],
        ['August 1972, marrow, 5 g/cm2 aluminium', ours('1972-08', 'marrow', 5*aluminium), 0.7, 'Wilson and Anderson 2006'],
        ['August 1972, marrow, 10 g/cm2 aluminium', ours('1972-08', 'marrow', 10*aluminium), 0.24, 'Wilson and Anderson 2006'],
        ['August 1972, marrow, 10 g/cm2 water', ours('1972-08', 'marrow', 10.0), 0.50, 'NASA TM-100620'],
        ['August 1972, marrow, 18 g/cm2 aluminium', ours('1972-08', 'marrow', 18*aluminium), 0.25, 'NASA TP-3079'],
        ['October 1989, marrow, 5 g/cm2 water', ours('1989-10', 'marrow', 5.0), 0.41, 'Simonsen and Cucinotta 1993'],
        ['October 1989, skin, 5 g/cm2 water', ours('1989-10', 'skin', 5.0), 1.27, 'Simonsen and Cucinotta 1993'],
    ]


if __name__ == '__main__':
    shown = contract()['params']
    for what, (least_sv, most_sv), published_sv, source in against_published(load()):
        print(f'{what}: {least_sv:.2f} to {most_sv:.2f} Sv, published {published_sv} ({source})')
    for storm_code in shown['storms']:
        for where, at in shown['distance']['places'].items():
            print(f"\n{storm_code} at {where}: light after {at['light_h']*60:.0f} min, first protons {at['first_protons_after_light_h']*60:.0f} min after it")
            for place in shown['places']:
                least, most = whole_storm(shown, storm_code, where, place)
                limit_h = hours_to(shown, storm_code, where, place, shown['limits']['one_storm_msv'])
                print(f"  {place:8} {least:7.0f} to {most:7.0f} mSv; 250 mSv {'not reached' if limit_h is None else f'after {limit_h:.1f} h at the earliest'}")
