"""Today's ship as the mission replay flies it: masses, exhaust speed, thrust and power from the ship's own operating point. Standard library only."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))


def ship_values():
    import operating_point
    from spec import load
    report = operating_point.report(load(ROOT)[0])
    point, mission = report['operating_point'], report['mission']
    return {'departure_kg': round(mission['departure_mass_kg'], 1), 'end_kg': round(mission['end_mass_kg'], 1),
            'exhaust_m_s': round(point['exhaust_velocity_m_s'], 1),
            'fusion_per_jet': round(point['peak_fusion_power_W'] / point['peak_jet_power_W'], 6)}


def inputs_hash():
    h = hashlib.sha256()
    for path in (HERE / 'today.py', HERE / 'replay.py', HERE / 'results' / 'dpa4.json'):
        h.update(path.read_bytes())
    h.update(json.dumps(ship_values(), sort_keys=True).encode())
    return h.hexdigest()[:16]
