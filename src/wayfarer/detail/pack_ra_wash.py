"""Detail pack ra_wash (issue #388): wash room and laundry at ring A's 345 degree place. The shower's tray is two metres long, because water that
leaves the head lands half a metre to the side. The washers stand at the end away from the berths with their drums' axes along the ship, like the
ring's own, so that the turning ring does not twist them; the walk lets them spin only while the door to the berths is shut."""
import math

import living_bays as lb
import production_detail as pd

PACK, ASM = 'ra_wash', 'RA.WSH'


def machine(f, q, number, foot, washer):
    u0, u1, half = q['front_u_m'], q['back_u_m'], q['washer_width_m']/2-0.006
    top, middle = foot+q['washer_height_m'], foot+q['drum_height_m']
    r = q['drum_radius_m']
    f.block('cases', 'wsh_case', 'washer' if washer else 'dryer', (u0+0.17, u1), (foot+0.02, top), (-half, half), q['bevel_m'])
    for h, d in (((foot+0.02, middle-r-0.03), (-half, half)), ((middle+r+0.03, top), (-half, half)), ((middle-r-0.03, middle+r+0.03), (-half, -r-0.03)), ((middle-r-0.03, middle+r+0.03), (r+0.03, half))):
        f.block('cases', 'wsh_case', 'front of the machine', (u0, u0+0.17), h, d)
    f.turned('fittings', 'wsh_steel', 'ring of the round door', (u0-0.018, middle, 0.0), [(r-0.005, 0.0), (r+0.035, 0.0), (r+0.045, 0.018), (r+0.045, 0.03), (r-0.005, 0.03)], axis='forward', sides=28, ring=True)
    f.block('fittings', 'safety_orange', 'door latch', (u0-0.03, u0), (middle-0.025, middle+0.025), (r+0.035, r+0.07))
    f.block('fittings', 'wsh_dark', 'controls', (u0-0.004, u0), (top-0.12, top-0.04), (-half+0.04, half-0.04))
    f.turned('fittings', 'wsh_lamp', 'running light', (u0-0.010, top-0.08, half-0.08), [(0.012, 0.0), (0.012, 0.007)], axis='forward', sides=10)
    family = f'drum_{number}' if washer else 'fittings'
    f.turned(family, 'wsh_steel', 'drum, its axis along the ship like the ring\'s', (q['drum_u_m']+0.02, middle, 0.0), [(r, 0.0), (r, 0.02)], axis='forward', sides=28)
    for k in range(3):
        a = 2*math.pi*k/3
        place = [(q['drum_u_m'], middle+reach*math.cos(a), reach*math.sin(a)) for reach in (r*0.35, r*0.95)]
        f.bar(family, 'wsh_dark', 'drum paddle', place, 0.016, 6)
    for k in range(4):
        a = 2*math.pi*(k+0.4)/4.5+math.pi/2
        f.turned(family, 'wsh_cloth' if k % 2 else 'wsh_curtain', 'washing', (q['drum_u_m']-0.03, middle+0.11*math.cos(a), 0.11*math.sin(a)), [(0.03, 0.0), (0.062, 0.012), (0.05, 0.04), (0.02, 0.05)], axis='forward', sides=9)


def laundry(s, q):
    fittings = []
    for number, along in enumerate(q['washer_along_m'], 1):
        f = lb.Fitting(s, ASM, f'RA_WSH_Laundry_{number}', along)
        machine(f, q, number, 0.06, True)
        machine(f, q, number, 0.06+q['washer_height_m']+0.02, False)
        f.block('cases', 'gasket', 'springs and dampers between machine and floor', (q['front_u_m']+0.05, q['back_u_m']), (0.0, 0.08), (-0.27, 0.27))
        f.label('wsh_case', 'the laundry rule', 'BERTHS DOOR OPEN: NO SPIN', q['front_u_m']-0.005, 0.06+q['washer_height_m']-0.08, -0.03, 0.028)
        fittings.append(f)
    return fittings


