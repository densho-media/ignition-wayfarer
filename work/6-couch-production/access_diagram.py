"""Issue #6 casualty-access review sheet: the couch poses against the passage in spin and the aft floor under thrust (SVG).

    python3 work/6-couch-production/access_diagram.py <out.svg>

Reads the sector blocks, the couch screen (acceleration_couch.access) and the Q47 hatch step; draws two views and the state rules."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src/wayfarer'))
import acceleration_couch as ac, habitat_interior as hi, human_entry as he, spec  # noqa: E402

s = spec.load()[0]; sec = hi.section(s); blocks = hi.zones(s, 'HABITATION'); couches = [b for b in blocks if b['zone'] == 'burn_couch']
acc = {b['name']: ac.access(s, 'HABITATION', b, blocks) for b in couches}; px0, px1 = s['ring_circulation']['passage_x_m']
S = he.thrust_step(s); L = he.landing(s); hz = sec['half_width_deck_m']
COL = dict(burn_couch='#5b5f66', stowage='#b9b2a3', bunk='#d9cfb8', hygiene='#c9d3d9')
POSE = dict(stowed='#2e7d32', recline='#e08a00', burn='#c62828')
out = []


def text(x, y, t, size=11, anchor='start', weight='normal', fill='#222'):
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}">{t}</text>')


def rect(x, y, w, h, fill, stroke='none', op=1.0, dash=''):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" stroke="{stroke}" fill-opacity="{op}"{d}/>')


# View 1, spin: plan of the aft band at couch height, x (axial, aft left) across, z (tangential) down. 120 px per metre.
K, OX, OY = 100, 60, 90
X = lambda x: OX+(x+1.75)*K
Z = lambda z: OY+(hz-z)*K
text(OX, 40, 'Spin (coast, LOW_THRUST): plan of the aft band, floor radially out', 15, weight='bold')
text(OX, 60, 'The deployed couch narrows the CIRC-001 passage only here, so couches stay stowed until the rings are locked.', 11)
rect(X(-1.75), Z(hz), 2.0*K, 2*hz*K, '#f4f2ee', '#888')
rect(X(px0), Z(hz), (px1-px0)*K, 2*hz*K, '#e3f0fb', op=0.9); text(X((px0+px1)/2), Z(hz)-6, 'passage 0.75 m', 10, 'middle', fill='#1565c0')
for b in blocks:
    if b['min'][0] < 0.25:
        x0, x1 = b['min'][0], min(b['max'][0], 0.25); rect(X(x0), Z(b['max'][2]), (x1-x0)*K, (b['max'][2]-b['min'][2])*K, COL.get(b['zone'], '#ccc'), '#666')
for b in couches:
    z0, z1 = b['min'][2], b['max'][2]; a = acc[b['name']]['poses']; x1 = b['max'][0]; band = (z1-z0)*K/3
    for i, pose in enumerate(('stowed', 'recline', 'burn')):
        r = x1+(px1-px0)-a[pose]['passage_left_m']; rect(X(x1), Z(z1)+i*band+3, (r-x1)*K, band-6, POSE[pose], op=0.85)
        text(X(0.25)+12, Z(z1)+i*band+band/2+4, f"{pose}{' (occupant standing or flat)' if pose == 'stowed' else ''}: {a[pose]['passage_left_m']:.2f} m left, back to stowed in {a[pose]['release_to_stowed_s']:.0f} s", 10)
    text(X(-1.38), Z((z0+z1)/2)+4, b['name'].replace('Burn_', '').replace('_', ' '), 10, 'middle', fill='#fff')
text(X(-1.75), Z(-hz)+16, 'aft', 10); text(X(0.25), Z(-hz)+16, 'bow', 10, 'end')
needs = s['acceleration_couch']['passage_needs_m']
text(OX, Z(-hz)+38, f"Needs (ESTIMATE): sidestep {needs['sidestep']:.2f}, litter {needs['litter']:.2f}, walk {needs['walk']:.2f}, suited envelope "
     f"{s['human_entry']['mannequin']['suited_envelope_diameter_m']:.2f} m. Empty stowed couch: {acc['Burn_Couch_1']['stowed_empty_passage_m']:.2f} m (all pass).", 11)

# View 2, thrust: the aft floor seen from the bow, z across, y down (deck at the bottom). Same scale.
OX2, OY2 = 700, 90; K2 = 120
Zt = lambda z: OX2+(hz-z)*K2
Yt = lambda y: OY2+(y-sec['ceiling_y_m'])*K2
text(OX2, 40, 'Thrust (rings locked, aft down, to 1.5 g): the aft floor seen from the bow', 15, weight='bold')
text(OX2, 60, 'Deployed couches stand beside the 1.02 m floor strip, not over it; the exit is the Q47 step below the hatch.', 11)
rect(Zt(hz), Yt(sec['ceiling_y_m']), 2*hz*K2, -sec['ceiling_y_m']*K2, '#f4f2ee', '#888')
st = acc['Burn_Couch_1']['thrust']
rect(Zt(couches[0]['min'][2]), Yt(sec['ceiling_y_m']), st['floor_strip_m']*K2, -sec['ceiling_y_m']*K2, '#e3f0fb')
text(Zt(0), Yt(-1.45), f"floor strip {st['floor_strip_m']:.2f} x {st['floor_strip_length_m']:.1f} m", 11, 'middle', fill='#1565c0')
text(Zt(0), Yt(-1.25), 'walk, litter, suited: pass', 10, 'middle', fill='#1565c0')
for b in blocks:
    if b['min'][0] < -1.1:
        rect(Zt(b['max'][2]), Yt(b['min'][1]), (b['max'][2]-b['min'][2])*K2, (b['max'][1]-b['min'][1])*K2, COL.get(b['zone'], '#ccc'), '#666')
        text(Zt((b['min'][2]+b['max'][2])/2), Yt(b['min'][1]/2), b['name'].replace('_', ' '), 10, 'middle', fill='#fff' if b['zone'] == 'burn_couch' else '#333')
hs = acc['Burn_Couch_2']['thrust']['hatch_step']; c2 = couches[1]; tall = s['acceleration_couch']['stature_range_m'][1]
head = min(min(p[1] for _, _, q in ac.place(s, c2, 'burn') for p in q), c2['max'][1]-s['acceleration_couch']['foot_z_m']+ac.body(s, tall)['head'][1]-ac.BODY['r_head'])
rect(Zt(c2['max'][2]), Yt(head), (c2['max'][2]-c2['min'][2])*K2, (c2['min'][1]-head)*K2, POSE['burn'], op=0.7)
rect(Zt(S['stile_z'][1]), Yt(S['y']-0.03), (S['stile_z'][1]-S['stile_z'][0])*K2, 0.06*K2, '#1565c0')
rect(Zt(L['z']+L['clear_r']), Yt(sec['ceiling_y_m'])-5, 2*L['clear_r']*K2, 5, '#1565c0')
text(Zt(L['z']), Yt(sec['ceiling_y_m'])-6, 'overhead hatch (a wall aft down)', 10, 'middle', fill='#1565c0')
text(Zt(S['z']), Yt(S['y'])+22, 'Q47 step', 10, 'middle', fill='#1565c0')
out.append(f'<path d="M{Zt(0):.1f},{Yt(-1.0):.1f} L{Zt(0):.1f},{Yt(-2.45):.1f} L{Zt(S["z"])+8:.1f},{Yt(-2.45):.1f}" fill="none" stroke="#1565c0" stroke-width="2" marker-end="url(#a)"/>')
app = hs['approach_width_m']
text(OX2, Yt(0)+24, f"Approach past couch 2's head end: {app['1.55']:.2f} m (1.55 m occupant), {app['1.75']:.2f} m (1.75), {app['1.95']:.2f} m (1.95);", 11)
text(OX2, Yt(0)+40, f"suited approach passes up to a {hs['suited_approach_max_stature_m']:.2f} m occupant (seating rule). Climber clear of couch 2: "
     f"{hs['climber_gap_m']:.2f} m, suited {hs['climber_gap_suited_m']:.2f} m.", 11)
text(OX2, Yt(0)+56, 'Red: couch 2 burn pose head end with a 1.95 m occupant.', 11)

# State rules.
R = [('Spin', 'couches stowed; deploy interlocked to the ring-stop locks; crew strap in standing on a burn warning'),
     ('0 g (drive off, locked)', 'couches deploy before thrust; casualties move here: stow the couches on the way (16 s), litter by door and D02 corridor'),
     ('Spin-up', 'waits until no nonambulant casualty is in a couch; recovering crew stay reclined (0.51 m) and stow in 6 s on demand'),
     ('Thrust to 1.5 g', 'crew stand and walk the floor strip, exit by the hatch step; a casualty stays restrained in the couch (owner 2026-10-17)'),
     ('Thrust above 1.5 g', 'nobody moves; couch monitoring, bladders and trim carry a casualty; reduce to 1.5 g for a medic, to 0 g to move a casualty'),
     ('Bounded', 'loaded litter under thrust not verified (stretcher OPEN); reduction trigger and hold time HOLD; hygiene unreachable aft down')]
y0 = int(Z(-hz))+70; text(OX, y0, 'States and rules (PROTOTYPE)', 15, weight='bold')
for i, (k, v) in enumerate(R):
    text(OX, y0+24+i*20, k, 12, weight='bold'); text(OX+190, y0+24+i*20, v, 12)
W, H = 1380, y0+24+len(R)*20+20
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">'
       '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#1565c0"/></marker></defs>'
       f'<rect width="{W}" height="{H}" fill="#fff"/>'+''.join(out)+'</svg>')
Path(sys.argv[1]).write_text(svg)
print(sys.argv[1])
