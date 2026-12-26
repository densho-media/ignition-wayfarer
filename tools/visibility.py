"""Conservative visibility lists for the walk and the helm: which ship parts can be seen from each place an eye can reach.

    python3 tools/visibility.py bake    --project <Godot project with generated/> --out <work folder>
    python3 tools/visibility.py test    --project <project> --out <work folder> [--seed N]     fresh viewpoints against the lists
    python3 tools/visibility.py install --project <project> [--lists <file>]                   into generated/, only when they fit
    python3 tools/visibility.py check   --project <project> [--lists <file>]                   exit 1 when missing or out of date

The kept lists are data/visibility/wf_seen_parts.json: a bake takes hours, so the build does not draw them, it only checks them.
The project is the staged play project (`runs/<web run>/play/godot`). tools/visibility_bake.gd draws the real walk scene with every
part in its own colour; this module shares out the work, joins the results, adds what a test still finds and drops the places that
stay unsafe. The game reads the lists with godot/scripts/visibility/seen_parts.gd and draws everything whenever they do not fit.
Standard library only; needs the pinned Godot and xvfb-run.
"""
import argparse
import base64
import contextlib
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
BAKER = Path(__file__).with_name('visibility_bake.gd')
LISTS = 'generated/wf_seen_parts.json'
KEPT = ROOT / 'data/visibility/wf_seen_parts.json'
FORMAT = 1
VOXEL_M = 0.25
NEXT_DOOR = 2
HUB_TUBE = 1
ON_THE_AXIS = (99, 99)
BAKE_PX, TEST_PX, PICTURE_PX = '1024x1024', '1600x900', '1055x487'
OUTSIDE_PX = '1536x1024'
GLB_JSON = 0x4E4F534A
SCENE_PX = '64x64'
MOVED_WITHIN_M = 0.001
FRAMES_WITHOUT_LISTS = ('STATIONARY',)   # trunk, airlock and helm room: views through the turning hubs kept losing whole parts (#351)


def model_digest(glb):
    """SHA-256 over what the ship's GLB draws: placed meshes and materials, without the file's own layout."""
    data = Path(glb).read_bytes()
    length, kind = struct.unpack_from('<II', data, 12)
    if data[:4] != b'glTF' or kind != GLB_JSON:
        raise ValueError(f'{glb}: not a GLB')
    doc = json.loads(data[20:20 + length])
    blob = memoryview(data)[20 + length + 8:]
    views, accessors = doc.get('bufferViews', []), doc.get('accessors', [])

    def content(index):
        a = accessors[index]
        shape = [a['componentType'], a['count'], a['type'], a.get('min'), a.get('max')]
        if 'bufferView' not in a:
            return json.dumps(shape)
        v = views[a['bufferView']]
        start = v.get('byteOffset', 0)
        return json.dumps(shape) + hashlib.sha256(blob[start:start + v['byteLength']]).hexdigest()

    contents = {}
    meshes = []
    for mesh in doc.get('meshes', []):
        text = []
        for p in mesh['primitives']:
            for index in (p['attributes']['POSITION'], p.get('indices')):
                if index is not None and index not in contents:
                    contents[index] = content(index)
            material = doc['materials'][p['material']] if 'material' in p else {}
            text.append([contents[p['attributes']['POSITION']], contents.get(p.get('indices')), material.get('alphaMode'), material.get('doubleSided')])
        meshes.append(text)
    nodes = sorted([n.get('name', ''), n.get('translation'), n.get('rotation'), n.get('scale'), n.get('matrix'), meshes[n['mesh']] if 'mesh' in n else None]
                   for n in doc.get('nodes', []))
    return hashlib.sha256(json.dumps(nodes).encode()).hexdigest()


def scene_record(project, folder, engine=None):
    """What the lists were drawn from: {'model', 'scene', 'moved'}. Read from the running walk scene, so a changed script counts only when it
    places, cuts, hides or moves a ship part differently."""
    project = Path(project)
    out = Path(folder).resolve() / 'scene.json'
    out.unlink(missing_ok=True)
    process = godot(project.resolve(), 'scene', out, SCENE_PX, headless=True, engine=engine)
    if process.wait() or not out.exists() or 'SCRIPT ERROR' in Path(f'{out}.log').read_text(errors='replace'):
        raise RuntimeError(f'scene: Godot failed, see {out}.log')
    found = json.loads(out.read_text())
    fixed = json.dumps([found['model_key'], found['fixed']], sort_keys=True).encode()
    return {'model': model_digest(project / 'generated/wayfarer_docked.glb'), 'scene': hashlib.sha256(fixed).hexdigest(), 'moved': found['moved']}


