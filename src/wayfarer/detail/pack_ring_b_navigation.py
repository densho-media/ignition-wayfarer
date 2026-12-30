"""Detail pack ring_b_navigation (docs/MODULES.md): the navigation room of ring B.

RB.NAV.CHART holds the round chart table, RB.NAV.WATCH two seats before the view ahead. A web frame stands between the bays, so everything on the forward wall
runs on at the same height in both, and on both sides of the frame stands the same blue wall: the wooden ledge, the blue band and the orange course line, which starts at the chart
and ends in the view ahead. Table and view are bare glass with engraved circles; the walk draws the live chart and sky on them.
Owned with data/detail/ring_b_navigation.toml.
"""
import math

import production_detail as pd
import ring_rooms

PACK = 'ring_b_navigation'
CHART, WATCH = 'RB.NAV.CHART', 'RB.NAV.WATCH'


def params(s, room_name):
    q = pd.params(s, PACK)
    return dict(q[room_name], bay=q['bay'], shared=q['shared'])


def room_for(s, assembly, q, function):
    return ring_rooms.Room(s, assembly, q['bay'], *q['along_m'], function)


def shared_wall(room, q, toward_frame, ledge_gaps=()):
    """The lines both bays share; toward_frame is the sign of the end where the other bay follows."""
    w, wall = q['shared'], q['bay']['forward_u_m']-0.0125
    a0, a1 = q['along_m'][0]+0.015, q['along_m'][1]-0.015
    h, (u0, u1) = w['ledge_height_m'], w['ledge_u_m']
    room.add('Ledge', 'top', 'nav_wood', room.block((u0, u1), (h-0.035, h), (a0, a1)), room.block((u0-0.012, u0), (h-0.055, h+0.012), (a0, a1)))
    lockers, cursor = [], a0
    for first, last in [*ledge_gaps, (a1, a1)]:
        if first-cursor > 0.3:
            lockers.append((cursor, first))
        cursor = last
    room.add('Ledge', 'lockers', 'panel_inhabited', *[room.block((u0+0.05, u1-0.01), (0.10, h-0.04), span) for span in lockers])
    count = [max(1, round((b-a)/0.62)) for a, b in lockers]
    doors = [(a+(b-a)*k/n+0.008, a+(b-a)*(k+1)/n-0.008) for (a, b), n in zip(lockers, count) for k in range(n)]
    room.add('Ledge', 'doors', 'nav_blue', *[room.block((u0+0.034, u0+0.05), (0.13, h-0.07), span) for span in doors])
    room.add('Ledge', 'latches', 'nav_brass', *[room.block((u0+0.016, u0+0.034), (h-0.135, h-0.110), ((a+b)/2-0.06, (a+b)/2+0.06)) for a, b in doors])
    feet = [a0+0.25+(a1-a0-0.5)*k/4 for k in range(5)]
    room.add('Ledge', 'feet', 'frame_structural', *[room.block((1.03, 1.27), (0.0, 0.10), (a-0.03, a+0.03)) for a in feet], *[room.block((u1-0.02, 1.36), (0.47, 0.53), (a-0.03, a+0.03)) for a in feet])
    room.add('Ledge', 'lugs', 'safety_orange', *[lug for a in feet for lug in (room.fixing(1.06, 0.0, a), room.fixing(1.39, 0.50, a, True))])
    end = a1 if toward_frame > 0 else a0
    corner = (end-0.012, end) if toward_frame > 0 else (end, end+0.012)
    depth = (-0.17, wall)
    low, high = w['band_height_m']
    plate = w['name_plate_half_m']
    room.add('Band', 'band', 'nav_blue', *[room.block((wall-0.012, wall), (low, high), span) for span in ((a0, -plate), (plate, a1))])
    room.add('Portal', 'panel', 'nav_blue', room.block(depth, (0.13, high), corner))
    line = w['course_height_m']
    corner = (corner[0]-0.004, corner[1]) if toward_frame > 0 else (corner[0], corner[1]+0.004)
    room.add('Course_Line', 'corner', 'nav_course', room.block(depth, (line-0.014, line+0.014), corner))
    return a0, a1, wall, corner


