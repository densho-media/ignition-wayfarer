"""Detail pack ra_clinic (docs/MODULES.md): RA90.CLINIC, the clinic in the bay at 90 degrees of ring A (issue #400).

Built in the bay frame by room_frame. The visitor steps through the scanner along the ring and finds a life-size figure on the back wall. Its seven
layers are the seven Burnmods, each in a family of its own (`Mod_Breath` to `Mod_Neural`), so that the walk can light one alone or all as one body;
they are fiction. The treatment bed holds its patient towards the deck, towards the aft wall and without weight. Owned with data/detail/ra_clinic.toml.
"""
import math

import production_detail as pd
import room_frame

PACK, ASM = 'ra_clinic', 'RA90.CLINIC'
MIRROR = (-1.0, 1.0)


def furnish(s):
    room = room_frame.Room(s, ASM, 'RAC', pd.params(s, PACK))
    _scanner(room)
    _figure(room)
    _bed(room)
    _lamp_and_screen(room)
    _cabinet(room)
    return room


def _scanner(room):
    q = room.params
    half, high = q['scanner_clear_m'][0]/2, q['scanner_clear_m'][1]
    deep, frame, corner = q['scanner_deep_m']/2, q['scanner_frame_m'], 0.055
    gate = room.stand(q['scanner_u_m'], q['scanner_a_m'], 90.0)
    outer, top = half+frame, high+frame
    legs = [gate.slab([(side*half, -0.006), (side*outer, -0.006), (side*outer, top-corner), (side*half, high-corner)], (-deep, deep)) for side in MIRROR]
    lintel = [gate.slab([(-half, high-corner), (-outer, top-corner), (-outer+corner, top), (outer-corner, top), (outer, top-corner), (half, high-corner), (half-corner, high), (-half+corner, high)], (-deep, deep))]
    room.add('Scanner', 'Scanner_Gate', 'rac_white', 'walk-through scanner', legs+lintel, stops='each')
    lines = []
    for z in (-deep*0.45, deep*0.45):
        lines += [gate.box(tuple(sorted((side*half, side*(half-0.008)))), (0.05, high-corner), (z-0.012, z+0.012)) for side in MIRROR]
        lines += [gate.box((-half+corner, half-corner), (high-0.008, high), (z-0.012, z+0.012))]
    room.add('Scanner', 'Scanner_Lines', 'rac_scan', 'lines of light that pass over the body', lines)
    room.add('Scanner', 'Scanner_Feet', 'rac_frame', 'deck clamps of the scanner', [gate.box((side*(half+frame/2)-0.05, side*(half+frame/2)+0.05), (-0.006, 0.07), (-deep-0.03, deep+0.03)) for side in MIRROR])


def _ellipse(x, h, wide, tall, steps=12):
    return [(x+wide*math.cos(math.tau*k/steps), h+tall*math.sin(math.tau*k/steps)) for k in range(steps)]


def _limb(points):
    """A tapered outline round a line of (x, h, half width)."""
    left, right = [], []
    for i, (x, h, wide) in enumerate(points):
        before, after = points[max(0, i-1)], points[min(len(points)-1, i+1)]
        dx, dh = after[0]-before[0], after[1]-before[1]
        long = math.hypot(dx, dh)
        left.append((x-dh/long*wide, h+dx/long*wide))
        right.append((x+dh/long*wide, h-dx/long*wide))
    return left+right[::-1]


ARM = ((0.175, 1.40), (0.255, 1.13), (0.300, 0.86))
LEG = ((0.085, 0.92), (0.105, 0.50), (0.115, 0.06))


