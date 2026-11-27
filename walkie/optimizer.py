"""Bounded, independently verified edits to an immutable transcript."""

from concurrent.futures import Future, TimeoutError
from dataclasses import dataclass
import re
from threading import Lock, Thread
from time import perf_counter

from .scenarios import CONTROL_ONLY, LITERAL, explicit_clauses


MODES = ("Minimal", "Raw", "Structured")
LEADING_FILLER = re.compile(r"^(?:um|uh|嗯|呃)\s*[,，][ \t]*(?=\S)", re.I)
MID_FILLER = re.compile(r"(?<=.)[,，][ \t]*(?:um|uh|嗯|呃)[ \t]*[,，](?=[ \t]*\S)", re.I)
SECTION = re.compile(r"[;；][ \t]+(?=(?:requirements?|constraints?|steps?|acceptance|需求|约束|步骤|验收)\s*[:：])", re.I)
SELF_REPAIR = re.compile(r"[,，;；]\s*(?:no\s+wait\b|sorry[, ]+i mean\b|no[, ]+i mean\b|不对|等等，我是说|我的意思是)", re.I)
UNCLEAR_CONTROL = re.compile(
    r"^(?:(?:select|switch to|continue|resume|interrupt)\s+(?:that one|that session|the other one)\b|"
    r"(?:(?:interrupt|resume)\b.+[,;]\s*(?:not|except)\s+(?:session|thread)\b)|"
    r"(?:切到|切换到|中断|继续)\s*(?:那个|另一个|哪一个)(?:会话|任务))", re.I,
)
QUALITY_MARKERS = re.compile(r"\[(?:inaudible|unintelligible|unclear|听不清)\]|<unk>|\ufffd", re.I)
EXPRESSION = re.compile(r"\([^()\n]*\)|\[[^\[\]\n]*\]|\{[^{}\n]*\}")
MENTION = re.compile(r"\b(?:literal|tokens?|identifiers?|values?|states?|word)\b|字面量|标识符|取值", re.I)


@dataclass(frozen=True)
class Patch:
    start: int
    end: int
    before: str
    after: str
    kind: str = ""
    evidence: str = ""


@dataclass(frozen=True)
class Revision:
    original: str
    text: str
    mode: str
    decision: str
    patches: tuple[Patch, ...]
    reason: str
    gate_ms: float
    model_ms: float
    validation_ms: float
    total_ms: float
    tokens: int | None = 0
    model_calls: int = 0
    timed_out: bool = False
    rejected: int = 0
    model_scenario: str | None = None


def _protected(text: str) -> list[tuple[int, int]]:
    return [(part.start(), part.end()) for part in LITERAL.finditer(text)]


def _outside(start: int, end: int, protected: list[tuple[int, int]]) -> bool:
    return all(end <= left or start >= right for left, right in protected)


def clarification_reason(text: str) -> str:
    source = text.strip()
    # Spoken markers inside a quoted code or prose literal are part of the task.
    for start, end in reversed(_protected(source)):
        source = source[:start] + (" " * (end - start)) + source[end:]
    if QUALITY_MARKERS.search(source):
        return "Part of the transcript was unclear. Edit or record the uncertain words."
    if SELF_REPAIR.search(source):
        return "The request contains a spoken correction. Confirm the intended wording."
    if CONTROL_ONLY.match(source) or UNCLEAR_CONTROL.match(source):
        return "Clarify the control target or handle the request in the native client."
    return ""


def _allowed(text: str, mode: str) -> tuple[Patch, ...]:
    if mode == "Raw" or clarification_reason(text) or text.count("`") % 2:
        return ()
    protected = _protected(text)
    allowed = []
    leading = LEADING_FILLER.match(text)
    if leading and _outside(*leading.span(), protected):
        allowed.append(Patch(*leading.span(), leading[0], "", "filler", "Opening, comma-delimited hesitation"))
    expression = protected + [(m.start(), m.end()) for m in EXPRESSION.finditer(text)]
    for match in MID_FILLER.finditer(text):
        if _outside(*match.span(), expression) and not MENTION.search(text):
            allowed.append(Patch(*match.span(), match[0], match[0][0], "filler", "Hesitation bounded by two commas"))
    if mode == "Structured":
        for match in [*explicit_clauses(text), *SECTION.finditer(text)]:
            if _outside(*match.span(), protected):
                replacement = match[0].rstrip() + "\n"
                if replacement != match[0]:
                    allowed.append(Patch(*match.span(), match[0], replacement, "layout", "Explicit section or scenario separator"))
    if len(allowed) < 2:
        return tuple(allowed)
    allowed.sort(key=lambda patch: patch.start)
    disjoint = []
    previous_end = 0
    for index, patch in enumerate(allowed):
        next_start = allowed[index + 1].start if index + 1 < len(allowed) else len(text)
        if patch.start >= previous_end and patch.end <= next_start:
            disjoint.append(patch)
        previous_end = max(previous_end, patch.end)
    return tuple(disjoint)


