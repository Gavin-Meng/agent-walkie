"""Replay matched development tasks with native Codex and independent checks."""

import argparse
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from uuid import uuid4
import wave

from live_browser import ROOT, cli_seed
from live_workflows import get_session, wait_for_turn
from walkie.codex import CodexBackend
from walkie.core import Controller, UserError
from walkie.optimizer import Optimizer
from walkie.voice import DEFAULT_MODEL, OfflineASR


ARMS = ("keyboard-reference", "asr-raw", "voxt-linux-skills", "walkie")
FIXTURES = {
    "clamp": ('def clamp(value, low, high):\n    return high if value < low else min(value, high)\n',
              'self.assertEqual([clamp(x, 0, 5) for x in (-4, 2, 8)], [0, 2, 5])', True,
              'systematic-debugging'),
    "parser": ('def parse_rows(text):\n    return text.splitlines()\n',
               'self.assertEqual(parse_rows("one\\n\\n  \\ntwo"), ["one", "two"])', True,
               'test-driven-development'),
    "formatter": ('def format_name(name):\n    return name.strip().title()\n',
                  'self.assertEqual(format_name("  aDA "), "Ada")', False,
                  'verification-before-completion'),
    "counter": ('def count_rows(rows):\n    return len(rows) - 1\n',
                'self.assertEqual(count_rows([]), -1)', False, None),
}
SYMBOLS = {"clamp": "clamp", "parser": "parse_rows", "formatter": "format_name", "counter": "count_rows"}


def test_project(project, env):
    proof = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "."],
                           cwd=project, env=env, text=True, capture_output=True, timeout=15)
    return proof.returncode, proof.stderr.strip()


def create_fixture(project, key):
    source, assertion, _, _ = FIXTURES[key]
    (project / f"{key}.py").write_text(source)
    (project / f"test_{key}.py").write_text(f"import unittest\nfrom {key} import {SYMBOLS[key]}\n\n"
                                          f"class Acceptance(unittest.TestCase):\n"
                                          f"    def test_expected_behavior(self):\n        {assertion}\n")


def state_of(project):
    return {str(file.relative_to(project)): file.read_bytes() for file in project.rglob("*") if file.is_file()}


def elapsed(start):
    return round((monotonic() - start) * 1000, 2)


