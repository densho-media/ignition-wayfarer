"""The numbers of the helm's cooling exercise (#249): data/simulations/wf_cooling_exercise_v1.json, written from the ship's heat budget.

    python3 src/wayfarer/cooling_exercise.py      # writes the file

One temperature stands for all the lithium that still flows (godot/scripts/flight/cooling_voyage.gd):
heat capacity x dT/dt = the drive's heat - the fed blades' limit x (T / sheet temperature)^4.
The share of the drive's power that reaches the ship is a design target, not a demonstrated value, and is taken from operating_point as it is.
"""
import json
import math
from pathlib import Path

import architecture
import blade_inspection
import operating_point
import ship_record
import spec
import voyage_scenario

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT/'data/simulations/wf_cooling_exercise_v1.json'
EVA_OPERATIONS = ROOT/'data/simulations/wf_eva_ops.json'

RISE_ALLOWED_K = 100.0
LITHIUM_FREEZES_K = 453.65
CLOCK_WAITS_ABOVE_FREEZING_K = 25.0

DESTINATION = 'MARS'
BURN_BEFORE_THE_FAULT_S = 26*3600.0
VIEW_RADIUS_M = 62.0
VIEW_BESIDE_BLADE_DEG = 48.0
VIEW_FROM_AFT_END_M = 38.0
CLASSES = {
    'drive_W': 'TARGET: 4 in 100,000 parts of the fusion power reach the ship; the research has not shown a drive that does this',
    'limit_W': 'MODEL: three quarters of what the blades radiate at 1,800 K go to the drive',
    'lithium_kg': 'ESTIMATE: the hot loops of the WSI mass ledger; how much heat the loops may store is OPEN in the canon',
    'highest_K': 'ESTIMATE: 100 K above the working temperature',
    'freezes_K': 'MEASURED: melting point of lithium',
    'which_blade': 'FICTION: the fault and the readings that disagree are the exercise',
}


def blades(s):
    pumps = blade_inspection.service_parts(s)['pumps']
    return [dict(number=k+1, azimuth_deg=azimuth, pumps=[p.format(az=f'{azimuth:.0f}') for p in pumps])
            for k, azimuth in enumerate(architecture.blades(s))]


def drone(s, eva):
    hot = blade_inspection.web(s)
    hatch = eva['ship']['route']['hatch']
    view_x = hot['hot_x'][0]+VIEW_FROM_AFT_END_M
    along_hull = VIEW_RADIUS_M*math.radians(360/len(hot['blades']))
    out = math.hypot(hatch[0]-view_x, VIEW_RADIUS_M-math.hypot(*hatch[1:]))
    speed = eva['easy_flight']['drone_top_speed_m_s']
    return dict(speed_m_s=speed, out_s=out/speed, next_blade_s=along_hull/speed, hatch_x_m=hatch[0], view_x_m=view_x, view_r_m=(hot['root_r']+hot['outer_r'])/2,
                view_radius_m=VIEW_RADIUS_M, view_beside_blade_deg=VIEW_BESIDE_BLADE_DEG)


def exercise(s, eva):
    s = ship_record.flown(s)
    burn = operating_point.burn(s)
    sheet_K = s['radiators']['temperature']['value']
    return dict(schema='WF_COOLING_EXERCISE', version=1, status='PROTOTYPE: a practice fault on released ship numbers; no real fault, date or crew is named',
                classes=CLASSES,
                heat=dict(thrust_n=voyage_scenario.ship(s)['thrust_n'], drive_W=burn['peak_absorbed_heat_W'], limit_W=burn['hot_budget_W'], sheet_K=sheet_K,
                          highest_K=sheet_K+RISE_ALLOWED_K, freezes_K=LITHIUM_FREEZES_K, clock_waits_K=LITHIUM_FREEZES_K+CLOCK_WAITS_ABOVE_FREEZING_K,
                          lithium_kg=ship_record.value(s, 'hot_loop_lithium_t')*1e3,
                          lithium_J_kgK=s['vertex_engine']['structure']['lithium_cp_J_kgK']),
                blades=blades(s), drone=drone(s, eva), flight=dict(destination=DESTINATION, burn_before_the_fault_s=BURN_BEFORE_THE_FAULT_S))


def main():
    made = exercise(spec.load()[0], json.loads(EVA_OPERATIONS.read_text()))
    OUTPUT.write_text(json.dumps(made, indent=1)+'\n')
    heat = made['heat']
    print(f"wrote {OUTPUT.relative_to(ROOT)}: drive {heat['drive_W']/1e9:.2f} GW of {heat['limit_W']/1e9:.2f} GW, drone {made['drone']['out_s']:.0f} s to the first blade")


if __name__ == '__main__':
    main()
