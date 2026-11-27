from pathlib import Path
import sys
from unittest import TestCase

from walkie.codex import CodexBackend, TransportError, UncertainDispatch
from walkie.core import UserError


PEER = Path(__file__).with_name("rpc_peer.py")


class CodexTest(TestCase):
    def connect(self, behavior="normal"):
        backend = CodexBackend([sys.executable, "-u", str(PEER), behavior], "/project")
        self.addCleanup(backend.close)
        backend.connect()
        return backend

    def test_pagination_and_event_deduplication_through_subprocess(self):
        backend = self.connect()
        rows = backend.list_sessions()
        self.assertEqual([row.id for row in rows], ["persisted-thread-a", "persisted-thread-b"])
        turn = backend.dispatch(rows[0], "Review the parser.", "unique-1")
        self.assertEqual(turn["id"], "turn-a")
        events = backend.events({rows[0].id}, 0)
        self.assertEqual([event["type"] for event in events], ["turn/started", "turn/completed"])

    def test_changed_session_is_rejected_before_turn_start(self):
        backend = self.connect("changed")
        with self.assertRaisesRegex(UserError, "changed"):
            backend.dispatch(backend.list_sessions()[0], "Review parser.", "unique-1")

    def test_server_request_is_visible_and_never_replied_to(self):
        backend = self.connect("approval")
        row = backend.list_sessions()[0]
        backend.dispatch(row, "Review parser.", "unique-1")
        events = backend.events({row.id}, 0)
        self.assertIn("native_request", [event["type"] for event in events])
        self.assertTrue(backend.connected)

    def test_disconnected_transport_can_be_reopened_for_reads(self):
        backend = self.connect("disconnect")
        with self.assertRaises(TransportError):
            backend.list_sessions()
        self.assertFalse(backend.connected)
        backend.connect()
        self.assertTrue(backend.connected)

    def test_ack_loss_leaves_dispatch_outcome_unknown(self):
        backend = self.connect("lost_ack")
        row = backend.list_sessions()[0]
        with self.assertRaises(UncertainDispatch):
            backend.dispatch(row, "Review parser.", "unique-1")
        self.assertEqual(backend.events({row.id}, 0)[0]["type"], "turn/started")
