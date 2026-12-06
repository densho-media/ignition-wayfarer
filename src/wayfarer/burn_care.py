"""Issue #18: casualty care, rescue and everyday habitability for multi-day burns ([burn_care], every value PROTOTYPE or ESTIMATE).

Builds on the accepted FX-C1 couch (acceleration_couch) and the Q47 aft-down route (human_entry). With the rings stopped and locked
for thrust, aft is down: a sector's floor is its aft bulkhead, the crew tube's run is a level 1.6 m passage, two inclined legs (20 and
about 53 degrees) climb to the despun drum, and the trunk is a shaft.

- Carrier: a wrap litter round a vacuum mattress (rigid for a spinal casualty, folded at the hips otherwise), dragged on its skin and
  hoisted on a line. `turn()` screens every bend of the route in its plane (a thick plank pivoting on the inner corner, the classic
  ladder-round-a-corner bound); consecutive bends closer than the litter is long are screened as one bend; a bend that leaves the
  plane of the last one is flagged COMPOUND (2D necessary, not sufficient: the 3D sweep stays OPEN).
- Sector exit with aft down (`sector_exit()`): the hatch-side couch is stowed and becomes a 0.45 m platform; the litter lies on it and
  is hauled head first over the hatch sill into the run, its band offset from the hatch axis so it clears the Q47 step ladder.
- Loads (`segment_load()`): every drag, incline and lift against what two rescuers give, by hand, with the 9:1 kit or with the powered
  capstan.
- Procedure (`procedure()`): per casualty class, thrust state and reduction availability: who acts, the trigger and hold time of a
  thrust reduction, and whether the outcome is a verified rescue or stabilization in place, with the residual risk.
- Habitability (`hygiene_station()`, `routine()`): the floor-level thrust hygiene station of every sector and the burn day.

Run as a script for the whole screen; it writes references/p1_burn_care.json."""
import json
import math
from pathlib import Path

import habitat_interior
import habitat_ring

OUTPUT = Path(__file__).resolve().parents[2]/'references'/'p1_burn_care.json'
G0 = habitat_ring.G0


def chord(R, half):
    """Width of a circle of radius R at half-width `half` off its centre line (0 when the band does not fit)."""
    return 2*math.sqrt(max(R*R-half*half, 0.0))


def bend_limit(a, b, t, deviation_deg, n=720):
    """Longest plank of thickness t that pivots on the inner corner from a channel of width a into one of width b turning by
    `deviation_deg` (L(psi) = (a - t cos psi)/sin psi + (b - t cos(th - psi))/sin(th - psi), minimised over the plank angle psi)."""
    th = math.radians(deviation_deg)
    if th < 1e-6:
        return math.inf
    best = math.inf
    for i in range(1, n):
        p = th*i/n
        L = (a-t*math.cos(p))/math.sin(p)+(b-t*math.cos(th-p))/math.sin(th-p)
        best = min(best, L)
    return max(best, 0.0)


def carriers(s):
    """The carriers screened: the rigid wrap (spinal casualty), the same wrap folded at the hips (its longer link counts), and a suited
    casualty on the wrap (the suited envelope's breadth and depth)."""
    c = s['burn_care']; L = c['litter']; suit = s['human_entry']['mannequin']['suited_envelope_diameter_m']
    return {'rigid': dict(length=L['length_m'], width=L['width_m'], depth=L['depth_m']),
            'flexed': dict(length=max(c['flex_head_link_m'], L['length_m']-c['flex_head_link_m']), width=L['width_m'], depth=L['depth_m']),
            'suited': dict(length=L['length_m'], width=suit, depth=.45)}


def turn(s, name, a_R, b_R, deviation, a_flat=None, b_flat=None, compound=False):
    """One bend of the route: each channel given either as a round bore of clear radius R (the carrier's width taken out of plane, so its
    width is the chord at half the carrier's width; `*_flat` subtracts a fixture intrusion) or as a flat width (`*_flat` alone). Per
    carrier the 2D limit and margin; a COMPOUND bend is flagged."""
    out = dict(name=name, deviation_deg=round(deviation, 1), compound=compound, carriers={})
    for k, q in carriers(s).items():
        w = lambda R, cut: (chord(R, q['width']/2) if R else 0.0)-(cut or 0.0) if R else cut
        a, b = w(a_R, a_flat), w(b_R, b_flat)
        lim = bend_limit(a, b, q['depth'], deviation); margin = lim-q['length']
        section = min(x for x in (a_R, b_R) if x) if (a_R or b_R) else None
        fits = section is None or math.hypot(q['width']/2, q['depth']/2) <= section
        out['carriers'][k] = dict(a_m=round(a, 3), b_m=round(b, 3), limit_m=round(lim, 3), margin_m=round(margin, 3),
                                  verdict=('PASS' if margin >= 0 and fits and not compound else 'COMPOUND' if margin >= 0 and fits else 'FAIL'))
    return out


def _vec(a, b):
    return tuple(b[i]-a[i] for i in range(3))


def _angle(u, v):
    d = sum(p*q for p, q in zip(u, v))/(math.hypot(*u)*math.hypot(*v))
    return math.degrees(math.acos(max(-1.0, min(1.0, d))))


