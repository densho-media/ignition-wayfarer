"""Three outer thrust beams on the production structure at full engine power (issue 88). STUDY, Track R tools on the Track F ship.

    python3 lab/studies/outer-frame/outer_frame.py <case> [key=value ...]

Frame: the WSI frame of the PSA archive (metres, +X bow). Azimuths follow the production blades, 30/150/270 degrees."""
import copy, json, math, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO/'lab/studies/hardening-reconcile/scripts')]
import _prod_fe as P  # noqa: E402
import verify_fe as VF  # noqa: E402
import analysis as an, analysis3 as a3, closure3 as c3, fe, model as mdl  # noqa: E402,E401

import fast_fe, matlib3  # noqa: E402,E401,F401
REF = '72f6af6'
fast_fe.install()
FULL_THRUST_N = VF.FDA['ship']['thrust_MN']*1e6
TARGET = dict(lam=2.2, f1_Hz=0.105, lam_damaged=1.35)
AZIMUTHS_DEG = (30.0, 150.0, 270.0)
ENGINE_AZIMUTHS_DEG = (45.0, 135.0, 225.0, 315.0)
ENGINE_R_M = 24.0
BOW_END_X_M = 204.65

ENGINE_FRAME_X_M = (-142.75, -137.25)
HUB_RING_R_M = 7.2
COLLAR_R_M = 7.2
LEG_FOOT_R_M = 30.0
BEAM_MATERIALS = {
    'CCUHM': dict(E=200.0, G=12.0, rho=1800, alpha=0.0, Fty=300, Ftu=300, Fcy=200, T_max_K=2000, min_gauge_mm=3.0),
    'CNTC': dict(E=350.0, G=20.0, rho=1650, alpha=0.0, Fty=1000, Ftu=1000, Fcy=500, T_max_K=1600, min_gauge_mm=3.0),
}
for name, props in BEAM_MATERIALS.items():
    mdl.MATS[name] = dict(id=name, k_T_350K=1.0, **props)
a3.FS_COMPOSITE.update(CCUHM=30e6, CNTC=100e6)
a3.HOOP_RATIO.update(CCUHM=0.3, CNTC=0.3)

DEFAULT = dict(
    material='CNTC', beams=True, depth_radial_m=2.6, half_width_m=2.0, inner_chord_r_m=37.6, bay_m=7.18,
    leg_foot_x=-142.25, leg_knee_x=-107.8, deck_web_to_x=126.0,
    chord=(0.30, 0.012), lace=(0.14, 0.004), frame=(0.40, 0.010), strut=(0.25, 0.006), chord_area_floor_m2=0.020, preload_N=3.0e6,
    seam_struts_x=(), rounds=6, passes=6, drop_fortress=True, thrust=FULL_THRUST_N)


def polar(x, r, az_deg, tangential=0.0):
    a = math.radians(az_deg)
    return (x, r*math.cos(a)-tangential*math.sin(a), r*math.sin(a)+tangential*math.cos(a))