def differs(baked, now):
    """'' when two scene records show the same ship, otherwise what changed."""
    if not isinstance(baked, dict) or {'model', 'scene', 'moved'} - baked.keys():
        return 'an unknown scene'
    if baked['model'] != now['model']:
        return 'another ship model'
    if baked['scene'] != now['scene']:
        return 'another arrangement of the ship in the walk'
    if [m[0] for m in baked['moved']] != [m[0] for m in now['moved']] or any(
            abs(a - b) > MOVED_WITHIN_M for old, new in zip(baked['moved'], now['moved']) for a, b in zip(old[1], new[1])):
        return 'other movements of doors or rings'
    return ''


def status(lists, now):
    """'' when the lists fit the scene record `now`, otherwise why the game has to draw everything."""
    path = Path(lists)
    if not path.exists():
        return 'no lists'
    try:
        found = json.loads(path.read_text())
    except ValueError:
        return 'damaged lists'
    if not isinstance(found, dict) or found.get('format') != FORMAT:
        return 'lists of another format'
    why = differs(found.get('drawn_from'), now)
    return f'lists of {why}' if why else ''


def install(project, lists, folder, engine=None):
    """Copies fitting lists into the package, without the record of what they were drawn from; returns why they do not fit, and then
    leaves none, so the game draws everything."""
    target = Path(project) / LISTS
    target.unlink(missing_ok=True)
    why = status(lists, scene_record(project, folder, engine))
    if not why:
        target.write_text(json.dumps({k: v for k, v in json.loads(Path(lists).read_text()).items() if k != 'drawn_from'}, separators=(',', ':')) + '\n')
    return why


def godot(project, job, out, px, *extra, headless=False, engine=None):
    engine = str(engine or os.environ.get('WAYFARER_GODOT', '/snap/bin/godot-4'))
    screen = [engine, '--headless'] if headless else ['xvfb-run', '-a', '-s', f'-screen 0 {px}x24', engine]
    command = [*screen, '--path', str(project), '--fixed-fps', '60', '--resolution', px, '--script', str(BAKER),
               '--', '--graphics=high', '--without-lists', f'--job={job}', f'--out={out}', *extra]
    return subprocess.Popen(command, stdout=open(f'{out}.log', 'w'), stderr=subprocess.STDOUT, env={**os.environ, 'LP_NUM_THREADS': '1'})


@contextlib.contextmanager
def without_depth_pass(project):
    """Plain colours gain nothing from drawing every part twice; the engine reads this setting only at its start."""
    override = Path(project) / 'override.cfg'
    if override.exists():
        yield
        return
    override.write_text('[rendering]\n\ndriver/depth_prepass/enable=false\n')
    try:
        yield
    finally:
        override.unlink()


def run(project, job, folder, name, px, workers, *extra):
    with without_depth_pass(project) if job in ('walk', 'outside') else contextlib.nullcontext():
        return run_as_staged(project, job, folder, name, px, workers, *extra)


def run_as_staged(project, job, folder, name, px, workers, *extra):
    outs = [Path(folder).resolve() / f'{name}_{i}.json' for i in range(workers)]
    for out in outs:
        out.unlink(missing_ok=True)
    jobs = [godot(Path(project).resolve(), job, out, px, f'--part={i}', f'--of={workers}', *extra) for i, out in enumerate(outs)]
    for process, out in zip(jobs, outs):
        if process.wait() or not out.exists() or 'SCRIPT ERROR' in Path(f'{out}.log').read_text(errors='replace'):
            raise RuntimeError(f'{job}: Godot failed, see {out}.log')
    return [json.loads(out.read_text()) for out in outs]


def frames_of_parts(manifest):
    closures = manifest['induction']['mechanisms']['closures']
    return [closures[n['closure']]['frame'] if n.get('closure') in closures else n.get('frame', 'STATIONARY') for n in manifest['nodes']]


