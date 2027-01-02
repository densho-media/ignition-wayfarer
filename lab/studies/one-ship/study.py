"""The one ship's numbers (#436). Reads the ship's own modules, writes results/one_ship.json and TABLES.md. Changes no ship file.

    python3 lab/studies/one-ship/study.py
"""
import itertools
import json
import math
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'src/wayfarer'))

import architecture
import engine_collar
import exterior_hardware
import flight_exercises
import fuel_storage
import habitat_ring
import mass_model
import operating_point
import ring_bays
import ship_record
import spec
import stern_shield

C_M_S = 299792458.0
G0 = habitat_ring.G0
DAY_S = 86400.0
GREEN_LIGHT_K = 1.438777e-2/555e-9
CARBON_CARBON_KG_M3 = 1800.0
PLATE_KG_M2 = 0.6165
FRAME_KG_M3 = 1650.0
RING_BAND_T = (436.0, 513.0)
RADIATOR_LIMIT_K = 2400.0
CURTAIN_KG_S = 0.51
LAB = ROOT/'lab/studies'


def read(path):
    return json.loads((ROOT/path).read_text())


def solid_m3(mesh):
    vertices, faces = mesh[:2]
    volume = 0.0
    for face in faces:
        a = vertices[face[0]]
        for i, j in zip(face[1:], face[2:]):
            b, c = vertices[i], vertices[j]
            volume += a[0]*(b[1]*c[2]-b[2]*c[1])-a[1]*(b[0]*c[2]-b[2]*c[0])+a[2]*(b[0]*c[1]-b[1]*c[0])
    return abs(volume)/6


def row(item, t, source, klass, low=None, high=None, group='', x_m=None):
    return dict(group=group, item=item, t=t, low=t if low is None else low, high=t if high is None else high, **{'class': klass}, source=source, x_m=x_m)


# ---------- the ledger ---------------------------------------------------------------------------------------------------------------------

def equipment_moved_t(s):
    """Ring equipment that a stationary row pays for today."""
    paid = tomllib.loads((LAB/'habitat-bays/bays.toml').read_text())['paid_by']
    kinds = ring_bays.table(s)['equipment_kg']
    placed = [p for ring in (1, 2) for p in ring_bays.places(s, ring) if p['state'] != 'built']
    return {line: sum(kinds[p['kind']] for p in placed if p['name'] in names)/1e3 for line, names in paid.items()}


def ring_rows(s):
    made = ring_bays.finished_mass(s)
    rows = []
    for name in 'AB':
        t = ((made['allowance_kg']+made['corridors_kg']-made['already_counted_kg'])/2+made['rings'][name]['bays_kg'])/1e3
        share = t*1e3/made['turning_kg']
        rows.append(row(f'ring {name}, finished', t, 'ring_bays.finished_mass: turning allowance, corridors and every bay', 'CALCULATED',
                        RING_BAND_T[0]*share, RING_BAND_T[1]*share, 'rings'))
    assert abs(sum(r['t'] for r in rows)-made['turning_kg']/1e3) < 1e-6
    return rows


