"""Join the cinematic edition (EC-3 #107: the current production ship; #59 made the earlier dpa5_cinema_film.mp4 on lab candidates, kept as
history and reproducible at its source commit): frames from render_cinema.py, a title card, progressive phase labels, one caption per shot, a small
telemetry line, an attitude inset (flight versus thrust), an original synthesized score and the end summary. Standard library only (+ ffmpeg).

  python3 lab/studies/mission-replay/film/make_cinema_film.py OUT.mp4 FRAMES_DIR --source-commit SHA [--draft]

Writes OUT.mp4 (1280x720 H.264 + AAC), OUT.vtt (captions sidecar), OUT_score.wav is not kept, OUT_DIR/stills_cinema/*.jpg and
OUT.json (provenance: sources, shot list against the mission clock, render and audio record). Every number on screen is a row of
results/dpa4_film.json (shots.lerp_row) or a headline of results/dpa4.json; the configuration figures come from the #79 reconciliation
(lab/variants/reconciled-wayfarer/results/reconciled.json) that EC-1 put into production. The DPA-4 timeline is pinned: it was flown on the
lighter released ship and is not re-flown here; the end card says how far the current ship's mass moves it.
"""
import argparse
import array
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import shots as S  # noqa: E402
import cinema as C  # noqa: E402

FONT_DIR = '/usr/share/fonts/truetype/dejavu'
D4 = json.loads((HERE.parent / 'results' / 'dpa4.json').read_text())
RECONCILED = json.loads((ROOT / 'lab/variants/reconciled-wayfarer/results/reconciled.json').read_text())
W, H = 1280, 720
PHASE_TXT = {'DEPARTURE': ('DEPARTURE', 'at rest, drive ready'), 'ACCELERATION': ('ACCELERATION', 'bow first'),
             'COAST': ('COAST', 'engines off'), 'SURVEY': ('FORWARD SURVEY', 'engines off'), 'FLIP': ('FLIP', 'engines off, turning'),
             'BRAKING': ('BRAKING', 'engine first'), 'ARRIVAL': ('ARRIVAL', 'at rest')}
STILLS = [('title', -1), ('establish', 'establish:0.5'), ('ignition', 'ignition:0.7'), ('brow', 'brow:0.5'), ('survey', 'survey:0.6'),
          ('flip', 'flip:0.45'), ('l4', 'l4:0.6'), ('brake', 'brake:0.6'), ('brakepass', 'brakepass:0.4'), ('arrival', 'arrival:0.8'),
          ('end', -2)]


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'