def spread_round_the_ring(seen, places, frames):
    """A ring turns past the rest of the ship, so what one place of a ring sees out there, every place of that kind sees at another
    time. Places that see nothing outside their own ring stay as they are."""
    kinds = {}
    for name, parts in seen.items():
        own = places[name]['frame']
        if own != 'STATIONARY':
            kinds.setdefault(name.rsplit(' ', 1)[0], []).append((name, {p for p in parts if frames[p] != own}))
    out = {name: set(parts) for name, parts in seen.items()}
    for members in kinds.values():
        beyond = set().union(*(far for _, far in members))
        for name, far in members:
            if far:
                out[name] |= beyond
    return out


def with_neighbours(seen, places):
    """What the places next door see counts here too: a gap one eye looks through is easily missed from the few eyes of one place.
    A ring is closed, its rooms open into its corridor, and its tubes start in the trunk on the ship's axis."""
    def cell(name):
        frame, *rest = name.split(' ')
        if frame == 'STATIONARY':
            return frame, 'ship', tuple(map(int, rest))
        return frame, 'tube' if rest[0] == 'tube' else 'deck', (int(rest[1]),)

    cells = {name: cell(name) for name in seen}
    turn = {frame: max(c[2][0] for c in cells.values() if c[:2] == (frame, 'deck')) + 1 for frame, kind, _ in cells.values() if kind == 'deck'}
    along = {name: (min(v[0] for v in places[name]['voxels']), max(v[0] for v in places[name]['voxels']) + 1) for name in seen}

    def at_the_hub(tube, trunk):
        return cells[tube][1] == 'tube' and cells[tube][2][0] <= HUB_TUBE and cells[trunk][1:] == ('ship', (cells[trunk][2][0], *ON_THE_AXIS)) \
            and along[trunk][1] >= along[tube][0] - NEXT_DOOR and along[trunk][0] <= along[tube][1] + NEXT_DOOR

    def beside(a, b):
        (frame, kind, here), (other_frame, other_kind, there) = cells[a], cells[b]
        if (frame, kind) != (other_frame, other_kind):
            return at_the_hub(a, b) or at_the_hub(b, a)
        steps = [abs(p - q) for p, q in zip(here, there)]
        return all(min(n, turn[frame] - n) <= NEXT_DOOR for n in steps) if kind == 'deck' else all(n <= NEXT_DOOR for n in steps)

    return {name: set().union(*(seen[other] for other in seen if beside(name, other))) for name in seen}


def near(voxels, point, within_m):
    return any(sum(max(abs((v + 0.5) * VOXEL_M - p) - VOXEL_M / 2, 0) ** 2 for v, p in zip(voxel, point)) < within_m ** 2 for voxel in voxels)


def packed(data):
    squeeze = zlib.compressobj(9, zlib.DEFLATED, 15)
    return base64.b64encode(squeeze.compress(data) + squeeze.flush()).decode()


def pack(survey, seen, outside, parts, drawn_from, rejected=()):
    """The lists as the game reads them: one row of bits per list, one grid of list numbers per frame."""
    managed = set(survey['managed'])
    row_bytes = (parts + 7) // 8

    def row(members):
        bits = bytearray(row_bytes)
        for p in members:
            bits[p >> 3] |= 1 << (p & 7)
        return bytes(bits)

    rows = [row(managed), row(outside & managed)]
    number, grids = {}, {}
    for name in sorted(seen):
        if name in rejected:
            continue
        place = survey['places'][name]
        members = seen[name]
        if place['frame'] == 'STATIONARY' and near(place['voxels'], survey['helm_centre_m'], survey['screens_within_m']):
            members = members | outside
        bits = row(members & managed)
        if bits not in rows:
            rows.append(bits)
        number[name] = rows.index(bits)
        grids.setdefault(place['frame'], []).append(name)
    out = []
    for frame, names in sorted(grids.items()):
        voxels = {tuple(v): number[n] for n in names for v in survey['places'][n]['voxels']}
        low = [min(v[i] for v in voxels) for i in range(3)]
        size = [max(v[i] for v in voxels) - low[i] + 1 for i in range(3)]
        cells = bytearray(2 * size[0] * size[1] * size[2])
        for v, n in voxels.items():
            x, y, z = (v[i] - low[i] for i in range(3))
            struct.pack_into('<H', cells, 2 * (x + size[0] * (y + size[1] * z)), n + 1)
        out.append({'frame': frame, 'from': [c * VOXEL_M for c in low], 'size': size, 'voxel_m': VOXEL_M, 'cells': packed(bytes(cells))})
    return {'format': FORMAT, 'drawn_from': drawn_from, 'model_key': survey['model_key'], 'parts': parts, 'lists': len(rows), 'managed_list': 0, 'outside_list': 1,
            'outside_box_m': survey['outside_box_m'], 'places_left_out': sorted(rejected), 'bits': packed(b''.join(rows)), 'grids': out}


