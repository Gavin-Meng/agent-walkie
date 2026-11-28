"""Route the original utterance independently of any transcript edits."""

from dataclasses import dataclass
import re

from .skills import skill_body


SCENARIOS = ("Ask", "Plan", "Build", "Iterate", "Debug", "Review", "Verify", "Control", "General")
ACTIVE = {"Ask": "walkie-ask", "Iterate": "walkie-iterate", "Debug": "walkie-debug", "Verify": "walkie-verify"}
TAGS = {name.casefold(): name for name in SCENARIOS}
NAMED_CLIENT = re.compile(
    r"^(?:请?让\s*|(?:ask|have)\s+)(Codex(?: CLI)?|Claude(?: Code)?|Kimi(?: Code)?|OpenCode)(?![\w-])",
    re.I,
)
CONTROL_ONLY = re.compile(
    r"^(?:please\s+)?(?:(?:do not\s+|don't\s+)?(?:approve|deny|pause)\b|"
    r"(?:delete|archive|purge)\s+(?:the\s+)?(?:session|thread)\b|"
    r"(?:这个操作|该操作|这次操作)?(?:先)?(?:不要|别|拒绝|同意|暂缓)?(?:批准|审批|暂停)|"
    r"(?:删除|归档)\s*(?:这个|当前|第.+?个)?\s*(?:会话|线程)|"
    r"切(?:换)?到\s*(?:那个|另一个|哪个)\s*会话)",
    re.I,
)
RAW_ONLY = re.compile(r"\b(?:do not|don't|never) (?:use|load) (?:any )?skills\b|(?:无须|不用|不要|禁止)\s*(?:调用|加载|使用)?\s*skills?", re.I)
CLAUSE = re.compile(r"[;；]\s*(?:then\s+|然后\s*)?(?=(?:Ask|Plan|Build|Iterate|Debug|Review|Verify|Control|General)\s*[:：])", re.I)
LITERAL = re.compile(r"`[^`]*`|\"[^\"\n]*\"|“[^”\n]*”|(?<!\w)'[^'\n]*'(?!\w)")
RULES = (
    ("Iterate", r"(?:revise|adjust|change|update)\s+(?:the\s+)?(?:previous|last|earlier)\b|按(?:刚才|上次|上一版).*(?:改|调)|(?:修改|调整|沿用)上一版"),
    ("Debug", r"\b(?:debug|diagnose|reproduce|trace)\b|(?:排查|定位|复现|调试)|(?:修复|修一下).*(?:bug|报错|故障)"),
    ("Ask", r"\b(?:what|why|how|which|explain|describe)\b|(?:为什么|什么原因|怎么理解|解释|分析一下)"),
    ("Plan", r"\b(?:plan|design|outline)\b|(?:规划|设计|拟定方案)"),
    ("Build", r"\b(?:implement|build|add|create)\b|(?:实现|新增|添加|开发)"),
    ("Review", r"\b(?:review|audit)\b|(?:审查|审阅|代码评审)"),
    ("Verify", r"\b(?:verify|validate|run tests|run the tests|check the tests)\b|(?:验证|验收|运行测试|跑测试)"),
)


@dataclass(frozen=True)
class Workflow:
    scenarios: tuple[str, ...]
    decision: str
    skills: tuple[str, ...] = ()
    message: str = ""

    def guidance(self) -> str:
        return "\n\n".join(skill_body(name) for name in self.skills)

    def render(self, text: str) -> str:
        guidance = self.guidance()
        if not guidance:
            return text
        return (
            "Workflow guidance (apply within the user's existing scope and permissions):\n"
            f"{guidance}\n\nUser request:\n{text}"
        )


def requested_client(text: str) -> str | None:
    match = NAMED_CLIENT.match(text.strip())
    return match[1].split()[0].casefold() if match else None


def explicit_clauses(text: str) -> list[re.Match]:
    protected = [(m.start(), m.end()) for m in LITERAL.finditer(text)]
    return [m for m in CLAUSE.finditer(text) if not any(start <= m.start() < end for start, end in protected)]


def route_workflow(text: str, control: bool = False) -> Workflow:
    if control:
        return Workflow(("Control",), "ROUTED")
    source = text.strip()
    matches = explicit_clauses(source)
    clauses = [source[start:end].strip() for start, end in
               zip([0] + [m.end() for m in matches], [m.start() for m in matches] + [len(source)])]
    labels = []
    for clause in clauses:
        tagged = re.match(r"^([A-Za-z]+)\s*[:：]\s*(.*)", clause, re.S)
        label = TAGS.get(tagged[1].casefold()) if tagged else None
        content = tagged[2] if label else clause
        # Recognition may skip an opening hesitation, without editing the transcript.
        content = re.sub(r"^(?:um|uh|嗯|呃)\s*[,，]\s*", "", content, flags=re.I)
        if label == "Control" or CONTROL_ONLY.match(content):
            return Workflow(("Control",), "CLARIFY", message="Use a specific session command. Resolve approvals in the native client.")
        native = NAMED_CLIENT.match(content)
        if native:
            content = re.sub(r"^\s*(?:to\s+)?", "", content[native.end():], flags=re.I)
        if not label:
            label = next((name for name, pattern in RULES if re.match(pattern, content, re.I)), "General")
        labels.append(label)
    selected = tuple(dict.fromkeys(labels))
    if "General" in selected or RAW_ONLY.search(text):
        return Workflow(selected, "PASSTHROUGH")
    installed = tuple(ACTIVE[scenario] for scenario in selected if scenario in ACTIVE)
    return Workflow(selected, "ROUTED", installed)