class OuterFrame:
    """Four engines -> braced engine ring -> three legs along the blade chamfers -> three straight beams -> tank deck -> bow."""

    def __init__(self, b, cfg):
        self.b, self.cfg, self.m = b, cfg, b.m
        self.x_foot, self.x_knee = cfg['leg_foot_x'], cfg['leg_knee_x']
        self.x_shield = 41.5
        self.x_ring_aft = mdl.X_CAGE_END
        self.x_bow = b.brow[0]+0.6
        self.collar_x = [q for q in sorted({round(float(self.m.X[n][0]), 4) for n in self.collar_nodes(None)}) if self.x_ring_aft-0.01 <= q <= BOW_END_X_M]
        self.beam_nodes = {}

    def collar_nodes(self, az):
        """The farm's own outer chords (axis r 36 m), rotor bay included, in the plane of one blade or all three."""
        pool = {n for e, md in zip(self.m.el, self.b.meta) if md['fam'] == 'collar' for n in (e['a'], e['b'])}
        out = []
        for n in pool:
            x, y, z = self.m.X[n]
            if math.hypot(y, z) > 34.0 and (az is None or abs((math.degrees(math.atan2(z, y))-az+180) % 360-180) < 0.5):
                out.append(n)
        return out

    def member(self, a, b, family, group, section, material=None):
        material = material or self.cfg['material']
        if group not in self.b.sec:
            self.b.sec[group] = dict(r=section[0], t=section[1], mat=material, fam=family, rmax=dict(ochord=0.45, olace=0.35 if group.endswith('leg') else 0.25).get(family, 0.6))
            if family == 'ochord' and group.split(':')[1] in ('0leg', '1', '2', '3', '4', '5'):
                self.b.sec[group]['area_floor'] = self.cfg['chord_area_floor_m2']
        s = self.b.sec[group]
        self.m.beam(a, b, fe.tube(s['r'], s['t']), mdl.mat(s['mat']), group=group)
        self.b.meta.append(dict(fam=family, group=group))

    def zone(self, x):
        if x < self.x_knee:
            return '0leg'
        for k, edge in enumerate((-72.0, -36.0, 0.0, self.x_shield, self.x_ring_aft, self.cfg['deck_web_to_x'], 160.0, 999.0)):
            if x < edge:
                return f'{k+1}'

    def spread(self, a, c):
        n = max(1, round((c-a)/self.cfg['bay_m'])); return [a+(c-a)*k/n for k in range(1, n+1)]

    def stations(self):
        xs = [self.x_foot]+self.spread(self.x_foot, self.x_knee)+self.spread(self.x_knee, self.x_shield)+self.spread(self.x_shield, self.x_ring_aft)
        return xs+[q for q in self.collar_x if q > self.x_ring_aft+0.01]

    def corners(self, x):
        """Chord positions (radius, tangential offset); the leg rises from the engine ring to the beam along the blade chamfer."""
        c = self.cfg; rise = min(1.0, (x-self.x_foot)/(self.x_knee-self.x_foot)); r0 = LEG_FOOT_R_M+(c['inner_chord_r_m']-LEG_FOOT_R_M)*rise
        d, w = c['depth_radial_m'], c['half_width_m']
        return [(r0, -w), (r0, w), (r0+d, w), (r0+d, -w)]

    def build_beam(self, az):
        c = self.cfg; rows = {}; prev = None
        for k, x in enumerate(self.stations()):
            row = [self.m.node(polar(x, r, az, t)) for r, t in self.corners(x)]; rows[x] = row; z = self.zone(x-0.01)
            for i in range(4):
                self.member(row[i], row[(i+1) % 4], 'olace', f'olace:{z}', c['lace'])
            self.member(row[0], row[2], 'olace', f'olace:{z}', c['lace'])
            if prev:
                for i in range(4):
                    j = (i+1) % 4
                    self.member(prev[i], row[i], 'ochord', f'ochord:{z}', c['chord'])
                    self.member(*((prev[i], row[j]) if k % 2 else (prev[j], row[i])), 'olace', f'olace:{z}', c['lace'])
            prev = row
        self.beam_nodes[az] = rows

    def row(self, az, x):
        rows = self.beam_nodes[az]; return rows[min(rows, key=lambda q: abs(q-x))]

    def nearest(self, nodes, target, n=1):
        return sorted(nodes, key=lambda q: np.linalg.norm(self.m.X[q]-self.m.X[target]))[:n]

    def engine_frame(self):
        """A braced collar of eight posts round each engine, joined to its neighbours, to a hub ring on the main beam and to the feet of the beams."""
        c = self.cfg; ring = list(self.b.station_nodes[mdl.X_RING].values()); planes = dict(a=ENGINE_FRAME_X_M[0], f=ENGINE_FRAME_X_M[1])
        hub = {t: {az: self.m.node(polar(x, HUB_RING_R_M, az)) for az in range(0, 360, 30)} for t, x in planes.items()}
        collars = {}
        for engine in ENGINE_AZIMUTHS_DEG:
            place = lambda x, turn: polar(x, ENGINE_R_M+COLLAR_R_M*math.cos(math.radians(turn)), engine, COLLAR_R_M*math.sin(math.radians(turn)))
            collars[engine] = {t: [self.m.node(place(x, 45*k)) for k in range(8)] for t, x in planes.items()}
        for t in planes:
            for az in range(0, 360, 30):
                self.member(hub[t][az], hub[t][(az+30) % 360], 'oframe', 'oframe:hub', c['frame'])
        for k, az in enumerate(range(0, 360, 30)):
            self.member(hub['a'][az], hub['f'][az], 'oframe', 'oframe:hub', c['strut']); self.member(hub['a'][az], hub['f'][(az+30) % 360], 'oframe', 'oframe:hub', c['strut'])
            for q in self.nearest(ring, hub['f'][az], 2):
                self.member(hub['f'][az], q, 'oframe', 'oframe:hub', c['frame'])
        for collar in collars.values():
            for k in range(8):
                nxt = (k+1) % 8
                for t in planes:
                    self.member(collar[t][k], collar[t][nxt], 'oframe', 'oframe:collar', c['frame'])
                self.member(collar['a'][k], collar['f'][k], 'oframe', 'oframe:post', c['strut'])
                self.member(*((collar['a'][k], collar['f'][nxt]) if k % 2 else (collar['a'][nxt], collar['f'][k])), 'oframe', 'oframe:post', c['strut'])
            for k in (3, 4, 5):
                for t, other in (('a', 'f'), ('f', 'a')):
                    for q in self.nearest(list(hub[t].values()), collar[t][k], 1):
                        self.member(collar[t][k], q, 'oframe', 'oframe:spoke', c['frame'])
                    for q in self.nearest(list(hub[other].values()), collar[t][k], 1):
                        self.member(collar[t][k], q, 'oframe', 'oframe:spoke', c['strut'])
        order = sorted(collars)
        for one, two in zip(order, order[1:]+order[:1]):
            pairs = {t: ((collars[one][t][1], collars[two][t][7]), (collars[one][t][3], collars[two][t][5])) for t in planes}
            for k in (0, 1):
                for t in planes:
                    self.member(*pairs[t][k], 'oframe', 'oframe:tie', c['frame'])
                self.member(pairs['a'][k][0], pairs['f'][k][1], 'oframe', 'oframe:tieweb', c['strut'])
            for t in planes:
                self.member(pairs[t][0][0], pairs[t][1][1], 'oframe', 'oframe:tieweb', c['strut'])
        rim = {t: [n for collar in collars.values() for n in collar[t]] for t in planes}
        for az in AZIMUTHS_DEG:
            rows = sorted(self.beam_nodes[az])
            for n in self.row(az, rows[0]):
                spread = 2 if az in (30.0, 150.0) else 3
                for t in planes:
                    if az in (30.0, 150.0):
                        near = self.nearest(rim[t], n, spread)
                    else:
                        near = [self.nearest(collars[e][t], n, 1)[0] for e in sorted(collars, key=lambda e: abs((e-az+180) % 360-180))[:2]]
                    for q in near:
                        self.member(n, q, 'oframe', 'oframe:foot', c['frame'])
        self.collars = [collars[e]['a'] for e in ENGINE_AZIMUTHS_DEG]

    def blade_plane_struts(self, x, tag):
        """A pair of struts from the hull to the beam in the plane of each blade, edge-on to its glowing faces, spread along the ship."""
        xs = sorted(self.b.station_nodes, key=lambda q: abs(q-x)); near = [xs[0], max(xs[1], xs[2])]
        for az in AZIMUTHS_DEG:
            for n in self.row(az, x)[:2]:
                for q in near:
                    self.member(n, self.nearest(list(self.b.station_nodes[q].values()), n)[0], 'oseam', f'oseam:{tag}', self.cfg['strut'])

    def knee_struts(self):
        """From each knee back to the hull along the cut aft edge of the blade, outside its glowing area, feet spread round the hull."""
        ring = self.b.station_nodes[min(self.b.station_nodes, key=lambda q: abs(q-(mdl.X_RING+5.0)))]; hull = list(ring.values())
        for az in AZIMUTHS_DEG:
            left, right = self.row(az, self.x_knee)[:2]
            for n, side in ((left, -30.0), (right, 30.0)):
                for turn in (side, 0.0):
                    foot = min(hull, key=lambda q: np.linalg.norm(self.m.X[q]-np.array(polar(self.m.X[hull[0]][0], 5.0, az+turn))))
                    self.member(n, foot, 'oseam', 'oseam:knee', (0.45, 0.014))

    def shield_wheel(self):
        """The ribs of the heat shield: a hoop at the beams' radius and twelve spokes between the blades, so nothing crosses a blade."""
        c = self.cfg; x = self.x_shield; steps = [15+30*k for k in range(12)]; hull = list(self.b.station_nodes[min(self.b.station_nodes, key=lambda q: abs(q-x))].values())
        rim = {az: self.m.node(polar(x, c['inner_chord_r_m'], az)) for az in steps}; mid = {az: self.m.node(polar(x, 20.0, az)) for az in steps}
        for k, az in enumerate(steps):
            nxt = steps[(k+1) % 12]; beam = float(az+15)
            self.member(rim[az], mid[az], 'oframe', 'oframe:wheel', c['strut'])
            for h in self.nearest(hull, mid[az], 2):
                self.member(mid[az], h, 'oframe', 'oframe:wheel', c['strut'])
            if beam in AZIMUTHS_DEG:
                left, right = self.row(beam, x)[:2]
                self.member(rim[az], left, 'oframe', 'oframe:wheelrim', c['strut']); self.member(right, rim[nxt], 'oframe', 'oframe:wheelrim', c['strut'])
                self.member(mid[az], left, 'oframe', 'oframe:wheel', c['strut']); self.member(mid[nxt], right, 'oframe', 'oframe:wheel', c['strut'])
            else:
                self.member(rim[az], rim[nxt], 'oframe', 'oframe:wheelrim', c['strut']); self.member(mid[az], mid[nxt], 'oframe', 'oframe:wheel', c['strut'])
                self.member(*((mid[az], rim[nxt]) if k % 2 else (rim[az], mid[nxt])), 'oframe', 'oframe:wheel', c['strut'])

    def deck_web(self):
        """From the rotor bay to the bow the beam and the farm's outer chord work as one deep girder, which hands the thrust to the tank deck."""
        c = self.cfg; xs = self.collar_x
        for az in AZIMUTHS_DEG:
            pool = self.collar_nodes(az); at = lambda x: min(pool, key=lambda n: abs(self.m.X[n][0]-x))
            for k, x in enumerate(xs):
                name = 'deck' if x <= c['deck_web_to_x'] else 'farm'
                for n in self.row(az, x)[:2]:
                    self.member(n, at(x), 'oframe', f'oframe:{name}', c['strut'])
                if k:
                    for i in range(2):
                        self.member(self.row(az, xs[k-1])[i], at(x), 'oframe', f'oframe:{name}web', c['strut'])
                        self.member(self.row(az, x)[i], at(xs[k-1]), 'oframe', f'oframe:{name}web', c['strut'])
            tip = at(self.collar_x[-1])
            for n in self.row(az, self.collar_x[-1])[:2]:
                self.member(n, tip, 'oframe', 'oframe:bow', c['strut'])

    def mark_adjusters(self):
        self.b.beam_front_x = -100.0; leg = np.array([self.x_knee-self.x_foot, self.cfg['inner_chord_r_m']-LEG_FOOT_R_M])
        self.b.leg_length_m = float(np.linalg.norm(leg)); self.b.leg_axis = leg/self.b.leg_length_m

    def thrust_at_engines(self):
        """Each engine loads its own frame node; the lumped drive body becomes four engine bodies 13.8 m aft of the frame."""
        b = self.b; bodies = b.cfg['bodies']; drive = next(q for q in bodies if q['kind'] == 'drive'); old = b.bnodes[drive['name']]
        for e, md in zip(self.m.el, b.meta):
            if old in (e['a'], e['b']):
                e['on'] = False
        self.m.spring(old, b.noz[0], [1e9]*6, group='iface'); b.meta.append(dict(fam='iface', group='iface'))
        arms = [self.m.node(polar(drive['c'][0], ENGINE_R_M, az)) for az in ENGINE_AZIMUTHS_DEG]
        for a, collar in zip(arms, self.collars):
            for n in collar:
                b.link(a, n)
        b.noz_old, b.noz = b.noz, arms; place = b.attach
        def attach(parts):
            place(parts); q = next(p for p in parts if p['kind'] == 'drive')
            b.m.pm.pop(old, None); b.m.pi.pop(old, None)
            own = q['m']/4
            for a in arms:
                b.m.mass(a, own); b.m.inertia(a, np.diag([own*12.5, own*86.0, own*86.0]))
        b.attach = attach

    def keep_ship_radii(self):
        """The ship's own tubes gain wall, not radius, so their clearances stay; only slender tubes and the tank deck's may grow outward."""
        for section in self.b.sec.values():
            section['rmax'] = max(section['r']+0.001, 0.47 if section['fam'] == 'deck' else 0.2)

    def build(self):
        self.keep_ship_radii()
        for az in AZIMUTHS_DEG:
            self.build_beam(az)
        self.engine_frame(); self.knee_struts(); self.shield_wheel()
        for x in self.cfg['seam_struts_x']:
            self.blade_plane_struts(x, 'seam')
        self.deck_web(); self.mark_adjusters(); self.thrust_at_engines()


