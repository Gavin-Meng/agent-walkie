#!/usr/bin/env python3
"""Voxt setup and recovery; Python standard library only, no daily service."""
from __future__ import annotations

import argparse
import base64
import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unicodedata
import uuid

VERSION = "0.4.0-preview.1"
RECEIPT_VERSION = 2
UNCHECKED = object()
ROOT = Path(__file__).resolve().parents[1]
CODEX = "com.openai.codex"
VOXT = "dev.hehehai.voxtnew"
GROUP = "walkie.coding.v1"
KEYS = ("settings:app", "appctx:rules")
CLIENTS = ("codex", "claude", "kimi", "opencode", "gemini", "deepseek")
NATIVE_AGENTS = {
    "codex": (".agents/skills", ".agents/skills"),
    "claude": (".claude/skills", ".claude/skills"),
    "kimi": (".agents/skills", ".agents/skills"),
    "opencode": (".opencode/skills", ".config/opencode/skills"),
    "gemini": (".agents/skills", ".agents/skills"),
}
BUNDLE_PATHS = (
    "SKILL.md", "scripts/setup.py", "scripts/voxt_install.py", "assets/profiles.json",
    "assets/coding-prompt.txt", "assets/coding-terms.csv",
    "assets/voice-task.md",
    "references/capabilities.md", "references/acceptance.md", "references/clients.md",
)


class SetupError(Exception):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value):
    data = value if isinstance(value, bytes) else canonical(value).encode()
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise SetupError("Duplicate JSON key; refusing ambiguous configuration.")
        out[key] = value
    return out


def parse_json(data):
    try:
        return json.loads(data, object_pairs_hook=unique_object)
    except (ValueError, TypeError) as exc:
        raise SetupError("Invalid JSON configuration.") from exc


def read_json(path):
    return parse_json(path.read_bytes())


def safe_path(path):
    path = Path(path).expanduser()
    if not path.is_absolute():
        raise SetupError("Use an absolute filesystem path.")
    for item in (path, *path.parents):
        if item.is_symlink():
            raise SetupError("A managed path contains a symlink; refusing to follow it.")
    # Resolve lexical and case aliases without accepting symlink components.
    normalized = Path(os.path.abspath(path))
    current = Path(normalized.anchor)
    for part in normalized.parts[1:]:
        candidate = current / part
        if candidate.exists():
            names = os.listdir(current)
            if part not in names:
                info = candidate.stat()
                actual = None
                for name in names:
                    if unicodedata.normalize("NFC", name).casefold() != unicodedata.normalize("NFC", part).casefold():
                        continue
                    try:
                        match = (current / name).lstat()
                    except FileNotFoundError:
                        continue
                    if (match.st_dev, match.st_ino) == (info.st_dev, info.st_ino):
                        actual = name
                        break
                if actual is None:
                    raise SetupError("Cannot determine a managed path's filesystem spelling.")
                candidate = current / actual
        current = candidate
    return current


def file_hash(path):
    safe_path(path)
    if path.exists() and not path.is_file():
        raise SetupError("A managed destination is not a regular file.")
    return digest(path.read_bytes()) if path.exists() else None


def file_identity(path):
    safe_path(path)
    if not path.exists():
        return None
    info = path.stat()
    return {"device": info.st_dev, "inode": info.st_ino}


def atomic_write(path, data, mode=0o600, expected_hash=UNCHECKED, before_replace=None,
                 expected_identity=UNCHECKED):
    safe_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".walkie-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if expected_hash is not UNCHECKED and file_hash(path) != expected_hash:
            raise SetupError("A skill changed before replacement; refusing overwrite.")
        if before_replace:
            before_replace(Path(tmp))
        if expected_hash is not UNCHECKED and file_hash(path) != expected_hash:
            raise SetupError("A skill changed before replacement; refusing overwrite.")
        if expected_identity is not UNCHECKED and file_identity(path) != expected_identity:
            raise SetupError("An owned skill was replaced during recovery; refusing overwrite.")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save_json(path, value):
    atomic_write(path, (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def run_readonly(args):
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=10)
        return result.stdout if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def voxt_running():
    text = run_readonly(["ps", "-axo", "comm="])
    if text is None:
        return None  # Never treat failed process detection as a stopped app.
    return any(Path(line.strip()).name.lower() in ("voxt", "voxtnew")
               or "/voxt.app/contents/macos/" in line.lower()
               for line in text.splitlines())


def app_info(path):
    try:
        info = plistlib.loads((path / "Contents/Info.plist").read_bytes())
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None
    if not isinstance(info, dict):
        return None
    return {"path": str(path), "bundle_id": info.get("CFBundleIdentifier"),
            "name": info.get("CFBundleName"), "version": info.get("CFBundleShortVersionString")}


def discover_apps(home, extra):
    candidates = []
    for parent in (Path("/Applications"), home / "Applications"):
        if parent.is_dir():
            candidates.extend(parent.glob("*.app"))
            candidates.extend(parent.glob("*/*.app"))
    candidates.extend(Path(p) for p in extra if p)
    found = {}
    for path in sorted(set(candidates)):
        info = app_info(path)
        if info and info["bundle_id"]:
            found.setdefault(info["bundle_id"], info)
    # Explicit choices take precedence; the bundle identity must still match.
    for path in extra:
        if path:
            info = app_info(Path(path))
            if not info:
                raise SetupError("Explicit application path has no readable metadata.")
            found[info["bundle_id"]] = info
    return found


def database_path(home):
    root = home / "Library/Application Support/VoxtNew"
    location = root / "location.json"
    if location.exists():
        safe_path(location)
        value = read_json(location)
        if not isinstance(value, dict) or not isinstance(value.get("dir"), str):
            raise SetupError("Voxt location.json must contain an absolute directory.")
        root = safe_path(value["dir"])
    return safe_path(root / "voxtnew.db")


def stopped_snapshot_state(path):
    if voxt_running() is not False:
        raise SetupError("A read-only snapshot requires Voxt to be fully stopped.")
    for suffix in ("-wal", "-shm", "-journal"):
        if safe_path(Path(str(path) + suffix)).exists():
            raise SetupError("A read-only snapshot cannot ignore a live database journal.")
    info = path.stat()
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


class SnapshotConnection(sqlite3.Connection):
    def check_snapshot(self):
        if stopped_snapshot_state(self.snapshot_path) != self.snapshot_state:
            raise SetupError("Voxt database changed during the read-only snapshot.")


def connect(path, writable=False):
    if not safe_path(path).is_file():
        raise SetupError("Voxt database is missing; launch and initialize Voxt first.")
    for suffix in ("-wal", "-shm"):
        safe_path(Path(str(path) + suffix))
    db = None
    try:
        db = sqlite3.connect(path.as_uri() + ("?mode=rw" if writable else "?mode=ro"), timeout=2, uri=True)
        db.execute("PRAGMA busy_timeout=2000")
        columns = {r[1] for r in db.execute("PRAGMA table_info(documents)")}
    except sqlite3.OperationalError as exc:
        if db:
            db.close()
        if writable or str(exc) != "unable to open database file":
            raise
        # A cleanly closed WAL database can lack auxiliary files. Some SQLite
        # builds refuse mode=ro in that state. Never use immutable for live WAL.
        state = stopped_snapshot_state(path)
        db = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", timeout=2, uri=True,
                             factory=SnapshotConnection)
        db.snapshot_path, db.snapshot_state = path, state
        try:
            columns = {r[1] for r in db.execute("PRAGMA table_info(documents)")}
            db.check_snapshot()
        except Exception:
            db.close()
            raise
    if not {"key", "doc", "updated_at"}.issubset(columns):
        db.close()
        raise SetupError("Unsupported Voxt documents table schema.")
    return db


