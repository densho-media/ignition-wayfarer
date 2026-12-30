"""Detail pack ra_galley (issue #388): the galley at ring A's 315 degree place. Seven units stand along the forward wall, each square to its own
local floor. In the middle one the soup leaves a spout half a metre above the bowl and lands beside the plumb mark; the bowl stands where the
soup comes down. Every front latches, and the hob's pots stand in clamps, because the wall is the ceiling while the engines burn."""
import living_bays as lb
import production_detail as pd

PACK, ASM = 'ra_galley', lb.GALLEY
PLUMB_BEFORE_THE_SPOUT_M = 0.11


def carcass(f, q, doors):
    """Base unit under the counter: case, plinth, fronts with a bar pull and a thrust latch each."""
    u0, u1, half = q['front_u_m'], q['back_u_m'], q['unit_m']/2-0.004
    under = q['counter_height_m']-q['top_m']
    f.block('cases', 'gal_case', 'base unit', (u0+0.02, u1), (q['plinth_m'], under), (-half, half), q['bevel_m'])
    f.block('cases', 'gasket', 'plinth set back for the feet', (u0+0.07, u1), (0.0, q['plinth_m']), (-half, half))
    f.block('cases', 'gal_top', 'counter', (u0-0.02, u1), (under, q['counter_height_m']), (-half-0.003, half+0.003), q['bevel_m'])
    f.bar('rails', 'gal_steel', 'counter rail: a hold for people and a stop for things', [(u0-0.055, q['counter_height_m']-0.02, -half), (u0-0.055, q['counter_height_m']-0.02, half)], 0.012)
    for side in (-half+0.05, half-0.05):
        f.bar('rails', 'gal_steel', 'rail bracket', [(u0-0.055, q['counter_height_m']-0.02, side), (u0, q['counter_height_m']-0.02, side)], 0.007, 6)
    fronts(f, u0, doors, 'gal_front')


def fronts(f, u0, doors, material):
    for (h0, h1), (d0, d1) in doors:
        f.block('fronts', material, 'latched front', (u0, u0+0.02), (h0, h1), (d0, d1), 0.003)
        middle, wide = (d0+d1)/2, min(0.22, (d1-d0)*0.5)
        f.block('fittings', 'gal_steel', 'pull', (u0-0.022, u0-0.012), (h1-0.055, h1-0.04), (middle-wide/2, middle+wide/2))
        f.block('fittings', 'safety_orange', 'thrust latch', (u0-0.008, u0), (h1-0.03, h1-0.008), (middle-0.025, middle+0.025))


def drawers(q, heights):
    half = q['unit_m']/2-0.012
    return [(h, (-half, half)) for h in heights]


def pair_of_doors(q, height):
    half = q['unit_m']/2-0.012
    return [(height, (-half, -0.004)), (height, (0.004, half))]


def wall_unit(f, q):
    half, (h0, h1), u = q['unit_m']/2-0.004, q['wall_unit_height_m'], q['wall_unit_u_m']
    f.block('cases', 'gal_case', 'wall unit', (u+0.02, q['back_u_m']), (h0, h1), (-half, half), q['bevel_m'])
    f.block('lamps', 'gal_lamp', 'work light', (u+0.06, u+0.10), (h0-0.012, h0), (-half+0.04, half-0.04))
    fronts(f, u, pair_of_doors(q, (h0+0.008, h1-0.008)), 'gal_case')


def tall_store(f, q, words, cold):
    half, u0, top = q['unit_m']/2-0.004, q['front_u_m'], 2.08
    f.block('cases', 'gal_case', 'tall store', (u0+0.02, q['back_u_m']), (q['plinth_m'], top), (-half, half), q['bevel_m'])
    f.block('cases', 'gasket', 'plinth set back for the feet', (u0+0.07, q['back_u_m']), (0.0, q['plinth_m']), (-half, half))
    fronts(f, u0, drawers(q, [(0.10, 0.62), (0.63, 1.20)]) + drawers(q, [(1.21, 2.07)]), 'gal_steel' if cold else 'gal_front')
    f.label('gal_case' if not cold else 'gasket', 'what the store holds', words, u0-0.001, 1.74, 0.0, 0.06)


