"""DPA-6 (issue #51): the Brow EYE closure candidate, pure ledger. Standard library only. Variant, not canon.

    python3 lab/variants/brow-eye-closure/closure.py        writes results/closure.json and prints the headline (~2 s)

The author's 2026-12-11 refinement (issue #51): the deployable EYE turrets of DPA-3 REPLACE the telescopes in the four Brow wells; they do
not supplement them. This module states what the replacement removes, what it restores and what it costs, on the released model:

1. Part inventory. gen_closure.py (Blender) runs the production forward generator twice, released and with the wells answered away, and
   diffs the result part by part (results/closure_geometry.json). Here every removed kind gets a disposition (optics moved, well hardware,
   EYE lances, service path, outer-Eye truss) and the restored kinds are named.
2. Closure. The same answer from the pure module: Eye cells and lance-panel cells back to standard bumper plates, uncut skin and layer,
   the base 12-spoke truss and its posts, the open share of the disruptor layer.
3. Mass ledger. Optics are moved once (DPA-3 counted them in the turret heads, so the duplication DPA-3 flagged while the wells stay goes
   away); closure surfaces and removed lids are banded with the DPA-3 CANDIDATE areal densities; members, windows, EYE lances and the
   service path have OPEN linear masses and are reported as lengths and sensitivities, never as invented tonnes.
4. Observation and exposure. What the wells did that the turrets must now do (DPA-3 line of sight and exposure, read, not recomputed).
5. Checks (results/closure_checks.json, analyze_closure.py): provenance, clearance of the restored parts, the DPA-3 turret sweep again.
6. Adoption footprint and the source gates that keep this a lab candidate.

Classes: MODEL (read from the released model or its generator), SOURCE, THEORY, CANDIDATE (this variant's choice), OPEN.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer'))
sys.path.insert(0, str(ROOT / 'src' / 'wayfarer' / 'detail'))

import spec as spec_mod  # noqa: E402
import forward_shield as fsh  # noqa: E402
import eye_release_evidence as ere  # noqa: E402

DPA3 = ROOT / 'lab' / 'variants' / 'eye-lance-modes' / 'results' / 'dpa3.json'
GEOM = HERE / 'results' / 'closure_geometry.json'
CHECKS = HERE / 'results' / 'closure_checks.json'
OUT = HERE / 'results' / 'closure.json'
SQRT3 = math.sqrt(3.0)

# What each removed kind was for, and why it goes (MODEL kinds of components/forward.py and components/recipes.py).
DISPOSITION = {
    'eye_facet': ('OPTICS_MOVED', 'the four released EYE telescopes (GEN_WF_EYE, LOCKED eye_architecture); they move to the DPA-3 turret heads'),
    'eye_well': ('WELL', 'protected aperture recess through skin and truss; no telescope behind it'),
    'eye_window': ('WELL', 'sacrificial window cartridge ahead of the facet'),
    'eye_baffle': ('WELL', 'stray-light baffles on the well wall'),
    'eye_cartridge_ring': ('WELL', 'window cartridge retaining ring'),
    'eye_shutter': ('WELL', 'armoured eyelid leaves at the well mouth (FD-E03)'),
    'eye_shutter_frame': ('WELL', 'eyelid frame'),
    'eye_shutter_rail': ('WELL', 'eyelid guide rails'),
    'eye_shutter_drive': ('WELL', 'eyelid drives'),
    'eye_lid': ('WELL', 'port-lid leaves aft of the disruptor layer'),
    'eye_lid_frame': ('WELL', 'port-lid frame'),
    'eye_port_coaming': ('WELL', 'reinforcing coaming round the layer port'),
    'eye_shell': ('WELL', 'hexagonal EYE shell plate round the port; its cell becomes a standard bumper plate'),
    'eye_lance': ('EYE_LANCE', 'six charged-matter lances round each port (field OPEN, OD-018); nothing left to guard'),
    'eye_lance_tip': ('EYE_LANCE', 'lance tip cartridges'),
    'eye_lance_frame': ('EYE_LANCE', 'lance hinge frames'),
    'eye_lance_housing': ('EYE_LANCE', 'lance base housings'),
    'eye_lance_panel': ('EYE_LANCE', 'the 24 lance-panel cells; they become standard bumper plates'),
    'eye_service': ('SERVICE_PATH', 'H02 window-cartridge service path (carrier guide, hand-off station, sled, hull station)'),
    'eye_raceway': ('SERVICE_PATH', 'H02 captured raceway rails'),
    'eye_facet_frame': ('OUTER_EYE_TRUSS', 'per-facet frames of the outer-Eye alternate truss'),
    'shield_truss': ('OUTER_EYE_TRUSS', 'collars, split spokes, branches and ring arcs of the outer-Eye alternate truss'),
    'disruptor_post': ('OUTER_EYE_TRUSS', 'posts moved to the collar nodes; the base posts return'),
}
RESTORED = {
    'shield_truss': 'the base 12-spoke two-chord truss members the alternate truss had replaced (forward_shield.truss base)',
    'truss_node': 'gusset plates at the restored truss nodes (forward_shield.rear_construction)',
    'Shield_Skin': 'conical skin without the four well holes',
    'Disruptor_Layer_01': 'disruptor layer without the four hexagonal EYE ports',
    'Bumper_Plates': 'standard bumper plates in the four Eye cells and the 24 lance-panel cells',
    'Bumper_Sockets': 'grapple sockets on the added plates',
}


def closed(on):
    """Answer the pure module as if the Brow carried no EYE wells (CANDIDATE) or as released (BASELINE)."""
    if not hasattr(closed, 'orig'):
        closed.orig = (fsh.wells, fsh.alternate, fsh.eye_layout_active)
    w, alt, act = closed.orig
    fsh.wells = (lambda s: []) if on else w
    fsh.alternate = (lambda s: None) if on else alt
    fsh.eye_layout_active = (lambda s: False) if on else act


def brow_state(s):
    layer = fsh.disruptor_layers(s)[0]
    t = fsh.truss(s)
    plates = fsh.bumper_plates(s)
    return dict(wells=len(fsh.wells(s)), eye_ports=len(fsh.eye_ports(s, layer)), eye_lances=len(fsh.eye_lances(s)),
                bumper_cells=len(plates), lance_panel_cells=len(fsh.eye_lance_cells(s)), service_parts=len(ere.service_hardware(s)),
                truss_removed=len(t['removed']), truss_alternate=len(t['alternate']), posts=len(fsh.disruptor_posts(s)),
                open_fraction=round(fsh.disruptor_open_fraction(s, layer), 5))


def detail_elements(s):
    """The m8_forward detail pack's aft-face cladding: it leaves a gap round each outer-Eye collar (read only)."""
    import pack_m8_forward as pk
    els = pk.brow_aft_elements(s)
    return len(els), pk.brow_aft_check(s, els)


