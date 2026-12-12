"""DUST-2 (#63): whole-ship dust protection inventory and interface audit. Standard library only. Research record, not canon.

    python3 lab/studies/dust-protection-system/evidence/inventory/inventory.py
        writes inventory.json, elements.csv, states.csv, interfaces.csv, gaps.csv and architecture.svg beside this file (under 1 s)

What this is: a reconciliation of the protection elements that already exist, as one system. It invents no element, no efficacy and
no number. Every value comes from one of two kinds of source, both pinned:

- SOURCE   the released parameter file data/wayfarer_3d.toml: each production element reads its canon status from its own table
           (the file's sha256 at the model base is recorded; the test reports a drift);
- MODEL    a result file of the DPA program (DPA-1..4, DPA-6 and the Brow closure), read by path and pinned by the `inputs_hash`
           field each of those files carries. A changed result refuses to build.

Two records are kept apart in every table: RELEASED (the production ship on main) and CANDIDATE (the DPA lab set: L4 carriages, EYE
turrets, stern Lance, Brow closure, wide-plume proposal). Neither is adopted here. The Science Baseline credits zero active protection
efficacy: the Lance fields (OD-018), the Crown (OD-021), the Veil, the protective plume (FD-DPA-P) and the Eye/Seraph avoidance carry no
removal fraction anywhere in this record.
"""
import csv
import hashlib
import json
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MODEL_BASE = 'main 3eeb8ab'

# Result files read here, each pinned by the inputs_hash it carries (main 3eeb8ab).
SOURCES = {
    'dpa1': ('lab/studies/directional-protection/results/dpa1.json', '1fff304ea7bbaf74'),
    'dpa2': ('lab/variants/fiji-exhaust-modes/results/dpa2.json', '1d355552535d58b4'),
    'dpa3': ('lab/variants/eye-lance-modes/results/dpa3.json', 'de25c79a27ecd07e'),
    'dpa4': ('lab/studies/mission-replay/results/dpa4.json', 'd9f05f0d9d3053e4'),
    'dpa6': ('lab/studies/dpa-integration/results/dpa6.json', '93ab42dc438b92fc'),
    'closure': ('lab/variants/brow-eye-closure/results/closure.json', 'acf6d7262a930491'),
}
TOML = 'data/wayfarer_3d.toml'
TOML_SHA256 = '3ea1695dd4d09113'   # first 16 hex of sha256 at the model base; reported, not enforced (see tests)

STATES = ['STOWED', 'ACCELERATION', 'COAST', 'COAST_SURVEY', 'FLIP', 'BRAKING', 'OFF_AXIS_OBSERVATION', 'ENGINE_OUT',
          'FAULT_POWER_LOSS']          # the DPA-4 protection modes (dpa4.json enums.mode), in mission order
STATE_LEAD = {                        # which face leads into the dust (DPA-1 section 1, DPA-4 attitude enum)
    'STOWED': 'none (docking speeds)', 'ACCELERATION': 'Brow (BOW_FIRST)', 'COAST': 'Brow (BOW_FIRST)',
    'COAST_SURVEY': 'Brow (BOW_FIRST)', 'FLIP': 'whole side (BROADSIDE, 300 s, engines off)',
    'BRAKING': 'engine fronts and stern disc (ENGINE_FIRST)', 'OFF_AXIS_OBSERVATION': 'either (braking case shown)',
    'ENGINE_OUT': 'engine fronts and stern disc (ENGINE_FIRST)', 'FAULT_POWER_LOSS': 'whatever leads at the fault'}
STANDINGS = ['PRODUCTION', 'CANDIDATE', 'PROPOSED_FD', 'OPEN', 'RETIRES_IN_CANDIDATE']
CLASSES = ['SOURCE', 'MODEL', 'CANDIDATE', 'OPEN', 'SPECULATIVE']

_cache = {}


def _load(key):
    if key not in _cache:
        path, pin = SOURCES[key]
        data = json.loads((ROOT / path).read_text())
        if data.get('inputs_hash') != pin:
            raise SystemExit(f'{path}: inputs_hash {data.get("inputs_hash")} != pinned {pin}; re-read the source before rebuilding')
        _cache[key] = data
    return _cache[key]


def V(key, *path):
    """Read one value from a pinned result file. A dict step selects the first list item whose fields all match."""
    node = _load(key)
    for step in path:
        if isinstance(step, dict):
            node = next(item for item in node if all(item.get(k) == v for k, v in step.items()))
        else:
            node = node[step]
    return node


def ref(key, *path):
    """A value with its provenance, as published in the JSON."""
    return {'value': V(key, *path), 'source': f'{SOURCES[key][0]}:' + '.'.join(
        '[' + ','.join(f'{k}={v}' for k, v in s.items()) + ']' if isinstance(s, dict) else str(s) for s in path),
        'inputs_hash': SOURCES[key][1]}


def toml_status():
    raw = (ROOT / TOML).read_bytes()
    d = tomllib.loads(raw.decode())
    fd, fs = d['forward_defense'], d['forward_shield']
    statuses = {
        'order': fd['order']['canon_status'],
        'dustbreak_veil': fd['dustbreak_veil']['canon_status'],
        'dustbreak_veil.open': fd['dustbreak_veil']['open']['canon_status'],
        'crown': fd['crown']['canon_status'],
        'crown.engagement': fd['crown']['engagement']['canon_status'],
        'crown.open': fd['crown']['open']['canon_status'],
        'crown_mass': fd['crown_mass']['canon_status'],
        'disruptor_layer': fd['disruptor_layer']['canon_status'],
        'disruptor_layer.stack': fd['disruptor_layer']['stack']['canon_status'],
        'dust_lance': fd['dust_lance']['canon_status'],
        'magnetic_diversion': fd['magnetic_diversion']['canon_status'],
        'magnetic_diversion.boundary': fd['magnetic_diversion']['boundary']['canon_status'],
        'magnetic_diversion.field': fd['magnetic_diversion']['field']['canon_status'],
        'field_states': fd['field_states']['canon_status'],
        'regenerative': fd['regenerative']['canon_status'],
        'regenerative.escalation': fd['regenerative']['escalation']['canon_status'],
        'regenerative.repair': fd['regenerative']['repair']['canon_status'],
        'eye_wells': fd['eye_wells']['canon_status'],
        'fiji_assistance': fd['fiji_assistance']['canon_status'],
        'power_thermal_closure': fd['power_thermal_closure']['canon_status'],
        'forward_shield.bumper_facing': fs['bumper_facing']['status'],
        'forward_shield.eye_lances': fs['eye_lances']['status'],
    }
    field_states = {k: fd['field_states'][k] for k in ('COAST', 'LOW_THRUST', 'HIGH_POWER', 'FIRST_IGNITION', 'DOCKED', 'EVA')}
    return {'sequence': list(fd['order']['sequence']), 'statuses': statuses, 'field_states': field_states,
            'sha256_16': hashlib.sha256(raw).hexdigest()[:16]}