def tube(s, j):
    """Rotor j's crew tube with aft down, walked from the sector hatch inward: the legs (length, rise, slope) and the bends between them,
    in the order a casualty meets them, each bend with its deviation; bends closer together than the rigid litter is long are also screened
    as one bend of the angle between their outer legs."""
    import crew_transfer
    pts = list(reversed(crew_transfer.tube_path(s, j, 0.0)))   # hatch -> run -> steep leg -> ramp leg -> collar -> root
    legs = []
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b); legs.append(dict(length_m=round(L, 3), rise_m=round(b[0]-a[0], 3), slope_deg=round(math.degrees(math.asin(abs(b[0]-a[0])/L)), 1)))
    dirs = [_vec(a, b) for a, b in zip(pts, pts[1:])]
    bends = [dict(at=i, deviation_deg=_angle(dirs[i-1], dirs[i])) for i in range(1, len(dirs))]
    return dict(points=pts, legs=legs, bends=bends, dirs=dirs, names=['run', 'steep leg', 'ramp leg', 'collar'])


def drum(s, j):
    """Rotor j's transfer drum with aft down: the chamber (clear radial depth, clear axial height), the spine port and the tube root's
    narrowest clear radius (ring B's neck), the arc from another sector's tube to the spine port at mid-depth, the port's sector."""
    import crew_transfer
    v = crew_transfer.vestibule(s, j); neck = crew_transfer.tube_neck(s, j); ro, rc = crew_transfer.tube_radii(s, j)
    depth = v['clear']-v['r0']; height = v['cu1']-v['cu0']-2*s['human_entry']['chamber_wall_m']
    return dict(depth_m=depth, height_m=height, port_R=v['port_clear'], root_R=neck['clear'] if neck else rc, tube_R=rc,
                arc_m=2*math.pi/3*(v['r0']+v['clear'])/2, port_sector=v['ports'][0])


def trunk(s, j):
    """The trunk with aft down: clear radius, the rise from rotor j's spine port sill to the refuge port sill, the refuge port's clear
    radius and the refuge cavity's radial depth."""
    import human_entry, crew_transfer
    R = s['crew_transfer']['trunk_clear_radius_m']; ops = {n: (x, r) for n, x, _, r in human_entry.openings(s)}
    parts = {q['name']: q for q in crew_transfer.stationary(s)[1:]}
    clear = lambda n: parts[n].get('hollow', parts[n]['radius'])
    port = next(n for n in ops if n.startswith(f'Crew_Port_{j}_')); ref = 'Crew_Refuge_Port'
    sill = ops[port][0]-clear(port); top = ops[ref][0]-clear(ref); rf = human_entry.refuge_station(s)
    return dict(R=R, port=port, port_sill_x=sill, hoist_m=top-sill, refuge_R=clear(ref), refuge_depth_m=rf['pressure']-rf['inner'])


def sector_exit(s, function='HABITATION'):
    """Litter out of the sector hatch with aft down. Couch 2 (hatch side) is stowed: its block top is a platform. The litter lies on it in a
    band offset from the hatch axis toward the aisle, so its edge clears the Q47 step ladder's stile line by the step clearance, and is
    hauled head first across the gap between the couch's head end and the overhead wall onto the sill (the lowest point of the hatch
    circle the band's far edge allows), then over it into the run. Reports the band, the rises, the slope, the gap to the step ladder and
    to the THS, the aperture margins at the crossing and the couch-top bearing length left."""
    import human_entry
    c = s['burn_care']; L = c['litter']; hw = L['width_m']/2; S = human_entry.thrust_step(s); land = human_entry.landing(s)
    blocks = habitat_interior.zones(s, function); couch = next(b for b in blocks if b['zone'] == 'burn_couch' and b['side'] == land['side'])
    ths = next((b for b in blocks if b['zone'] == 'thrust_hygiene'), None); sec = habitat_interior.section(s)
    floor, R, zh, side = S['floor'], land['clear_r'], land['z'], land['side']
    rr = s['human_entry']['handrail_radius_m']; clear = c.get('step_clearance_m', 0.03)
    # band: from the step's aisle-side stile line (plus its radius and the clearance) toward the aisle, inside the couch block
    edge = max(S['stile_z'], key=lambda z: -side*z)-side*(rr+clear)
    z_near, z_far = edge, edge-side*2*hw
    zc = (z_near+z_far)/2; off_far = max(abs(z_near-zh), abs(z_far-zh))
    sill_x = land['x']-math.sqrt(max(R*R-off_far**2, 0.0))
    platform_x = couch['max'][0]; wall_y = sec['ceiling_y_m']; head_y = couch['min'][1]
    gap = head_y-wall_y; rise = sill_x-platform_x; slope = math.degrees(math.atan2(rise, gap)); bridge = math.hypot(gap, rise)
    ext = L['depth_m']/math.cos(math.radians(slope))
    corners = [(x, z) for x in (sill_x, sill_x+ext) for z in (z_near, z_far)]
    aperture = R-max(math.hypot(x-land['x'], z-zh) for x, z in corners if x > sill_x)
    in_couch = min(couch['max'][2], max(couch['min'][2], z_near)) == z_near and min(couch['max'][2], max(couch['min'][2], z_far)) == z_far
    step_gap = min(abs(z-zs) for z in (z_near, z_far) for zs in S['stile_z'])-rr if not (min(S['stile_z']) <= zc <= max(S['stile_z'])) else -1.0
    ths_gap = None if not ths else (max(ths['min'][2]-max(z_near, z_far), min(z_near, z_far)-ths['max'][2]))
    # the head end crosses the step's plane (standoff off the overhead) above the step's top
    y_step = S['y']; x_under = sill_x-rise*(y_step-wall_y)/gap
    return dict(function=function, couch=couch['name'], band_z_m=[round(min(z_near, z_far), 3), round(max(z_near, z_far), 3)], band_centre_z_m=round(zc, 3),
                band_in_couch_block=in_couch, lift_onto_couch_m=round(platform_x-floor, 3), rise_to_sill_m=round(rise, 3),
                sill_above_floor_m=round(sill_x-floor, 3), gap_m=round(gap, 3), slope_deg=round(slope, 1), bridge_m=round(bridge, 3),
                bearing_on_couch_m=round(L['length_m']-bridge, 3), couch_length_m=round(couch['max'][1]-couch['min'][1], 3),
                step_stile_gap_m=round(step_gap, 3), ths_gap_m=None if ths_gap is None else round(ths_gap, 3),
                crossing_above_step_top_m=round(x_under-S['x'][1], 3), aperture_margin_m=round(aperture, 3))


