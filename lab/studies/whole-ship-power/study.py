"""Whole-ship power (#441): loads with the new rooms, one rating, the engine-off source, the switch-off order, the stores and the restart.

    python3 lab/studies/whole-ship-power/study.py
"""
import json
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'lab/studies/ship-systems-architecture/archive/phase2')]

import eps_b  # noqa: E402
import fuel_loads  # noqa: E402
import power_loads  # noqa: E402
import ring_provisions  # noqa: E402
import ring_services  # noqa: E402
from spec import load  # noqa: E402

J_PER_KWH = 3.6e6
DAY_S = 86400.0
ZERO = (0.0, 0.0, 0.0)
PLANT_ROWS = ('L2 ',)
OPEN_COAST_LOADS = ('PROT.DEF_FIELD_SERVICES', 'PROP.DRIVE_STANDBY')


def read_json(path):
    return json.loads((ROOT/path).read_text())


def read_toml(path):
    return tomllib.loads(Path(path).read_text())


def plus(*bands):
    return tuple(sum(values) for values in zip(*bands))


def times(band, factor):
    return tuple(value*factor for value in band)


def generation(consumed_W, pmad_loss):
    return tuple(W*(1.0+loss) for W, loss in zip(consumed_W, pmad_loss))


# ---------- loads --------------------------------------------------------------------------------------------------------------------------

def farm_lamps_W(provisions):
    installed_W = average_W = 0.0
    for bed in provisions['layout']['farms']['beds']:
        if bed['lamp'] == 'GARDEN':
            continue
        crop = provisions['crop'][bed['crop']]
        lamp_W = ring_provisions.lamp_power_W(provisions, crop, bed['area_m2'])
        installed_W += lamp_W
        average_W += lamp_W*crop['photoperiod_h']/24.0
    return installed_W, average_W


def room_loads(allow, ledger):
    rooms = [dict(r, W=tuple(map(float, r['W']))) for r in allow['room']]
    ring_W = plus(*(r['W'] for r in rooms if r['where'] != 'spine'))
    spine_W = plus(*(r['W'] for r in rooms if r['where'] == 'spine'))
    pumped = next(r['W'] for r in ledger['loads'] if r['id'] == 'TMS.RING_HEAT_PUMPS')
    pump_share = pumped[1]/(ledger['heat_W']['RING_COLD'][1]-pumped[1])
    heat_pump_W = times(ring_W, pump_share)
    rooms.append(dict(id='ROOM_HEAT_PUMPS', title='Heat pumps for the heat of the new ring rooms', where='both rings', W=heat_pump_W,
                      priority='ESSENTIAL', source='same share as in the load model'))
    return rooms, dict(ring_W=ring_W, spine_W=spine_W, heat_pump_W=heat_pump_W, total_W=plus(ring_W, spine_W, heat_pump_W))


def cooler_growth_W(s, ledger, one_ship):
    stage = fuel_loads.q(s)['cooling']
    area_m2 = {v['name'].replace('Fuel_Tank_', ''): v['envelope_area_m2'] for v in fuel_loads.vessels(s)}
    new_helium3 = [v['name'] for v in one_ship['fuel']['tanks']['best']['vessels']
                   if v['holds'] == 'helium-3' and not v['name'].endswith('He3')]
    freed = [v['name'] for v in one_ship['fuel']['tanks']['best']['vessels']
             if v['holds'] != 'helium-3' and v['name'].endswith('He3')]
    extra_area_m2 = sum(area_m2[n] for n in new_helium3)-sum(area_m2[n] for n in freed)
    nominal_W = extra_area_m2*stage['he3_stage_flux_W_m2']*stage['support_factor']*stage['he3_W_per_W']
    today = next(r['W'] for r in ledger['loads'] if r['id'] == 'TMS.CRYOCOOLERS')
    return new_helium3, freed, times(today, nominal_W/today[1])