# ---------- the inventory -------------------------------------------------------------------------------------------------------------------------
# Each element: id, name, layer, canon order step (forward_defense.order) or None, function (one line), what it acts on (NEUTRAL grains,
# CHARGED/ionised matter, INFORMATION), standing in each record, status keys into the TOML, interfaces, ship areas, evidence, gates, and a
# role per flight state. 'states_candidate' overrides individual states in the CANDIDATE record; an absent element in a record is None.

def elements():
    E = []

    def add(**kw):
        kw.setdefault('states_candidate', {})
        E.append(kw)

    add(id='E01', name='EYE/Seraph cue and avoidance', layer='SENSE_AND_AVOID', order='EYE_SERAPH_CUE_AND_AVOIDANCE',
        function='Detect resolvable objects early and change course or attitude first; cue the Crown and the Veil.',
        acts_on='INFORMATION (resolvable objects only; unresolved grains are not seen)',
        released='PRODUCTION', candidate='PRODUCTION', status_keys=['order'],
        interfaces=['EYE_OPTICS', 'CROWN_CUE', 'PROTECTION_STATE'], areas=['Brow wells (released)', 'turret heads (candidate)', 'bridge'],
        evidence=['docs/MODEL.md EYE row', 'TODO H04 (Crown/AVA cases, AG-015)', 'dpa3.json turret line of sight'],
        gates=['H04/AG-015 detection and timing cases OPEN', 'FD-E13 timing references unresolved (TODO H04)'],
        states={'STOWED': 'standby', 'ACCELERATION': 'wells watch forward', 'COAST': 'wells watch forward',
                'COAST_SURVEY': 'wells watch forward', 'FLIP': 'wells watch the turning velocity while the bow leads',
                'BRAKING': 'blind along the velocity (wells look aft of it)', 'OFF_AXIS_OBSERVATION': 'wells: bow-first only',
                'ENGINE_OUT': 'as BRAKING', 'FAULT_POWER_LOSS': 'passive view through open eyelids only'},
        states_candidate={'ACCELERATION': 'needs >=1 turret DEPLOYED and latched before the burn (B3)',
                          'COAST': 'turrets stowed: blind 70 deg forward', 'COAST_SURVEY': 'turret FORWARD, lid open',
                          'FLIP': 'no forward watch until the turrets swing out at its end',
                          'BRAKING': 'turrets OFF_AXIS outside the plume cone; never along the velocity while burning',
                          'OFF_AXIS_OBSERVATION': 'turret OFF_AXIS (145 deg polar)', 'ENGINE_OUT': 'as BRAKING (30 deg cone)',
                          'FAULT_POWER_LOSS': 'blind: turrets spring-stow, lids close'})
    add(id='E02', name='Dustbreak Veil', layer='STANDOFF_CLOUD', order='DUSTBREAK_VEIL',
        function='Crown canisters seed a sacrificial particulate cloud far ahead so unresolved grains meet it before the Brow stack.',
        acts_on='NEUTRAL grains (fragments them; momentum still arrives as a spread cloud)',
        released='PRODUCTION', candidate='PRODUCTION', status_keys=['dustbreak_veil', 'dustbreak_veil.open'],
        interfaces=['CROWN_CUE', 'EYE_OPTICS (interference OPEN)'], areas=['ahead of the Brow, bow first only'],
        evidence=['data/wayfarer_3d.toml [forward_defense.dustbreak_veil]'],
        gates=['particle size, mass, distance, dispersion, replenishment and EYE interference OPEN (Eye 40!E34)',
               'no stern equivalent in either record'],
        states={'STOWED': 'not deployed', 'ACCELERATION': 'pre-positioned where the mission state permits (OPEN)',
                'COAST': 'pre-positioned where the mission state permits (OPEN)', 'COAST_SURVEY': 'trade: cloud in the EYE view (OPEN)',
                'FLIP': 'none (does not cover the side)', 'BRAKING': 'none (trails the ship)', 'OFF_AXIS_OBSERVATION': 'none',
                'ENGINE_OUT': 'none', 'FAULT_POWER_LOSS': 'whatever was laid stays; no reseeding'})
    add(id='E03', name='Aegis Dustbreak Crown', layer='CLOSE_IN_ACTIVE', order=None,
        function='Twelve concealed rim bays: local pulsed ablation/ionisation of tracked small threats and Veil canister launch.',
        acts_on='tracked NEUTRAL threats (ablation/ionisation); seeds E02',
        released='PRODUCTION', candidate='PRODUCTION',
        status_keys=['crown', 'crown.engagement', 'crown.open', 'crown_mass', 'power_thermal_closure'],
        interfaces=['CROWN_CUE', 'CROWN_PORTS (disruptor layer)', 'DEFENSE_POWER_HEAT (warm loop)', 'EYE_TURRET_0j (sector keep-out)'],
        areas=['Brow rim r 41-44.5 m, x 171.9-174.9 m'],
        evidence=['data/wayfarer_3d.toml [forward_defense.crown*]', 'docs/MODEL.md Aegis Dustbreak Crown row'],
        gates=['OD-021 radius, travel, effectors, envelope, mass, power OPEN', 'OD-022 defence power/heat closure OPEN',
               'outside the canon engagement chain (forward_defense.order note)'],
        states={'STOWED': 'shuttered', 'ACCELERATION': 'shuttered; engages tracked threats bow first',
                'COAST': 'shuttered; engages tracked threats bow first', 'COAST_SURVEY': 'shuttered',
                'FLIP': 'faces the side, not the velocity', 'BRAKING': 'trails the ship: no stern reach',
                'OFF_AXIS_OBSERVATION': 'shuttered', 'ENGINE_OUT': 'trails', 'FAULT_POWER_LOSS': 'sector banks only, then none'},
        states_candidate={'ACCELERATION': 'engages only with a turret deployed for cueing (B3, G4)',
                          'COAST': 'engages only with a turret deployed for cueing (B3, G4)',
                          'COAST_SURVEY': 'shuttered; turrets stowed in engaged sectors (DPA-3 interlock)'})
    add(id='E04', name='Disruptor layer (full-area stand-off)', layer='PASSIVE_STANDOFF', order='DISRUPTOR_LAYERS',
        function='Sacrificial full-diameter layer 2.0 m ahead of the Brow turns a breaching grain into a spreading cloud.',
        acts_on='NEUTRAL grains (Whipple-type spreading; vaporisation is not removal)',
        released='PRODUCTION', candidate='PRODUCTION', status_keys=['disruptor_layer', 'disruptor_layer.stack'],
        interfaces=['BUMPER_PLATES', 'EYE_PORTS (released)', 'CROWN_PORTS', 'LANCE_HOLE'], areas=['Brow, ahead of the shield face'],
        evidence=['dust-impacts NOTES: the 2 m stand-off stops grains up to 7.3 ug at cruise', 'closure.json open share'],
        gates=['OD-014 stack, thickness, count and spacing OPEN', 'grains above about 7 ug defeat it at cruise (dust-impacts)'],
        states={s: ('leads (bow first)' if s in ('ACCELERATION', 'COAST', 'COAST_SURVEY') else
                    'edge-on' if s == 'FLIP' else 'trails' if s in ('BRAKING', 'ENGINE_OUT', 'OFF_AXIS_OBSERVATION') else 'passive, always')
                for s in STATES})
    add(id='E05', name='Bumper facing plates', layer='PASSIVE_STANDOFF', order='DISRUPTOR_LAYERS',
        function='Replaceable hexagonal plates on the disruptor layer, crawler- or EVA-serviceable; the first-contact surface.',
        acts_on='NEUTRAL grains', released='PRODUCTION', candidate='PRODUCTION',
        status_keys=['forward_shield.bumper_facing'],
        interfaces=['BUMPER_PLATES', 'BROW_SERVICE (crawler, drones)'], areas=['Brow ram face'],
        evidence=['docs/MODEL.md "Bumper facing and EYE well hardware"', 'closure.json plates 242 -> 246'],
        gates=['material, thickness, areal mass, erosion life OPEN; no impact rating'],
        states={s: ('first contact (bow first)' if s in ('ACCELERATION', 'COAST', 'COAST_SURVEY') else 'passive') for s in STATES},
        states_candidate={})
    add(id='E06', name='Regenerative Brow (conical shield, truss, laminate)', layer='PASSIVE_STRUCTURE',
        order='RECESSED_EYE_AND_REGENERATIVE_SHIELD',
        function='90 m segmented laminate behind the layer; heals survivable damage, carries the shadow; repair escalates to panels.',
        acts_on='NEUTRAL cloud from the layer; does not erase impact energy', released='PRODUCTION', candidate='PRODUCTION',
        status_keys=['regenerative', 'regenerative.escalation', 'regenerative.repair'],
        interfaces=['SHIELD_LOAD_PATH', 'BROW_SERVICE', 'BROW_CLOSURE (candidate)'], areas=['Brow x 115.9-122.5 m, r 45 m'],
        evidence=['data/wayfarer_3d.toml [forward_defense.regenerative]', 'dpa4.json Brow exposure'],
        gates=['OD-014 stack and mass OPEN', 'OD-019 repair rate and feedstock OPEN'],
        states={s: ('leads behind the layer' if s in ('ACCELERATION', 'COAST', 'COAST_SURVEY') else
                    'aft face leads, no stand-off' if s in ('BRAKING', 'ENGINE_OUT') else 'passive') for s in STATES})
    add(id='E07', name='Forward Dust Lance (mast and tip cartridge)', layer='STANDOFF_STRUCTURE', order='DUST_LANCE',
        function='12 m axial mast ahead of the Brow; sacrificial tip; carries the diversion field coils (E08).',
        acts_on='first contact on the axis only; field via E08', released='PRODUCTION', candidate='PRODUCTION',
        status_keys=['dust_lance'], interfaces=['LANCE_HOLE', 'SHIELD_SPINE'], areas=['bow axis, x to the 390 m envelope'],
        evidence=['data/wayfarer_3d.toml [forward_defense.dust_lance]'], gates=['OD-017 material and taper OPEN'],
        states={s: ('leads' if s in ('ACCELERATION', 'COAST', 'COAST_SURVEY') else 'trails' if s in ('BRAKING', 'ENGINE_OUT') else 'passive')
                for s in STATES})
    fs = toml_status()['field_states']
    add(id='E08', name='Forward magnetic diversion field', layer='FIELD', order='MAGNETIC_DIVERSION',
        function='Pre-energised elongated axial/cusp-like zone around and behind the Lance turns charged and ionised debris.',
        acts_on='CHARGED/ionised matter only; neutral dust is not diverted (LOCKED)', released='PRODUCTION', candidate='PRODUCTION',
        status_keys=['magnetic_diversion', 'magnetic_diversion.boundary', 'magnetic_diversion.field', 'field_states', 'fiji_assistance'],
        interfaces=['DEFENSE_POWER_HEAT', 'FIELD_STATES'], areas=['around and behind the forward Lance'],
        evidence=['data/wayfarer_3d.toml [forward_defense.field_states]'],
        gates=['OD-018 strength, coils, power, ionisation OPEN; credited zero'],
        states={'STOWED': 'off (DOCKED/EVA)' if not fs['DOCKED'] else 'on', 'ACCELERATION': 'on (HIGH_POWER)',
                'COAST': 'on' if fs['COAST'] else 'off', 'COAST_SURVEY': 'on', 'FLIP': 'on (faces the side)',
                'BRAKING': 'on, trailing', 'OFF_AXIS_OBSERVATION': 'on', 'ENGINE_OUT': 'on, trailing',
                'FAULT_POWER_LOSS': 'decays (stored energy OPEN)'})
    add(id='E09', name='Recessed EYE wells (eyelids, port lids, windows)', layer='SENSOR_HOUSING',
        order='RECESSED_EYE_AND_REGENERATIVE_SHIELD',
        function='Four protected 2.0 m recesses in the Brow for the LOCKED EYE facets, with eyelids and port lids.',
        acts_on='protects the optics; four open ports in the ram face', released='PRODUCTION', candidate='RETIRES_IN_CANDIDATE',
        status_keys=['eye_wells'], interfaces=['EYE_OPTICS', 'EYE_PORTS', 'H02_SERVICE_PATH'], areas=['Brow at r 31 m (r30 layout)'],
        evidence=['closure.json wells and inventory', 'dpa3.json observation (11.1 % sky)'],
        gates=['OD-020 window/shutter/baffle OPEN', 'G1/G2: LOCKED facets in PHYSICS_LOCKED wells (owner workbooks)'],
        states={'STOWED': 'lids closed', 'ACCELERATION': 'open', 'COAST': 'open', 'COAST_SURVEY': 'open', 'FLIP': 'lids closed (DPA-1)',
                'BRAKING': 'closed (they look away from the velocity)', 'OFF_AXIS_OBSERVATION': 'open bow first only',
                'ENGINE_OUT': 'closed', 'FAULT_POWER_LOSS': 'fail closed (DPA-1); released eyelids passive view (closure G4)'},
        states_candidate={s: 'retired (closure)' for s in STATES})
    add(id='E10', name='Local EYE dust lances (24, flux counters)', layer='FIELD',
        order='MAGNETIC_DIVERSION',
        function='Six short lances fence each EYE port with a charged-matter field; their tips count impact plasma to cue the lids.',
        acts_on='CHARGED matter near the ports; INFORMATION (local flux record)', released='PRODUCTION', candidate='RETIRES_IN_CANDIDATE',
        status_keys=['forward_shield.eye_lances', 'magnetic_diversion.field'], interfaces=['EYE_PORTS', 'FIELD_STATES'],
        areas=['lance panels round each EYE cell'], evidence=['docs/MODEL.md "EYE dust lances"', 'closure.json removed parts'],
        gates=['OD-018 field OPEN', 'retiring them removes the only modelled dust-flux counter (gap GAP-AWARE)'],
        states={s: ('folded (DOCKED/EVA)' if s == 'STOWED' else 'deployed, field per field_states; counters live') for s in STATES},
        states_candidate={s: 'retired (closure)' for s in STATES})
    add(id='E11', name='Deployable EYE turrets (4)', layer='SENSOR_HOUSING', order='EYE_SERAPH_CUE_AND_AVOIDANCE',
        function='Pylon-hinged heads stowed in cowls behind the Brow rim; deploy to r 48.5 m and point forward, aft or off-axis.',
        acts_on='INFORMATION; the stowed cowls are exposed in braking', released=None, candidate='CANDIDATE',
        status_keys=[], interfaces=['EYE_TURRET_0j', 'EYE_OPTICS', 'PROTECTION_STATE', 'CROWN_CUE'],
        areas=['Brow aft face, r 38.5-48.5 m at 45/135/225/315 deg'], evidence=['dpa3.json turret, eye_states, eye_interlocks'],
        gates=['G3 optics mass, FOV, pointing, jitter OPEN', 'B2 EYE canon move', 'B3 observation rule'],
        states={s: None for s in STATES},
        states_candidate={'STOWED': 'STOWED, lid closed', 'ACCELERATION': '>=1 DEPLOYED latched before the burn (B3)',
                          'COAST': 'STOWED (default)', 'COAST_SURVEY': 'FORWARD, lid open (budgeted window)',
                          'FLIP': 'STOWED; F1/F2 swing out at its end (engines off)', 'BRAKING': 'OFF_AXIS outside the plume cone',
                          'OFF_AXIS_OBSERVATION': 'OFF_AXIS 145 deg polar', 'ENGINE_OUT': 'OFF_AXIS (30 deg cone)',
                          'FAULT_POWER_LOSS': 'spring-stow, lid spring-closed'})
    add(id='E12', name='Brow closure (wells removed, plates and truss restored)', layer='PASSIVE_STRUCTURE',
        order='RECESSED_EYE_AND_REGENERATIVE_SHIELD',
        function='Closes the four well holes and 24 lance cells with standard plates; ram-face open share 1.52 % to 0.42 %.',
        acts_on='NEUTRAL grains (removes four open ports)', released=None, candidate='CANDIDATE', status_keys=[],
        interfaces=['BROW_CLOSURE', 'BUMPER_PLATES', 'SHIELD_LOAD_PATH'], areas=['Brow hub band'],
        evidence=['closure.json', 'dpa6.json headline.closure'], gates=['B1-B5', 'G1/G2 canon', 'G5 release'],
        states={s: None for s in STATES}, states_candidate={s: 'closed surface, passive' for s in STATES})
    add(id='E13', name='Protected shadow and attitude hold', layer='GEOMETRY', order='PROTECTED_SHADOW',
        function='Rings, blades and hull sit inside the Brow shadow when the bow leads; attitude held near the velocity.',
        acts_on='NEUTRAL grains (geometric)', released='PRODUCTION', candidate='PRODUCTION', status_keys=['order'],
        interfaces=['PROTECTION_STATE', 'EYE_TURRET_0j (deployed heads stand outside the shadow)'],
        areas=['everything aft of the Brow'], evidence=['forward_defense.shadow_angle (DIAGNOSTIC 2.29 deg)', 'dpa1.json flip rows'],
        gates=['OD-015 attitude limit OPEN; 0.2 deg is a DPA assumption', 'no shadow exists engine first'],
        states={'STOWED': 'n/a', 'ACCELERATION': 'holds', 'COAST': 'holds', 'COAST_SURVEY': 'holds (deployed heads outside it)',
                'FLIP': 'lost for 300 s', 'BRAKING': 'none: the stern leads', 'OFF_AXIS_OBSERVATION': 'bow first only',
                'ENGINE_OUT': 'none', 'FAULT_POWER_LOSS': 'holds only if attitude holds'})
    add(id='E14', name='Fiji L4 carriage (narrow/wide nozzle pose)', layer='ENGINE_MECHANISM', order=None,
        function='The 39 aftmost L4 parts of each engine translate 0.99 m forward on latched carriages to widen the plume.',
        acts_on='plume shape only (no protection credit)', released='PRODUCTION', candidate='CANDIDATE', status_keys=[],
        interfaces=['DFC_L4_CARRIAGE', 'PROTECTION_STATE'], areas=['four engine ends, x -199.7 m'],
        evidence=['dpa2.json', 'dpa1.json stroke'], gates=['pin load share OPEN', 'stroke-to-angle field solve OPEN', 'I3'],
        states={s: 'fixed (released pose = NARROW)' for s in STATES},
        states_candidate={'STOWED': 'NARROW_LATCHED', 'ACCELERATION': 'NARROW_LATCHED', 'COAST': 'NARROW_LATCHED (free, no load)',
                          'COAST_SURVEY': 'NARROW_LATCHED', 'FLIP': 'moves to WIDE (190 s, engines off)', 'BRAKING': 'WIDE_LATCHED',
                          'OFF_AXIS_OBSERVATION': 'NARROW for a 12 deg cone (trade)', 'ENGINE_OUT': 'lit pair WIDE, safed pair latched',
                          'FAULT_POWER_LOSS': 'FAULT_LATCHED where it is'})
    add(id='E15', name='Protective plume (FD-DPA-P, plume-coupled umbrella)', layer='FIELD', order=None,
        function='Proposed: the wide magnetised flare ionises incoming grains and turns the charged residue aside ahead of the stern.',
        acts_on='claimed CHARGED residue; a real plume vaporises grains but removes under 1e-5 of their momentum',
        released=None, candidate='PROPOSED_FD', status_keys=[],
        interfaces=['DFC_L4_CARRIAGE', 'STERN_LANCE', 'PLUME_EXCLUSION_CONE'], areas=['ahead of the stern in braking'],
        evidence=['dpa1.json plume_screen (EXTRAPOLATION)', 'dpa1.json required_removal', 'dpa6.json proposed_register_rows'],
        gates=['effectiveness OPEN, zero credit', 'not registered (I5)', 'costs the four-burn mission (379 t-equivalent)'],
        states={s: None for s in STATES},
        states_candidate={s: ('drawn, credited zero' if s in ('BRAKING', 'ENGINE_OUT') else 'n/a') for s in STATES})
    add(id='E16', name='Stern Dust Lance and field', layer='STANDOFF_STRUCTURE', order=None,
        function='Four-stage mast on the cluster axis, 20.76 m deployed, tip 0.01 m inside the 390 m envelope; field coils.',
        acts_on='CHARGED matter (field, OPEN); tip is negligible first-contact area', released=None, candidate='CANDIDATE',
        status_keys=[], interfaces=['STERN_LANCE', 'ENGINE_REMOVAL', 'PROTECTION_STATE'], areas=['cluster hub aft face, x -179.2 to -200.0 m'],
        evidence=['dpa3.json lance, lance_states, lance_interlocks'], gates=['OD-018 field', '#57 aft Crown shift moves root and tip', 'I4'],
        states={s: None for s in STATES},
        states_candidate={'STOWED': 'STOWED (engine removal, MRU clear)', 'ACCELERATION': 'STOWED', 'COAST': 'STOWED',
                          'COAST_SURVEY': 'STOWED', 'FLIP': 'DEPLOYING (engines off)', 'BRAKING': 'DEPLOYED, FIELD_ON',
                          'OFF_AXIS_OBSERVATION': 'DEPLOYED', 'ENGINE_OUT': 'DEPLOYED, FIELD_ON',
                          'FAULT_POWER_LOSS': 'braked in place, field decays'})
    add(id='E17', name='Passive stern protection (DPA-1 D5)', layer='PASSIVE_STANDOFF', order=None,
        function='Armour or petals on the engine fronts and Brow aft face: the only element that could carry the Science Baseline in braking.',
        acts_on='NEUTRAL grains', released=None, candidate='OPEN', status_keys=[], interfaces=['DFC_L4_CARRIAGE', 'ENGINE_REMOVAL'],
        areas=['engine fronts, stern disc'], evidence=['dpa1.json decisions D5', 'dpa3.json exposure note'],
        gates=['unsized; mass OPEN', 'required in both records'],
        states={s: None for s in STATES}, states_candidate={s: 'does not exist (OPEN)' for s in STATES})
    add(id='E18', name='Emergency awareness (terminals, trackers, alarms)', layer='SENSE_AND_AVOID', order=None,
        function='Hull-mounted lasercom, RF and A29 star trackers; SP-54 hazard alarms inside. None of it senses dust or the velocity cone.',
        acts_on='INFORMATION (attitude, communication, crew alarm); no dust flux', released='PRODUCTION', candidate='PRODUCTION',
        status_keys=[], interfaces=['PROTECTION_STATE', 'CREW_ALARM'], areas=['hull X 30 m between blades; refuge; sector bulkheads'],
        evidence=['docs/MODEL.md survival envelopes (SP-53/SP-54, Eye 50!A25:A30, A29 trackers)', 'closure.json gaps'],
        gates=['no independent forward dust sensing in either record (GAP-AWARE)', 'size, power and contents OPEN'],
        states={s: 'available (no dust sensing)' for s in STATES},
        states_candidate={'FAULT_POWER_LOSS': 'only awareness left; blind to the velocity cone'})
    add(id='E19', name='Repair escalation (microrepair, patch, crawler/drone/crew)', layer='RECOVERY', order=None,
        function='Automatic microrepair, then local patch, then panel replacement by crawler, drone or crew.',
        acts_on='damage after the fact', released='PRODUCTION', candidate='PRODUCTION',
        status_keys=['regenerative.escalation', 'regenerative.repair'], interfaces=['BROW_SERVICE', 'BUMPER_PLATES'],
        areas=['Brow; turret heads need a new service item (B4)'], evidence=['data/wayfarer_3d.toml [forward_defense.regenerative.escalation]'],
        gates=['OD-019 rate and feedstock OPEN', 'B4 turret-head service replaces H02'],
        states={s: ('drones docked (HIGH_POWER)' if s in ('ACCELERATION', 'BRAKING', 'ENGINE_OUT') else 'available') for s in STATES})
    return E


