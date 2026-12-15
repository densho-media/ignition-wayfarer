"""Read the directory of a Godot 4 resource pack (PCK format 2 or 3): path -> (offset, size, md5). Lab code for #116."""
import hashlib
import struct
import sys
from pathlib import Path

MAGIC = 0x43504447


def entries(path):
    data = Path(path).read_bytes()
    magic, version, _, _, _, flags, file_base = struct.unpack_from('<6IQ', data, 0)
    if magic != MAGIC:
        raise ValueError(f'{path}: not a Godot pack')
    at = 32
    if version >= 3:
        directory_offset = struct.unpack_from('<Q', data, at)[0]
        at = directory_offset
    else:
        at += 16 * 4
    if version >= 3:
        pass
    count = struct.unpack_from('<I', data, at)[0]
    at += 4
    files = {}
    for _ in range(count):
        n = struct.unpack_from('<I', data, at)[0]
        at += 4
        name = data[at:at + n].rstrip(b'\0').decode()
        at += n
        offset, size = struct.unpack_from('<QQ', data, at)
        at += 16
        md5 = data[at:at + 16].hex()
        at += 16
        at += 4 if version >= 2 else 0
        start = offset + (file_base if version >= 3 else 0)
        body = data[start:start + size]
        if hashlib.md5(body).hexdigest() != md5:
            raise ValueError(f'{path}: {name} md5 mismatch')
        files[name if name.startswith('res://') else 'res://' + name] = {'size': size, 'md5': md5}
    return {'version': version, 'flags': flags, 'files': files}


if __name__ == '__main__':
    for p in sys.argv[1:]:
        e = entries(p)
        print(p, 'format', e['version'], len(e['files']), 'files', sum(f['size'] for f in e['files'].values()), 'bytes')
        for name, f in sorted(e['files'].items(), key=lambda kv: -kv[1]['size'])[:15]:
            print(f"  {f['size']:>12,}  {name}")


def payload(path, keep):
    """The files of a pack whose res:// path satisfies keep(path), as [(path, bytes)] in path order."""
    data = Path(path).read_bytes()
    version, flags, file_base = struct.unpack_from('<IIIIIQ', data, 4)[0], *struct.unpack_from('<IQ', data, 20)
    if version < 3:
        raise ValueError(f'{path}: format {version} not supported for repacking')
    at = struct.unpack_from('<Q', data, 32)[0]
    count = struct.unpack_from('<I', data, at)[0]
    at += 4
    out = []
    for _ in range(count):
        n = struct.unpack_from('<I', data, at)[0]
        at += 4
        name = data[at:at + n].rstrip(b'\0').decode()
        at += n
        offset, size = struct.unpack_from('<QQ', data, at)
        at += 36
        full = name if name.startswith('res://') else 'res://' + name
        if keep(full):
            start = offset + (file_base if flags & 2 else 0)
            out.append((full, data[start:start + size]))
    return sorted(out)


def write(path, files, like):
    """Write a pack holding only `files` ([(res:// path, bytes)]), with the header fields of the pack `like` (format 3+, relative file
    base). Deterministic: the same files give the same bytes."""
    head = Path(like).read_bytes()[:40]
    magic, version, major, minor, patch, flags = struct.unpack_from('<6I', head, 0)
    align = 32
    file_base = 112
    body = bytearray()
    directory = bytearray(struct.pack('<I', len(files)))
    for name, data in files:
        pad = (-len(body)) % align
        body += b'\0' * pad
        stored = name[len('res://'):].encode()
        stored += b'\0' * ((-len(stored)) % 4)
        directory += struct.pack('<I', len(stored)) + stored
        directory += struct.pack('<QQ', len(body), len(data)) + hashlib.md5(data).digest() + struct.pack('<I', 0)
        body += data
    body += b'\0' * ((-len(body)) % align)
    directory_offset = file_base + len(body)
    header = struct.pack('<6IQQ', magic, version, major, minor, patch, flags | 2, file_base, directory_offset)
    header += b'\0' * (file_base - len(header))
    Path(path).write_bytes(header + body + directory)
