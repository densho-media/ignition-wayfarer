"""The scenario the helm's voyage flies (#202): data/simulations/wf_voyage_v1.json, written from the ship's own numbers and the choices below.

    python3 src/wayfarer/voyage_scenario.py      # writes the scenario

The ship is the one of ship_record: departure, end mass, exhaust speed and thrust of its four-burn mission (operating_point).
Everything about the Yard, the arrival orbits and the guidance is a PROTOTYPE choice for flying it, not canon: the Luna Yard has no
released orbit or capacity. Bodies move as godot/solar/solar_catalogue_v1.json says; this file adds only the masses that pull on the ship.
"""
import json
import math
from pathlib import Path

import operating_point
import ship_record
import spec

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT/'data/simulations/wf_voyage_v1.json'
CATALOGUE = ROOT/'godot/solar/solar_catalogue_v1.json'

C_M_S = 299792458.0
AU_M = 149597870700.0
KM = 1e3
SUNLIGHT_AT_1_AU_W_M2 = 1361.0

GM_KM3_S2 = {
    'SUN': 132712440041.279419, 'MERCURY': 22031.868551, 'VENUS': 324858.592, 'EARTH': 398600.435507, 'MOON': 4902.800118,
    'MARS': 42828.375816, 'JUPITER': 126712764.1, 'SATURN': 37940584.8418, 'URANUS': 5794556.4, 'NEPTUNE': 6836527.10058,
    'PLUTO_BARYCENTRE': 975.5, 'CERES': 62.62888864}

YARD = dict(id='LUNA_YARD', name='Luna Yard', body='MOON', orbit_radius_m=8000*KM, phase_deg=200.0, tug_force_n=200e3, tow_speed_m_s=50.0,
            standoff_m=1000*KM, berthing_s=2*86400.0)
GUIDANCE = dict(cruise_share_of_c=0.016, plume_half_angle_deg=20.0, turn_rate_deg_s=0.6, settle_s=60.0, brake_share=0.92, arrival_off_axis_deg=60.0,
                sun_clearance_au=0.25, outbound_propellant_share=0.49, homebound_propellant_share=0.98, arrival_tolerance_m=10*KM,
                arrival_tolerance_m_s=10.0)


def destination(id, name, region, body, radius_m, why, kind='ORBIT', **more):
    return dict(id=id, name=name, region=region, body=body, kind=kind, radius_m=radius_m, why=why, **more)


def destinations(radius_m):
    def radii(body, n):
        return n*radius_m[body]
    return [
        destination('MERCURY', 'Mercury', 'Inner planets', 'MERCURY', 12000*KM, 'five radii out: lower, its pull is too strong for this drive to arrive gently'),
        destination('VENUS', 'Venus', 'Inner planets', 'VENUS', 45000*KM, 'seven radii out: lower, its pull is too strong for this drive to arrive gently'),
        destination('MARS', 'Mars', 'Inner planets', 'MARS', 20000*KM, 'a high orbit inside that of its moon Deimos'),
        destination('CERES', 'Ceres', 'Asteroid belt', 'CERES', 3000*KM, 'six radii out'),
        destination('JUPITER', 'Jupiter', 'Giant planets', 'JUPITER', radii('JUPITER', 30), 'outside Callisto and the strong radiation belts'),
        destination('SATURN', 'Saturn', 'Giant planets', 'SATURN', radii('SATURN', 12), 'between Rhea and Titan, clear of the rings'),
        destination('URANUS', 'Uranus', 'Giant planets', 'URANUS', radii('URANUS', 9), 'between Ariel and Umbriel'),
        destination('NEPTUNE', 'Neptune', 'Giant planets', 'NEPTUNE', radii('NEPTUNE', 8), 'between Proteus and Triton'),
        destination('PLUTO', 'Pluto', 'Kuiper Belt', 'PLUTO_BARYCENTRE', 100000*KM, 'outside all five moons, which are one mass here',
                    region_note='The Kuiper Belt is a wide ring of icy worlds beyond Neptune, left over from the birth of the planets. Thousands are known.'),
        destination('ARROKOTH', 'Arrokoth', 'Kuiper Belt', 'ARROKOTH', 1000*KM, 'holds beside it: its mass is not measured', kind='HOLD',
                    region_note='Arrokoth is a small world of the Kuiper Belt, hardly changed since the planets formed. New Horizons flew past it in 2019.'),
        destination('OORT', 'Oort region', 'Oort Cloud', None, 0.0, 'an empty point at the inner edge; the region itself is inferred, never seen',
                    kind='POINT', evidence='INFERRED',
                    region_note='Comets that fall in from every side tell of a huge shell of icy bodies round the Sun: the Oort Cloud. Nobody has seen it.', distance_au=3000.0, longitude_deg=75.0, latitude_deg=20.0),
        destination('LUNA_YARD', 'Luna Yard', 'Home', 'MOON', 20000*KM, 'holding orbit; tugs bring the ship to its berth'),
    ]


def ship(s):
    s = ship_record.flown(s)
    mission = operating_point.mission(s)
    ve = operating_point.p(s)['exhaust_velocity_m_s']
    thrust = operating_point.power_cap_N(s)
    return dict(m0_kg=mission['departure_mass_kg'], dry_kg=mission['end_mass_kg'], ve_m_s=ve, thrust_n=thrust, mdot_kg_s=thrust/ve,
                source=mission['source'])


def jet_flux_w_m2(s, distance_m):
    """The jet's power spread evenly over its cone: an upper bound on what a thing standing in the exhaust would meet."""
    vessel = ship(s)
    cone_sr = 2*math.pi*(1-math.cos(math.radians(GUIDANCE['plume_half_angle_deg'])))
    return vessel['thrust_n']*vessel['ve_m_s']/2/(cone_sr*distance_m**2)


def scenario(s, catalogue):
    radius_m = {b['id']: b.get('radius_m') for b in catalogue['bodies']}
    return dict(
        schema='WF_VOYAGE', version=1,
        status='PROTOTYPE: a playable voyage on released ship numbers; no IGNITION date, route, destination or Yard orbit is released',
        classes=dict(ship='MODEL (operating_point.mission: departure and end mass of the four-burn return; no drive demonstrates this exhaust speed)',
                     gm='REFERENCE (JPL DE440)', bodies='REFERENCE (godot/solar/solar_catalogue_v1.json)',
                     yard='PROTOTYPE (place, tugs and distances are chosen)', guidance='PROTOTYPE', destinations='PROTOTYPE (arrival orbits are chosen)'),
        epoch=dict(date='2035-09-01', jd_tdb=2464571.5), end=dict(date='2060-01-01', jd_tdb=2473459.5),
        constants=dict(c=C_M_S, au_m=AU_M), ship=ship(s), gm_m3_s2={k: v*1e9 for k, v in GM_KM3_S2.items()},
        yard=YARD, guidance=GUIDANCE, destinations=destinations(radius_m))


def main():
    s = spec.load()[0]
    made = scenario(s, json.loads(CATALOGUE.read_text()))
    OUTPUT.write_text(json.dumps(made, indent=1)+'\n')
    print(f"wrote {OUTPUT.relative_to(ROOT)}: {made['ship']['m0_kg']/1e3:,.0f} t, {made['ship']['thrust_n']/1e6:.2f} MN, "
          f"{len(made['destinations'])} destinations; jet at the standoff {jet_flux_w_m2(s, YARD['standoff_m']):.0f} W/m2")


if __name__ == '__main__':
    main()
