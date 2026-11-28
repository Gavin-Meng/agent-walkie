"""Configuration and failure tests use a private temporary home, never real Voxt."""
import copy
import importlib.util
import json
from pathlib import Path
import plistlib
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / ".trae/skills/walkie-setup/scripts/setup.py"
spec = importlib.util.spec_from_file_location("walkie_setup", SCRIPT)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.project = self.root / "project"
        self.project.mkdir()
        for name, identity, version in [("Voxt", setup.VOXT, "2.1.4"), ("Codex", setup.CODEX, "1")]:
            contents = self.home / "Applications" / (name + ".app") / "Contents"
            contents.mkdir(parents=True)
            (contents / "Info.plist").write_bytes(plistlib.dumps(
                {"CFBundleIdentifier": identity, "CFBundleShortVersionString": version, "CFBundleName": name}))
        self.db_path = self.home / "Library/Application Support/VoxtNew/voxtnew.db"
        self.db_path.parent.mkdir(parents=True)
        self.settings = {
            "version": 6, "features": {"transcribe": {
                "hotkeys": [{"keys": "RightOption", "trigger": "tap"}],
                "enhance": True, "showCard": False},
                "translate": {"hotkeys": [{"keys": "RightOption+Shift", "trigger": "tap"}]},
                "rewrite": {"hotkeys": [{"keys": "Control+RightOption", "trigger": "tap"}]},
                "futureFeature": {"value": "preserve-me"}},
            "appEnhancement": {"enabled": True}, "dictionary": {"enabled": True, "profile": "personal"},
            "privacy": {"keepHistory": False}, "unrelated": {"arbitrary": [1, None, "original"]}}
        with sqlite3.connect(self.db_path) as db:
            db.execute("CREATE TABLE documents (key TEXT PRIMARY KEY, doc TEXT NOT NULL, updated_at INTEGER NOT NULL)")
            db.execute("INSERT INTO documents VALUES(?,?,?)", ("settings:app", json.dumps(self.settings), 1))
            db.execute("INSERT INTO documents VALUES(?,?,?)", ("unrelated:secret", '{"token":"fixture-secret"}', 1))
        self.env = setup.Environment(self.home)
        self.patches = [
            patch.object(setup, "voxt_running", return_value=False),
            patch.object(setup, "hardware", return_value={"system": "Darwin", "chip": "arm64", "memory_gib": 48}),
            patch.object(setup, "microphones", return_value={"status": "fixture", "devices": []}),
            patch.object(setup, "discover_apps", return_value={
                setup.VOXT: setup.app_info(self.home / "Applications/Voxt.app"),
                setup.CODEX: setup.app_info(self.home / "Applications/Codex.app")})]
        for p in self.patches:
            p.start()
        self.addCleanup(self.tmp.cleanup)
        for p in self.patches:
            self.addCleanup(p.stop)

    def write(self, key, value):
        with sqlite3.connect(self.db_path) as db:
            if value is None:
                db.execute("DELETE FROM documents WHERE key=?", (key,))
            else:
                db.execute("INSERT INTO documents VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET doc=excluded.doc",
                           (key, json.dumps(value)))

    def docs(self):
        with sqlite3.connect(self.db_path) as db:
            return setup.read_docs(db)

    def plan(self, **kw):
        return setup.make_plan(self.env, setup.normalize_inputs(self.project, **kw))

    def apply(self, plan=None):
        plan = plan or self.plan()
        return setup.apply_plan(self.env, plan, plan["id"])

    def rule(self, identity="personal", app="com.apple.Notes", auto=""):
        return {"id": identity, "enabled": True, "prompt": "original",
                "apps": [{"bundleId": app}], "features": {
                    "transcribe": True, "translate": False, "rewrite": True}, "autoKey": auto}

    def test_default_preserves_non_coding_settings_and_all_unknown_data(self):
        self.write("appctx:rules", {"version": 1, "groups": [self.rule()]})
        result = self.apply()
        after = self.docs()
        restored = copy.deepcopy(after["settings:app"])
        restored["features"]["transcribe"]["hotkeys"].pop()
        self.assertEqual(restored, self.settings)
        self.assertEqual(after["appctx:rules"]["groups"][0], self.rule())
        group = after["appctx:rules"]["groups"][1]
        self.assertEqual(group["transcribeCleanup"], "off")
        self.assertEqual(group["autoKey"], "")
        self.assertEqual(group["apps"], [{"bundleId": setup.CODEX, "name": "Codex"}])
        self.assertFalse(group["features"]["rewrite"])
        self.assertEqual(after["settings:app"]["dictionary"], self.settings["dictionary"])
        self.assertEqual(result["status"], "configuration_applied_not_physically_accepted")

    def test_closed_wal_snapshot_fallback_is_readonly_and_detects_later_journals(self):
        real_connect = sqlite3.connect
        def without_auxiliary_files(database_uri, **kwargs):
            if "immutable=1" not in database_uri:
                raise sqlite3.OperationalError("unable to open database file")
            return real_connect(database_uri, **kwargs)
        before = self.db_path.read_bytes()
        with patch.object(setup.sqlite3, "connect", side_effect=without_auxiliary_files):
            db = setup.connect(self.db_path)
            try:
                self.assertEqual(setup.read_docs(db)["settings:app"], self.settings)
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("CREATE TABLE forbidden (x)")
                wal = Path(str(self.db_path) + "-wal")
                wal.touch()
                with self.assertRaises(setup.SetupError):
                    setup.read_docs(db)
            finally:
                db.close()
                wal.unlink()
        self.assertEqual(self.db_path.read_bytes(), before)

    def test_snapshot_fallback_refuses_running_unknown_and_existing_journals(self):
        for running in (True, None):
            with self.subTest(running=running), \
                    patch.object(setup.sqlite3, "connect", side_effect=sqlite3.OperationalError("unable to open database file")), \
                    patch.object(setup, "voxt_running", return_value=running), self.assertRaises(setup.SetupError):
                setup.connect(self.db_path)
        for suffix in ("-wal", "-shm", "-journal"):
            journal = Path(str(self.db_path) + suffix)
            journal.touch()
            try:
                with self.subTest(suffix=suffix), \
                        patch.object(setup.sqlite3, "connect", side_effect=sqlite3.OperationalError("unable to open database file")), \
                        self.assertRaises(setup.SetupError):
                    setup.connect(self.db_path)
            finally:
                journal.unlink()

    def test_snapshot_fallback_detects_database_replacement(self):
        real_connect = sqlite3.connect
        def unavailable_ro(database_uri, **kwargs):
            if "immutable=1" not in database_uri:
                raise sqlite3.OperationalError("unable to open database file")
            return real_connect(database_uri, **kwargs)
        with patch.object(setup.sqlite3, "connect", side_effect=unavailable_ro):
            db = setup.connect(self.db_path)
            try:
                replacement = self.db_path.with_suffix(".replacement")
                replacement.write_bytes(self.db_path.read_bytes())
                replacement.replace(self.db_path)
                with self.assertRaises(setup.SetupError):
                    setup.read_docs(db)
            finally:
                db.close()

    def test_repeat_install_is_noop_and_not_duplicate(self):
        self.apply()
        plan = self.plan()
        self.assertFalse(plan["blockers"])
        self.assertEqual(plan["changes"], [])
        self.assertEqual(plan["files"], [])
        self.assertEqual(self.apply(plan)["status"], "unchanged")
        self.assertEqual(len(self.docs()["appctx:rules"]["groups"]), 1)

    def test_native_clients_share_alias_files_and_reinstall_without_duplicates(self):
        plan = self.plan(agents=["codex", "claude", "kimi", "opencode", "gemini"])
        paths = [item["path"] for item in plan["files"]]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(len(paths), 3 * (len(setup.BUNDLE_PATHS) + 1))
        result = self.apply(plan)
        for relative in (".agents/skills", ".claude/skills", ".opencode/skills"):
            skill = self.project / relative / "walkie-voice-task/SKILL.md"
            self.assertIn("name: walkie-voice-task", skill.read_text())
            discovered = [p for p in (self.project / relative).rglob("SKILL.md")]
            self.assertEqual(len(discovered), 2, "Nested source files must not register duplicate skills.")
        self.assertEqual(self.plan(agents=["gemini", "opencode", "kimi", "claude", "codex"])["files"], [])
        self.assertEqual(self.env.owner(self.project)["transaction"], result["transaction"])

    def test_skills_only_works_without_voxt_and_preserves_client_configuration(self):
        self.db_path.unlink()
        protected = {}
        for relative in (".claude/settings.json", ".codex/config.toml", ".config/opencode/opencode.json"):
            path = self.home / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"original account, provider, permissions and hooks")
            protected[path] = path.read_bytes()
        with patch.object(setup, "discover_apps", return_value={}), \
                patch.object(setup, "voxt_running", return_value=True):
            plan = self.plan(agents=["claude", "opencode"], skill_scope="user", skills_only=True)
            self.assertEqual(plan["blockers"], [])
            self.assertEqual(plan["changes"], [])
            result = self.apply(plan)
        self.assertFalse(self.db_path.exists())
        self.assertEqual({p: p.read_bytes() for p in protected}, protected)
        self.assertTrue((self.home / ".claude/skills/walkie-setup/SKILL.md").is_file())
        self.assertTrue((self.home / ".config/opencode/skills/walkie-setup/SKILL.md").is_file())
        self.assertEqual(result["status"], "native_skills_applied_discovery_pending")
        self.assertIn("Only native skills", " ".join(result["pending"]))

    def test_native_client_collision_refuses_the_entire_plan(self):
        collision = self.project / ".claude/skills/walkie-voice-task/SKILL.md"
        collision.parent.mkdir(parents=True)
        collision.write_text("user's existing skill")
        plan = self.plan(agents=["codex", "claude"], skills_only=True)
        with self.assertRaises(setup.SetupError):
            self.apply(plan)
        self.assertEqual(collision.read_text(), "user's existing skill")
        self.assertFalse((self.project / ".agents/skills/walkie-setup/SKILL.md").exists())

    def test_legacy_nested_voice_source_blocks_upgrade_without_deletion(self):
        old = self.project / ".agents/skills/walkie-setup/assets/skills/walkie-voice-task/SKILL.md"
        old.parent.mkdir(parents=True)
        old.write_text("user's older nested skill")
        plan = self.plan(skills_only=True)
        self.assertIn("older nested voice skill", " ".join(plan["blockers"]))
        with self.assertRaises(setup.SetupError):
            self.apply(plan)
        self.assertEqual(old.read_text(), "user's older nested skill")

    def test_legacy_nested_voice_receipt_can_still_be_rolled_back(self):
        result = self.apply()
        journal = Path(result["journal"])
        record = setup.read_json(journal)
        item = next(f for f in record["files"] if f["source"] == "walkie-setup/assets/voice-task.md")
        previous_path = item["path"]
        old_source = "walkie-setup/assets/skills/walkie-voice-task/SKILL.md"
        old_path = self.project / ".agents/skills" / old_source
        old_path.parent.mkdir(parents=True)
        Path(previous_path).rename(old_path)
        item["source"], item["path"] = old_source, str(old_path)
        owner = self.env.owner(self.project)
        owner["files"][str(old_path)] = owner["files"].pop(previous_path)
        setup.save_json(journal, record)
        setup.save_json(self.env.active_path(self.project), owner)
        setup.rollback(self.env, self.project, result["transaction"])
        self.assertFalse(old_path.exists())
        self.assertEqual(self.docs()["settings:app"], self.settings)

    def test_multi_client_rollback_preserves_a_later_user_edit(self):
        result = self.apply(self.plan(agents=["codex", "claude", "opencode"], skills_only=True))
        edited = self.project / ".claude/skills/walkie-voice-task/SKILL.md"
        original = edited.read_bytes()
        edited.write_bytes(b"user's later instructions")
        codex_skill = self.project / ".agents/skills/walkie-setup/SKILL.md"
        before = codex_skill.read_bytes()
        with self.assertRaises(setup.SetupError):
            setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(edited.read_bytes(), b"user's later instructions")
        self.assertEqual(codex_skill.read_bytes(), before)
        edited.write_bytes(original)
        setup.rollback(self.env, self.project, result["transaction"])
        self.assertFalse(edited.exists())
        self.assertFalse(codex_skill.exists())
        self.assertFalse((self.project / ".opencode/skills/walkie-setup/SKILL.md").exists())

    def test_receipt_cannot_redirect_files_to_an_unselected_client(self):
        result = self.apply(self.plan(agents=["claude"], skills_only=True))
        journal = Path(result["journal"])
        record = setup.read_json(journal)
        victim = self.project / ".opencode/skills/walkie-setup/SKILL.md"
        victim.parent.mkdir(parents=True)
        victim.write_text("unselected client's original skill")
        record["files"][0]["agent"] = "opencode"
        record["files"][0]["path"] = str(victim)
        setup.save_json(journal, record)
        with self.assertRaises(setup.SetupError):
            setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(victim.read_text(), "unselected client's original skill")

    def test_unknown_native_clients_and_invalid_setup_scope_are_rejected(self):
        for agents in ([], "claude", ["unverified-client"], [None]):
            with self.subTest(agents=agents), self.assertRaises(setup.SetupError):
                self.plan(agents=agents)
        with self.assertRaises(setup.SetupError):
            self.plan(skills_only="false")

    def test_existing_v2_receipt_without_client_fields_is_recoverable(self):
        result = self.apply()
        journal = Path(result["journal"])
        record = setup.read_json(journal)
        record.pop("agents")
        for item in record["files"]:
            item.pop("agent")
        setup.save_json(journal, record)
        setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(self.docs()["settings:app"], self.settings)
        self.assertFalse((self.project / ".agents/skills/walkie-setup/SKILL.md").exists())

    def test_update_profile_and_rollback_restores_previous_profile(self):
        first = self.apply()
        original = self.docs()
        updated = self.apply(self.plan(language="japanese"))
        self.assertIn("Japanese", self.docs()["appctx:rules"]["groups"][0]["name"])
        setup.rollback(self.env, self.project, updated["transaction"])
        self.assertEqual(self.docs(), original)
        self.assertEqual(self.env.owner(self.project)["transaction"], first["transaction"])

    def test_rollback_preserves_later_unrelated_setting_and_group(self):
        result = self.apply()
        docs = self.docs()
        docs["settings:app"]["privacy"]["keepHistory"] = True
        docs["appctx:rules"]["groups"].insert(0, self.rule())
        self.write("settings:app", docs["settings:app"])
        self.write("appctx:rules", docs["appctx:rules"])
        setup.rollback(self.env, self.project, result["transaction"])
        after = self.docs()
        expected = copy.deepcopy(self.settings)
        expected["privacy"]["keepHistory"] = True
        self.assertEqual(after["settings:app"], expected)
        self.assertEqual(after["appctx:rules"]["groups"], [self.rule()])
        self.assertFalse((self.project / ".agents/skills/walkie-setup/SKILL.md").exists())

    def test_rollback_removes_originally_absent_rules_row(self):
        result = self.apply()
        setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})

    def test_running_or_unknown_process_state_refuses_write(self):
        for value in [True, None]:
            with self.subTest(value=value), patch.object(setup, "voxt_running", return_value=value):
                plan = self.plan()
                with self.assertRaises(setup.SetupError):
                    self.apply(plan)
        self.assertEqual(self.docs()["settings:app"], self.settings)
        self.assertFalse((self.project / ".agents").exists())

    def test_changed_config_makes_plan_stale(self):
        plan = self.plan()
        self.settings["privacy"]["keepHistory"] = True
        self.write("settings:app", self.settings)
        with self.assertRaisesRegex(setup.SetupError, "stale"):
            self.apply(plan)

    def test_plan_tampering_and_wrong_approval_are_rejected(self):
        plan = self.plan()
        with self.assertRaises(setup.SetupError):
            setup.apply_plan(self.env, plan, "wrong")
        plan["changes"][0]["after"]["value"] = []
        with self.assertRaisesRegex(setup.SetupError, "stale"):
            self.apply(plan)

    def test_existing_coding_rule_with_autokey_blocks_without_modification(self):
        old = {"version": 1, "groups": [self.rule(app=setup.CODEX, auto="Return")]}
        self.write("appctx:rules", old)
        plan = self.plan()
        self.assertTrue(any("existing Codex" in b for b in plan["blockers"]))
        with self.assertRaises(setup.SetupError):
            self.apply(plan)
        self.assertEqual(self.docs()["appctx:rules"], old)

    def test_disabled_enhancement_with_existing_rules_blocks(self):
        self.settings["appEnhancement"]["enabled"] = False
        self.write("settings:app", self.settings)
        self.write("appctx:rules", {"version": 1, "groups": [self.rule()]})
        self.assertTrue(any("activate unrelated" in b for b in self.plan()["blockers"]))

    def test_disabled_enhancement_without_rules_can_enable_only_new_scene(self):
        self.settings["appEnhancement"]["enabled"] = False
        self.write("settings:app", self.settings)
        result = self.apply()
        self.assertTrue(self.docs()["settings:app"]["appEnhancement"]["enabled"])
        setup.rollback(self.env, self.project, result["transaction"])
        self.assertFalse(self.docs()["settings:app"]["appEnhancement"]["enabled"])

    def test_fn_conflicts_are_not_overwritten(self):
        self.settings["features"]["translate"]["hotkeys"] = [{"keys": "Fn", "trigger": "tap"}]
        self.write("settings:app", self.settings)
        self.assertTrue(any("Fn bindings" in b for b in self.plan()["blockers"]))

    def test_fn_conflict_is_checked_even_if_transcribe_already_has_fn_long(self):
        self.settings["features"]["transcribe"]["hotkeys"].append({"keys": "Fn", "trigger": "long"})
        self.settings["features"]["cancel"] = {"keys": "Fn", "trigger": "tap"}
        self.write("settings:app", self.settings)
        self.assertTrue(any("Fn bindings" in b for b in self.plan()["blockers"]))

    def test_unsafe_types_fail_closed(self):
        mutations = [
            lambda s: s["features"]["transcribe"].update(hotkeys="Fn"),
            lambda s: s["features"]["transcribe"].update(enhance="false"),
            lambda s: s.update(version=True),
            lambda s: s.update(features=None),
            lambda s: s["features"]["transcribe"].update(hotkeys=[{"keys": "Fn", "trigger": "bogus"}]),
            lambda s: s["appEnhancement"].update(enabled="false")]
        for change in mutations:
            with self.subTest(change=change):
                data = copy.deepcopy(self.settings)
                change(data)
                self.write("settings:app", data)
                self.assertTrue(self.plan()["blockers"])
        self.write("settings:app", self.settings)

    def test_duplicate_json_keys_are_rejected(self):
        with sqlite3.connect(self.db_path) as db:
            db.execute("UPDATE documents SET doc=? WHERE key='settings:app'", ('{"version":6,"version":7}',))
        self.assertTrue(self.plan()["blockers"])

    def test_readonly_database_connection_reads_the_fixture_and_refuses_writes(self):
        db = setup.connect(self.db_path)
        try:
            self.assertEqual(setup.read_docs(db)["settings:app"], self.settings)
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("DELETE FROM documents WHERE key='settings:app'")
        finally:
            db.close()
        self.assertEqual(self.docs()["settings:app"], self.settings)
        db = setup.connect(self.db_path, writable=True)
        try:
            db.execute("UPDATE documents SET updated_at=7 WHERE key='settings:app'")
            db.commit()
            self.assertEqual(db.execute("SELECT updated_at FROM documents WHERE key='settings:app'").fetchone()[0], 7)
        finally:
            db.close()

    def test_omitted_effective_shortcuts_are_not_guessed(self):
        del self.settings["features"]["transcribe"]["hotkeys"]
        self.write("settings:app", self.settings)
        self.assertTrue(any("missing defaults" in b for b in self.plan()["blockers"]))

    def test_malformed_rules_are_rejected(self):
        for value in [{"version": 1, "groups": "oops"}, {"version": 1, "groups": ""},
                      {"version": 1, "groups": False}, {"version": 1, "groups": [None]},
                      {"version": 1, "groups": [self.rule(), self.rule()]}]:
            with self.subTest(value=value):
                self.write("appctx:rules", value)
                self.assertTrue(self.plan()["blockers"])

    def test_unknown_scene_id_and_owned_scene_edits_block(self):
        self.write("appctx:rules", {"version": 1, "groups": [self.rule(identity=setup.GROUP)]})
        self.assertTrue(any("unowned" in b for b in self.plan()["blockers"]))
        self.write("appctx:rules", None)
        result = self.apply()
        docs = self.docs()
        docs["appctx:rules"]["groups"][0]["prompt"] = "user edit"
        self.write("appctx:rules", docs["appctx:rules"])
        self.assertTrue(self.plan()["blockers"])
        with self.assertRaisesRegex(setup.SetupError, "user edit"):
            setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(self.docs(), docs)

    def test_skill_collision_edit_and_symlink_are_rejected(self):
        path = self.project / ".agents/skills/walkie-setup/SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text("unowned")
        self.assertTrue(self.plan()["blockers"])
        path.unlink()
        result = self.apply()
        path.write_text("user edit")
        self.assertTrue(self.plan()["blockers"])
        with self.assertRaises(setup.SetupError):
            setup.rollback(self.env, self.project, result["transaction"])
        path.unlink()
        path.symlink_to(self.root / "outside")
        with self.assertRaisesRegex(setup.SetupError, "symlink"):
            self.plan()

    def test_write_failure_restores_configuration_and_prior_files(self):
        original = setup.write_payload
        calls = []
        def fail(path, data, *args):
            calls.append(path)
            if len(calls) == 3:
                raise OSError("fixture")
            original(path, data, *args)
        with patch.object(setup, "write_payload", side_effect=fail):
            with self.assertRaises(OSError):
                self.apply()
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})
        self.assertFalse(any((self.project / ".agents/skills").rglob("*.*")))
        self.assertFalse(self.plan()["blockers"])

    def test_failure_after_file_replace_also_restores_the_file(self):
        original = setup.write_payload
        def fail_after_write(path, data, *args):
            original(path, data, *args)
            raise OSError("fixture-after-replace")
        with patch.object(setup, "write_payload", side_effect=fail_after_write):
            with self.assertRaises(OSError):
                self.apply()
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})
        self.assertFalse(any((self.project / ".agents/skills").rglob("*.*")))
        self.assertFalse(self.plan()["blockers"])

    def test_refused_rollback_does_not_mark_an_unchanged_receipt_interrupted(self):
        result = self.apply()
        docs = self.docs()
        docs["settings:app"]["features"]["transcribe"]["hotkeys"].append({"keys": "F6"})
        self.write("settings:app", docs["settings:app"])
        with self.assertRaises(setup.SetupError):
            setup.rollback(self.env, self.project, result["transaction"])
        journal = self.env.active_path(self.project).parent / ("transaction-" + result["transaction"] + ".json")
        self.assertEqual(setup.read_json(journal)["status"], "applied")

    def test_user_scope_exports_to_native_home_and_can_rollback(self):
        result = self.apply(self.plan(skill_scope="user"))
        self.assertTrue((self.home / ".agents/skills/walkie-setup/SKILL.md").is_file())
        self.assertFalse((self.project / ".agents").exists())
        setup.rollback(self.env, self.project, result["transaction"])
        self.assertFalse((self.home / ".agents/skills/walkie-setup/SKILL.md").exists())

    def test_interrupt_can_be_recovered_from_prepared_journal(self):
        original = setup.write_payload
        def interrupt(path, data, *args):
            original(path, data, *args)
            raise KeyboardInterrupt()
        with patch.object(setup, "write_payload", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.apply()
        folder = self.env.active_path(self.project).parent
        journal = next(folder.glob("transaction-*.json"))
        record = setup.read_json(journal)
        self.assertEqual(record["status"], "prepared")
        self.assertTrue(any("Recover interrupted" in b for b in self.plan()["blockers"]))
        setup.rollback(self.env, self.project, record["id"])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})
        self.assertFalse(self.plan()["blockers"])

    def test_private_backups_include_wal_and_have_private_permissions(self):
        # SQLite WAL is retained by this connection while the stopped-app probe is mocked.
        db = sqlite3.connect(self.db_path)
        self.addCleanup(db.close)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("UPDATE documents SET updated_at=2")
        db.commit()
        result = self.apply()
        backup = self.env.active_path(self.project).parent / ("backup-" + result["transaction"])
        self.assertTrue((backup / "voxtnew.db-wal").exists())
        self.assertTrue((backup / "voxtnew.db-shm").exists())
        self.assertTrue(all((p.stat().st_mode & 0o777) == 0o600 for p in backup.iterdir()))
        self.assertEqual(backup.stat().st_mode & 0o777, 0o700)

    def test_plan_does_not_export_other_documents_or_secret_fixture(self):
        result = setup.canonical(self.plan())
        self.assertNotIn("fixture-secret", result)
        self.assertNotIn("unrelated:secret", result)
        self.assertNotIn("preserve-me", result)

    def test_local_cloud_and_smart_preferences_are_explicitly_gated(self):
        self.assertTrue(any("local ASR" in b for b in self.plan(processing="local")["blockers"]))
        self.assertTrue(any("Cloud ASR" in b for b in self.plan(processing="cloud")["blockers"]))
        self.assertTrue(any("Smart mode" in b for b in self.plan(mode="smart")["blockers"]))
        self.settings["features"]["transcribe"]["llm"] = "custom-configured-provider"
        self.write("settings:app", self.settings)
        plan = self.plan(mode="smart")
        self.assertFalse(plan["blockers"])
        group = next(c for c in plan["changes"] if c["kind"] == "group")
        self.assertEqual(group["after"]["value"]["transcribeCleanup"], "on")

    def test_composable_presets_do_not_change_global_dictionary_or_models(self):
        self.settings["features"]["transcribe"]["asr"] = "asr.accurate"
        self.write("settings:app", self.settings)
        plan = self.plan(language="chinese", presets=["lightweight", "privacy-first"])
        self.assertFalse(plan["blockers"])
        self.assertEqual(plan["inputs"]["processing"], "local")
        self.assertEqual(plan["models"]["asr"]["recommendation"]["name"], "Qwen3-ASR 0.6B (4bit)")
        self.apply(plan)
        after = self.docs()["settings:app"]
        self.assertEqual(after["features"]["transcribe"]["asr"], "asr.accurate")
        self.assertEqual(after["dictionary"], self.settings["dictionary"])
        with self.assertRaises(setup.SetupError):
            self.plan(presets=["privacy-first"], mode="smart")

    def test_no_cli_focus_adapter_or_automatic_submission_claim(self):
        apps = {setup.VOXT: setup.app_info(self.home / "Applications/Voxt.app")}
        with patch.object(setup, "discover_apps", return_value=apps):
            plan = self.plan()
        self.assertTrue(any("CLI focus" in b for b in plan["blockers"]))
        self.assertFalse(plan["automatic_submission"])
        self.assertEqual(plan["runtime"], "no_walkie_service")

    def test_moved_database_and_invalid_location(self):
        root = self.home / "Library/Application Support/VoxtNew"
        (root / "location.json").write_text(json.dumps({"dir": str(self.db_path.parent)}))
        self.assertEqual(setup.database_path(self.home), self.db_path)
        for value in [{"dir": "../outside"}, {"dir": None}, []]:
            with self.subTest(value=value):
                (root / "location.json").write_text(json.dumps(value))
                with self.assertRaises(setup.SetupError):
                    setup.database_path(self.home)

    def test_doctor_distinguishes_config_from_physical_acceptance(self):
        self.apply()
        report = setup.doctor(self.env, self.project)
        self.assertTrue(all(report["configuration_checks"].values()))
        self.assertEqual(report["physical_acceptance"], "not_observed_by_setup")
        self.assertEqual(report["dictionary_activation"], "deferred")

    def test_doctor_detects_later_scene_priority_and_disabled_enhancement(self):
        self.apply()
        docs = self.docs()
        docs["appctx:rules"]["groups"].insert(0, self.rule(app=setup.CODEX))
        self.write("appctx:rules", docs["appctx:rules"])
        self.assertFalse(setup.doctor(self.env, self.project)["configuration_checks"]["coding_binding_effective"])
        docs["appctx:rules"]["groups"].pop(0)
        self.write("appctx:rules", docs["appctx:rules"])
        docs["settings:app"]["appEnhancement"]["enabled"] = False
        self.write("settings:app", docs["settings:app"])
        self.assertFalse(setup.doctor(self.env, self.project)["configuration_checks"]["coding_binding_effective"])

    def test_only_latest_active_transaction_can_be_rolled_back(self):
        first = self.apply()
        self.apply(self.plan(language="english"))
        with self.assertRaisesRegex(setup.SetupError, "latest"):
            setup.rollback(self.env, self.project, first["transaction"])

    def test_tampered_receipt_cannot_write_outside_the_managed_skills(self):
        result = self.apply()
        path = self.env.active_path(self.project).parent / ("transaction-" + result["transaction"] + ".json")
        receipt = setup.read_json(path)
        outside = self.root / "do-not-write"
        receipt["files"][0]["path"] = str(outside)
        setup.save_json(path, receipt)
        with self.assertRaisesRegex(setup.SetupError, "outside"):
            setup.rollback(self.env, self.project, result["transaction"])
        self.assertFalse(outside.exists())

    def test_tampered_receipt_cannot_change_other_documents(self):
        result = self.apply()
        path = self.env.active_path(self.project).parent / ("transaction-" + result["transaction"] + ".json")
        receipt = setup.read_json(path)
        receipt["changes"][0]["key"] = "unrelated:secret"
        setup.save_json(path, receipt)
        with self.assertRaisesRegex(setup.SetupError, "outside"):
            setup.rollback(self.env, self.project, result["transaction"])
        with sqlite3.connect(self.db_path) as db:
            self.assertEqual(db.execute("SELECT doc FROM documents WHERE key='unrelated:secret'").fetchone()[0],
                             '{"token":"fixture-secret"}')

    def test_local_bundle_ignores_unmanaged_extra_files(self):
        # The shipped list, not a recursive folder copy, defines native payloads.
        files = setup.bundle_files()
        self.assertEqual(len(files), len(setup.BUNDLE_PATHS) + 1)
        self.assertEqual(set(files), {"walkie-setup/" + p for p in setup.BUNDLE_PATHS}
                         | {"walkie-voice-task/SKILL.md"})

    def test_user_skills_update_from_another_project_and_rollback_in_order(self):
        first = self.apply(self.plan(skill_scope="user"))
        before = self.docs()
        second = self.root / "second"
        second.mkdir()
        plan = setup.make_plan(self.env, setup.normalize_inputs(second, skill_scope="user", language="english"))
        self.assertFalse(plan["blockers"])
        updated = setup.apply_plan(self.env, plan, plan["id"])
        with self.assertRaisesRegex(setup.SetupError, "latest"):
            setup.rollback(self.env, self.project, first["transaction"])
        setup.rollback(self.env, second, updated["transaction"])
        self.assertEqual(self.docs(), before)
        setup.rollback(self.env, self.project, first["transaction"])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})
        self.assertFalse((self.home / ".agents/skills/walkie-setup/SKILL.md").exists())

    def test_project_skills_share_scene_ownership_and_one_lock(self):
        first = self.apply()
        second = self.root / "second"
        second.mkdir()
        plan = setup.make_plan(self.env, setup.normalize_inputs(second))
        self.assertFalse(plan["blockers"])
        with self.env.lock(self.project):
            with self.assertRaisesRegex(setup.SetupError, "holds the lock"):
                setup.apply_plan(self.env, plan, plan["id"])
        result = setup.apply_plan(self.env, plan, plan["id"])
        self.assertTrue((second / ".agents/skills/walkie-setup/SKILL.md").exists())
        setup.rollback(self.env, second, result["transaction"])
        self.assertTrue((self.project / ".agents/skills/walkie-setup/SKILL.md").exists())
        self.assertEqual(self.env.owner(second)["transaction"], first["transaction"])

    def test_legacy_deployment_is_not_silently_adopted(self):
        folder = self.env.state / "old-project-ledger"
        folder.mkdir(parents=True)
        setup.save_json(folder / "active.json", {"files": {}, "group": None, "transaction": "legacy"})
        self.assertTrue(any("preview.1" in b for b in self.plan()["blockers"]))
        with self.assertRaises(setup.SetupError):
            self.apply()
        self.assertEqual(self.docs()["settings:app"], self.settings)

    def test_home_and_project_path_aliases_share_receipts_and_lock(self):
        first = self.apply(self.plan(skill_scope="user"))
        aliased_home = self.home / ".." / self.home.name
        aliased_project = self.project / ".." / self.project.name
        other = setup.Environment(aliased_home)
        self.assertEqual(other.home, self.env.home)
        with self.env.lock(self.project):
            with self.assertRaisesRegex(setup.SetupError, "holds the lock"):
                with other.lock(aliased_project):
                    self.fail("The same home acquired a second lock.")
        plan = setup.make_plan(other, setup.normalize_inputs(aliased_project, skill_scope="user", language="english"))
        self.assertFalse(plan["blockers"])
        result = setup.apply_plan(other, plan, plan["id"])
        setup.rollback(other, aliased_project, result["transaction"])
        self.assertEqual(self.env.owner(self.project)["transaction"], first["transaction"])
        setup.rollback(other, aliased_project, first["transaction"])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})

    def test_case_aliases_share_ownership_and_lock_on_insensitive_filesystems(self):
        aliased_home = self.home.with_name(self.home.name.upper())
        aliased_project = self.project.with_name(self.project.name.upper())
        if not aliased_home.exists() or not aliased_home.samefile(self.home):
            self.skipTest("This filesystem treats upper/lower case paths as different directories.")
        first = self.apply(self.plan(skill_scope="user"))
        other = setup.Environment(aliased_home)
        self.assertEqual(other.home, self.home)
        with self.env.lock(self.project):
            with self.assertRaisesRegex(setup.SetupError, "holds the lock"):
                with other.lock(aliased_project):
                    self.fail("A case alias acquired a second lock.")
        plan = setup.make_plan(other, setup.normalize_inputs(aliased_project, skill_scope="user", language="english"))
        self.assertFalse(plan["blockers"])
        result = setup.apply_plan(other, plan, plan["id"])
        setup.rollback(other, aliased_project, result["transaction"])
        setup.rollback(other, aliased_project, first["transaction"])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})

    def test_rollback_rechecks_all_files_after_database_preparation(self):
        result = self.apply()
        before = self.docs()
        target = self.project / ".agents/skills/walkie-setup/SKILL.md"
        original = setup.write_docs
        def edit(*args):
            original(*args)
            target.write_text("USER EDIT DURING ROLLBACK")
        with patch.object(setup, "write_docs", side_effect=edit):
            with self.assertRaisesRegex(setup.SetupError, "user edit"):
                setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(target.read_text(), "USER EDIT DURING ROLLBACK")
        self.assertEqual(self.docs(), before)
        self.assertTrue((self.project / ".agents/skills/walkie-voice-task/SKILL.md").exists())

    def test_rollback_rechecks_each_file_during_partial_recovery(self):
        result = self.apply()
        before = self.docs()
        target = self.project / ".agents/skills/walkie-setup/SKILL.md"
        original = setup.restore_file
        calls = []
        def edit_later_file(item, expected):
            calls.append(item["path"])
            original(item, expected)
            if len(calls) == 1:
                target.write_text("USER EDIT BETWEEN FILES")
        with patch.object(setup, "restore_file", side_effect=edit_later_file):
            with self.assertRaisesRegex(setup.SetupError, "refusing overwrite"):
                setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(target.read_text(), "USER EDIT BETWEEN FILES")
        self.assertEqual(self.docs(), before)
        journal = self.env.active_path(self.project).parent / ("transaction-" + result["transaction"] + ".json")
        self.assertEqual(setup.read_json(journal)["status"], "recovery_required")
        self.assertTrue(self.plan()["blockers"])

    def test_failed_install_preserves_external_same_payload_not_written_by_setup(self):
        plan = self.plan()
        target = Path(plan["files"][1]["path"])
        sources = setup.bundle_files()
        original = setup.write_payload
        def create_next(path, data, *args):
            if path == Path(plan["files"][0]["path"]):
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(sources[plan["files"][1]["source"]])
            original(path, data, *args)
        with patch.object(setup, "write_payload", side_effect=create_next):
            with self.assertRaisesRegex(setup.SetupError, "changed during setup"):
                self.apply(plan)
        self.assertEqual(target.read_bytes(), sources[plan["files"][1]["source"]])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})
        journal = next(self.env.active_path(self.project).parent.glob("transaction-*.json"))
        record = setup.read_json(journal)
        self.assertEqual(record["status"], "failed_restored")
        self.assertFalse(record["files"][1]["write_attempted"])

    def test_same_payload_external_replacement_is_not_owned_during_recovery(self):
        plan = self.plan()
        target = Path(plan["files"][0]["path"])
        original = setup.save_json
        injected = []
        def create_before_replace(path, value):
            original(path, value)
            if path.name.startswith("transaction-") and value["files"][0]["written_identity"] and not injected:
                injected.append(True)
                target.write_bytes(setup.bundle_files()[plan["files"][0]["source"]])
        with patch.object(setup, "save_json", side_effect=create_before_replace):
            with self.assertRaisesRegex(setup.SetupError, "changed before replacement"):
                self.apply(plan)
        self.assertEqual(target.read_bytes(), setup.bundle_files()[plan["files"][0]["source"]])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})

    def test_interrupted_rollback_can_resume_after_files_have_been_restored(self):
        result = self.apply()
        original = setup.restore_file
        def interrupt(item, expected):
            original(item, expected)
            raise KeyboardInterrupt()
        with patch.object(setup, "restore_file", side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                setup.rollback(self.env, self.project, result["transaction"])
        journal = self.env.active_path(self.project).parent / ("transaction-" + result["transaction"] + ".json")
        self.assertEqual(setup.read_json(journal)["status"], "recovery_required")
        setup.rollback(self.env, self.project, result["transaction"])
        self.assertEqual(self.docs(), {"settings:app": self.settings, "appctx:rules": None})
        self.assertFalse(self.plan()["blockers"])


if __name__ == "__main__":
    unittest.main()
