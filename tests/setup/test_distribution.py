"""Validate the public artifact's language entries, local links and integrity."""
import importlib.util
import re
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("walkie_package", ROOT / "scripts/package_setup.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class DistributionTests(unittest.TestCase):
    def test_public_pages_have_no_missing_local_links_in_the_bundle(self):
        files = package.payload()
        for name, content in files.items():
            if not name.endswith(".md"):
                continue
            text = content.decode()
            links = re.findall(r"\]\(([^)]+)\)", text)
            links += re.findall(r'(?:href|src|srcset)="([^"]+)"', text)
            for link in links:
                if "://" in link or link.startswith("#"):
                    continue
                target = (ROOT / name).parent / link.split("#")[0]
                relative = target.resolve().relative_to(ROOT).as_posix()
                with self.subTest(page=name, link=link):
                    self.assertIn(relative, files)

    def test_language_entries_and_pinned_release_are_consistent(self):
        files = package.payload()
        for name in ("README.md", "README.zh-CN.md", "README.ja.md"):
            text = files[name].decode()
            self.assertIn("v0.4.0-preview.1", text)
            for other in ("README.md", "README.zh-CN.md", "README.ja.md"):
                if other != name:
                    self.assertIn(other, text)
            self.assertIn("wordmark-dark.svg", text)
            self.assertIn("wordmark-light.svg", text)
        self.assertIn("scripts/voxt_install.py", " ".join(files))

    def test_corrupted_archive_is_rejected_by_manifest_verification(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "corrupt.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("manifest.json", '{"files":{"README.md":{"bytes":1,"sha256":"wrong"}}}')
                archive.writestr("README.md", b"x")
            with self.assertRaises(ValueError):
                package.verify(path)
