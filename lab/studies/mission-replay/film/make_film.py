"""Join the DPA-5 frames (render.py) into the captioned film with ffmpeg + libass. Standard library only.

  python3 lab/studies/mission-replay/film/make_film.py OUT.mp4 FRAMES_DIR --source-commit SHA [--step 2]

Adds a title card, the HUD (phase, mission clock, speed, acceleration, distance, mass, time compression, mechanism states and the
running Science Baseline dust exposure, all from dpa4_film.json rows), one caption per shot (shots.SHOTS) and an end card with the
open gaps. Writes OUT.mp4 (H.264, yuv420p), OUT.vtt (captions sidecar) and OUT_DIR/stills/*.jpg (light review stills).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shots as S  # noqa: E402

FONT_DIR = '/usr/share/fonts/truetype/dejavu'
D4 = json.loads((HERE.parent / 'results' / 'dpa4.json').read_text())


STILLS = [('title', -1), ('acceleration_stern', 6.0), ('acceleration_brow', 12.0), ('survey_turret', 28.5), ('flip_top', 39.5),
          ('flip_engine_end', 43.0), ('flip_broadside', 48.0), ('braking_side', 62.0), ('braking_stern', 70.0), ('end_card', -2)]


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'


def vtt_ts(t):
    m = int(t // 60); s = t % 60
    return f'00:{m:02d}:{s:06.3f}'


def esc(t):
    return t.replace('{', '(').replace('}', ')')


def fmt_g(x):
    return f'{x:,.0f}' if x >= 100 else f'{x:.1f}' if x >= 10 else f'{x:.2f}'


def clock(t_s):
    if t_s < 0:
        return f'T-{-t_s / 60:.0f} min'
    d = t_s / 86400
    return f'Day {d:,.1f}' if d >= 1 or t_s > 7200 else f'T+{t_s / 60:,.1f} min'


def comp(t):
    c = S.compression(t)
    return f'x{c:,.0f}' if c >= 2 else 'real time'


ATT = {'BOW_FIRST': 'bow first', 'BROADSIDE': 'broadside', 'ENGINE_FIRST': 'engine first'}


def states(r, prev):
    s = r['l4_stroke_frac']
    moving = prev is not None and abs(s - prev['l4_stroke_frac']) > 1e-6 or 0.0 < s < 1.0
    l4 = f'MOVING {s * 100:.0f} %' if moving else ('WIDE, latched' if s >= 1.0 else 'NARROW, latched')
    pl = sorted(set(r['plumes'].values()))
    plume = 'off' if pl == ['OFF'] else ' / '.join(f'{p} {"white" if p == "NARROW" else "cyan" if p == "WIDE" else ""}'.strip() for p in pl)
    eye = []
    for k in ('F1', 'F2', 'F3', 'F4'):
        e = r['eye'][k]; eye.append(f'{k} {e["state"].replace("_", "-").lower()}' + (' (lid open)' if e['lid'] == 'OPEN' else ''))
    ln = r['lance']; x = ln['extension_frac']
    lance = ('stowed' if x <= 0 else f'deployed, field {ln["field"]}' if x >= 1 else f'{ln["state"].lower()} {x * 100:.0f} %, field {ln["field"]}')
    ex = r['exposure_nominal']
    return [f'Engine ends (L4): {l4}   Plumes: {plume}',
            'EYE turrets: ' + ' / '.join(eye),
            f'Stern Dust Lance: {lance}',
            'Expected breaching grains so far (Science Baseline, no plume credit):',
            f'Brow {fmt_g(ex["brow"])} (OPEN gap) / engine fronts {fmt_g(ex["engine_fronts"])} / stern disc {fmt_g(ex["stern_disc"])} / '
            f'flip side {fmt_g(ex["flip_side"])} / EYE windows {fmt_g(ex["eye_windows"])}']


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out', type=Path); ap.add_argument('frames', type=Path)
    ap.add_argument('--step', type=int, default=2); ap.add_argument('--source-commit', required=True)
    ap.add_argument('--draft', action='store_true', help='fill missing frames with the nearest earlier one (layout checks only)')
    a = ap.parse_args()
    S.check()
    files = sorted(a.frames.glob('f*.png'))
    want = list(range(1, S.FRAMES + 1, a.step))
    have = {int(f.stem[1:]) for f in files}
    missing = [f for f in want if f not in have]
    if missing and not a.draft:
        raise SystemExit(f'{len(missing)} frames missing, first {missing[:5]}')
    fps = S.FPS / a.step; T0 = S.TITLE_S; main_len = len(want) / fps; T1 = T0 + main_len; total = T1 + S.END_CARD_S

    rows = S.ROWS; first, last = rows[0], rows[-1]
    hl = D4['headline']                      # the study's own totals (the film rows are a 4-per-second sample of the same leg)
    burn, peak_g, peak_T, trip_d = hl['propellant_t'], hl['max_accel_g'], hl['max_thrust_MN'], hl['trip_days']
    ex = last['exposure_nominal']; dist = last['distance_AU']
    assert abs((first['mass_t'] - last['mass_t']) - burn) < 1.0 and abs(ex['engine_fronts'] - hl['engine_fronts']) < 0.01

    ev = []                                  # (start, end, style, text, pos)

    def add(t0, t1, style, text, pos=None):
        ev.append((t0, t1, style, text, pos))

    # title card
    add(0.3, T0 - 0.2, 'Title', 'G.U. WAYFARER 001', (640, 250))
    add(0.6, T0 - 0.2, 'Sub', 'One 0.016 c leg: accelerate, coast, flip, brake, come to rest', (640, 320))
    add(1.0, T0 - 0.2, 'Small', 'Candidate mechanisms (DPA-2 engine ends, DPA-3 EYE turrets and stern Dust Lance) on the DPA-4 reference timeline.',
        (640, 400))
    add(1.0, T0 - 0.2, 'Small', 'Not production, not qualified. Time is compressed: the factor is shown on every frame.', (640, 430))
    add(1.0, T0 - 0.2, 'Small', 'Dust streaks and plume envelopes are illustrative; the dust counts are the Science Baseline numbers.', (640, 460))
    add(1.0, T0 - 0.2, 'Small', 'The Brow wells still drawn are legacy production geometry, not the intended telescope architecture.', (640, 490))

    # HUD every 0.25 display s
    step = 0.25; t = 0.0; prev = None
    while t < S.END_S - 1e-9:
        r = S.lerp_row(t); sp = S.span_at(t); t0, t1 = T0 + t, min(T0 + t + step, T1)
        att = ATT.get(r['attitude'], r['attitude'].lower())
        add(t0, t1, 'Phase', f'{sp["phase"]}  ·  {att}', (24, 20))
        add(t0, t1, 'Hud', f'{clock(r["t_s"])}   {r["speed_c"]:.4f} c   {r["accel_g"]:.3f} g   {r["thrust_MN"]:.2f} MN   '
                           f'{r["distance_AU"]:.1f} AU   {r["mass_t"]:,.0f} t', (24, 58))
        add(t0, t1, 'HudDim', f'Time compressed {comp(t + 0.001)} (display)   ·   departure frame, outbound from 1 AU', (24, 84))
        add(t0, t1, 'Panel', '\\N'.join(states(r, prev)), (24, 612))
        prev = r; t += step
    add(T0, T1, 'Status', 'CANDIDATE: DPA-2/DPA-3 mechanisms, DPA-4 reference leg. Not production.', (1256, 20))
    add(T0, T1, 'Status', 'Dust and plumes illustrative. Plume protection FD-DPA-P counted nowhere.', (1256, 42))
    add(T0, T1, 'Status', 'Yellow arrow: velocity.  Green arrow: thrust on the ship.', (1256, 64))
    for s0, s1, cam, cap in S.SHOTS:
        add(T0 + s0, min(T0 + s1, T1), 'Caption', cap, (640, 700))

    # end card
    E = T1
    lines = [
        ('EndHead', 'What this leg shows, and what it does not'),
        ('End', f'One 0.016 c leg closes on propellant in this model: {trip_d:.1f} d, {burn:,.0f} t burned, {dist:.0f} AU, peak {peak_g:.3f} g at '
                f'{peak_T:.2f} MN (the verified rating).'),
        ('End', f'Dust is not solved. Expected breaching grains: Brow {ex["brow"]:,.0f} bow first (OPEN gap), engine fronts {ex["engine_fronts"]:.0f},'),
        ('End', f'stern disc {ex["stern_disc"]:.0f}, flip side {ex["flip_side"]:.2f}, EYE windows {ex["eye_windows"]:.2f}: far above the 0.1 rule on several faces.'),
        ('End', 'The wide cyan plume as dust protection (FD-DPA-P) is a proposed Fiction Delta: drawn, counted nowhere. Lance field strength OPEN.'),
        ('End', 'Single leg only: the four-burn return does not close at 0.016 c. The 300 s flip time and the 1 h outage are assumptions.'),
        ('End', 'Engine ends, turrets and Lance are candidates (DPA-2, DPA-3), not production. Dust streaks are illustrative, not to scale.'),
        ('End', 'The Brow wells still drawn are legacy production geometry: the deployable turrets are meant to replace them (#51).'),
        ('Small', f'Source: lab/studies/mission-replay/results/dpa4_film.json (inputs {S.FILM["inputs_hash"]}), scene and shots at commit '
                  f'{a.source_commit[:10]}'),
    ]
    y = 170
    for style, text in lines:
        add(E + 0.3, total - 0.2, style, text, (640, y)); y += 62 if style == 'EndHead' else 40
    assert D4['inputs_hash'] == S.FILM['inputs_hash'], 'dpa4.json and dpa4_film.json disagree'

    ass = Path(tempfile.mkdtemp()) / 'film.ass'               # burnt-in subtitle script (temporary)
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,DejaVu Sans,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,2,0,1,0,0,5,0,0,0,1
Style: Sub,DejaVu Sans,30,&H004AD8FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Small,DejaVu Sans,17,&H00D8D0C8,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Phase,DejaVu Sans,28,&H004AD8FF,&H00FFFFFF,&H64000000,&H64000000,1,0,0,0,100,100,1,0,3,6,0,7,0,0,0,1
Style: Hud,DejaVu Sans Mono,19,&H00FFFFFF,&H00FFFFFF,&H64000000,&H64000000,0,0,0,0,100,100,0,0,3,5,0,7,0,0,0,1
Style: HudDim,DejaVu Sans,15,&H00D8D0C8,&H00FFFFFF,&H64000000,&H64000000,0,0,0,0,100,100,0,0,3,4,0,7,0,0,0,1
Style: Panel,DejaVu Sans,14,&H00F0F0F0,&H00FFFFFF,&H64000000,&H64000000,0,0,0,0,100,100,0,0,3,5,0,1,0,0,0,1
Style: Status,DejaVu Sans,14,&H00D8D0C8,&H00FFFFFF,&H64000000,&H64000000,0,0,0,0,100,100,0,0,3,4,0,9,0,0,0,1
Style: Caption,DejaVu Sans,24,&H00FFFFFF,&H00FFFFFF,&H50000000,&H50000000,0,0,0,0,100,100,0,0,3,8,0,2,0,0,0,1
Style: EndHead,DejaVu Sans,34,&H004AD8FF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: End,DejaVu Sans,19,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    body = [f'Dialogue: 0,{ts(t0)},{ts(t1)},{st},,0,0,0,,' + (f'{{\\pos({p[0]},{p[1]})}}' if p else '') + esc(tx)
            for t0, t1, st, tx, p in ev]
    ass.write_text(hdr + '\n'.join(body) + '\n')

    vtt = ['WEBVTT', '']
    cues = [(0.3, T0 - 0.2, 'G.U. WAYFARER 001. One 0.016 c leg: accelerate, coast, flip, brake, come to rest. Candidate mechanisms; '
             'not production. Time is compressed. The Brow wells still drawn are legacy production geometry.')]
    cues += [(T0 + s0, min(T0 + s1, T1), f'{S.span_at(s0 + 0.01)["phase"]} ({comp(s0 + 0.01)}): {cap}') for s0, s1, _, cap in S.SHOTS]
    cues += [(E + 0.3, total - 0.2, ' '.join(tx for st, tx in lines if st != 'Small'))]
    for i, (c0, c1, tx) in enumerate(cues, 1):
        vtt += [str(i), f'{vtt_ts(c0)} --> {vtt_ts(c1)}', tx, '']
    a.out.with_suffix('.vtt').write_text('\n'.join(vtt))

    tmp = Path(tempfile.mkdtemp())
    last_ok = min(have)
    for i, f in enumerate(want):
        if f in have:
            last_ok = f
        (tmp / f'{i:05d}.png').symlink_to((a.frames / f'f{last_ok:04d}.png').resolve())
    cmd = ['ffmpeg', '-y', '-loglevel', 'error',
           '-f', 'lavfi', '-i', f'color=c=0x05070c:s=1280x720:r={fps}:d={T0}',
           '-framerate', f'{fps}', '-i', str(tmp / '%05d.png'),
           '-f', 'lavfi', '-i', f'color=c=0x05070c:s=1280x720:r={fps}:d={S.END_CARD_S}',
           '-filter_complex', f'[1:v]scale=1280:720,setsar=1,format=yuv420p[m];[0:v]format=yuv420p[a];[2:v]format=yuv420p[b];'
                              f'[a][m][b]concat=n=3:v=1:a=0[v];[v]ass={ass}:fontsdir={FONT_DIR}[o]',
           '-map', '[o]', '-r', '24', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '26', '-preset', 'slow', '-tune', 'animation',
           '-movflags', '+faststart', str(a.out)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp)
    sd = a.out.parent / 'stills'; sd.mkdir(exist_ok=True)       # one light still per selected shot, from the encoded film
    for name, t in STILLS:
        tt = T0 + t if t >= 0 else (T0 / 2 if name == 'title' else T1 + S.END_CARD_S / 2)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{tt:.2f}', '-i', str(a.out), '-frames:v', '1', '-vf', 'scale=960:-2',
                        '-q:v', '4', str(sd / f'{name}.jpg')], check=True)
    print('WF_FILM', a.out, a.out.stat().st_size, 'bytes', f'{total:.1f} s', len(want), 'rendered frames at', fps, 'fps')


if __name__ == '__main__':
    main()