def segment_load(s, mode, length=0.0, rise=0.0, slope_deg=0.0, g=1.5, rescuers=None):
    """Force to move the loaded litter one segment at `g` and how the team does it (N, s). mode: 'slide' or 'drag' (level, on the skin),
    'incline' (up a leg on its skin), 'lift' (straight up on a line), 'float' (0 g: no weight; a push to 0.3 m/s and a stop). By hand
    when two rescuers give it; else the 9:1 kit when the haulers it needs are there; the powered capstan always if within its rating.
    Times: by hand at the drag pace, the kit at its line speed with a reset every throw, the capstan at its speed; plus one rig."""
    c = s['burn_care']; n = rescuers or c['rescuers']; m = c['casualty_mass_kg']+c['litter']['mass_kg']; W = m*G0*g; mu = c['skin_friction']
    th = math.radians(slope_deg)
    # a slide is downhill (couch gel to the floor strip, slope_deg down): friction less the downhill pull, never below zero
    F = {'slide': max(0.0, W*(mu*math.cos(th)-math.sin(th))), 'drag': mu*W, 'incline': W*(math.sin(th)+mu*math.cos(th)), 'lift': W,
         'float': m*c['pace_m_s']['float']/2.0}[mode]
    f = c['rescuer_force_n']; per = f['lift'] if mode == 'lift' else f['pull']; travel = length or rise
    kit = c['haul_kit']; cap = c['capstan']
    hand = F <= n*per+1e-9
    guide = 1 if mode in ('lift', 'incline') else 0
    kit_haulers = math.ceil(F/(kit['advantage']*kit['efficiency'])/f['pull']-1e-9)
    kit_ok = kit_haulers+guide <= n
    cap_ok = F <= cap['line_pull_n']
    # without the capstan: the smaller team that moves it, by hand or on the kit
    manual_n = min(max(1, math.ceil(F/per-1e-9)), kit_haulers+guide)
    pace = c['pace_m_s']; anchors = 1 if mode in ('lift', 'incline') else math.ceil(travel/c['rope_m']-1e-9)
    t_hand = travel/(pace['float'] if mode == 'float' else pace['drag'] if mode in ('drag', 'slide') else pace['haul'])
    t_kit = anchors*c['rig_s']+travel/pace['haul']+math.floor(travel/kit['throw_m'])*kit['reset_s']
    t_cap = anchors*c['rig_s']+travel/cap['speed_m_s']
    how = 'hand' if hand else 'capstan' if cap_ok else 'kit' if kit_ok else 'none'
    by_hand_manual = F <= manual_n*per+1e-9
    return dict(mode=mode, g=g, force_n=round(F, 1), by_hand=hand, kit_haulers=kit_haulers, kit_ok=kit_ok, capstan_ok=cap_ok,
                method=how, time_s=round(t_hand if hand else t_cap if cap_ok else t_kit if kit_ok else math.inf, 1),
                manual_rescuers=manual_n, time_manual_s=round(t_hand if by_hand_manual else t_kit, 1),
                anchor_rating_n=round(F*c['anchor_design_factor'], 0) if mode in ('lift', 'incline') or not hand else None)