def states(ledgers, rooms, coolers_W, pmad_loss):
    out = {}
    for state_id, ledger in ledgers.items():
        if ledger['kind'] == 'BOUNDING' or ledger['generation_W'][1] <= 0:
            continue
        survival = state_id.startswith('SURVIVAL')
        rooms_W = plus(ZERO, *(r['W'] for r in rooms if not survival or r['priority'] == 'ESSENTIAL'))
        runs_coolers = any(r['id'] == 'TMS.CRYOCOOLERS' for r in ledger['loads'])
        added_W = plus(rooms_W, coolers_W if runs_coolers else ZERO)
        out[state_id] = dict(model_W=ledger['generation_W'], with_rooms_W=plus(ledger['generation_W'], generation(added_W, pmad_loss)))
    return out


# ---------- shedding and stores -------------------------------------------------------------------------------------------------------------

def coast_loads(ledger, rooms, coolers_W):
    loads = [dict(id=r['id'], W=r['W'], priority=r['priority']) for r in ledger['loads'] if r['role'] == 'CONT' and not r['replaced_by']]
    for r in loads:
        if r['id'] == 'TMS.CRYOCOOLERS':
            r['W'] = plus(r['W'], coolers_W)
    return loads+[dict(id=r['id'], W=r['W'], priority=r['priority']) for r in rooms]


def shedding(allow, ledger, rooms, coolers_W, pmad_loss, survival_W):
    left = coast_loads(ledger, rooms, coolers_W)
    rows = [dict(id='ALL', title='Everything on', note='', W=generation(plus(*(r['W'] for r in left)), pmad_loss))]
    for step in allow['shedding']['steps']:
        left = [r for r in left if r['priority'] not in step['priorities'] and r['id'] not in step['ids']]
        W = survival_W if step['id'] == 'QUIET' else generation(plus(*(r['W'] for r in left)), pmad_loss)
        rows.append(dict(id=step['id'], title=step['title'], note=step['note'], W=W))
    return rows


def hours(store_J, load_W):
    return tuple(store_J/W/3600.0 for W in reversed(load_W))


def store_endurance(s, allow, rows, all_states):
    services = ring_services.params(s)
    separation = read_json('lab/studies/wsi-architecture/results/separation.json')
    ring, refuge = separation['ring_store'], separation['refuge_store']
    discharge = sorted(s['power']['loads']['storage']['discharge_efficiency'])[1]
    depth = allow['survival_proposal']['depth_of_discharge']
    usable_J = dict(battery=s['power']['storage']['main_battery']['usable_energy_Wh']*3600.0*discharge,
                    ring_packs_in_game=2*services['pack_Wh']*3600.0, ring_stores=2*ring['installed_kWh']*depth*J_PER_KWH,
                    refuge=refuge['installed_kWh']*depth*J_PER_KWH)
    loads = {r['title']: r['W'] for r in rows}
    loads.update({state: all_states[state]['with_rooms_W'] for state in ('COAST_HV_TRIGGERED', 'HIGH_THRUST', 'DOCKED', 'MAINTENANCE')})
    table = {name: {store: hours(J, W) for store, J in usable_J.items()} for name, W in loads.items()}
    survival_W = sum(e['W'] for e in services['equipment'] if e['survival'])
    own = dict(ring_packs_all_survival_machines_h=services['pack_Wh']/survival_W, survival_machines_W=survival_W,
               ring_store_h=ring['installed_kWh']*depth*1e3/ring['load_W'], ring_store_load_W=ring['load_W'],
               refuge_h=refuge['installed_kWh']*depth*1e3/refuge['load_W'], refuge_load_W=refuge['load_W'],
               battery_crew_alive_and_spine_warm_h=hours(usable_J['battery'], plus(rows[-1]['W'], (allow['spine']['heat_W'],)*3)))
    return usable_J, table, own


# ---------- rating and sources --------------------------------------------------------------------------------------------------------------

