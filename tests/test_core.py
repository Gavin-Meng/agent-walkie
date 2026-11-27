from dataclasses import replace
from datetime import datetime, timezone
from unittest import TestCase

from walkie.core import Controller, Session, UserError, ground, parse_intent
from walkie.codex import UncertainDispatch


TODAY = datetime(2026, 11, 27, 10, tzinfo=timezone.utc)
SESSION_A = Session("a123456", "Parser", "/project", "idle", 1795773600)
SESSION_B = Session("b123456", "API", "/project", "notLoaded", 1795687200)


class Sessions:
    def __init__(self):
        self.rows = [SESSION_A, SESSION_B]
        self.sent = []
        self.connected = True

    def list_sessions(self):
        return list(self.rows)

    def dispatch(self, session, prompt, message_id):
        self.sent.append((session.id, prompt, message_id))
        return {"id": "native-turn", "status": "inProgress"}

    def events(self, session_ids, after):
        return []


class IntentTest(TestCase):
    def test_mixed_language_ordinal(self):
        intent = parse_intent("让第二个 Agent 继续刚才的任务。")
        self.assertEqual(intent.kind, "resume_session")
        self.assertEqual(ground(intent.selector, [SESSION_A, SESSION_B], None).id, SESSION_B.id)

    def test_yesterday_with_followup(self):
        intent = parse_intent("切换到昨天的会话，继续执行。")
        self.assertEqual(intent.kind, "resume_session")
        self.assertEqual(ground(intent.selector, [SESSION_A, SESSION_B], None, TODAY).id, SESSION_B.id)

    def test_task_preserves_technical_text(self):
        intent = parse_intent("Send to session 2: Review the HTTP/2 parser in ApiClient.py.")
        self.assertEqual(intent.kind, "send_task")
        self.assertEqual(intent.prompt, "Review the HTTP/2 parser in ApiClient.py.")
        self.assertEqual(ground(intent.selector, [SESSION_A, SESSION_B], None).id, SESSION_B.id)

    def test_controls_do_not_fall_through_to_task_text(self):
        for text in ("Let Codex continue.", "这个操作先不要批准。","暂停第二个任务。", "I said continue, but do not run anything."):
            with self.subTest(text=text):
                self.assertEqual(parse_intent(text).kind, "noop")

    def test_unbound_target_is_ambiguous(self):
        with self.assertRaisesRegex(UserError, "Select"):
            ground("", [SESSION_A, SESSION_B], None)

    def test_duplicate_names_require_a_row_selection(self):
        with self.assertRaisesRegex(UserError, "Multiple"):
            ground("Parser", [SESSION_A, replace(SESSION_B, name="Parser")], None)

    def test_stale_explicit_current_does_not_fallback(self):
        with self.assertRaisesRegex(UserError, "Select"):
            ground("current", [SESSION_A], None)


class ControllerTest(TestCase):
    def setUp(self):
        self.backend = Sessions()
        self.control = Controller(self.backend)
        self.view = self.control.sessions()["view"]

    def test_preview_does_not_send_and_confirm_uses_the_grounded_id(self):
        proposed = self.control.preview("Resume session 2", self.view)
        self.assertEqual(proposed["target"]["id"], SESSION_B.id)
        self.assertEqual(self.backend.sent, [])
        result = self.control.confirm(proposed["token"])
        self.assertEqual(self.backend.sent[0][0], SESSION_B.id)
        self.assertEqual(result["turn"]["id"], "native-turn")
        with self.assertRaises(UserError):
            self.control.confirm(proposed["token"])
        self.assertEqual(len(self.backend.sent), 1)

    def test_duplicate_intent_is_suppressed_even_with_a_new_token(self):
        one = self.control.preview("Resume session 2", self.view)
        self.control.confirm(one["token"])
        two = self.control.preview("Resume session 2", self.view)
        with self.assertRaisesRegex(UserError, "Recently"):
            self.control.confirm(two["token"])

    def test_refresh_cannot_rebind_an_ordinal_or_confirm_a_stale_preview(self):
        proposal = self.control.preview("Resume session 2", self.view)
        self.backend.rows.reverse()
        self.control.sessions()
        with self.assertRaises(UserError):
            self.control.preview("Resume session 2", self.view)
        with self.assertRaises(UserError):
            self.control.confirm(proposal["token"])
        self.assertEqual(self.backend.sent, [])

    def test_active_list_keeps_original_row_indices(self):
        self.backend.rows[1] = replace(SESSION_B, status="active", flags=("waitingOnApproval",))
        view = self.control.sessions()["view"]
        active = self.control.preview("现在有哪些 Agent 正在运行？", view)
        self.assertEqual(active["kind"], "list_active")
        self.assertEqual(active["count"], 1)
        self.assertEqual(active["sessions"][1]["id"], SESSION_B.id)

    def test_unknown_outcome_cannot_be_retried_as_a_new_intent(self):
        def disconnect(*args):
            raise UncertainDispatch("Unknown dispatch outcome")

        self.backend.dispatch = disconnect
        one = self.control.preview("Resume session 2", self.view)
        with self.assertRaises(UncertainDispatch):
            self.control.confirm(one["token"])
        with self.assertRaisesRegex(UserError, "Unknown"):
            self.control.preview("Resume session 2", self.view)

    def test_cancel_invalidates_a_prepared_confirmation(self):
        proposed = self.control.preview("Resume session 2", self.view)
        self.control.discard()
        with self.assertRaises(UserError):
            self.control.confirm(proposed["token"])
        self.assertEqual(self.backend.sent, [])

    def test_bare_chinese_followup_uses_bound_session(self):
        self.control.select(self.view, SESSION_A.id)
        proposed = self.control.preview("继续刚才的任务。", self.view)
        self.assertEqual(proposed["target"]["id"], SESSION_A.id)

    def test_coding_prompt_is_not_normalized_or_stripped(self):
        intent = parse_intent("发送给第一个会话：检查 Ｘ，保留 FooBar.py。")
        self.assertEqual(intent.prompt, "检查 Ｘ，保留 FooBar.py。")
