"""The one record of the ship: masses, propellant, push, exhaust speed, hot-loop limits and ring masses, each with its source and status.

    python3 src/wayfarer/ship_record.py [configuration]      # prints the record

FLOWN names the ship that flies. Calculations, the game's data files and the website read it through flown(s): the parameters with the record's
values in the places where operating_point, architecture, mass_model and the exercises look for them. No figure is typed here; every row reads the
file that owns it. Studies and older ships keep their own inputs (the vertex_ modules, operating_point.research_mission, lab/) and never read this
record; operating_point.py itself stays unchanged, because published evidence is stamped with its source.
Standard library only.
"""
import copy
import json
import math
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import architecture
import habitat_ring
import operating_point
import ring_bays

ROOT = Path(__file__).resolve().parents[2]
RELEASED = 'WSI-1.1'
FLOWN = RELEASED

HOT_LOOP_ROW = 'hot loop H6a'
CORRIDOR_ROWS = 'circ001@ring_'
PARAMETERS = 'data/wayfarer_3d.toml'
SPECIES = {'helium-3': 'helium_3_t', 'deuterium': 'deuterium_t', 'hydrogen': 'hydrogen_t'}


class Row(NamedTuple):
    label: str
    value: float
    unit: str
    source: str
    status: str


@lru_cache(maxsize=2)
def _crown(path):
    return json.loads((ROOT/path).read_text())


def crown_configurations(s):
    return _crown(s['fiji_crown']['configurations'])['configurations']


def configurations(s):
    return (RELEASED, *crown_configurations(s))


def _from_ledger(s, path):
    ledger = architecture.config(s)['ledger']
    status = f"PROTOTYPE, {architecture.config(s)['provenance']['config_id']}"
    return lambda label, key, unit='t': Row(label, ledger[key], unit, f'{path} ledger.{key}', status)


def _shared(s):
    """What every configuration has in common: the tanks and their filling, the rings and the lithium of the hot loop."""
    path = s['architecture']['config']; ledger = architecture.config(s)['ledger']; of_ledger = _from_ledger(s, path)
    status = of_ledger('', 'dry_t').status; rings = s['physics']['rotor_sizing']; built = ring_bays.finished_mass(s)
    corridors_t = sum(r['t'] for r in ledger['rows'] if r['item'].startswith(CORRIDOR_ROWS))
    lithium_t = next(r['t'] for r in ledger['rows'] if r['item'] == HOT_LOOP_ROW)
    return dict(
        tankage_t=of_ledger('Tanks, empty', 'tankage_t'),
        propellant_loaded_t=of_ledger('Propellant aboard at departure', 'propellant_loaded_t'),
        propellant_reserve_t=of_ledger('Propellant that stays in the tanks', 'residual_reserve_t'),
        **{key: Row(f'{species.capitalize()} aboard', ledger['loaded_by_species_t'][species], 't', f'{path} ledger.loaded_by_species_t', status)
           for species, key in SPECIES.items()},
        rings_t=Row('Both rings turning, as every budget counts them', rings['mass_kg']/1e3, 't', f'{PARAMETERS} physics.rotor_sizing', rings['canon_status']),
        ring_corridors_t=Row('Corridors of both rings', corridors_t, 't', f'{path} ledger.rows {CORRIDOR_ROWS}*', status),
        rings_built_t=Row('Both rings as built and furnished, in no budget yet', built['turning_kg']/1e3, 't', 'ring_bays.finished_mass', built['status']),
        hot_loop_lithium_t=Row('Lithium in the hot loop, to the whole tonne', float(round(lithium_t)), 't', f'{path} ledger.rows {HOT_LOOP_ROW}', status),
    )


def _released(s):
    of_ledger = _from_ledger(s, s['architecture']['config']); point = s['physics']['operating_point']; radiators = s['radiators']
    at_point = lambda label, key, unit: Row(label, point[key], unit, f'{PARAMETERS} physics.operating_point.{key}', point['canon_status'])
    of_radiator = lambda label, key, unit: Row(label, radiators[key]['value'], unit, f'{PARAMETERS} radiators.{key}', radiators[key]['canon_status'])
    return dict(
        departure_t=of_ledger('Ship at departure', 'departure_t'),
        end_of_mission_t=of_ledger('Ship after the fourth burn', 'end_of_mission_t'),
        dry_t=of_ledger('Ship without propellant', 'dry_t'),
        thrust_N=Row('Full push of the four engines', operating_point.power_cap_N(s), 'N', 'operating_point.power_cap_N', point['canon_status']),
        exhaust_speed_m_s=at_point('Exhaust speed', 'exhaust_velocity_m_s', 'm/s'),
        absorbed_share=at_point('Share of the fusion power that heats the ship', 'absorbed_fraction', ''),
        hot_loop_drive_share=at_point('Share of the hot radiators kept for the drive', 'hot_share', ''),
        hot_loop_K=of_radiator('Hot radiator temperature', 'temperature', 'K'),
        hot_radiator_m2=of_radiator('Effective hot radiator area', 'effective_area', 'm2'),
        **_shared(s))