def ledger(s):
    changes = tomllib.loads((HERE/'ledger.toml').read_text())
    released = read('data/architecture/wsi_1_0.json')['ledger']['rows']
    production = read('data/architecture/fiji_crown.json')['configurations']['FICTIONAL_PRODUCTION']
    frame = read('data/architecture/outer_frame.json')['summary']
    removed, gone = [], set()
    for change in changes['remove']:
        for name in change['items']:
            hits = [r for r in released if r['item'] == name or (name.startswith('Hardening') and r['item'].startswith(name))]
            assert len(hits) == 1, name
            gone.add(hits[0]['item'])
            removed.append(dict(item=hits[0]['item'], t=hits[0]['t'], why=change['why']))
    moved, rows = equipment_moved_t(s), []
    pays = {m['row']: moved[m['paid_by']] for m in changes['moved']}
    for r in released:
        if r['item'] in gone or r['t'] == 0 or r['cat'] in ('PROPELLANT', 'CARRIED'):
            continue
        less = pays.get(r['item'], 0.0)
        rows.append(row(r['item'], r['t']-less, 'WSI-1.1 ledger'+(f', less {less:.1f} t that now turns with the rings' if less else ''), 'LEDGER', group='released ship'))
        if less:
            removed.append(dict(item=f"{r['item']} (part)", t=less, why='This equipment stands in the ring rooms and is counted there.'))
    rows += ring_rows(s)
    parts, engine = production['ship_ledger_t'], production['ledger']
    for change, t in zip(changes['remove_production'], (parts['fortress_f_net'], engine['cradle_t'])):
        removed.append(dict(item=change['item'], t=t, why=change['why']))
    for name, t in engine['per_engine_t'].items():
        rows.append(row(f'four engines: {name.replace("_", " ")}', 4*t, 'fiji_crown.json, FICTIONAL_PRODUCTION', 'LEDGER', group='drive', x_m=-184.0))
    rows.append(row('drive hub', engine['hub_t'], 'fiji_crown.json, FICTIONAL_PRODUCTION', 'LEDGER', group='drive', x_m=-172.0))
    rows.append(row('surge injection', parts['surge_injection_system'], 'fiji_crown.json, FICTIONAL_PRODUCTION', 'LEDGER', group='drive', x_m=-175.0))
    rows.append(row('hotter radiators (FT-15)', parts['hot_upgrade_ft15'], 'fiji_crown.json, FICTIONAL_PRODUCTION', 'LEDGER', group='heat', x_m=-69.5))
    rows.append(row('ship structure with outer frame: tubes', frame['members_t'], 'outer_frame.json', 'CALCULATED', group='structure'))
    rows.append(row('ship structure with outer frame: joints', frame['joints_t'], 'outer_frame.json', 'CALCULATED', high=frame['joints_t']+82.0, group='structure'))
    rows.append(row('hull sleeves of the outer frame', 7.4, 'lab/studies/outer-frame', 'CALCULATED', group='structure', x_m=-30.0))
    shells = {n: 4*solid_m3(getattr(engine_collar, n)(s)) for n in ('petals_mesh', 'rim_mesh', 'throat_mesh', 'inner_face_mesh')}
    drawn_t = sum(shells.values())*CARBON_CARBON_KG_M3/1e3
    petals_only_t = (shells['petals_mesh']+shells['throat_mesh'])*CARBON_CARBON_KG_M3/1e3
    rows.append(row('engine armour (collars), solid as drawn', drawn_t, f'engine_collar.py: {sum(shells.values()):.1f} m3 of carbon-carbon; the earlier form weighed 75 t', 'CALCULATED',
                    min(75.07, petals_only_t), drawn_t, 'protection', -195.0))
    plates_m2 = sum(p['area_m2'] for p in stern_shield.plates(s))
    rows.append(row('stern shield plates', plates_m2*PLATE_KG_M2/1e3, f'stern_shield.py: {plates_m2:,.0f} m2 of the front layer\'s plate', 'CALCULATED', 1.0, 3.8, 'protection', -189.0))
    for a in changes['add']:
        rows.append(row(a['item'], a['t'], a['source'], a['class'], a['low'], a['high'], 'protection and rooms', a['x_m']))
    return rows, removed, changes['open'], dict(moved_t=moved, collar_m3=shells)


# ---------- flight -------------------------------------------------------------------------------------------------------------------------

def burns(ship, count=4):
    ratio = (ship['m0_kg']/ship['dry_kg'])**(1/count)
    masses = [ship['m0_kg']/ratio**i for i in range(count+1)]
    return [dict(days=(a-b)/ship['mdot_kg_s']/DAY_S, start_g=ship['thrust_n']/a/G0, end_g=ship['thrust_n']/b/G0, start_t=a/1e3, propellant_t=(a-b)/1e3)
            for a, b in zip(masses, masses[1:])]


def four_burn_share_of_c(ve_m_s, m0_t, end_t):
    return ve_m_s*math.log(m0_t/end_t)/4/C_M_S


def vessel(m0_t, end_t, ve_m_s, thrust_n):
    return dict(m0_kg=m0_t*1e3, dry_kg=end_t*1e3, ve_m_s=ve_m_s, thrust_n=thrust_n, mdot_kg_s=thrust_n/ve_m_s)


def more_propellant_for(share_of_c, ve_m_s, end_t, usable_t, tank_per_propellant, loaded_t, tank_length_m):
    low, high = 0.0, 2e5
    for _ in range(80):
        extra = (low+high)/2
        end = end_t+tank_per_propellant*extra
        low, high = (extra, high) if four_burn_share_of_c(ve_m_s, end+usable_t+extra, end) < share_of_c else (low, extra)
    return dict(propellant_t=high, tanks_t=tank_per_propellant*high, longer_tanks_m=tank_length_m*high/loaded_t)


# ---------- what the exhaust is made of, and the tanks --------------------------------------------------------------------------------------

