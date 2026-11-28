#!/usr/bin/env python3
"""Install a pinned, signed official Voxt release; never replace an existing app."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import plistlib
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

RELEASE = {
    "version": "2.1.4",
    "bundle_id": "dev.hehehai.voxtnew",
    "team_id": "RY2TQTYSKQ",
    "url": "https://github.com/sgl-project/sglang-omni/releases/download/voxt-v2.1.4/Voxt-2.1.4-macOS.zip",
    "bytes": 65259436,
    "sha256": "4c1d343e444ea9caa2d1dd9c60fc16c5afb4d3e8a199a0c9906ddd7b51943422",
}


class InstallError(Exception):
    pass


def absolute(path):
    original = Path(path).expanduser()
    if not original.is_absolute():
        raise InstallError("Use an absolute installation path.")
    for part in (original, *original.parents):
        if part.is_symlink():
            raise InstallError("Installation path contains a symlink.")
    return Path(os.path.abspath(original))


def metadata(path):
    try:
        info = plistlib.loads((path / "Contents/Info.plist").read_bytes())
        return {"bundle_id": info.get("CFBundleIdentifier"),
                "version": info.get("CFBundleShortVersionString"),
                "executable": info.get("CFBundleExecutable")}
    except (OSError, ValueError, AttributeError):
        return None


def plan(destination):
    destination = absolute(destination)
    if destination.name != "Voxt.app":
        raise InstallError("Use an absolute destination ending in Voxt.app.")
    existing = metadata(destination) if destination.exists() else None
    if destination.exists() and (not existing or existing["bundle_id"] != RELEASE["bundle_id"]):
        raise InstallError("Destination already exists and is not Voxt; refusing replacement.")
    value = {"destination": str(destination), "release": RELEASE,
             "action": "reuse_existing" if existing else "install_official",
             "existing": existing,
             "pending": ["Launch Voxt normally; complete its permission and model setup.",
                         "Return to Walkie setup only after Voxt initializes its settings.",
                         "Physical Fn and speech acceptance must be performed by the user."]}
    value["id"] = hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()
    return value


def command(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise InstallError("Required macOS verification command failed.") from exc
    if result.returncode:
        raise InstallError("macOS verification rejected the app; nothing installed.")
    return result.stdout + result.stderr


def verify_archive(path):
    if path.stat().st_size != RELEASE["bytes"]:
        raise InstallError("Official archive size does not match the pinned release.")
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    if sha.hexdigest() != RELEASE["sha256"]:
        raise InstallError("Official archive checksum does not match the pinned release.")
    with zipfile.ZipFile(path) as archive:
        seen = set()
        total = 0
        for item in archive.infolist():
            relative = PurePosixPath(item.filename)
            if (relative.is_absolute() or ".." in relative.parts or
                    "\\" in item.filename or not relative.parts or
                    relative.parts[0] not in ("Voxt.app", "__MACOSX") or
                    item.filename in seen):
                raise InstallError("Unsafe or duplicate official archive member.")
            seen.add(item.filename)
            total += item.file_size
            if total > 1024 * 1024 * 1024:
                raise InstallError("Official archive expands beyond its size budget.")
            mode = item.external_attr >> 16
            if stat.S_ISLNK(mode):
                target = archive.read(item).decode("utf-8")
                if PurePosixPath(target).is_absolute() or "\\" in target:
                    raise InstallError("Unsafe absolute archive symlink.")
                resolved = os.path.normpath(str(relative.parent / target))
                if resolved.split("/")[0] != relative.parts[0]:
                    raise InstallError("Archive symlink escapes its app.")


def download(path):
    request = urllib.request.Request(RELEASE["url"], headers={"User-Agent": "Agent-Walkie-Setup"})
    with urllib.request.urlopen(request, timeout=30) as response, path.open("xb") as stream:
        if not response.geturl().startswith("https://"):
            raise InstallError("Official download redirected away from HTTPS.")
        count = 0
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            count += len(chunk)
            if count > RELEASE["bytes"]:
                raise InstallError("Download exceeded the pinned release size.")
            stream.write(chunk)


def verify_app(app):
    info = metadata(app)
    if info != {"bundle_id": RELEASE["bundle_id"], "version": RELEASE["version"], "executable": "Voxt"}:
        raise InstallError("Official app metadata does not match the pinned release.")
    command(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)])
    signature = command(["/usr/bin/codesign", "-dv", "--verbose=4", str(app)])
    if ("TeamIdentifier=" + RELEASE["team_id"]) not in signature.splitlines():
        raise InstallError("Official app signing team does not match the pinned release.")
    command(["/usr/sbin/spctl", "--assess", "--type", "execute", str(app)])


def publish_exclusive(source, destination):
    # macOS RENAME_EXCL prevents even an empty concurrent destination being replaced.
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renamex_np
    rename.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(os.fsencode(source), os.fsencode(destination), 4):
        raise InstallError("Destination changed or installation could not be published; no replacement performed.")


def apply(value, approved, archive=None):
    if platform.system() != "Darwin":
        raise InstallError("Official Voxt app installation requires macOS.")
    current = plan(value["destination"])
    if value != current or approved != current["id"]:
        raise InstallError("Installation plan is stale, modified or not approved.")
    if current["action"] == "reuse_existing":
        return {"status": "existing_app_preserved", "destination": current["destination"],
                "existing": current["existing"], "pending": current["pending"]}
    destination = absolute(current["destination"])
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".walkie-voxt-", dir=destination.parent) as temp:
        root = Path(temp)
        package = root / "official.zip"
        if archive:
            source = absolute(archive)
            if not source.is_file():
                raise InstallError("Cached official archive is not a regular file.")
            shutil.copyfile(source, package)
        else:
            download(package)
        verify_archive(package)
        expanded = root / "expanded"
        command(["/usr/bin/ditto", "-x", "-k", str(package), str(expanded)])
        app = expanded / "Voxt.app"
        # Preserve Gatekeeper's normal first-launch check for CLI downloads too.
        quarantine = f"0083;{int(time.time()):x};Agent Walkie;"
        command(["/usr/bin/xattr", "-w", "com.apple.quarantine", quarantine, str(app)])
        verify_app(app)
        absolute(destination)
        publish_exclusive(app, destination)
    return {"status": "official_app_installed_not_initialized",
            "destination": str(destination), "release": RELEASE,
            "quarantine": "enabled", "pending": current["pending"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--destination", default=str(Path.home() / "Applications/Voxt.app"))
    p.add_argument("--output", required=True)
    p = sub.add_parser("apply")
    p.add_argument("--plan", required=True)
    p.add_argument("--approve", required=True)
    p.add_argument("--archive", help="Optional cached copy; pinned checksum and all signature checks still apply.")
    sub.add_parser("models")
    args = parser.parse_args()
    try:
        if args.command == "plan":
            value = plan(args.destination)
            output = absolute(args.output)
            if output.exists():
                raise InstallError("Plan output already exists; choose a new filename.")
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("x") as stream:
                os.chmod(output, 0o600)
                json.dump(value, stream, indent=2)
                stream.write("\n")
        elif args.command == "apply":
            value = json.loads(absolute(args.plan).read_text())
            value = apply(value, args.approve, args.archive)
        else:
            if platform.system() != "Darwin":
                raise InstallError("Voxt Models UI requires macOS.")
            command(["/usr/bin/open", "voxtnew://models"])
            value = {"status": "models_ui_requested_not_verified",
                     "pending": ["Select or download the recommended ASR in Voxt, then test actual speech."]}
        print(json.dumps(value, indent=2))
        return 0
    except (InstallError, OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        message = str(exc) if isinstance(exc, InstallError) else "Official installation failed; inspect the step without exposing private data."
        print(json.dumps({"error": message}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
