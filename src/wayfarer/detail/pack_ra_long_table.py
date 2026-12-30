"""Detail pack ra_long_table (issue #388): twelve seats at ring A's 330 degree place. The table is six cradles, each a piece of table top with two
seats and foot rests, hung on two trunnions about its own line round the ring. Under spin each stands square to its own piece of floor, so the
table bends with the ring and every bowl is level. When the ring stops and the engines burn, down is the bay's shut front: each cradle turns a
quarter, and the six tops line up in one flat plane. Two lines on the wall show the difference: one keeps its height over the floor, one is straight."""
import math

import living_bays as lb
import production_detail as pd

PACK, ASM = 'ra_long_table', lb.TABLE


def cradle(s, q, number, along):
    f = lb.Fitting(s, ASM, f'RA_TBL_Cradle_{number}', along)
    family, (pu, ph) = f'cradle_{number}', lb.pivot(q)
    half, reach = q['top_length_m']/2, q['top_half_width_m']
    h0, h1 = q['top_height_m']
    f.block(family, 'tbl_wood', 'table top', (pu-reach, pu+reach), (h0, h1), (-half, half), q['bevel_m'])
    for side in (-1, 1):
        f.block(family, 'tbl_frame', 'raised edge', (pu+side*(reach+0.006)-0.006, pu+side*(reach+0.006)+0.006), (h0-0.005, h1+0.012), (-half, half))
    f.bar(family, 'tbl_frame', 'spine between the trunnions', [(pu, ph, -half-0.012), (pu, ph, half+0.012)], 0.024, 12)
    for side in (-0.30, 0.30):
        for toward in (-1, 1):
            f.bar(family, 'tbl_frame', 'arm to the seat', [(pu, ph, side*0.7), (pu+toward*0.24, 0.40, side*0.7), (pu+toward*0.46, q['seat_height_m']-0.05, side*0.45)], 0.014)
            f.bar(family, 'tbl_frame', 'arm to the foot rest', [(pu+toward*0.24, 0.40, side*0.7), (pu+toward*0.20, 0.10, side*0.7)], 0.012)
    for toward in (-1, 1):
        seat = pu+toward*q['seat_from_pivot_m']
        f.block(family, 'tbl_seat', 'seat, folds up when empty', (seat-0.14, seat+0.14), (q['seat_height_m']-0.045, q['seat_height_m']), (-0.20, 0.20), 0.012)
        f.bar(family, 'tbl_frame', 'back rest post', [(pu+toward*0.605, q['seat_height_m']-0.02, 0.0), (pu+toward*0.630, 0.78, 0.0)], 0.013)
        f.block(family, 'tbl_seat', 'back rest', (pu+toward*0.630-0.014, pu+toward*0.630+0.014), (0.70, 0.88), (-0.18, 0.18), 0.006)
        f.bar(family, 'tbl_frame', 'foot rest', [(pu+toward*0.20, 0.10, -0.25), (pu+toward*0.20, 0.10, 0.25)], 0.014)
        f.block(family, 'safety_orange', 'lap belt, both ways of down', (seat-0.145, seat-0.115), (q['seat_height_m'], q['seat_height_m']+0.004), (-0.19, 0.19))
        f.turned(family, 'gasket', 'magnet ring that holds the bowl', (pu+toward*0.15, h1, 0.0), [(0.052, 0.0), (0.052, 0.002)], sides=16)
        bowls = f'bowls_{number}'
        r = q['bowl_radius_m']
        f.turned(bowls, 'tbl_bowl', 'bowl', (pu+toward*0.15, h1+0.002, 0.0), [(r*0.55, 0.0), (r*0.92, 0.035), (r, 0.065), (r*0.95, 0.065), (r*0.86, 0.036), (r*0.5, 0.010)], sides=16)
        f.turned(bowls, 'tbl_soup', 'soup, level where it stands', (pu+toward*0.15, h1+0.04, 0.0), [(r*0.86, 0.0), (r*0.89, 0.008)], sides=16)
        f.bar(bowls, 'tbl_frame', 'spoon in its clip', [(pu+toward*0.15-0.05, h1+0.006, toward*0.12), (pu+toward*0.15+0.08, h1+0.006, toward*0.12)], 0.004, 6)
    return f