def load(cfg, case):
    """The production structure with the full-power ship's masses; rebuilt once, then read from the machine's temporary folder."""
    import pickle, tempfile
    kept = Path(tempfile.gettempdir())/f"outer_frame_{REF}_{cfg['drop_fortress']}.pickle"
    if not kept.exists():
        part = kept.with_suffix(f'.{case}'); part.write_bytes(pickle.dumps(rebuild(cfg, case))); part.replace(kept)
    d, b, hs = pickle.loads(kept.read_bytes())
    for s in hs:
        s['cfg']['thrust'] = cfg['thrust']
    b.cfg['thrust'] = cfg['thrust']
    return d, b, hs


def rebuild(cfg, case):
    _, probe, _, _, _ = P.load(REF, tag=f'of_probe_{case}'); noz = float(np.mean([probe.m.X[n][0] for n in probe.noz]))
    snap = VF.fda_snapshot(2, noz)
    if cfg['drop_fortress']:
        S = json.loads(snap.read_text())
        total = lambda: sum(q['m'] for q in S['states'][0]['bodies'])/1e3
        before = total()
        for st in S['states']:
            st['bodies'] = [q for q in st['bodies'] if not q['name'].startswith('FORTRESS')]
        S['departure_t'] -= before-total()
        snap = snap.with_name(f'psa_input_outer_frame_{case}.json'); snap.write_text(json.dumps(S))
    d, b, hs, _, _ = P.load(REF, snapshot=snap, tag=f'of_{case}')
    return d, b, hs


