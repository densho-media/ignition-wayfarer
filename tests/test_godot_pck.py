"""#122: a repacked resource pack holds exactly its own imported files, readable back unchanged, and the same files give the same
bytes (its content-hash name changes only with its content). #346: a scene in large blocks holds the same content, and a pack's name
changes with the way it is packed."""
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import godot_pck  # noqa: E402
import web_play  # noqa: E402

GODOT_4_7_FORMAT_3 = struct.pack('<6I', godot_pck.MAGIC, 3, 4, 7, 2, 0)
GODOT_BLOCK_BYTES = 4096
GODOT_SAVES_ZSTD_JS = """
const zlib = require('zlib'), content = require('fs').readFileSync(0), blockBytes = %d, blocks = [];
for (let i = 0; i <= Math.floor(content.length / blockBytes); i++) blocks.push(zlib.zstdCompressSync(content.subarray(i * blockBytes, (i + 1) * blockBytes)));
const words = [2, blockBytes, content.length, ...blocks.map(b => b.length)], header = Buffer.alloc(4 * words.length);
words.forEach((word, i) => header.writeUInt32LE(word, 4 * i));
process.stdout.write(Buffer.concat([Buffer.from('RSCC'), header, ...blocks, Buffer.from('RSCC')]));
""" % GODOT_BLOCK_BYTES
READ_BROTLI_JS = "process.stdout.write(require('zlib').brotliDecompressSync(require('fs').readFileSync(0)));"


def node(script, data):
    return subprocess.run(['node', '-e', script], input=data, capture_output=True, check=True).stdout


def saved_by_godot(content):
    return node(GODOT_SAVES_ZSTD_JS, content)


def read_like_the_engine(scene):
    """FileAccessCompressed: magic, codec, block size, content size, floor(content / block) + 1 block lengths, blocks."""
    magic, codec, block, size = struct.unpack_from('<4s3I', scene)
    lengths = struct.unpack_from(f'<{size // block + 1}I', scene, 16)
    at, blocks = 16 + 4 * len(lengths), []
    for length in lengths:
        blocks.append(node(READ_BROTLI_JS, scene[at:at + length]))
        at += length
    return magic, codec, [len(b) for b in blocks], b''.join(blocks), scene[at:]


class RepackTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.like = self.dir / 'like.pck'
        self.like.write_bytes(GODOT_4_7_FORMAT_3 + b'\0' * 64)

    def pack(self, name, contents):
        path = self.dir / name
        godot_pck.write(path, contents, self.like)
        return path

    def test_repack_keeps_only_imported_resources(self):
        imported = [('res://.godot/imported/ship.scn', b'\x01' * 1001), ('res://generated/ship.glb.import', b'[remap]\n')]
        exported = imported + [('res://scripts/session.gdc', b'code'), ('res://project.binary', b'settings')]
        path = self.pack('exported.pck', exported)
        godot_pck.repack(path)
        self.assertEqual(godot_pck.files(path), sorted(imported))

    def test_same_files_same_bytes(self):
        contents = [('res://b.import', b'2'), ('res://.godot/imported/a.res', b'1' * 77)]
        first = self.pack('first.pck', contents)
        second = self.pack('second.pck', list(reversed(contents)))
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_checksum_mismatch_is_refused(self):
        path = self.pack('broken.pck', [('res://.godot/imported/a.res', b'abcdef')])
        data = bytearray(path.read_bytes())
        data[godot_pck.HEADER_BYTES] ^= 0xFF
        path.write_bytes(bytes(data))
        with self.assertRaises(ValueError):
            godot_pck.files(path)

    def test_large_blocks_hold_the_same_content(self):
        block = 8192
        for size in (100, block, 2 * block + 5):
            content = bytes(i * i % 251 for i in range(size))
            packed = godot_pck.with_large_blocks(saved_by_godot(content), block)
            self.assertEqual(read_like_the_engine(packed),
                             (b'RSCC', 4, [block] * (size // block) + [size % block], content, b'RSCC'))
            self.assertEqual(godot_pck.with_large_blocks(packed, block), packed)

    def test_repack_shrinks_scenes_and_leaves_other_files(self):
        mesh = bytes(i * i % 251 for i in range(5 * GODOT_BLOCK_BYTES))
        picture = ('res://.godot/imported/skin.ctex', b'GST2' + b'\x07' * 99)
        scene = 'res://.godot/imported/ship.scn'
        path = self.pack('exported.pck', [picture, (scene, saved_by_godot(mesh * 20))])
        before = path.stat().st_size
        godot_pck.repack(path)
        packed = dict(godot_pck.files(path))
        self.assertEqual(packed[picture[0]], picture[1])
        self.assertEqual(read_like_the_engine(packed[scene])[3], mesh * 20)
        self.assertLess(path.stat().st_size, before / 4)

    def test_damaged_scene_is_refused(self):
        damaged = bytearray(saved_by_godot(b'abc' * 5000))
        damaged[-12:-4] = b'\xff' * 8
        with self.assertRaises(ValueError):
            godot_pck.with_large_blocks(bytes(damaged))

    def test_the_way_of_packing_is_part_of_the_name(self):
        (self.dir / 'ship.glb').write_bytes(b'ship')
        (self.dir / 'ship.glb.import').write_text('[remap]\n')
        key = lambda: web_play.pack_input_key(self.dir, ['res://ship.glb'], {'version': '4.7.2'})
        today = key()
        self.assertEqual(key(), today)
        with mock.patch.object(godot_pck, 'PACKING', 'another way'):
            self.assertNotEqual(key(), today)


if __name__ == '__main__':
    unittest.main()