def exhaust_speed(s, hydrogen_share):
    q = operating_point.p(s)
    exhausted_per_reacted = 1+(1/q['burnup']-1)*(1-q['recovery'])
    return math.sqrt(2*q['directed_efficiency']*q['dhe3_specific_energy_J_kg']/exhausted_per_reacted*(1-hydrogen_share))


def hydrogen_share(s, ve_m_s):
    return max(0.0, 1-(ve_m_s/exhaust_speed(s, 0.0))**2)


SPECIES = ('helium-3', 'deuterium', 'hydrogen')


def fill(vessels, wanted_kg, fill_max, density, keep_level):
    """Loads per vessel of one species mix: everything aboard, no vessel over its limit, no side moment of the whole load. None if it cannot be."""
    limits = [v['liquid_m3']*density[fuel_storage.INV_KEY[v['holds']]]*fill_max for v in vessels]
    groups = [[i for i, v in enumerate(vessels) if v['holds'] == kind] for kind in SPECIES]
    if any(wanted_kg[kind] > sum(limits[i] for i in group)+1e-6 for kind, group in zip(SPECIES, groups)):
        return None
    loads = [wanted_kg[v['holds']]*limit/sum(limits[i] for i in groups[SPECIES.index(v['holds'])]) for v, limit in zip(vessels, limits)]
    for _ in range(4000):
        side_y, side_z = (sum(m*v[a] for m, v in zip(loads, vessels)) for a in 'yz')
        scale = sum(limits)*700.0/len(SPECIES)
        loads = [m-keep_level*limit*(side_y*v['y']+side_z*v['z'])/scale for m, v, limit in zip(loads, vessels, limits)]
        for kind, group in zip(SPECIES, groups):
            for _ in range(6):
                loads = [min(max(m, 0.0), limit) for m, limit in zip(loads, limits)]
                if not group:
                    break
                missing = wanted_kg[kind]-sum(loads[i] for i in group)
                if abs(missing) < 1e-3:
                    break
                room = [(limits[i]-loads[i]) if missing > 0 else loads[i] for i in group]
                for i, free in zip(group, room):
                    loads[i] += missing*free/sum(room) if sum(room) else 0.0
    side = math.hypot(*(sum(m*v[a] for m, v in zip(loads, vessels)) for a in 'yz'))
    return dict(side_moment_t_m=side/1e3, vessels=[dict(name=v['name'].replace('Fuel_Tank_', ''), holds=v['holds'], t=m/1e3, full=m/limit*fill_max) for v, m, limit in zip(vessels, loads, limits)])


def mix_kg(s, total_kg, hydrogen):
    helium = operating_point.p(s)['he3_mass_share']
    return {'helium-3': total_kg*(1-hydrogen)*helium, 'deuterium': total_kg*(1-hydrogen)*(1-helium), 'hydrogen': total_kg*hydrogen}


def tanks(s, loaded_t, ve_m_s):
    density, full = fuel_storage.cfg(s)['density_kg_m3'], fuel_storage.fill_max(s)
    real = mass_model.tank_capacity(s)
    today = [dict(v, holds=v['species']) for v in real]
    wanted = mix_kg(s, loaded_t*1e3, hydrogen_share(s, ve_m_s))
    capacity = {k: sum(v['liquid_m3']*density[fuel_storage.INV_KEY[k]]*full for v in today if v['holds'] == k)/1e3 for k in SPECIES}
    volume_m3 = {k: wanted[k]/density[fuel_storage.INV_KEY[k]]/full for k in SPECIES}
    tried = []
    for count in range(1, 6):
        for chosen in itertools.combinations(range(len(real)), count):
            trial = [dict(v, holds='deuterium' if i in chosen else 'helium-3') for i, v in enumerate(real)]
            room = sum(trial[i]['liquid_m3'] for i in chosen)
            if room < volume_m3['deuterium'] or sum(v['liquid_m3'] for v in real)-room < volume_m3['helium-3']:
                continue
            tried.append((fill(trial, wanted, full, density, 1.0), chosen))
    tried.sort(key=lambda t: (round(t[0]['side_moment_t_m']), len(t[1])))
    species_now = {k: sum(v['liquid_m3'] for v in today if v['holds'] == k) for k in SPECIES}
    wsi = operating_point.species(s)
    together = fill(today, {'helium-3': wsi['helium_3'], 'deuterium': wsi['deuterium'], 'hydrogen': wsi['hydrogen']}, full, density, 1.0)
    return dict(hydrogen_share=hydrogen_share(s, ve_m_s), wanted_t={k: v/1e3 for k, v in wanted.items()}, capacity_today_t=capacity, needed_m3=volume_m3,
                volume_today_m3=species_now, all_vessels_m3=sum(species_now.values()), arrangements_that_hold_it=len(tried), best=tried[0][0] if tried else None,
                todays_mix_loaded_together=together)