def route(s, j, sector, g=1.5):
    """Casualty route of rotor j's `sector` to the refuge with aft down at g: the turns (with the 2D screen per carrier) and the moves
    (with their loads and times), from the couch to the refuge floor. The spine port's own sector runs straight across the drum; the others
    turn into the drum's annulus, follow it to the port and turn into the trunk (COMPOUND)."""
    c = s['burn_care']; T = tube(s, j); D = drum(s, j); K = trunk(s, j); ex = sector_exit(s); cut = c['ladder_intrusion_m']
    Lr = carriers(s)['rigid']['length']; turns = []; moves = []
    mv = lambda name, mode, **k: moves.append(dict(name=name, **segment_load(s, mode, g=g, **k)))
    mv('couch to the floor strip, sideways', 'slide', length=0.8, slope_deg=c['couch_slide_deg'])
    mv('onto the stowed hatch-side couch', 'lift', rise=ex['lift_onto_couch_m'])
    mv('head first over the hatch sill', 'incline', length=ex['bridge_m'], slope_deg=ex['slope_deg'])
    turns.append(dict(name='hatch sill into the run', deviation_deg=ex['slope_deg'], compound=False,
                      carriers={k: dict(verdict='PASS' if ex['aperture_margin_m'] >= 0 and ex['step_stile_gap_m'] >= 0 else 'FAIL',
                                        margin_m=min(ex['aperture_margin_m'], ex['step_stile_gap_m'])) for k in ('rigid', 'flexed')}
                      | {'suited': dict(verdict='FAIL', margin_m=round(c['litter']['width_m']-s['human_entry']['mannequin']['suited_envelope_diameter_m'], 3))}))
    names = T['names']
    for i, leg in enumerate(T['legs']):
        if leg['rise_m'] > 1e-6:
            mv(f'up the {names[i]}', 'incline', length=leg['length_m'], slope_deg=leg['slope_deg'])
        else:
            mv(f'along the {names[i]}', 'drag', length=leg['length_m'])
        if i+1 < len(T['legs']):
            b = T['bends'][i]
            turns.append(turn(s, f'{names[i]} into the {names[i+1]}', T['tube_R'] if 'tube_R' in T else D['tube_R'], D['tube_R'], b['deviation_deg'], cut, cut))
    # bends closer together than the litter: the angle between the outer legs, screened once
    for i in range(1, len(T['legs'])-1):
        if T['legs'][i]['length_m'] < Lr:
            dev = _angle(T['dirs'][i-1], T['dirs'][i+1])
            turns.append(turn(s, f'{names[i-1]} to the {names[i+1]} (one bend over the {T["legs"][i]["length_m"]:.2f} m {names[i]})', D['tube_R'], D['tube_R'], dev, cut, cut))
    direct = sector == D['port_sector']
    if direct:
        # straight across the drum annulus and through the spine port into the trunk: one bend, radial to axial, in the trunk
        a_R = min(D['root_R'], D['port_R'])
        turns.append(turn(s, 'collar, drum and spine port into the trunk (radial to axial)', a_R, K['R'], 90.0, 0.0, cut))
        mv('across the drum and through the spine port', 'drag', length=D['depth_m']+0.5)
    else:
        turns.append(turn(s, 'tube root into the drum annulus (radial to tangential)', D['root_R'], None, 90.0, 0.0, D['depth_m']-c['crawl_rail_intrusion_m']))
        mv('round the drum annulus to the spine port', 'drag', length=D['arc_m'])
        turns.append(turn(s, 'annulus through the spine port into the trunk (tangential to axial)', None, K['R'], 90.0,
                          min(D['depth_m']-c['crawl_rail_intrusion_m'], chord(D['port_R'], c['litter']['width_m']/2)), cut, compound=True))
    mv('up the trunk to the refuge port', 'lift', rise=K['hoist_m'])
    turns.append(turn(s, 'trunk into the refuge port (axial to radial)', K['R'], K['refuge_R'], 90.0, cut, 0.0))
    mv('into the refuge, onto its floor', 'drag', length=1.0)
    verdicts = {k: ('FAIL' if any(t['carriers'][k]['verdict'] == 'FAIL' for t in turns) else
                    'COMPOUND' if any(t['carriers'][k]['verdict'] == 'COMPOUND' for t in turns) else 'PASS') for k in carriers(s)}
    # with a rescuer climbing beside it on the trunk ladder: the litter on the far wall, the climber's body off the ladder's stile line
    rl = K['R']-s['human_entry']['spoke_ladder_standoff_m']; dep = c['litter']['depth_m']
    beside = dict(gap_m=round((rl-c['climber_depth_m'])-(-K['R']+dep), 3), width_at_litter_m=round(chord(K['R'], K['R']-dep), 3))
    hoist = next(m for m in moves if m['name'].startswith('up the trunk'))
    if beside['gap_m'] < 0 or beside['width_at_litter_m'] < c['litter']['width_m']:
        verdicts = {k: 'FAIL' for k in verdicts}
    return dict(ring='AB'[j-1], sector=sector, key=f"{'AB'[j-1]}{sector}", g=g, direct=direct, turns=turns, moves=moves, verdicts=verdicts,
                trunk_beside_climber=beside, vertical_s=round(hoist_vertical_s(s, K['hoist_m']), 1),
                vertical_manual_s=round(hoist_vertical_s(s, K['hoist_m'], manual=True), 1),
                hoist_m=round(K['hoist_m'], 3), hoist_s=hoist['time_s'], hoist_manual_s=hoist['time_manual_s'],
                time_s=round(sum(m['time_s'] for m in moves), 0), time_manual_s=round(sum(m['time_manual_s'] for m in moves), 0),
                all_moves_possible=all(m['method'] != 'none' for m in moves), capstan_needed=any(m['method'] == 'capstan' for m in moves),
                manual_rescuers=max(m['manual_rescuers'] for m in moves), max_force_n=max(m['force_n'] for m in moves))


