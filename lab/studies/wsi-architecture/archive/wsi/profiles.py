"""WSI-D4 mission profiles from the final WSI-1.0 spacecraft. 0.016 c stays the maximum reference sizing velocity. Two different things
are kept apart:
  FLOWN   the same maximum-capability ship (structure, tanks, machinery as built for 0.016 c) flown at a lower cruise velocity with a
          reduced propellant load: departure = end mass x (R^n), tanks partly filled, structure and tank mass unchanged
  DESIGN  a ship designed for a lower maximum velocity (ESTIMATE: tanks and farm re-solved by consolidate.py, structure scaled from
          the final FE structure by the WSI structure-scaling model, coupled.smm; not FE-closed)
Burn table: four equal-dv burns, fixed thrust 21.77 MN, mass flow T / ve.

    python3 work/wayfarer-systems-integration/wsi/profiles.py      # -> results/final/profiles.json
"""
import json
import math

import common
from common import R, S, THRUST_N, G0, issa_point
import coupled
import final as F
import operating_point as op

C = 299792458.0


def burns(m0, Rb, n, ve):
    mdot = THRUST_N/ve; out = []; m = m0
    for i in range(n):
        m1 = m/Rb; out.append(dict(burn=i+1, m_start_t=m/1e3, m_end_t=m1/1e3, a_start_g=THRUST_N/m/G0, a_end_g=THRUST_N/m1/G0, days=(m-m1)/mdot/86400))
        m = m1
    return out


def main():
    fl = json.loads((R/'final'/'final_loop.json').read_text()); pt = fl['final']['point']
    s = S(); q = op.p(s); ve = q['exhaust_velocity_m_s']; n = q['mission_burns']
    end = pt['end_t']*1e3; P = pt['propellant_t']*1e3; Rb_max = (1+P/end)**(1/n); dv_max = ve*math.log(Rb_max)
    rows = []
    for v in (0.016, 0.014, 0.012, 0.010):
        Rb = math.exp(dv_max*v/0.016/ve); prop = end*(Rb**n-1)
        rows.append(dict(kind='FLOWN (same ship)', v_c=v, departure_t=(end+prop)/1e3, propellant_t=prop/1e3, fill=prop/P, end_t=end/1e3,
                         ship_length_m=pt['ship_length_m'], burns=burns(end+prop, Rb, n, ve), dv_per_burn_km_s=dv_max*v/0.016/1e3))
    # DESIGN: lower maximum velocity, structure scaled from the final FE structure
    clo = json.load(open(common.PSA/'results/p3_closure'/f"{fl['final']['closure_tag']}.json"))
    rec = F.struct_record(clo)
    coupled.FAM = {('common thrust deck' if k.startswith('FE') else k): v for k, v in rec['items_t'].items() if not k.startswith('explicit')}
    coupled.FAM['node fittings and joints (explicit, Ti-6Al-4V)'] = rec['items_t']['explicit joints and fittings (Ti-6Al-4V)']
    with F.he3_density():
        coupled.REF = coupled.shares(issa_point(rec['total_t']-common.STRUCT_LINE_T+pt['wsi_rows_t']))
        for v in (0.014, 0.012):
            with coupled.profile(v):
                c = coupled.converge(f'DESIGN {v} c', extra_dry=pt['wsi_rows_t'])
            Pp = c['P']; L = Pp['L']; Rb = (1+L['propellant_t']/L['end_t'])**(1/n)
            rows.append(dict(kind='DESIGN (lower maximum, ESTIMATE)', v_c=v, departure_t=L['departure_t'], propellant_t=L['propellant_t'], end_t=L['end_t'],
                             structure_t=c['structure_t'], ship_length_m=Pp['T']['ship_length_m'], farm_added_m=Pp['T']['added_length_m'],
                             burns=burns(L['departure_t']*1e3, Rb, n, ve)))
    out = dict(max_reference_c=0.016, ve_m_s=ve, ve_c=ve/C, burns_n=n, dv_per_burn_max_km_s=dv_max/1e3, rows=rows,
               rule='0.016 c remains the sizing case. A lower profile flown on the 0.016 c ship carries less propellant but keeps its structure, tanks '
                    'and machinery; a ship designed for a lower maximum is a different configuration and is never substituted silently.')
    (R/'final'/'profiles.json').write_text(json.dumps(out, indent=1, default=float))
    for r in rows:
        print(r['kind'], r['v_c'], round(r['departure_t'], 1), round(r['propellant_t'], 1), round(r['ship_length_m'], 1),
              [(round(b['a_start_g'], 3), round(b['a_end_g'], 3), round(b['days'], 1)) for b in r['burns']])


if __name__ == '__main__':
    main()