def interfaces():
    return [
        dict(id='PROTECTION_STATE', producer='DPA-3 rows, DPA-4 timeline', consumers='E01 E11 E14 E15 E16 E08 E13, mission page, film',
             carries='attitude, velocity, thrust and dust-incidence vectors kept separate; one mode per DPA-4 enum',
             rule='coordinated by state, never by shared hardware; each subsystem holds its own latch and safe state',
             standing='CANDIDATE', gap='DPA-4 and the film still carry a legacy `wells` channel that retires with the closure'),
        dict(id='DFC_L4_CARRIAGE', producer='DPA-2', consumers='E14 E15 E17, #57',
             carries='l4_position, plume_mode, latch', rule='moves only at zero thrust; all four in one pose except a diagonal pair',
             standing='CANDIDATE', gap='L4 thrust share on the pins OPEN; armour flux x1.11 in WIDE (view factor OPEN)'),
        dict(id='EYE_TURRET_0j', producer='DPA-3', consumers='E01 E03 E11 E12, #59',
             carries='eye_mode, pointing, lid', rule='arm swings engines off; latched 0 or 180 before a burn; lid open only latched deployed',
             standing='CANDIDATE', gap='with the closure the turrets carry the only EYE optics (B3)'),
        dict(id='STERN_LANCE', producer='DPA-3', consumers='E15 E16, #57', carries='lance_extension, field_on, field_strength (OPEN)',
             rule='moves engines off; field only deployed and latched; never DOCKED/EVA; STOWED for engine removal',
             standing='CANDIDATE', gap='envelope margin 0.01 m; an aft Crown shift in #57 moves root and tip'),
        dict(id='BROW_CLOSURE', producer='DPA-6', consumers='E06 E09 E10 E12, #59, TODO H02-H05',
             carries='which Brow parts exist', rule='retires the wells, EYE lances, H02 path and outer-Eye truss together',
             standing='CANDIDATE', gap='retires the H02 path TODO calls owner-accepted; G1/G2 canon change'),
        dict(id='FIELD_STATES', producer='data/wayfarer_3d.toml [forward_defense.field_states]', consumers='E08 E10',
             carries='field on per configuration', rule='on in COAST, LOW_THRUST, HIGH_POWER, FIRST_IGNITION; off DOCKED/EVA',
             standing='PRODUCTION', gap='the configurations are not the DPA-4 modes: FLIP and BRAKING map by judgement only'),
        dict(id='CROWN_CUE', producer='E01 (Eye/Seraph)', consumers='E02 E03', carries='track, sector, engage',
             rule='up to four cooperating sectors; engaged hardware inside r 45 m, moving forward', standing='PRODUCTION',
             gap='cueing source moves from the wells to a deployed turret in the candidate (G4); cases OPEN (H04, AG-015)'),
        dict(id='EYE_OPTICS', producer='LOCKED EYE facets', consumers='E01 E09 E11', carries='2.5 m aperture x4, 8 m baseline',
             rule='four facets, no fifth sensor', standing='PRODUCTION', gap='candidate moves them to the turret heads (G1, B2)'),
        dict(id='DEFENSE_POWER_HEAT', producer='[forward_defense.power]', consumers='E03 E08 E16',
             carries='Crown 10-20 MW electrical, field services 0.5-2 MW OPEN; heat to the warm ~450 K loop',
             rule='never the hot blades; radiator area unchanged by defence', standing='PRODUCTION',
             gap='OD-022 closure OPEN; the stern Lance field has no power line in either record'),
        dict(id='PLUME_EXCLUSION_CONE', producer='DPA-2/DPA-3 display cones', consumers='E01 E11 E15',
             carries='12 deg NARROW, 32 deg WIDE, 30 deg WIDE_PAIR blind cones (half-angle + cant)',
             rule='the 10/30 deg half-angles are display and screening values (D6)', standing='CANDIDATE',
             gap='no observation along the velocity while braking under thrust'),
        dict(id='ENGINE_REMOVAL', producer='released cluster', consumers='E14 E16 E17, #57',
             carries='removal passage along each engine axis at r 24 m', rule='stern Lance STOWED for engine removal and MRU work',
             standing='PRODUCTION', gap='passive stern protection must keep the passages (unsized)'),
        dict(id='BROW_SERVICE', producer='crawler, drones, EVA', consumers='E05 E06 E19, H02 path (released)',
             carries='plate and panel replacement', rule='no hot-blade, live-drive or ram-face work (DOP)', standing='PRODUCTION',
             gap='turret heads need a new service item (B4)'),
    ]


