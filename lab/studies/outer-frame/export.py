"""Hand the sized frame to the ship model. python3 lab/studies/outer-frame/export.py <case> -> data/architecture/outer_frame.json"""
import copy, hashlib, json, sys
import outer_frame as O

FULL_THRUST_MN = json.loads((O.HERE.parents[2]/'data'/'architecture'/'fiji_crown.json').read_text())['configurations']['FICTIONAL_PRODUCTION']['ship']['thrust_MN']
DRAWN = {'ochord': 'chord', 'olace': 'lace', 'oframe': 'frame', 'oseam': 'strut'}


def export(case):
    path = O.HERE/'results'/f'{case}.json'; result = json.loads(path.read_text()); cfg = copy.deepcopy(O.DEFAULT); cfg.update(result['config'])
    _, b, _ = O.load(cfg, case); before = {g: dict(s) for g, s in b.sec.items()}
    O.OuterFrame(b, cfg).build(); sections = result['sections']; nodes, index, members = [], {}, []
    farm = {g: s for g, s in sections.items() if g in before}

    def node(n):
        if n not in index:
            index[n] = len(nodes); nodes.append([round(float(v), 4) for v in b.m.X[n]])
        return index[n]
    for e, md in zip(b.m.el, b.meta):
        if md['fam'] in DRAWN:
            members.append([DRAWN[md['fam']], md['group'].split(':')[1], node(e['a']), node(e['b'])])
    groups = {g: dict(r=round(s['r'], 4), t=round(s['t'], 5), mat=s['mat']) for g, s in sections.items() if s['fam'] in DRAWN}
    heavier = {g: dict(area=round(s['r']*s['t']/(before[g]['r']*before[g]['t']), 4), r_m=round(s['r'], 4), was_r_m=round(before[g]['r'], 4)) for g, s in farm.items()
               if s['r']*s['t'] > 1.005*before[g]['r']*before[g]['t']}
    last = result['history'][-1]
    out = dict(source=f'lab/studies/outer-frame results/{case}.json', source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), frame='WSI', family_names=DRAWN,
               summary=dict(full_thrust_MN=FULL_THRUST_MN, members_t=last['members_t'], base_members_t=result['base_members_t'], joints_t=result['joints_t'], buckling_factor=last['lam'], first_mode_Hz=last['f1_Hz'],
                            utilisation=last['umax'], adjuster_stroke_m=result['adjuster_stroke_m'], share=result['share'], share_locked=result['share_locked'],
                            lost_beam=[dict(az_deg=q['az_deg'], x_m=q['x_m'], buckling_factor=q['lam'], utilisation=q['umax']) for q in result['lost_beam']]),
               sections=groups, ship_group_factors=heavier, nodes=nodes, members=members)
    target = O.HERE.parents[2]/'data'/'architecture'/'outer_frame.json'
    target.write_text(json.dumps(out, separators=(',', ':'), default=float).replace('"nodes":', '\n"nodes":').replace('"members":[[', '\n"members":[[').replace('"sections"', '\n"sections"')+'\n')
    print(target, len(nodes), 'nodes', len(members), 'members', len(heavier), 'ship groups heavier'); return out, before, sections


if __name__ == '__main__':
    out, before, sections = export(sys.argv[1])
    for g, f in sorted(out['ship_group_factors'].items(), key=lambda q: -q[1]['area'])[:25]:
        print(g, f)