def corridor_route(s, j, sector, g=1.5):
    """Casualty route of a sector that is not on the spine port, with aft down: along the CIRC-001 corridor to the spine port's sector,
    then out of that sector's hatch and on as route(). Both couches of each sector the litter crosses are stowed, so the couch and locker
    tops make one platform (0.45 m above the end-allowance strip, the couch block's depth off the floor) level with the side-wall door's
    sill; the litter turns on the platform (2.9 x 5 m floor, no wall in reach), slides tangentially through the door, is dragged flat
    along the corridor's aft wall (the floor of a 0.90 m high tunnel, crawled by the rescuers) and through the node door, and comes in
    the same way. Checks: the litter and a crawling rescuer under the corridor's clear height and the door's, the step from the platform
    to the corridor floor."""
    import ring_circulation, human_entry
    c = s['burn_care']; sec = ring_circulation.section(s); rc = s['ring_circulation']; L = c['litter']; S = human_entry.thrust_step(s)
    blocks = habitat_interior.zones(s, 'HABITATION'); couch = next(b for b in blocks if b['zone'] == 'burn_couch')
    height, door = sec['clear_u'][1]-sec['clear_u'][0], sec['door_width']
    crawl = c['crawl_height_m']; step = couch['max'][0]-sec['clear_u'][0]
    corridor = ring_circulation.corridor_length_m(s)/s['habitat_ring']['sectors_per_ring']
    target = drum(s, j)['port_sector']; hops = min((sector-target) % 3, (target-sector) % 3)
    moves = []
    mv = lambda name, mode, **k: moves.append(dict(name=name, **segment_load(s, mode, g=g, **k)))
    mv('couch to the floor strip, sideways', 'slide', length=0.8, slope_deg=c['couch_slide_deg'])
    mv('onto the stowed couches and lockers', 'lift', rise=couch['max'][0]-S['floor'])
    for h in range(hops):
        mv('across the platform and through the side door', 'drag', length=3.0)
        mv(f'along corridor {h+1} and its node door', 'drag', length=corridor)
        mv('through the next side door and across its platform', 'drag', length=3.0)
    hatch = route(s, j, target, g)
    ok = height >= max(crawl, L['depth_m'])-1e-9 and door >= max(crawl, L['depth_m'])-1e-9 and abs(step) <= c['corridor_step_max_m']
    moves += hatch['moves'][2:]
    v = {k: ('PASS' if ok else 'FAIL') if hatch['verdicts'][k] == 'PASS' else hatch['verdicts'][k] for k in carriers(s)}
    v['suited'] = 'FAIL'     # 0.857 m suited envelope in a 0.75 m door (D02)
    hoist = next(m for m in moves if m['name'].startswith('up the trunk'))
    return dict(ring='AB'[j-1], sector=sector, key=f"{'AB'[j-1]}{sector}", g=g, direct=False, via=f"corridor to {'AB'[j-1]}{target}",
                corridors=hops, corridor_m=round(corridor*hops, 1), trunk_beside_climber=hatch['trunk_beside_climber'],
                vertical_s=hatch['vertical_s'], vertical_manual_s=hatch['vertical_manual_s'], corridor_clear_height_m=round(height, 3), door_height_m=round(door, 3),
                platform_to_corridor_floor_m=round(step, 3), turns=hatch['turns'], moves=moves, verdicts=v,
                hoist_m=hatch['hoist_m'], hoist_s=hoist['time_s'], hoist_manual_s=hoist['time_manual_s'],
                time_s=round(sum(m['time_s'] for m in moves)+3*hops*c['hatch_cycle_s'], 0),
                time_manual_s=round(sum(m['time_manual_s'] for m in moves)+3*hops*c['hatch_cycle_s'], 0),
                all_moves_possible=all(m['method'] != 'none' for m in moves), capstan_needed=any(m['method'] == 'capstan' for m in moves),
                manual_rescuers=max(m['manual_rescuers'] for m in moves), max_force_n=max(m['force_n'] for m in moves))


def hoist_vertical_s(s, rise, manual=False):
    """Time the casualty hangs vertical in the trunk: the hoist itself (capstan, or the 9:1 kit with its resets) and the two turns at its
    ends; the rigging is done before the litter is stood up."""
    c = s['burn_care']; kit = c['haul_kit']
    run = rise/c['pace_m_s']['haul']+math.floor(rise/kit['throw_m'])*kit['reset_s'] if manual else rise/c['capstan']['speed_m_s']
    return run+2*c['turn_s']


def hoist_posture(s, cls, hoist_s, head_injury=False):
    """Casualty posture in the trunk hoist (vertical at the thrust g) against the class limits: head down (feet first) for shock, head up
    for a head injury. Returns the posture used and whether the time is within its limit."""
    c = s['burn_care']; k = next(q for q in c['classes'] if q['id'] == cls)
    if head_injury:
        lim = c['head_injury_head_up_s']; return dict(posture='head up', limit_s=lim, ok=hoist_s <= lim)
    pos = 'head down' if k['head_down_s'] >= k['head_up_s'] else 'head up'
    lim = max(k['head_down_s'], k['head_up_s']); return dict(posture=pos, limit_s=lim, ok=hoist_s <= lim)