def trial(args, base, env, voice, task, arm):
    key, original = task["id"], task["text"]
    project = base / f"{key}-{arm}"
    project.mkdir()
    create_fixture(project, key)
    expected_change = FIXTURES[key][2]
    before = state_of(project)
    pre_exit, _ = test_project(project, env)
    assert pre_exit == int(expected_change), (key, pre_exit)
    thread = cli_seed("codex", env, project, "WALKIE-PILOT-CONTEXT", sandbox="workspace-write" if expected_change else "read-only")
    backend = CodexBackend(["codex", "app-server", "--listen", "stdio://"], str(project), env=env)
    backend.connect()
    try:
        session = get_session(backend, thread)
        clip = args.audio / f"{key}.wav"
        operations = []
        skills = []
        asr_ms = edit_ms = 0.0
        seconds = None
        started = monotonic()
        if arm == "keyboard-reference":
            submitted = original
            operations.append("use_author_written_input")
        else:
            wav = clip.read_bytes()
            with wave.open(str(clip), "rb") as audio:
                seconds = audio.getnframes() / audio.getframerate()
            stage = monotonic()
            submitted = voice.transcribe(wav)
            asr_ms = elapsed(stage)
            operations.append("transcribe_wav")
        transcribed = submitted
        if arm == "voxt-linux-skills":
            stage = monotonic()
            request = json.dumps({"id": key, "text": submitted}) + "\n"
            cleanup = subprocess.run([str(args.voxt_driver), "-url", args.voxt_url], text=True,
                                     input=request, capture_output=True, check=True, timeout=40)
            reply = json.loads(cleanup.stdout)
            assert not reply.get("error"), reply.get("error")
            submitted = reply["text"]
            edit_ms = elapsed(stage)
            operations.append("voxt_native_cleanup")
            skill = FIXTURES[key][3]
            if skill:
                content = (args.skills / skill / "SKILL.md").read_text().split("---", 2)[-1].strip()
                skills = [skill]
                submitted = f"Apply the following workflow within my permission and scope.\n\n{content}\n\nUser task\n{submitted}"
                operations.append("load_upstream_skill")
        if arm == "walkie":
            control = Controller(backend)
            view = control.sessions()["view"]
            control.select(view, thread)
            operations.append("select_existing_thread")
            revision = Optimizer().run(transcribed)
            edit_ms = revision.total_ms
            operations.append("optimize_locally")
            verified = control.preview(transcribed, view, patches=revision.patches)
            if verified.get("target", {}).get("id") != thread:
                return {"task": key, "arm": arm, "passed": False, "initial_verifier_exit": pre_exit,
                        "final_verifier_exit": pre_exit, "asr_ms": asr_ms, "optimizer_or_cleanup_ms": edit_ms,
                        "transcript": transcribed, "stop_reason": verified.get("message"),
                        "replay_to_verifier_ms": elapsed(started), "automation_operations": operations,
                        "human_operations": None, "human_corrections": None}
            submitted = verified["prompt"]
            skills = verified["skills"]
            operations.append("preview")
            sent = monotonic()
            result = control.confirm(verified["token"])["turn"]
            operations.append("confirm")
        else:
            sent = monotonic()
            result = backend.dispatch(session, submitted, str(uuid4()))
            operations.append("native_submit")
        ack_ms = elapsed(sent)
        receipt = wait_for_turn(backend, session, result["id"], sent, 0)
        native_done_ms = elapsed(started)
        after = state_of(project)
        changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
        exit_code, verifier_log = test_project(project, env)
        passed = (receipt["status"] == "completed" and exit_code == 0 and
                  changed == ([f"{key}.py"] if expected_change else []))
        if key == "formatter":
            passed = passed and 0 in receipt["command_exits"]
        elif key == "counter":
            passed = passed and "-1" in receipt["answer"]
        return {"task": key, "arm": arm, "passed": passed, "changed_files": changed,
                "initial_verifier_exit": pre_exit, "final_verifier_exit": exit_code, "verifier_log": verifier_log,
                "asr_ms": asr_ms, "optimizer_or_cleanup_ms": edit_ms, "pre_dispatch_ms": round((sent-started)*1000, 2),
                "native_ack_ms": ack_ms, "replay_to_completion_ms": native_done_ms,
                "replay_to_verifier_ms": elapsed(started), "clip_seconds": seconds,
                "automation_operations": operations, "human_operations": None, "human_corrections": None,
                "transcript": transcribed, "prompt_preview": submitted.split("\n\nUser task\n")[-1],
                "skills": skills, **receipt}
    finally:
        backend.close()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--auth-file", type=Path, required=True)
    cli.add_argument("--audio", type=Path, required=True)
    cli.add_argument("--voxt-driver", type=Path, required=True)
    cli.add_argument("--voxt-url", default="http://127.0.0.1:8091/v1")
    cli.add_argument("--skills", type=Path, required=True)
    cli.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--smoke", action="store_true")
    args = cli.parse_args()
    tasks = json.loads((ROOT / "benchmark/development_tasks.json").read_text())
    rng = random.Random(42)
    rng.shuffle(tasks)
    order = list(ARMS)
    rng.shuffle(order)
    rows = []
    with TemporaryDirectory(prefix="walkie-product-") as scratch:
        base = Path(scratch)
        home = base / "codex"
        home.mkdir(mode=0o700)
        (home / "auth.json").symlink_to(args.auth_file.expanduser().resolve(strict=True))
        (home / "config.toml").write_text('cli_auth_credentials_store = "file"\nweb_search = "disabled"\n'
                                         'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n')
        env = dict(os.environ, CODEX_HOME=str(home), CUDA_VISIBLE_DEVICES="", PYTHONDONTWRITEBYTECODE="1")
        voice = OfflineASR(args.model_dir)
        voice.transcribe((args.audio / "clamp.wav").read_bytes())
        for index, task in enumerate(tasks if not args.smoke else [next(t for t in tasks if t["id"] == "clamp")]):
            for arm in (order[index:] + order[:index]) if not args.smoke else ["walkie"]:
                print(task["id"], arm, flush=True)
                try:
                    row = trial(args, base, env, voice, task, arm)
                except (UserError, TimeoutError, RuntimeError) as error:
                    row = {"task": task["id"], "arm": arm, "passed": False, "stop_reason": str(error),
                           "human_operations": None, "human_corrections": None}
                rows.append(row)
                args.output.write_text(json.dumps({"seed": 42, "mode": "automated Linux replay", "cases": rows},
                                                  ensure_ascii=False, indent=2) + "\n")
                print("acceptance", row["passed"], "system_ms", row.get("replay_to_verifier_ms"), flush=True)


if __name__ == "__main__":
    main()
