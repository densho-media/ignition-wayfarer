"""Cinematic edition (issue #59; EC-3 #107 on the current production ship): the shot list of the second film, on the same DPA-4 reference rows as the engineering edition (shots.py).
Standard library only.

Each shot plays a stretch of the DPA-4 display clock [d0, d1] over its own film duration, so the film can hold on the departure, play the
flip as one continuous shot, or replay a mechanism; every state on screen is still a row of results/dpa4_film.json (shots.lerp_row and the
keyframes of make_scene.py). Time compression per shot = mission seconds covered / film seconds; a replay is labelled REPLAY on screen.

Cameras are keyframed per shot: (u, location, target, lens) with u in 0..1 of the shot, in the departure frame (the velocity is world +X;
the ship turns about the display pivot x = -20 m), or riding on the ship when ride=True (ship coordinates, +X bow).

  python3 lab/studies/mission-replay/film/cinema.py      # prints the cut against the mission clock and checks it
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shots as S  # noqa: E402

FPS = 24
TITLE_S, END_S = 7.0, 18.0                 # black title card and end summary, outside the rendered shots

# Landmarks (ship coordinates, metres; read from the built ship and the DPA-2/3/6 results): Bow Shield face, turret F1 hinge area, habitat
# ring bay, Crown engine ends, stern Lance root.
BROW_X, RING_X, CROWN_X = 176.0, 70.0, -178.0
PIVOT = (-20.0, 0.0, 0.0)                  # the display flip pivot of make_scene.py (ship coordinates)

SHOTS = [
    dict(id='establish', dur=9.0, d=(0.0, 2.6),
         cam=[(0.0, (700.0, 430.0, 160.0), (-10.0, 0.0, 0.0), 45), (1.0, (470.0, 300.0, 110.0), (-20.0, 0.0, 5.0), 38)],
         cap='G.U. WAYFARER 001 at rest: the Bow Shield, two counter-rotating habitat rings, the Fiji drive behind the Stern Shield.'),
    dict(id='ignition', dur=6.0, d=(2.6, 5.0),
         cam=[(0.0, (-470.0, -170.0, 60.0), (-150.0, 0.0, 0.0), 32), (1.0, (-430.0, -210.0, 85.0), (-120.0, 0.0, 0.0), 32)],
         cap='Ignition. Four engines push the ship bow first; each exhaust is a narrow white stream.'),
    dict(id='climb', dur=10.0, d=(5.0, 15.0),
         cam=[(0.0, (-300.0, -330.0, 60.0), (-120.0, 0.0, 0.0), 35), (0.5, (-40.0, -380.0, 90.0), (0.0, 0.0, 10.0), 33),
              (1.0, (240.0, -340.0, 110.0), (80.0, 0.0, 10.0), 35)],
         cap='Six weeks of thrust at 0.12 to 0.17 g. Radiators shed the waste heat of the drive.'),
    dict(id='brow', dur=6.0, d=(15.0, 19.6),
         cam=[(0.0, (420.0, 150.0, 80.0), (170.0, 0.0, 0.0), 40), (1.0, (380.0, 120.0, 55.0), (175.0, 0.0, 0.0), 45)],
         cap='Bow first, the Bow Shield meets the oncoming dust. Engines off at 0.016 c.'),
    dict(id='coast', dur=4.0, d=(19.6, 24.0),
         cam=[(0.0, (220.0, -620.0, 260.0), (-10.0, 0.0, 0.0), 38), (1.0, (150.0, -600.0, 280.0), (-20.0, 0.0, 0.0), 38)],
         cap='Coasting. Nothing pushes now; ship and dust keep their speed.'),
    dict(id='survey', dur=7.0, d=(24.0, 31.0), ride=True,
         cam=[(0.0, (198.0, 66.0, 60.0), (172.0, 31.0, 31.0), 40), (1.0, (194.0, 60.0, 64.0), (172.0, 31.0, 31.0), 40)],
         cap='Survey: one EYE turret swings out past the Bow Shield rim and opens its lid to look ahead, then returns.'),
    dict(id='preflip', dur=3.0, d=(31.0, 36.2),
         cam=[(0.0, (-20.0, -520.0, 330.0), (-20.0, 0.0, 0.0), 30), (1.0, (-20.0, -470.0, 380.0), (-20.0, 0.0, 0.0), 30)],
         cap='Halfway. To brake, the drive must face forward.'),
    dict(id='flip', dur=22.0, d=(36.2, 58.0),
         cam=[(0.0, (-20.0, -470.0, 380.0), (-20.0, 0.0, 0.0), 30), (0.5, (60.0, -420.0, 450.0), (-20.0, 0.0, 0.0), 30),
              (1.0, (120.0, -330.0, 470.0), (-20.0, 0.0, 0.0), 30)],
         cap='The flip: engines off, the ship turns end over end. Its flight direction does not change.'),
    dict(id='l4', dur=6.0, d=(36.6, 46.0), ride=True, replay=True,
         cam=[(0.0, (-158.0, -98.0, 58.0), (-198.0, -12.0, 10.0), 40), (1.0, (-154.0, -92.0, 62.0), (-198.0, -12.0, 10.0), 40)],
         cap='Replay: during the flip each engine end slides forward toward L3, from the narrow to the wide station.'),
    dict(id='turrets', dur=5.0, d=(50.5, 58.0), ride=True, replay=True,
         cam=[(0.0, (118.0, -20.0, 105.0), (170.0, 0.0, 42.0), 30), (1.0, (114.0, 20.0, 108.0), (170.0, 0.0, 42.0), 30)],
         cap='Replay: as the flip ends, two turrets swing out aft of the Bow Shield to keep watch off-axis.'),
    dict(id='brake', dur=7.0, d=(58.0, 63.0),
         cam=[(0.0, (520.0, -260.0, 120.0), (-20.0, 0.0, 0.0), 32), (1.0, (480.0, -300.0, 140.0), (-20.0, 0.0, 0.0), 32)],
         cap='Braking, engine first: the Stern Shield and Engine Armour lead. Cyan: a proposed protective spread, unverified.'),
    dict(id='brakepass', dur=9.0, d=(63.0, 74.0),
         cam=[(0.0, (420.0, 330.0, -60.0), (100.0, 0.0, 0.0), 35), (0.5, (60.0, 400.0, -40.0), (-20.0, 0.0, 0.0), 33),
              (1.0, (-300.0, 340.0, -10.0), (-80.0, 0.0, 0.0), 35)],
         cap='Dust now arrives from the engine end. Grains can still reach the engine bores: the protection is not solved.'),
    dict(id='arrival', dur=10.0, d=(74.0, 83.0),
         cam=[(0.0, (-260.0, -380.0, 120.0), (-60.0, 0.0, 0.0), 35), (1.0, (-700.0, -760.0, 330.0), (-20.0, 0.0, 0.0), 45)],
         cap='At rest. Lids shut, turrets home, Lance in, engine ends back to narrow: the safe state.'),
]


def film_s():
    return sum(s['dur'] for s in SHOTS)


def frames():
    """(film frame 1.., shot index, u in shot, display second). Frame 1 is the first frame after the title card."""
    out, f = [], 1
    for i, s in enumerate(SHOTS):
        n = int(round(s['dur'] * FPS))
        for k in range(n):
            u = k / n
            d0, d1 = s['d']; out.append((f, i, u, d0 + (d1 - d0) * u)); f += 1
    return out


def dust_track():
    """(x offset, streak 0..1) per film frame: the illustrative dust advances with film time at a speed proportional to the ship speed."""
    out, x = [], 0.0
    for f, i, u, d in frames():
        sp = S.lerp_row(d)['speed_c'] / 0.016
        x = (x + S.DUST_FLOW_M_PER_S * sp / FPS) % S.DUST_TILE_M
        out.append((-x, sp))
    return out


def mission_s(d):
    """Mission time at display second d (knots of dpa4_film.json)."""
    kn = S.FILM['knots']
    for (m0, a), (m1, b) in zip(kn, kn[1:]):
        if a <= d <= b + 1e-9:
            return m0 + (m1 - m0) * (d - a) / (b - a)
    return kn[-1][0]


def compression(s):
    return (mission_s(s['d'][1]) - mission_s(s['d'][0])) / s['dur']


def check():
    d = [s['d'] for s in SHOTS if not s.get('replay')]
    assert d[0][0] == 0.0 and abs(d[-1][1] - S.END_S) < 1e-9, 'the shots must run from rest to rest'
    for a, b in zip(d, d[1:]):
        assert abs(a[1] - b[0]) < 0.6, ('gap in the display clock', a, b)          # at most 0.5 display s cut away at a camera change
    for s in SHOTS:
        assert len(s['cap']) <= 120, s['id']
        assert all(0.0 <= k[0] <= 1.0 for k in s['cam'])
    flip = next(s for s in SHOTS if s['id'] == 'flip')
    assert flip['d'][0] <= 36.25 and flip['d'][1] >= 58.0, 'the flip is one continuous shot'


if __name__ == '__main__':
    check()
    print(f'{len(SHOTS)} shots, {film_s():.1f} film s ({len(frames())} frames at {FPS} fps) + title {TITLE_S} s + end {END_S} s')
    for s in SHOTS:
        r = S.row_at(s['d'][0] + 0.01)
        print(f"{s['id']:10s} {s['dur']:5.1f} s  display {s['d'][0]:5.1f}-{s['d'][1]:5.1f}  {r['phase']:12s} x{compression(s):>12,.0f}"
              f"{'  REPLAY' if s.get('replay') else ''}")