class Bake:
    def __init__(self, project, folder, workers, only=''):
        self.only = [f'--only={only}'] if only else []
        self.project, self.folder, self.workers = Path(project), Path(folder), workers
        self.folder.mkdir(parents=True, exist_ok=True)
        self.manifest = json.loads((self.project / 'generated/manifest_docked.json').read_text())
        self.frames = frames_of_parts(self.manifest)
        self.state = self.folder / 'state.json'
        self.drawn_from = scene_record(self.project, self.folder)
        self.lists = self.folder / 'wf_seen_parts.json'

    def first_pass(self, args):
        survey = run(self.project, 'survey', self.folder, 'survey', '256x256', 1)[0]
        walks = run(self.project, 'walk', self.folder, 'walk', BAKE_PX, self.workers, f'--quiet={args.quiet}', f'--least={args.least}', f'--most={args.most}', '--seed=1', *self.only)
        self.survey = survey
        self.seen = {name: {int(p) for p in r['seen']} for w in walks for name, r in w.items()}
        self.eyes = {name: r['eyes'] for w in walks for name, r in w.items()}
        views = run(self.project, 'outside', self.folder, 'outside', OUTSIDE_PX, self.workers, f'--most={args.outside // self.workers}', '--seed=1')
        self.outside = {int(p) for v in views for p in v['seen']}
        self.rejected, self.rounds = set(), []

    def write(self):
        self.rejected |= {name for name, place in self.survey['places'].items() if place['frame'] in FRAMES_WITHOUT_LISTS}
        self.outside &= set(self.survey['managed'])
        seen = spread_round_the_ring(with_neighbours(self.seen, self.survey['places']), self.survey['places'], self.frames)
        spec = pack(self.survey, seen, self.outside, len(self.manifest['nodes']), self.drawn_from, self.rejected)
        self.lists.write_text(json.dumps(spec, separators=(',', ':')) + '\n')
        self.state.write_text(json.dumps({'drawn_from': self.drawn_from, 'survey': self.survey, 'seen': {k: sorted(v) for k, v in self.seen.items()}, 'outside': sorted(self.outside),
                                          'eyes': self.eyes, 'rejected': sorted(self.rejected), 'rounds': self.rounds}))

    def load(self):
        s = json.loads(self.state.read_text())
        why = differs(s.get('drawn_from'), self.drawn_from)
        if why:
            raise ValueError(f'{self.state} holds {why}: bake into a new folder')
        self.survey, self.eyes, self.rounds = s['survey'], s['eyes'], s['rounds']
        self.seen = {k: set(v) for k, v in s['seen'].items()}
        self.outside, self.rejected = set(s['outside']), set(s['rejected'])

    def test(self, seed, eyes, outside_views):
        """Viewpoints no list has seen yet: {place: [[part, pixels, ...]]} and the same for the outside."""
        known = f'--known={self.lists.resolve()}'
        walks = run(self.project, 'walk', self.folder, f'test{seed}', TEST_PX, self.workers, known, f'--least={eyes}', '--quiet=0', f'--most={eyes}', f'--seed={seed}', *self.only)
        views = run(self.project, 'outside', self.folder, f'test{seed}_outside', TEST_PX, self.workers, known, f'--most={outside_views // self.workers}', f'--seed={seed}')
        lost = {}
        for x in (x for w in walks for r in w.values() for x in r['lost']):
            lost.setdefault(x[2], []).append(x)
        beyond = [x for v in views for x in v['lost']]
        worst = max([x[1] for r in lost.values() for x in r] + [x[1] for x in beyond], default=0)
        summary = {'seed': seed, 'walk_views': sum(r['views'] for w in walks for r in w.values()), 'outside_views': sum(v['views'] for v in views),
                   'eyes_from_the_camera': sum(r['from_camera'] for w in walks for r in w.values()),
                   'eyes_drawn_in_full': sum(r['drawn_in_full'] for w in walks for r in w.values()),
                   'places_with_loss': len(lost), 'parts_missing': sum(len({x[0] for x in r}) for r in lost.values()),
                   'pixels_missing': sum(x[1] for r in lost.values() for x in r), 'losses_by_pixels': {n: sum(x[1] >= n for r in lost.values() for x in r) for n in (1, 4, 20, 100, 1000)}, 'views_with_loss': sum(len({tuple(x[3:]) for x in r}) for r in lost.values()),
                   'outside_parts_missing': len({x[0] for x in beyond}), 'outside_pixels_missing': sum(x[1] for x in beyond), 'worst_part_px': worst}
        return lost, beyond, summary

    def extend(self, lost, beyond):
        for name, found in lost.items():
            self.seen[name] |= {x[0] for x in found}
        self.outside |= {x[0] for x in beyond}


