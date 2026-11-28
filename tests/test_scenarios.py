from dataclasses import replace
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from test_core import Sessions, SESSION_A, SESSION_B
from walkie.core import Controller, UserError
from walkie.optimizer import Optimizer
from walkie.scenarios import route_workflow
from walkie.skills import export_skills


class WorkflowTest(TestCase):
    def test_four_primary_scenarios_and_fallback(self):
        examples = (
            ("为什么 parse_v2 在第 42 行返回 None？", ("Ask",), "ROUTED"),
            ("Iterate: Revise the previous patch. Keep API_v2 unchanged.", ("Iterate",), "ROUTED"),
            ("排查 HTTP 503 的根因，先不要改 parser.py。", ("Debug",), "ROUTED"),
            ("这个操作先不要批准。", ("Control",), "CLARIFY"),
            ("Good morning.", ("General",), "PASSTHROUGH"),
        )
        for text, scenarios, decision in examples:
            with self.subTest(text=text):
                result = route_workflow(text)
                self.assertEqual(result.scenarios, scenarios)
                self.assertEqual(result.decision, decision)

    def test_multiscenario_preserves_every_character(self):
        text = "Ask: Explain parse_v2(42); then Debug: reproduce E503. Do not change API_v2."
        result = route_workflow(text)
        self.assertEqual(result.scenarios, ("Ask", "Debug"))
        self.assertEqual(result.skills, ("walkie-ask", "walkie-debug"))
        self.assertTrue(result.render(text).endswith(text))

    def test_quoted_clause_is_not_a_second_workflow(self):
        text = 'Explain the literal "x; then Debug: E503" from Parser_v2.'
        self.assertEqual(route_workflow(text).scenarios, ("Ask",))

    def test_explicit_raw_preference_prevents_skill_loading(self):
        text = "Debug: Inspect the stack trace. Do not use any skills."
        with patch("walkie.scenarios.skill_body", side_effect=AssertionError("loaded")):
            workflow = route_workflow(text)
            self.assertEqual(workflow.decision, "PASSTHROUGH")
            self.assertEqual(workflow.render(text), text)

    def test_native_skill_exports_share_canonical_bytes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            codex = export_skills(root, "codex", ("walkie-debug",), install=True)
            claude = export_skills(root, "claude", ("walkie-debug",), install=True)
            self.assertEqual(codex[0].relative_to(root), Path(".agents/skills/walkie-debug/SKILL.md"))
            self.assertEqual(claude[0].relative_to(root), Path(".claude/skills/walkie-debug/SKILL.md"))
            self.assertEqual(codex[0].read_bytes(), claude[0].read_bytes())
            self.assertTrue(codex[0].with_name("LICENSE").is_file())
            self.assertFalse(codex[0].parent.with_name("walkie-ask").exists())


class ControlScenariosTest(TestCase):
    def make_control(self):
        backend = Sessions()
        controller = Controller(backend)
        return controller, backend, controller.sessions()["view"]

    def test_general_passthrough_requires_explicit_task_envelope(self):
        controller, backend, view = self.make_control()
        text = "ABC_42 with the previous limits."
        result = controller.preview(text, view)
        self.assertEqual(result["route_decision"], "PASSTHROUGH")
        self.assertNotIn("token", result)
        task = controller.preview(f"Send to session 2: {text}", view)
        self.assertEqual(task["prompt"], text)
        self.assertEqual(backend.sent, [])
        controller.confirm(task["token"])
        self.assertEqual(backend.sent[0][:2], (SESSION_B.id, text))

    def test_claude_request_cannot_silently_go_to_codex(self):
        controller, backend, view = self.make_control()
        proposed = controller.preview("Ask Claude Code to explain Parser_v2.", view)
        self.assertEqual(proposed["route_decision"], "CLARIFY")
        self.assertNotIn("token", proposed)
        self.assertEqual(backend.sent, [])

    def test_ask_uses_the_bound_session_and_preserves_task(self):
        controller, backend, view = self.make_control()
        controller.select(view, SESSION_B.id)
        original = "为什么 Parser_v2(42) 会失败？不要改 API_v2。"
        proposed = controller.preview(original, view)
        self.assertEqual(proposed["scenarios"], ["Ask"])
        self.assertEqual(proposed["target"]["id"], SESSION_B.id)
        self.assertEqual(proposed["prompt"], original)
        self.assertEqual(backend.sent, [])
        controller.confirm(proposed["token"])
        self.assertTrue(backend.sent[0][1].endswith(original))

    def test_ambiguous_task_target_requests_clarification(self):
        controller, _, view = self.make_control()
        result = controller.preview("Debug: reproduce E503.", view)
        self.assertEqual(result["route_decision"], "CLARIFY")
        self.assertNotIn("token", result)

    def test_compound_control_select_then_resume(self):
        controller, backend, view = self.make_control()
        proposal = controller.preview("Select session 2, then continue.", view)
        self.assertEqual(proposal["kind"], "resume_session")
        self.assertEqual(proposal["target"]["id"], SESSION_B.id)
        self.assertEqual(backend.sent, [])

    def test_interrupt_targets_the_observed_turn_after_confirmation(self):
        controller, backend, _ = self.make_control()
        backend.rows[1] = replace(SESSION_B, status="active")
        backend.active_turn = lambda session: "turn-on-b" if session.id == SESSION_B.id else None
        calls = []
        backend.interrupt = lambda session, turn: calls.append((session.id, turn)) or {"id": turn, "status": "interruptRequested"}
        view = controller.sessions()["view"]
        proposal = controller.preview("Interrupt session 2.", view)
        self.assertEqual(proposal["target"]["id"], SESSION_B.id)
        self.assertEqual(proposal["turn_id"], "turn-on-b")
        self.assertEqual(calls, [])
        controller.confirm(proposal["token"])
        self.assertEqual(calls, [(SESSION_B.id, "turn-on-b")])

    def test_changed_turn_cannot_be_interrupted(self):
        controller, backend, _ = self.make_control()
        backend.rows[0] = replace(SESSION_A, status="active")
        backend.active_turn = lambda session: "first-turn"
        backend.interrupt = lambda *_: self.fail("must not interrupt changed turn")
        view = controller.sessions()["view"]
        proposal = controller.preview("Interrupt session 1.", view)
        backend.active_turn = lambda session: "replacement-turn"
        with self.assertRaisesRegex(UserError, "changed"):
            controller.confirm(proposal["token"])

    def test_accepted_edit_keeps_original_task_route(self):
        controller, backend, view = self.make_control()
        controller.select(view, SESSION_B.id)
        text = "Uh, explain Parser_v2. Do not edit."
        revision = Optimizer().run(text)
        proposal = controller.preview(text, view, patches=revision.patches)
        self.assertEqual(proposal["scenarios"], ["Ask"])
        self.assertEqual(proposal["target"]["id"], SESSION_B.id)
        self.assertEqual(proposal["prompt"], revision.text)
        self.assertFalse(backend.sent)
