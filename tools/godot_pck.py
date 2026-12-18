"""Godot 4 resource packs (PCK format 3, the 4.7 export): read a pack's files and write a pack holding only some of them.

`web_play` splits the Web package into a core pack and content-hashed resource packs (#122, from the #116 study). Godot's pack
export adds the autoload scripts and caches to every pack; `repack` keeps only a pack's own imported files, so its bytes, and the
content-hash name taken from them, change only when that content changes.
"""
import hashlib
from pathlib import Path
import struct

MAGIC = 0x43504447
HEADER_BYTES = 112
ALIGN_BYTES = 32
RELATIVE_FILE_BASE = 2


def files(path):
    """[(res:// path, bytes)] of every file in the pack, in path order; raises on a checksum mismatch."""
    data = Path(path).read_bytes()
    magic, version, _, _, _, flags, file_base, directory_offset = struct.unpack_from('<6IQQ', data, 0)
    if magic != MAGIC or version < 3:
        raise ValueError(f'{path}: not a Godot format 3 pack')
    at = directory_offset
    count = struct.unpack_from('<I', data, at)[0]
    at += 4
    out = []
    for _ in range(count):
        length = struct.unpack_from('<I', data, at)[0]
        at += 4
        name = data[at:at + length].rstrip(b'\0').decode()
        at += length
        offset, size = struct.unpack_from('<QQ', data, at)
        md5 = data[at + 16:at + 32]
        at += 36
        start = offset + (file_base if flags & RELATIVE_FILE_BASE else 0)
        body = data[start:start + size]
        if hashlib.md5(body).digest() != md5:
            raise ValueError(f'{path}: {name} checksum mismatch')
        out.append((name if name.startswith('res://') else 'res://' + name, body))
    return sorted(out)


def write(path, contents, like):
    """A pack holding exactly `contents` ([(res:// path, bytes)]) with the engine version fields of the pack `like`. The same
    contents give the same bytes."""
    magic, version, major, minor, patch, flags = struct.unpack_from('<6I', Path(like).read_bytes(), 0)
    body = bytearray()
    directory = bytearray(struct.pack('<I', len(contents)))
    for name, data in sorted(contents):
        body += b'\0' * ((-len(body)) % ALIGN_BYTES)
        stored = name[len('res://'):].encode()
        stored += b'\0' * ((-len(stored)) % 4)
        directory += struct.pack('<I', len(stored)) + stored
        directory += struct.pack('<QQ', len(body), len(data)) + hashlib.md5(data).digest() + struct.pack('<I', 0)
        body += data
    body += b'\0' * ((-len(body)) % ALIGN_BYTES)
    header = struct.pack('<6IQQ', magic, version, major, minor, patch, flags | RELATIVE_FILE_BASE, HEADER_BYTES, HEADER_BYTES + len(body))
    Path(path).write_bytes(header + b'\0' * (HEADER_BYTES - len(header)) + body + directory)


def is_imported_resource(res_path):
    return res_path.startswith('res://.godot/imported/') or res_path.endswith('.import')


def repack(path):
    """Rewrite the exported pack at `path` to hold only its imported resources and their .import remaps."""
    write(path, [f for f in files(path) if is_imported_resource(f[0])], path)