def read_docs(db):
    if isinstance(db, SnapshotConnection):
        db.check_snapshot()
    result = {}
    for key in KEYS:
        row = db.execute("SELECT doc FROM documents WHERE key=?", (key,)).fetchone()
        result[key] = parse_json(row[0]) if row else None
    if isinstance(db, SnapshotConnection):
        db.check_snapshot()
    return result


def object_value(value, label):
    if not isinstance(value, dict):
        raise SetupError(f"{label} must be an object.")
    return value


def validate_docs(docs):
    settings = object_value(docs["settings:app"], "Voxt settings")
    if type(settings.get("version")) is not int or settings["version"] != 6:
        raise SetupError("Only Voxt settings schema version 6 is adapted.")
    features = object_value(settings.get("features"), "features")
    transcribe = object_value(features.get("transcribe"), "transcribe")
    if "hotkeys" not in transcribe:
        raise SetupError("Initialize explicit Transcribe hotkeys in Voxt before setup; do not guess missing defaults.")
    for key in ("enhance", "showCard"):
        if key in transcribe and type(transcribe[key]) is not bool:
            raise SetupError(f"transcribe.{key} must be a boolean.")
    for key in ("asr", "llm"):
        if key in transcribe and not isinstance(transcribe[key], str):
            raise SetupError(f"transcribe.{key} must be a string.")
    for feature, value in features.items():
        if isinstance(value, dict) and "hotkeys" in value:
            if not isinstance(value["hotkeys"], list):
                raise SetupError(f"{feature}.hotkeys must be an array.")
            for binding in value["hotkeys"]:
                object_value(binding, "hotkey")
                if not isinstance(binding.get("keys"), str):
                    raise SetupError("Hotkey keys must be a string.")
                if binding.get("trigger", "tap") not in ("tap", "double", "long"):
                    raise SetupError("Unknown hotkey trigger.")
    enhancement = object_value(settings.get("appEnhancement"), "appEnhancement")
    if type(enhancement.get("enabled")) is not bool:
        raise SetupError("appEnhancement.enabled must be a boolean.")
    hidden = features.get("hidden", [])
    if not isinstance(hidden, list) or any(not isinstance(x, str) for x in hidden):
        raise SetupError("features.hidden must be an array of strings.")
    rules = docs["appctx:rules"]
    if rules is None:
        return
    object_value(rules, "appctx rules")
    if type(rules.get("version")) is not int or rules["version"] != 1:
        raise SetupError("Only appctx rules version 1 is adapted.")
    groups = rules.get("groups")
    if groups is None:
        groups = []
    if not isinstance(groups, list):
        raise SetupError("appctx groups must be an array.")
    ids = set()
    for group in groups:
        object_value(group, "app group")
        if not isinstance(group.get("id"), str) or not group["id"] or group["id"] in ids:
            raise SetupError("App groups must have unique nonempty IDs.")
        ids.add(group["id"])
        if type(group.get("enabled")) is not bool:
            raise SetupError("App group enabled must be a boolean.")
        f = object_value(group.get("features"), "group features")
        if any(type(f.get(k)) is not bool for k in ("transcribe", "translate", "rewrite")):
            raise SetupError("App group feature switches must be booleans.")
        for key in ("prompt", "autoKey", "transcribeCleanup"):
            if key in group and not isinstance(group[key], str):
                raise SetupError(f"App group {key} must be a string.")
        for key in ("apps", "urls"):
            if key in group and not isinstance(group[key], list):
                raise SetupError(f"App group {key} must be an array.")
        if any(not isinstance(x, str) for x in group.get("urls", [])):
            raise SetupError("URL rules must be strings.")
        for app in group.get("apps", []):
            object_value(app, "app member")
            if not isinstance(app.get("bundleId"), str):
                raise SetupError("App bundleId must be a string.")


