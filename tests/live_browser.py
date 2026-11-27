"""Opt-in Linux browser test using real Codex and a public synthetic mic clip.

Example: PYTHONPATH=. python tests/live_browser.py --auth-file ~/.codex/auth.json \
    --model-dir /path/to/asr --output benchmark/results/live
"""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import wave

from playwright.sync_api import expect, sync_playwright

from walkie.codex import Rpc, UnixSocket


ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def process(argv, **kwargs):
    child = subprocess.Popen(argv, **kwargs)
    try:
        yield child
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=8)
        if child.stdout:
            child.stdout.close()


def cli_seed(codex, env, project, marker, sandbox="read-only"):
    seed = subprocess.run(
        [codex, "exec", "--json", "--skip-git-repo-check", "--sandbox", sandbox,
         "-C", str(project), f"Remember this test marker: {marker}. If I ask you to continue the "
         "previous task, reply with only that marker. For this turn, reply with only ACK. Use no tools."],
        capture_output=True, text=True, env=env, cwd=project, timeout=100,
    )
    events = [json.loads(line) for line in seed.stdout.splitlines() if line.startswith("{")]
    if seed.returncode or not any(event.get("type") == "turn.completed" for event in events):
        raise RuntimeError("Codex CLI seed did not complete. Check test account access and quota.")
    return next(event["thread_id"] for event in events if event.get("type") == "thread.started")


def codex_peer(socket):
    peer = Rpc(UnixSocket(socket), lambda _: None)
    try:
        peer.request("initialize", {"clientInfo": {"name": "walkie_test_observer", "version": "0.1.0"}})
        peer.notify("initialized")
    except BaseException:
        peer.close()
        raise
    return peer