def gaps():
    G = []

    def add(**kw):
        G.append(kw)

    ref_exp = ('scenarios', {'id': 'ref'}, 'summary', 'exposure')
    inb_exp = ('scenarios', {'id': 'inbound'}, 'summary', 'exposure')
    add(id='GAP-BOW', states='ACCELERATION COAST COAST_SURVEY', face='Brow', record='BOTH',
        what='Grains above about 7 ug defeat the 2 m stand-off at cruise; the existing bow-first gap of the dust-impacts study.',
        numbers={'reference_leg_brow': ref('dpa4', *ref_exp, 'brow')}, elements='E04 E05 E06', cls='MODEL',
        decision='OD-014 stack; HIGH dust as residual risk or gate (dust-impacts)')
    add(id='GAP-FLIP', states='FLIP', face='whole side (radiator faces, hull, shield edge)', record='BOTH',
        what='300 s broadside, engines off: no stand-off on the side; the 300 s is an assumption, not attitude performance.',
        numbers={'reference_leg_flip_side': ref('dpa4', *ref_exp, 'flip_side'), 'inbound_flip_side': ref('dpa4', *inb_exp, 'flip_side'),
                 'dpa1_inbound_flip_radiator_faces': ref('dpa1', 'dust', 'NOMINAL', 'legs', 'inbound', 'flip', 'radiator_faces', 'events')},
        elements='E13', cls='MODEL', decision='flip timing and attitude authority OPEN (OD-015)')
    add(id='GAP-STERN', states='BRAKING ENGINE_OUT', face='engine fronts and stern disc', record='BOTH',
        what='Engine first, nothing has a stand-off; plume and stern Lance field credited zero; passive stern protection unsized.',
        numbers={'reference_engine_fronts': ref('dpa4', *ref_exp, 'engine_fronts'), 'reference_stern_disc': ref('dpa4', *ref_exp, 'stern_disc'),
                 'inbound_engine_fronts': ref('dpa4', *inb_exp, 'engine_fronts'), 'inbound_stern_disc': ref('dpa4', *inb_exp, 'stern_disc'),
                 'dpa1_unthrottled_leg_required_removal_inbound_engine_fronts': ref('dpa1', 'dust', 'NOMINAL', 'required_removal', 'inbound:engine_fronts', 'removal_needed')},
        elements='E14 E15 E16 E17', cls='MODEL', decision='D5 passive stern protection; FD-DPA-P effectiveness; OD-018')
    add(id='GAP-COWL', states='BRAKING', face='stowed turret cowls (lead in braking)', record='CANDIDATE',
        what='The turret cowls sit in the leading stern disc when the ship brakes.',
        numbers={'inbound_5mm_breaches': ref('dpa3', 'exposure', 'stowed_braking', {'case': 'NOMINAL', 'leg': 'inbound', 'thickness_m': 0.005}, 'events')},
        elements='E11', cls='MODEL', decision='cowl thickness (CANDIDATE band); part of D5')
    add(id='GAP-WINDOW', states='COAST_SURVEY ACCELERATION', face='open EYE windows and deployed heads', record='BOTH',
        what='Any open 2.5 m window takes hits; deployed heads stand outside the Brow shadow. Observation costs exposure.',
        numbers={'windows_per_hour_5AU': ref('dpa3', 'exposure', 'deployed_per_hour', {'case': 'NOMINAL', 'r_AU': 5.0, 'item': 'four open windows'}, 'per_hour'),
                 'heads_5mm_per_hour_5AU': ref('dpa3', 'exposure', 'deployed_per_hour', {'case': 'NOMINAL', 'r_AU': 5.0, 'item': 'four head rings and arms, 5 mm'}, 'per_hour'),
                 'reference_leg_window_hits': ref('dpa4', *ref_exp, 'eye_windows')},
        elements='E01 E09 E11', cls='MODEL', decision='lid duty and survey budget OPEN (OD-020)')
    add(id='GAP-VELOCITY', states='BRAKING ENGINE_OUT', face='observation along the velocity', record='BOTH',
        what='No sensor sees along the velocity while braking under thrust: released wells look away, turrets are blocked by the plume cone.',
        numbers={'turret_blind_cone_wide_deg': ref('closure', 'observation', 'turrets_deployed', 'WIDE', 'blind_cone_aft_deg')},
        elements='E01 E09 E11 E15', cls='MODEL', decision='engines-off look windows or narrow-mode off-axis survey')
    add(id='GAP-AWARE', states='FLIP FAULT_POWER_LOSS COAST', face='independent emergency awareness', record='CANDIDATE',
        what='With the closure, stowed turrets are blind forward and power loss leaves no forward view; the 24 EYE-lance flux counters retire. '
             'No element in either record senses dust independently of the EYE.',
        numbers={'stowed_turret_blind_fwd_deg': ref('closure', 'observation', 'turrets_stowed', 'blind_cone_fwd_deg'),
                 'stowed_visible_fraction': ref('closure', 'observation', 'turrets_stowed', 'visible_fraction')},
        elements='E01 E10 E11 E18', cls='MODEL', decision='B3 observation rule; G4; whether a stowed or passive forward sensor is studied (DUST-4)')
    add(id='GAP-POWER', states='FAULT_POWER_LOSS', face='every active element', record='BOTH',
        what='Fields decay, turrets stow, carriages latch: only passive protection remains; stored field energy OPEN.',
        numbers={'power_loss_unlit_h': ref('dpa4', 'scenarios', {'id': 'power_loss'}, 'summary', 'unlit_fault_h'),
                 'power_loss_engine_fronts': ref('dpa4', 'scenarios', {'id': 'power_loss'}, 'summary', 'exposure', 'engine_fronts')},
        elements='E08 E11 E14 E16', cls='MODEL', decision='OD-018 stored energy; OD-022')
    add(id='GAP-VEIL-STERN', states='BRAKING ENGINE_OUT FLIP', face='stand-off cloud and close-in active defence', record='BOTH',
        what='Veil and Crown work bow first only; neither reaches the stern or the side.',
        numbers={}, elements='E02 E03', cls='OPEN', decision='none recorded; DUST-4 to decide whether a stern role exists')
    add(id='GAP-MISSION', states='BRAKING', face='mission budget', record='CANDIDATE',
        what='Wide braking on both burns of the unadopted four-burn compromise costs the equivalent of hundreds of tonnes.',
        numbers={'wide_braking_equivalent_t': ref('dpa6', 'headline', 'wide_braking_equivalent_t'),
                 'mat2_margin_t': ref('dpa6', 'headline', 'mat2_margin_t'),
                 'dpa_mechanism_added_t': ref('dpa3', 'mass_loads', 'total_t')},
        elements='E14 E15 E11 E16', cls='MODEL', decision='four-burn vs single-leg remains separate; MAT2 #23')
    add(id='GAP-CANON-ORDER', states='all', face='canon engagement chain', record='CANDIDATE',
        what='The BASELINE order names RECESSED_EYE_AND_REGENERATIVE_SHIELD; the closure removes the recessed EYE (G1/G2).',
        numbers={}, elements='E09 E12', cls='SOURCE', decision='B2 owner-workbook canon change')
    return G


