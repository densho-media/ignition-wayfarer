"""Today's ship as the mission replay flies it: masses, exhaust speed, thrust and power from the ship's own operating point. Standard library only."""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOME_BANDS = 12
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))


def ship_values():
    import operating_point
    from spec import load
    report = operating_point.report(load(ROOT)[0])
    point, mission = report['operating_point'], report['mission']
    return {'departure_kg': round(mission['departure_mass_kg'], 1), 'end_kg': round(mission['end_mass_kg'], 1),
            'exhaust_m_s': round(point['exhaust_velocity_m_s'], 1),
            'fusion_per_jet': round(point['peak_fusion_power_W'] / point['peak_jet_power_W'], 6)}


def front_faces():
    """The bow as grains meet it: the dome in bands of equal projected area, each with its slope, behind the farther sacrificial layer. Fields and guns count zero."""
    import front_lances
    from spec import load
    import forward_shield
    ship = load(ROOT)[0]
    rim_m, dome_m = forward_shield.shield_radius(ship), forward_shield.dome_radius_m(ship)
    slopes_deg = [math.degrees(math.asin(rim_m * math.sqrt((k + 0.5) / DOME_BANDS) / dome_m)) for k in range(DOME_BANDS)]
    return {'layer_standoff_m': front_lances.layers_table(ship)['extended_standoff_m'][-1],
            'faces': [{'area_m2': math.pi * rim_m ** 2 / DOME_BANDS, 'slope_deg': slope} for slope in slopes_deg]}


def inputs_hash():
    h = hashlib.sha256()
    for path in (HERE / 'today.py', HERE / 'replay.py', HERE / 'results' / 'dpa4.json'):
        h.update(path.read_bytes())
    h.update(json.dumps([ship_values(), front_faces()], sort_keys=True).encode())
    return h.hexdigest()[:16]