def rating(allow, all_states, open_W, pmad_loss):
    plant = allow['l2_plant']
    firm_W = allow['counts']['firm_units']*plant['unit_We']
    by_radiator_W = (plant['radiator_W']-plant['bulkhead_leak_W'])/plant['unit_reject_W']*plant['unit_We']
    coast_W = all_states['COAST_LOW_V']['with_rooms_W']
    coast_all_open_W = plus(coast_W, generation(open_W, pmad_loss))
    active_W = all_states['COAST_HV_TRIGGERED']['with_rooms_W']
    burn_W = all_states['HIGH_THRUST']['with_rooms_W']
    return dict(firm_W=firm_W, installed_W=plant['units']*plant['unit_We'], radiator_limit_W=by_radiator_W,
                radiator_limit_without_leak_W=plant['radiator_W']/plant['unit_reject_W']*plant['unit_We'], coast_W=coast_W,
                coast_with_open_loads_W=coast_all_open_W, firm_margin_W=tuple(firm_W-W for W in reversed(coast_all_open_W)),
                one_unit_W=plant['unit_We'], active_defence_gap_W=active_W[1]-firm_W,
                active_defence_time_share=(firm_W-coast_W[1])/(active_W[1]-coast_W[1]), burn_from_drive_W=burn_W[1]-firm_W)


def sources(s, allow, firm_W, coast_W):
    plant = allow['l2_plant']
    released = read_json('data/architecture/wsi_1_0.json')['ledger']['rows']
    drawn = [(r['item'], r['t']) for r in released if r['item'].startswith(PLANT_ROWS)]
    emissivity, area_m2 = s['radiators']['zones']['emissivity'], s['radiators']['effective_area']['value']
    running = allow['counts']['firm_units']
    fusion = [eps_b.fusion_plant(plant['unit_We'], i, area_m2, emissivity) for i in range(3)]
    flown = read_json('lab/studies/one-ship/results/one_ship.json')
    jet_W = flown['heat']['jet_TW']*1e12*allow['engine_idle']['hot_loop_keep_liquid_W']/(flown['heat']['absorbed_GW']*1e9)
    ship = flown['flight']['ship']
    share = jet_W/(flown['heat']['jet_TW']*1e12)
    battery_kg_per_year = coast_W[1]*365.25*24/s['power']['storage']['main_battery']['specific_energy_Wh_kg']
    return dict(
        fission=dict(rows=drawn, t=sum(t for _, t in drawn), reject_MW=running*plant['unit_reject_W']/1e6, T_K=896.0),
        fusion=dict(t=tuple(plant['units']*f['mass_kg']/1e3 for f in fusion), reject_MW=tuple(running*f['waste_W']/1e6 for f in fusion),
                    T_K=fusion[1]['T_rej_K']),
        main_engine=dict(t=0.0, jet_TW=jet_W/1e12, share_of_full_power=share, thrust_kN=ship['thrust_n']*share/1e3,
                         fuel_t_per_day=ship['mdot_kg_s']*share*DAY_S/1e3, reject_GW=allow['engine_idle']['hot_loop_keep_liquid_W']/1e9),
        battery_only_t_per_year=battery_kg_per_year/1e3)


# ---------- restart -------------------------------------------------------------------------------------------------------------------------

def restart(s, allow, ledgers, items, rooms, coolers_W, pmad_loss, firm_W, coast_W):
    today = power_loads.storage(s, ledgers, items)
    usage = s['power']['loads']['storage']
    discharge = min(usage['discharge_efficiency'])
    loads = [r for r in ledgers['BLACK_START']['loads'] if r['id'] != 'EPS.PULSE_CHARGE']
    essential_rooms_W = plus(ZERO, *(r['W'] for r in rooms if r['priority'] in ('ESSENTIAL', 'MISSION')))
    services_W = generation(plus(essential_rooms_W, *(r['W'] for r in loads)), pmad_loss)
    resting_W = generation(plus(essential_rooms_W, *(r['W'] for r in loads if r['id'] != 'TMS.CRYOCOOLERS')), pmad_loss)
    hold_kWh = resting_W[2]*usage['black_start_hold_h']/discharge/1e3
    pulse_kWh = today['kWh']['pulse_bank_recharge']
    engine = read_json('data/architecture/fiji_crown.json')['configurations']['FICTIONAL_PRODUCTION']['operations']['energy']
    bank_J, field_J = engine['bank_each_TJ']*1e12, engine['field_each_TJ']*1e12
    hub_t = read_json('data/architecture/fiji_crown.json')['configurations']['FICTIONAL_PRODUCTION']['ledger']['hub_t']
    battery_Wh_kg = s['power']['storage']['main_battery']['specific_energy_Wh_kg']
    spare_W = firm_W-plus(services_W, generation(coolers_W, pmad_loss))[1]
    return dict(model_reserve_kWh=today['kWh']['black_start_reserve'], model_left_kWh=today['kWh']['ride_through'],
                services_W=services_W, services_coolers_resting_W=resting_W, hold_kWh=hold_kWh, pulse_kWh=pulse_kWh,
                reserve_kWh=hold_kWh+pulse_kWh, ride_through_kWh=today['kWh']['main_usable']-hold_kWh-pulse_kWh,
                ride_through_everything_on_min=(today['kWh']['main_usable']-hold_kWh-pulse_kWh)*sorted(usage['discharge_efficiency'])[1]/(coast_W[1]/1e3)*60.0,
                unit_start_kWh=allow['restart']['unit_start_kWh'], unit_pack_kWh=allow['restart']['pack_kWh_per_unit'],
                field_each_MWh=field_J/3.6e9, bank_each_MWh=bank_J/3.6e9, field_over_battery=4*field_J/3.6e9/2.0,
                spare_W=spare_W, fill_one_empty_bank_h=bank_J/spare_W/3600.0, fill_pair_h=2*bank_J/spare_W/3600.0,
                top_up_after_burn_h=4*(bank_J-field_J)/spare_W/3600.0, charge_h_all=engine['charge_h_all_sequential'],
                hub_t=hub_t, banks_as_battery_t=4*bank_J/3600.0/battery_Wh_kg/1e3)