def post(s, q, number, along):
    f = lb.Fitting(s, ASM, f'RA_TBL_Post_{number}', along)
    (pu, ph), half = lb.pivot(q), q['post_m']/2
    f.block('posts', 'tbl_frame', 'post that carries two trunnions', (pu-0.05, pu+0.05), (0.012, ph), (-half+0.006, half-0.006), q['bevel_m'])
    f.block('posts', 'tbl_frame', 'foot bolted to the bay\'s deck track', (pu-0.13, pu+0.13), (0.0, 0.012), (-0.05, 0.05), 0.003)
    f.turned('posts', 'tbl_frame', 'trunnion housing with the turning gear', (pu, ph, -half), [(0.085, 0.0), (0.085, q['post_m'])], axis='side', sides=20)
    f.block('posts', 'safety_orange', 'lock pin: in at spin, in at thrust', (pu-0.012, pu+0.012), (ph+q['lock_radius_m']-0.03, ph+q['lock_radius_m']-0.006), (-half-0.003, half+0.003))
    return f


def two_lines(s, q):
    """On the forward wall: what is level here, and what is straight."""
    r, u, h = lb.floor_radius_m(s), q['wall_u_m'], q['line_height_m']
    half = q['clear_length_m']/2-0.10
    f = lb.Fitting(s, ASM, 'RA_TBL_Wall', 0.0)
    pitch = 0.58
    for k in range(-5, 6):
        f.arc('wall', 'tbl_felt' if k % 2 else 'tbl_felt_light', 'felt that swallows the noise of twelve people', (u-0.014, u-0.002), (1.10, 2.10), (k*pitch-pitch/2+0.008, k*pitch+pitch/2-0.008), 0.6)
    f.arc('lines', 'tbl_level', 'level: the same height over the floor all along', (u-0.022, u-0.014), (h-0.008, h+0.008), (-half, half), 0.35)
    f.bar('lines', 'tbl_straight', 'straight: a stretched wire, nearer the floor at both ends', [(u-0.020, h, -half*0.97), (u-0.020, h, half*0.97)], 0.006, 6)
    f.label('tbl_level', 'names the line', 'LEVEL', u-0.0225, h+0.075, 1.75, 0.07)
    f.label('tbl_straight', 'names the line', 'STRAIGHT', u-0.0225, h-0.135, 1.75, 0.07)
    return f


@pd.builder(ASM)
def elements(s):
    q = pd.params(s, PACK)
    stations, pitch = lb.cradle_stations(q), q['cradle_pitch_m']
    posts = sorted({round(x+side*pitch/2, 6) for x in stations for side in (-1, 1)})
    fittings = [cradle(s, q, k, x) for k, x in enumerate(stations, 1)]+[post(s, q, k, x) for k, x in enumerate(posts, 1)]+[two_lines(s, q)]
    return [e for f in fittings for e in f.elements()]


def screen(s, made):
    """In the bay under spin, and every cradle clear of floor, front and wall through its whole quarter turn."""
    q, r = pd.params(s, PACK), lb.floor_radius_m(s)
    wrong = lb.clear_of_the_bay(s, PACK, made)
    if len(lb.seats(s)) != s['crew']['rated_occupancy']['value']:
        wrong.append(f"{len(lb.seats(s))} seats for {s['crew']['rated_occupancy']['value']} people")
    pu, ph = lb.pivot(q)
    for e in made:
        if e['family'].startswith('cradle_'):
            along = lb.cradle_stations(q)[int(e['family'].rsplit('_', 1)[1])-1]
            down = lb.down_at(along, r)
            foot = lb.in_bay(r, 0.0, 0.0, along)
            farthest = max(math.hypot(x-pu, -((y-foot[1])*down[1]+(z-foot[2])*down[2])-ph) for x, y, z in e['vs'])
            if farthest > q['swing_m']:
                wrong.append(f"{e['name']}: swings {farthest:.3f} m wide, {q['swing_m']} m are free")
    if ph < q['swing_m'] or pu-q['swing_m'] < -0.20 or pu+q['swing_m'] > 1.34:
        wrong.append('a cradle would touch the floor, the shut front or the grab rail as it turns')
    return wrong


pd.CHECKS[ASM] = screen