def family_mass_t(b):
    return {k: round(v/1e3, 1) for k, v in b.structure_mass()[1].items()}


FORCES = ('N', 'Vy', 'Vz', 'T', 'My', 'Mz')


def beam_share(b, hs, at_x, locked=None):
    """Part of the axial force through a cut at at_x that the outer beams carry (steady thrust, fullest ship)."""
    b.attach(hs[0]['cfg']['bodies']); _, forces = an.solve(b); beam = total = 0.0
    if locked:
        forces = [p and dict(p, N=p['N']+q['N']) for p, q in zip(forces, locked)]
    for e, md, f in zip(b.m.el, b.meta, forces):
        if f is None or md['fam'] in ('mount',):
            continue
        a, c = b.m.X[e['a']], b.m.X[e['b']]
        if (a[0]-at_x)*(c[0]-at_x) >= 0:
            continue
        axial = f['N']*abs(c[0]-a[0])/f['L']; total += axial; beam += axial*(md['fam'] in ('ochord', 'olace'))
    return dict(x_m=at_x, total_MN=-total/1e6, beams_MN=-beam/1e6, share=beam/total)


def modal_state(b, hs):
    rows = []
    for s in hs:
        b.attach(s['cfg']['bodies']); f1, mode = c3.first_mode(b)
        for nm, partial in c3.CASES:
            g = critical_state(b, partial)
            rows.append(dict(left=s['left'], case=nm, lam=g.get('lam') or 12.0, kind=g.get('kind'), mode=g.get('mode'), f1_Hz=f1, f1_mode=mode))
    return rows


