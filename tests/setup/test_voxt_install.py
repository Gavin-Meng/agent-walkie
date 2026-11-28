"""Installer failure checks; no network, real app or real configuration writes."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import plistlib
import platform
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPT = Path(__file__).resolve().parents[2] / ".trae/skills/walkie-setup/scripts/voxt_install.py"
spec = importlib.util.spec_from_file_location("walkie_voxt_install", SCRIPT)
install = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.destination = self.root / "Applications/Voxt.app"
        self.archive = self.root / "official.zip"

    def archive_fixture(self, members=None):
        with zipfile.ZipFile(self.archive, "w") as archive:
            for name, content in (members or {"Voxt.app/Contents/Info.plist": b"fixture"}).items():
                archive.writestr(name, content)
        release = dict(install.RELEASE, bytes=self.archive.stat().st_size,
                       sha256=hashlib.sha256(self.archive.read_bytes()).hexdigest())
        return patch.object(install, "RELEASE", release)

    def test_wrong_size_and_checksum_reject_archive(self):
        self.archive.write_bytes(b"untrusted")
        with self.assertRaises(install.InstallError):
            install.verify_archive(self.archive)
        with patch.dict(install.RELEASE, bytes=9), self.assertRaises(install.InstallError):
            install.verify_archive(self.archive)

    def test_archive_paths_cannot_escape(self):
        for name in ("../outside", "/outside", "Voxt.app/../../outside", "Other.app/file", "Voxt.app\\escape"):
            with self.subTest(name=name), self.archive_fixture({name: b"x"}):
                with self.assertRaises(install.InstallError):
                    install.verify_archive(self.archive)

    def test_valid_archive_is_checked_without_extracting(self):
        with self.archive_fixture():
            install.verify_archive(self.archive)
        self.assertFalse(self.destination.exists())

    def test_plan_reuses_existing_app_without_downloading_or_upgrading(self):
        contents = self.destination / "Contents"
        contents.mkdir(parents=True)
        (contents / "Info.plist").write_bytes(plistlib.dumps({
            "CFBundleIdentifier": install.RELEASE["bundle_id"], "CFBundleShortVersionString": "1.9"}))
        value = install.plan(self.destination)
        with patch.object(install.platform, "system", return_value="Darwin"), \
                patch.object(install, "download") as download:
            result = install.apply(value, value["id"])
        download.assert_not_called()
        self.assertEqual(result["status"], "existing_app_preserved")
        self.assertEqual(install.metadata(self.destination)["version"], "1.9")

    def test_destination_collision_and_symlinks_are_rejected(self):
        self.destination.mkdir(parents=True)
        with self.assertRaises(install.InstallError):
            install.plan(self.destination)
        alias = self.root / "alias"
        alias.symlink_to(self.destination.parent, target_is_directory=True)
        with self.assertRaises(install.InstallError):
            install.plan(alias / "Voxt.app")
        with self.assertRaises(install.InstallError):
            install.plan(alias / ".." / "Voxt.app")
        with self.assertRaises(install.InstallError):
            install.plan("relative/Voxt.app")

    def test_modified_stale_or_wrong_approval_plans_are_rejected(self):
        value = install.plan(self.destination)
        with patch.object(install.platform, "system", return_value="Darwin"):
            for key, changed in (("action", "reuse_existing"), ("pending", []), ("release", {})):
                altered = copy.deepcopy(value)
                altered[key] = changed
                with self.subTest(key=key), self.assertRaises(install.InstallError):
                    install.apply(altered, value["id"])
            with self.assertRaises(install.InstallError):
                install.apply(value, "not-approved")
            self.destination.mkdir(parents=True)
            with self.assertRaises(install.InstallError):
                install.apply(value, value["id"])

    def test_non_macos_cannot_install(self):
        value = install.plan(self.destination)
        with patch.object(install.platform, "system", return_value="Linux"), self.assertRaises(install.InstallError):
            install.apply(value, value["id"])

    def test_failed_verification_leaves_no_destination_or_staging_app(self):
        value = install.plan(self.destination)
        with patch.object(install.platform, "system", return_value="Darwin"), \
                patch.object(install, "download", side_effect=lambda path: path.write_bytes(b"bad")), \
                self.assertRaises(install.InstallError):
            install.apply(value, value["id"])
        self.assertFalse(self.destination.exists())
        self.assertEqual(list(self.destination.parent.iterdir()), [])

    def test_wrong_signing_team_or_gatekeeper_rejection_blocks_app(self):
        contents = self.root / "Voxt.app/Contents"
        contents.mkdir(parents=True)
        (contents / "Info.plist").write_bytes(plistlib.dumps({
            "CFBundleIdentifier": install.RELEASE["bundle_id"],
            "CFBundleShortVersionString": install.RELEASE["version"], "CFBundleExecutable": "Voxt"}))
        for outputs in (["", "TeamIdentifier=OTHER"], ["", "TeamIdentifier=RY2TQTYSKQ", install.InstallError("rejected")]):
            with self.subTest(outputs=outputs), patch.object(install, "command", side_effect=outputs):
                with self.assertRaises(install.InstallError):
                    install.verify_app(contents.parent)

    @unittest.skipUnless(platform.system() == "Darwin", "macOS exclusive app publication")
    def test_publication_never_replaces_even_an_empty_concurrent_destination(self):
        source = self.root / "staged.app"
        source.mkdir()
        (source / "original").write_text("new official app")
        self.destination.mkdir(parents=True)
        with self.assertRaises(install.InstallError):
            install.publish_exclusive(source, self.destination)
        self.assertTrue((source / "original").exists())
        self.assertEqual(list(self.destination.iterdir()), [])
        self.destination.rmdir()
        install.publish_exclusive(source, self.destination)
        self.assertEqual((self.destination / "original").read_text(), "new official app")


if __name__ == "__main__":
    unittest.main()
