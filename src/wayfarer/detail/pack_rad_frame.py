"""Detail pack rad_frame (docs/MODULES.md): RAD.FRAME, how the radiating sheet hangs in its truss and how heat reaches it (WF-THERMAL).

Built in the blade component's frame (components/revision.py radiator(): u along the blade from its mid-length, v across it from the root
edge, z normal to the sheet) into WF_DETAIL_RAD_FRAME.blend, which WF_RADIATOR links at its origin, so every blade carries the same mesh.
The screen keeps every footprint off the emitting cells (thermal_geometry.cell_span over the full ribbon width): the frame fittings sit
inside the non-emitting bay joints or beyond the blade's edges, and the trunk and travel fittings in the plan shadow of the member they sit on. Owned with data/detail/rad_frame.toml.
"""
import math

import production_detail as pd

PACK = 'rad_frame'
ASM = 'RAD.FRAME'
X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
MANIFOLD_RADIUS_M, MANIFOLD_TOP_Z_M, BRANCH_RADIUS_M = 0.05, 0.17, 0.12     # as drawn by architecture_parts.thermal_hardware

H6A_ASSEMBLIES = 'data/architecture/wsi_1_0_assemblies.json'     # default of architecture_parts.assemblies


def blade(s):
    """Blade length, ribbon width and count, gap, truss half depth and the frame stations (u) of the component."""
    from spec import derived
    d = derived(s); g = s['radiators']['geometry']; L = d['blade_length_m']
    return dict(L=L, w=d['ribbon_width_m'], n=d['ribbons'], gap=d['gap_m'], half=g['truss_depth_m']/2,
                stations=[-L/2+L*j/g['major_bays'] for j in range(g['major_bays']+1)])


def outward(u, size, b):
    """Centre of a part of length size at station u: on the station inside a bay joint, pushed outward at the blade's two ends."""
    if u <= -b['L']/2+1e-9:
        return u-size/2-1e-4
    if u >= b['L']/2-1e-9:
        return u+size/2+1e-4
    return u


def part(family, name, material, function, mesh, bevel=0.0):
    return pd.element(ASM, family, name, material, 'ENGINEERING_FLEXIBLE', function, *mesh, bevel=bevel)


def prism_across_u(u, thickness, outline_vz):
    """Closed plate of a (v, z) outline in either winding, centred on station u and thickness thick along the blade, faces outward."""
    n = len(outline_vz); turn = sum(v0*z1-v1*z0 for (v0, z0), (v1, z1) in zip(outline_vz, outline_vz[1:]+outline_vz[:1]))
    outline_vz = outline_vz if turn > 0 else outline_vz[::-1]
    vs = [(u+side*thickness/2, v, z) for side in (-1, 1) for v, z in outline_vz]
    fs = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    return vs, fs


def inside_cut(s, vs, margin):
    """True when every point stays on the blade side of the aft-outer cut (thermal_geometry.chamfer), margin metres off it."""
    import thermal_geometry as tg
    cut = tg.chamfer(s)
    return cut is None or min(tg.chamfer_keep(cut, p[0], p[1]) for p in vs)/math.hypot(cut['w'], cut['a']) >= margin


def manifold_stations(s):
    """Blade-local u of the HOT fin manifolds the architecture generator draws (architecture_parts.thermal_hardware)."""
    import architecture
    import thermal_geometry as tg
    lay = architecture.radiator_layout(s); centre = tg.blade_of(s)['center_x_m']
    count = int((lay['hot_x'][1]-lay['manifold_x'][0])/lay['manifold_pitch_m']+1e-6)+1
    return [lay['manifold_x'][0]+i*lay['manifold_pitch_m']-centre for i in range(count)]


def section_valve_spans(s):
    """Blade-local u spans of the H6a section valves, whose bodies reach the root trunks on two of the three blades."""
    import json
    import architecture
    import thermal_geometry as tg
    built = json.loads((architecture.ROOT/s['architecture'].get('assemblies', H6A_ASSEMBLIES)).read_text())
    offset = architecture.dx(s)-tg.blade_of(s)['center_x_m']; spans = set()
    for p in built['parts']:
        if p['family'] == 'h6a_hardware' and '_Valve' in p['name']:
            row = p['matrix'][:4]; along = [sum(row[i]*v[i] for i in range(3))+row[3] for v in built['meshes'][p['mesh']]['v']]
            spans.add((round(min(along)+offset, 4), round(max(along)+offset, 4)))
    return sorted(spans)