def chart(s):
    q = params(s, 'chart')
    room = room_for(s, CHART, q, 'chart table of the navigation room: people stand round it and hold on to its rim, under spin and under thrust')
    a, u, r, h, line = q['table_at_m'], q['table_u_m'], q['table_radius_m'], q['table_height_m'], q['shared']['course_height_m']
    a0, a1, wall, _ = shared_wall(room, q, +1, ledge_gaps=[(a-0.80, a+0.80)])
    middle = (u, 0.0, 0.0)
    room.add('Chart_Table', 'top', 'nav_wood', room.turned(a, middle, 'h', [(r-0.05, h-0.075), (r, h-0.055), (r, h-0.015), (r-0.012, h)], 40))
    room.add('Chart_Surface', 'glass', 'nav_glass', room.turned(a, middle, 'h', [(r-0.065, h-0.001), (r-0.065, h+0.004)], 40))
    room.add('Chart_Table', 'orbits', 'nav_orbit', *[room.hoop(a, (u, h+0.004, 0.0), 'h', orbit, 0.0022, 36, 4) for orbit in q['orbit_radii_m']])
    room.add('Chart_Table', 'sun', 'nav_course', room.turned(a, middle, 'h', [(0.030, h+0.003), (0.024, h+0.012)], 16))
    room.add('Chart_Table', 'column', 'panel_machinery', room.turned(a, middle, 'h', [(0.30, 0.05), (0.17, 0.16), (0.15, 0.62), (0.34, h-0.08)], 24))
    room.add('Chart_Table', 'rail', 'nav_brass', room.hoop(a, (u, h-0.09, 0.0), 'h', r+0.055, 0.017, 40, 8),
             *[pd.rod(room.beside(a, u+(r-0.05)*math.cos(t), h-0.06, (r-0.05)*math.sin(t)), room.beside(a, u+(r+0.055)*math.cos(t), h-0.09, (r+0.055)*math.sin(t)), 0.011, 6) for t in [math.tau*k/8 for k in range(8)]])
    room.add('Chart_Table', 'foot_ring', 'nav_brass', room.hoop(a, (u, 0.17, 0.0), 'h', 0.42, 0.014, 32, 6))
    room.add('Chart_Table', 'feet', 'frame_structural', *[room.block((0.085, 1.10), (0.0, 0.055), (a+d-0.04, a+d+0.04)) for d in (-0.24, 0.24)],
             *[pd.rod(room.beside(a, u+0.20*math.cos(t), 0.12, 0.20*math.sin(t)), room.beside(a, u+0.42*math.cos(t), 0.17, 0.42*math.sin(t)), 0.012, 6) for t in [math.tau*k/6 for k in range(6)]])
    room.add('Chart_Table', 'lugs', 'safety_orange', *[room.fixing(at_u, 0.0, a+d) for at_u in (0.125, 1.06) for d in (-0.24, 0.24)])
    room.add('Chart_Table', 'lamp', 'nav_lamp', room.turned(a, middle, 'h', [(0.30, 2.335), (0.30, 2.350)], 28))
    room.add('Chart_Table', 'lamp_shade', 'nav_blue', room.turned(a, middle, 'h', [(0.34, 2.350), (0.30, 2.40)], 28))
    room.add('Course_Line', 'wall', 'nav_course', room.block((wall-0.008, wall), (line-0.014, line+0.014), (a, a1)), room.turned(a, (0.0, line, 0.0), 'u', [(0.05, wall-0.012), (0.05, wall)], 20))
    picture_a = a-2.10
    room.add('Sky_Panel', 'panel', 'nav_blue', room.block((wall-0.012, wall), (1.20, 1.88), (picture_a-0.95, picture_a+0.95)))
    room.add('Sky_Panel', 'rings', 'nav_orbit', *[room.hoop(picture_a, (wall-0.014, 1.54, 0.0), 'u', radius, 0.004, 32, 4) for radius in (0.12, 0.21, 0.30)])
    room.add('Sky_Panel', 'stars', 'nav_star', *[room.turned(picture_a, (0.0, 1.54+dh, da), 'u', [(size, wall-0.016), (size, wall-0.010)], 6) for dh, da, size in STARS])
    return room


STARS = [(0.22, -0.78, 0.011), (0.05, -0.66, 0.007), (-0.18, -0.80, 0.008), (-0.24, -0.52, 0.012), (0.26, -0.44, 0.007), (0.12, 0.47, 0.009), (-0.10, 0.60, 0.013), (0.25, 0.68, 0.008),
         (-0.25, 0.80, 0.007), (0.02, 0.84, 0.010)]