def _figure(room):
    q = room.params
    wide, tall = q['figure_board_m'][0]/2, q['figure_board_m'][1]
    face, foot = 1.27, 0.20
    board = room.stand(face, q['figure_a_m'], h=0.08)
    figure = room.stand(face, q['figure_a_m'], h=foot)
    back = q['room_u_m'][1]-face
    room.add('Figure', 'Figure_Board', 'rac_dark', 'board of the figure', board.box((-wide, wide), (0.0, tall), (0.0, 0.035)), stops='whole')
    room.add('Figure', 'Figure_Mounts', 'rac_frame', 'mounts of the board on the wall tracks', [board.box((x-0.03, x+0.03), (h, h+0.06), (0.03, back-0.001)) for x in (-0.36, 0.36) for h in (0.39, 1.79)])
    skin = lambda thick: (-thick, 0.0)
    torso = [(-0.07, 1.46), (-0.19, 1.42), (-0.175, 1.20), (-0.14, 1.04), (-0.165, 0.88), (-0.02, 0.84), (0.02, 0.84), (0.165, 0.88), (0.14, 1.04), (0.175, 1.20), (0.19, 1.42), (0.07, 1.46)]
    body = [figure.slab(torso, skin(0.0060)), figure.slab(_ellipse(0.0, 1.62, 0.085, 0.112), skin(0.0060)), figure.box((-0.045, 0.045), (1.44, 1.53), skin(0.0050))]
    for side in MIRROR:
        body.append(figure.slab(_limb([(side*0.170, 1.42, 0.055), (side*0.255, 1.13, 0.042), (side*0.300, 0.86, 0.030), (side*0.318, 0.72, 0.034)]), skin(0.0045)))
        body.append(figure.slab(_limb([(side*0.085, 0.93, 0.085), (side*0.105, 0.50, 0.055), (side*0.115, 0.08, 0.040)]), skin(0.0040)))
        body.append(figure.box((side*0.13-0.055, side*0.13+0.055), (0.03, 0.085), skin(0.0050)))
    room.add('Figure', 'Figure_Body', 'rac_body', 'a body, life-size', body, True)
    _layers(room, figure)
    title = room.stand(face, q['figure_a_m'], h=0.08)
    room.write('Figure', 'Figure_Title', 'rac_mark', 'SEVEN MODS, ONE BODY', title, (0.0, tall-0.07, -0.002), 0.062)