def medic_times(s, g=1.5):
    """Time for help to reach a couch with aft down (s): the sector partner, a medic from another sector of the same ring over the Q47
    route (out of the hatch, along the run, up the legs, round the drum, down the other tube), and from the other ring (plus the trunk
    ladder between the two spine ports)."""
    import human_entry
    c = s['burn_care']; p = c['pace_m_s']; T = tube(s, 1); D = drum(s, 1); S = human_entry.thrust_step(s); sec = habitat_interior.section(s)
    hatch = c['hatch_cycle_s']
    one_tube = (S['sill']-S['floor'])/p['climb']+sum(l['length_m']/p['stooped'] if l['rise_m'] < 1e-6 else l['rise_m']/p['climb'] for l in T['legs'][:-1]) \
        + T['legs'][-1]['length_m']/p['crawl']
    walk = 3.0/p['stooped']
    partner = c['unstrap_s']+1.5/p['stooped']
    ring = c['unstrap_s']+2*walk+2*one_tube+D['arc_m']/p['crawl']+4*hatch
    ports = sorted(trunk(s, j)['port_sill_x'] for j in (1, 2))
    other = ring+(ports[1]-ports[0])/p['climb']+2*D['depth_m']/p['crawl']+2*hatch
    return dict(partner_s=round(partner, 0), same_ring_s=round(ring, 0), other_ring_s=round(other, 0))


def procedure(s, routes, times):
    """Medical HOLD and thrust-reduction procedure (PROTOTYPE answer to the owner HOLD of 15!A197:A199, inside its rule: a nonambulant
    casualty is restrained and stabilized at the couch and moved only after a safe thrust reduction). Per casualty class and thrust state:
    who acts, the trigger and the longest hold before the reduction is requested, the times to first aid (the sector partner), to the medic
    (one medically trained crew member per ring, over the Q47 route) and to definitive care (0 g transfer to the Garden care couch), and the
    outcome: VERIFIED RESCUE (medic within the class's intervention time and definitive care within its limit), STABILIZE IN PLACE (first
    aid within the intervention time and definitive care within its limit, the medic later), or RESIDUAL RISK (care later than the class
    needs)."""
    c = s['burn_care']; dec = c['command_decision_s']; ramp = c['shutdown_ramp_s']; xfer = c['d02_transfer_s']
    spin = s['physics']['rotor_operations']['spin_up_time_s']
    medic = times['same_ring_s'] if c['medics_per_ring'] >= 1 else times['other_ring_s']; first = times['partner_s']
    states = [('thrust <= 1.5 g, reduction available', 0.0, True), ('thrust <= 1.5 g, no reduction', c['committed_burn_h']*3600, False)]
    states += [(f"{e['g']:g} g for up to {e['max_s']/60:g} min, reduction available", min(e['max_s'], dec+ramp), True) for e in c['emergency_levels']]
    states += [(f"{e['g']:g} g for up to {e['max_s']/60:g} min, no reduction", e['max_s'], False) for e in c['emergency_levels']]
    rows = []
    for k in c['classes']:
        lim = k['intervene_min']*60; definitive = k['definitive_h']*3600; urgent = k['id'] in ('C1', 'C2')
        for name, wait, red in states:
            above = not name.startswith('thrust <=')
            if not above and red:
                hold = definitive-dec-ramp-xfer; t_def = (dec+ramp+xfer) if urgent else hold+dec+ramp+xfer
                trigger = 'request 0 g as soon as the casualty is packaged' if urgent else f'next 0 g window, at the latest {hold/3600:.1f} h after injury'
                acts = 'partner first aid, medic over the Q47 route, casualty restrained in the couch until 0 g'
            elif not above:
                hold = None; t_def = wait+xfer; trigger = 'none: hold to the end of the manoeuvre'
                acts = 'partner and medic at the couch; a refuge move only on the thrust litter route'
            elif red:
                hold = wait if urgent else None; t_def = wait+(dec+ramp+xfer if urgent else 0.0)
                trigger = 'request reduction to 1.5 g at once' if urgent else 'none: hold to the end of the level'
                acts = 'couch alone (monitoring, bladders, trim, oxygen) until 1.5 g, then partner and medic'
            else:
                hold = None; t_def = wait+xfer; trigger = 'none: hold to the end of the level'; acts = 'couch alone until the level ends'
            t_first = (wait if above else 0.0)+first; t_medic = (wait if above else 0.0)+medic
            if not red and not above:
                t_first, t_medic = first, medic
            if not red and above:
                t_first, t_medic = wait+first, wait+medic
            if red and above and not urgent:
                t_first, t_medic = first+next(e['max_s'] for e in c['emergency_levels'] if name.startswith(f"{e['g']:g} g")), \
                    medic+next(e['max_s'] for e in c['emergency_levels'] if name.startswith(f"{e['g']:g} g"))
                t_def = t_medic+xfer
            ok_def = t_def <= definitive
            outcome = 'VERIFIED RESCUE' if t_medic <= lim and ok_def else 'STABILIZE IN PLACE' if t_first <= lim and ok_def else 'RESIDUAL RISK'
            rows.append(dict(cls=k['id'], state=name, acts=acts, trigger=trigger, hold_max_s=None if hold is None else round(hold, 0),
                             first_aid_s=round(t_first, 0), medic_s=round(t_medic, 0), definitive_s=round(t_def, 0), outcome=outcome))
        rows.append(dict(cls=k['id'], state='0 g (drive off, rings locked)', acts='stow couches, float the casualty on the D02 corridor route',
                         trigger='-', hold_max_s=None, first_aid_s=round(first, 0), medic_s=round(medic, 0), definitive_s=round(xfer, 0),
                         outcome='VERIFIED RESCUE', note=f'treatment couch and imaging after the {spin/60:.0f} min spin-up'))
    return rows


