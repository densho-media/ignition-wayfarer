"""The storm refuge with less and less water in its wall: what then comes through in a great solar storm, and how long the wall stays cold enough
for twelve people. Standard library only. It has no model of its own: doses come from radiation_storm.py, the warming room from refuge_life.py.

Every row is the whole storm of August 1972 near the Earth, to the marrow, behind an even layer of water; the open spine bore keeps what
radiation_storm gives it. Where the wall is empty nothing but the people themselves is counted. For the hours of cold the other stores never end.

    python3 src/wayfarer/refuge_wall.py [<out.json>]   # the rows, or the runtime package
"""
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import radiation_storm   # noqa: E402
import refuge_life   # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FILE = 'wf_refuge_wall.json'
STORM = '1972-08'
WHERE = 'earth'
FILLED = (1.0, 0.75, 0.5, 0.25, 0.0)
COUNTED_UNTIL_H = 150.0
OTHER_STORES_TIMES = 10.0


def skies(s, choices, filled):
    """The refuge's thinnest and thickest sky with this share of its water."""
    full = s['shielding']['refuge']['areal_density_g_cm2']
    return [[[share, g_cm2*filled if g_cm2 == full else g_cm2] for share, g_cm2 in sky] for sky in radiation_storm.shielding(s, choices)['refuge']]


def dose_msv(s, choices, filled):
    bursts = radiation_storm.storm_doses(choices, choices['storms'][STORM], {'refuge': skies(s, choices, filled)})['refuge']['marrow']
    return [sum(burst[end] for burst in bursts) for end in (0, 1)]


def too_hot_after_h(p, filled):
    """The layers stay as thick as in the full wall, so the step stays stable. None where no water is left or the time counted is over."""
    if filled == 0.0:
        return None
    stores = {name: [OTHER_STORES_TIMES*part for part in held] if name == 'energy' else OTHER_STORES_TIMES*held for name, held in p['stores'].items()}
    thinner = {**p, 'wall_depth_m': p['wall_depth_m']*filled, 'layers': round(p['layers']*filled), 'stores': stores}
    limits_h = refuge_life.outlook(thinner, refuge_life.start(thinner), until_h=COUNTED_UNTIL_H, dt=refuge_life.LOOK_AHEAD_S)['limits_h']
    return min((limits_h[limit] for limit in ('feels_like', 'wet_bulb') if limit in limits_h), default=None)


def rows(s, choices, p):
    full = s['shielding']['refuge']['areal_density_g_cm2']
    return [{'filled': filled, 'water_cm': full*filled/refuge_life.WATER_KG_M3*1e3, 'msv': dose_msv(s, choices, filled), 'too_hot_after_h': too_hot_after_h(p, filled)}
            for filled in FILLED]


def contract(root=ROOT):
    import spec
    s = spec.load(Path(root))[0]
    return {'schema': 'WF_REFUGE_WALL', 'version': 1, 'status': 'PROTOTYPE', 'storm': STORM, 'where': WHERE, 'counted_until_h': COUNTED_UNTIL_H,
            'rows': rows(s, radiation_storm.load(root), refuge_life.params(s, refuge_life.load(root)))}


def write(root, out):
    Path(out).write_text(json.dumps(contract(root), separators=(',', ':'))+'\n')


if __name__ == '__main__':
    if sys.argv[1:]:
        write(ROOT, sys.argv[1])
    else:
        for row in contract()['rows']:
            print(f"{row['water_cm']:4.0f} cm: {row['msv'][0]:5.0f} to {row['msv'][1]:5.0f} mSv, too hot after {row['too_hot_after_h'] or math.nan:.1f} h")