def decisions():
    return [
        ('FD-DPA-P', 'protective plume effectiveness', 'OPEN, zero credit; proposed row not registered (I5)'),
        ('D5', 'passive stern protection', 'unsized; necessary in both records'),
        ('OD-014', 'Brow and layer stack, mass', 'OPEN'), ('OD-015', 'attitude limit', 'OPEN'),
        ('OD-017', 'Lance material and taper', 'OPEN'), ('OD-018', 'Lance fields: strength, coils, power, stored energy', 'OPEN'),
        ('OD-019', 'repair rate and feedstock', 'OPEN'), ('OD-020', 'EYE window, shutter, baffle', 'OPEN'),
        ('OD-021', 'Crown performance', 'OPEN'), ('OD-022', 'defence power and heat closure', 'OPEN'),
        ('B1-B5', 'Brow closure, EYE canon move, observation rule, turret service, release', 'owner, open'),
        ('I1-I5', 'integration options', 'I1 (keep all as lab candidates) recommended'),
        ('G1-G5', 'closure gates', 'G1/G2 SOURCE, G3/G4 PHYSICAL, G5 RELEASE'),
        ('H04 / AG-015', 'Crown and AVA cueing cases', 'OPEN'),
    ]


# ---------- outputs -------------------------------------------------------------------------------------------------------------------------------