def _layers(room, figure):
    front = lambda depth, thick=0.006: (-depth-thick, -depth)
    line = lambda points, depth, radius: figure.tube([(x, h, -depth) for x, h in points], radius, 5)

    def layer(name, material, what, solids):
        room.add(f'Mod_{name}', f'Mod_{name}', material, f'{what} (fiction)', solids, True)

    bones = [figure.box((-0.014, 0.014), (0.96+0.045*k, 0.99+0.045*k), front(0.004)) for k in range(11)]
    bones += [figure.hoop((0.0, 1.20+0.055*k, -0.007), 0.135-0.008*k, 0.122-0.008*k, 0.006, 'z', 20, sweep) for k in range(4) for sweep in ((15, 75), (105, 165))]
    bones += [figure.slab([(side*0.02, 0.93), (side*0.13, 0.99), (side*0.12, 0.92), (side*0.03, 0.87)], front(0.004)) for side in MIRROR]
    for side in MIRROR:
        for limb, radius in ((ARM, 0.009), (LEG, 0.013)):
            bones += line([(side*x, h) for x, h in limb], 0.012, radius)
    layer('Bone', 'rac_bone', 'Bone: denser bone, thicker discs', bones)

    lungs = [figure.slab([(side*x, h) for x, h in ((0.022, 1.40), (0.060, 1.425), (0.105, 1.36), (0.130, 1.22), (0.115, 1.165), (0.040, 1.19), (0.026, 1.28))], front(0.013, 0.009)) for side in MIRROR]
    lungs += line([(0.0, 1.50), (0.0, 1.40)], 0.016, 0.010)
    layer('Breath', 'rac_breath', 'Breath: a lung of many small stiff rooms', lungs)

    heart = [(-0.015, 1.30), (-0.030, 1.318), (-0.052, 1.312), (-0.066, 1.285), (-0.058, 1.245), (-0.030, 1.205), (0.000, 1.235), (0.008, 1.275)]
    layer('Heart', 'rac_heart', 'Burn Heart: a stronger left chamber', [figure.slab(heart, front(0.024, 0.016))])

    vessels = line([(0.0, 1.32), (0.0, 0.95)], 0.018, 0.007)
    for side in MIRROR:
        vessels += line([(0.0, 1.32), (side*0.030, 1.46), (side*0.040, 1.58)], 0.018, 0.005)
        vessels += line([(0.0, 1.36), (side*0.15, 1.39), (side*0.235, 1.13), (side*0.282, 0.86)], 0.018, 0.0045)
        vessels += line([(0.0, 0.95), (side*0.065, 0.86), (side*0.080, 0.50), (side*0.098, 0.10)], 0.018, 0.0055)
    layer('Vessels', 'rac_vessels', 'Vascular Flow: vessels that squeeze in waves', vessels)

    web = []
    for k in range(5):
        h = 0.90+0.065*k
        half = 0.125+0.008*abs(k-2)
        web += line([(-half, h), (half, h+0.13)], 0.022, 0.0025) + line([(half, h), (-half, h+0.13)], 0.022, 0.0025)
    layer('Web', 'rac_web', 'The Web: a net that hangs the organs on the bones', web)

    muscles = [figure.slab(_limb([(side*x0, h0, 0.008), (side*(x0+x1)/2, (h0+h1)/2, wide), (side*x1, h1, 0.008)]), front(0.006, 0.010))
               for side in MIRROR for x0, h0, x1, h1, wide in ((0.128, 0.86, 0.135, 0.54, 0.034), (0.128, 0.46, 0.130, 0.16, 0.026), (0.205, 1.36, 0.270, 1.16, 0.022))]
    layer('Blood', 'rac_blood', 'Deep Blood: oxygen kept in the muscles', muscles)

    nerve = [figure.slab(_ellipse(0.0, 1.650, 0.056, 0.052), front(0.008, 0.012)), figure.hoop((0.0, 1.63, -0.009), 0.112, 0.098, 0.010, 'z', 22, (-35, 215))]
    nerve += line([(0.0, 1.60), (0.0, 1.00)], 0.012, 0.004)
    layer('Neural', 'rac_nerve', 'Neural Cradle: a cushion for the brain', nerve)


def _bed(room):
    q = room.params
    long, deep, top = q['bed_m'][0]/2, q['bed_m'][1]/2, q['bed_top_m']
    bed = room.stand(q['bed_u_m'], q['bed_a_m'])
    room.add('Bed', 'Bed_Foot', 'rac_frame', 'foot of the treatment bed, clamped to the deck tracks',
             [bed.box((-0.62, 0.62), (-0.012, 0.06), (-0.24, 0.24)), bed.box((-0.34, 0.34), (0.06, top-0.12), (-0.15, 0.15))])
    room.add('Bed', 'Bed_Frame', 'rac_white', 'treatment bed', bed.box((-long, long), (top-0.12, top-0.05), (-deep, deep)), stops='whole')
    room.add('Bed', 'Bed_Pads', 'rac_pad', 'three pads and a head rest', [bed.box(x, (top-0.05, top+0.05), (-deep+0.02, deep-0.02)) for x in ((-long+0.02, -0.36), (-0.34, 0.30), (0.32, long-0.02))]
             + [bed.box((long-0.36, long-0.06), (top+0.05, top+0.11), (-0.17, 0.17))], True, 0.012)
    room.add('Bed', 'Bed_Lee_Boards', 'rac_white', 'side boards: under thrust the aft wall is down and they carry the patient',
             [bed.slab([(-0.52, top-0.10), (0.62, top-0.10), (0.56, top+0.22), (-0.46, top+0.22)], z) for z in ((-deep-0.022, -deep), (deep, deep+0.022))])
    room.add('Bed', 'Bed_Straps', 'rac_strap', 'straps for thrust and for the time without spin', [bed.box((x-0.035, x+0.035), (top+0.050, top+0.056), (-deep-0.001, deep+0.001)) for x in (-0.66, -0.12, 0.40)])