def folding(s, q):
    f = lb.Fitting(s, ASM, 'RA_WSH_Folding', q['folding_along_m'])
    u0, u1, half = q['front_u_m'], q['back_u_m'], q['folding_half_m']
    f.block('cases', 'wsh_board', 'folding counter', (u0-0.02, u1), (0.88, 0.92), (-half, half), q['bevel_m'])
    f.bar('fittings', 'wsh_steel', 'counter rail', [(u0-0.055, 0.90, -half), (u0-0.055, 0.90, half)], 0.012)
    for side in (-half, 0.0, half-0.02):
        f.block('cases', 'wsh_case', 'frame of the hampers', (u0+0.02, u1), (0.0, 0.88), (side, side+0.02))
    for side in (-half/2+0.01, half/2):
        f.block('cases', 'wsh_curtain', 'hamper with a drawn lid', (u0, u1-0.03), (0.08, 0.80), (side-half/2+0.04, side+half/2-0.04), 0.012)
        f.block('fittings', 'safety_orange', 'hamper latch', (u0-0.008, u0), (0.74, 0.765), (side-0.03, side+0.03))
    for k in range(3):
        f.block('fittings', 'wsh_curtain' if k % 2 else 'wsh_cloth', 'folded towels under a strap', (0.92, 1.22), (0.92+0.045*k, 0.96+0.045*k), (0.16, 0.44), 0.010)
    f.block('fittings', 'safety_orange', 'strap', (1.05, 1.08), (0.92, 1.058), (0.155, 0.445))
    across, wide = 4, 2*half/4
    f.block('cases', 'wsh_case', 'rack for twelve laundry bags', (1.10, u1), (1.22, 2.06), (-half, half), q['bevel_m'])
    for k in range(q['bags']):
        row, column = divmod(k, across)
        h, d = 1.25+0.27*row, -half+(column+0.5)*wide
        f.block('fittings', 'wsh_curtain', 'laundry bag, all alike', (1.075, 1.10), (h, h+0.24), (d-wide/2+0.012, d+wide/2-0.012), 0.010)
        f.block('fittings', 'safety_orange', 'bag strap', (1.068, 1.075), (h+0.11, h+0.13), (d-wide/2+0.012, d+wide/2-0.012))
    return f


def basins(s, q):
    fittings = []
    for number, along in enumerate(q['basins_along_m'], 1):
        f = lb.Fitting(s, ASM, f'RA_WSH_Basin_{number}', along)
        u1 = q['back_u_m']
        f.block('cases', 'wsh_case', 'wash stand', (0.86, u1), (0.10, 0.84), (-0.31, 0.31), q['bevel_m'])
        f.block('cases', 'gasket', 'plinth set back for the feet', (0.93, u1), (0.0, 0.10), (-0.31, 0.31))
        f.block('cases', 'wsh_tile', 'top of the wash stand', (0.83, u1), (0.84, 0.87), (-0.335, 0.335), q['bevel_m'])
        f.turned('fittings', 'wsh_case', 'basin', (1.03, 0.868, 0.0), [(0.17, 0.0), (0.17, 0.022), (0.150, 0.022), (0.135, 0.008)], sides=24)
        f.turned('fittings', 'wsh_dark', 'drain with an air draw', (1.03, 0.876, -0.02), [(0.030, 0.0), (0.030, 0.003)], sides=12)
        f.bar('fittings', 'wsh_steel', 'tap', [(1.27, 0.87, 0.0), (1.27, 1.06, 0.0), (1.22, 1.10, 0.0), (1.06, 1.10, 0.0)], 0.012)
        f.block('fittings', 'wsh_mirror', 'mirror', (u1-0.012, u1), (1.24, 1.90), (-0.27, 0.27), 0.003)
        f.block('lamps', 'wsh_lamp', 'mirror light', (u1-0.03, u1), (1.93, 1.96), (-0.27, 0.27))
        f.block('fittings', 'safety_orange', 'latch of the stand', (0.852, 0.86), (0.78, 0.80), (-0.03, 0.03))
        for k in range(6):
            side = (k-2.5)*0.105
            f.block('fittings', 'wsh_cloth' if (k+number) % 2 else 'wsh_curtain', 'hand towel in its loop', (0.842, 0.858), (0.40, 0.70), (side-0.042, side+0.042), 0.003)
        fittings.append(f)
    return fittings


