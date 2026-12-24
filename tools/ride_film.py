#!/usr/bin/env python3
"""The 60-second ride through the ship (start page): outside, in through the hatch, the trunk, the tube, the garden, the engines.

  python3 tools/ride_film.py <package> [--out web/ride]

<package> is a DOCKED export with its characters folder (src/wayfarer/export/godot.py --preset DOCKED; workflow.py play-characters). Godot
draws the frames (godot/scripts/review/ride.gd) in parallel slices, ffmpeg joins the parts with short cross-fades and writes ride.mp4,
ride-small.mp4 and the poster ride.webp. Rendering takes about twenty minutes without a graphics card.
"""
import argparse, concurrent.futures, os, subprocess, tempfile
from pathlib import Path

import godot_frames

ROOT = Path(__file__).resolve().parents[1]
SIZE = (1280, 720)
FPS = 24
PART_SECONDS = {'outside': 11.0, 'inside': 27.0, 'garden': 9.0, 'engines': 13.0}
FADE_S = 0.4
SLICES_PER_PART = {'outside': 2, 'inside': 4, 'garden': 2, 'engines': 2}
POSTER_AT_S = 6.0
POSTER_WIDTH_PX = 960
VERSIONS = {'ride.mp4': (1280, 29), 'ride-small.mp4': (640, 27)}


def slices():
    for part, seconds in PART_SECONDS.items():
        frames, n = round(seconds * FPS), SLICES_PER_PART[part]
        for i in range(n):
            yield part, frames * i // n, frames * (i + 1) // n


def draw(project, frames_dir, part, first, end):
    done = {p.name for p in frames_dir.glob(f'{part}_*.png')}
    if all(f'{part}_{f:04d}.png' in done for f in range(first, end)):
        return
    godot_frames.draw(project, SIZE, ['--script', 'res://scripts/review/ride.gd'],
                      ['--excursion', f'--part={part}', f'--from={first}', f'--to={end}', f'--out={frames_dir}'], threads=1)


def join(frames_dir, out):
    inputs, chain, last, at = [], [], '[0:v]', 0.0
    for i, (part, seconds) in enumerate(PART_SECONDS.items()):
        inputs += ['-framerate', str(FPS), '-i', str(frames_dir / f'{part}_%04d.png')]
        if i:
            chain.append(f'{last}[{i}:v]xfade=transition=fade:duration={FADE_S}:offset={at - FADE_S:.3f}[v{i}]')
            last, at = f'[v{i}]', at - FADE_S
        at += seconds
    for name, (width, quality) in VERSIONS.items():
        graph = ';'.join(chain + [f'{last}fade=in:st=0:d=0.5,fade=out:st={at - 0.8:.3f}:d=0.8,scale={width}:-2:flags=lanczos,format=yuv420p[out]'])
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', graph, '-map', '[out]', '-c:v', 'libx264', '-preset', 'slow',
                        '-crf', str(quality), '-movflags', '+faststart', str(out / name)], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(POSTER_AT_S), '-i', str(out / 'ride.mp4'), '-frames:v', '1',
                    '-vf', f'scale={POSTER_WIDTH_PX}:-2', '-c:v', 'libwebp', '-quality', '70',
                    str(out / 'ride.webp')], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('package', type=Path)
    ap.add_argument('--out', type=Path, default=ROOT / 'web/ride')
    ap.add_argument('--frames', type=Path, help='keep the frames here; frames already present are not drawn again')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        frames_dir = a.frames or work / 'frames'
        frames_dir.mkdir(parents=True, exist_ok=True)
        project = godot_frames.project(work, a.package)
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            list(pool.map(lambda s: draw(project, frames_dir, *s), slices()))
        join(frames_dir, a.out)
    for name in (*VERSIONS, 'ride.webp'):
        print(f'{a.out / name}: {(a.out / name).stat().st_size / 1e6:.2f} MB')


if __name__ == '__main__':
    main()