def build():
    for k in SOURCES:
        _load(k)
    t = toml_status()
    E = elements()
    for e in E:
        e['canon_status'] = {k: t['statuses'][k] for k in e['status_keys']}
    record = {
        'record': 'DUST-2 (#63) whole-ship protection inventory, program #61',
        'status': 'RESEARCH RECORD (supporting evidence for the DUST synthesis #65; nothing adopted, no geometry change)',
        'model_base': MODEL_BASE,
        'sources': {k: {'path': p, 'inputs_hash': h} for k, (p, h) in SOURCES.items()},
        'toml': {'path': TOML, 'sha256_16': t['sha256_16'], 'order': t['sequence'], 'field_states': t['field_states']},
        'states': STATES, 'state_lead': STATE_LEAD, 'standings': STANDINGS,
        'credit_rule': 'Science Baseline: zero active protection efficacy credit for every field, plume, Crown, Veil and avoidance element.',
        'elements': E, 'interfaces': interfaces(), 'gaps': gaps(),
        'decisions': [dict(id=i, subject=s, state=st) for i, s, st in decisions()],
        'observation': {
            'wells_visible_fraction': ref('closure', 'observation', 'wells_released', 'visible'),
            'turrets_deployed_off_visible_fraction': ref('closure', 'observation', 'turrets_deployed', 'OFF', 'visible_fraction'),
            'turrets_deployed_wide_visible_fraction': ref('closure', 'observation', 'turrets_deployed', 'WIDE', 'visible_fraction'),
            'turrets_stowed_visible_fraction': ref('closure', 'observation', 'turrets_stowed', 'visible_fraction'),
        },
        'closure': {'open_fraction_before_after': ref('dpa6', 'headline', 'closure', 'open_fraction'),
                    'net_mass_t_band': ref('dpa6', 'headline', 'closure', 'net_t')},
        'reference_leg': {k: ref('dpa4', 'headline', k) for k in ('trip_days', 'max_thrust_MN', 'max_accel_g', 'propellant_t')},
    }
    return record


