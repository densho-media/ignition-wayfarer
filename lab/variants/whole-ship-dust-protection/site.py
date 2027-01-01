"""What the website's Dust Protection System experience (tools/story_protection.py, engineering/protection/, DUST-6 #67) shows of
the DUST-5 candidate, as the production model now carries it (EC-1 #105: the #79 reconciled states and limitations). Standard library only.

Returns the committed DUST-5 results (results/dws.json, results/states.json) with the evidence they rest on (DUST-1 hazard examples,
DUST-4 architecture, the DPA-4 replay ship and the DPA-3 turret poses), under the viewer-facing names the author chose on 2026-12-12
(Bow Shield, Stern Shield, Shield Skirt, Engine Armour, Strike Net, Dust Protection System). It stops the site build when a result is
older than its inputs or a pin moves. It never runs the model and adds no number: every value is read from a committed result.

    python3 lab/variants/whole-ship-dust-protection/site.py --json
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DWS, STATES = HERE / 'results/dws.json', HERE / 'results/states.json'
ARCH = ROOT / 'lab/studies/dust-protection-system/results/architecture.json'
PHYS = ROOT / 'lab/studies/dust-protection-system/evidence/physics/examples.json'
DPA3 = ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json'
DPA4 = ROOT / 'lab/studies/mission-replay/results/dpa4.json'
RECONCILED = ROOT / 'lab/variants/reconciled-wayfarer/results/reconciled.json'
SOURCES = {'architecture': ARCH, 'dpa3': DPA3, 'dpa4': DPA4}

# Viewer-facing names (author 2026-12-12, issue #67). The lab records keep their own terms until the legacy-label cleanup (#77).
RENAME = [('Stern Brow', 'Stern Shield'), ('Brow skirt', 'Shield Skirt'), ('Stern annulus', 'Stern Shield'), ('cowl armour', 'Engine Armour'),
          ('cowl lips', 'Engine Armour lips'), ('Engine-front sacrificial armour', 'Engine Armour')]
LEGACY = [('Bow Shield', 'Brow, its stand-off stack and disruptor layer (DPA, #51 closure)'),
          ('Stern Shield', 'Stern Brow (DUST-5), stern annulus (DUST-4 D5)'), ('Shield Skirt', 'Brow skirt (DUST-5)'),
          ('Engine Armour', 'cowl armour, cowl lips and Crown-face facing (DUST-5), engine-front sacrificial armour (DUST-4)'),
          ('Strike Net', 'Strike Net (unchanged)'), ('Dust Protection System', 'the DUST-4 layered architecture (A1)')]
LAYER_NAMES = {'L01': 'Bow Shield', 'L02': 'Stern Shield and Shield Skirt', 'L03': 'Engine Armour', 'L04': 'Protected shadow and attitude',
               'L05': 'Dustbreak Veil', 'L06': 'Strike Net', 'L07': 'EYE telescope turrets', 'L08': 'Crown close-in mitigation',
               'L09': 'Course and leg geometry', 'L10': 'Forward Lance field', 'L11': 'Stern Lance field', 'L12': 'Repair and spares',
               'L13': 'Emergency rules', 'L14': 'Protective plume (FD-DPA-P)', 'L15': 'Protection interlocks'}


def viewer(text):
    """A lab sentence under the viewer names: the specific terms first, then any remaining Brow (the bow shield itself)."""
    if not isinstance(text, str):
        return text
    for a, b in RENAME:
        text = text.replace(a, b)
    return re.sub(r'\bBrow\b', 'Bow Shield', text)


def _h(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def stale(dws):
    """Recompute the DUST-5 inputs hash as variant.py writes it (model_base + variant.py), and check every pin in its model_base."""
    mb = dws['model_base']
    want = hashlib.sha256(json.dumps(mb, sort_keys=True).encode() + (HERE / 'variant.py').read_bytes()).hexdigest()[:16]
    msgs = [] if want == dws['inputs_hash'] else ['results/dws.json is older than variant.py']
    for k, p in SOURCES.items():
        if json.loads(p.read_text()).get('inputs_hash') != mb[k]:
            msgs.append(f'{p.relative_to(ROOT)} moved from the pinned {mb[k]}')
    if _h(HERE / 'results/stern_map.json') != mb['stern_map']:
        msgs.append('results/stern_map.json moved')
    return msgs


def story():
    dws, st, arch = (json.loads(p.read_text()) for p in (DWS, STATES, ARCH))
    phys, d3, d4 = (json.loads(p.read_text()) for p in (PHYS, DPA3, DPA4))
    bad = stale(dws) + (['results/states.json is from another run'] if st['inputs_hash'] != dws['inputs_hash'] else [])
    if bad:
        raise SystemExit('whole-ship-dust-protection: ' + '; '.join(bad) + '; run python3 lab/variants/whole-ship-dust-protection/variant.py')
    g = dws['geometry']
    seg = lambda s: [s['r'][0], s['r'][1], s['az'][0], s['az'][1]]
    faces = sorted({t['face'] for t in g['strike_net']})
    ship = dict(d4['ship'], stern=dict(x=g['stern_x'], rim_r=dws['params']['bands']['value'][-1], port_r=g['port_r'], lance_port_r=g['lance_port_r'],
                                      segments=[seg(s) for s in g['segments']], bands=dws['params']['bands']['value'],
                                      posts=dict(n=dws['params']['hub_posts']['value'], r=dws['params']['hub_post_r']['value'])),
                skirt=dict(x=g['skirt']['x'], r=g['skirt']['r'], segments=[seg(s) for s in g['skirt']['segments']],
                           strut_from_x=d4['ship']['brow']['rim_aft_x']),
                armour=g['cowl'], engines_axis=g['engines'],
                net=dict(faces=[viewer(f) for f in faces], tiles=[[*t['p'], faces.index(t['face'])] for t in g['strike_net']]),
                stern_lance_m=dict(stowed=d3['lance']['stowed_len_m'], deployed=d3['lance']['deployed_len_m']))
    names = {k: v for k, v in LAYER_NAMES.items()}
    layers = [dict(id=l['id'], name=names[l['id']], lab_name=l['name'], role=l['role'], standing=l['standing'], acts_on=viewer(l['acts_on']),
                   note=viewer(l['note'])) for l in arch['layers']]
    states = []
    for s in st['states']:
        states.append(dict(id=s['id'], dpa4_phase=s['dpa4_phase'], scenario=s['scenario'], caption=viewer(s['caption']), attitude=s['attitude'],
                           leads=viewer(s['leads']), incoming_body=s['incoming_body'], mechanisms=s['mechanisms'], row=s['dpa4_row'],
                           layers=[dict(id=l['layer'], cell=l['cell'], meaning=l['meaning']) for l in s['layers']],
                           fiction=[dict(id=f['layer'], credit=f['credit']) for f in s['fiction']],
                           uncovered=[dict(u, where=viewer(u['where']), note=viewer(u['note'])) for u in s['uncovered']],
                           passive_unchanged=s['passive_unchanged']))
    opt = dws['options']
    return dict(
        contract='WF_DUST_PROTECTION_SYSTEM', issue=67, program=61,
        status=viewer(dws['status']), variant=dws['variant'], inputs_hash=dws['inputs_hash'],
        model_base=dict(dws['model_base'], dust5=dws['inputs_hash'], physics_examples=_h(PHYS)),
        legacy_names=LEGACY, cells=arch['states']['cells'], matrix=arch['states']['matrix'], matrix_order=arch['states']['order'],
        roles=arch['roles'], layers=layers, states=states, ship=ship,
        hazard=dict(speed=phys['speed_and_scale'], grains=phys['grain_table'], scale=phys['scale_illustrations'],
                    test_gap=phys['hypervelocity_test_gap'], momentum=phys['momentum_accounting'],
                    charge=dict(cls=phys['charge_and_rigidity']['class'], note=phys['charge_and_rigidity']['note'])),
        threats=[dict(t, response=viewer(t.get('response', ''))) for t in arch['threats']],
        exposure=arch['exposure'], brow_standoff=arch['brow_standoff'], rule=arch['rule_expected_breaches'],
        residual=dws['residual'], criterion=dict(rule=dws['criterion']['rule'], reading=viewer(dws['criterion']['reading'])),
        options={k: dict(v, name=viewer(v['name']), coverage=viewer(v['coverage']), access=viewer(v['access'])) for k, v in opt.items()},
        chosen='C37K', budgets=dws['budgets'], radiator=dws['radiator'], checks=dws['checks'],
        open=[viewer(o) for o in dws['open']], alternatives=arch['alternatives'],
        fiction_deltas=[dict(id=f['id'], title=viewer(f['title'])) for f in arch['proposed_fiction_delta_rows']],
        owner_questions=[viewer(' '.join(q.split())) for q in re.findall(r'^- (W\d\..+?)(?=\n- |\n\n)', (HERE / 'REPORT.md').read_text(), re.S | re.M)])


def production(out):
    """EC-1 (#105, #106): the production model builds the #79 reconciled candidate behind data/wayfarer_3d.toml [reconciled]. The page keeps
    the DUST-5 counts and draws the reconciled turret table, the Engine Armour inner edge and the #79 limitations, all CANDIDATE."""
    import tomllib
    spec = tomllib.loads((ROOT / 'data/wayfarer_3d.toml').read_text())['reconciled']
    rc = json.loads(RECONCILED.read_text())
    if not spec['dust_protection'] or spec['eye_mount'] != 'TURRET':
        return out
    turrets = {s['id']: s for s in rc['states']}
    for s in out['states']:
        r = turrets[s['id']]
        s['mechanisms'] = dict(s['mechanisms'], turrets=r['turrets'])
        s['turret_change'] = r['turret_change']
    ea = spec['engine_armour']
    outline = ea['petal_outline_m']; out['ship']['armour'] = dict(out['ship']['armour'], r_in=outline[0][1], r_out=outline[-1][1], lip_r=outline[-1][1])
    mass = {row['item']: row for row in rc['mass']['rows']}
    dps = next(v for k, v in mass.items() if k.startswith('Dust Protection System'))
    th = rc['thermal']
    out['production'] = dict(
        id=spec['id'], status=spec['status'], track=spec['track'], switches={k: spec[k] for k in ('eye_mount', 'crown_frame', 'collar_legs', 'dust_protection', 'low_tabs')},
        dps_t=dps['high'], dps_basis=dps['cls'], applied_t=[rc['mass']['applied_low_t'], rc['mass']['applied_high_t']], ledgers_booked=th['ledgers_booked'],
        armour_r_in_m=outline[0][1], armour_hottest_K=th['armour_hottest_K']['reconciled'], curtain_loss_ms=th['curtain_loss_ms'],
        stern_absorbed_GW=th['stern_absorbed_GW_trackF'], relayed_onto_hot_MW=th['relayed_onto_hot_MW'],
        observation=dict(primary=viewer(rc['observation']['primary']), gaps=rc['observation']['gaps'], independent=rc['observation']['independent']),
        residual=[dict(x, risk=viewer(x['risk'])) for x in rc['residual']], applied=[dict(id=a['id'], what=viewer(a['what'])) for a in rc['applied']])
    out['model_base'] = dict(out['model_base'], reconciled=rc['inputs_hash'])
    return out


if __name__ == '__main__':
    if '--json' in sys.argv:
        print(json.dumps(production(story()), separators=(',', ':')))