def _lamp_and_screen(room):
    q = room.params
    bed = room.stand(q['bed_u_m'], q['bed_a_m'])
    high = q['room_high_m']
    room.add('Lamp', 'Lamp_Arm', 'rac_frame', 'arm of the treatment lamp', bed.tube([(0.55, high+0.004, 0.10), (0.55, high-0.09, 0.10), (0.12, high-0.10, 0.0), (0.12, high-0.17, 0.0)], 0.020, 6))
    room.add('Lamp', 'Lamp_Head', 'rac_white', 'treatment lamp', bed.rod((0.12, high-0.22, 0.0), (0.12, high-0.165, 0.0), 0.21, 20))
    room.add('Lamp', 'Lamp_Light', 'rac_lamp', 'light of the treatment lamp', bed.rod((0.12, high-0.226, 0.0), (0.12, high-0.219, 0.0), 0.17, 20))
    back = q['room_u_m'][1]
    screen = room.stand(back-0.052, q['bed_a_m'], h=1.36)
    room.add('Screen', 'Screen', 'rac_dark', 'screen over the bed (picture only)', screen.box((-0.42, 0.42), (0.0, 0.46), (0.0, 0.050)))
    beat = [(-0.36, 0.0), (-0.20, 0.0), (-0.16, 0.03), (-0.12, 0.0), (-0.09, -0.03), (-0.06, 0.15), (-0.03, -0.05), (0.0, 0.0), (0.06, 0.0), (0.11, 0.04), (0.16, 0.0), (0.36, 0.0)]
    room.add('Screen', 'Screen_Heart', 'rac_heart', 'a heart curve (picture only)', screen.tube([(-x, 0.27+h, -0.002) for x, h in beat], 0.004, 4), True)
    room.add('Screen', 'Screen_Breath', 'rac_breath', 'a breath curve (picture only)', screen.tube([(-0.36+0.06*k, 0.11+0.045*math.sin(k*0.9), -0.002) for k in range(13)], 0.004, 4), True)


def _cabinet(room):
    q = room.params
    (first, last), high = q['cabinet_a_m'], 2.05
    box = room.stand(0.82, (first+last)/2)
    half = (last-first)/2-0.09
    room.add('Cabinet', 'Cabinet', 'rac_white', 'medicine cabinet', box.box((-half, half), (-0.006, high), (0.0, 0.48)), stops='whole')
    fronts = [(0.10+0.24*k, 0.32+0.24*k) for k in range(4)]+[(1.08, 1.98)]
    room.add('Cabinet', 'Cabinet_Fronts', 'rac_frame', 'drawer fronts', [box.box((-half+0.02, half-0.02), h, (-0.012, 0.0)) for h in fronts[:4]])
    room.add('Cabinet', 'Cabinet_Door', 'rac_pad', 'cabinet door', box.box((-half+0.02, half-0.02), fronts[4], (-0.012, 0.0)))
    room.add('Cabinet', 'Cabinet_Latches', 'rac_strap', 'latches that hold under thrust and without spin', [box.box((-0.07, 0.07), (h[1]-0.055, h[1]-0.030), (-0.024, -0.012)) for h in fronts[:4]]+[box.box((half-0.07, half-0.045), (1.42, 1.60), (-0.024, -0.012))])
    room.add('Cabinet', 'Cabinet_Cross', 'rac_mark', 'medical mark', [box.box((-0.10, 0.10), (1.605, 1.665), (-0.016, -0.012)), box.box((-0.03, 0.03), (1.535, 1.735), (-0.016, -0.012))], True)


@pd.builder(ASM)
def clinic_elements(s):
    return furnish(s).elements


pd.CHECKS[ASM] = lambda s, els: room_frame.screen(furnish(s))
