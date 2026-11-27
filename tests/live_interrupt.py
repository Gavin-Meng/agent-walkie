"""Opt-in native turn interrupt smoke in an isolated Codex CLI project."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from uuid import uuid4

from live_browser import cli_seed
from walkie.codex import CodexBackend
from walkie.core import Controller


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auth-file", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    auth = args.auth_file.expanduser().resolve()
    if not auth.is_file():
        raise SystemExit("Codex sign-in file unavailable.")
    with TemporaryDirectory(prefix="walkie-interrupt-") as scratch:
        home, project = Path(scratch, "codex"), Path(scratch, "project")
        home.mkdir(mode=0o700)
        project.mkdir()
        (home / "config.toml").write_text('cli_auth_credentials_store = "file"\nweb_search = "disabled"\n'
                                           'approval_policy = "on-request"\nsandbox_mode = "read-only"\n')
        (home / "auth.json").symlink_to(auth)
        env = dict(os.environ, CODEX_HOME=str(home))
        target_id = cli_seed("codex", env, project, "WALKIE-STOP")
        backend = CodexBackend(["codex", "app-server", "--listen", "stdio://"], str(project), env=env)
        backend.connect()
        try:
            row = next(row for row in backend.list_sessions() if row.id == target_id)
            original_turn = backend.dispatch(row, "List the integers from 1 through 800, one per line, as text. Use no tools.", str(uuid4()))
            assert original_turn["status"] == "inProgress"
            controller = Controller(backend)
            view = controller.sessions()["view"]
            proposal = controller.preview(f"Interrupt session {target_id}.", view)
            assert proposal.get("turn_id") == original_turn["id"], proposal.get("message")
            started = monotonic()
            request = controller.confirm(proposal["token"])
            assert request["turn"]["status"] == "interruptRequested"
            deadline = monotonic() + 20
            while monotonic() < deadline:
                event = next((item for item in backend.events({target_id}, 0)
                              if item["type"] == "turn/completed" and item["turn_id"] == original_turn["id"]), None)
                if event:
                    assert event["status"] == "interrupted", event
                    result = {"matched_existing_thread": True, "matched_running_turn": True,
                              "native_acknowledgment": request["turn"]["status"], "native_status": event["status"],
                              "confirm_to_event_ms": round((monotonic() - started) * 1000)}
                    args.output.write_text(json.dumps(result, indent=2) + "\n")
                    print(result, flush=True)
                    return
                sleep(0.10)
            raise RuntimeError("No native interrupt outcome arrived")
        finally:
            backend.close()


if __name__ == "__main__":
    main()