def keeping_hydrogen(s, loaded_t, share):
    """One inner vessel for the curtain's hydrogen, the other three for deuterium, the nine outer ones for helium-3."""
    density, full = fuel_storage.cfg(s)['density_kg_m3'], fuel_storage.fill_max(s)
    wanted = mix_kg(s, loaded_t*1e3, share)
    outer, inner = (sum(v['liquid_m3'] for v in mass_model.tank_capacity(s) if v['name'].startswith(f'Fuel_Tank_{ring}')) for ring in 'OI')
    room_kg = {'helium-3': outer*density['helium_3']*full, 'deuterium': inner*3/4*density['deuterium']*full, 'hydrogen': inner/4*density['hydrogen']*full}
    return {k: dict(wanted_t=wanted[k]/1e3, room_t=room_kg[k]/1e3) for k in SPECIES}


# ---------- centre of mass, steering, rings ---------------------------------------------------------------------------------------------------

def one_ship_parts(s, rows, load, usable_t, loaded_t, left):
    """The WSI bodies with the one ship's rows in their places; propellant drains in proportion from the chosen vessels."""
    t_of = {r['item']: r['t'] for r in rows}
    gone = ('drive_package', 'circ001', 'PSA rotating ring', 'Hardening members', 'habitat_pressure', 'life_support_garden_medical@', 'water_radiation_shielding@ring')
    parts = [p for p in architecture.mass_parts(s, left) if not p['name'].startswith(gone) and p.get('owner') != 'propellant']
    frame = read('data/architecture/outer_frame.json')['summary']
    base_t = sum(p['m'] for p in parts if p.get('owner') == 'PSA structure')/1e3
    beams = outer_beams(s)
    beams_t = sum(p['m'] for p in beams)/1e3
    made = []
    for p in parts:
        m = p['m']
        if p.get('owner') == 'PSA structure':
            m *= (frame['members_t']+frame['joints_t']-beams_t)/base_t
        elif p['name'] in ('power_computers_steering_comms', 'workshop_spares_cargo', 'food_consumables'):
            m = t_of[p['name']]*1e3
        made.append(dict(p, m=m, I=tuple(i*m/p['m'] for i in p['I'])))
    made += beams
    for name, x in zip('AB', habitat_ring.centers(s)):
        made.append(mass_model._part(f'ring {name}', t_of[f'ring {name}, finished']*1e3, x-1, x+1, ['ring', habitat_ring.com(s)]))
    for r in rows:
        if r['x_m'] is not None:
            made.append(mass_model._part(r['item'], r['t']*1e3, r['x_m']-2, r['x_m']+2, ['cyl', 24.0 if r['group'] == 'drive' else 20.0]))
    vessels = {v['name'].replace('Fuel_Tank_', ''): v for v in mass_model.tank_capacity(s)}
    aboard = (loaded_t-usable_t*(1-left))/loaded_t
    for v in load['vessels']:
        tank = vessels[v['name']]
        m, (x0, x1) = v['t']*1e3*aboard, tank['x_shell']
        made.append(mass_model._part(v['name'], m, x0, x0+v['full']*aboard*(x1-x0), ['cyl', tank['a']], (tank['y'], tank['z'])))
    return made


def outer_beams(s):
    """Outer frame tubes as point masses at their middles, with their share of the joints."""
    data = read('data/architecture/outer_frame.json')
    nodes, sections, shift = data['nodes'], data['sections'], architecture.dx(s)
    joints = 1+data['summary']['joints_t']/data['summary']['members_t']
    sized_as = {plain: sized for sized, plain in data['family_names'].items()}
    made = []
    for family, size, start, end in data['members']:
        section = sections[f'{sized_as[family]}:{size}']
        a, b = nodes[start], nodes[end]
        mass = FRAME_KG_M3*2*math.pi*section['r']*section['t']*math.dist(a, b)*joints
        middle = [(u+v)/2 for u, v in zip(a, b)]
        made.append(dict(name='outer frame', m=mass, c=(middle[0]+shift, middle[1], middle[2]), I=(0.0, 0.0, 0.0), owner='outer frame'))
    return made


def states_of(parts_at):
    return [(left, mass_model.totals(parts_at(left))) for left in (1.0, 0.75, 0.5, 0.25, 0.0)]


