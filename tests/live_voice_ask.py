"""Confirm a spoken question against an existing real Codex CLI session."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from playwright.sync_api import expect, sync_playwright

from live_browser import ROOT, cli_seed, process


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auth-file", required=True, type=Path)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    auth = args.auth_file.expanduser().resolve()
    if not auth.is_file():
        raise SystemExit("A local Codex sign-in file is needed.")
    clip = ROOT / "benchmark/workflow_audio/voice-ask.wav"
    with TemporaryDirectory(prefix="walkie-ask-") as scratch:
        home, project = Path(scratch, "codex"), Path(scratch, "project")
        home.mkdir(mode=0o700)
        project.mkdir()
        (home / "config.toml").write_text('cli_auth_credentials_store = "file"\nweb_search = "disabled"\n'
                                           'approval_policy = "on-request"\nsandbox_mode = "read-only"\n')
        (home / "auth.json").symlink_to(auth)
        fixture = project / "parser.py"
        original = 'def parse(data):\n    if not data:\n        raise ValueError("WALKIE-EMPTY-42")\n    return data.strip()\n'
        fixture.write_text(original)
        env = dict(os.environ, CODEX_HOME=str(home), CUDA_VISIBLE_DEVICES="")
        key = cli_seed("codex", env, project, "WALKIE-ASK")
        argv = [sys.executable, "-m", "walkie", "serve", "--stdio", "--no-browser",
                "--project", str(project), "--model-dir", str(args.model_dir), "--port", "0"]
        with process(argv, env=env, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                     text=True) as app, sync_playwright() as driver:
            url = app.stdout.readline().split()[-1]
            browser = driver.chromium.launch()
            page = browser.new_page()
            page.goto(url)
            expect(page.locator(".session")).to_have_count(1)
            expect(page.locator(".session")).to_have_attribute("data-thread-id", key)
            page.locator(".session").click()
            stopped = monotonic()
            page.locator("#audio-file").set_input_files(clip)
            expect(page.locator("#transcript")).to_be_enabled(timeout=45_000)
            raw_ms = round((monotonic() - stopped) * 1000)
            expect(page.locator("#workflow")).to_have_text("Ask · walkie-ask", timeout=10_000)
            expect(page.locator("#thread-id")).to_have_text(key)
            spoken = page.locator("#transcript").input_value()
            expect(page.locator("#original-text")).to_have_text(spoken)
            expect(page.locator('[data-event-type="turn/started"]')).to_have_count(0)
            started = monotonic()
            page.locator("#confirm").click()
            expect(page.locator('[data-event-type="turn/completed"]')).to_contain_text("completed", timeout=90_000)
            reply = " ".join(page.locator('[data-event-type="item/completed"]').all_text_contents())
            assert "ValueError" in reply and "WALKIE-EMPTY-42" in reply, reply
            assert fixture.read_text() == original
            result = {"transcript": spoken, "scenario": "Ask", "skill": "walkie-ask",
                      "same_persisted_thread": True, "native_completed": True,
                      "read_correct_fixture": True, "source_unchanged": True,
                      "audio_source": "Open WAV, public synthetic speech",
                      "upload_to_raw_visible_ms": raw_ms,
                      "confirm_to_completion_ms": round((monotonic() - started) * 1000)}
            args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
            print(result, flush=True)
            browser.close()


if __name__ == "__main__":
    main()