def hardware():
    memory = run_readonly(["sysctl", "-n", "hw.memsize"]) if platform.system() == "Darwin" else None
    available = None
    stats = run_readonly(["vm_stat"]) if platform.system() == "Darwin" else None
    if stats:
        page_size = re.search(r"page size of (\d+) bytes", stats)
        counts = re.findall(r"Pages (?:free|inactive|speculative):\s+(\d+)", stats)
        if page_size and counts:
            available = round(sum(int(x) for x in counts) * int(page_size[1]) / 2**30, 1)
    return {"system": platform.system(), "chip": platform.machine(),
            "memory_gib": round(int(memory.strip()) / 2**30, 1) if memory and memory.strip().isdigit() else None,
            "memory_available_gib_estimate": available}


def microphones():
    if platform.system() != "Darwin":
        return {"status": "unavailable", "devices": []}
    text = run_readonly(["system_profiler", "SPAudioDataType", "-json"])
    if not text:
        return {"status": "unavailable", "devices": []}
    try:
        data = parse_json(text)
        devices = []
        for group in data.get("SPAudioDataType", []):
            for item in group.get("_items", []):
                inputs = item.get("coreaudio_device_input", 0)
                if isinstance(inputs, (int, float)) and inputs > 0:
                    devices.append({"name": item.get("_name"),
                                    "default": item.get("coreaudio_default_audio_input_device") == "spaudio_yes"})
        return {"status": "enumerated_not_capture_tested", "devices": devices}
    except (SetupError, AttributeError, TypeError):
        return {"status": "unavailable", "devices": []}


class Environment:
    def __init__(self, home=None, voxt_app=None, codex_app=None):
        self.home = safe_path(home or Path.home())
        if not self.home.is_dir():
            raise SetupError("Choose an existing user home directory.")
        self.extra = [voxt_app, codex_app]
        self.state = safe_path(self.home / "Library/Application Support/AgentWalkieSetup")

    def snapshot(self):
        apps = discover_apps(self.home, self.extra)
        for path, identity in zip(self.extra, (VOXT, CODEX)):
            if path and app_info(Path(path))["bundle_id"] != identity:
                raise SetupError("Explicit application has the wrong bundle identity.")
        db_path = database_path(self.home)
        docs = {key: None for key in KEYS}
        issues = []
        if db_path.is_file():
            try:
                with contextlib.closing(connect(db_path)) as db:
                    docs = read_docs(db)
                validate_docs(docs)
            except (SetupError, sqlite3.Error) as exc:
                issues.append(str(exc) if isinstance(exc, SetupError) else "Cannot read Voxt database.")
        else:
            issues.append("Voxt database is not initialized.")
        return {"apps": apps, "db_path": db_path, "docs": docs, "issues": issues,
                "hardware": hardware(), "running": voxt_running()}

    def scope(self, project):
        # Voxt rules and user skills are shared across projects in this home.
        return "deployment-v2-" + digest({"home_directory": file_identity(self.home)})[:24]

    def active_path(self, project):
        return self.state / self.scope(project) / "active.json"

    def owner(self, project):
        path = safe_path(self.active_path(project))
        return read_json(path) if path.exists() else {"files": {}, "group": None, "transaction": None}

    def legacy_deployment_exists(self, project):
        if not self.state.exists():
            return False
        current = self.active_path(project).parent
        for folder in self.state.iterdir():
            if folder == current or not folder.is_dir():
                continue
            if (folder / "active.json").exists():
                owner = read_json(safe_path(folder / "active.json"))
                if owner.get("transaction") or owner.get("files") or owner.get("group"):
                    return True
            for path in folder.glob("transaction-*.json"):
                if read_json(safe_path(path)).get("status") in ("prepared", "recovery_required"):
                    return True
        return False

    @contextlib.contextmanager
    def lock(self, project):
        folder = safe_path(self.active_path(project).parent)
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.state.chmod(0o700)
        folder.chmod(0o700)
        path = safe_path(folder / "operation.lock")
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError as exc:
            raise SetupError("Another setup operation holds the lock; inspect before removing a stale lock.") from exc
        try:
            os.close(fd)
            yield
        finally:
            path.unlink()


def inspect_environment(env, snap=None):
    snap = snap or env.snapshot()
    settings = snap["docs"]["settings:app"]
    settings = settings if isinstance(settings, dict) else {}
    features = settings.get("features")
    features = features if isinstance(features, dict) else {}
    transcribe = features.get("transcribe")
    transcribe = transcribe if isinstance(transcribe, dict) else {}
    audio = settings.get("audio")
    audio = audio if isinstance(audio, dict) else {}
    models = read_json(ROOT / "assets/profiles.json")["models"]
    hub = env.home / "Library/Application Support/SGLang Omni/models"
    candidates = []
    for identity, model in models.items():
        path = hub / ("models--" + model["repo"].replace("/", "--")) / "snapshots" / model["revision"]
        candidates.append({"id": identity, "name": model["name"], "snapshot_present": path.is_dir(),
                           "status": "directory_only_not_runtime_verified"})
    relevant = {key: value for key, value in snap["apps"].items()
                if key in (CODEX, VOXT) or any(x in str(value["name"]).lower()
                                            for x in ("cursor", "code", "warp", "kimi", "deepseek"))}
    return {"version": VERSION, "hardware": snap["hardware"], "apps": relevant,
            "cli": {client: shutil.which(client) for client in CLIENTS},
            "voxt_running": snap["running"], "issues": snap["issues"],
            "selected_asr": transcribe.get("asr") or "automatic",
            "selected_text_model": transcribe.get("llm") or "automatic",
            "configured_audio_device_count": len(audio.get("devices", [])) if isinstance(audio.get("devices", []), list) else None,
            "microphones": microphones(),
            "microphone_capture": "physical_check_required", "permissions": "user_check_required",
            "model_candidates": candidates,
            "model_root_note": "Default library only; custom/shared roots and model claims require Voxt validation.",
            "coding_agent_accounts": "reused_without_reading_or_changing_configuration"}


