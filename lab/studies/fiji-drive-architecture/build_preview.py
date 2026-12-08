"""Builds the private review page (preview.html) from results/fda.json. python3 lab/studies/fiji-drive-architecture/build_preview.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
o = json.loads((HERE/'results/fda.json').read_text())
b = o['baseline']
cands = [dict(id=c['id'], track=c['track'], name=c['name'], f_abs=c['f_abs'], lim=c['limit_g']['fortress_keel'],
              lim_ex=c['limit_g']['existing'],
              mass={k.split('g ')[0]: (v['departure_t'] if v else None) for k, v in c['cases'].items() if k.endswith('fortress_keel')})
         for c in o['candidates']]
detail = [dict(id=d['id'], a=d['a0_g'], ok=d['closes'],
               ship={k: d['ship'][k] for k in ('departure_t', 'dry_t', 'drive_t', 'hot_t', 'structure_t', 'fusion_TW', 'absorbed_GW',
                                                'thrust_MN', 'hot_area_multiple', 'p21b_ppm_allowed', 'propellant_usable_t')} if d['closes'] else None,
               burns=d.get('burns'), missions=d.get('missions'), human=d.get('human'))
          for d in o['preferred_detail']]
data = dict(base=dict(dep=b['departure_t'], F=b['thrust_N']/1e6, jet=b['jet_W']/1e12, fus=b['fusion_W']/1e12, Q=b['absorbed_W']/1e9,
                      hot=b['hot_capacity_W']/1e9, s0=b['s0_credit_W']/1e9, res0=b['hot_reserve_without_s0_W']/1e9),
            cands=cands, detail=detail, wsi_missions=o['wsi_missions'], surge=o['wsi_surge'], req=o['requirement_map'],
            sweep=o['fiji']['amplification_sweep'], icpt=o['interception']['cases'], r8=o['r8']['history'],
            r8I=o['r8']['impulse_full_thrust_s'], curve=o['fiji']['activation_curve'])
html = (HERE/'preview_template.html').read_text().replace('__DATA__', json.dumps(data, default=float).replace('</', '<\\/'))
(HERE/'preview.html').write_text(html)
print('preview.html', len(html), 'bytes')