def _with_crown(s, name):
    """A configuration of the four Fiji engines on the released ship: same tanks, its own engines, push, exhaust speed and hotter loop."""
    path = s['fiji_crown']['configurations']; crown = _crown(path); chosen = crown['configurations'][name]; ship = chosen['ship']
    status = f"{chosen['track']}, {name}"; released = _released(s); kept_area = crown['root']['hot_area_share']
    of_ship = lambda label, key, unit, scale=1.0: Row(label, ship[key]*scale, unit, f'{path} {name}.ship.{key}', status)
    return dict(
        released,
        departure_t=of_ship('Ship at departure', 'departure_t', 't'),
        end_of_mission_t=of_ship('Ship after the fourth burn', 'end_t', 't'),
        dry_t=of_ship('Ship without propellant', 'dry_t', 't'),
        thrust_N=of_ship('Full push of the four engines', 'thrust_MN', 'N', 1e6),
        exhaust_speed_m_s=Row('Exhaust speed', chosen['ve_m_s'], 'm/s', f'{path} {name}.ve_m_s', status),
        hot_loop_K=of_ship('Hot radiator temperature', 'hot_T_needed_K', 'K'),
        hot_radiator_m2=released['hot_radiator_m2']._replace(value=released['hot_radiator_m2'].value*kept_area, status=status,
                                                           source=f"{released['hot_radiator_m2'].source} x {path} root.hot_area_share"),
    )


def record(s, configuration=None):
    """{name: Row} of a configuration, by default the one that flies."""
    if is_flown(s):
        return s['ship_record']['rows']
    name = configuration or FLOWN
    return _released(s) if name == RELEASED else _with_crown(s, name)


def value(s, name):
    return record(s)[name].value


def is_flown(s):
    return 'ship_record' in s


def flown(s, configuration=None):
    """The parameters of the ship that flies. Sources stay untouched; a view of them is returned as it is. Without an enabled architecture there
    is no record (the pre-WSI research ship) and the parameters themselves are returned."""
    if is_flown(s) or not architecture.enabled(s):
        return s
    name = configuration or FLOWN; rows = record(s, name); held = {k: row.value for k, row in rows.items()}
    view = dict(s, ship_record=dict(configuration=name, rows=rows), architecture=dict(s['architecture']), physics=dict(s['physics']), radiators=dict(s['radiators']))
    released = architecture.config(s)
    view['architecture']['flown_ledger'] = {**released['ledger'], **{k: held[k] for k in ('departure_t', 'end_of_mission_t', 'dry_t', 'tankage_t')},
                                            'config_id': released['provenance']['config_id'] if name == RELEASED else name}
    for key, held_key in (('temperature', 'hot_loop_K'), ('effective_area', 'hot_radiator_m2')):
        view['radiators'][key] = dict(s['radiators'][key], value=held[held_key])
    view['physics']['operating_point'] = dict(s['physics']['operating_point'], exhaust_velocity_m_s=held['exhaust_speed_m_s'],
                                              absorbed_fraction=held['absorbed_share'], hot_share=held['hot_loop_drive_share'])
    _rate_engines(view, held['thrust_N'])
    _load_rings(view, held['rings_t']*1e3)
    return view


def _rate_engines(view, thrust_N):
    """operating_point.power_cap_N derives the push from a reference departure mass; give it the one that yields the record's push."""
    today_N = operating_point.power_cap_N(view)
    if today_N != thrust_N:
        view['physics']['operating_point']['owner_case_e_departure_mass_kg'] *= thrust_N/today_N


def _load_rings(view, rings_kg):
    if view['physics']['rotor_sizing']['mass_kg'] == rings_kg:
        return
    view['physics']['rotor_sizing'] = dict(view['physics']['rotor_sizing'], mass_kg=rings_kg)
    turning = habitat_ring.dynamics(view); captured = copy.copy(view['physics']['rotor_dynamics'])
    view['physics']['rotor_dynamics'] = {k: turning.get(k, v) for k, v in captured.items()}


def unplaced_t(s):
    """Dry mass of the flown ship that no placed body carries yet: the difference from the released ledger, whose bodies are placed."""
    return flown(s)['architecture']['flown_ledger']['departure_t']-architecture.config(s)['ledger']['departure_t']


if __name__ == '__main__':
    import sys
    import spec
    ship = spec.load()[0]; name = sys.argv[1] if len(sys.argv) > 1 else FLOWN
    print(f'{name} (flown: {FLOWN}; also: {", ".join(c for c in configurations(ship) if c != name)})')
    for key, row in record(ship, name).items():
        print(f'  {key:22} {row.value:>18,.6g} {row.unit:4} {row.label} | {row.status} | {row.source}')
