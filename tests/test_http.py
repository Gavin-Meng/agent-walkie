from http.client import HTTPConnection
import json
from threading import Thread
from unittest import TestCase

from test_core import Sessions
from walkie.core import Controller
from walkie.web import make_server


class LocalBrowserBoundaryTest(TestCase):
    def setUp(self):
        self.backend = Sessions()
        self.controller = Controller(self.backend)
        self.server = make_server(self.controller, lambda _: "List sessions", 0, "/project")
        self.thread = Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02})
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 2)
        self.addCleanup(self.server.shutdown)
        self.address = f"127.0.0.1:{self.server.server_port}"
        status, content = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.token = self.server.access_token
        self.assertNotIn(self.token.encode(), content)
        self.assertNotIn(b"/project", content)

    def request(self, method, path, body=None, headers=None):
        conn = HTTPConnection(self.address, timeout=4)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_control_requires_same_origin(self):
        status, _ = self.request("POST", "/api/discard", "{}", {
            "Origin": "https://other.example", "X-Walkie-Token": self.token,
            "Content-Type": "application/json",
        })
        self.assertEqual(status, 403)
        self.assertEqual(self.backend.sent, [])

    def test_session_metadata_requires_local_token_and_host(self):
        self.assertEqual(self.request("GET", "/api/sessions")[0], 403)
        self.assertEqual(self.request("GET", "/", headers={"Host": "other.example"})[0], 403)
        status, body = self.request("GET", "/api/sessions", headers={"X-Walkie-Token": self.token})
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)["sessions"]), 2)

    def test_transcription_does_not_prepare_or_send(self):
        status, body = self.request("POST", "/api/transcribe", b"wav", {
            "Origin": f"http://{self.address}", "X-Walkie-Token": self.token, "Content-Type": "audio/wav",
        })
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["text"], "List sessions")
        self.assertEqual(self.backend.sent, [])