def bake(args):
    b = Bake(args.project, args.out, args.workers, args.only)
    if args.resume and b.state.exists():
        b.load()
    else:
        b.first_pass(args)
    b.write()
    late = {}
    for n in range(len(b.rounds), args.rounds):
        lost, beyond, summary = b.test(1000 + n, args.test_eyes, args.test_outside)
        b.rounds.append(summary)
        print(json.dumps(summary), flush=True)
        for name in (name for name, found in lost.items() if any(x[1] >= args.noticed for x in found)):
            late[name] = late.get(name, 0) + (n >= args.rounds - args.settled)
        b.extend(lost, beyond)
        b.write()
    b.rejected |= {name for name, times in late.items() if times > args.forgiven}
    b.write()
    report(b)


def report(b):
    sizes = sorted(len(v) for v in spread_round_the_ring(with_neighbours(b.seen, b.survey['places']), b.survey['places'], b.frames).values())
    print(json.dumps({'places': len(b.seen), 'left_out': sorted(b.rejected), 'parts': len(b.manifest['nodes']), 'managed': len(b.survey['managed']),
                      'per_place': {'least': sizes[0], 'median': sizes[len(sizes) // 2], 'most': sizes[-1]}, 'outside': len(b.outside),
                      'eyes': sum(b.eyes.values()), 'file_bytes': b.lists.stat().st_size}, indent=1))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('command', choices=['bake', 'test', 'install', 'check'])
    p.add_argument('--project', type=Path, required=True)
    p.add_argument('--out', type=Path)
    p.add_argument('--lists', type=Path)
    p.add_argument('--workers', type=int, default=os.cpu_count())
    p.add_argument('--resume', action='store_true', help='go on from <out>/state.json')
    p.add_argument('--leave-out', action='store_true', help='after a test, leave out every place that lost a part')
    p.add_argument('--only', default='', help='a trial with these places alone, e.g. WF.ROTOR.1_room_10,STATIONARY_35_0_0')
    p.add_argument('--least', type=int, default=12, help='eyes per place at least')
    p.add_argument('--quiet', type=int, default=8, help='eyes in a row without a new part that end a place')
    p.add_argument('--most', type=int, default=48)
    p.add_argument('--outside', type=int, default=3000, help='parallel pictures of the whole ship')
    p.add_argument('--rounds', type=int, default=6, help='test and extend this often')
    p.add_argument('--settled', type=int, default=3, help='a place that still loses parts in these last rounds ...')
    p.add_argument('--forgiven', type=int, default=0, help='... more than this often is left out: everything is drawn there')
    p.add_argument('--noticed', type=int, default=1, help='pixels of 1600x900 from which a missing part counts for that; smaller ones are only added')
    p.add_argument('--test-eyes', type=int, default=16)
    p.add_argument('--test-outside', type=int, default=3000)
    p.add_argument('--seed', type=int, default=9000)
    args = p.parse_args(argv)
    if args.command == 'bake':
        bake(args)
    elif args.command == 'test':
        b = Bake(args.project, args.out, args.workers, args.only)
        b.load()
        lost, beyond, summary = b.test(args.seed, args.test_eyes, args.test_outside)
        if args.leave_out:
            b.extend(lost, beyond)
            b.rejected |= set(lost)
            b.rounds.append(summary)
            b.write()
        print(json.dumps({**summary, 'lost': lost, 'outside': beyond}))
        return bool(lost or beyond)
    else:
        lists = args.lists or KEPT
        with tempfile.TemporaryDirectory() as folder:
            why = install(args.project, lists, folder) if args.command == 'install' else status(lists, scene_record(args.project, folder))
        print(why or 'the lists fit')
        return bool(why)
    return 0


if __name__ == '__main__':
    sys.exit(main())
