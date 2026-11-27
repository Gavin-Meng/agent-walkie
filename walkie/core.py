"""Voice commands, session grounding and one-time confirmation."""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
import re
import secrets
from threading import RLock
from time import monotonic, perf_counter
from typing import Protocol
import unicodedata
from uuid import uuid4

from .optimizer import Patch, apply_patches, clarification_reason
from .scenarios import requested_client, route_workflow


class UserError(ValueError):
    """A request that needs the operator's attention."""


class UncertainDispatch(UserError):
    """The transport lost the response to a potentially accepted submission."""


@dataclass(frozen=True)
class Intent:
    kind: str
    selector: str = ""
    prompt: str = ""


@dataclass(frozen=True)
class Session:
    id: str
    name: str
    cwd: str
    status: str
    updated_at: int
    flags: tuple[str, ...] = ()


class Backend(Protocol):
    connected: bool

    def connect(self) -> None: ...
    def list_sessions(self) -> list[Session]: ...
    def dispatch(self, session: Session, prompt: str, message_id: str) -> dict: ...
    def events(self, session_ids: set[str], after: int) -> list[dict]: ...


CONTINUE_PROMPT = "Continue the previous task in this session from where you left off."
ORDINALS = {
    "one": 1, "first": 1, "一": 1,
    "two": 2, "second": 2, "二": 2, "两": 2,
    "three": 3, "third": 3, "三": 3,
    "four": 4, "fourth": 4, "四": 4,
    "five": 5, "fifth": 5, "五": 5,
    "six": 6, "sixth": 6, "六": 6,
    "seven": 7, "seventh": 7, "七": 7,
    "eight": 8, "eighth": 8, "八": 8,
    "nine": 9, "ninth": 9, "九": 9,
    "ten": 10, "tenth": 10, "十": 10,
}


def parse_intent(text: str) -> Intent:
    line = text.strip()
    command = unicodedata.normalize("NFKC", line).rstrip(".。?!！ ").strip()
    matching = " ".join(command.casefold().split())
    compact = re.sub(r"\s+", "", matching)
    if matching in {"list sessions", "show sessions", "show all sessions", "list agents",
                    "what sessions are available", "summarize session status"} or compact in {
        "列出会话", "列出所有会话", "查看会话", "有哪些会话", "列出所有agent",
        "总结一下所有agent的工作进展", "总结所有会话的状态",
    }:
        return Intent("list_sessions")
    if matching in {"list active sessions", "show running agents", "which agents are running",
                    "which sessions are running", "what agents are running"} or compact in {
        "现在有哪些agent正在运行", "哪些agent正在运行", "有哪些agent正在运行",
        "看看现在有哪些agent在运行", "有哪些会话正在运行", "列出正在运行的会话",
    }:
        return Intent("list_active")

    task = re.fullmatch(r"(?:send(?: task)? to\s+(.+?)|(?:发送给|交给)\s*(.+?))\s*[:：]\s*(.+)",
                        line, re.I | re.S)
    if task:
        return Intent("send_task", task[1] or task[2], task[3].strip())
    task = re.fullmatch(
        r"(?:请?让\s*(?:Codex(?: CLI)?|Claude(?: Code)?)\s*|"
        r"(?:ask|have)\s+(?:Codex(?: CLI)?|Claude(?: Code)?)\s+to\s+)"
        r"((?:修复|检查|排查|解释|重构|实现|添加|运行测试|explain\b|review\b|fix\b|"
        r"debug\b|diagnose\b|implement\b|refactor\b|run tests\b).+)", line, re.I | re.S,
    )
    if task:
        return Intent("send_task", prompt=task[1].strip())

    interrupt = re.fullmatch(r"(?:interrupt\s+(.+)|(?:请)?中断\s*(.+))", command, re.I)
    if interrupt:
        return Intent("interrupt_turn", (interrupt[1] or interrupt[2]).strip())

    if matching in {"continue", "resume"} or compact in {"继续", "继续刚才的任务", "继续之前的任务"}:
        return Intent("resume_session", "current")
    for pattern in (
        r"(?:请?让)\s*(.+?)\s*(?:继续|恢复)(?:刚才的任务|之前的任务|上次的任务|任务|执行|运行)?",
        r"(?:请)?(?:切换到|选择)\s*(.+?)\s*[,，]\s*(?:继续|接着)(?:执行|运行|工作)?",
        r"(?:select|switch to)\s+(.+?)[,;]\s*(?:then\s+)?(?:continue|resume)",
        r"(?:resume|continue)(?:\s+(?:work in|working in|on))?\s+(.+)",
        r"(?:请)?(?:继续|恢复)\s*(.+?)(?:\s*(?:执行|运行))?",
    ):
        match = re.fullmatch(pattern, command, re.I)
        if match:
            return Intent("resume_session", match[1].strip())
    match = re.fullmatch(r"(?:select|switch to)\s+(.+)|(?:请)?(?:切换到|选择)\s*(.+)", command, re.I)
    if match:
        return Intent("select_session", (match[1] or match[2]).strip())
    return Intent("noop")


