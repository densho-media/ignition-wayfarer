"""WSI-1.1 mechanical interfaces (owner brief 2026-12-03 section 10): allowances and requirements for the 32 running gaps the full-revolution
rotor sweep reports as designed (rotor_sweep_cp3_disposition.json), bearing stiffness, ECLSS duct flow and pressure drop, the vestibule
end-wall sleeves, suited route clearances and the pressure-boundary penetrations with their isolation.

    python3 work/wayfarer-systems-integration/wsi/interfaces.py      # -> results/wsi11/interfaces.json

A zero-intersection sweep is not a dynamic clearance: each gap here gets an allowance stack (bearing excursion under the governing load,
tilt, thermal, spin growth, manufacturing, wear) and a requirement on the hardware that holds it. STUDY / PROTOTYPE, first order.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import spec                     # noqa: E402

RES = ROOT/'work/wayfarer-systems-integration/results'
OUT = RES/'wsi11'
RPM = 4.0
RING_R = 30.0
ROTOR_T = 165.0                 # per ring, the 330 t rotating system split over two rings (rotor_mass)
ALPHA = 23.6e-6
DT_HUB = 50.0                   # K, rotor vs stator ring temperature difference (spine controlled band vs ring cabin)
SLEW = math.radians(0.1)        # rad/s, the largest attitude rate with rings spinning (GNC, PROTOTYPE)
CREW_IMBALANCE_KG = 12*80.0     # every crew member on one side of one ring (bound)
TOL = 0.001                     # manufacturing and alignment, m per interface
WEAR = 0.001


def main():
    s = spec.load()[0]; ri = s['rotor_interface']; ct = s['crew_transfer']
    w = 2*math.pi*RPM/60; m = ROTOR_T*1e3; I_spin = m*RING_R**2
    mods = {q['id']: q for q in ri['modules']}
    span = (mods['MAGNETIC_B']['u0_m']+mods['MAGNETIC_B']['u1_m'])/2-(mods['MAGNETIC_A']['u0_m']+mods['MAGNETIC_A']['u1_m'])/2
    gyro = I_spin*w*SLEW; F_gyro = gyro/span; F_imb = CREW_IMBALANCE_KG*RING_R*w**2
    F_station = F_gyro+F_imb/2
    air_gap = ri['rotating_inner_radius_m']-ri['stator_outer_radius_m']; td = ri['rotating_inner_radius_m']-ri['touchdown_outer_radius_m']
    thermal = ri['rotating_inner_radius_m']*ALPHA*DT_HUB
    spin = 2700*w**2*ri['rotating_inner_radius_m']**3/70e9
    # the rotor must never reach the touchdown cartridges in normal operation: allocate what is left after thermal, spin, tolerance, wear
    budget_load = td-thermal-spin-TOL-WEAR-0.002          # 2 mm control margin
    k_req = F_station/budget_load
    tilt = 2*budget_load/span
    drum_gap = ct['transfer_running_gap_m']
    collar_half = 0.85
    drum_stack = dict(rotor_excursion=budget_load, tilt_at_collar=tilt*collar_half, thermal=2.05*ALPHA*DT_HUB, drum_bearing_runout=0.002,
                      collar_tolerance=0.002, seal_compliance=0.002)
    drum_need = sum(drum_stack.values())
    disp = json.loads((RES/'hardening/rotor_sweep_cp3_disposition.json').read_text())
    rows = []
    for r in disp['rows']:
        if r['kind'] == 'rotor_mechanism':
            if 'TOUCHDOWN' in r['stationary']:
                nominal, need = td, td
                req = f'magnetic bearings hold the rotor within {budget_load*1e3:.1f} mm: stiffness >= {k_req/1e6:.1f} MN/m per station'
                stack = dict(load=budget_load, thermal=thermal, spin=spin, tolerance=TOL, wear=WEAR, control=0.002)
            else:
                nominal, need = air_gap, budget_load+thermal+spin+TOL+0.005
                req = 'face-seal carrier follows the drum axially (bellows) and radially within the bearing excursion; seals OPEN'
                stack = dict(load=budget_load, thermal=thermal, spin=spin, tolerance=TOL, seal_carrier=0.005)
        else:
            nominal, need, stack = drum_gap, drum_need, drum_stack
            req = 'drum bearings hold the despun drum within 2 mm runout; the rotor within the bearing requirement; collars within 2 mm'
        rows.append(dict(stationary=r['stationary'], rotating=r['rotating'], ring=r['ring'], kind=r['kind'], nominal_gap_mm=nominal*1e3,
                         allowance_mm={k: v*1e3 for k, v in stack.items()}, required_mm=need*1e3, margin_mm=(nominal-need)*1e3, requirement=req))
    # ECLSS ducts in the trays (hub_services T103 / T223): two flat ducts in the 0.16 x 0.065 m tray, supply and return
    q = 0.024                          # m3/s exchange air per ring (2 x ISS CDRA-class flow for 6 crew per ring)
    a, b = 0.075, 0.055; A = a*b; Dh = 2*a*b/(a+b); v = q/A; L = 14.3+8.1+30.0+10.0   # tray + bundle + spoke + ring distribution
    Re = v*Dh/1.5e-5; f = 0.316/Re**0.25; rho = 1.2
    dp = f*L/Dh*rho*v**2/2+10*rho*v**2/2
    spin_head = rho*w**2*RING_R**2/2
    duct = dict(flow_m3_s=q, duct_m=[a, b], velocity_m_s=v, length_m=L, Re=Re, dp_Pa=dp, fan_W=q*dp/0.5, spin_head_Pa=spin_head,
                note='supply and return both cross the spin field, so its head cancels round the loop; velocity under 8 m/s keeps noise and '
                     'drop low. Coolant pairs (water) are in the same tray: their pressure drop is the ISSA loop\'s (unchanged).')
    sleeves = dict(problem='WSI-P28 (new)',
                   finding='the trays (r 0.985-1.05) run inside the transfer drum chamber (drum inner radius 0.975) and cross its end walls in sleeves; '
                           'the drum spins up to its ring rate to line up its openings, so a sleeve fixed in a rotating end wall would shear the trays',
                   requirement='a stationary end-wall collar on the spine (r 0.975-1.07) carries the tray sleeves; the drum primary and secondary '
                               'rotary seals sit on the collar at r >= 1.07; the suited walk round the vestibule at r 1.45 keeps its clearance',
                   axial_travel_mm=12.4*ALPHA*DT_HUB*1e3, status='requirement on the vestibule design (PROTOTYPE); geometry unchanged in CP2')
    with open(RES/'wsi11/separation.json') as fh:
        sep = json.load(fh)
    pressure = [
        dict(boundary='trunk segments (3 hatches)', isolation='hatch leaves + 2 equalization valves each', penetrations='none (fixtures stop at the frames)'),
        dict(boundary='transfer drum double boundary (both rings)', isolation='drum doors + tube hatches; inter-seal cavity monitored', penetrations='tray sleeves in the stationary end-wall collar (WSI-P28)'),
        dict(boundary='refuge (storm shelter)', isolation='refuge port hatch', penetrations='refuge bus + survival radio feed (sleeved, breaker at the forward manifold); store inside'),
        dict(boundary='rings (rotating)', isolation='sector hatches; fluid coupling isolation valves at both manifolds', penetrations='fluid spokes (ECLSS, coolant, water)'),
        dict(boundary='storeroom', isolation='store port hatch', penetrations='none new'),
        dict(boundary='docks and EVA airlock', isolation='dock and airlock hatches; trunk hatch 3', penetrations='none new'),
    ]
    suited = dict(trunk_hatch_clear_m=0.938, eva_suited_m=0.857, ring_A_port_m=1.6, ring_B_port_m=0.90,
                  ring_B_eva_suited='BLOCKED for the largest EVA_SUITED body (-0.009 m); emergency IVA suit passes', source='human_entry, docs/EVA.md')
    res = dict(status='STUDY / PROTOTYPE (WSI-1.1 CP2)', loads=dict(spin_rad_s=w, I_spin_kg_m2=I_spin, gyro_Nm=gyro, station_span_m=span, F_gyro_N=F_gyro,
               F_imbalance_N=F_imb, F_station_N=F_station), bearing=dict(air_gap_mm=air_gap*1e3, touchdown_clearance_mm=td*1e3,
               load_budget_mm=budget_load*1e3, stiffness_required_N_m=k_req, tilt_rad=tilt),
               drum=dict(gap_mm=drum_gap*1e3, stack_mm={k: v*1e3 for k, v in drum_stack.items()}, required_mm=drum_need*1e3, margin_mm=(drum_gap-drum_need)*1e3),
               gaps=rows, all_positive=all(r['margin_mm'] >= 0 for r in rows), eclss_duct=duct, sleeves=sleeves, pressure_boundaries=pressure,
               suited_route=suited, separation_ref='results/wsi11/separation.json (%d measures)' % len(sep['measures']))
    OUT.mkdir(parents=True, exist_ok=True); (OUT/'interfaces.json').write_text(json.dumps(res, indent=1, default=float))
    print(f"station load {F_station/1e3:.1f} kN (gyro {F_gyro/1e3:.1f}, imbalance {F_imb/1e3:.1f}); touchdown {td*1e3:.0f} mm -> load budget {budget_load*1e3:.1f} mm, "
          f"k >= {k_req/1e6:.1f} MN/m; drum gap 30 mm needs {drum_need*1e3:.1f} mm; gaps all positive {res['all_positive']} "
          f"(min margin {min(r['margin_mm'] for r in rows):.1f} mm); duct v {v:.1f} m/s dp {dp:.0f} Pa fan {duct['fan_W']:.0f} W")


if __name__ == '__main__':
    main()
