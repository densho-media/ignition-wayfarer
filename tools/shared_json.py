"""Compact form of the game's large JSON packages: every distinct number, text, list and object is stored once.

`stage(folder)` writes `<name>.shared` beside each package of PACKAGES in the staged project's generated/ folder. The reader is
godot/scripts/shared_json.gd. The JSON stays the authority: the compact file names its source's SHA-256, the reader falls back to the
JSON when the two disagree, and `stage` and `--check` refuse a file that does not unpack to its source.

File: MAGIC line; one JSON header line {source, source_sha256, values_bytes, words, word_bytes}; the distinct plain values as a JSON list;
then `words` little-endian unsigned numbers, for every distinct list or object [kind, length, value numbers...]. A value number counts
the plain values first and then the lists and objects in file order; parts come before what holds them, so the last one is the package.

    python3 tools/shared_json.py <generated folder>            # write
    python3 tools/shared_json.py <generated folder> --check    # verify against the JSON beside them; exit 1 when stale
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

PACKAGES = ('manifest_docked.json', 'wf_sim_rig.json', 'wf_eva_ops.json')
SUFFIX = '.shared'
MAGIC = b'WFSHARED1\n'
LIST, OBJECT = 0, 1


def _exact_float(text):
    if repr(float(text)) != text:
        raise ValueError(f'number {text} would be rewritten as {float(text)!r}')
    return float(text)


def _one_value_per_name(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError('an object names a value twice')
    return out


def _parse(text):
    return json.loads(text, parse_float=_exact_float, object_pairs_hook=_one_value_per_name)


def pack(source_name, source):
    """The compact file's bytes for the JSON bytes `source`. The same source gives the same bytes."""
    plain, plain_numbers = [], {}
    held, held_numbers = [], {}

    def plain_ref(value):
        key = (type(value), repr(value))
        if key not in plain_numbers:
            plain_numbers[key] = len(plain)
            plain.append(value)
        return (False, plain_numbers[key])

    def ref(value):
        if isinstance(value, dict):
            body = (OBJECT, tuple(r for k, v in value.items() for r in (plain_ref(k), ref(v))))
        elif isinstance(value, list):
            body = (LIST, tuple(ref(v) for v in value))
        else:
            return plain_ref(value)
        if body not in held_numbers:
            held_numbers[body] = len(held)
            held.append(body)
        return (True, held_numbers[body])

    if not ref(_parse(source.decode()))[0]:
        raise ValueError(f'{source_name}: the package is not a list or object')
    words = []
    for kind, parts in held:
        words += [kind, len(parts), *(len(plain) + n if is_held else n for is_held, n in parts)]
    word_bytes = 2 if max(words) < 1 << 16 else 4
    values = json.dumps(plain, separators=(',', ':')).encode()
    header = json.dumps({'source': source_name, 'source_sha256': hashlib.sha256(source).hexdigest(), 'values_bytes': len(values),
                         'words': len(words), 'word_bytes': word_bytes}, separators=(',', ':')).encode()
    return MAGIC + header + b'\n' + values + b''.join(w.to_bytes(word_bytes, 'little') for w in words)


def unpack(data):
    """(header, package) of a compact file; raises ValueError when it is damaged."""
    if not data.startswith(MAGIC):
        raise ValueError('not a shared package')
    line, _, body = data[len(MAGIC):].partition(b'\n')
    header = json.loads(line)
    size = header['word_bytes']
    stream = body[header['values_bytes']:]
    if len(stream) != header['words'] * size:
        raise ValueError(f'{header["source"]}: {len(stream)} bytes of words, expected {header["words"] * size}')
    values = json.loads(body[:header['values_bytes']])
    words = [int.from_bytes(stream[i:i + size], 'little') for i in range(0, len(stream), size)]
    at = 0
    while at < len(words):
        kind, length = words[at:at + 2]
        parts = [values[n] for n in words[at + 2:at + 2 + length]]
        values.append(dict(zip(parts[::2], parts[1::2])) if kind == OBJECT else parts)
        at += 2 + length
    return header, values[-1]


def stale(source_path):
    """Why the compact file beside `source_path` may not be shipped, or '' when it holds exactly that package."""
    packed_path = source_path.with_suffix(SUFFIX)
    source = source_path.read_bytes()
    try:
        header, package = unpack(packed_path.read_bytes())
    except (OSError, ValueError, LookupError, TypeError) as e:
        return f'{packed_path.name}: {e}'
    if header['source_sha256'] != hashlib.sha256(source).hexdigest():
        return f'{packed_path.name}: made from another {source_path.name}'
    if json.dumps(package) != json.dumps(_parse(source.decode())):
        return f'{packed_path.name}: content differs from {source_path.name}'
    return ''


def stage(folder):
    """Write and verify the compact file of every package in `folder`; returns {package: {'json': bytes, 'shared': bytes}}."""
    sizes = {}
    for name in PACKAGES:
        source_path = Path(folder) / name
        source = source_path.read_bytes()
        packed = pack(name, source)
        source_path.with_suffix(SUFFIX).write_bytes(packed)
        fault = stale(source_path)
        if fault:
            raise ValueError(fault)
        sizes[name] = {'json': len(source), 'shared': len(packed)}
    return sizes


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.check:
        faults = [f for f in (stale(args.folder / name) for name in PACKAGES) if f]
        print('\n'.join(faults) or 'shared packages match their JSON')
        return 1 if faults else 0
    print(json.dumps(stage(args.folder), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