def trunk_keepouts(s):
    """Blade-local u spans along the root trunks already taken by bellows, the coolant feed end, the trunk-column branches and its valves."""
    import architecture
    import thermal_geometry as tg
    d = tg.blade_of(s); p = s['prototype']; bellows = p['coolant_trunk_bellows_length_m']/2
    h6a = architecture.config(s)['radiators']['h6a']; aft = h6a.get('aft_section')
    branches = h6a['branches_x']+([aft['stations']['branch_x']] if aft else [])
    root = (tg.stations(s, d)['roots'][0]-d['center_x_m'])/d['cos']
    feed_aft = root-p['radiator_mount_block_m']-p['coolant_feed_loop_span_m']-tg.chase_radius(s)
    return (section_valve_spans(s)+[(j['u']-bellows, j['u']+bellows) for j in tg.bay_joints(s, d)]+[(feed_aft, root+tg.chase_radius(s))]
            + [(x+architecture.dx(s)-d['center_x_m']-BRANCH_RADIUS_M, x+architecture.dx(s)-d['center_x_m']+BRANCH_RADIUS_M) for x in branches])


def frame_clamps(q, b, r):
    out = []; v0 = r*(b['w']+b['gap'])
    for j, u in enumerate(b['stations']):
        for side, sz in (('T', 1), ('B', -1)):
            for i in range(1, q['clamps_per_frame']+1):
                clamp = pd.box((outward(u, q['clamp_u_m'], b), v0+b['w']*i/(q['clamps_per_frame']+1), sz*b['half']), (X, Y, Z),
                               (q['clamp_u_m'], q['clamp_v_m'], q['clamp_z_m']))
                out.append(part('Clamps', f'RAD_R{r}_S{j:02}_{side}_C{i}', 'xf_machinery', 'band clamp on the transverse frame tube', clamp, q['bevel_m']))
    return out


def frame_webs(s, q, b, r):
    """Hangers from the frame tubes to the sheet's bay joint, and the diagonal webs between them, at every frame station."""
    import thermal_geometry as tg
    out = []; v0 = r*(b['w']+b['gap']); v1 = v0+b['w']; tube = b['half']-tg.FRAME_R
    hangers = [v0+b['w']*i/(q['clamps_per_frame']+1) for i in range(1, q['clamps_per_frame']+1)]
    spar = s['prototype']['radiator_leading_spar_radius_m']; manifolds = manifold_stations(s)
    for j, u in enumerate(b['stations']):
        uh, uf, uw = outward(u, q['hanger_u_m'], b), outward(u, q['foot_u_m'], b), outward(u, 2*q['web_radius_m'], b)
        crossed = min(abs(m-u) for m in manifolds) < MANIFOLD_RADIUS_M+q['foot_u_m']/2
        sheet = spar if j == len(b['stations'])-1 else MANIFOLD_TOP_Z_M if crossed else s['prototype']['radiator_expansion_joint_radius_m']
        neck = sheet+q['foot_z_m']
        for side, sz in (('T', 1), ('B', -1)):
            for i, v in enumerate(hangers, 1):
                head, waist = q['hanger_head_v_m']/2, q['hanger_neck_v_m']/2
                leaf = prism_across_u(uh, q['hanger_u_m'], [(v-head, sz*tube), (v+head, sz*tube), (v+waist, sz*neck), (v-waist, sz*neck)])
                foot = pd.box((uf, v, sz*(sheet+neck)/2), (X, Y, Z), (q['foot_u_m'], q['foot_v_m'], neck-sheet))
                out.append(part('Hangers', f'RAD_R{r}_S{j:02}_{side}_Hanger{i}', 'xf_frame',
                                'tapered flexure hanger carrying the radiating sheet from the frame tube', leaf))
                out.append(part('Hangers', f'RAD_R{r}_S{j:02}_{side}_Foot{i}', 'xf_structure', 'hanger foot on the non-emitting bay joint', foot))
            tops = [v0+q['web_edge_inset_m']]+hangers+[v1-q['web_edge_inset_m']]; middle = (len(tops)-1)/2
            for i in range(len(tops)-1):
                high, low = (tops[i], tops[i+1]) if i+.5 < middle else (tops[i+1], tops[i])
                rod = pd.rod((uw, high, sz*tube), (uw, low, sz*neck), q['web_radius_m'], 6)
                out.append(part('Webs', f'RAD_R{r}_S{j:02}_{side}_Web{i}', 'xf_structure',
                                'diagonal web between the frame tube and the hanger feet', rod))
    return out