def stiffen(b, mode, need, families):
    energy, rest = c3.energies(b, mode); total = sum(energy.values())+rest; mass = c3.group_mass(b)
    ranked = sorted((g for g in energy if energy[g] > 0 and b.sec[g]['fam'] in families), key=lambda g: -energy[g]/max(mass.get(g, 1.0), 1.0))
    picked, cover = [], 0.0
    for g in ranked:
        picked.append(g); cover += energy[g]/total
        if cover >= 0.6 or len(picked) >= 12:
            break
    step = min(0.6, 1.1*need/max(cover, 1e-3))
    for g in picked:
        s = b.sec[g]
        if s['fam'] not in ('spine', 'hub') and s['r']*(1+step)**(1/3) <= s['rmax']:
            s['r'] *= (1+step)**(1/3)
        else:
            s['t'] = min(s['t']*(1+step), s['r']/4)
    b.update_sections()
    return dict(step=step, cover=cover, picked={g: round(energy[g]/total, 3) for g in picked})


OUTER = ('ochord', 'olace', 'oframe', 'oseam')


def resize(b, env, outer_may_shrink):
    """Lightest passing tube for every failing group; the ship's own members never get smaller, the new ones only while first sized."""
    u, _ = a3.utilisation(b, env); worst = {}
    for v, md in zip(u, b.meta):
        worst[md['group']] = max(worst.get(md['group'], 0.0), v)
    keep = {g: dict(s) for g, s in b.sec.items() if worst.get(g, 0.0) <= 1.0 and not (outer_may_shrink and s['fam'] in OUTER)}
    if len(keep) < len(b.sec):
        a3.size3(b, env)
    for g, s in keep.items():
        b.sec[g].update(s)
    for g, s in b.sec.items():
        if s['fam'] == 'ochord' and s.get('area_floor', 0.0) > 2*math.pi*s['r']*s['t']:
            s['t'] = s['area_floor']/(2*math.pi*s['r'])
    b.update_sections()
    return sorted(set(b.sec)-set(keep))