def band(area, lo_hi):
    return [round(area * lo_hi[0] / 1000.0, 2), round(area * lo_hi[1] / 1000.0, 2)]


def inputs_hash(parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def main():
    s = spec_mod.load(ROOT)[0]
    d3 = json.loads(DPA3.read_text())
    geo = json.loads(GEOM.read_text()) if GEOM.exists() else None
    chk = json.loads(CHECKS.read_text()) if CHECKS.exists() else None
    A3 = {k: v['value'] for k, v in d3['assumptions'].items()}

    # ---------- 1-2. released and closed Brow (MODEL: the pure module's own answers) -------------------------------------------------
    closed(False); before = brow_state(s); det_before = detail_elements(s)
    w0 = fsh.wells(s)[0]; layer = fsh.disruptor_layers(s)[0]; shell = fsh.eye_shell(s)
    well_r = w0['radius']; port_apothem = fsh.eye_port_radius(s, layer)
    wells = [dict(index=w['index'], label=w['label'], y=round(w['y'], 3), z=round(w['z'], 3), r=round(math.hypot(w['y'], w['z']), 3),
                  azimuth_deg=round(math.degrees(math.atan2(w['z'], w['y'])) % 360, 2), x_facet=round(w['x0'], 3), x_mouth=round(w['x1'], 3),
                  radius=w['radius']) for w in fsh.wells(s)]
    closed(True); after = brow_state(s); det_after = detail_elements(s); closed(False)
    n = before['wells']
    areas = dict(
        skin_holes_m2=round(n * math.pi * well_r ** 2, 2),
        layer_ports_m2=round(n * 2 * SQRT3 * port_apothem ** 2, 2),
        plate_ports_m2=round(n * 2 * SQRT3 * port_apothem ** 2, 2),
        note='projected areas the closure covers again (MODEL): the well holes in the skin, the hexagonal ports in the disruptor layer and '
             'the port inside each Eye cell, now a full standard plate')
    areas['total_m2'] = round(areas['skin_holes_m2'] + areas['layer_ports_m2'] + areas['plate_ports_m2'], 2)

    # ---------- 3. mass ledger --------------------------------------------------------------------------------------------------------
    cowl = A3['cowl_areal_kg_m2']; lid = A3['lid_areal_kg_m2']; head = A3['head_mass_t']
    rem = geo['removed'] if geo else {}
    add = geo['added'] if geo else {}
    face = lambda k: rem.get(k, {}).get('area_m2', 0.0) / 2.0          # a leaf box: two large faces dominate its surface
    member_len_removed = sum(rem.get(k, {}).get('length_m', 0.0) for k in ('shield_truss', 'eye_facet_frame', 'disruptor_post'))
    member_len_added = sum(add.get(k, {}).get('length_m', 0.0) for k in ('shield_truss',))
    service_len = sum(rem.get(k, {}).get('length_m', 0.0) for k in ('eye_service', 'eye_raceway'))
    closure_t = band(areas['total_m2'], cowl)
    lids_t = band(face('eye_lid') + face('eye_shutter'), lid)
    turret_total = d3['mass_loads']['total_t']
    dup = [round(4 * head[0], 1), round(4 * head[1], 1)]
    net_lo = round(turret_total[0] + closure_t[0] - lids_t[1], 2)
    net_hi = round(turret_total[1] + closure_t[1] - lids_t[0], 2)
    ledger = dict(
        optics=dict(cls='CANDIDATE', heads=4, head_t=head, moved_not_added=True,
                    duplication_avoided_t=dup,
                    note='the four EYE telescopes are counted once, in the DPA-3 turret heads; with the wells kept beside the turrets (the DPA-3 '
                         'review state) they would be carried twice. Telescope mass stays OPEN in canon.'),
        dpa3_added_t=dict(cls='CANDIDATE', value=turret_total, note='four turrets (pylon, arm, drives, cowl, lid) and the stern Lance (DPA-3)'),
        closure_surfaces_t=dict(cls='CANDIDATE', area_m2=areas['total_m2'], areal_kg_m2=cowl, value=closure_t,
                                note='skin, layer and plate closure banded with the DPA-3 cowl class (sacrificial bumper plus backing); OD-014 OPEN'),
        removed_lids_t=dict(cls='CANDIDATE', area_m2=round(face('eye_lid') + face('eye_shutter'), 2), areal_kg_m2=lid, value=lids_t,
                            note='eyelid and port-lid leaves banded with the DPA-3 armoured-lid class'),
        members=dict(cls='MODEL', removed_m=round(member_len_removed, 1), restored_m=round(member_len_added, 1),
                     net_m=round(member_len_added - member_len_removed, 1), linear_mass='OPEN',
                     sensitivity_t_per_10_kg_m=round(abs(member_len_added - member_len_removed) * 10 / 1000.0, 2),
                     note='outer-Eye truss, facet frames and collar posts out; base spokes, rings and posts back. Member sizing OPEN (14!G26)'),
        service_path=dict(cls='MODEL', removed_m=round(service_len, 1), linear_mass='OPEN',
                          note='H02 carrier guides, sled rails and stations; eye_release_evidence keeps every linear mass OPEN'),
        open_items=['EYE lances (24 masts, coils, tips; OD-018)', 'windows, baffles, cartridge rings, drives and rails (OD-020)', 'telescope mass'],
        net_vs_production_t=dict(cls='CANDIDATE', value=[net_lo, net_hi],
                                 note='DPA-3 added + closure - removed lids; every OPEN item above is a removal and would lower it further'),
        net_vs_dpa3_review_state_t=dict(cls='CANDIDATE', value=[round(closure_t[0] - lids_t[1] - dup[1], 2), round(closure_t[1] - lids_t[0] - dup[0], 2)],
                                        note='against DPA-3 as reviewed (turrets added, wells and optics kept, optics duplicated): the turret terms cancel, '
                                              'leaving closure - removed lids - the second set of optics'))

    # ---------- 4. observation and exposure (DPA-3, read) ------------------------------------------------------------------------------
    los = d3['geometry']['los_summary']
    obs = dict(
        wells_released=dict(visible=0.111, blind_aft_deg=68, note='DPA-3 section 3: the wells see 11 % of the sky and cannot see aft'),
        turrets_deployed={k: los['TURRET_DEPLOYED'][k]['union'] for k in ('OFF', 'NARROW', 'WIDE', 'WIDE_PAIR')},
        turrets_stowed=los['TURRET_STOWED']['OFF']['union'],
        gaps=[
            'Stowed turrets are blind 70 deg forward. With the wells gone, bow-first observation and Crown/AVA cueing need at least one turret '
            'DEPLOYED and latched before a burn (DPA-3 interlock: latched at 0 or 180 deg before any burn; the gimbal may slew under thrust).',
            'No turret sees along the velocity while the engines burn in braking (inside the plume exclusion cone); unchanged from DPA-3.',
            'During the flip the turrets are stowed until its end; the wells used to watch the turning velocity while the bow still led. '
            'With them gone the flip has no forward watch: an observation gap of the assumed 300 s flip (DPA-4 timing assumption).',
            'Power loss stows every turret (spring) and closes the lids: the ship is blind until power returns. The wells kept a passive view '
            'through open eyelids; the closure removes that passive fallback.'])
    exposure = dict(
        window_area_m2=dict(wells=round(4 * math.pi * (s['eye']['aperture']['value'] / 2) ** 2, 3), turrets=d3['exposure']['deployed_per_hour'][0]['area_m2']),
        note='THEORY: a well aperture and a turret window present the same 2.5 m clear aperture to bow-first dust, so the window hit rate is '
             'unchanged when a deployed turret looks forward. What changes: the deployed head ring and arm add 28.5 m2 of exposed body (DPA-3: '
             '2.0 grains per hour above failure at 5 mm, 0.038 at 20 mm, NOMINAL 5 AU), and the Brow ram face loses four open ports. No '
             'protection credit anywhere (FD-DPA-P and OD-018 OPEN).',
        ram_face_open_fraction=dict(before=before['open_fraction'], after=after['open_fraction'],
                                    note='DIAGNOSTIC share of the projected shield disc left open (EYE ports, Crown ports, Lance hole); after: Crown and Lance only'))

    # ---------- 5. checks --------------------------------------------------------------------------------------------------------------
    checks = None
    if chk:
        sw = chk['turret_sweep']; sw3 = chk['dpa3_turret_sweep']
        checks = dict(provenance=chk['provenance'],
                      worst_candidate_part=chk['candidate_vs_ship']['worst'],
                      turret_sweep_min_gap_m=min(t['worst']['min_gap_m'] for t in sw),
                      turret_sweep_nearest=sw[0]['worst']['nearest'],
                      dpa3_turret_sweep_min_gap_m=min(t['worst']['min_gap_m'] for t in sw3),
                      dpa3_turret_sweep_nearest=sw3[0]['worst']['nearest'],
                      pylon_min_gap_m=min(t['pylon_min_gap_m'] for t in sw))

    # ---------- 6. adoption footprint and gates ----------------------------------------------------------------------------------------
    footprint = [
        ('data/wayfarer_3d.toml', 'forward_defense.eye_wells / eye_layout / eye_shell / eye_lances, forward_shield.eye_hardware: retire or move to the turret (protected path)'),
        ('data/source_map.toml', 'EYE rows that place the facets in the Brow (protected path)'),
        ('src/wayfarer/components/recipes.py', 'EYE facets and IF_EYE_FACET interfaces placed on the turret heads instead of the well floors'),
        ('src/wayfarer/components/forward.py, forward_shield.py', 'wells, eyelids, lids, baffles, EYE lances, H02 service path, outer-Eye truss'),
        ('src/wayfarer/eye_release_evidence.py, eye_truss_study.py, eye_placement.py', 'FWD-V2 well studies become history (lab) or turret evidence'),
        ('src/wayfarer/validation/inspect.py, forward_inspect.py', 'owner facet-map and well checks (EYE_Facet_0j per quadrant) rewritten for turrets'),
        ('src/wayfarer/owner_targets.py, tests/test_owner_targets.py, test_eye_truss_study.py, test_fractal_shield.py, test_eye_release_evidence.py', 'owner-number tests of the wells'),
        ('src/wayfarer/detail/pack_m8_forward.py', f'aft cladding gap round each collar closes ({det_before[0]} -> {det_after[0]} elements, check clean: {not det_after[1]})'),
        ('src/wayfarer/sim_rig.py, representation.py, forward_explorer.py, hero_cameras.py, preview.py, drone_fleet.py', 'eyelid states, EYE_F1_JAMMED display pose, EYE_WELL camera, drone service of the wells'),
        ('new: a turret generator', 'DPA-3 turrets (and stern Lance) promoted from lab/variants/eye-lance-modes into components/'),
        ('references/baseline_*', 'new geometry baseline after the full pipeline (protected path)')]
    gates = [
        dict(id='G1', kind='SOURCE', item='EYE facet placement', state='EYE_Facet_0j carry canon_status LOCKED (eye_architecture) and sit in the Brow wells '
             '(facet map 14_HULL_SERVICE!A11; Drive FD-B07 keeps r4 / B_array 8 m WORKING). Moving the telescopes is a canon change in the owner workbooks.'),
        dict(id='G2', kind='SOURCE', item='Protected aperture wells', state='the wells are PHYSICS_LOCKED protected recesses (Eye 40!A20, OD-020) in the forward-shield '
             'rationale; retiring them needs the owner rows, not a generator edit.'),
        dict(id='G3', kind='PHYSICAL', item='Turret optics', state='telescope mass, field of view, pointing and jitter OPEN; arm first mode 5.4 Hz against an OPEN '
             'attitude bandwidth; plume glare and radiation on the heads OPEN (DPA-1 section 8).'),
        dict(id='G4', kind='PHYSICAL', item='Observation continuity', state='flip and power-loss blind intervals (section 4 gaps); Crown/AVA cueing needs a '
             'deployed turret (H04, AG-015 rows).'),
        dict(id='G5', kind='RELEASE', item='Production geometry', state='full pipeline, new baseline, runtime export and protected-path authorization; none is '
             'authorized in #51.')]
    decisions = [
        dict(id='B1', question='Accept the closure as the target Brow: four wells, their eyelids, lids, windows, baffles, EYE lances, H02 service path and the '
             'outer-Eye truss removed; skin, layer, plates and the base 12-spoke truss restored, as generated here?', recommended='accept as the candidate direction'),
        dict(id='B2', question='Authorize the canon change that moves the four EYE telescopes from the Brow wells to the DPA-3 turret heads (G1, G2), '
             'through the owner workbooks?', recommended='yes, when the turret optics gates G3 are bounded'),
        dict(id='B3', question='Accept the observation rule that replaces the wells: at least one turret deployed and latched before every burn and for every '
             'Crown engagement, and a blind flip and power-loss interval?', recommended='accept, with a later stowed forward sensor study if needed'),
        dict(id='B4', question='Service: drop the H02 window-cartridge path with the wells and specify turret head service (EVA drone at the cradle) as a new '
             'open item?', recommended='yes'),
        dict(id='B5', question='Release: keep this a lab candidate until B1-B4 are answered, then promote it in one separate, protected-path production change '
             'with the full pipeline?', recommended='yes')]

    out = dict(variant='brow-eye-closure', issue=51, program=45,
               status='CANDIDATE (lab variant; production Brow, wells and telescopes unchanged)',
               inputs_hash=inputs_hash([ROOT / 'data/wayfarer_3d.toml', DPA3, __file__] + ([GEOM] if geo else [])),
               dpa3_inputs_hash=d3['inputs_hash'], model_base='main ba6c184 (released ship, geometry baseline references/baseline_hardening_reconcile_22)',
               wells=wells, eye_shell=dict(side_m=round(shell['side'], 3), port_apothem_m=round(port_apothem, 3)) if shell else None,
               before=before, after=after, detail_pack=dict(before=det_before[0], after=det_after[0], fails_after=det_after[1]),
               closure_areas=areas,
               inventory=dict(dispositions={k: dict(disposition=v[0], function=v[1], **({kk: rem[k][kk] for kk in ('count', 'area_m2', 'length_m', 'statuses')}
                                                                                       if k in rem else {})) for k, v in DISPOSITION.items()},
                              optics=dict(objects=['EYE_Facet_01..04', 'EYE_Aperture_01..04'], collection='GEN_WF_EYE', canon_status='LOCKED'),
                              restored=RESTORED, counts=geo['counts'] if geo else None,
                              kept=['Crown ports, port frames, port covers, shutters, carriages (eye_crown, crown_architecture)', 'central Dust Lance, its root and '
                                    'spine column', 'rim guards, bumper clamps, hub plate', 'disruptor posts at the base nodes', 'the survival lasercom, RF and star '
                                    'trackers (eye_survival_interface, aft of the Brow, unrelated)']),
               ledger=ledger, observation=obs, exposure=exposure, checks=checks, footprint=[dict(path=p, change=c) for p, c in footprint],
               gates=gates, decisions=decisions)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    print(f"closure: wells {before['wells']} -> {after['wells']}, bumper cells {before['bumper_cells']} -> {after['bumper_cells']}, open "
          f"{before['open_fraction']:.4f} -> {after['open_fraction']:.4f}, area {areas['total_m2']} m2; net vs production {ledger['net_vs_production_t']['value']} t; "
          f"vs DPA-3 review state {ledger['net_vs_dpa3_review_state_t']['value']} t")
    if checks:
        print(f"checks: turret sweep {checks['turret_sweep_min_gap_m']} m ({checks['turret_sweep_nearest']}), DPA-3 {checks['dpa3_turret_sweep_min_gap_m']} m")
    return out


if __name__ == '__main__':
    main()
