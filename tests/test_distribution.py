"""Distribution smoke tests. All installation destinations are temporary."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_demo_data
from package_files import SKILLS, check_name, local_bytes, read_manifest
from release import check_embedded


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "tools/install.py"), *args],
                          capture_output=True, text=True, cwd=ROOT, timeout=60)


class Package(unittest.TestCase):
    def test_path_rules(self):
        for name in ("/index.html", "docs/../index.html", "tools//init.py", "tools/.env",
                     "tools\\index.py", "private.blend", "skills/other/SKILL.md", ".git/config",
                     "practice.mp4", "skills/replay-track-lap/assets/original.mp4"):
            with self.subTest(path=name):
                with self.assertRaises(ValueError):
                    check_name(name)

    def test_wrong_hash(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            local_bytes("LICENSE", "0" * 64)

    def test_target_collision_precedes_copy(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "skills"
            existing = dest / SKILLS[-1]
            existing.mkdir(parents=True)
            sentinel = existing / "SKILL.md"
            sentinel.write_bytes(b"keep")
            result = cli("--dest", dest, "--apply")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(sentinel.read_bytes(), b"keep")
            self.assertEqual(list(dest.iterdir()), [existing])

    def test_preview_and_single_install(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "skill copies"
            args = ("--dest", dest, "--only", SKILLS[0])
            result = cli(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(dest.exists())
            result = cli(*args, "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            wanted = {k[7:] for k in read_manifest() if k.startswith("skills/" + SKILLS[0] + "/")}
            found = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
            self.assertEqual(found, wanted)
            self.assertNotEqual(cli(*args, "--apply").returncode, 0)

    def test_embedded_lab(self):
        files = {name: local_bytes(name, digest) for name, digest in read_manifest().items()
                 if name.startswith("skills/replay-track-lap/")}
        check_embedded(files)
        files["skills/replay-track-lap/scripts/demo.py"] += b"\n"
        with self.assertRaises(ValueError):
            check_embedded(files)

    def test_practice_frames(self):
        text = build_demo_data.build()
        self.assertEqual(text, (ROOT / "web/practice.js").read_text(encoding="utf-8"))
        frames = json.loads(text.split(" = ", 1)[1].rstrip(";\n"))
        self.assertEqual(len(frames), 288)
        self.assertEqual({s[-1] for s in frames}, set(range(1, 8)))
        self.assertEqual([i + 1 for i, row in enumerate(frames) if row[5]], list(range(82, 119)))
        self.assertLess(frames[156][3], 0)
        self.assertGreater(frames[156][4], 0)
        self.assertEqual((frames[201][1], frames[202][1]), (3, 4))

    def test_guide_case_index(self):
        root = ROOT / "skills/replay-track-lap/assets"
        with (root / "shot-list.csv").open(encoding="utf-8", newline="") as f:
            table = list(csv.DictReader(f))
        self.assertEqual(len(table), 33)
        self.assertEqual(int(table[-1]["out"]), 2376)
        self.assertEqual(len(list((root / "stills").glob("*.jpg"))), 39)
        for shot in table:
            for frame in shot["stills"].split():
                self.assertTrue((root / "stills" / f"f{int(frame):04}.jpg").exists())


if __name__ == "__main__":
    unittest.main()