def preload(b, target_N):
    """Member forces when the adjusters at the leg feet are run out until the three beams carry target_N more, then locked.

    The leg grows along its own axis only, as if its feet moved away from the engine frame; returns the forces and the stroke in metres."""
    legs = [e for e, md in zip(b.m.el, b.meta) if md['group'].endswith(':0leg')]
    for e in legs:
        e['mat'] = dict(e['mat'], alpha=1.0); a, c = b.m.X[e['a']], b.m.X[e['b']]; along = c-a
        rise = (np.hypot(*c[1:])-np.hypot(*a[1:])); e['dT'] = 1e-3*((along[0]*b.leg_axis[0]+rise*b.leg_axis[1])/np.linalg.norm(along))**2
    b.m.loads, b.m.follow = {}, {}; kept = fast_fe.ORIGINAL
    f = kept['element_forces'](b.m, kept['solve_static'](b.m, inertia_relief=True, thermal=True)['u'])
    for e in legs:
        e['dT'] = 0.0
    b.update_sections()
    chords = [i for i, (e, md) in enumerate(zip(b.m.el, b.meta)) if md['fam'] == 'ochord' and min(b.m.X[e['a']][0], b.m.X[e['b']][0]) < b.beam_front_x < max(b.m.X[e['a']][0], b.m.X[e['b']][0])]
    gained = -sum(f[i]['N'] for i in chords); k = target_N/gained
    return [q and {n: v*k for n, v in q.items() if n in FORCES} for q in f], 1e-3*k*b.leg_length_m


def all_cases(b, hs, preload_N):
    """Every load case twice: adjusters neutral, and adjusters run out and locked."""
    cases = an.cases(b, hs); b.preload_N = None
    if not preload_N:
        return cases
    b.attach(hs[0]['cfg']['bodies']); extra, b.stroke_m = preload(b, preload_N); b.preload_N = np.array([q['N'] if q else 0.0 for q in extra]); keys = FORCES
    locked = []
    for c in cases:
        if c.get('acs'):
            continue
        k = 1.0/c['scale'] if abs(c['scale']) > 1e-3 else 0.0
        locked.append(dict(c, name=c['name']+' + locked preload', f=[p and dict(p, **{q: p[q]+k*e[q] for q in keys}) for p, e in zip(c['f'], extra)]))
    return cases+locked


def critical_state(b, partial):
    """The lower of the two adjuster states."""
    neutral = c3.crit(b, partial)
    if getattr(b, 'preload_N', None) is None:
        return neutral
    solve = an.reduced_stability
    try:
        an.reduced_stability = lambda b_, N, **kw: solve(b_, list(np.array(N)+b.preload_N), **kw)
        locked = c3.crit(b, partial)
    finally:
        an.reduced_stability = solve
    return min((neutral, locked), key=lambda g: g.get('lam') or 12.0)