def steering(s, states, thrust_n):
    offset_m = s['prototype']['nozzle_offset_m']
    couple = exterior_hardware.sizing(s)['rcs']['pitch_yaw_couple_N_m']
    made = []
    for left, total in states:
        inertia = max(total['I_pitch'], total['I_yaw'])
        made.append(dict(propellant_left=left, mass_t=total['mass_kg']/1e3, x_m=total['cg_m'][0], side_mm=1e3*total['lateral_m'], torque_MN_m=thrust_n*total['lateral_m']/1e6,
                         engine_difference=total['lateral_m']/offset_m, flip_min=math.sqrt(4*math.pi*inertia/couple)/60))
    return made


def rings(s, rows):
    made = ring_bays.finished_mass(s)
    spokes, locks = s['habitat_ring']['spokes_per_ring'], len(habitat_ring.lock_angles(s, 1))
    pin_m2 = math.pi*s['rotor_interface']['ring_lock_radius_m']**2
    omega, arm = habitat_ring.omega(s), habitat_ring.com(s)
    out = {}
    for label, kg in (('allowance, 165 t', 165e3), ('with corridors, 185 t', 165e3+made['corridors_kg']/2),
                      ('ring A, finished', rows[0]['t']*1e3), ('ring B, finished', rows[1]['t']*1e3)):
        momentum = kg*arm**2*omega
        out[label] = dict(t=kg/1e3, turning_MN_m_s=momentum/1e6, spin_MJ=momentum*omega/2e6, spin_up_kN_m=momentum/s['physics']['rotor_operations']['spin_up_time_s']/1e3,
                          **{f'{g:g} g': dict(ring_MN=kg*g*G0/1e6, spoke_kN=kg*g*G0/spokes/1e3, lock_pin_MN=kg*g*G0/locks/1e6, lock_pin_MPa=kg*g*G0/locks/pin_m2/1e6) for g in (0.25, 0.60, 1.5)})
    return dict(locks_per_ring=locks, spokes_per_ring=spokes, cases=out, untrimmed={k: v for k, v in made['rings'].items()})


# ---------- heat -------------------------------------------------------------------------------------------------------------------------------

def heat(s, ship, working_K):
    burn, q = operating_point.burn(s), operating_point.p(s)
    fusion_W = ship['thrust_n']*ship['ve_m_s']/2/q['directed_efficiency']
    absorbed_W = q['absorbed_fraction']*fusion_W
    store_J_K = ship_record.value(s, 'hot_loop_lithium_t')*1e3*s['vertex_engine']['structure']['lithium_cp_J_kgK']*2/3

    def until_too_hot_s(highest_K):
        temperature, seconds, step = working_K, 0.0, 0.1
        while temperature < highest_K and seconds < 36000:
            temperature += step*(absorbed_W-absorbed_W*2/3*(temperature/working_K)**4)/store_J_K
            seconds += step
        return seconds
    return dict(fusion_TW=fusion_W/1e12, jet_TW=fusion_W*q['directed_efficiency']/1e12, absorbed_GW=absorbed_W/1e9, absorbed_before_GW=burn['peak_absorbed_heat_W']/1e9,
                working_K=working_K, before_K=s['radiators']['temperature']['value'], limit_K=RADIATOR_LIMIT_K,
                two_blades_settle_at_K=working_K*1.5**0.25,
                blade_fault_s=dict(before=flight_exercises.lithium_too_hot_after_s(s), rise_100_K=until_too_hot_s(working_K+100),
                                   to_2400_K=until_too_hot_s(RADIATOR_LIMIT_K)),
                seen_brightness_ratio=math.exp(GREEN_LIGHT_K*(1/s['radiators']['temperature']['value']-1/working_K)),
                heat_per_m2_ratio=(working_K/s['radiators']['temperature']['value'])**4)


# ---------- everything ------------------------------------------------------------------------------------------------------------------------

