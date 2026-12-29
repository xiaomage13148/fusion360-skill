import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("release", ROOT / "scripts/build_skill.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def test_windows_checkout_matches_lf_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "fusion360-mcp-cad"
            source.mkdir()
            archive = root / "skill.zip"
            with patch.multiple(release, ROOT=root, SOURCE=source):
                for name in ("SKILL.md", "script.py"):
                    (source / name).write_bytes(b"one\ntwo\n")
                release.build(archive, release.source_files())
                for name in ("SKILL.md", "script.py"):
                    (source / name).write_bytes(b"one\r\ntwo\r\n")
                release.verify(archive, release.source_files())
                (source / "SKILL.md").write_bytes(b"one\r\nchanged\r\n")
                with self.assertRaises(ValueError):
                    release.verify(archive, release.source_files())

    def test_reproducible_archive_matches_source(self):
        files = release.source_files()
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "skill.zip"
            release.build(archive, files)
            release.verify(archive, files)
            first = archive.read_bytes()
            release.build(archive, files)
            self.assertEqual(archive.read_bytes(), first)
            changed = dict(files)
            changed["fusion360-mcp-cad/SKILL.md"] += b"changed"
            with self.assertRaises(ValueError):
                release.verify(archive, changed)