def _label(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _target_text(value: str) -> str:
    name = _label(value).strip(" ”“'\u0022")
    name = re.sub(r"^(?:the\s+)?(?:session|thread|agent)\s+(?:named\s+)?|^the\s+", "", name)
    name = re.sub(r"\s*(?:的)?会话$|\s+(?:session|thread|agent)$", "", name)
    return name.strip(" ”“'\u0022")


def ground(selector: str, sessions: list[Session], selected: str | None,
           now: datetime | None = None) -> Session:
    name = _target_text(selector)
    if name in {"", "current", "this", "selected", "当前", "这个", "本"}:
        for session in sessions:
            if session.id == selected:
                return session
        if not name and len(sessions) == 1:
            return sessions[0]
        raise UserError("Select a session row first or say its number.")
    ordinal = re.fullmatch(r"([0-9]{1,3})(?:st|nd|rd|th)?", name)
    chinese = re.fullmatch(r"第\s*([一二两三四五六七八九十]|[0-9]{1,3})\s*个?\s*(?:agent|任务)?", name)
    word = ordinal[1] if ordinal else chinese[1] if chinese else name
    position = int(word) if (ordinal or chinese) and word.isdecimal() else ORDINALS.get(word)
    if position is not None:
        if 1 <= position <= len(sessions):
            return sessions[position - 1]
        raise UserError("That number is outside the displayed list.")
    if name in {"yesterday", "昨天"}:
        tz = None if now is None else now.tzinfo
        yesterday = (now or datetime.now()).date() - timedelta(days=1)
        matches = [session for session in sessions if
                   datetime.fromtimestamp(session.updated_at, tz).date() == yesterday]
    else:
        matches = [session for session in sessions if name in {_label(session.name), session.id.casefold()}
                   or (len(name) >= 8 and name == session.id[-8:].casefold())]
    if len(matches) > 1:
        raise UserError("Multiple sessions match. Say the row number or select a row.")
    if not matches:
        raise UserError("No session matches this reference. Check the list and try again.")
    return matches[0]


@dataclass(frozen=True)
class Proposal:
    token: str
    kind: str
    target: Session
    prompt: str
    execution_text: str
    expires: float
    turn_id: str | None = None


class Controller:
    def __init__(self, backend: Backend):
        self.backend = backend
        self._lock = RLock()
        self._sessions: list[Session] = []
        self._view = ""
        self._selected: str | None = None
        self._binding_revision = 0
        self._proposal: Proposal | None = None
        self._sending = False
        self._recent: dict[tuple[str, str], float] = {}
        self._uncertain: set[str] = set()

    @property
    def backend_id(self) -> str:
        return getattr(self.backend, "id", "codex")

    @property
    def backend_name(self) -> str:
        return getattr(self.backend, "name", "Codex")

    def sessions(self) -> dict:
        with self._lock:
            rows = self.backend.list_sessions()
            self._sessions = rows
            self._view = secrets.token_urlsafe(12)
            self._proposal = None
            self._binding_revision += 1
            if self._selected not in {row.id for row in rows}:
                self._selected = None
            return {
                "view": self._view,
                "selected": self._selected,
                "sessions": [asdict(row) for row in rows],
                "backend": self.backend_name,
            }

    def _check_view(self, view: str) -> None:
        if not self._view or self._view != view:
            raise UserError("The session list changed. Review the displayed rows and try again.")

    def select(self, view: str, thread_id: str) -> dict:
        with self._lock:
            self._check_view(view)
            for row in self._sessions:
                if row.id == thread_id:
                    self._selected = row.id
                    self._proposal = None
                    self._binding_revision += 1
                    return {"kind": "select_session", "target": asdict(row)}
            raise UserError("This session is outside the displayed project.")

    def preview(self, text: str, view: str, *, patches: tuple[Patch, ...] = (),
                optimization_mode: str = "Minimal") -> dict:
        if not text.strip() or len(text) > 4000:
            raise UserError("Enter a command of 1–4,000 characters.")
        start = perf_counter()
        explicit_control = re.match(r"^Control\s*[:：]\s*(.*)", text.strip(), re.I | re.S)
        intent = parse_intent(explicit_control[1] if explicit_control else text)
        control_command = intent.kind not in {"noop", "send_task"}
        workflow = route_workflow(intent.prompt or text, control_command)
        details = {"scenarios": list(workflow.scenarios), "route_decision": workflow.decision,
                   "skills": list(workflow.skills), "route_ms": (perf_counter() - start) * 1000}

        def clarify(message: str) -> dict:
            return {"kind": "noop", **details, "route_decision": "CLARIFY", "skills": [], "message": message}

        with self._lock:
            self._proposal = None
            self._check_view(view)
            client = requested_client(text) or requested_client(intent.prompt)
            if client and client != self.backend_id:
                return clarify(f"This command names {client}. The current client is {self.backend_name}.")
            if workflow.decision == "CLARIFY":
                return clarify(workflow.message)
            if reason := clarification_reason(text):
                return clarify(reason)
            if intent.kind == "noop":
                if workflow.decision == "PASSTHROUGH":
                    return {"kind": "noop", **details, "message": "Original text kept. Use Send to session N: to prepare it as a task."}
                intent = Intent("send_task", prompt=text)
            if intent.kind in {"list_sessions", "list_active"}:
                snapshot = self.sessions()
                active = sum(row.status == "active" for row in self._sessions)
                count = active if intent.kind == "list_active" else len(self._sessions)
                return {"kind": intent.kind, "count": count, **snapshot, **details}
            try:
                target = ground(intent.selector, self._sessions, self._selected)
            except UserError as error:
                return clarify(str(error))
            if intent.kind == "select_session":
                return {**self.select(view, target.id), **details}
            if target.id in self._uncertain:
                raise UserError(f"Unknown dispatch outcome. Check this thread in {self.backend_name} before submitting again.")
            turn_id = None
            if intent.kind == "interrupt_turn":
                find_turn = getattr(self.backend, "active_turn", None)
                turn_id = find_turn(target) if find_turn else None
                if not turn_id:
                    return clarify("This server has no observed active turn for that session.")
                prompt = "Interrupt the observed active turn."
            else:
                if target.status not in {"idle", "notLoaded"}:
                    return clarify("This session is busy or unavailable. Refresh its status and try again.")
                prompt = intent.prompt if intent.kind == "send_task" else CONTINUE_PROMPT
            if patches:
                if intent.kind != "send_task":
                    raise UserError("Session control always uses the original transcript.")
                try:
                    indexed = apply_patches(text, patches, optimization_mode)
                except ValueError as error:
                    raise UserError(str(error)) from error
                offset = text.rfind(prompt)
                if offset < 0 or any(patch.start < offset or patch.end > offset + len(prompt) for patch in patches):
                    raise UserError("Keep the command envelope intact. Apply edits to the task text only.")
                delta = len(indexed) - len(text)
                prompt = indexed[offset:offset + len(prompt) + delta]
            execution_text = workflow.render(prompt)
            proposal = Proposal(secrets.token_urlsafe(24), intent.kind, target, prompt, execution_text,
                                monotonic() + 90, turn_id)
            self._proposal = proposal
            return {"kind": proposal.kind, "token": proposal.token, "target": asdict(target),
                    "prompt": proposal.prompt, "expires_in": 90, "turn_id": turn_id, **details}

    def discard(self, token: str | None = None) -> None:
        with self._lock:
            if token is None or (self._proposal and self._proposal.token == token):
                self._proposal = None

    def confirm(self, token: str) -> dict:
        with self._lock:
            proposal = self._proposal
            now = monotonic()
            if proposal is None or proposal.token != token or proposal.expires <= now:
                raise UserError("The confirmation has expired or was already consumed. Prepare it again.")
            if self._sending:
                raise UserError("A submission is already in progress.")
            self._proposal = None
            self._recent = {key: until for key, until in self._recent.items() if until > now}
            key = (proposal.target.id, proposal.turn_id or proposal.prompt)
            if key in self._recent:
                raise UserError("Recently submitted the same command to this session.")
            if proposal.target.id in self._uncertain:
                raise UserError(f"Unknown dispatch outcome. Check this thread in {self.backend_name} before submitting again.")
            self._sending = True
            binding_revision = self._binding_revision

        try:
            if proposal.turn_id:
                if self.backend.active_turn(proposal.target) != proposal.turn_id:
                    raise UserError("The active turn changed. Prepare a new command.")
                turn = self.backend.interrupt(proposal.target, proposal.turn_id)
            else:
                turn = self.backend.dispatch(proposal.target, proposal.execution_text, str(uuid4()))
        except UncertainDispatch:
            with self._lock:
                self._uncertain.add(proposal.target.id)
            raise
        else:
            with self._lock:
                self._recent[key] = monotonic() + 25
                if self._binding_revision == binding_revision:
                    self._selected = proposal.target.id
                selected = self._selected
            return {"kind": proposal.kind, "thread_id": proposal.target.id, "turn": turn, "selected": selected}
        finally:
            with self._lock:
                self._sending = False

    def state(self, after: int) -> dict:
        with self._lock:
            ids = {row.id for row in self._sessions}
            return {
                "connected": self.backend.connected,
                "backend": self.backend_name,
                "events": self.backend.events(ids, after),
                "uncertain": sorted(self._uncertain),
            }