def hygiene_station(s, function):
    """The thrust hygiene station (THS) of a sector with aft down: seat height (the block's depth off the aft bulkhead), seat and legroom
    depth (between the couch-2 lockers' end and the overhead wall), the seated headroom over it (to the nearest block above its column),
    its gap to the Q47 step ladder and what the T-band in front of the couch ends keeps for walking to the step; in spin it must sit above
    the walking headroom. Capacity for the crew of the sector over the First Ignition burn."""
    import human_entry
    c = s['burn_care']; w = s['sector_whitebox']; sec = habitat_interior.section(s); S = human_entry.thrust_step(s)
    blocks = habitat_interior.zones(s, function); t = next(b for b in blocks if b['zone'] == 'thrust_hygiene')
    seat = t['max'][0]-S['floor']; depth = t['max'][1]-t['min'][1]; legroom = t['min'][1]-sec['ceiling_y_m']
    over = [b['min'][0] for b in blocks if b is not t and b['min'][0] >= t['max'][0]-1e-9
            and b['min'][1] < t['max'][1] and b['max'][1] > sec['ceiling_y_m'] and b['min'][2] < t['max'][2] and b['max'][2] > t['min'][2]]
    headroom = min(over+[sec['length_m']/2-s['habitat_ring']['sector_skin_m']])-t['max'][0]
    rr = s['human_entry']['handrail_radius_m']
    step_gap = min(abs(z-zs) for z in (t['min'][2], t['max'][2]) for zs in S['stile_z'])-rr
    couch = next(b for b in blocks if b['zone'] == 'burn_couch' and b['side'] == t['side'])
    walk = couch['min'][1]-S['y']     # clear width between the couch's head end and the step ladder's plane, along the T-band
    days = s['mission']['first_ignition_result']['duration_d']; n = c['crew_per_sector']
    uses = n*days*c['uses_per_person_day']; urine = n*days*c['urine_l_per_person_day']
    spin_clear = -t['max'][1] >= s['ring_circulation']['corridor_clear_height_m']-1e-9
    ok = (seat >= c['ths_seat_height_m']-1e-9 and depth >= c['ths_seat_depth_min_m']-1e-9 and legroom >= c['ths_legroom_min_m']-1e-9
          and headroom >= c['ths_seated_headroom_m']-1e-9 and step_gap >= 0 and walk >= s['acceleration_couch']['passage_needs_m']['walk']-1e-9 and spin_clear)
    return dict(function=function, block=t['name'], seat_height_m=round(seat, 3), seat_depth_m=round(depth, 3), legroom_m=round(legroom, 3),
                seated_headroom_m=round(headroom, 3), step_stile_gap_m=round(step_gap, 3), t_band_walk_m=round(walk, 3),
                above_spin_headroom=spin_clear, footprint_m=[round(depth+legroom, 3), round(t['max'][2]-t['min'][2], 3)],
                burn_days=round(days, 2), uses=round(uses, 1), canisters_needed=math.ceil(uses/c['ths_canister_uses']),
                canisters_carried=c['ths_canisters'], urine_l=round(urine, 1), wipes=math.ceil(n*days*c['wipes_per_person_day']),
                passed=ok and math.ceil(uses/c['ths_canister_uses']) <= c['ths_canisters'])


def routine(s):
    """The burn day with aft down, over the First Ignition ramp (linear 0 to 1.5 g in its duration): the day's blocks add to 24 h; the
    longest time in the couch awake and asleep; the stand breaks; the day each g-band begins; the rings lock at the LOW_THRUST limit."""
    c = s['burn_care']; days = s['mission']['first_ignition_result']['duration_d']; peak = s['mission']['first_ignition']['max_accel']
    day = sum(b['hours'] for b in c['routine']); lock = s['habitat']['low_thrust_limit']['value']/peak*days
    bands = []; lo = 0.0
    for b in c['g_bands']:
        bands.append(dict(rule=b['rule'], from_g=lo, to_g=b['upto_g'], from_day=round(lo/peak*days, 2), to_day=round(min(b['upto_g'], peak)/peak*days, 2)))
        lo = b['upto_g']
    awake = c['stand_break_every_h']; breaks = sum(b['hours'] for b in c['routine'] if b['block'] == 'watch')/awake
    return dict(day_h=day, burn_days=round(days, 2), rings_lock_day=round(lock, 2), longest_in_couch_awake_h=awake, longest_in_couch_asleep_h=
                next(b['hours'] for b in c['routine'] if b['block'] == 'sleep'), stand_breaks_per_watch=round(breaks, 1),
                off_couch_h_per_day=round(sum(b['hours'] for b in c['routine'] if 'couch' not in b['place'].split(',')[0])+breaks*c['stand_break_min']/60, 2),
                g_bands=bands, blocks=c['routine'], passed=abs(day-24.0) < 1e-9)


