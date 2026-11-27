"""Measure Walkie HTTP stages from the Chromium WAV input."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

from playwright.sync_api import expect, sync_playwright

from live_browser import ROOT, process
from walkie.voice import DEFAULT_MODEL


MARK_EVENTS = """() => {
  window.walkieBench = {};
  document.querySelector('#audio-file').addEventListener('change', () => {
    window.walkieBench.start = performance.now();
  }, true);
  const original = document.querySelector('#original-text');
  new MutationObserver(() => {
    if (original.textContent && window.walkieBench.start !== undefined) {
      window.walkieBench.raw = performance.now();
    }
  }).observe(original, { childList: true, subtree: true, characterData: true });
}"""


def collect(page, clip):
    page.evaluate("window.walkieBench = {}")
    with page.expect_response("**/api/transcribe", timeout=45000) as asr, \
         page.expect_response("**/api/optimize", timeout=45000) as edits:
        page.locator("#audio-file").set_input_files(clip)
        expect(page.locator("#original-text")).not_to_be_empty(timeout=45000)
    timer = page.evaluate("window.walkieBench")
    reply = asr.value.json()
    optimization = edits.value.json()
    assert asr.value.ok and edits.value.ok
    assert optimization["model_calls"] == 0
    assert optimization["original"] == reply["text"] == page.locator("#original-text").text_content()
    http = edits.value.request.timing
    return {"upload_to_raw_ms": timer["raw"] - timer["start"], "asr_ms": reply["asr_ms"],
            "optimizer_ms": optimization["total_ms"], "optimizer_http_ms": http["responseEnd"] - http["requestStart"],
            "model_calls": optimization["model_calls"], "transcript": reply["text"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    cli.add_argument("--cold", type=int, default=3)
    cli.add_argument("--warm-per-cold", type=int, default=3)
    args = cli.parse_args()
    clip = ROOT / "benchmark/audio/a01.wav"
    results = []
    with TemporaryDirectory(prefix="walkie-browser-latency-") as path, sync_playwright() as driver:
        project, state = Path(path, "project"), Path(path, "codex")
        project.mkdir()
        state.mkdir(mode=0o700)
        env = dict(os.environ, CODEX_HOME=str(state), CUDA_VISIBLE_DEVICES="")
        browser = driver.chromium.launch()
        argv = [sys.executable, "-m", "walkie", "serve", "--stdio", "--no-browser", "--port", "0",
                "--project", str(project), "--model-dir", str(args.model_dir)]
        try:
            for attempt in range(args.cold):
                process_start = monotonic()
                with process(argv, env=env, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             text=True) as app:
                    url = app.stdout.readline().strip().split()[-1]
                    assert url.startswith("http://127.0.0.1:")
                    service_ms = (monotonic() - process_start) * 1000
                    context = browser.new_context()
                    page = context.new_page()
                    page.goto(url)
                    expect(page.locator("#connection")).to_have_text("Codex connected")
                    page.evaluate(MARK_EVENTS)
                    for count in range(args.warm_per_cold + 1):
                        row = collect(page, clip)
                        row.update({"process": attempt + 1, "phase": "warm" if count else "cold",
                                    "process_start_to_listen_ms": service_ms if not count else None})
                        results.append(row)
                        print(row, flush=True)
                        args.output.write_text(json.dumps({"mode": "Linux Chromium Open WAV",
                                                           "browser": browser.version,
                                                           "rows": results}, ensure_ascii=False, indent=2) + "\n")
                    context.close()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
