"""Draws the outer frame (src/wayfarer/outer_frame.py): one mesh per beam and part, plus section joints, leg adjusters and blade shoes."""
import math

import architecture_parts
import outer_frame
from common import cylinder_mesh, material, mesh

LOOK = {
    'film': ('Outer_Beam_Film', (.80, .80, .82)),
    'beam': ('Outer_Beam', (.10, .10, .11)), 'engine': ('Engine_Frame', (.16, .16, .17)), 'shield': ('Heat_Shield_Rib', (.72, .72, .74)),
    'deck': ('Outer_Beam', (.10, .10, .11)), 'knee': ('Outer_Beam', (.10, .10, .11))}
ROLE = {
    'film': 'inner side of an outer beam: silver film toward the glowing blade keeps the carbon near 770 K instead of 1,160 K',
    'beam': 'outer beam: four corner tubes and their bracing along the outer edge of one radiator, from the engine frame to the Bow Shield',
    'engine': 'engine frame: a braced collar round each engine, tied to its neighbours, to the main beam and to the three outer beams',
    'shield': 'heat shield ribs: hold the three foil layers and tie the outer beams to the main beam in the shield plane',
    'deck': 'webs that join the outer beam to the tank deck and the tank farm, so the push reaches the tanks',
    'knee': 'struts from the knee of an outer beam back to the hull, beside the cut edge of the blade'}
SIDES = {'chord': 12, 'lace': 6, 'frame': 10, 'strut': 10}


def _merged(parts):
    vs, fs = [], []
    for v, f in parts:
        n = len(vs); vs += v; fs += [tuple(i+n for i in q) for q in f]
    return vs, fs


def _stamp(obj, s, role, mats):
    c = outer_frame.config(s)
    obj['role'] = role; obj['track'] = 'F'; obj['material_code'] = ', '.join(sorted(mats)); obj['engineering_status'] = c['status']
    obj['source_ref'] = 'prototype'; obj['mass_owner'] = c['mass_owner']
    return obj


def _joint(q):
    half, r = (1.6, q['r']*1.75) if q['leg'] else (0.35, q['r']*1.45)
    a, b = (tuple(p+sign*half*u for p, u in zip(q['point'], q['along'])) for sign in (-1, 1)); return cylinder_mesh(a, b, r, 14)


def _shoe(q, half_x=0.6, cheek=0.18, thick=0.10):
    a = math.radians(q['az_deg']); radial, side = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)); parts = []
    for t0, t1 in ((-cheek-thick, -cheek), (cheek, cheek+thick)):
        vs = [(q['x']+dx, r*radial[0]+t*side[0], r*radial[1]+t*side[1]) for dx in (-half_x, half_x) for r in (q['r0']-0.35, q['r1']) for t in (t0, t1)]
        parts.append((vs, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]))
    return _merged(parts)


def _end_cover(q, thick=0.06):
    base = (q['x']-thick/2, *q['centre']); face = (q['x']+thick/2, *q['centre'])
    return _merged([cylinder_mesh(base, face, q['r'], 48)]+[cylinder_mesh(corner, (q['x'], *corner[1:]), 0.06, 8) for corner in q['corners']])


def draw(c, s):
    if not outer_frame.enabled(s):
        return
    groups = {}
    for m in outer_frame.members(s):
        part = 'film' if m['part'] == 'beam' and outer_frame.faces_blade(s, m) else m['part']
        key = (part, None if part in ('engine', 'shield') else round(outer_frame.plane_of(m)))
        groups.setdefault(key, []).append(m)
    for (part, az), members in sorted(groups.items(), key=str):
        name, colour = LOOK[part]; label = {'beam': 'Outer_Beam', 'film': 'Outer_Beam_Inner_Side', 'engine': 'Engine_Frame', 'shield': 'Heat_Shield_Ribs', 'deck': 'Outer_Beam_Deck_Web', 'knee': 'Outer_Beam_Knee'}[part]
        shape = _merged([cylinder_mesh(m['p0'], m['p1'], m['r'], SIDES[m['family']]) for m in members])
        obj = mesh(c, label+(f'_{az:03d}' if az is not None else ''), *shape, material(name, colour), kind='heat_shield_rib' if part == 'shield' else 'outer_frame')
        _stamp(obj, s, ROLE[part], {m['mat'] for m in members}); obj['members'] = len(members)
    joints = outer_frame.chord_joints(s)
    for leg, label, role in ((False, 'Outer_Beam_Section_Joints', 'smart section ends: a lock and a load sensor on every corner tube; the beam holds full thrust with them passive'),
                             (True, 'Outer_Beam_Adjusters', 'leg adjusters: run out once, then locked, so the beams take a larger share of the push without power')):
        obj = mesh(c, label, *_merged([_joint(q) for q in joints if q['leg'] == leg]), material('Outer_Beam_Joint', (.70, .62, .42)), kind='outer_frame')
        _stamp(obj, s, role, {'CNTC'})
    shoes = mesh(c, 'Outer_Beam_Blade_Shoes', *_merged([_shoe(q) for q in outer_frame.blade_shoes(s)]), material('Outer_Beam_Joint', (.70, .62, .42)), kind='outer_frame')
    _stamp(shoes, s, 'sliding holders at the outer edge of each blade: the blade grows along the beam and takes none of its force', {'CNTC'})
    for q in outer_frame.end_covers(s):
        cover = mesh(c, f"Outer_Beam_End_Cover_{q['az_deg']:03.0f}", *_end_cover(q), material('Outer_Beam', (.10, .10, .11)), kind='outer_frame')
        _stamp(cover, s, 'thin carbon sheet on the front end of an outer beam: closes the opening in the rim back cover and breaks a dust grain like the sheet round it', {'CC'})
    architecture_parts.sleeves(c, s, [(m['p0'], m['p1'], m['r']) for m in outer_frame.members(s) if m['part'] in ('knee', 'shield')],
                               'Outer_Beam_Casing_Sleeves', 'outer beam struts and heat shield ribs through the casing (CL-13)')