def vtt_ts(t):
    m = int(t // 60); s = t % 60
    return f'00:{m:02d}:{s:06.3f}'


def clock(t_s):
    if t_s < 0:
        return f'T-{-t_s / 60:.0f} min'
    d = t_s / 86400
    return f'day {d:,.1f}' if t_s > 7200 else f'T+{t_s / 60:,.0f} min'


def production_model():
    """The production configuration the frames were rendered from (the switch table and geometry baseline the site pictures carry)."""
    sys.path.insert(0, str(ROOT / 'tools'))
    import thumbs
    return thumbs.model_identity()


def configuration():
    """The current ship's mass against the pinned reference timeline and what dust it leaves uncovered (disclosed on the end card)."""
    m = RECONCILED['mass']; leg = m['mission_nominal']
    braking = next(st for st in RECONCILED['states'] if st['id'] == 'BRAKING')
    uncovered = {u['zone']: u['events_leg'] for u in braking['uncovered']}
    bow = next(u['events_leg'] for st in RECONCILED['states'] if st['id'] == 'ACCELERATION' for u in st['uncovered'])
    return dict(added_t=m['applied_nominal_t'], added_low_t=m['applied_low_t'], departure_t=S.ROWS[0]['mass_t'], share=leg['departure_share'],
                leg_propellant_t=leg['single_leg_propellant_t'], propellant_onboard_t=leg['propellant_onboard_t'],
                leg_closes=leg['single_leg_closes'], four_burn_c=leg['four_burn_c'], bow_first_events=bow,
                bore_events=uncovered['ENGINE_BORES'], stern_budget_events=uncovered['STERN_BUDGET'],
                reconciled_inputs_hash=RECONCILED['inputs_hash'])


def score(path, total, marks):
    """Original score, synthesized here (no samples): a low drone with slow beating partials, a soft pad that follows the sections, and
    restrained swells at ignition, flip and braking. Music only: nothing in it stands for sound outside the ship."""
    sr = 22050; n = int(total * sr); buf = array.array('h')
    chords = [(0.0, (55.0, 82.41, 110.0, 164.81)), (marks['ignition'], (55.0, 82.41, 123.47, 164.81)),
              (marks['coast'], (49.0, 73.42, 98.0, 146.83)), (marks['flip'], (46.25, 69.3, 92.5, 138.59)),
              (marks['brake'], (55.0, 82.41, 110.0, 138.59)), (marks['arrival'], (55.0, 82.41, 110.0, 164.81))]

    def chord_at(t):
        cur = chords[0][1]; prev = cur; t0 = 0.0
        for start, ch in chords:
            if t >= start:
                prev, cur, t0 = cur, ch, start
        u = min(1.0, (t - t0) / 4.0)
        return [p + (c - p) * u for p, c in zip(prev, cur)]

    swells = [marks['ignition'], marks['flip'], marks['brake']]
    ph = [0.0] * 8
    for i in range(n):
        t = i / sr
        fr = chord_at(t)
        env = min(1.0, t / 6.0) * min(1.0, max(0.0, (total - t) / 8.0))
        sw = sum(math.exp(-((t - s) / 3.0) ** 2) for s in swells)
        v = 0.0
        for k, f in enumerate(fr):
            for j, det in enumerate((1.0, 1.0035)):
                idx = 2 * k + j
                ph[idx] += 2 * math.pi * f * det / sr
                amp = (0.22, 0.15, 0.10, 0.07)[k] * (1.0 + 0.25 * math.sin(2 * math.pi * (0.05 + 0.017 * k) * t + k))
                v += amp * math.sin(ph[idx]) * (1.0 if k < 2 else 0.6 + 0.4 * sw)
        v *= env * (0.55 + 0.25 * sw)
        buf.append(int(max(-1.0, min(1.0, v * 0.45)) * 32767))
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(buf.tobytes())


def inset(t0, t1, yaw, thrust):
    """Attitude inset, top right: the ship from above in the departure frame; yellow = flight direction (fixed), green = thrust on the ship.
    Every drawing is anchored at the box corner (a point at 0,0 fixes its origin) and turned about the glyph centre with org/frz."""
    ox, oy = 1068, 40; cx, cy = 102, 70; ev = []
    A = 'm 0 0 l 0.1 0 l 0 0.1 '

    def shift(path, dx, dy):
        out, nums = [], []
        for tok in path.split():
            if tok in ('m', 'l'):
                out.append(tok)
            else:
                nums.append(float(tok))
                if len(nums) == 2:
                    out += [f'{nums[0] + dx:g}', f'{nums[1] + dy:g}']; nums = []
        return ' '.join(out)
    org = f'\\org({ox + cx},{oy + cy})'
    ev.append((t0, t1, 'Box', f'{{\\an7\\pos({ox},{oy})\\p1}}m 0 0 l 204 0 l 204 150 l 0 150{{\\p0}}', None))
    ev.append((t0, t1, 'InsetLbl', 'top view', (ox + 102, oy + 12)))
    ev.append((t0, t1, 'Flight', f'{{\\an7\\pos({ox},{oy})\\p1}}{A}' + shift('m -60 -3 l 40 -3 l 40 -9 l 58 0 l 40 9 l 40 3 l -60 3', cx, 120) + '{\\p0}', None))
    ev.append((t0, t1, 'InsetLbl', 'flight', (ox + 102, oy + 136)))
    ship = shift('m -48 -7 l 30 -7 l 48 0 l 30 7 l -48 7 l -52 4 l -52 -4', cx, cy)
    ev.append((t0, t1, 'Ship', f'{{\\an7\\pos({ox},{oy}){org}\\frz{yaw:.1f}\\p1}}{A}{ship}{{\\p0}}', None))
    if thrust:
        th = shift('m 54 -2 l 76 -2 l 76 -7 l 90 0 l 76 7 l 76 2 l 54 2', cx, cy)
        ev.append((t0, t1, 'Thrust', f'{{\\an7\\pos({ox},{oy}){org}\\frz{yaw:.1f}\\p1}}{A}{th}{{\\p0}}', None))
    return ev


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out', type=Path); ap.add_argument('frames', type=Path)
    ap.add_argument('--source-commit', required=True); ap.add_argument('--draft', action='store_true')
    a = ap.parse_args()
    C.check(); S.check()
    FR = C.frames(); n = len(FR)
    have = {int(p.stem[1:]) for p in a.frames.glob('c*.png') if p.stat().st_size > 0}
    missing = [f for f, *_ in FR if f not in have]
    if missing and not a.draft:
        raise SystemExit(f'{len(missing)} frames missing, first {missing[:5]}')
    T0 = C.TITLE_S; main_len = n / C.FPS; T1 = T0 + main_len; total = T1 + C.END_S
    hl = D4['headline']; cf = configuration(); model = production_model()
    ev = []

    def add(t0, t1, style, text, pos=None):
        ev.append((t0, t1, style, text, pos))

    # title card
    add(0.4, T0 - 0.3, 'Title', 'G.U. WAYFARER 001', (640, 250))
    add(0.8, T0 - 0.3, 'Sub', 'One leg at 0.016 c, from rest to rest', (640, 318))
    add(1.4, T0 - 0.3, 'Small', 'Cinematic edition. The current production model (Track F, candidate configuration) with candidate mechanisms,', (640, 376))
    add(1.4, T0 - 0.3, 'Small', 'flown on the pinned DPA-4 reference timeline of the earlier, lighter ship.', (640, 404))
    add(1.4, T0 - 0.3, 'Small', 'Time is compressed and shown on screen. Dust and plume looks are illustrative; the protective spread is unverified.', (640, 432))
    add(1.4, T0 - 0.3, 'Small', 'Music only: space carries no sound. The engineering edition with full telemetry stays available beside this film.', (640, 460))

    # per shot: caption, replay tag, phase labels when the phase changes, telemetry line and inset every 1/6 s
    t = T0; prev_phase = None; cues = []
    for s in C.SHOTS:
        a0, a1 = t, t + s['dur']
        add(a0 + 0.25, a1 - 0.15, 'Caption', s['cap'], (640, 692))
        cues.append((a0 + 0.25, a1 - 0.15, s['cap']))
        if s.get('replay'):
            add(a0, a1, 'Replay', 'REPLAY', (24, 22))
        steps = max(1, int(round(s['dur'] * 6)))
        for k in range(steps):
            u0, u1 = k / steps, (k + 1) / steps
            d = s['d'][0] + (s['d'][1] - s['d'][0]) * u0
            r = S.lerp_row(d); b0, b1 = a0 + s['dur'] * u0, a0 + s['dur'] * u1
            ph = S.row_at(d + 1e-6)['phase']
            if ph != prev_phase and not s.get('replay'):
                big, small = PHASE_TXT.get(ph, (ph, ''))
                add(b0, min(b0 + 4.0, a1 + 2.0), 'Phase', f'{{\\fad(400,600)}}{big}', (24, 22))
                add(b0, min(b0 + 4.0, a1 + 2.0), 'PhaseSub', f'{{\\fad(400,600)}}{small}', (26, 62))
                prev_phase = ph
            dd = (s['d'][1] - s['d'][0]) / s['dur']                     # display s per film s
            m_per_d = S.compression(min(d + 0.01, S.END_S))
            comp = m_per_d * dd
            ctext = 'real time' if comp < 1.5 else f'time x{comp:,.0f}'
            add(b0, b1, 'Tele', f'{clock(r["t_s"])}   {r["speed_c"]:.4f} c   {r["accel_g"]:.2f} g   {ctext}', (24, 640))
            yaw = S.yaw_deg(r)                                          # ship yaw in the departure frame; ASS frz turns the same way
            ev.extend(inset(b0, b1, yaw, r['thrust_MN'] > 0.01))
        t = a1
    add(T0, T1, 'Status', f'production model {model["configuration"]} ({model["status"]})  ·  pinned DPA-4 timeline  ·  illustrative dust and plumes', (1256, 200))

    # end summary
    E = T1
    lines = [
        ('EndHead', 'What this leg shows, and what is still open'),
        ('End', f'The pinned reference leg: {hl["trip_days"]:.0f} days, {hl["propellant_t"]:,.0f} t burned, peak {hl["max_accel_g"]:.2f} g at the verified '
                f'{hl["max_thrust_MN"]:.2f} MN, flown on the lighter earlier ship.'),
        ('End', f'This ship is about {cf["added_t"]:.0f} t ({cf["share"] * 100:.1f} %) heavier: one leg still closes on propellant '
                f'(about {cf["leg_propellant_t"]:,.0f} of {cf["propellant_onboard_t"]:,.0f} t, ESTIMATE). Not re-flown.'),
        ('End', f'Dust is not solved. Expected critical events per leg: Bow Shield {cf["bow_first_events"]:,.0f} bow first (OPEN gap); '
                f'braking: engine bores {cf["bore_events"]:.1f}, stern {cf["stern_budget_events"]:.3f}.'),
        ('End', 'The cyan spread and the Lance field are proposed protection (FD-DPA-P, OD-018): zero credit, effectiveness OPEN.'),
        ('End', f'Single leg only: the four-burn return does not close (about {cf["four_burn_c"]:.4f} c). The 300 s flip and 1 h outage are assumed.'),
        ('End', 'Turret poses follow the DPA-4 timeline; the reconciled turret table awaits an owner decision (U3). No thrust above 21.77 MN.'),
        ('Small', f'Sources: production model {model["configuration"]} ({model["baseline"]}), results/dpa4_film.json (inputs {S.FILM["inputs_hash"]}), '
                  f'reconciled.json ({cf["reconciled_inputs_hash"]}); film code {a.source_commit[:10]}. Original synthesized score.'),
    ]
    y = 168
    for style, text in lines:
        add(E + 0.4, total - 0.3, style, text, (640, y)); y += 64 if style == 'EndHead' else 44

    tmpd = Path(tempfile.mkdtemp())
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,DejaVu Sans,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,3,0,1,0,0,5,0,0,0,1
Style: Sub,DejaVu Sans,30,&H004AD8FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Small,DejaVu Sans,17,&H00D8D0C8,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Phase,DejaVu Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,3,0,1,2,1,7,0,0,0,1
Style: PhaseSub,DejaVu Sans,17,&H004AD8FF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,1.5,1,7,0,0,0,1
Style: Replay,DejaVu Sans,22,&H0040C0FF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,4,0,1,2,1,7,0,0,0,1
Style: Tele,DejaVu Sans Mono,15,&H00E0E0E0,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,1.5,0,7,0,0,0,1
Style: Status,DejaVu Sans,13,&H00B8B0A8,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,1.2,0,9,0,0,0,1
Style: Caption,DejaVu Sans,25,&H00FFFFFF,&H00FFFFFF,&H60000000,&H60000000,0,0,0,0,100,100,0,0,3,9,0,2,0,0,0,1
Style: Box,DejaVu Sans,10,&H90100C08,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: InsetLbl,DejaVu Sans,12,&H00C8C0B8,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
Style: Flight,DejaVu Sans,10,&H0032C8F0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Ship,DejaVu Sans,10,&H00E8E8E8,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Thrust,DejaVu Sans,10,&H0050E060,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: EndHead,DejaVu Sans,32,&H004AD8FF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: End,DejaVu Sans,18,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    body = []
    for t0, t1, st, tx, p in ev:
        lay = 0 if st == 'Box' else 1
        pre = f'{{\\an{5 if st in ("Title", "Sub", "Small", "EndHead", "End", "InsetLbl") else 7 if st in ("Phase", "PhaseSub", "Replay", "Tele") else 9 if st == "Status" else 2}\\pos({p[0]},{p[1]})}}' if p else ''
        body.append(f'Dialogue: {lay},{ts(t0)},{ts(t1)},{st},,0,0,0,,{pre}{tx}')
    ass = tmpd / 'cinema.ass'; ass.write_text(hdr + '\n'.join(body) + '\n')

    vtt = ['WEBVTT', '', 'NOTE Cinematic edition of the DPA-4 reference leg on the current production ship (EC-3, issue #107). Music only; no narration.', '']
    allc = [(0.4, T0 - 0.3, 'G.U. WAYFARER 001. One leg at 0.016 c, from rest to rest. Cinematic edition: the current production model with candidate '
             'mechanisms on the pinned reference timeline of the earlier, lighter ship; time compressed; dust and plume looks illustrative; the '
             'protective spread is unverified. [quiet synthesized music]')]
    allc += cues
    allc += [(E + 0.4, total - 0.3, ' '.join(tx for st, tx in lines if st != 'Small'))]
    for i, (c0, c1, tx) in enumerate(allc, 1):
        vtt += [str(i), f'{vtt_ts(c0)} --> {vtt_ts(c1)}', tx, '']
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.with_suffix('.vtt').write_text('\n'.join(vtt))

    # score
    marks = {}; t = T0
    for s in C.SHOTS:
        marks.setdefault(s['id'], t)
        t += s['dur']
    wav = tmpd / 'score.wav'; score(wav, total, marks)

    # frames (missing ones held from the last rendered frame in --draft), 2560x1440 downsampled to 1280x720
    seq = tmpd / 'seq'; seq.mkdir()
    last_ok = min(have) if have else None
    for i, (f, *_r) in enumerate(FR):
        if f in have:
            last_ok = f
        (seq / f'{i:05d}.png').symlink_to((a.frames / f'c{last_ok:04d}.png').resolve())
    cmd = ['ffmpeg', '-y', '-loglevel', 'error',
           '-f', 'lavfi', '-i', f'color=c=0x030408:s={W}x{H}:r={C.FPS}:d={T0}',
           '-framerate', str(C.FPS), '-i', str(seq / '%05d.png'),
           '-f', 'lavfi', '-i', f'color=c=0x030408:s={W}x{H}:r={C.FPS}:d={C.END_S}',
           '-i', str(wav),
           '-filter_complex', f'[1:v]scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p,fade=t=in:st=0:d=1.2,fade=t=out:st={main_len - 1.2}:d=1.2[m];'
                              f'[0:v]format=yuv420p[a];[2:v]format=yuv420p[b];[a][m][b]concat=n=3:v=1:a=0[v];[v]ass={ass}:fontsdir={FONT_DIR}[o];'
                              f'[3:a]aformat=channel_layouts=stereo,volume=0.9[au]',
           '-map', '[o]', '-map', '[au]', '-r', str(C.FPS), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '26', '-preset', 'slow',
           '-c:a', 'aac', '-b:a', '96k', '-shortest', '-movflags', '+faststart', str(a.out)]
    subprocess.run(cmd, check=True)
    sd = a.out.parent / f'stills_{a.out.stem}'; sd.mkdir(exist_ok=True)
    starts = {}; t = T0
    for s in C.SHOTS:
        starts[s['id']] = (t, s['dur']); t += s['dur']
    for name, spec in STILLS:
        if spec == -1:
            tt = T0 / 2
        elif spec == -2:
            tt = T1 + C.END_S / 2
        else:
            sid, u = spec.split(':'); tt = starts[sid][0] + starts[sid][1] * float(u)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{tt:.2f}', '-i', str(a.out), '-frames:v', '1', '-vf', 'scale=960:-2',
                        '-q:v', '4', str(sd / f'{name}.jpg')], check=True)

    prov = dict(
        film=a.out.name, edition='cinematic, current production ship (EC-3, issue #107)',
        historical=dict(cinematic='dpa5_cinema_film.mp4 (issue #59, lab candidates on the released ship)',
                        engineering='dpa5_mission_film.mp4 (issue #50, the DPA-2/DPA-3 candidates on the released ship)'),
        source_commit=a.source_commit, model=model,
        duration_s=round(total, 2), title_s=T0, end_s=C.END_S, fps=C.FPS, frames=n, size=[W, H], render_size=[2560, 1440],
        timeline=dict(file='lab/studies/mission-replay/results/dpa4_film.json', inputs_hash=S.FILM['inputs_hash'],
                      dpa4_inputs_hash=D4['inputs_hash']),
        geometry=dict(ship='production assets built from the commit named in model (data/wayfarer_3d.toml [reconciled])',
                      mechanisms='DPA-2 engine ends, DPA-3 turrets, stern Lance and plume envelopes keyed on the DPA-4 rows; the production '
                                 'turret and Lance parts, identical at rest, are hidden so that only these move',
                      not_shown='the reconciled turret table A9 (F1 forward and latched in acceleration and coast; owner decision U3); '
                                'thrust above 21.77 MN'),
        configuration=cf,
        shots=[dict(id=s['id'], film_s=s['dur'], display_s=list(s['d']), mission_s=[round(C.mission_s(s['d'][0]), 1), round(C.mission_s(s['d'][1]), 1)],
                    phase_at_start=S.row_at(s['d'][0] + 1e-6)['phase'], replay=bool(s.get('replay')), caption=s['cap'],
                    camera='rides on the ship' if s.get('ride') else 'departure frame') for s in C.SHOTS],
        render=dict(engine='Blender 5.2.2 Eevee, 1 sample at 2560x1440, downsampled to 1280x720 (lanczos)', evidence='SW (software GL, cloud)'),
        audio=dict(music='original, synthesized by make_cinema_film.py score() (sine partials, no samples, no third-party material)',
                   narration='none: no acceptable narration voice is available in the existing no-cost local tooling; captions carry the text',
                   vacuum='music only; no sound is attributed to the exterior'),
        illustrative=['dust grains (size, density, flux not to scale)', 'plume core and halo', 'cyan protection envelope (FD-DPA-P, zero credit)',
                      'grain fade at the envelope boundary (speculative; 25 % drawn passing)', 'Lance field zone (OD-018 OPEN)'],
        end_card=[tx for st, tx in lines],
    )
    a.out.with_suffix('.json').write_text(json.dumps(prov, indent=1))
    shutil.rmtree(tmpd)
    h = hashlib.sha256(a.out.read_bytes()).hexdigest()[:16]
    print('WF_FILM', a.out, a.out.stat().st_size, 'bytes', f'{total:.1f} s', n, 'frames', 'sha256', h)


if __name__ == '__main__':
    main()