def field(document, path):
    value = document
    for key in path:
        if not isinstance(value, dict) or key not in value:
            return {"exists": False}
        value = value[key]
    return {"exists": True, "value": copy.deepcopy(value)}


def set_field(document, path, state):
    parent = document
    for key in path[:-1]:
        parent = parent.setdefault(key, {})
    if state["exists"]:
        parent[path[-1]] = copy.deepcopy(state["value"])
    else:
        parent.pop(path[-1], None)


def group_state(docs):
    rules = docs["appctx:rules"] or {}
    found = next((g for g in (rules.get("groups") or []) if g.get("id") == GROUP), None)
    return {"exists": found is not None, **({"value": copy.deepcopy(found)} if found else {})}


def apply_change(docs, change, state):
    if change["kind"] == "field":
        set_field(docs[change["key"]], change["path"], state)
    else:
        rules = docs["appctx:rules"]
        if rules is None:
            rules = docs["appctx:rules"] = {"version": 1, "groups": []}
        groups = rules.get("groups") or []
        index = next((i for i, g in enumerate(groups) if g["id"] == GROUP), len(groups))
        if index < len(groups):
            groups.pop(index)
        if state["exists"]:
            groups.insert(index, copy.deepcopy(state["value"]))
        rules["groups"] = groups


def current_change(docs, change):
    return field(docs[change["key"]], change["path"]) if change["kind"] == "field" else group_state(docs)


def bundle_files():
    files = {}
    for relative in BUNDLE_PATHS:
        path = safe_path(ROOT / relative)
        if not path.is_file():
            raise SetupError("A required setup bundle file is missing.")
        files["walkie-setup/" + relative] = path.read_bytes()
    files["walkie-voice-task/SKILL.md"] = (ROOT / "assets/voice-task.md").read_bytes()
    return files


def skill_target(env, project, scope, agent="codex"):
    if scope not in ("project", "user"):
        raise SetupError("Unsupported native skill scope.")
    if agent not in NATIVE_AGENTS:
        raise SetupError("Unsupported native skill client.")
    relative = NATIVE_AGENTS[agent][0 if scope == "project" else 1]
    return (project if scope == "project" else env.home) / relative


def validate_record(env, project, record):
    if record.get("receipt_version") != RECEIPT_VERSION:
        raise SetupError("Unsupported receipt version; recover with the original setup bundle.")
    if record["database"] != str(database_path(env.home)):
        raise SetupError("Voxt database location changed; review recovery before touching the old database.")
    sources = bundle_files()
    # Recover older transactions without distributing a nested SKILL.md again.
    sources["walkie-setup/assets/skills/walkie-voice-task/SKILL.md"] = sources["walkie-setup/assets/voice-task.md"]
    agents = record.get("agents", ["codex"])
    if (not isinstance(agents, list) or not agents or
            any(not isinstance(agent, str) or agent not in NATIVE_AGENTS for agent in agents)):
        raise SetupError("Receipt contains an unsupported native skill client.")
    for item in record["files"]:
        agent = item.get("agent", "codex")
        if agent not in agents:
            raise SetupError("Receipt contains a client outside this installation.")
        target = skill_target(env, project, record.get("skill_scope", "project"), agent)
        if type(item.get("write_attempted")) is not bool:
            raise SetupError("Receipt has no reliable file write progress.")
        identity = item.get("written_identity")
        if identity is not None and (not isinstance(identity, dict) or
                set(identity) != {"device", "inode"} or
                any(type(v) is not int for v in identity.values())):
            raise SetupError("Receipt has an invalid file identity.")
        if item["source"] not in sources or item["path"] != str(safe_path(target / item["source"])):
            raise SetupError("Receipt contains a path outside the managed native skills.")
    for change in record["changes"]:
        if change["kind"] == "field":
            allowed = (("appEnhancement", "enabled"), ("features", "transcribe", "hotkeys"))
            if change["key"] != "settings:app" or tuple(change["path"]) not in allowed:
                raise SetupError("Receipt contains a field outside the setup adapter.")
        elif change["kind"] == "group":
            if change["key"] != "appctx:rules":
                raise SetupError("Receipt contains an unsupported scene document.")
            for state in (change["before"], change["after"]):
                if state["exists"] and state["value"].get("id") != GROUP:
                    raise SetupError("Receipt contains an unowned scene identity.")
        else:
            raise SetupError("Receipt contains an unsupported operation.")


def normalize_inputs(project, language="mixed", processing="auto", mode="basic", presets=None,
                     skill_scope="project", agents=None, skills_only=False):
    profiles = read_json(ROOT / "assets/profiles.json")
    project = safe_path(project)
    if not project.is_dir():
        raise SetupError("Choose an existing project directory.")
    if language not in profiles["languages"] or processing not in ("local", "cloud", "auto") or mode not in ("basic", "smart"):
        raise SetupError("Unknown setup preference.")
    if skill_scope not in ("project", "user"):
        raise SetupError("Unknown skill scope.")
    agents = ["codex"] if agents is None else agents
    if (not isinstance(agents, list) or not agents or
            any(not isinstance(agent, str) or agent not in NATIVE_AGENTS for agent in agents)):
        raise SetupError("Unknown native skill client.")
    if type(skills_only) is not bool:
        raise SetupError("Unknown setup scope.")
    presets = sorted(set(presets or []))
    if any(p not in profiles["presets"] for p in presets):
        raise SetupError("Unknown profile preset.")
    if "privacy-first" in presets:
        if processing == "cloud" or mode == "smart":
            raise SetupError("Privacy First requires local speech processing and basic mode.")
        processing = "local"
    return {"project": str(project), "language": language, "processing": processing,
            "mode": mode, "presets": presets, "skill_scope": skill_scope,
            "agents": sorted(set(agents)), "skills_only": skills_only}


