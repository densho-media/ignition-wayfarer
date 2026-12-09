"""WSI-P17 first-order root interface: where the radiator root and stay loads enter the spine, and the station frames that take them.

The aft root of each blade is its single axial datum (thermal_geometry); the forward root and every stay slide axially and carry only
lateral load. The datum load enters the paired longerons through the Ti clamp at a radial offset above the rail line, 1.87 m from the
nearest PSA frame, so the rail pair carried a local bending moment the PSA model never saw. A station frame at each root station takes
the couple as radial forces between it and the neighbouring PSA frame; with all three blades loaded together the frame sees three equal
radial loads at 120 deg (Roark: M_max = P R / 2 (1/a - cot a), a = pi/3).

    python3 work/wayfarer-systems-integration/wsi/p17_roots.py   ->  work/wayfarer-systems-integration/results/hardening/p17_roots.json
Inputs PROTOTYPE where named; PSA re-verifies with the frames in its model.
"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT/'src/wayfarer'), str(ROOT/'src')]
import spec, architecture, thermal_geometry as tg

s = spec.load()[0]
at = tg.stations(s, tg.blade_of(s)); fr = architecture.frame_stations(s)
AXIAL_N = 3.4e6          # datum axial load per blade at the 1.5 g design case (WSI hardening estimate, blade + root hardware), PROTOTYPE
ECC_M = 1.5              # radial offset of the datum lug line above the rail line (clamp height), PROTOTYPE
R = s['structure']['sector_radius_m']
ALLOW = 490e6/1.4        # Al-Li 2195 yield / ultimate factor
a = math.pi/3; k = 0.5*(1/a-1/math.tan(a))
rows = []
for kind in ('roots', 'stays'):
    for x in at[kind]:
        f = min(fr, key=lambda f: abs(f-x)); rows.append(dict(kind=kind, x=round(x, 3), frame=f, offset_m=round(x-f, 3)))
M0 = AXIAL_N*ECC_M                                 # couple at the datum
arm = abs(rows[0]['offset_m'])                     # station frame to the neighbouring PSA frame
P = M0/arm; Mring = k*P*R
r_tube = 0.40; t_need = Mring/(ALLOW*math.pi*r_tube**2)
t = max(0.015, math.ceil(t_need*1000)/1000)
kg = 2*math.pi*R*2*math.pi*r_tube*t*2700
out = dict(problem='WSI-P17', stations=rows, datum=dict(axial_N=AXIAL_N, eccentricity_m=ECC_M, couple_Nm=M0,
           rail_pair_note='without a frame the couple bends the paired longerons over 1.87 m (~73 MPa first-order, PSA did not include it)'),
           station_frame=dict(x=[min(at['roots'])], radius_m=R, couple_arm_m=arm, radial_load_N=P,
                              ring_moment_Nm=Mring, roark_k=k, tube_r_m=r_tube, t_m=t, t_needed_m=t_need, allowable_Pa=ALLOW, mat='ALLI2195',
                              kg_each=kg, kg_total=kg),
           forward_root_and_stays='slide axially: lateral load only, through the Ti clamps; PSA confirms the local longeron bending (no frame added)',
           status='first-order, PROTOTYPE inputs; PSA re-verifies')
p = ROOT/'work/wayfarer-systems-integration/results/hardening/p17_roots.json'; p.write_text(json.dumps(out, indent=1))
print(json.dumps(out['station_frame'], indent=1))