def _cell(e, s, rec):
    if rec == 'RELEASED':
        return e['states'].get(s) if e['released'] else None
    if e['candidate'] is None:
        return None
    return e['states_candidate'].get(s, e['states'].get(s))


def svg(rec):
    """Schematic (not to scale): bow-first chain, engine-first chain and the coordination bus, coloured by standing."""
    col = {'PRODUCTION': '#3b6e8f', 'CANDIDATE': '#b07a1f', 'PROPOSED_FD': '#2aa1a1', 'OPEN': '#b03a3a', 'RETIRES_IN_CANDIDATE': '#8a8a8a'}
    E = {e['id']: e for e in rec['elements']}
    W, H = 1180, 660
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12">',
           f'<rect width="{W}" height="{H}" fill="#fbfaf7"/>',
           '<text x="20" y="28" font-size="17" font-weight="bold">Wayfarer dust protection as one system (SCHEMATIC, not to scale)</text>',
           '<text x="20" y="47" fill="#444">Released ship and DPA lab candidate side by side. Arrows: canon engagement order (forward_defense.order); the Crown acts outside it. '
           'Zero active efficacy credit (Science Baseline).</text>']

    def box(x, y, w, h, eid, sub=''):
        e = E[eid]
        st = e['released'] or e['candidate']
        if e['released'] == 'PRODUCTION' and e['candidate'] == 'RETIRES_IN_CANDIDATE':
            st = 'RETIRES_IN_CANDIDATE'
        dash = ' stroke-dasharray="6 4"' if st in ('CANDIDATE', 'PROPOSED_FD', 'OPEN') else ''
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="white" stroke="{col[st]}" stroke-width="2.5"{dash}/>')
        out.append(f'<text x="{x + 8}" y="{y + 17}" font-weight="bold" fill="{col[st]}">{eid}</text>')
        words, line, ly = e['name'].split(), '', y + 33
        for wd in words:
            if len(line) + len(wd) > (w // 7):
                out.append(f'<text x="{x + 8}" y="{ly}">{line.strip()}</text>')
                line, ly = '', ly + 14
            line += wd + ' '
        out.append(f'<text x="{x + 8}" y="{ly}">{line.strip()}</text>')
        if sub:
            out.append(f'<text x="{x + 8}" y="{y + h - 8}" fill="#555" font-size="10.5">{sub}</text>')

    def arrow(x1, y1, x2, y2):
        out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#333" stroke-width="1.5" marker-end="url(#a)"/>')

    out.append('<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#333"/></marker></defs>')
    # bow-first chain
    out.append('<text x="20" y="85" font-size="14" font-weight="bold">Bow first: acceleration and coast (dust arrives along +X onto the Brow)</text>')
    chain = [('E01', 'sense, avoid'), ('E02', 'cloud far ahead'), ('E03', 'tracked threats'), ('E07', 'axis first contact'),
             ('E08', 'charged only'), ('E05', 'first contact'), ('E04', '2 m stand-off'), ('E06', 'heals, carries'), ('E13', 'shadow aft')]
    x = 20
    for i, (eid, sub) in enumerate(chain):
        box(x, 98, 118, 104, eid, sub)
        if i:
            arrow(x - 10, 150, x - 2, 150)
        x += 128
    out.append('<text x="20" y="222" fill="#555" font-size="11">Sensor housing: E09 wells (released, retire) / E11 turrets + E12 closure (candidate); '
               'E10 local EYE lances retire with the wells. Canon order: forward_defense.order (BASELINE).</text>')
    box(20, 232, 150, 92, 'E09', 'released')
    box(180, 232, 150, 92, 'E10', 'released')
    box(340, 232, 150, 92, 'E11', 'candidate')
    box(500, 232, 150, 92, 'E12', 'candidate')
    # engine-first chain
    out.append('<text x="20" y="352" font-size="14" font-weight="bold">Engine first: braking (dust arrives along -X onto the stern)</text>')
    chain2 = [('E15', 'proposed, zero credit'), ('E16', 'charged only, OPEN'), ('E14', 'carriage is the candidate'), ('E17', 'unsized: the gap')]
    x = 20
    for i, (eid, sub) in enumerate(chain2):
        box(x, 364, 170, 92, eid, sub)
        if i and eid != 'E14':
            arrow(x - 10, 410, x - 2, 410)
        x += 190
    out.append('<text x="790" y="393" fill="#b03a3a" font-weight="bold">Leading stern disc: no stand-off.</text>')
    out.append('<text x="790" y="411" fill="#333">Brow, Veil, Crown, forward field all trail.</text>')
    out.append('<text x="790" y="429" fill="#333">Turrets: off-axis only (plume cone).</text>')
    # bus
    out.append('<text x="20" y="490" font-size="14" font-weight="bold">Across every state</text>')
    box(20, 502, 230, 84, 'E18', 'no dust sensing')
    box(270, 502, 230, 84, 'E19', 'after the fact')
    out.append('<rect x="520" y="502" width="640" height="84" rx="6" fill="#f1efe8" stroke="#777"/>')
    out.append('<text x="532" y="523" font-weight="bold">PROTECTION_STATE (candidate): coordinated by state, never by shared hardware</text>')
    out.append('<text x="532" y="541">Interlocks: L4, turret arms and stern Lance move only with engines off; latched before any burn;</text>')
    out.append('<text x="532" y="557">no mixed L4 pose (16.6 MN m couple); fail-safe: L4 latched, turrets spring-stow, Lance braked, fields decay.</text>')
    out.append('<text x="532" y="573">FLIP (300 s, engines off) is the only reconfiguration window.</text>')
    # legend
    ly = 612
    for i, (k, lab) in enumerate([('PRODUCTION', 'production (released)'), ('CANDIDATE', 'lab candidate (DPA)'),
                                  ('PROPOSED_FD', 'proposed Fiction Delta'), ('OPEN', 'open, does not exist'),
                                  ('RETIRES_IN_CANDIDATE', 'production, retires in candidate')]):
        x = 20 + i * 230
        out.append(f'<rect x="{x}" y="{ly}" width="18" height="12" fill="white" stroke="{col[k]}" stroke-width="2.5"/>')
        out.append(f'<text x="{x + 24}" y="{ly + 11}">{lab}</text>')
    out.append(f'<text x="20" y="648" fill="#777" font-size="10.5">DUST-2 #63, model base {MODEL_BASE}; data inventory.json.</text>')
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def write(rec):
    (HERE / 'inventory.json').write_text(json.dumps(rec, indent=1, sort_keys=False) + '\n')
    with open(HERE / 'elements.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'name', 'layer', 'canon_order_step', 'function', 'acts_on', 'released', 'candidate', 'canon_status',
                    'interfaces', 'ship_areas', 'evidence', 'gates'])
        for e in rec['elements']:
            w.writerow([e['id'], e['name'], e['layer'], e['order'] or '', e['function'], e['acts_on'], e['released'] or 'absent',
                        e['candidate'] or 'absent', '; '.join(f'{k}={v}' for k, v in e['canon_status'].items()),
                        '; '.join(e['interfaces']), '; '.join(e['areas']), '; '.join(e['evidence']), '; '.join(e['gates'])])
    with open(HERE / 'states.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'record'] + STATES)
        w.writerow(['LEAD', 'both'] + [STATE_LEAD[s] for s in STATES])
        for e in rec['elements']:
            for r in ('RELEASED', 'CANDIDATE'):
                w.writerow([e['id'], r] + [_cell(e, s, r) or '-' for s in STATES])
    with open(HERE / 'interfaces.csv', 'w', newline='') as f:
        w = csv.writer(f)
        keys = ['id', 'producer', 'consumers', 'carries', 'rule', 'standing', 'gap']
        w.writerow(keys)
        for i in rec['interfaces']:
            w.writerow([i[k] for k in keys])
    with open(HERE / 'gaps.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'states', 'face', 'record', 'what', 'numbers', 'elements', 'class', 'decision'])
        for g in rec['gaps']:
            nums = '; '.join(f'{k}={v["value"]}' for k, v in g['numbers'].items())
            w.writerow([g['id'], g['states'], g['face'], g['record'], g['what'], nums, g['elements'], g['cls'], g['decision']])
    (HERE / 'architecture.svg').write_text(svg(rec))


if __name__ == '__main__':
    r = build()
    write(r)
    if r['toml']['sha256_16'] != TOML_SHA256:
        print(f'note: {TOML} sha256 {r["toml"]["sha256_16"]} differs from the pinned {TOML_SHA256}; statuses re-read', file=sys.stderr)
    print(f'{len(r["elements"])} elements, {len(r["interfaces"])} interfaces, {len(r["gaps"])} gaps -> {HERE}')