def bowl(f, family, u, height, side, radius):
    f.turned(family, 'gal_bowl', 'bowl', (u, height, side), [(radius*0.55, 0.0), (radius*0.92, 0.035), (radius, 0.065), (radius*0.95, 0.065), (radius*0.86, 0.036), (radius*0.5, 0.010)])


def sink(f, q):
    top, u = q['counter_height_m'], 1.00
    f.turned('fittings', 'gal_steel', 'basin rim', (u, top-0.002, 0.0), [(0.19, 0.0), (0.19, 0.012), (0.165, 0.012), (0.150, 0.004)], sides=24)
    f.turned('fittings', 'gal_glass', 'basin, drawn as a dark well', (u, top, 0.0), [(0.150, 0.0), (0.150, 0.003)], sides=24)
    f.bar('fittings', 'gal_steel', 'tap', [(1.24, top, 0.0), (1.24, top+0.26, 0.0), (1.20, top+0.30, 0.0), (1.04, top+0.30, 0.0), (1.01, top+0.26, 0.0)], 0.012)
    f.bar('fittings', 'gal_steel', 'lid of the basin, shut before the ring stops', [(0.80, top+0.012, 0.24), (1.20, top+0.012, 0.24)], 0.010)


def cutting_board(f, q):
    top = q['counter_height_m']
    f.block('fittings', 'gal_board', 'cutting board in its tray', (0.76, 1.10), (top, top+0.028), (-0.24, 0.24), 0.003)
    f.block('fittings', 'gal_steel', 'crumb tray', (0.73, 0.76), (top, top+0.016), (-0.26, 0.26))
    for k in range(6):
        f.turned('fittings', 'gal_greens', 'vegetables from the ring farm', (0.86+0.05*(k % 3), top+0.028, 0.06+0.055*(k//3)), [(0.012, 0.0), (0.024, 0.012), (0.022, 0.028), (0.008, 0.036)], sides=8)
    f.block('fittings', 'gasket', 'knife block', (1.20, 1.29), (top, top+0.19), (0.18, 0.30), 0.004)
    for k in range(4):
        f.block('fittings', 'gal_steel', 'knife, held by the block', (1.215+0.018*k, 1.223+0.018*k), (top+0.19, top+0.25), (0.215, 0.265))


def soup_station(f, q):
    """The spout hangs over the plumb mark; the bowl stands where the soup lands."""
    top, u, spout = q['counter_height_m'], q['pour_u_m'], q['spout_height_m']
    lands = lb.falls(f.spec, spout, q['bowl_soup_height_m'])[1]
    f.block('cases', 'gal_steel', 'back plate of the soup station', (q['back_u_m']-0.015, q['back_u_m']), (top, 2.08), (-0.33, 0.33))
    f.turned('cases', 'gal_steel', 'heated soup kettle, lid clamped', (1.10, spout+0.10, 0.0), [(0.13, 0.0), (0.20, 0.05), (0.20, 0.34), (0.17, 0.37), (0.03, 0.385)], sides=24)
    f.bar('cases', 'gal_steel', 'kettle bracket', [(1.10, spout+0.20, 0.0), (q['back_u_m']-0.01, spout+0.20, 0.0)], 0.03)
    f.turned('fittings', 'safety_orange', 'lid clamp', (1.10, spout+0.485, 0.0), [(0.025, 0.0), (0.025, 0.02)], sides=12)
    f.bar('fittings', 'gal_steel', 'spout', [(1.02, spout+0.13, 0.0), (u+0.02, spout+0.09, 0.0), (u, spout+0.05, 0.0), (u, spout, 0.0)], 0.018, 12)
    f.bar('marks', 'wayfinding_blue', 'arm of the plumb line', [(u, spout+0.012, 0.0), (u-PLUMB_BEFORE_THE_SPOUT_M, spout+0.012, 0.0), (u-PLUMB_BEFORE_THE_SPOUT_M, spout, 0.0)], 0.004, 6)
    f.bar('fittings', 'gal_front', 'tap lever', [(1.0, spout+0.15, 0.03), (0.93, spout+0.19, 0.03)], 0.008)
    f.block('fittings', 'gal_board', 'serving board', (u-0.17, u+0.13), (top, top+0.026), (-0.24, 0.16), 0.003)
    f.turned('marks', 'wayfinding_blue', 'straight below the spout', (u-PLUMB_BEFORE_THE_SPOUT_M, top+0.026, 0.0), [(0.022, 0.0), (0.022, 0.002)], sides=16)
    f.bar('marks', 'wayfinding_blue', 'plumb line in front of the spout', [(u-PLUMB_BEFORE_THE_SPOUT_M, spout, 0.0), (u-PLUMB_BEFORE_THE_SPOUT_M, top+0.075, 0.0)], 0.0025, 6)
    f.turned('marks', 'wayfinding_blue', 'plumb bob', (u-PLUMB_BEFORE_THE_SPOUT_M, top+0.028, 0.0), [(0.002, 0.0), (0.011, 0.028), (0.009, 0.045), (0.002, 0.05)], sides=10)
    bowl(f, 'fittings', u, top+0.026, lands, q['bowl_radius_m'])
    f.turned('fittings', 'gal_soup', 'soup in the bowl', (u, top+0.045, lands), [(q['bowl_radius_m']*0.84, 0.0), (q['bowl_radius_m']*0.89, 0.010)], sides=20)
    steps = 10
    path = [(u, *lb.falls(f.spec, spout, q['bowl_soup_height_m'], k/steps)) for k in range(steps+1)]
    f.bar('soup', 'gal_soup', 'soup on its way: straight in space, sideways here', path, 0.0055, 8)
    f.label('wayfinding_blue', 'names the plumb mark', 'DOWN', u-0.171, top+0.013, 0.0, 0.026)


def hob(f, q):
    top = q['counter_height_m']
    f.block('fittings', 'gal_glass', 'hob', (0.76, 1.24), (top, top+0.006), (-0.33, 0.33), 0.002)
    for number, side in enumerate(q['pots_along_m']):
        r, h = q['pot_radius_m'], q['pot_height_m']
        f.turned('fittings', 'gal_steel', 'pot', (0.92, top+0.006, side), [(r*0.94, 0.0), (r, 0.01), (r, h), (r*0.95, h), (r*0.94, h*0.72)], sides=24)
        f.turned('fittings', 'gal_soup' if number else 'gal_greens', 'what is cooking', (0.92, top+0.006+h*0.70, side), [(r*0.95, 0.0), (r*0.95, 0.004)], sides=24)
        for away in (-1, 1):
            f.bar('fittings', 'safety_orange', 'pot clamp', [(0.92+away*(r+0.05), top+0.006, side), (0.92+away*(r+0.05), top+h*0.8, side), (0.92+away*(r-0.004), top+h+0.012, side)], 0.007, 6)
    r, side = q['pot_radius_m'], q['pots_along_m'][1]
    f.bar('fittings', 'gal_board', 'ladle in the soup', [(0.86, top+0.23, side-0.04), (0.94, top+0.10, side+0.02)], 0.007, 6)
    f.block('fronts', 'gal_glass', 'oven window', (q['front_u_m']-0.002, q['front_u_m']), (0.32, 0.62), (-0.24, 0.24))
    f.block('cases', 'gal_steel', 'hood: the ring\'s air is drawn away here', (0.86, q['back_u_m']), (1.70, 1.82), (-0.36, 0.36), q['bevel_m'])
    f.block('cases', 'gal_steel', 'hood duct', (1.08, q['back_u_m']), (1.82, 2.36), (-0.15, 0.15), q['bevel_m'])
    f.block('lamps', 'gal_lamp', 'hood light', (0.96, 1.0), (1.690, 1.70), (-0.28, 0.28))


def bowl_rack(f, q):
    """Twelve bowls in clips on the wall, four in a row: where they are all counted back before the engines start."""
    u = q['back_u_m']
    f.block('cases', 'gal_board', 'bowl rack', (u-0.02, u), (1.12, 2.04), (-0.35, 0.35), 0.003)
    across = 4
    for k in range(q['bowls']):
        row, column = divmod(k, across)
        height, side = 1.28+0.29*row, (column-(across-1)/2)*0.172
        f.turned('fittings', 'gal_bowl', 'bowl in its clip', (u-0.02, height, side), [(0.040, 0.0), (0.040, -0.01), (0.069, -0.045), (0.075, -0.07), (0.071, -0.07), (0.060, -0.04), (0.030, -0.018)][::-1], axis='forward', sides=14)
        f.block('fittings', 'safety_orange', 'bowl clip', (u-0.092, u-0.02), (height+0.078, height+0.086), (side-0.015, side+0.015))
    f.block('fittings', 'gal_steel', 'tray with raised edges', (0.80, 1.20), (q['counter_height_m'], q['counter_height_m']+0.02), (-0.28, 0.28), 0.004)


@pd.builder(ASM)
def elements(s):
    q, units = pd.params(s, PACK), []

    def unit(name, place):
        f = lb.Fitting(s, ASM, f'RA_GAL_{name}', place*q['pitch_m'])
        units.append(f)
        return f

    tall_store(unit('Cold', -4), q, 'COLD', True)
    tall_store(unit('Dry', -3), q, 'DRY', False)
    f = unit('Sink', -2); carcass(f, q, pair_of_doors(q, (0.10, 0.86))); sink(f, q); wall_unit(f, q)
    f = unit('Board', -1); carcass(f, q, drawers(q, [(0.10, 0.48), (0.49, 0.68), (0.69, 0.86)])); cutting_board(f, q); wall_unit(f, q)
    f = unit('Soup', 0); carcass(f, q, drawers(q, [(0.10, 0.48), (0.49, 0.86)])); soup_station(f, q)
    f = unit('Hob', 1); carcass(f, q, drawers(q, [(0.10, 0.22), (0.23, 0.86)])); hob(f, q)
    f = unit('Greens', 2); carcass(f, q, pair_of_doors(q, (0.10, 0.86))); wall_unit(f, q)
    f.block('fittings', 'gal_board', 'tray of herbs, netted', (1.02, 1.28), (q['counter_height_m'], q['counter_height_m']+0.07), (-0.30, 0.30), 0.003)
    for k in range(7):
        f.turned('fittings', 'gal_greens', 'herbs', (1.15, q['counter_height_m']+0.065, -0.24+0.08*k), [(0.03, 0.0), (0.052, 0.06), (0.036, 0.12), (0.004, 0.15 if k % 2 else 0.17)], sides=7)
    f = unit('Bowls', 3); carcass(f, q, drawers(q, [(0.10, 0.48), (0.49, 0.86)])); bowl_rack(f, q)
    tall_store(unit('Waste', 4), q, 'WASTE', False)
    return [e for f in units for e in f.elements()]


def screen(s, made):
    q = pd.params(s, PACK)
    wrong = lb.clear_of_the_bay(s, PACK, made)
    beside = abs(lb.falls(s, q['spout_height_m'], q['bowl_soup_height_m'])[1])
    if beside < 0.05:
        wrong.append(f'the soup lands only {beside:.3f} m beside the plumb mark')
    return wrong


pd.CHECKS[ASM] = screen
