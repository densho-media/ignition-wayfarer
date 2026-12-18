"""#122: a repacked resource pack holds exactly its own imported files, readable back unchanged, and the same files give the same
bytes (its content-hash name changes only with its content)."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import godot_pck  # noqa: E402

GODOT_4_7_FORMAT_3 = struct.pack('<6I', godot_pck.MAGIC, 3, 4, 7, 2, 0)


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


if __name__ == '__main__':
    unittest.main()