def close(b, hs, passes, families, log, sizing_rounds=4, preload_N=0.0):
    history = []; total = sizing_rounds+passes
    for k in range(total+1):
        sizing = k < sizing_rounds; env = a3.envelope3(b, all_cases(b, hs, preload_N)); resized = resize(b, env, sizing); u, _ = a3.utilisation(b, env)
        entry = dict(k=k, members_t=b.structure_mass()[0]/1e3, families=family_mass_t(b), umax=float(u.max()), at_member=b.meta[int(u.argmax())]['group'], resized=len(resized))
        if sizing:
            history.append(entry); log(json.dumps(entry)); continue
        rows = modal_state(b, hs); worst = min(rows, key=lambda r: r['lam']); soft = min(rows, key=lambda r: r['f1_Hz'])
        entry.update(lam=worst['lam'], at=f"{worst['left']}{worst['case']}", f1_Hz=soft['f1_Hz']); history.append(entry); log(json.dumps(entry))
        lam_ok, f1_ok = worst['lam'] >= TARGET['lam']-2e-3, soft['f1_Hz'] >= TARGET['f1_Hz']-5e-4
        if k == total or (lam_ok and f1_ok and not resized):
            break
        if not lam_ok and worst['mode'] is not None:
            entry['stiffened'] = stiffen(b, worst['mode'], TARGET['lam']/worst['lam']-1, families)
        elif not f1_ok:
            entry['stiffened'] = stiffen(b, soft['f1_mode'], (TARGET['f1_Hz']/soft['f1_Hz'])**2-1, families)
        log('   '+json.dumps(entry.get('stiffened')))
    return history, rows


EVENTS = ((30.0, -125.0), (270.0, -125.0), (30.0, -40.0), (270.0, -40.0), (270.0, 60.0), (30.0, 113.0))


class Cut:
    """One beam cut through between two stations; strength is then judged at the accidental factor 1.0."""

    def __init__(self, b, az, x0):
        self.b, self.members = b, []
        for i, (e, md) in enumerate(zip(b.m.el, b.meta)):
            p, q = b.m.X[e['a']], b.m.X[e['b']]; mid = 0.5*(p+q); turn = abs((math.degrees(math.atan2(mid[2], mid[1]))-az+180) % 360-180)
            if md['fam'] in ('ochord', 'olace') and min(p[0], q[0]) < x0 < max(p[0], q[0]) and turn < 20:
                self.members.append(i)

    def __enter__(self):
        self.factor = a3.LF, an.LF_ULT; a3.LF = an.LF_ULT = 1.0
        for i in self.members:
            self.b.m.el[i]['on'] = False
        return self

    def __exit__(self, *_):
        a3.LF, an.LF_ULT = self.factor
        for i in self.members:
            self.b.m.el[i]['on'] = True


def steady_envelope(b, s):
    b.attach(s['cfg']['bodies']); _, f = an.solve(b); get = lambda fn: np.array([fn(q) if q else 0.0 for q in f])
    return dict(Nc=get(lambda q: max(0.0, -q['N'])), Nt=get(lambda q: max(0.0, q['N'])), M=get(lambda q: math.hypot(q['My'], q['Mz'])),
                T=get(lambda q: abs(q['T'])), V=get(lambda q: math.hypot(q['Vy'], q['Vz'])))


def full_envelope(b, hs, preload_N):
    """Largest forces over every load case and, scaled to the accidental factor, every lost-beam event."""
    env = a3.envelope3(b, all_cases(b, hs, preload_N)); accidental = 1.0/a3.LF
    for az, x0 in EVENTS:
        with Cut(b, az, x0) as cut:
            for s in (hs[0], hs[-1]):
                lost = steady_envelope(b, s)
                for key, values in lost.items():
                    values[cut.members] = 0.0; env[key] = np.maximum(env[key], accidental*values)
    return env


def balance(b, hs, base, log, preload_N, rounds, settle):
    """Fully stressed design: every tube follows its forces up and down, the ship's own never below their size today; then growth only."""
    for k in range(rounds+settle):
        env = full_envelope(b, hs, preload_N); u, _ = a3.utilisation(b, env); worst = {}
        for v, md in zip(u, b.meta):
            worst[md['group']] = max(worst.get(md['group'], 0.0), v)
        entry = dict(k=k, members_t=round(b.structure_mass()[0]/1e3, 1), umax=round(float(u.max()), 3), at=b.meta[int(u.argmax())]['group']); log(json.dumps(entry))
        if k >= rounds and u.max() <= 1.0:
            return
        kept = {g: dict(s) for g, s in b.sec.items() if worst.get(g, 0.0) <= 1.0} if k >= rounds else {}
        a3.size3(b, env); grown = {g: dict(s) for g, s in b.sec.items()}
        for g, s in base.items():
            b.sec[g].update(s)
        b.update_sections(); u, _ = a3.utilisation(b, env); fails = {md['group'] for v, md in zip(u, b.meta) if v > 1.0}
        for g in base:
            if g in fails:
                b.sec[g].update(grown[g])
        for g, s in kept.items():
            b.sec[g].update(s)
        for s in b.sec.values():
            if s['fam'] == 'ochord' and s.get('area_floor', 0.0) > 2*math.pi*s['r']*s['t']:
                s['t'] = s['area_floor']/(2*math.pi*s['r'])
        b.update_sections()