def study(s):
    production = read('data/architecture/fiji_crown.json')['configurations']['FICTIONAL_PRODUCTION']
    rows, removed, still_open, notes = ledger(s)
    wsi = read('data/architecture/wsi_1_0.json')['ledger']
    loaded_t, usable_t = wsi['propellant_loaded_t'], wsi['propellant_usable_t']
    residual_t = loaded_t-usable_t
    dry = {k: sum(r[k] for r in rows) for k in ('low', 't', 'high')}
    ve, thrust_n = production['ve_m_s'], production['ship']['thrust_MN']*1e6
    ship = vessel(dry['t']+loaded_t, dry['t']+residual_t, ve, thrust_n)
    before = json.loads((ROOT/'data/simulations/wf_voyage_v1.json').read_text())['ship']
    planned = vessel(production['ship']['departure_t'], production['ship']['end_t'], ve, thrust_n)
    speed = {k: four_burn_share_of_c(ve, t+loaded_t, t+residual_t) for k, t in dry.items()}
    reserve_t = production['missions']['emergency']['propellant_t']*(ship['m0_kg']/planned['m0_kg'])**2
    held = four_burn_share_of_c(ve, ship['m0_kg']/1e3, ship['dry_kg']/1e3+reserve_t)
    curtain = CURTAIN_KG_S/ship['mdot_kg_s']
    ve_with_curtain = exhaust_speed(s, curtain)
    todays_hydrogen = hydrogen_share(s, before['ve_m_s'])
    per_propellant = wsi['tankage_t']/loaded_t
    load = tanks(s, loaded_t, ve)
    ring = [r for r in rows if r['group'] == 'rings']
    states = states_of(lambda left: one_ship_parts(s, rows, load['best'], usable_t, loaded_t, left))
    states_before = states_of(lambda left: architecture.mass_parts(s, left))
    recaught = exhaust_speed(s, curtain*(1-operating_point.p(s)['recovery']))
    tank_length_m = max(v['x1']-v['x0'] for v in mass_model.tank_capacity(s))
    distance_m = 3000*flight_exercises.voyage_scenario.AU_M
    trips = {name: [flight_exercises.round_trip(v, share, distance_m) for share in flight_exercises.OUTBOUND_SHARES_OF_C] for name, v in (('before', before), ('one_ship', ship))}
    return dict(
        status='STUDY (#436), Track F (FICTIONAL); changes no ship value', rows=rows, removed=removed, open=still_open, notes=notes,
        mass=dict(dry_t=dry, loaded_t=loaded_t, usable_t=usable_t, residual_t=residual_t, departure_t={k: v+loaded_t for k, v in dry.items()}, end_t={k: v+residual_t for k, v in dry.items()},
                  before_t=before['m0_kg']/1e3, planned_t=planned['m0_kg']/1e3, placed_parts_t=states[0][1]['mass_kg']/1e3),
        flight=dict(ship=ship, before=before, planned=planned, four_burn_share_of_c=speed, with_emergency_reserve=dict(reserve_t=reserve_t, share_of_c=held),
                    burns=burns(ship), burns_before=burns(before), burns_planned=burns(planned), at_a_quarter_g_MN=0.25*G0*ship['m0_kg']/1e6,
                    first_burn_to_cruise_days=dict(before=flight_exercises.burn_leg(before, before['m0_kg'], 0.016*C_M_S)[0]/DAY_S,
                                                                           one_ship=flight_exercises.burn_leg(ship, ship['m0_kg'], 0.016*C_M_S)[0]/DAY_S),
                    oort_trips=trips),
        fuel=dict(pure_fuel_ve_m_s=exhaust_speed(s, 0.0), hydrogen_share_before=todays_hydrogen, curtain_share_of_flow=curtain, ve_with_curtain_m_s=ve_with_curtain,
                  four_burn_with_curtain=four_burn_share_of_c(ve_with_curtain, ship['m0_kg']/1e3, ship['dry_kg']/1e3),
                  ve_with_curtain_caught_m_s=recaught, four_burn_with_curtain_caught=four_burn_share_of_c(recaught, ship['m0_kg']/1e3, ship['dry_kg']/1e3),
                  keeping_the_curtains_hydrogen=keeping_hydrogen(s, loaded_t, curtain*(1-operating_point.p(s)['recovery'])),
                  four_burn_with_todays_mix=four_burn_share_of_c(before['ve_m_s'], ship['m0_kg']/1e3, ship['dry_kg']/1e3), tanks=load),
        keep_speed={name: more_propellant_for(goal, ve, ship['dry_kg']/1e3, usable_t, per_propellant, loaded_t, tank_length_m) for name, goal in (('0.0157 c', production['ship']['four_burn_v_c']), ('0.016 c', 0.016))},
        steering=steering(s, states, thrust_n), steering_before=steering(s, states_before, before['thrust_n']), ring_loads=rings(s, ring), heat=heat(s, ship, production['ship']['hot_T_needed_K']))


# ---------- what changes for visitors -------------------------------------------------------------------------------------------------------

