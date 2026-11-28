#!/usr/bin/env python3
"""Package the setup kit with a content manifest; exclude all legacy runtime data."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".trae/skills/walkie-setup"
SKILL_FILES = (
    "SKILL.md", "scripts/setup.py", "scripts/voxt_install.py", "assets/profiles.json",
    "assets/coding-prompt.txt", "assets/coding-terms.csv",
    "assets/skills/walkie-voice-task/SKILL.md",
    "references/capabilities.md", "references/acceptance.md", "references/clients.md",
)


def payload():
    selected = [ROOT / p for p in (
        "README.md", "README.zh-CN.md", "README.ja.md", "INSTALL_PROMPT.txt", "LICENSE",
        "CONTRIBUTING.md", "CHANGELOG.md", "LOGO.png", "assets/brand/NOTICE.md",
        "assets/brand/icon.svg", "assets/brand/wordmark-light.svg",
        "assets/brand/wordmark-dark.svg", "assets/brand/social-preview.png",
        "docs/setup-preview.md", "docs/setup-preview.zh-CN.md", "docs/setup-preview.ja.md",
        "docs/voxt-setup-gaps.md", "tests/setup/test_setup.py",
        "tests/setup/test_voxt_install.py", "tests/setup/test_distribution.py", "scripts/package_setup.py")]
    selected.extend(SKILL / relative for relative in SKILL_FILES)
    out = {}
    for path in selected:
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError("Bundle input must be a regular project file.")
        out[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    return out


def verify(path):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate archive names.")
        manifest = json.loads(archive.read("manifest.json"))
        expected = manifest["files"]
        if set(names) != set(expected) | {"manifest.json"}:
            raise ValueError("Archive names do not match the manifest.")
        for name, record in expected.items():
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unsafe archive member.")
            content = archive.read(name)
            if len(content) != record["bytes"] or hashlib.sha256(content).hexdigest() != record["sha256"]:
                raise ValueError("Archive content does not match the manifest.")
        return {"archive": str(path), "files": len(expected), "verified": True,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    if not args.verify_only:
        files = payload()
        manifest = {"version": "0.4.0-preview.1", "scope": "public_preview_setup_only",
                    "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                              for name, data in sorted(files.items())}}
        files["manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in sorted(files.items()):
                info = zipfile.ZipInfo(name, (2026, 11, 28, 0, 0, 0))
                info.external_attr = 0o100644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, data)
    print(json.dumps(verify(args.output), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
