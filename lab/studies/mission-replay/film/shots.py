"""DPA-5 film: the shot list and the per-frame state, read from results/dpa4_film.json (the DPA-4 reference leg). Standard library only.

make_scene.py (Blender) keys the review scene from rows(), yaw_deg() and dust_offsets(); make_film.py burns the HUD and the captions
from the same rows, SPANS and SHOTS. Nothing here adds a number: every value on screen is a row of dpa4_film.json or a sum of them.

  python3 lab/studies/mission-replay/film/shots.py        # prints the shot list against the timeline and checks it covers 0..end
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILM = json.loads((HERE.parent / 'results' / 'dpa4_film.json').read_text())
FPS = FILM['film_fps']                     # 24
ROWS = FILM['rows']
END_S = ROWS[-1]['display_s']              # 83 display seconds
FRAMES = int(round(END_S * FPS)) + 1       # frame 1 = display 0 s
TITLE_S, END_CARD_S = 5.0, 11.0            # black cards before and after the timeline (make_film.py)

# Display units for the illustrative dust: metres of flow per display second at 0.016 c, streak length at 0.016 c.
DUST_FLOW_M_PER_S, DUST_STREAK_M, DUST_TILE_M = 900.0, 90.0, 1600.0

# (first display s, last display s, camera, caption). Cameras: CAM_DPA5_* are added by make_scene.py (W = world frame: the velocity
# stays fixed on screen and the ship turns; B = body frame: the camera turns with the ship). CAM_DPA3_* / CAM_DPA2_* come from the
# DPA-3 and DPA-2 review files and ride on the ship. Captions say why the mode exists; the span caption of dpa4_film.json runs above.
SHOTS = [
    (0.0, 3.0, 'CAM_DPA5_QUARTER', 'Departure. Body axis, thrust and velocity are three different arrows; for now they agree.'),
    (3.0, 8.5, 'CAM_DPA5_STERN', 'Four Fiji engines burn with the end assembly latched NARROW: a narrow white plume straight aft.'),
    (8.5, 14.0, 'CAM_DPA5_BOW', 'Bow first, the Brow meets the oncoming dust. The EYE turrets wait in their cradles behind the rim.'),
    (14.0, 19.0, 'CAM_DPA5_SIDE', 'Green: thrust on the ship. Yellow: velocity. Both point along the bow while the ship speeds up.'),
    (19.0, 23.0, 'CAM_DPA5_SIDE', 'Engines off at 0.016 c. Nothing pushes now; the ship and the dust stream keep their speed.'),
    (23.0, 31.0, 'CAM_DPA3_BROW', 'A survey window: turret F1 swings out past the Brow rim and opens its lid along the velocity.'),
    (31.0, 36.5, 'CAM_DPA5_TOP', 'Every turret back in its cradle. Seen from above: the velocity points right and will not change.'),
    (36.5, 40.5, 'CAM_DPA5_TOP', 'The flip starts: the ship turns end over end, engines off. The velocity arrow stays where it is.'),
    (40.5, 45.5, 'CAM_DPA2_ENGINE_END', 'Close-up of one engine: the end assembly retracts forward, toward L3, from NARROW to the WIDE latch station.'),
    (45.5, 50.5, 'CAM_DPA5_TOP', 'Broadside for a moment: the long side takes the dust. The stern Dust Lance is out and on standby.'),
    (50.5, 58.0, 'CAM_DPA3_BROW', 'Turrets F1 and F2 swing out aft of the Brow; the Brow no longer leads, so they look off-axis.'),
    (58.0, 66.0, 'CAM_DPA5_SIDE', 'Braking engine first: the thrust on the ship now points against the velocity. Wide cyan plumes lead.'),
    (66.0, 74.0, 'CAM_DPA5_STERN', 'The wide plume and the Lance field sit ahead of the engines, where the dust now arrives from.'),
    (74.0, END_S, 'CAM_DPA5_STERN', 'At rest: field off, lids shut, turrets home, Lance in, end assembly back to NARROW. The safe state.'),
]


def row_at(t):
    """The last row at or before display second t (rows are keyframes every 0.25 s and at every event)."""
    best = ROWS[0]
    for r in ROWS:
        if r['display_s'] <= t + 1e-9:
            best = r
        else:
            break
    return best


def lerp_row(t):
    """Numeric telemetry interpolated between the two rows around t (states come from the earlier row)."""
    a = row_at(t); i = ROWS.index(a); b = ROWS[min(i + 1, len(ROWS) - 1)]
    span = b['display_s'] - a['display_s']; u = 0.0 if span <= 0 else min(1.0, max(0.0, (t - a['display_s']) / span))
    out = dict(a)
    for k in ('t_s', 'speed_c', 'accel_g', 'distance_AU', 'mass_t', 'thrust_MN', 'l4_stroke_frac'):
        out[k] = a[k] + (b[k] - a[k]) * u
    out['exposure_nominal'] = {k: a['exposure_nominal'][k] + (b['exposure_nominal'][k] - a['exposure_nominal'][k]) * u
                               for k in a['exposure_nominal']}
    return out


def frame_of(t):
    return int(round(t * FPS)) + 1


def yaw_deg(r):
    """Ship yaw about +Z in the departure frame (body +X = bow). The velocity is fixed along world +X, so velocity_body = Rz(-yaw) ex."""
    v = r['velocity_body']
    return math.degrees(math.atan2(-v[1], v[0]))


def yaw_track():
    """(frame, yaw) per row, unwrapped so the flip runs 0 -> -180 without a jump."""
    out, prev = [], None
    for r in ROWS:
        y = yaw_deg(r)
        if prev is not None:
            while y - prev > 180:
                y -= 360
            while y - prev < -180:
                y += 360
        out.append((frame_of(r['display_s']), y)); prev = y
    return out


def span_at(t):
    k = 0
    for i, (m, d) in enumerate(FILM['knots']):
        if d <= t + 1e-9:
            k = i
    k = min(k, len(FILM['spans']) - 1)
    return FILM['spans'][k]


def compression(t):
    """Mission seconds per display second in the span at t (knots of dpa4_film.json)."""
    kn = FILM['knots']
    for (m0, d0), (m1, d1) in zip(kn, kn[1:]):
        if d0 <= t <= d1 + 1e-9:
            return (m1 - m0) / (d1 - d0)
    return 1.0


def dust_offsets():
    """(frame, x offset in metres, streak stretch 0..1) per frame. The flow speed scales with the ship speed (display, illustrative)."""
    out, x = [], 0.0
    for f in range(1, FRAMES + 1):
        r = lerp_row((f - 1) / FPS); u = r['speed_c'] / 0.016
        x = (x + DUST_FLOW_M_PER_S * u / FPS) % DUST_TILE_M
        out.append((f, -x, u))
    return out


def shot_at(t):
    for s in SHOTS:
        if s[0] <= t < s[1] or (t >= END_S and s is SHOTS[-1]):
            return s
    return SHOTS[-1]


def check():
    assert SHOTS[0][0] == 0.0 and SHOTS[-1][1] == END_S, 'shots must cover the timeline'
    for a, b in zip(SHOTS, SHOTS[1:]):
        assert a[1] == b[0], (a, b)
    for s in SHOTS:
        assert len(s[3]) <= 110, ('caption too long', s)
    yt = yaw_track()
    assert abs(yt[0][1]) < 1e-6 and abs(yt[-1][1] + 180.0) < 1e-3, yt[-1]


if __name__ == '__main__':
    check()
    print(f'{len(ROWS)} rows, {END_S} display s, {FRAMES} frames at {FPS} fps; title {TITLE_S} s + end card {END_CARD_S} s')
    for t0, t1, cam, cap in SHOTS:
        r = row_at(t0)
        print(f'{t0:5.1f}-{t1:5.1f} {cam:20s} {r["phase"]:12s} x{compression(t0 + 0.01):>11,.0f}  {cap}')