def survive(b, hs, log, rounds=12):
    """Every lost-beam event at full thrust: strengthen what fails, then report stability and strength."""
    for _ in range(rounds):
        changed = set()
        for az, x0 in EVENTS:
            with Cut(b, az, x0):
                for s in (hs[0], hs[-1]):
                    changed |= set(resize(b, steady_envelope(b, s), False))
        log('lost-beam sizing', round(b.structure_mass()[0]/1e3, 1), 't', sorted(changed))
        if not changed:
            break
    out = []
    for az, x0 in EVENTS:
        with Cut(b, az, x0):
            rows = []
            for s in (hs[0], hs[-1]):
                u, _ = a3.utilisation(b, steady_envelope(b, s)); lam = min(c3.crit(b, p).get('lam') or 12.0 for _, p in c3.CASES)
                rows.append(dict(left=s['left'], lam=lam, umax=float(u.max()), at=b.meta[int(u.argmax())]['group']))
        out.append(dict(az_deg=az, x_m=x0, lam=min(r['lam'] for r in rows), umax=max(r['umax'] for r in rows), rows=rows))
        log('lost', az, x0, 'lam', round(out[-1]['lam'], 2), 'u', round(out[-1]['umax'], 2))
    return out


def run(case, overrides):
    t0 = time.time(); cfg = copy.deepcopy(DEFAULT); cfg.update(overrides)
    log = lambda *a: print(f'[{time.time()-t0:5.0f}s]', *a, flush=True)
    d, b, hs = load(cfg, case); base_t = b.structure_mass()[0]/1e3; log('loaded', len(b.m.el), 'elements', round(base_t, 1), 't members')
    base = {g: dict(s) for g, s in b.sec.items()}
    if cfg['beams']:
        OuterFrame(b, cfg).build(); log('outer frame built', len(b.m.el), 'elements', family_mass_t(b))
    if cfg.get('start_from'):
        for g, s in json.loads((HERE/'results'/f"{cfg['start_from']}.json").read_text())['sections'].items():
            if s['fam'] in OUTER and g in b.sec:
                b.sec[g].update(r=s['r'], t=s['t'])
        b.update_sections()
    every = {s['fam'] for s in b.sec.values()}
    extra_N = cfg['preload_N'] if cfg['beams'] else 0.0
    if cfg['beams']:
        balance(b, hs, base, log, extra_N, cfg['rounds'], 6)
    history, rows = close(b, hs, cfg['passes'], every, log, sizing_rounds=0 if cfg['beams'] else 4, preload_N=extra_N)
    events = survive(b, hs, log, 1) if cfg['beams'] else []
    joints_t = an.joints(b, a3.envelope3(b, an.cases(b, hs)))[0]/1e3
    out = dict(case=case, lost_beam=events, config=cfg, base_members_t=base_t, history=history, joints_t=joints_t,
               stability=[{k: v for k, v in r.items() if 'mode' not in k} for r in rows],
               adjuster_stroke_m=preload(b, extra_N)[1] if extra_N else 0.0,
               share_locked=[beam_share(b, hs, x, preload(b, extra_N)[0]) for x in (-100.0, -40.0, 20.0, 70.0)] if extra_N else [],
               share=[beam_share(b, hs, x) for x in (-100.0, -40.0, 20.0, 70.0, 100.0, 150.0, 190.0)] if cfg['beams'] else [],
               sections={g: dict(r=s['r'], t=s['t'], mat=s['mat'], fam=s['fam']) for g, s in b.sec.items()}, seconds=time.time()-t0)
    (HERE/'results'/f'{case}.json').write_text(json.dumps(out, indent=1, default=float))
    log('share', json.dumps([[round(q['share'], 2) for q in out[k]] for k in ('share', 'share_locked')]), 'joints', round(joints_t, 1))
    return b, hs, out


if __name__ == '__main__':
    run(sys.argv[1], {k: (json.loads(v) if v[0] in '[{-0123456789tf' else v) for k, v in (a.split('=', 1) for a in sys.argv[2:])})