HELM, EXERCISES, COOLING = '`wf_voyage_v1.json` (voyage_scenario.py)', '`wf_flight_exercises_v1.json`', '`wf_cooling_exercise_v1.json`'


def changes(s, made):
    flight, fuel, warm = made['flight'], made['fuel'], made['heat']
    old, new, mass = flight['before'], flight['ship'], made['mass']
    voyages = json.loads((HERE/'results/voyages.json').read_text())
    faults = {f['id']: f['limit_s'] for f in json.loads(flight_exercises.OUTPUT.read_text())['delay']['faults']}
    assert abs(faults['blade']-warm['blade_fault_s']['before']) < 0.2
    after = lambda v, hours: v['ve_m_s']*math.log(v['m0_kg']/(v['m0_kg']-v['mdot_kg_s']*hours*3600))/1e3
    mix = {True: made['fuel']['tanks']['wanted_t'], False: read('data/architecture/wsi_1_0.json')['ledger']['loaded_by_species_t']}
    flow = operating_point.burn(s)
    flow_before = {'helium-3': flow['reacted_he3_kg'], 'deuterium': flow['reacted_d_kg']}
    lines = [
        ('Helm and website', 'mass at departure', f"{old['m0_kg']/1e3:,.0f} t", f"{new['m0_kg']/1e3:,.0f} t", HELM+', mentor-facts.json, science_values.py'),
        ('Helm and website', 'mass with empty tanks', f"{old['dry_kg']/1e3:,.0f} t", f"{new['dry_kg']/1e3:,.0f} t", HELM),
        ('Helm and website', 'push', f"{old['thrust_n']/1e6:.1f} MN", f"{new['thrust_n']/1e6:.1f} MN", HELM+', science_values.py, story_mission.py and mission.js ("21.77 MN")'),
        ('Helm and website', 'exhaust speed', f"{old['ve_m_s']/1e3:,.0f} km/s", f"{new['ve_m_s']/1e3:,.0f} km/s", HELM+', mentor-facts.json'),
        ('Helm and website', 'propellant used per second', f"{old['mdot_kg_s']:.2f} kg", f"{new['mdot_kg_s']:.2f} kg", HELM),
        ('Helm and website', 'push felt, first to last burn', f"{flight['burns_before'][0]['start_g']:.2f} to {flight['burns_before'][-1]['end_g']:.2f} g", f"{flight['burns'][0]['start_g']:.2f} to {flight['burns'][-1]['end_g']:.2f} g", 'helm gauges, MODEL.md'),
        ('Burn exercise', 'first burn to 0.016 c', f"{flight['first_burn_to_cruise_days']['before']:.1f} days", f"{flight['first_burn_to_cruise_days']['one_ship']:.1f} days", EXERCISES+', burn_exercise.gd'),
        *(('Burn exercise', f'speed after {h} h', f'{after(old, h):.1f} km/s', f'{after(new, h):.1f} km/s', EXERCISES) for h in flight_exercises.BURN_HOURS),
        ('Way home exercise', 'four equal burns', '0.0160 c', f"{flight['four_burn_share_of_c']['t']:.4f} c", EXERCISES+', return_exercise.gd'),
    ]
    for before, now in zip(flight['oort_trips']['before'], flight['oort_trips']['one_ship']):
        said = lambda trip: f"home at {trip['home']['speed_share_of_c']:.4f} c, {trip['years']:.1f} years, {trip['left_share']:.0%} left" if trip['home'] else 'no way home'
        lines.append(('Way home exercise', f"Oort cloud, out at {before['out']['speed_share_of_c']:.3f} c", said(before), said(now), EXERCISES))
    for name, trip in voyages['before']['promised'].items():
        now = voyages['one_ship']['promised'][name]
        if 'days' in trip and 'days' in now:
            lines.append(('Helm, flight times', name.capitalize().replace('_', ' '), f"{trip['days']:.1f} days", f"{now['days']:.1f} days", 'voyage.gd, chart table'))
    lines += [
        ('Helm, flight times', 'Venus on day 0', 'way opens in 6 days', 'way opens in 12 days', 'voyage.gd, Sun clearance'),
        ('Cooling practice', 'a blade stops: time until 100 K too hot', f"{warm['blade_fault_s']['before']:.0f} s", f"{warm['blade_fault_s']['rise_100_K']:.0f} s", COOLING+', '+EXERCISES),
        ('Cooling practice', 'the same, until the 2,400 K limit', 'no such limit', f"{warm['blade_fault_s']['to_2400_K']:.0f} s", COOLING),
        ('Radiators', 'temperature of the hot blades', f"{warm['before_K']:,.0f} K", f"{warm['working_K']:,.0f} K", 'home_ignition.py, heat_rejection.py, mentor-facts.json, materials'),
        ('Radiators', 'brightness to the eye', '1', f"about {warm['seen_brightness_ratio']:.0f} times", 'same; colour moves from orange to yellow-white'),
        ('Radiators', 'heat the drive leaves in the ship', f"{warm['absorbed_before_GW']:.1f} GW", f"{warm['absorbed_GW']:.1f} GW", COOLING+', mentor-facts.json'),
        ('Engine pages', 'jet power', f"{old['thrust_n']*old['ve_m_s']/2e12:,.0f} TW", f"{warm['jet_TW']:,.0f} TW", 'mentor-facts.json, story_ignite.py, story_fortress.py'),
        ('Engine pages', 'fusion power', f"{old['thrust_n']*old['ve_m_s']/2e12/operating_point.p(s)['directed_efficiency']:,.0f} TW", f"{warm['fusion_TW']:,.0f} TW", 'science_values.py'),
        *(('Fuel pages and tanks', f'{k} aboard', f'{mix[False][k]:,.0f} t', f'{mix[True][k]:,.0f} t', 'FUEL_SYSTEM.md, fuel_storage.py, tank names and signs') for k in SPECIES),
        *(('Fuel pages and tanks', f'{k} flow', f"{old['mdot_kg_s']*flow_before[k]/flow['expelled_kg']:.2f} kg/s", f"{new['mdot_kg_s']*mix[True][k]/mass['loaded_t']:.2f} kg/s", 'fuel_system.py, pipe bores') for k in ('helium-3', 'deuterium')),
        ('Rings', 'turning mass of both rings', '330 t (370 t with corridors)', f"{sum(r['t'] for r in made['rows'] if r['group'] == 'rings'):.0f} t", 'habitat_ring.py, rotor_sizing, habitat_mentor.py'),
        ('Steering', 'half turn on the small jets, at departure', f"{made['steering_before'][0]['flip_min']:.0f} min", f"{made['steering'][0]['flip_min']:.0f} min", 'attitude.py, Manual (the helm turns at a chosen 0.6 deg/s)'),
    ]
    return [dict(zip(('where', 'what', 'before', 'one_ship', 'source'), line)) for line in lines]


