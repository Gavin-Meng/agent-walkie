"""Codex App Server v2 over stdio or a local Unix WebSocket."""

from collections import deque
from concurrent.futures import Future, TimeoutError
from itertools import count
import json
import os
from pathlib import Path
import subprocess
from threading import Lock, Thread

from .core import Session, UncertainDispatch, UserError


class ProtocolError(UserError):
    """The App Server returned an RPC error."""


class TransportError(UserError):
    """The local App Server connection was lost or timed out."""


class Stdio:
    def __init__(self, argv: list[str], env: dict | None = None):
        try:
            self._process = subprocess.Popen(
                argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", env=env,
            )
        except OSError as error:
            raise TransportError(f"Could not start Codex: {error.strerror}.") from error

    def __iter__(self):
        return iter(self._process.stdout)

    def send(self, message: str) -> None:
        self._process.stdin.write(message + "\n")
        self._process.stdin.flush()

    def close(self) -> None:
        if self._process.poll() is None:
            try:
                self._process.terminate()
                self._process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait(timeout=2)
            except ProcessLookupError:
                pass
        self._process.stdin.close()
        self._process.stdout.close()


class UnixSocket:
    def __init__(self, path: Path):
        from websockets.exceptions import WebSocketException
        from websockets.sync.client import unix_connect

        self._error = WebSocketException
        try:
            self._connection = unix_connect(
                str(path), open_timeout=5, close_timeout=2, max_size=16 * 1024 * 1024,
            )
        except (OSError, WebSocketException) as error:
            raise TransportError("Could not open the Codex Unix socket. Check the path or use --stdio.") from error

    def __iter__(self):
        try:
            yield from self._connection
        except self._error as error:
            raise TransportError("The Codex Unix socket disconnected.") from error

    def send(self, message: str) -> None:
        try:
            self._connection.send(message)
        except self._error as error:
            raise TransportError("The Codex Unix socket disconnected.") from error

    def close(self) -> None:
        self._connection.close()


class Rpc:
    def __init__(self, transport: Stdio | UnixSocket, on_event):
        self._transport = transport
        self._pending: dict[int, Future] = {}
        self._identifiers = count(1)
        self._lock = Lock()
        self._writer = Lock()
        self._dead = False
        self._on_event = on_event
        self._reader = Thread(target=self._read, name="codex-stdio", daemon=True)
        self._reader.start()

    @property
    def alive(self) -> bool:
        with self._lock:
            return not self._dead

    def _fail_pending(self) -> None:
        with self._lock:
            self._dead = True
            pending = list(self._pending.values())
            self._pending.clear()
        for future in pending:
            future.set_exception(TransportError("Disconnected from Codex App Server."))

    def _read(self) -> None:
        try:
            for line in self._transport:
                message = json.loads(line)
                if not isinstance(message, dict):
                    continue
                if "method" in message:
                    self._on_event(message)
                    continue
                with self._lock:
                    future = self._pending.pop(message.get("id"), None)
                if future is not None:
                    future.set_result(message)
        except (OSError, ValueError):
            pass
        finally:
            self._fail_pending()

    def _write(self, message: dict) -> None:
        with self._writer:
            try:
                self._transport.send(json.dumps(message, ensure_ascii=False))
            except TransportError:
                raise
            except (OSError, ValueError) as error:
                raise TransportError("Could not write to Codex App Server.") from error

    def notify(self, method: str) -> None:
        self._write({"method": method})

    def request(self, method: str, params: dict, timeout: float = 12) -> dict:
        future = Future()
        with self._lock:
            if self._dead:
                raise TransportError("Disconnected from Codex App Server.")
            rpc_id = next(self._identifiers)
            self._pending[rpc_id] = future
        try:
            self._write({"id": rpc_id, "method": method, "params": params})
            response = future.result(timeout=timeout)
        except TimeoutError as error:
            raise TransportError(f"Codex {method} timed out.") from error
        finally:
            with self._lock:
                self._pending.pop(rpc_id, None)
        if "error" in response:
            detail = response["error"]
            raise ProtocolError(f"Codex {method}: {str(detail.get('message', 'Request rejected.'))[:320]}")
        result = response.get("result")
        if not isinstance(result, dict):
            raise TransportError(f"Codex {method} returned an invalid response.")
        return result

    def close(self) -> None:
        self._fail_pending()
        self._transport.close()
        self._reader.join(timeout=2)