def shower(s, q):
    f = lb.Fitting(s, ASM, 'RA_WSH_Shower', q['shower_along_m'])
    (u0, u1), (a0, a1), tray = q['tray_u_m'], q['tray_along_m'], q['tray_height_m']
    u, head = q['shower_u_m'], q['shower_head_height_m']
    lands = lb.falls(s, head, tray, ring=q['ring'])[1]
    toward_the_drain = math.copysign(1.0, lands)
    f.arc('cases', 'wsh_tray', 'tray two metres long, falling to the drain under the landing mark', (u0, u1), (0.0, tray-0.012), (a0, a1))
    for edge in ((u0, u0+0.03), (u1-0.03, u1)):
        f.arc('cases', 'wsh_tray', 'raised edge of the tray', edge, (0.0, tray+0.03), (a0, a1))
    f.arc('cases', 'wsh_tile', 'tiled wall', (u1-0.012, u1), (tray+0.03, 2.16), (a0, a1))
    for end in ((a0, a0+0.025), (a1-0.025, a1)):
        f.arc('cases', 'wsh_tile', 'screen', (u0, u1), (0.0, 2.16), end)
    f.turned('fittings', 'wsh_steel', 'shower head: the drops leave it almost at rest', (u, head, 0.0), [(0.13, 0.0), (0.13, 0.016), (0.03, 0.045)], sides=24)
    f.bar('fittings', 'wsh_steel', 'shower pipe', [(u, head+0.04, 0.0), (u, head+0.09, 0.0), (u1-0.02, head+0.09, 0.0), (u1-0.02, 1.10, 0.0)], 0.012)
    f.turned('fittings', 'safety_orange', 'mixing valve', (u1-0.05, 1.10, 0.0), [(0.035, 0.0), (0.035, 0.03)], axis='forward', sides=14)
    f.bar('fittings', 'wsh_steel', 'grab bar', [(u1-0.05, h, 0.95*toward_the_drain) for h in (0.75, 1.45)], 0.016)
    for h in (0.75, 1.45):
        f.bar('fittings', 'wsh_steel', 'grab bar foot', [(u1-0.05, h, 0.95*toward_the_drain), (u1-0.012, h, 0.95*toward_the_drain)], 0.012)
    f.turned('marks', 'wayfinding_blue', 'straight below the shower head', (u, tray-0.012, 0.0), [(0.05, 0.0), (0.05, 0.004)], sides=20)
    beneath = lb.Fitting(s, ASM, 'RA_WSH_Drain', q['shower_along_m']+lands)
    beneath.turned('marks', 'wsh_water', 'where the water lands', (u, tray-0.012, 0.0), [(0.155, 0.0), (0.155, 0.003), (0.135, 0.003), (0.135, 0.0)], sides=28)
    beneath.turned('fittings', 'wsh_steel', 'drain that draws water and air', (u, tray-0.012, 0.0), [(0.07, 0.0), (0.07, 0.005)], sides=20)
    f.label('wsh_dark', 'names the two marks on the wall', 'DOWN', u1-0.0125, 0.34, 0.0, 0.075)
    beneath.label('wsh_dark', 'names the two marks on the wall', 'LANDS HERE', u1-0.0125, 0.34, 0.0, 0.075)
    pleats = 9
    for k in range(pleats):
        middle = (0.03*k-0.60)*toward_the_drain
        f.block('fittings', 'wsh_curtain', 'curtain, drawn aside', (u0+0.035+0.03*(k % 2), u0+0.055+0.03*(k % 2)), (0.12, 2.06), (middle-0.017, middle+0.017))
    f.arc('fittings', 'wsh_steel', 'curtain rail', (u0+0.045, u0+0.065), (2.07, 2.09), (a0+0.025, a1-0.025))
    rain(f, q, s)
    return [f, beneath]


def rain(f, q, s, dashes=9):
    head, tray, u = q['shower_head_height_m'], q['tray_height_m'], q['shower_u_m']
    for k in range(13):
        ring, a = (0.0 if k == 0 else 0.055 if k < 5 else 0.105), 2.4*k
        off_u, off_side = ring*math.cos(a), ring*math.sin(a)
        for n in range(dashes):
            start = (n+(k*0.37) % 1.0*0.6+0.1)/dashes
            ends = [lb.falls(s, head, tray, min(1.0, share), q['ring']) for share in (start, start+0.045)]
            f.bar('rain', 'wsh_water', 'water on its way: straight in space, sideways here', [(u+off_u, h, beside+off_side) for h, beside in ends], 0.0035, 5)


@pd.builder(ASM)
def elements(s):
    q = pd.params(s, PACK)
    return [e for f in [*laundry(s, q), folding(s, q), *basins(s, q), *shower(s, q)] for e in f.elements()]


def screen(s, made):
    """In the bay, the water inside its tray, and the laundry at the end away from the berths."""
    q = pd.params(s, PACK)
    wrong = lb.clear_of_the_bay(s, PACK, made)
    lands = q['shower_along_m']+lb.falls(s, q['shower_head_height_m'], q['tray_height_m'], ring=q['ring'])[1]
    if not (q['tray_along_m'][0]+0.30 < lands-0.15 and lands+0.15 < q['tray_along_m'][1]-0.30):
        wrong.append(f'the water lands at {lands:.2f} m, too near the end of its tray')
    if max(q['washer_along_m']) > 0.0:
        wrong.append('a washer stands on the berths\' side of the room')
    return wrong


pd.CHECKS[ASM] = screen
