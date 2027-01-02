"""The numbers the game needs to run engine, blades and power as one body (#444), and the proof its copy has to repeat:
data/simulations/wf_ship_body_v1.json. No number of its own: everything comes from the joined ship state (ship_state.py) and its flown samples.

    python3 src/wayfarer/ship_state.py      # first, when the ship's numbers changed
    python3 src/wayfarer/ship_body.py       # writes the file
"""
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import ship_state   # noqa: E402
import voyage_flight as vf   # noqa: E402

OUTPUT = ship_state.ROOT/'data/simulations/wf_ship_body_v1.json'
COLUMNS = ('hours', 'phase', 'thrust_N', 'mass_t', 'loop_K', 'power_needed_W', 'power_available_W', 'ring_a_C', 'ring_b_C')
TWO_BLADES_LOST = (('engine', 1.0, 7200.0), ('blade_stops',), ('engine', 1.0, 600.0), ('engine', 0.5, 3600.0), ('blade_stops',), ('engine', 0.3, 5400.0),
                   ('blades_start',), ('engine', 1.0, 1800.0), ('blade_stops',), ('engine', 0.0, 30*3600.0))


def hot_loop_proof(heat, blades):
    loop = vf.HotLoop(heat, blades)
    rows = []
    for what, *steady in TWO_BLADES_LOST:
        if what == 'engine':
            loop.pass_time(*steady)
        elif what == 'blade_stops':
            loop.stop_a_blade()
        else:
            loop.start_all_blades()
        rows.append(dict(event=[what, *steady], after=loop.record()))
    return rows


def lost_blade_proof(samples):
    calm, blade = samples['voyages']['calm'], samples['voyages']['blade']
    destination = next(iter(blade['arrivals_s']))
    arrives_s = blade['arrivals_s'][destination]
    at = [blade['columns'].index(name) for name in COLUMNS]
    return dict(destination=destination, arrives_s=arrives_s, calm_arrives_s=calm['arrivals_s'][destination],
                happened=[entry for entry in blade['happened'] if 0.0 < entry[0] < arrives_s],
                phases=[entry for entry in blade['phases'] if entry[0] <= arrives_s],
                columns=COLUMNS, rows=[[row[i] for i in at] for row in blade['rows'] if row[0]*3600.0 < arrives_s])


def package(parts, samples):
    if samples['source'] != parts['source']:
        raise ValueError(f'{ship_state.OUTPUT.name} was flown with other numbers: run python3 src/wayfarer/ship_state.py first')
    doc, heat, blades = parts['doc'], parts['cooling']['heat'], len(parts['cooling']['blades'])
    return dict(schema='WF_SHIP_BODY', version=1, notice=doc['ship_state']['notice'], source=parts['source'], heat=heat, blades=blades,
                plant=doc['plant'], switch_off=doc['switch_off'], loads=dict(sorted(parts['loads'].items())), loss_share=parts['loss_share'], people=doc['people'], farms=doc['farms'],
                proof=dict(hot_loop=hot_loop_proof(heat, blades), lost_blade=lost_blade_proof(samples)))


def main():
    made = package(ship_state.joined_parts(), json.loads(ship_state.OUTPUT.read_text()))
    OUTPUT.write_text(json.dumps(made, separators=(',', ':')) + '\n')
    lost = made['proof']['lost_blade']
    print(f"wrote {OUTPUT.relative_to(ship_state.ROOT)}, {OUTPUT.stat().st_size/1e3:.0f} kB: "
          f"{lost['destination']} on day {lost['calm_arrives_s']/86400:.1f} with three blades, {lost['arrives_s']/86400:.1f} with two")


if __name__ == '__main__':
    main()
