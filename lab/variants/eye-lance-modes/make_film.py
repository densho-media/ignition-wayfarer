"""Join the DPA-3 replay frames (render_review.py --replay) into a captioned MP4 with ffmpeg. Standard library only.

  python3 lab/variants/eye-lance-modes/make_film.py OUT.mp4 FRAMES_DIR [FRAMES_DIR ...] [--step K]

Several frame folders play one after the other (the whole ship, the Brow turrets, then the stern Lance).

Captions come from poses.PHASES (the same table the review file keys its timeline from), with a fixed line that marks the time
compression and the candidate status. H.264, yuv420p, CRF 30: a few MB for review on GitHub.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import json  # noqa: E402
import poses as P  # noqa: E402

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def esc(t):
    return t.replace('\\', '\\\\').replace(':', '\\:').replace("'", "’").replace('%', '\\%').replace(',', '\\,')


def wrap(t, n=92):
    words, lines, cur = t.split(), [], ''
    for w in words:
        if len(cur) + len(w) + 1 > n:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    return lines + [cur]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out', type=Path); ap.add_argument('frames', type=Path, nargs='+'); ap.add_argument('--step', type=int, default=1)
    a = ap.parse_args()
    lance_len = json.loads((HERE / 'results' / 'dpa3.json').read_text())['lance']['deployed_len_m']
    files = [f for d in a.frames for f in sorted(d.glob('f*.png'))]
    if not files:
        raise SystemExit('no frames')
    tmp = Path(tempfile.mkdtemp()); seq = []
    for i, f in enumerate(files):
        (tmp / f'{i:05d}.png').symlink_to(f.resolve()); seq.append(int(f.stem[1:]))
    fps = P.FPS / a.step
    filt = []
    for f0, f1, ph, cap in P.PHASES:
        runs = []                    # contiguous runs of output frames in this phase (each folder replays its own frames)
        for i, fr in enumerate(seq):
            if f0 <= fr <= f1:
                if runs and i == runs[-1][-1] + 1:
                    runs[-1].append(i)
                else:
                    runs.append([i])
        for idx in runs:
            on = f"enable='between(n,{idx[0]},{idx[-1]})'"
            for j, line in enumerate(wrap(cap.format(lance_len=lance_len))):
                filt.append(f"drawtext=fontfile={FONT}:text='{esc(line)}':x=30:y=h-{88 - 26 * j}:fontsize=18:fontcolor=white:"
                            f"box=1:boxcolor=black@0.55:boxborderw=8:{on}")
            filt.append(f"drawtext=fontfile={FONT}:text='{esc(ph)}':x=30:y=24:fontsize=26:fontcolor=0xffd84a:box=1:boxcolor=black@0.55:"
                        f"boxborderw=8:{on}")
    for k, line in enumerate(('TIME COMPRESSED (display timeline). DPA-3 candidate, not production.',
                              'Plumes and the Lance field are display envelopes: no protection credit.')):
        filt.append(f"drawtext=fontfile={FONT}:text='{esc(line)}':x=w-tw-20:y={26 + 20 * k}:fontsize=13:fontcolor=0xc8d0d8:"
                    f"box=1:boxcolor=black@0.45:boxborderw=5")
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', f'{fps}', '-i', str(tmp / '%05d.png'), '-vf', ','.join(filt),
           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '30', '-preset', 'slow', '-movflags', '+faststart', str(a.out)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp)
    print('WF_FILM', a.out, a.out.stat().st_size, 'bytes', len(files), 'frames at', fps, 'fps')


if __name__ == '__main__':
    main()