def cut(value):
    if isinstance(value, float):
        return float(f'{value:.5g}')
    if isinstance(value, dict):
        return {k: cut(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [cut(v) for v in value]
    return value


def survival_proposal(allow):
    separation = read_json('lab/studies/wsi-architecture/results/separation.json')
    ring, refuge = separation['ring_store'], separation['refuge_store']
    plan = allow['survival_proposal']
    return dict(packs=plan['packs'], endurance_h=plan['endurance_h'], capacity_kWh=2*ring['installed_kWh']+refuge['installed_kWh'],
                mass_t=2*plan['ring_store_t']+plan['refuge_store_t'])


def main():
    s = load()[0]
    allow = read_toml(HERE/'allowances.toml')
    items = power_loads.items(s)
    ledgers = power_loads.ledgers(s, I=items)
    pmad_loss = tuple(s['power']['loads']['pmad_loss_fraction'])
    coast = ledgers['COAST_LOW_V']
    rooms, room_totals = room_loads(allow, coast)
    one_ship = read_json('lab/studies/one-ship/results/one_ship.json')
    new_helium3, freed, coolers_W = cooler_growth_W(s, coast, one_ship)
    all_states = states(ledgers, rooms, coolers_W, pmad_loss)
    coast_W = all_states['COAST_LOW_V']['with_rooms_W']
    open_W = plus(*(items[i]['planning_W'] for i in OPEN_COAST_LOADS))
    rated = rating(allow, all_states, open_W, pmad_loss)
    rows = shedding(allow, coast, rooms, coolers_W, pmad_loss, all_states['SURVIVAL_CREW']['with_rooms_W'])
    usable_J, endurance, own = store_endurance(s, allow, rows, all_states)
    farms = farm_lamps_W(read_toml(ROOT/'data/ring_provisions.toml'))
    result = dict(
        status='STUDY (#441), Track F, PROTOTYPE; changes no ship value', rooms=rooms, room_totals=room_totals,
        farm_lamps=dict(installed_W=farms[0], average_W=farms[1]),
        coolers=dict(new_helium3_tanks=new_helium3, freed=freed, added_W=coolers_W), states=all_states, open_coast_loads_W=open_W, rating=rated,
        sources=sources(s, allow, rated['firm_W'], coast_W), shedding=rows,
        stores=dict(usable_kWh={k: J/J_PER_KWH for k, J in usable_J.items()}, hours=endurance, own_loads=own),
        survival_proposal=survival_proposal(allow),
        restart=restart(s, allow, ledgers, items, rooms, coolers_W, pmad_loss, rated['firm_W'], coast_W))
    (HERE/'results/whole_ship_power.json').write_text(json.dumps(cut(result), indent=1)+'\n')
    return cut(result)


if __name__ == '__main__':
    print(json.dumps({k: v for k, v in main().items() if k != 'rooms'}, indent=None))