def check(s):
    """The whole screen: carriers, the sector exit in every function, every sector's thrust route to the refuge at the design g, medic
    times, the procedure, the hygiene station in every function and the burn day."""
    c = s['burn_care']; failures = []
    fail = lambda ok, msg: ok or failures.append(msg)
    g = s['habitat']['thrust_movement']['aft_down_g'][1]
    exits = {f: sector_exit(s, f) for f in s['habitat']['layout']['functions']}
    for f, e in exits.items():
        fail(e['band_in_couch_block'] and e['step_stile_gap_m'] >= 0 and e['aperture_margin_m'] >= 0 and e['crossing_above_step_top_m'] >= 0
             and (e['ths_gap_m'] is None or e['ths_gap_m'] >= 0) and e['bearing_on_couch_m'] > 0, f'{f}: litter exit {e}')
    routes = {}
    for j in s['human_entry']['tube_rotors']:
        for k in range(1, s['habitat_ring']['sectors_per_ring']+1):
            r = route(s, j, k, g)
            if not r['direct']:
                r = dict(corridor_route(s, j, k, g), drum_route=dict(verdicts=r['verdicts'], turns=r['turns'], time_s=r['time_s']))
            routes[r['key']] = r
            fail(r['all_moves_possible'], f"{r['key']}: a move is out of reach of the rescuers and the capstan")
            fail(r['verdicts']['rigid'] == 'PASS' and r['verdicts']['flexed'] == 'PASS', f"{r['key']}: the litter route to the refuge fails {r['verdicts']}")
    times = medic_times(s, g)
    proc = procedure(s, routes, times)
    hyg = {f: hygiene_station(s, f) for f in s['habitat']['layout']['functions']}
    for f, h in hyg.items():
        fail(h['passed'], f'{f}: thrust hygiene station {h}')
    day = routine(s)
    fail(day['passed'], f"burn day adds to {day['day_h']} h")
    posture = {key: {k['id']: dict(capstan=hoist_posture(s, k['id'], r['vertical_s']), manual=hoist_posture(s, k['id'], r['vertical_manual_s']),
                                   head_injury=hoist_posture(s, k['id'], r['vertical_s'], head_injury=True)) for k in c['classes']}
               for key, r in routes.items()}
    # Refuge transfer with aft down (reduction unavailable, the refuge ordered): per ring and class, the slowest sector's route time
    # with the capstan, whether the vertical time is within the class posture limit, and the owner row that governs the ring.
    refuge = []
    for ring in 'AB':
        rs = [r for k, r in routes.items() if k[0] == ring]
        for k in c['classes']:
            slow = max(r['time_s'] for r in rs); vert = max(r['vertical_s'] for r in rs); p_ = hoist_posture(s, k['id'], vert)
            screen = all(r['verdicts']['rigid'] == 'PASS' for r in rs) and p_['ok']
            row = c['owner_rows'].get(ring)
            refuge.append(dict(ring=ring, cls=k['id'], slowest_min=round(slow/60, 1), vertical_s=round(vert, 0), posture=p_['posture'],
                               posture_ok=p_['ok'], screen='PASS' if screen else 'FAIL', owner_row=row,
                               outcome='VERIFIED RESCUE' if screen and not row else 'SCREEN PASS, OWNER ROW OPEN' if screen else 'STABILIZE IN PLACE'))
    summary = dict(rigid_pass=[k for k, r in routes.items() if r['verdicts']['rigid'] == 'PASS'],
                   rigid_compound=[k for k, r in routes.items() if r['verdicts']['rigid'] == 'COMPOUND'],
                   rigid_fail=[k for k, r in routes.items() if r['verdicts']['rigid'] == 'FAIL'],
                   flexed_pass=[k for k, r in routes.items() if r['verdicts']['flexed'] == 'PASS'],
                   drum_route_rigid={k: r['drum_route']['verdicts']['rigid'] for k, r in routes.items() if 'drum_route' in r},
                   time_min={k: round(r['time_s']/60, 1) for k, r in routes.items()},
                   time_manual_min={k: round(r['time_manual_s']/60, 1) for k, r in routes.items()},
                   manual_rescuers={k: r['manual_rescuers'] for k, r in routes.items()},
                   suited_fail=[k for k, r in routes.items() if r['verdicts']['suited'] == 'FAIL'],
                   max_force_n=max(r['max_force_n'] for r in routes.values()),
                   outcomes={o: sum(1 for p in proc if p['outcome'] == o) for o in ('VERIFIED RESCUE', 'STABILIZE IN PLACE', 'RESIDUAL RISK')})
    summary['refuge_transfer'] = {f"{q['ring']}{q['cls']}": q['outcome'] for q in refuge}
    return dict(status='PROTOTYPE', passed=not failures, failures=failures, g=g, carriers=carriers(s), sector_exit=exits, routes=routes,
                hoist_posture=posture, refuge_transfer=refuge, medic_times_s=times, procedure=proc, hygiene=hyg, routine=day, summary=summary)


if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import spec
    out = check(spec.load()[0])
    OUTPUT.write_text(json.dumps(out, indent=1, default=float)+'\n')
    print('WF_BURN_CARE', 'PASS' if out['passed'] else 'FAIL', OUTPUT)
    print(json.dumps(out['summary'], indent=1))
    for f in out['failures']:
        print(' ', f)
    sys.exit(0 if out['passed'] else 1)