def browser_walkie(argv, env, clip, expected, output):
    with wave.open(str(clip), "rb") as wav:
        duration_ms = 1000 * wav.getnframes() / wav.getframerate()
    with process(argv, env=env, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                 text=True) as app:
        startup = app.stdout.readline().strip()
        url = startup.split()[-1] if startup else ""
        if not url.startswith("http://127.0.0.1:"):
            raise RuntimeError("Agent Walkie failed to serve its loopback URL.")
        with sync_playwright() as driver:
            browser = driver.chromium.launch(args=[
                "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                f"--use-file-for-fake-audio-capture={clip}%noloop",
            ])
            context = browser.new_context(
                permissions=["microphone"], color_scheme="dark",
                viewport={"width": 1080, "height": 740},
                record_video_dir=output, record_video_size={"width": 1080, "height": 740},
            )
            page = context.new_page()
            video = page.video
            requests = []
            errors = []
            page.on("request", lambda req: requests.append(req.url))
            page.on("pageerror", lambda error: errors.append(str(error)))
            browser_start = monotonic()
            page.goto(url)
            expect(page.locator(".session")).to_have_count(2, timeout=20000)
            expect(page.locator(".session").nth(1)).to_have_attribute("data-thread-id", expected)
            expect(page.locator("#connection")).to_have_text("Codex connected")
            expect(page.locator(".session").nth(1)).to_contain_text("Stored")
            print("Two persisted CLI sessions are visible through the Unix App Server.", flush=True)

            page.keyboard.press("F8")
            expect(page.locator("#notice")).to_contain_text("Recording.", timeout=12000)
            page.wait_for_timeout(900)
            page.keyboard.press("Escape")
            expect(page.locator("#notice")).to_have_text("Input discarded.")
            expect(page.locator("#proposal")).to_be_hidden()
            assert not any(item.endswith("/api/transcribe") for item in requests)
            print("F8 opened the mic and Escape discarded it without a transcription request.", flush=True)

            page.wait_for_timeout(750)
            page.keyboard.press("F8")
            expect(page.locator("#notice")).to_contain_text("Recording.", timeout=12000)
            capture_at = monotonic()
            page.wait_for_timeout(duration_ms + 500)
            stop_at = monotonic()
            page.keyboard.press("F8")
            expect(page.locator("#action-title")).to_have_text("Continue existing session", timeout=45000)
            expect(page.locator("#thread-id")).to_have_text(expected)
            prepared_at = monotonic()
            transcript = page.locator("#transcript").input_value()
            assert not any(item.endswith("/api/confirm") for item in requests)
            print(f"ASR and intent grounded the second row before confirmation: {transcript}", flush=True)

            page.wait_for_timeout(2000)
            send_at = monotonic()
            page.locator("#confirm").click()
            expect(page.locator("#notice")).to_contain_text("Codex acknowledged turn", timeout=28000)
            ack_at = monotonic()
            expect(page.locator('[data-event-type="turn/started"]')).to_have_count(1, timeout=45000)
            expect(page.locator('[data-event-type="turn/completed"]')).to_have_count(1, timeout=100000)
            done_at = monotonic()
            completion = page.locator('[data-event-type="turn/completed"]')
            expect(completion).to_contain_text("· completed")
            expect(page.locator('[data-event-type="item/completed"]')).to_contain_text("ORBIT-431")
            assert sum(item.endswith("/api/confirm") for item in requests) == 1
            assert not errors, errors
            turn_id = completion.get_attribute("data-turn-id")
            page.wait_for_timeout(max(2400, 31500 - 1000 * (monotonic() - browser_start)))
            context.close()
            video.save_as(output / "demo.webm")
            Path(video.path()).unlink()
            browser.close()
            return {
                "transcript": transcript, "same_thread": True, "native_turn_id": turn_id,
                "native_completion": "completed", "restored_context_marker": "ORBIT-431",
                "cancel_no_transcription": True, "confirmed_actions": 1, "successful_actions": 1,
                "mode": "Chromium microphone path with synthetic WAV input",
                "capture_to_preview_ms": round(1000 * (prepared_at - capture_at)),
                "stop_to_preview_ms": round(1000 * (prepared_at - stop_at)),
                "confirm_to_ack_ms": round(1000 * (ack_at - send_at)),
                "confirm_to_completion_ms": round(1000 * (done_at - send_at)),
                "demo_audio_start_seconds": round(capture_at - browser_start, 2),
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auth-file", type=Path, required=True, help="A local Codex auth.json. Only linked in a private temporary directory.")
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--clip", type=Path, default=ROOT / "benchmark/audio/a01.wav")
    parser.add_argument("--codex", default="codex")
    args = parser.parse_args()
    auth = args.auth_file.expanduser().resolve()
    if not auth.is_file():
        raise SystemExit("The Codex login file is unavailable.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="awlive-") as path:
        scratch = Path(path)
        project = scratch / "DemoWorkspace"
        project.mkdir()
        home = scratch / "codex"
        home.mkdir(mode=0o700)
        (home / "config.toml").write_text(
            'cli_auth_credentials_store = "file"\nweb_search = "disabled"\n'
            'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
        )
        (home / "auth.json").symlink_to(auth)
        env = dict(os.environ, CODEX_HOME=str(home), CUDA_VISIBLE_DEVICES="")
        print("Seeding two real Codex CLI threads in a clean scratch project.", flush=True)
        expected = cli_seed(args.codex, env, project, "ORBIT-431")
        distractor = cli_seed(args.codex, env, project, "NEBULA-267")
        socket = scratch / "codex.sock"
        with process([args.codex, "app-server", "--listen", f"unix://{socket}"], env=env, cwd=project,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
            for _ in range(120):
                if socket.is_socket():
                    break
                sleep(0.1)
            peer = codex_peer(socket)
            try:
                for thread, name in ((expected, "API review"), (distractor, "Parser cleanup")):
                    peer.request("thread/name/set", {"threadId": thread, "name": name})
                argv = [sys.executable, "-m", "walkie", "serve", "--no-browser", "--port", "0",
                        "--project", str(project), "--socket", str(socket), "--codex", args.codex,
                        "--model-dir", str(args.model_dir.resolve())]
                result = browser_walkie(argv, env, args.clip.resolve(), expected, output)
                for thread, count in ((expected, 2), (distractor, 1)):
                    history = peer.request("thread/turns/list", {"threadId": thread, "limit": 10})
                    assert len(history["data"]) == count
                    if thread == expected:
                        assert history["data"][0]["id"] == result["native_turn_id"]
                result["other_thread_unchanged"] = True
                result.pop("native_turn_id")
                result["codex_version"] = subprocess.check_output([args.codex, "--version"], text=True).strip()
                (output / "summary.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
                print(json.dumps(result, indent=2, ensure_ascii=False), flush=True)
            finally:
                peer.close()


if __name__ == "__main__":
    main()