def table(headings, lines):
    return '\n'.join(['| '+' | '.join(headings)+' |', '|'+' --- |'*len(headings), *('| '+' | '.join(str(c) for c in line)+' |' for line in lines)])


def tables(made):
    rows, mass = made['rows'], made['mass']
    end = [('**Dry ship**', *(f"**{mass['dry_t'][k]:,.1f}**" for k in ('t', 'low', 'high')), '', ''), ('Propellant', f"{mass['loaded_t']:,.1f}", '', '', 'LEDGER', "today's tanks, full"),
           ('**Departure**', *(f"**{mass['departure_t'][k]:,.1f}**" for k in ('t', 'low', 'high')), '', '')]
    return '\n\n'.join([
        '# The one ship, row by row', 'Written by `study.py`; tonnes. Low and high are given only where the value is not a released row.', '## Ledger',
        table(('Row', 't', 'low', 'high', 'class', 'from'), [(r['item'].split(' (restart')[0], f"{r['t']:,.2f}", f"{r['low']:,.1f}" if r['low'] != r['t'] else '', f"{r['high']:,.1f}" if r['high'] != r['t'] else '', r['class'], r['source']) for r in rows]+end),
        '## Taken out', table(('Row', 't', 'why'), [(r['item'], f"{r['t']:,.1f}", r['why']) for r in made['removed']]),
        '## Not in the ledger yet', table(('What', 'why it matters'), made['open'].items()),
        '## What changes in the game and on the website', table(('Where', 'What', 'Today', 'One ship', 'Comes from'), [tuple(c.values()) for c in made['changes']]),
    ])+'\n'


def main():
    ship_spec = spec.load(ROOT)[0]
    made = study(ship_spec)
    made['changes'] = changes(ship_spec, made)
    (HERE/'results/one_ship.json').write_text(json.dumps(made, indent=1, default=float)+'\n')
    (HERE/'TABLES.md').write_text(tables(made))
    mass, flight = made['mass'], made['flight']
    print(f"dry {mass['dry_t']['t']:,.0f} t, departure {mass['departure_t']['t']:,.0f} t, four burns at {flight['four_burn_share_of_c']['t']:.4f} c")


if __name__ == '__main__':
    main()