def make_plan(env, inputs):
    inputs = normalize_inputs(**inputs)
    project = Path(inputs["project"])
    snap = env.snapshot()
    docs = snap["docs"]
    owner = env.owner(project)
    blockers = [] if inputs["skills_only"] else list(snap["issues"])
    if env.legacy_deployment_exists(project):
        blockers.append("A preview.1 deployment exists; roll it back with its original bundle before upgrading.")
    if not inputs["skills_only"] and snap["hardware"]["system"] != "Darwin":
        blockers.append("This Voxt adapter is macOS-only.")
    voxt = snap["apps"].get(VOXT)
    if not inputs["skills_only"] and (not voxt or voxt["version"] != "2.1.4"):
        blockers.append("Voxt 2.1.4 is required for the current structural adapter.")
    if not inputs["skills_only"] and CODEX not in snap["apps"]:
        blockers.append("No dedicated Codex application was found; CLI focus binding is not implemented.")
    pending = []
    journal_root = env.active_path(project).parent
    if journal_root.exists():
        for path in journal_root.glob("transaction-*.json"):
            record = read_json(safe_path(path))
            if record.get("status") in ("prepared", "recovery_required"):
                blockers.append(f"Recover interrupted transaction {record['id']} before setup.")
    changes = []
    profiles = read_json(ROOT / "assets/profiles.json")
    profile = profiles["languages"][inputs["language"]]
    recommendation = "asr.fast" if ("lightweight" in inputs["presets"] or
        (snap["hardware"]["memory_gib"] is not None and snap["hardware"]["memory_gib"] < 16)) else "asr.accurate"
    selected = "automatic"
    if not snap["issues"] and not inputs["skills_only"]:
        settings = docs["settings:app"]
        feature = settings["features"]["transcribe"]
        selected = feature.get("asr") or "automatic"
        if feature.get("showCard", False):
            blockers.append("Transcribe shows an answer card; native draft insertion needs explicit review.")
        if "app-enhancement" in settings["features"].get("hidden", []):
            blockers.append("App Enhancement is hidden; enabling it could change existing behavior.")
        if not settings["appEnhancement"]["enabled"]:
            if (docs["appctx:rules"] or {}).get("groups"):
                blockers.append("App Enhancement is off with existing groups; enabling it would activate unrelated rules.")
            else:
                changes.append({"kind": "field", "key": "settings:app", "path": ["appEnhancement", "enabled"],
                                "before": field(settings, ["appEnhancement", "enabled"]),
                                "after": {"exists": True, "value": True}})
        old_bindings = feature.get("hotkeys", [])
        exact = {"keys": "Fn", "trigger": "long"}
        conflicts = []
        for feature_id, config in settings["features"].items():
            if isinstance(config, dict):
                bindings = config.get("hotkeys", [])
            elif isinstance(config, list):
                bindings = config if feature_id == "sessions" else []
            else:
                bindings = []
            if isinstance(config, dict) and "keys" in config:
                bindings = [config]
            for binding in bindings:
                if not isinstance(binding, dict) or not isinstance(binding.get("keys"), str):
                    blockers.append("A feature shortcut has an unsupported structure.")
                    continue
                if "fn" in binding["keys"].lower().split("+"):
                    is_existing_target = (feature_id == "transcribe" and
                                          binding["keys"] == "Fn" and binding.get("trigger", "tap") == "long")
                    if not is_existing_target:
                        conflicts.append(feature_id)
        if conflicts:
            blockers.append("Existing Fn bindings conflict with hold-to-talk; review them without overwriting.")
        elif not any(b.get("keys") == "Fn" and b.get("trigger", "tap") == "long" for b in old_bindings):
            changes.append({"kind": "field", "key": "settings:app", "path": ["features", "transcribe", "hotkeys"],
                            "before": field(settings, ["features", "transcribe", "hotkeys"]),
                            "after": {"exists": True, "value": old_bindings + [exact]}})
        before = group_state(docs)
        if before["exists"] and owner.get("group") != before["value"]:
            blockers.append("Walkie scene ID is unowned or was edited by the user.")
        for g in ((docs["appctx:rules"] or {}).get("groups") or []):
            if g["id"] != GROUP and g["enabled"] and g["features"]["transcribe"] and any(
                    a["bundleId"].lower() == CODEX for a in g.get("apps", [])):
                blockers.append("An existing Codex scene owns the input path; preserve its priority and sending behavior.")
        group = {"id": GROUP, "name": "Walkie " + profile["name"], "enabled": True,
                 "prompt": (ROOT / "assets/coding-prompt.txt").read_text().strip() + "\n" + profile["instruction"],
                 "apps": [{"bundleId": CODEX, "name": "Codex"}], "autoKey": "",
                 "features": {"transcribe": True, "translate": False, "rewrite": False},
                 "transcribeCleanup": "on" if inputs["mode"] == "smart" else "off"}
        after = {"exists": True, "value": group}
        if before != after:
            changes.append({"kind": "group", "key": "appctx:rules", "before": before, "after": after})
        if inputs["mode"] == "smart":
            llm = feature.get("llm", "")
            if not llm or llm.startswith("llm."):
                blockers.append("Smart mode requires a verified selected text provider; automatic/retired local LLMs are not configured by this setup.")
            pending.append("Validate the selected text model preserves real speech constraints.")
        if inputs["processing"] == "local":
            if selected not in profiles["models"]:
                blockers.append("Local speech preference needs Voxt to explicitly select and verify a supported local ASR first.")
            pending.append("Verify local ASR runtime and microphone capture in Voxt.")
        elif inputs["processing"] == "cloud":
            blockers.append("Cloud ASR setup is pending a verified Voxt provider/configuration adapter.")
    pending.extend(["Voxt model installation/runtime validation; use the official Speech models page.",
                    "Scoped coding dictionary activation; bundled CSV is not globally imported.",
                    "Physical Fn, correct focused input, non-coding isolation and user-submitted task acceptance.",
                    "Native skill discovery in each selected installed client."])
    if inputs["skills_only"]:
        pending.append("Only native skills are configured; Voxt shortcuts, models and scenes are unchanged.")
    files_by_path = {}
    for agent in inputs["agents"]:
        target = skill_target(env, project, inputs["skill_scope"], agent)
        legacy_voice = safe_path(target / "walkie-setup/assets/skills/walkie-voice-task/SKILL.md")
        if legacy_voice.exists():
            blockers.append("An older nested voice skill exists; roll back its installation before upgrading.")
        for relative, content in sorted(bundle_files().items()):
            destination = safe_path(target / relative)
            if destination.exists() and not destination.is_file():
                raise SetupError("A skill destination is not a regular file.")
            current = digest(destination.read_bytes()) if destination.exists() else None
            owned = owner.get("files", {}).get(str(destination))
            expected = digest(content)
            if owned is not None and current != owned:
                blockers.append(f"An owned skill was changed or removed: {destination.name}.")
            elif current is not None and current != expected and owned is None:
                blockers.append(f"An unowned skill file already exists: {destination.name}.")
            if current != expected:
                files_by_path.setdefault(str(destination), {
                    "path": str(destination), "source": relative, "agent": agent,
                    "before_hash": current, "after_hash": expected})
    files = [files_by_path[path] for path in sorted(files_by_path)]
    plan = {"version": VERSION, "inputs": inputs, "home": str(env.home), "database": str(snap["db_path"]),
            "base_hashes": {key: digest(docs[key]) for key in KEYS},
            "owner_hash": digest(owner), "changes": changes, "files": files,
            "blockers": sorted(set(blockers)), "pending": pending,
            "models": {"asr": {"selected": selected, "recommendation": profiles["models"][recommendation],
                                "action": "reuse_and_validate_in_voxt"},
                       "text_enhancement": inputs["mode"], "coding_agent": "reuse_existing"},
            "dictionary": {"resource": "assets/coding-terms.csv", "activation": "deferred_until_scene_scope_is_supported"},
            "runtime": "no_walkie_service", "automatic_submission": False}
    plan["id"] = digest(plan)
    return plan