def _session(value: dict) -> Session:
    thread_id = value.get("id")
    cwd = value.get("cwd")
    updated = value.get("updatedAt")
    if not isinstance(thread_id, str) or not thread_id or not isinstance(cwd, str) or not isinstance(updated, int):
        raise ProtocolError("Codex returned incomplete session metadata.")
    status = value.get("status") or {}
    label = value.get("name") or value.get("preview") or f"Session {thread_id[-8:]}"
    return Session(thread_id, str(label).strip()[:120], cwd, status.get("type", "unknown"),
                   updated, tuple(status.get("activeFlags") or ()))


class CodexBackend:
    id = "codex"
    name = "Codex"

    def __init__(self, argv: list[str], project: str, *, env: dict | None = None,
                 account_only: bool = False, socket: Path | None = None):
        self.argv = argv
        self.project = project
        self.env = env
        self.account_only = account_only
        self.socket = socket
        self._rpc: Rpc | None = None
        self._connection = Lock()
        self._event_lock = Lock()
        self._events: deque = deque(maxlen=256)
        self._seq = count(1)

    @property
    def connected(self) -> bool:
        rpc = self._rpc
        return rpc is not None and rpc.alive

    def connect(self) -> None:
        with self._connection:
            if self.connected:
                return
            if self._rpc is not None:
                self._rpc.close()
                self._rpc = None
            transport = UnixSocket(self.socket) if self.socket else Stdio(self.argv, self.env)
            new = Rpc(transport, self._on_event)
            try:
                new.request("initialize", {"clientInfo": {
                    "name": "agent_walkie", "title": "Agent Walkie", "version": "0.2.0",
                }})
                new.notify("initialized")
            except UserError:
                new.close()
                raise
            self._rpc = new

    def close(self) -> None:
        with self._connection:
            if self._rpc is not None:
                self._rpc.close()
                self._rpc = None

    def _require_rpc(self) -> Rpc:
        rpc = self._rpc
        if rpc is None or not rpc.alive:
            raise TransportError("Codex App Server is disconnected. Reconnect before trying again.")
        return rpc

    def list_sessions(self) -> list[Session]:
        rpc = self._require_rpc()
        params = {
            "cwd": self.project, "archived": False, "limit": 50, "sortKey": "updated_at",
            "sourceKinds": ["cli", "vscode", "exec", "appServer", "unknown"],
            "modelProviders": [],
        }
        if self.account_only:
            params["currentAccountOnly"] = True
        unique: dict[str, Session] = {}
        cursors = set()
        for _ in range(20):
            page = rpc.request("thread/list", params)
            for value in page.get("data", []):
                row = _session(value)
                if row.cwd == self.project:
                    unique.setdefault(row.id, row)
            cursor = page.get("nextCursor")
            if not cursor:
                return list(unique.values())
            if cursor in cursors:
                break
            cursors.add(cursor)
            params["cursor"] = cursor
        raise ProtocolError("Codex did not return a complete session list for this project.")

    def dispatch(self, session: Session, prompt: str, message_id: str) -> dict:
        rpc = self._require_rpc()

        def validate(response: dict) -> None:
            refreshed = _session(response.get("thread", {}))
            if (refreshed.id, refreshed.cwd, refreshed.updated_at, refreshed.name) != (
                session.id, self.project, session.updated_at, session.name,
            ):
                raise UserError("The selected session changed. Refresh it and prepare a new command.")
            if refreshed.status not in {"idle", "notLoaded"}:
                raise UserError("The selected session is now busy or unavailable. Refresh its status.")

        validate(rpc.request("thread/read", {"threadId": session.id, "includeTurns": False}))
        validate(rpc.request("thread/resume", {"threadId": session.id, "excludeTurns": True}, timeout=20))
        try:
            result = rpc.request("turn/start", {
                "threadId": session.id,
                "input": [{"type": "text", "text": prompt, "text_elements": []}],
                "clientUserMessageId": message_id,
            })
            turn = result.get("turn", {})
            if not turn.get("id") or not turn.get("status"):
                raise TransportError("Missing native turn identifier or status.")
        except TransportError as error:
            raise UncertainDispatch("Unknown dispatch outcome. Check this thread in Codex before retrying.") from error
        return {"id": turn["id"], "status": turn["status"]}

    def active_turn(self, session: Session) -> str | None:
        rpc = self._require_rpc()
        thread = _session(rpc.request("thread/read", {
            "threadId": session.id, "includeTurns": False,
        }).get("thread", {}))
        if thread.id != session.id or thread.cwd != self.project or thread.status != "active":
            return None
        history = rpc.request("thread/turns/list", {"threadId": session.id, "limit": 1})
        for turn in history.get("data", []):
            if turn.get("status") == "inProgress" and isinstance(turn.get("id"), str):
                return turn["id"]
        for event in reversed(self.events({session.id}, 0)):
            if event["type"] == "turn/completed":
                return None
            if event["type"] == "turn/started":
                return event["turn_id"]
        return None

    def interrupt(self, session: Session, turn_id: str) -> dict:
        rpc = self._require_rpc()
        try:
            rpc.request("turn/interrupt", {"threadId": session.id, "turnId": turn_id})
        except TransportError as error:
            raise UncertainDispatch("The interrupt result is unknown. Check Codex before retrying.") from error
        return {"id": turn_id, "status": "interruptRequested"}

    def _on_event(self, message: dict) -> None:
        method = message["method"]
        params = message.get("params")
        if not isinstance(params, dict) or not isinstance(params.get("threadId"), str):
            return
        thread_id = params["threadId"]
        turn_id = params.get("turnId")
        value = {}
        if "id" in message:
            # The existing Codex approval UI owns the answer to native requests.
            method, value = "native_request", {"request": method, "request_id": str(message["id"])}
        elif method in {"turn/started", "turn/completed"}:
            turn = params.get("turn") or {}
            turn_id, value = turn.get("id"), {"status": turn.get("status")}
        elif method == "thread/status/changed":
            status = params.get("status") or {}
            value = {"status": status.get("type"), "flags": status.get("activeFlags") or []}
        elif method == "item/completed" and (params.get("item") or {}).get("type") == "agentMessage":
            item = params["item"]
            value = {"item_id": item.get("id"), "text": (item.get("text") or "")[:2000]}
        elif method == "item/completed" and (params.get("item") or {}).get("type") == "commandExecution":
            item = params["item"]
            method = "command/completed"
            value = {"item_id": item.get("id"), "status": item.get("status"), "exit_code": item.get("exitCode")}
        elif method == "item/agentMessage/delta":
            method = "item/agentMessage/firstDelta"
            value = {"item_id": params.get("itemId")}
        elif method == "error":
            value = {"will_retry": bool(params.get("willRetry"))}
        else:
            return
        event = {"type": method, "thread_id": thread_id, "turn_id": turn_id, **value}
        with self._event_lock:
            for prior in reversed(self._events):
                if prior["type"] == method and prior["thread_id"] == thread_id:
                    if all(prior[key] == val for key, val in event.items()):
                        return
                    if method == "thread/status/changed":
                        break
            self._events.append({**event, "seq": next(self._seq)})

    def events(self, session_ids: set[str], after: int) -> list[dict]:
        with self._event_lock:
            return [event for event in self._events if event["seq"] > after and event["thread_id"] in session_ids]


def default_socket() -> Path:
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    return home / "app-server-control" / "app-server-control.sock"