def watch_seat(room, a, u):
    """A seat facing the bow: under spin it carries from below, under thrust from behind."""
    cushion = [room.slab(a, (u+0.02, 0.50, 0.0), (0.44, 0.08, 0.46), 4), room.slab(a, (u-0.235, 0.86, 0.0), (0.075, 0.66, 0.44), 8), room.slab(a, (u-0.300, 1.30, 0.0), (0.075, 0.18, 0.26), 8)]
    room.add('Watch_Seats', f'cushions_{a:+.0f}', 'nav_cushion', *cushion, bevel=0.02)
    room.add('Watch_Seats', f'shell_{a:+.0f}', 'nav_wood', room.slab(a, (u-0.285, 0.92, 0.0), (0.02, 0.86, 0.48), 8), room.slab(a, (u+0.0, 0.445, 0.0), (0.46, 0.02, 0.48), 4))
    room.add('Watch_Seats', f'straps_{a:+.0f}', 'nav_strap', *[room.slab(a, (u-0.193, 0.86, side), (0.012, 0.66, 0.045), 8) for side in (-0.11, 0.11)], room.slab(a, (u+0.05, 0.545, 0.0), (0.05, 0.012, 0.47), 4))
    room.add('Watch_Seats', f'base_{a:+.0f}', 'panel_machinery', room.turned(a, (u, 0.0, 0.0), 'h', [(0.17, 0.05), (0.07, 0.10), (0.07, 0.43)], 14), room.block((0.075, 0.50), (0.0, 0.05), (a-0.17, a+0.17)))
    room.add('Watch_Seats', f'lugs_{a:+.0f}', 'safety_orange', *[room.fixing(0.125, 0.0, a+d) for d in (-0.22, 0.22)])


def watch(s):
    q = params(s, 'watch')
    room = room_for(s, WATCH, q, 'watch of the navigation room: two seats before the view ahead')
    a, h, r, line = q['view_at_m'], q['view_height_m'], q['view_radius_m'], q['shared']['course_height_m']
    a0, a1, wall, _ = shared_wall(room, q, -1, ledge_gaps=[(a-1.15, a+1.15)])
    room.add('View_Ahead', 'glass', 'nav_glass', room.turned(a, (0.0, h, 0.0), 'u', [(r-0.03, wall-0.016), (r-0.03, wall-0.002)], 44))
    room.add('View_Ahead_Rim', 'rim', 'nav_brass', room.hoop(a, (wall-0.012, h, 0.0), 'u', r, 0.024, 44, 6))
    reach = math.sqrt(r*r-(h-line)**2)
    room.add('Course_Line', 'wall', 'nav_course', room.block((wall-0.008, wall), (line-0.014, line+0.014), (a0, a-reach-0.03)))
    ledge_h = q['shared']['ledge_height_m']
    room.add('Watch_Console', 'desk', 'panel_machinery', room.slab(a, (0.90, ledge_h+0.045, 0.0), (0.30, 0.05, 2.16), 12), bevel=0.01)
    room.add('Watch_Console', 'glass', 'nav_glass', *[room.slab(a, (0.895, ledge_h+0.074, side), (0.21, 0.008, 0.52), 12) for side in (-0.66, 0.0, 0.66)])
    marks = [room.slab(a, (0.895-0.05+0.045*k, ledge_h+0.0795+0.0095*(k-1), side), (0.006, 0.003, 0.40-0.10*k), 12) for side in (-0.66, 0.66) for k in range(3)]
    room.add('Watch_Console', 'marks', 'nav_orbit', *marks)
    room.add('Watch_Console', 'hold', 'nav_brass', room.rod([(0.72, ledge_h-0.02, a-1.04), (0.72, ledge_h-0.02, a+1.04)], 0.015, 8), *[room.rod([(0.72, ledge_h-0.02, a+d), (0.80, ledge_h+0.01, a+d)], 0.010, 6) for d in (-1.0, 0.0, 1.0)])
    room.add('Watch_Console', 'legs', 'frame_structural', *[room.block((0.98, 1.05), (0.04, ledge_h-0.04), (a+d-0.03, a+d+0.03)) for d in (-1.0, 0.0, 1.0)])
    for seat_a in q['seats_at_m']:
        watch_seat(room, a+seat_a, q['seat_u_m'])
    return room


for _assembly, _name, _furnish in ((CHART, 'chart', chart), (WATCH, 'watch', watch)):
    pd.builder(_assembly)(lambda s, furnish=_furnish: furnish(s).elements)
    pd.CHECKS[_assembly] = lambda s, elements, name=_name, furnish=_furnish: ring_rooms.failures(s, furnish(s), params(s, name))
