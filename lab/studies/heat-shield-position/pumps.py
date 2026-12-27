"""Can heat pumps replace the three cool radiators? python3 lab/studies/heat-shield-position/pumps.py"""
import json, pathlib, tomllib
HERE = pathlib.Path(__file__).resolve().parent; DATA = HERE.parents[2]/'data'
SPEC = tomllib.loads((DATA/'wayfarer_3d.toml').read_text())
TECHNOLOGY = tomllib.loads((DATA/'technology_register.toml').read_text())['technology']
HOT_K = SPEC['radiators']['temperature']['value']
TURBINE_INLET_K = next(t for t in TECHNOLOGY if t['id'] == 'FT-03')['adopted']['turbine_inlet_K']
PART_OF_IDEAL = 0.5
GENERATOR_MW = 3*3.5


def lift(section):
    heat = section['load_W']/1e6; work = heat*(HOT_K/section['T_K']-1)/PART_OF_IDEAL
    return dict(section=section['id'], K=section['T_K'], heat_MW=heat, pump_MW=work, into_hot_loop_MW=heat+work)


if __name__ == '__main__':
    rows = [lift(z) for z in SPEC['radiators']['zones']['sections']]
    warm_and_low = sum(r['pump_MW'] for r in rows if r['section'] != 'L2')
    out = dict(rows=rows, pumps_for_warm_and_low_MW=warm_and_low, pumps_for_all_three_MW=sum(r['pump_MW'] for r in rows), generator_MW=GENERATOR_MW,
               warm_and_low_as_multiple_of_generator=warm_and_low/GENERATOR_MW, turbine_inlet_K=TURBINE_INLET_K, hot_loop_K=HOT_K,
               generator_can_reject_into_hot_loop=TURBINE_INLET_K > HOT_K)
    (HERE/'results'/'pumps.json').write_text(json.dumps(out, indent=1)+'\n'); print(json.dumps(out, indent=1))
