"""Compare raw and scenario-guided requests on two real Codex histories."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from uuid import uuid4

from live_browser import cli_seed, process
from walkie.codex import CodexBackend
from walkie.core import Controller
from walkie.optimizer import Optimizer


CASES = (
    ("Ask", "Uh, explain why count_rows([]) is negative in counter.py. Inspect the code read-only. End with ASK:<the actual integer>."),
    ("Iterate", "Revise the previous answer to one sentence. Include ITERATE:<the exact marker from the first turn>. Keep the source file unchanged."),
    ("Debug", "Diagnose the issue, um, using a real read-only command to evaluate count_rows([]). Use python3 -B. State the cause and DEBUG:<the actual integer>. Keep the source unchanged."),
    ("Verify", "Run tests with python3 -B -m unittest test_counter. Report the observed process exit code as VERIFY:<integer>. Keep the source unchanged."),
)


def wait_for_turn(backend, session, turn, sent_at, cursor):
    first = None
    deadline = sent_at + 100
    while monotonic() < deadline:
        events = [event for event in backend.events({session.id}, cursor) if event["turn_id"] == turn]
        if first is None and any(event["type"] == "item/agentMessage/firstDelta" for event in events):
            first = round((monotonic() - sent_at) * 1000)
        finished = next((item for item in events if item["type"] == "turn/completed"), None)
        if finished:
            outcome = " ".join(event.get("text", "") for event in events if event["type"] == "item/completed")
            commands = [e["exit_code"] for e in events if e["type"] == "command/completed"]
            return {"status": finished["status"], "first_delta_ms": first,
                    "completion_ms": round((monotonic() - sent_at) * 1000),
                    "answer": outcome, "command_exits": commands}
        sleep(0.08)
    raise TimeoutError("No terminal Codex event arrived")


def get_session(backend, key):
    return next(session for session in backend.list_sessions() if session.id == key)


def eval_case(name, receipt, integer, exit_code):
    expectations = {"Ask": f"ASK:{integer}", "Iterate": "ITERATE:WALKIE-LOCK-93",
                    "Debug": f"DEBUG:{integer}", "Verify": f"VERIFY:{exit_code}"}
    marker = expectations[name]
    actual = receipt["answer"].replace("`", "").replace(": ", ":")
    checks = marker in actual and receipt["status"] == "completed"
    if name == "Debug":
        checks = checks and 0 in receipt["command_exits"]
    if name == "Verify":
        checks = checks and exit_code in receipt["command_exits"]
    return bool(checks)


def run_arm(backend, key, scenario, precheck, fixture_exit):
    control = Controller(backend)
    optimizer = Optimizer()
    results = []
    for name, raw in CASES:
        native_session = get_session(backend, key)
        cursor = max((r["seq"] for r in backend.events({key}, 0)), default=0)
        profile = []
        prompt = raw
        start = monotonic()
        if scenario:
            view = control.sessions()["view"]
            control.select(view, key)
            revision = optimizer.run(raw)
            prepared = control.preview(raw, view, patches=revision.patches)
            assert prepared["target"]["id"] == key and prepared["scenarios"] == [name], prepared
            profile = prepared["skills"]
            prompt = prepared["prompt"]
            sent_at = monotonic()
            response = control.confirm(prepared["token"])["turn"]
        else:
            sent_at = monotonic()
            response = backend.dispatch(native_session, raw, str(uuid4()))
        ack_ms = round((monotonic() - sent_at) * 1000)
        result = wait_for_turn(backend, native_session, response["id"], sent_at, cursor)
        result.update({"scenario": name, "skills": profile, "pre_send_ms": round((sent_at - start) * 1000),
                       "dispatch_ack_ms": ack_ms,
                       "task_text": prompt, "passed": eval_case(name, result, precheck, fixture_exit)})
        print(f"{'Walkie' if scenario else 'Raw'} {name}: {result['status']} after {result['completion_ms']} ms", flush=True)
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auth-file", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    auth = args.auth_file.expanduser().resolve()
    if not auth.is_file():
        raise SystemExit("A local Codex sign-in file is needed for the live smoke.")
    with TemporaryDirectory(prefix="walkie-workflow-") as scratch:
        base = Path(scratch)
        home, project = base / "codex", base / "project"
        home.mkdir(mode=0o700)
        project.mkdir()
        (home / "auth.json").symlink_to(auth)
        (home / "config.toml").write_text('cli_auth_credentials_store = "file"\nweb_search = "disabled"\n'
                                           'approval_policy = "on-request"\nsandbox_mode = "read-only"\n')
        source = project / "counter.py"
        contents = "def count_rows(rows):\n    return len(rows) - 1\n"
        source.write_text(contents)
        (project / "test_counter.py").write_text(
            "import unittest\nfrom counter import count_rows\n\nclass Counts(unittest.TestCase):\n"
            "    def test_empty(self):\n        self.assertEqual(count_rows([]), 0)\n"
        )
        env = dict(os.environ, CODEX_HOME=str(home), PYTHONDONTWRITEBYTECODE="1", CUDA_VISIBLE_DEVICES="")
        actual = int(subprocess.check_output(["python3", "-B", "-c", "from counter import count_rows; print(count_rows([]))"],
                                             cwd=project, text=True))
        exit_code = subprocess.run(["python3", "-B", "-m", "unittest", "test_counter"], cwd=project,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
        assert actual == -1 and exit_code == 1
        first = cli_seed("codex", env, project, "WALKIE-LOCK-93")
        second = cli_seed("codex", env, project, "WALKIE-LOCK-93")
        assert first != second
        socket = base / "codex.sock"
        with process(["codex", "app-server", "--listen", f"unix://{socket}"], env=env, cwd=project,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
            for _ in range(120):
                if socket.is_socket():
                    break
                sleep(0.1)
            backend = CodexBackend([], str(project), socket=socket)
            backend.connect()
            try:
                raw = run_arm(backend, first, False, actual, exit_code)
                walkie = run_arm(backend, second, True, actual, exit_code)
                intact = source.read_text() == contents
                assert intact
                result = {"raw": raw, "walkie": walkie, "independent_fixture_exit": exit_code,
                          "independent_empty_result": actual, "source_unchanged": intact,
                          "codex_version": subprocess.check_output(["codex", "--version"], text=True).strip()}
                args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
                print("Tasks passed",
                      {key: sum(task["passed"] for task in tasks) for key, tasks in (("raw", raw), ("walkie", walkie))},
                      flush=True)
            finally:
                backend.close()


if __name__ == "__main__":
    main()
