"""Godot 4 resource packs (PCK format 3, the 4.7 export): read a pack's files and write a pack holding only some of them.

`web_play` splits the Web package into a core pack and content-hashed resource packs (#122, from the #116 study). Godot's pack
export adds the autoload scripts and caches to every pack; `repack` keeps only a pack's own imported files, so its bytes, and the
content-hash name taken from them, change only when that content changes.

Godot stores an imported scene as zstd blocks of 4 kB, too small to find what repeats across a mesh. `repack` stores the same scene
in large Brotli blocks (`with_large_blocks`, #346); the official engine reads the block size and the codec from the file itself.
"""
import hashlib
from pathlib import Path
import struct
import subprocess

MAGIC = 0x43504447
HEADER_BYTES = 112
ALIGN_BYTES = 32
RELATIVE_FILE_BASE = 2
COMPRESSED_SCENE = b'RSCC'
SCENE_BLOCK_BYTES = 1 << 20
BROTLI_QUALITY = 11
PACKING = f'brotli {BROTLI_QUALITY}, blocks of {SCENE_BLOCK_BYTES}'
RECOMPRESS_JS = r"""
const zlib = require('zlib'), { promisify } = require('util'), fs = require('fs');
const ZSTD = 2, BROTLI = 4, HEADER_BYTES = 16, [blockBytes, quality] = process.argv.slice(1).map(Number);
const decoders = { [ZSTD]: zlib.zstdDecompressSync, [BROTLI]: zlib.brotliDecompressSync };

function decompressed(file) {
  const [codec, block, size] = [4, 8, 12].map(at => file.readUInt32LE(at));
  if (!decoders[codec]) throw new Error(`unknown codec ${codec}`);
  const count = Math.floor(size / block) + 1, blocks = [];
  for (let i = 0, at = HEADER_BYTES + 4 * count; i < count; i++) {
    const length = file.readUInt32LE(HEADER_BYTES + 4 * i);
    blocks.push(decoders[codec](file.subarray(at, at + length)));
    at += length;
  }
  const content = Buffer.concat(blocks);
  if (content.length !== size) throw new Error(`${content.length} bytes instead of ${size}`);
  return content;
}

async function compressed(content) {
  const params = { [zlib.constants.BROTLI_PARAM_QUALITY]: quality, [zlib.constants.BROTLI_PARAM_LGWIN]: Math.min(24, Math.ceil(Math.log2(blockBytes))) };
  const starts = Array.from({ length: Math.floor(content.length / blockBytes) + 1 }, (_, i) => i * blockBytes);
  const blocks = await Promise.all(starts.map(at => promisify(zlib.brotliCompress)(content.subarray(at, at + blockBytes), { params })));
  const header = Buffer.alloc(HEADER_BYTES + 4 * blocks.length);
  header.write('RSCC', 'latin1');
  [BROTLI, blockBytes, content.length, ...blocks.map(b => b.length)].forEach((value, i) => header.writeUInt32LE(value, 4 + 4 * i));
  return Buffer.concat([header, ...blocks, Buffer.from('RSCC')]);
}

(async () => {
  const content = decompressed(fs.readFileSync(0));
  const packed = await compressed(content);
  if (!decompressed(packed).equals(content)) throw new Error('the packed scene reads back differently');
  process.stdout.write(packed);
})().catch(e => { console.error(e.message); process.exitCode = 1; });
"""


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


def with_large_blocks(scene, block_bytes=SCENE_BLOCK_BYTES):
    """The compressed scene file `scene` holding the same content in Brotli blocks of `block_bytes`, read back and compared; the
    same content gives the same bytes. Node.js (22.15 or later) has both codecs."""
    packed = subprocess.run(['node', '-e', RECOMPRESS_JS, str(block_bytes), str(BROTLI_QUALITY)], input=scene, capture_output=True)
    if packed.returncode:
        raise ValueError(f'scene not repacked: {packed.stderr.decode().strip()}')
    return packed.stdout


def is_imported_resource(res_path):
    return res_path.startswith('res://.godot/imported/') or res_path.endswith('.import')


def repack(path):
    """Rewrite the exported pack at `path` to hold only its imported resources and their .import remaps, its scenes in large blocks."""
    imported = [f for f in files(path) if is_imported_resource(f[0])]
    write(path, [(name, with_large_blocks(data) if data.startswith(COMPRESSED_SCENE) else data) for name, data in imported], path)
