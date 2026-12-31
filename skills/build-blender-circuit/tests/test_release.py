# Copyright (c) 2026 Tailai Lihe
# SPDX-License-Identifier: MIT
"""Verify the limited distribution boundary and the runnable six-station example."""
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
sys.path.insert(0, str(ROOT/'scripts'))
import pack
import release_files as manifest
import review_board


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def test_demo_stations(self):
        data = review_board.collect(ROOT/'assets/review-demo.csv')
        self.assertEqual((len(data['rows']),len(data['images'])), (6,15))
        self.assertEqual(len({row['route'] for row in data['rows']}), 3)
        self.assertEqual([r['station'] for r in data['rows'] if 'real' in r['slots']],
                         ['F7907','F9478'])

    def test_inventory_rejects_extra(self):
        for name in manifest.FILES:
            f = self.root/name
            f.parent.mkdir(exist_ok=True, parents=True)
            f.write_text('placeholder')
        self.assertEqual(pack.inventory(self.root), manifest.FILES)
        (self.root/'backup.blend1').write_bytes(b'placeholder')
        with self.assertRaisesRegex(ValueError,'extra'):
            pack.inventory(self.root)

    def test_manifest_skips_no_changes(self):
        self.assertEqual(len(manifest.reviewed_images()), 55)
        for name in [manifest.MANIFEST, *manifest.PLATES]:
            (self.root/name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT/name, self.root/name)
        shutil.copyfile(self.root/'assets/lab/tooth.webp',self.root/'assets/lab/wide.webp')
        with self.assertRaisesRegex(ValueError,'change'):
            manifest.reviewed_images(self.root)

    def test_reject_payload_on_still(self):
        image = manifest.read('assets/lab/wide.webp')
        manifest.webp(image)
        body = image[8:]+b'XMP '+struct.pack('<I', 4)+b'xxxx'
        for bad in (image+b'xx', image[:-1], b'RIFF'+struct.pack('<I',len(body))+body):
            with self.assertRaises(ValueError):
                manifest.webp(bad)

    def test_only_approved_regular_files(self):
        with self.assertRaises(ValueError):
            manifest.read('unknown.txt', self.root)
        source = self.root/'other.md'
        source.write_text('copy')
        try:
            (self.root/'README.md').symlink_to(source)
            (self.root/'SKILL.md').hardlink_to(source)
        except (NotImplementedError, OSError):
            self.skipTest('Links unavailable on this system')
        for name in ('README.md','SKILL.md'):
            with self.assertRaises(ValueError):
                manifest.read(name, self.root)

    def test_extra_material_never_enters_archive(self):
        target = self.root/'unauthorized.zip'
        with self.assertRaises(ValueError):
            pack.archive(target, {**dict.fromkeys(manifest.FILES, b'x'), 'extra':b'x'})
        self.assertFalse(target.exists())

    def test_reject_paths_and_payload_in_text(self):
        for data in (b'/' + b'Users/' + b'example/', b'Q'*300, b'X\x00X',
                     b'12.345678' + b', 123.456789', b'file:' + b'///dev/'):
            with self.assertRaises(ValueError):
                manifest.safe_text('SKILL.md', data)


if __name__ == '__main__':
    unittest.main()
