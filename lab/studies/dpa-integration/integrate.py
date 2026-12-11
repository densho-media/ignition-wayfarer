"""DPA-6 (issue #51): whole-ship integration and release review of the directional protection program (#45), pure ledger.
Standard library only. Study, not canon.

    python3 lab/studies/dpa-integration/integrate.py        writes results/dpa6.json and prints the headline (~1 s)

It reads, never recomputes, the five program results and the Brow closure candidate, and reconciles them in one place:

- the interfaces each piece publishes and who consumes them (L4 carriage, EYE turret, stern Lance, protection state, Brow closure);
- the ship budgets the candidate touches: mass and the four-burn speed, thrust and structure, thermal, observation, exposure, mission;
- the separate decisions it depends on (MAT2, FORTRESS, the verified 21.77 MN rating, OD-014/018/020/021, #57, #59) without adopting any;
- the integration options with their evidence and owner action, and the Fiction Delta rows the program proposes (drafted, not written).

Every value names its source file and class (MODEL, SOURCE, THEORY, CANDIDATE, OPEN). Nothing in src/, data/ or the registers changes.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = dict(
    dpa1=ROOT / 'lab/studies/directional-protection/results/dpa1.json',
    dpa2=ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json',
    dpa3=ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json',
    dpa4=ROOT / 'lab/studies/mission-replay/results/dpa4.json',
    closure=ROOT / 'lab/variants/brow-eye-closure/results/closure.json',
    mat2=ROOT / 'lab/studies/mat2-integration/results/mission_trade.json')
FILM = 'lab/studies/mission-replay/film/renders/dpa5_mission_film.mp4'
FILM_EDITION_1 = '31ecd9b4d418ada10cea6fcb3aa8552f7b74aeec'
OUT = HERE / 'results' / 'dpa6.json'


def load():
    return {k: json.loads(p.read_text()) for k, p in SRC.items()}


def inputs_hash():
    h = hashlib.sha256()
    for p in list(SRC.values()) + [Path(__file__)]:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def build():
    d = load()
    d1, d2, d3, d4, cl, m2 = d['dpa1'], d['dpa2'], d['dpa3'], d['dpa4'], d['closure'], d['mat2']
    dvdt = d1['mass_sensitivity']['dv_c_per_t']
    mat2_close = m2['cases']['MAT2-F']['fixed_tanks']['four_burn_v_c']
    mat2_margin_t = round(-m2['cases']['MAT2-F']['d_struct_vs_booked_t'] + m2['dry_change_to_close_0_016c_at_released_tanks_t'], 1)
    wide_dv = d1['plume']['four_burn']['delta_v_c']
    net = cl['ledger']['net_vs_production_t']['value']

    sources = {k: dict(file=str(p.relative_to(ROOT)), inputs_hash=d[k].get('inputs_hash')) for k, p in SRC.items()}
    sources['film'] = dict(file=FILM, note=f'DPA-5 edition 2 on main (ba6c184); edition 1 at {FILM_EDITION_1}, kept as history')

    interfaces = [
        dict(id='DFC_L4_CARRIAGE', producer='DPA-2 fiji-exhaust-modes', consumers=['DPA-4 replay', 'DPA-5 film', '#57 aft thrust structure'],
             state='NARROW_LATCHED / TRANSIT / WIDE_LATCHED / FAULT_HELD / SAFE; stroke 0.99 m forward toward L3; moves engines off only',
             reconciliation='WIDE thrust 0.94 x NARROW at the same flow: no load case rises. The L4 share of the thrust on the eight pins is OPEN; '
                            '#57 must keep the L4 travel and the engine removal passages when it reshapes the aft thrust structure.'),
        dict(id='EYE_TURRET_0j', producer='DPA-3 eye-lance-modes', consumers=['DPA-4', 'DPA-5', 'Brow closure (this review)', '#59 film'],
             state='STOWED / DEPLOYING / FORWARD / AFT / OFF_AXIS / FAULT_HELD / POWER_LOSS; swing engines off; latched before any burn',
             reconciliation='with the Brow closure the turrets carry the only EYE optics: observation continuity becomes an owner rule (closure B3).'),
        dict(id='STERN_LANCE', producer='DPA-3', consumers=['DPA-4', 'DPA-5', '#57 (hub aft face, cluster axis)'],
             state='STOWED / DEPLOYING / DEPLOYED / FIELD_ON / FAULT_HELD / POWER_LOSS; tip 0.01 m inside the 390 m envelope',
             reconciliation='an aft shift of the Crown in #57 moves the hub aft face and so the Lance root and tip: the envelope margin is 0.01 m.'),
        dict(id='PROTECTION_STATE', producer='DPA-3 (rows), DPA-4 (timeline)', consumers=['engineering/mission/ page', 'DPA-5 film'],
             state='attitude, velocity_body, incoming_dust_body, thrust_on_ship, l4_stroke_frac, plumes, eye, lance (+ wells in DPA-4)',
             reconciliation='DPA-4 and the film still carry a `wells` channel (legacy Brow wells). With the closure adopted that channel retires; '
                            'the replay and film stay as dated evidence of the earlier candidate until #59 re-renders on the reconciled geometry.'),
        dict(id='BROW_CLOSURE', producer='DPA-6 brow-eye-closure (this review)', consumers=['#57 (Brow side is outside its Area)', '#59 film', 'H02-H04'],
             state='wells retired; skin, layer and plates continuous; base 12-spoke truss; EYE optics on the turrets',
             reconciliation='touches no #57 region (the ring bay and the aft Crown); retires the H02 service path the TODO calls owner-accepted.')]

    budgets = dict(
        mass=dict(
            brow_closure_and_turrets_t=dict(value=net, cls='CANDIDATE', src='closure.json ledger.net_vs_production_t'),
            all_mechanisms_band_t=dict(value=d1['mass_sensitivity']['band_t'], cls='CANDIDATE', src='dpa1.json mass_sensitivity.band_t',
                                       note='DPA-1 band for L4 carriages, turrets and Lance together; L4 strut, pin and drive masses still OPEN (DPA-2)'),
            passive_stern_protection_t=dict(value='OPEN', cls='OPEN', src='DPA-1 D5, DPA-3 section 7'),
            four_burn_dv_c_per_t=dict(value=dvdt, cls='THEORY', src='dpa1.json mass_sensitivity.dv_c_per_t'),
            four_burn_change_c=dict(value=[round(net[1] * dvdt, 8), round(d1['mass_sensitivity']['band_t'][1] * dvdt, 8)], cls='THEORY',
                                    note='closure+turrets upper band, then the DPA-1 upper band for every mechanism')),
        mission=dict(
            reference_leg=dict(value=d4['headline'], cls='CANDIDATE', src='dpa4.json headline (verified 21.77 MN, assumed 300 s flip)'),
            four_burn_released_v_c=dict(value=d1['plume']['four_burn']['released_v_c'], cls='THEORY', src='dpa1.json plume.four_burn'),
            four_burn_wide_braking_v_c=dict(value=d1['plume']['four_burn']['wide_braking_v_c'], cls='THEORY', src='dpa1.json plume.four_burn'),
            wide_braking_equivalent_t=dict(value=round(wide_dv / dvdt, 0), cls='THEORY',
                                           note='the four-burn speed lost by flying both braking burns wide, expressed as dry mass at the same sensitivity'),
            mat2_four_burn_v_c=dict(value=round(mat2_close, 5), margin_t=mat2_margin_t, cls='CANDIDATE', src='mat2-integration mission_trade.json MAT2-F',
                                    note='MAT2-F (not adopted) would close 0.016 c with this margin at the released tanks'),
            finding='Wide braking on both braking burns costs about as much four-burn speed as several hundred tonnes of dry mass. Even if MAT2-F '
                    'were adopted, its 52 t margin would not carry wide braking or the upper DPA mechanism band: a four-burn 0.016 c mission with '
                    'the protective plume does not close on any released or candidate ledger. The single-leg replay (DPA-4) is unaffected.'),
        thrust_structure=dict(
            verified_rating_MN=dict(value=d4['sources']['thrust_cap_MN']['value'], cls='SOURCE', src='#22 SR-22-1, R8-1 trip'),
            candidate_thrusts_MN=dict(value=[d2['thrust']['braking']['WIDE']['thrust_start_MN'], d2['thrust']['braking']['NARROW']['thrust_start_MN']],
                                      cls='CANDIDATE', note='DPA-1/2/3 unthrottled cases; above the verified rating; reduced thrust is not proof of adequacy'),
            l4_pins='OPEN (share of thrust, rating)', mixed_pose_couple_MNm=dict(value=d2['imbalance']['couple_MNm'], cls='THEORY',
                                                                                   note='forbidden by interlock; diagonal pairs keep it central'),
            turret_arm_root_moment_kNm=dict(value=d3['mass_loads']['loads']['root_moment_kNm'], cls='THEORY', src='dpa3.json at 0.306 g'),
            lance_tension_kN=dict(value=d3['mass_loads']['loads']['lance_tension_kN'], cls='THEORY'),
            brow_truss=dict(value='alternate outer-Eye truss -> base 12-spoke truss', cls='MODEL', note='member sizing and FEA OPEN for both (14!G26)'),
            fortress='Fortress-F (lab/variants/fortress) is the route above ~22 MN; not adopted; #57 compares at 21.77 and 43.4-46.1 MN'),
        thermal=dict(
            hot_ceiling_K=dict(value=d4['sources']['hot_ceiling_K']['value'], cls='SOURCE', note='unchanged by every DPA piece'),
            l4_armour_flux_ratio_wide=dict(value=d2['thermal']['flux_ratio_wide'], cls='THEORY', src='dpa2.json thermal', note='view factor OPEN'),
            open=['plume wings and radiation onto the stern with the wider flare (DPA-2)', 'plume glare and radiation on deployed turret heads (DPA-1 s8)',
                  'Brow closure: four fewer stack penetrations; thermal path of the turret heads OPEN']),
        observation=dict(
            wells=cl['observation']['wells_released'], turrets_deployed_off=cl['observation']['turrets_deployed']['OFF'],
            turrets_stowed=cl['observation']['turrets_stowed'], gaps=cl['observation']['gaps']),
        exposure=dict(
            reference_leg_breaches=dict(engine_fronts=d4['headline']['engine_fronts'], stern_disc=d4['headline']['stern_disc'], cls='CANDIDATE',
                                        note='Science Baseline, zero protection credit, design rule 0.1'),
            ram_face_open_fraction=cl['exposure']['ram_face_open_fraction'],
            note='FD-DPA-P and OD-018 stay OPEN and credited zero everywhere; passive stern protection (D5) remains necessary'))

    dependencies = [
        dict(id='MAT2', state='approved as a future candidate, not adopted (#23 option B open)', effect='its 52 t four-burn margin is smaller than the DPA mechanism band and far smaller than wide braking'),
        dict(id='FORTRESS / Fortress-F', state='lab variant, not adopted', effect='the only modelled route to the 43.4-46.1 MN candidate thrusts'),
        dict(id='21.77 MN verified rating', state='SOURCE (#22)', effect='the reference leg flies at it; DPA-1/2/3 unthrottled numbers stay comparison only'),
        dict(id='OD-014', state='OPEN', effect='shield, layer, plate, cowl and lid materials and areal masses: every closure and cowl tonne is a band'),
        dict(id='OD-018', state='OPEN', effect='forward and stern Lance fields; zero credit'),
        dict(id='OD-020', state='OPEN', effect='window, shutter and baffle solution: moves from the wells to the turret heads'),
        dict(id='OD-021 / AG-015 / H04', state='OPEN', effect='Crown and AVA cueing now needs a deployed turret'),
        dict(id='#57', state='queued after #51', effect='aft thrust structure and ring bay; must keep L4 travel, stern Lance root and the 390 m envelope (0.01 m Lance margin)'),
        dict(id='#59', state='queued after #51 and #57', effect='second film edition on the reconciled geometry; edition 1 and 2 of DPA-5 stay as dated evidence'),
        dict(id='#25 First Ignition', state='author decisions open', effect='none: no DPA piece touches First Ignition canon')]

    options = [
        dict(id='I1', name='Keep every DPA result and the Brow closure as lab candidates (no production change)', evidence='this review',
             owner_action='none beyond reading; recommended now', blocks='nothing; #57 and #59 proceed on the candidate geometry'),
        dict(id='I2', name='Promote the Brow closure with the DPA-3 turrets as the production EYE', evidence='brow-eye-closure, eye-lance-modes',
             owner_action='answer closure B1-B4, authorize the EYE canon change in the owner workbooks (G1, G2), then a protected-path production goal',
             blocks='turret optics mass, FOV and pointing (G3); observation rule (B3)'),
        dict(id='I3', name='Promote the L4 carriage mechanism (narrow and wide poses) without any protection claim', evidence='fiji-exhaust-modes',
             owner_action='accept the mechanism mass band and pin rating as OPEN, register FD-DPA-P as PROPOSED only, protected-path goal',
             blocks='pin share of thrust, strut and drive mass; #57 aft structure'),
        dict(id='I4', name='Promote the stern Lance', evidence='eye-lance-modes', owner_action='OD-018 field, envelope rule (inside 390 m)',
             blocks='field OPEN; #57 aft shift would move its root'),
        dict(id='I5', name='Register the program Fiction Delta rows (drafted in REPORT section 7)', evidence='DPA-1 to DPA-4',
             owner_action='authorize a protected-path change to references/fiction_deltas.toml', blocks='nothing physical; status stays PROPOSED')]

    proposed_rows = [
        dict(id='REQ-DPA1', kind='REQUIREMENT', title='Protect the leading face in every flight state: bow first in acceleration and coast, engine first in braking',
             evidence='CANON', where='lab/studies/directional-protection/model.py', status='PROPOSED'),
        dict(id='SB-DPA1', kind='BASELINE', title='A fusion plume vaporises small grains but removes under 1e-5 of their momentum; the vapour still arrives',
             evidence='EXTRAPOLATION', where='lab/studies/directional-protection/results/dpa1.json:plume_screen', maturity='M2'),
        dict(id='GAP-DPA1', kind='GAP', title='Engine-first braking has no stand-off protection: thousands of breaching grains inbound against the 0.1 rule',
             evidence='ESTIMATE', where='lab/studies/directional-protection/results/dpa1.json:dust', maturity='M2'),
        dict(id='FD-DPA-P', kind='DELTA', title='Plume-coupled umbrella: in WIDE mode the reconfigured nozzle field turns the ionised residue aside',
             evidence='SPECULATIVE', where='lab/variants/fiji-exhaust-modes/results/dpa2.json', maturity='M1', status='PROPOSED',
             note='effectiveness OPEN, zero Science Baseline credit; it must remove 99 % (outbound) to 99.998 % (inbound) of breaching grains')]

    handoff_57 = dict(
        keep=['L4 carriage travel 0.99 m and the 1.09 m hoop limit (DPA-2)', 'engine removal passages along each engine axis at r 24 m',
              'stern Lance root on the hub aft face, tip 0.01 m inside the 390 m envelope', 'plume exclusion cones (10 and 30 deg display values)',
              'deployed EYE turret line of sight past the rings and radiators (DPA-3 blockers list)'],
        note='#57 owns the ring bay and the aft Crown structure; the Brow closure lies outside its Area and needs no change from it')

    headline = dict(
        closure=dict(removed=cl['inventory']['counts']['removed'], restored=cl['inventory']['counts']['added'], replaced=cl['inventory']['counts']['modified'],
                     open_fraction=[cl['before']['open_fraction'], cl['after']['open_fraction']], net_t=net,
                     vs_dpa3_review_t=cl['ledger']['net_vs_dpa3_review_state_t']['value'],
                     turret_sweep_gap_m=cl['checks']['turret_sweep_min_gap_m']),
        wide_braking_equivalent_t=budgets['mission']['wide_braking_equivalent_t']['value'],
        mat2_margin_t=mat2_margin_t,
        recommendation='I1 now; I2 after closure B1-B4 and the EYE canon change; I3-I5 each as its own protected release')
    return dict(study='dpa-integration', issue=51, program=45, status='REVIEW (decision packet; nothing promoted)', inputs_hash=inputs_hash(),
                model_base='main ba6c184', sources=sources, interfaces=interfaces, budgets=budgets, dependencies=dependencies, options=options,
                proposed_register_rows=proposed_rows, handoff_57=handoff_57, headline=headline)


def main():
    out = build()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    h = out['headline']
    print(f"DPA-6: closure {h['closure']['removed']} parts out, {h['closure']['restored']} in, {h['closure']['replaced']} replaced; net {h['closure']['net_t']} t; "
          f"wide braking ~{h['wide_braking_equivalent_t']:.0f} t-equivalent vs MAT2 margin {h['mat2_margin_t']} t; {h['recommendation']}")
    return out


if __name__ == '__main__':
    main()