def write_docs(db, docs, keys):
    for key in keys:
        if docs[key] is None:
            db.execute("DELETE FROM documents WHERE key=?", (key,))
        else:
            db.execute("INSERT INTO documents(key,doc,updated_at) VALUES(?,?,?) "
                       "ON CONFLICT(key) DO UPDATE SET doc=excluded.doc,updated_at=excluded.updated_at",
                       (key, canonical(docs[key]), int(time.time() * 1000)))


def file_before(path):
    return {"exists": path.exists(), **({"data": base64.b64encode(path.read_bytes()).decode(),
                                        "mode": path.stat().st_mode & 0o777} if path.exists() else {})}


def write_payload(path, content, expected_hash, before_replace):
    atomic_write(path, content, 0o644, expected_hash, before_replace)


def restore_file(item, expected_hash):
    path = safe_path(item["path"])
    if file_hash(path) != expected_hash or file_identity(path) != item["written_identity"]:
        raise SetupError("An owned skill changed during recovery; refusing overwrite.")
    if item["before"]["exists"]:
        atomic_write(path, base64.b64decode(item["before"]["data"]), item["before"]["mode"], expected_hash,
                     expected_identity=item["written_identity"])
    elif path.exists():
        path.unlink()


def restore_written_file(item):
    if not item["write_attempted"]:
        return
    if item["written_identity"] is None:
        return  # No replacement was prepared.
    now = file_hash(Path(item["path"]))
    if now == item["before_hash"]:
        return  # Already restored, or the attempted write never replaced it.
    if now != item["after_hash"] or file_identity(Path(item["path"])) != item["written_identity"]:
        raise SetupError("An owned skill changed during recovery; refusing overwrite.")
    restore_file(item, now)


def check_rollback_files(record, recovery):
    for item in record["files"]:
        if not item["write_attempted"]:
            continue
        if item["written_identity"] is None:
            continue
        now = file_hash(Path(item["path"]))
        allowed = [item["after_hash"], item["before_hash"]] if recovery else [item["after_hash"]]
        if now not in allowed:
            raise SetupError("An owned skill changed after setup; rollback would overwrite a user edit.")
        if now == item["after_hash"] and file_identity(Path(item["path"])) != item["written_identity"]:
            raise SetupError("An owned skill was replaced after setup; refusing overwrite.")


def require_stopped():
    if voxt_running() is not False:
        raise SetupError("Quit Voxt normally before database changes; running state must be known.")