def frame_haunches(q, b, r):
    out = []; v0 = r*(b['w']+b['gap']); v1 = v0+b['w']; toe = q['haunch_toe_m']
    for j, u in enumerate(b['stations']):
        for side, sz in (('T', 1), ('B', -1)):
            for edge, v, sv in (('R', v0, 1), ('O', v1, -1)):
                top, foot = b['half'], b['half']-q['haunch_z_m']
                outline = [(v, sz*top), (v+sv*q['haunch_v_m'], sz*top), (v+sv*q['haunch_v_m'], sz*(top-toe)), (v+sv*toe, sz*foot), (v, sz*foot)]
                out.append(part('Gussets', f'RAD_R{r}_S{j:02}_{side}_{edge}', 'xf_structure', 'haunch plate at the truss node (frame, edge chord and depth post)',
                                prism_across_u(outward(u, q['haunch_u_m'], b), q['haunch_u_m'], outline), q['bevel_m']))
    return out


def heat_path(s, q, b, r):
    """What the coolant trunks feed: a tee at every fin manifold and a capped service union per bay, on the feed (+z) and return (-z) trunks."""
    import thermal_geometry as tg
    out = []; v = r*(b['w']+b['gap'])+tg.FEED_TRUNK_V; taken = trunk_keepouts(s); manifolds = manifold_stations(s)
    reach = lambda size: size/2+q['trunk_part_gap_m']
    clear = lambda u, size: abs(u)+size/2 <= b['L']/2 and all(u+reach(size) <= lo or u-reach(size) >= hi for lo, hi in taken)
    gaps = [(m0+m1)/2 for m0, m1 in zip(manifolds, manifolds[1:])]
    unions = [min((u for u in gaps if clear(u, q['union_u_m'])), key=lambda u: abs(u-u0-q['union_bay_fraction']*(u1-u0)))
              for u0, u1 in zip(b['stations'], b['stations'][1:])]
    for side, sz in (('Feed', 1), ('Return', -1)):
        block = lambda u, size_u, size_v, span: pd.box((u, v, sz*sum(span)/2), (X, Y, Z), (size_u, size_v, span[1]-span[0]))
        for i, u in enumerate(manifolds):
            if clear(u, q['tee_u_m']):
                out.append(part('HeatPath', f'RAD_R{r}_{side}_Tee{i:03}', 'xf_fastener', 'tee joining the coolant trunk to a fin manifold',
                                block(u, q['tee_u_m'], q['tee_v_m'], q['tee_z_m'])))
        for i, u in enumerate(unions):
            stem, cap = q['union_z_m'][1], q['port_top_z_m']
            out.append(part('Unions', f'RAD_R{r}_{side}_Union{i}', 'xf_frame', 'service union of one blade bay\'s trunk run',
                            block(u, q['union_u_m'], q['union_v_m'], q['union_z_m']), q['bevel_m']))
            out.append(part('HeatPath', f'RAD_R{r}_{side}_Port{i}', 'xf_machinery', 'service port neck',
                            pd.rod((u, v, sz*stem), (u, v, sz*cap), q['port_radius_m'], 8)))
            out.append(part('HeatPath', f'RAD_R{r}_{side}_Cap{i}', 'xf_service', 'service port cap',
                            pd.rod((u, v, sz*cap), (u, v, sz*(cap+q['cap_height_m'])), q['cap_radius_m'], 10)))
    return out


