"""Chromium regression for asynchrony with an injected transcript and backend."""

from contextlib import suppress
from pathlib import Path
from threading import Thread
from time import monotonic

from playwright.sync_api import Error, expect, sync_playwright

from test_core import Sessions
from walkie.core import Controller
from walkie.web import make_server


ROOT = Path(__file__).resolve().parents[1]
RAW = "Uh, explain Parser_v2 at line 42. Do not edit it."
EDIT = RAW[4:]


def main():
    backend = Sessions()
    with make_server(Controller(backend), lambda _: RAW, 0, "/project") as server:
        runner = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        runner.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/#{server.access_token}"
            with sync_playwright() as play:
                browser = play.chromium.launch()
                page = browser.new_page()
                blocked = []
                pattern = "**/api/optimize"
                page.route(pattern, lambda route: blocked.append(route))
                page.goto(url)
                expect(page.locator(".session")).to_have_count(2)
                page.locator(".session").nth(1).click()
                page.locator("#audio-file").set_input_files(ROOT / "benchmark/audio/a01.wav")
                expect(page.locator("#transcript")).to_have_value(RAW)
                expect(page.locator("#transcript")).to_be_enabled()
                deadline = monotonic() + 3
                while not blocked and monotonic() < deadline:
                    page.wait_for_timeout(10)
                assert blocked, "no background optimization request was observed"
                page.locator("#transcript").fill("Explain my manual request.")
                with suppress(Error):
                    blocked[0].fulfill(json={"original": RAW, "text": EDIT, "patches": [
                        {"start":0, "end":4, "before":"Uh, ", "after":"", "kind":"filler", "evidence":"delimited"},
                    ]})
                expect(page.locator("#transcript")).to_have_value("Explain my manual request.")
                expect(page.locator("#original-text")).to_have_text(RAW)
                expect(page.locator("#suggestion")).to_be_hidden()
                assert not backend.sent

                page.unroute(pattern)
                page.locator("#audio-file").set_input_files(ROOT / "benchmark/audio/a01.wav")
                expect(page.locator("#suggestion-text")).to_have_text(EDIT)
                page.locator("#apply-edit").click()
                expect(page.locator("#payload")).to_have_text(EDIT)
                expect(page.locator("#original-text")).to_have_text(RAW)
                expect(page.locator("#workflow")).to_have_text("Ask · walkie-ask")
                assert not backend.sent
                page.locator("#confirm").click()
                expect(page.locator("#notice")).to_contain_text("acknowledged")
                assert len(backend.sent) == 1 and backend.sent[0][0] == backend.rows[1].id
                assert backend.sent[0][1].endswith(EDIT)

                blocked.clear()
                page.route(pattern, lambda route: blocked.append(route))
                page.locator("#audio-file").set_input_files(ROOT / "benchmark/audio/a01.wav")
                expect(page.locator("#payload")).to_have_text(RAW)
                deadline = monotonic() + 3
                while not blocked and monotonic() < deadline:
                    page.wait_for_timeout(10)
                assert blocked
                page.locator("#confirm").click()
                expect(page.locator("#notice")).to_contain_text("acknowledged")
                with suppress(Error):
                    blocked[0].fulfill(json={"original": RAW, "text": EDIT, "patches": [{"after": ""}]})
                expect(page.locator("#transcript")).to_have_value(RAW)
                expect(page.locator("#suggestion")).to_be_hidden()
                assert len(backend.sent) == 2 and backend.sent[-1][1].endswith(RAW)
                browser.close()
                print("Chromium: raw text available before optimizer, late replies after editing and submitting ignored, confirmed requests sent once each.")
        finally:
            server.shutdown()
            runner.join(2)


if __name__ == "__main__":
    main()