def apply_plan(env, supplied, approval):
    if not isinstance(supplied, dict) or supplied.get("id") != approval:
        raise SetupError("Approval must match the reviewed plan ID.")
    if supplied.get("home") != str(env.home):
        raise SetupError("Plan belongs to a different user home.")
    project = safe_path(supplied["inputs"]["project"])
    with env.lock(project):
        plan = make_plan(env, supplied["inputs"])
        if plan != supplied:
            raise SetupError("Plan is stale or edited; generate and review a new plan.")
        if plan["blockers"]:
            raise SetupError("Resolve the plan's blocking conflicts before applying.")
        if not plan["changes"] and not plan["files"]:
            return {"status": "unchanged", "plan_id": plan["id"], "pending": plan["pending"]}
        if plan["changes"]:
            require_stopped()
        identity = uuid.uuid4().hex
        folder = safe_path(env.active_path(project).parent / ("backup-" + identity))
        folder.mkdir(mode=0o700)
        db_path = safe_path(plan["database"])
        if plan["changes"]:
            for suffix in ("", "-wal", "-shm"):
                source = safe_path(Path(str(db_path) + suffix))
                if source.is_file():
                    destination = folder / ("voxtnew.db" + suffix)
                    shutil.copyfile(source, destination)
                    destination.chmod(0o600)
        owner = env.owner(project)
        record = {"receipt_version": RECEIPT_VERSION,
                  "id": identity, "status": "prepared", "plan_id": plan["id"],
                  "project": str(project), "database": str(db_path), "changes": plan["changes"],
                  "skill_scope": plan["inputs"]["skill_scope"],
                  "agents": plan["inputs"]["agents"],
                  "files": [{**item, "before": file_before(Path(item["path"])), "write_attempted": False,
                             "written_identity": None}
                            for item in plan["files"]],
                  "owner_before": owner,
                  "rules_were_absent": plan["base_hashes"]["appctx:rules"] == digest(None)}
        journal = safe_path(env.active_path(project).parent / ("transaction-" + identity + ".json"))
        save_json(journal, record)
        db = None
        try:
            if plan["changes"]:
                db = connect(db_path, True)
                db.execute("BEGIN IMMEDIATE")
                docs = read_docs(db)
                if {key: digest(docs[key]) for key in KEYS} != plan["base_hashes"]:
                    raise SetupError("Voxt settings changed during setup; review a new plan.")
                require_stopped()
                for change in plan["changes"]:
                    apply_change(docs, change, change["after"])
                write_docs(db, docs, {c["key"] for c in plan["changes"]})
            sources = bundle_files()
            for item in record["files"]:
                path = safe_path(item["path"])
                now = file_hash(path)
                if now != item["before_hash"]:
                    raise SetupError("A skill changed during setup; refusing overwrite.")
                item["write_attempted"] = True
                save_json(journal, record)  # Persist before replacement, including interruptions.
                def remember_replacement(temp_path):
                    item["written_identity"] = file_identity(temp_path)
                    save_json(journal, record)
                write_payload(path, sources[item["source"]], item["before_hash"], remember_replacement)
            if db:
                require_stopped()
                db.commit()
            next_owner = copy.deepcopy(owner)
            next_owner["transaction"] = identity
            next_owner["agents"] = sorted(set(owner.get("agents", [])) | set(plan["inputs"]["agents"]))
            for item in record["files"]:
                next_owner["files"][item["path"]] = item["after_hash"]
            for change in plan["changes"]:
                if change["kind"] == "group":
                    next_owner["group"] = change["after"]["value"]
            save_json(env.active_path(project), next_owner)
            record["status"] = "applied"
            save_json(journal, record)
        except Exception:
            if db:
                db.rollback()
            try:
                for item in reversed(record["files"]):
                    restore_written_file(item)
                # The database may have committed before a receipt write failed.
                if db:
                    require_stopped()
                    db.execute("BEGIN IMMEDIATE")
                    current = read_docs(db)
                    for change in reversed(record["changes"]):
                        if current_change(current, change) == change["after"]:
                            apply_change(current, change, change["before"])
                        elif current_change(current, change) != change["before"]:
                            raise SetupError("A Voxt field diverged during failure recovery.")
                    if record["rules_were_absent"] and not (current["appctx:rules"] or {}).get("groups"):
                        current["appctx:rules"] = None
                    write_docs(db, current, {c["key"] for c in record["changes"]})
                    db.commit()
                save_json(env.active_path(project), owner)
                record["status"] = "failed_restored"
            except Exception:
                record["status"] = "recovery_required"
            save_json(journal, record)
            raise
        finally:
            if db:
                db.close()
        return {"status": ("native_skills_applied_discovery_pending" if plan["inputs"]["skills_only"]
                           else "configuration_applied_not_physically_accepted"), "transaction": identity,
                "plan_id": plan["id"], "journal": str(journal), "pending": plan["pending"]}