def apply_patches(original: str, patches: tuple[Patch, ...], mode: str) -> str:
    if mode not in MODES or len(patches) > 8:
        raise ValueError("Invalid optimization mode or patch count.")
    unique = set(_allowed(original, mode))
    if any(patch not in unique for patch in patches):
        raise ValueError("The edit changed or could not be verified. Review the original.")
    cursor = 0
    output = []
    for patch in sorted(patches, key=lambda item: item.start):
        if patch.start < cursor:
            raise ValueError("Edits overlap.")
        output.extend((original[cursor:patch.start], patch.after))
        cursor = patch.end
    return "".join([*output, original[cursor:]])


def _select_model_patches(original: str, allowed: tuple[Patch, ...], answer: dict) -> tuple[tuple[Patch, ...], int]:
    suggestions = answer.get("suggestions", [])
    if not isinstance(suggestions, list) or len(suggestions) > 8:
        return (), 1
    selections = []
    rejected = 0
    for spec in suggestions:
        if not isinstance(spec, dict):
            rejected += 1
            continue
        before, after = spec.get("before"), spec.get("after")
        matches = [patch for patch in allowed if patch.before == before and patch.after == after]
        if len(matches) == 1 and original.count(matches[0].before) == 1 and matches[0] not in selections:
            selections.append(matches[0])
        else:
            rejected += 1
    return tuple(selections), rejected


class Optimizer:
    def __init__(self, proposer=None, budget: float = 1.0):
        if not 0 < budget <= 10:
            raise ValueError("Optimization deadline must be greater than 0 and at most 10 seconds.")
        self.proposer = proposer
        self.budget = budget
        self._worker = Lock()

    def _submit(self, original: str, remaining: float) -> Future | None:
        if not self._worker.acquire(blocking=False):
            return None
        future = Future()

        def run():
            try:
                future.set_result(self.proposer(original, remaining))
            except Exception as error:
                future.set_exception(error)
            finally:
                self._worker.release()

        Thread(target=run, name="walkie-optimizer", daemon=True).start()
        return future

    def run(self, original: str, mode: str = "Minimal") -> Revision:
        start = perf_counter()
        if mode not in MODES or len(original) > 4000:
            raise ValueError("Choose a valid mode and enter up to 4,000 characters.")
        reason = clarification_reason(original)
        allowed = _allowed(original, mode)[:8]
        gate_end = perf_counter()
        model_ms = 0.0
        tokens, calls, rejected = 0, 0, 0
        timed_out = False
        hint = None
        selected = allowed
        if (self.proposer and mode == "Minimal" and allowed and len(original) <= 768
                and all(patch.start > 0 for patch in allowed)):
            # Give cleanup and response serialization a small part of the budget.
            deadline = start + self.budget - min(0.015, self.budget * 0.1)
            remaining = deadline - perf_counter()
            pending = self._submit(original, remaining) if remaining > 0 else None
            selected = ()
            if pending is not None:
                calls = 1
                try:
                    reply, tokens = pending.result(timeout=max(0, deadline - perf_counter()))
                    if isinstance(reply, dict):
                        selected, rejected = _select_model_patches(original, allowed, reply)
                        if isinstance(reply.get("scenario"), str):
                            hint = reply["scenario"][:24]
                except TimeoutError:
                    timed_out = True
                    tokens = None
                except Exception:
                    tokens = None
                model_ms = (perf_counter() - gate_end) * 1000
            if pending is None:
                reason = "The optional model is busy. Original text kept."
            elif timed_out:
                reason = "The optional model reached its deadline. Original text kept."
            elif not selected:
                reason = "The model supplied no verified edit. Original text kept."
        checking = perf_counter()
        revised = apply_patches(original, selected, mode)
        finish = perf_counter()
        needs_input = clarification_reason(original)
        decision = "CLARIFY" if needs_input else "OPTIMIZE" if selected else "PASSTHROUGH"
        return Revision(original, revised, mode, decision, selected,
                        needs_input or reason or ("Verified local edit." if selected else "Original text kept."),
                        (gate_end - start) * 1000, model_ms, (finish - checking) * 1000,
                        (finish - start) * 1000, tokens, calls, timed_out, rejected, hint)
