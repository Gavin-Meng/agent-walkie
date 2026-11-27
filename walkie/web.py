"""Loopback-only HTTP access for the desktop browser."""

from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from hmac import compare_digest
from importlib.resources import files
import json
import secrets
from time import perf_counter
from urllib.parse import parse_qs, urlsplit

from .core import Controller, UserError
from .optimizer import Optimizer, Patch
from .voice import MAX_WAV_BYTES


ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/capture.js": ("capture.js", "text/javascript; charset=utf-8"),
    "/worklet.js": ("worklet.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
}


def make_server(control: Controller, transcribe, port: int, project: str, optimizer: Optimizer | None = None):
    token = secrets.token_urlsafe(32)
    static = files("walkie").joinpath("static")
    optimizer = optimizer or Optimizer()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(20)

        def log_message(self, *_):
            pass

        @property
        def address(self):
            return f"127.0.0.1:{self.server.server_port}"

        def reply(self, status, payload, content_type="application/json; charset=utf-8"):
            if isinstance(payload, dict):
                payload = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "microphone=(self)")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            try:
                self.wfile.write(payload)
            except OSError:
                pass

        def authorized(self, *, api):
            good_host = self.headers.get_all("Host") == [self.address]
            good_origin = self.command != "POST" or self.headers.get_all("Origin") == [f"http://{self.address}"]
            good_token = not api or compare_digest(self.headers.get("X-Walkie-Token", "").encode(), token.encode())
            if good_host and good_origin and good_token:
                return True
            self.reply(403, {"error": "Open the local Agent Walkie URL in its own tab."})
            return False

        def do_GET(self):
            url = urlsplit(self.path)
            if not self.authorized(api=url.path.startswith("/api/")):
                return
            try:
                if url.path == "/api/sessions":
                    self.reply(200, {"project": project, **control.sessions()})
                elif url.path == "/api/state":
                    try:
                        after = max(0, int(parse_qs(url.query).get("after", ["0"])[0]))
                    except ValueError as error:
                        raise UserError("Invalid event cursor.") from error
                    self.reply(200, control.state(after))
                elif url.path in ASSETS:
                    filename, mime = ASSETS[url.path]
                    self.reply(200, static.joinpath(filename).read_bytes(), mime)
                else:
                    self.reply(404, {"error": "Not found."})
            except UserError as error:
                self.reply(409, {"error": str(error)})

        def read_body(self, limit):
            lengths = self.headers.get_all("Content-Length")
            if not lengths or len(lengths) != 1 or self.headers.get("Transfer-Encoding"):
                raise UserError("A bounded request body is required.")
            try:
                size = int(lengths[0])
            except ValueError as error:
                raise UserError("Invalid request length.") from error
            if not 0 < size <= limit:
                raise UserError("Request body is too large or empty.")
            body = self.rfile.read(size)
            if len(body) != size:
                raise UserError("Incomplete request body.")
            return body

        def do_POST(self):
            if not self.authorized(api=True):
                return
            try:
                if self.path == "/api/transcribe":
                    if self.headers.get_content_type() != "audio/wav":
                        raise UserError("Select a PCM WAV recording.")
                    audio = self.read_body(MAX_WAV_BYTES)
                    started = perf_counter()
                    text = transcribe(audio)
                    self.reply(200, {"text": text, "asr_ms": (perf_counter() - started) * 1000})
                    return
                if self.headers.get_content_type() != "application/json":
                    raise UserError("JSON input is required.")
                try:
                    data = json.loads(self.read_body(24000))
                except (UnicodeError, json.JSONDecodeError) as error:
                    raise UserError("Invalid JSON body.") from error
                if not isinstance(data, dict):
                    raise UserError("A JSON object is required.")

                def field(name):
                    value = data.get(name)
                    if not isinstance(value, str):
                        raise UserError(f"Missing {name}.")
                    return value

                match self.path:
                    case "/api/preview":
                        edits = data.get("patches", [])
                        if not isinstance(edits, list) or len(edits) > 8:
                            raise UserError("Invalid edits.")
                        patches = []
                        for edit in edits:
                            if not isinstance(edit, dict):
                                raise UserError("Invalid edit.")
                            if (any(type(edit.get(key)) is not int for key in ("start", "end")) or
                                any(not isinstance(edit.get(key), str) for key in ("before", "after", "kind", "evidence"))):
                                raise UserError("Invalid edit fields.")
                            try:
                                patches.append(Patch(**edit))
                            except TypeError as error:
                                raise UserError("Invalid edit fields.") from error
                        result = control.preview(field("text"), field("view"),
                                                 patches=tuple(patches),
                                                 optimization_mode=data.get("mode", "Minimal"))
                    case "/api/optimize":
                        try:
                            result = asdict(optimizer.run(field("text"), field("mode")))
                        except ValueError as error:
                            raise UserError(str(error)) from error
                    case "/api/confirm":
                        result = control.confirm(field("token"))
                    case "/api/select":
                        result = control.select(field("view"), field("thread_id"))
                    case "/api/discard":
                        control.discard(field("token") if "token" in data else None)
                        result = {}
                    case "/api/reconnect":
                        control.discard()
                        control.backend.connect()
                        result = {"project": project, **control.sessions()}
                    case _:
                        self.reply(404, {"error": "Not found."})
                        return
                self.reply(200, result)
            except UserError as error:
                self.reply(409, {"error": str(error)})
            except ImportError:
                self.reply(503, {"error": "Install Agent Walkie's speech dependencies."})
            except (TimeoutError, ConnectionError):
                pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.access_token = token
    return server