def rollback(env, project, identity):
    project = safe_path(project)
    if not isinstance(identity, str) or len(identity) != 32 or any(c not in "0123456789abcdef" for c in identity):
        raise SetupError("Invalid transaction ID.")
    with env.lock(project):
        journal = safe_path(env.active_path(project).parent / ("transaction-" + identity + ".json"))
        if not journal.is_file():
            raise SetupError("Transaction receipt was not found.")
        record = read_json(journal)
        if record["project"] != str(project):
            raise SetupError("Receipt belongs to another project.")
        validate_record(env, project, record)
        if record["status"] in ("rolled_back", "failed_restored"):
            return {"status": "unchanged", "transaction": identity}
        recovery = record["status"] in ("prepared", "recovery_required")
        owner = env.owner(project)
        if not recovery and owner.get("transaction") != identity:
            raise SetupError("Only the latest active transaction may be rolled back.")
        if record["changes"]:
            require_stopped()
        db = connect(safe_path(record["database"]), True) if record["changes"] else None
        mutation_started = False
        try:
            docs = read_docs(db) if db else None
            for change in record["changes"]:
                states = [change["after"], change["before"]] if recovery else [change["after"]]
                if current_change(docs, change) not in states:
                    raise SetupError("An owned Voxt field changed after setup; rollback would overwrite a user edit.")
            check_rollback_files(record, recovery)
            if db:
                db.execute("BEGIN IMMEDIATE")
                docs = read_docs(db)
                for change in reversed(record["changes"]):
                    states = [change["after"], change["before"]] if recovery else [change["after"]]
                    if current_change(docs, change) not in states:
                        raise SetupError("A Voxt field changed during rollback.")
                    apply_change(docs, change, change["before"])
                if record["rules_were_absent"] and not (docs["appctx:rules"] or {}).get("groups"):
                    docs["appctx:rules"] = None
                write_docs(db, docs, {c["key"] for c in record["changes"]})
            # Database preparation may take time; recheck before restoring any file.
            check_rollback_files(record, recovery)
            record["status"] = "recovery_required"
            save_json(journal, record)
            mutation_started = True
            for item in reversed(record["files"]):
                restore_written_file(item)
            if db:
                require_stopped()
                db.commit()
            save_json(env.active_path(project), record["owner_before"])
            record["status"] = "rolled_back"
            save_json(journal, record)
        except Exception:
            if db:
                db.rollback()
            if mutation_started:
                record["status"] = "recovery_required"
                save_json(journal, record)
            raise
        finally:
            if db:
                db.close()
        return {"status": "rolled_back", "transaction": identity}


def doctor(env, project):
    project = safe_path(project)
    snap = env.snapshot()
    owner = env.owner(project)
    checks = {}
    for path, expected in owner.get("files", {}).items():
        file = safe_path(path)
        checks[path] = file.is_file() and digest(file.read_bytes()) == expected
    settings = snap["docs"]["settings:app"] or {}
    transcribe = (settings.get("features") or {}).get("transcribe") or {}
    scene = group_state(snap["docs"]) if not snap["issues"] else {"exists": False}
    active = scene.get("value", {})
    first_match = next((g for g in ((snap["docs"]["appctx:rules"] or {}).get("groups") or [])
                       if g.get("enabled") and (g.get("features") or {}).get("transcribe") and
                       any(a.get("bundleId", "").lower() == CODEX for a in g.get("apps", []))), {}) if not snap["issues"] else {}
    enhancement = settings.get("appEnhancement") or {}
    features = settings.get("features") or {}
    effective = (enhancement.get("enabled") is True and "app-enhancement" not in features.get("hidden", [])
                 and first_match.get("id") == GROUP and not transcribe.get("showCard", False))
    return {"version": VERSION, "configuration_checks": {
                "schema": not snap["issues"],
                "fn_long_configured": any(b.get("keys") == "Fn" and b.get("trigger") == "long"
                                          for b in transcribe.get("hotkeys", []) if isinstance(b, dict))
                                          if isinstance(transcribe.get("hotkeys", []), list) else False,
                "owned_scene_intact": bool(active) and active == owner.get("group"),
                "coding_binding_effective": effective,
                "no_scene_auto_submit": bool(active) and active.get("autoKey", "") == "",
                "owned_skills_intact": bool(checks) and all(checks.values())},
            "skills": checks, "issues": snap["issues"],
            "native_skill_clients": owner.get("agents", ["codex"] if checks else []),
            "native_skill_discovery": "requires_client_confirmation",
            "physical_acceptance": "not_observed_by_setup",
            "asr_runtime": "not_observed_by_setup",
            "dictionary_activation": "deferred", "cli_focus_binding": "deferred"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home")
    parser.add_argument("--voxt-app")
    parser.add_argument("--codex-app")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("inspect")
    p = sub.add_parser("plan")
    p.add_argument("--project", required=True)
    p.add_argument("--language", default="mixed", choices=("chinese", "english", "mixed", "japanese", "other"))
    p.add_argument("--processing", default="auto", choices=("auto", "local", "cloud"))
    p.add_argument("--mode", default="basic", choices=("basic", "smart"))
    p.add_argument("--preset", action="append", default=[], choices=("lightweight", "privacy-first"))
    p.add_argument("--skill-scope", default="project", choices=("project", "user"))
    p.add_argument("--agent", action="append", choices=tuple(NATIVE_AGENTS))
    p.add_argument("--skills-only", action="store_true")
    p.add_argument("--output")
    p = sub.add_parser("apply")
    p.add_argument("--plan", required=True)
    p.add_argument("--approve", required=True)
    p = sub.add_parser("rollback")
    p.add_argument("--project", required=True)
    p.add_argument("--transaction", required=True)
    p = sub.add_parser("doctor")
    p.add_argument("--project", required=True)
    args = parser.parse_args(argv)
    try:
        env = Environment(args.home, args.voxt_app, args.codex_app)
        if args.command == "inspect":
            result = inspect_environment(env)
        elif args.command == "plan":
            inputs = normalize_inputs(args.project, args.language, args.processing, args.mode, args.preset,
                                      args.skill_scope, args.agent, args.skills_only)
            result = make_plan(env, inputs)
            if args.output:
                save_json(safe_path(args.output), result)
        elif args.command == "apply":
            result = apply_plan(env, read_json(safe_path(args.plan)), args.approve)
        elif args.command == "rollback":
            result = rollback(env, args.project, args.transaction)
        else:
            result = doctor(env, args.project)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (SetupError, OSError, sqlite3.Error, KeyError, TypeError, ValueError) as exc:
        # Do not dump raw configuration, SQL rows, environment or provider values.
        message = str(exc) if isinstance(exc, SetupError) else f"Operation failed ({type(exc).__name__}); no sensitive details printed."
        print(json.dumps({"error": message}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