def travel_bands(s, q, b):
    """Marking bands on the root chords over the two stops of every axial slide: the blade is fixed, and this is all the travel it has."""
    import thermal_geometry as tg
    reach = s['prototype']['radiator_mount_slot_length_m']/2; out = []
    rim = tg.CHORD_R+q['travel_band_proud_m']; tilt = math.asin(tg.CHORD_R/rim)
    for m in tg.mounts(s, tg.blade_of(s)):
        if m['role'] != 'AXIAL_SLIDE':
            continue
        for side, sz in (('T', 1), ('B', -1)):
            arc = [(rim*math.sin(a), sz*(b['half']+rim*math.cos(a))) for a in (tilt*i/6 for i in range(7))]
            outline = [(0.0, sz*b['half']), *arc, (arc[-1][0], sz*b['half'])]
            for end in (-1, 1):
                band = prism_across_u(m['u']+end*(reach+q['travel_band_u_m']/2), q['travel_band_u_m'], outline)
                out.append(part('Travel', f"RAD_{m['station']}{m['key']}_{side}_{'F' if end > 0 else 'A'}", 'xf_mark',
                                'travel band over the stop of an axial slide mount', band))
    return out


def cut_guard(s, q):
    """Edge guard along the aft-outer cut, just outside the cells it protects."""
    import thermal_geometry as tg
    cut = tg.chamfer(s)
    if cut is None:
        return []
    length = math.hypot(cut['a'], cut['w']); along = (cut['a']/length, cut['w']/length, 0.0); out_of_blade = (-along[1], along[0], 0.0)
    off = q['guard_gap_m']+q['guard_width_m']/2; inset = q['guard_inset_m']
    centre = tuple((cut['u_aft']+cut['a']/2 if i == 0 else cut['w']/2)+out_of_blade[i]*off for i in range(2))+(0.0,)
    return [part('EdgeGuard', 'RAD_Cut_Edge', 'xf_structure', 'edge guard strip along the aft-outer cut',
                 pd.box(centre, (along, out_of_blade, Z), (length-2*inset, q['guard_width_m'], q['guard_z_m'])), q['bevel_m'])]


@pd.builder(ASM)
def frame_elements(s):
    q = pd.params(s, PACK); b = blade(s); fittings = travel_bands(s, q, b)
    for r in range(b['n']):
        fittings += frame_clamps(q, b, r)+frame_webs(s, q, b, r)+frame_haunches(q, b, r)+heat_path(s, q, b, r)
    return [e for e in fittings if inside_cut(s, e['vs'], q['cut_margin_m'])]+cut_guard(s, q)


def covers_only_drawn_members(s, vs):
    """True for a footprint inside the plan shadow of a root trunk or a root chord, which already cover those cells, or outside the aft-outer cut."""
    import thermal_geometry as tg
    b = blade(s); cut = tg.chamfer(s)
    if cut is not None and all(tg.chamfer_keep(cut, p[0], p[1]) <= 0 for p in vs):
        return True
    root = [p[1] % (b['w']+b['gap']) for p in vs]
    return all(abs(v-tg.FEED_TRUNK_V) <= tg.TRUNK_RADIUS_M+1e-9 for v in root) or max(root) <= tg.CHORD_R


def frame_check(s, els):
    """Every element's (u, v) footprint is clear of every emitting cell and its z stays within the truss depth (plus the clamp band)."""
    import thermal_geometry as tg
    b = blade(s); d = tg.blade_of(s); nx = s['prototype']['radiator_longitudinal_cells']
    cells = [tg.cell_span(s, d, j) for j in range(nx)]; fails = []
    for q in els:
        us = [p[0] for p in q['vs']]; vs_ = [p[1] for p in q['vs']]; zs = [p[2] for p in q['vs']]
        for r in range(b['n']):
            v0 = r*(b['w']+b['gap']); v1 = v0+b['w']
            if min(vs_) < v1-1e-9 and max(vs_) > v0+1e-9:
                hit = [j for j, (u0, u1) in enumerate(cells) if min(us) < u1-1e-9 and max(us) > u0+1e-9]
                if hit and not covers_only_drawn_members(s, q['vs']):
                    fails.append(f"{q['name']}: over emitting cell column(s) {hit[:3]} of ribbon {r}"); break
        if max(abs(z) for z in zs) > b['half']+pd.params(s, PACK)['clamp_z_m']/2+1e-9:
            fails.append(f"{q['name']}: outside the truss depth")
    return fails


pd.CHECKS[ASM] = frame_check
