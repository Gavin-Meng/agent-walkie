# Legacy Walkie Harness

Historical prototype reference. The current product entry is [Agent Walkie](../README.md).

![Agent Walkie](assets/agent-walkie.svg)

**Speak naturally. Code precisely.**

**Early Development / Alpha**

A lightweight, precision-first voice workflow for coding agents. Speak naturally, preserve your intent, and control your agents without changing your existing development workflow.

[简体中文](README.zh-CN.md) · [Linux demo with synthetic audio](docs/demo.mp4) · [Evaluation](benchmark/README.md)

Agent Walkie shows your raw transcript first. Conservative edits are optional,
and the selected coding workflow uses the existing Codex session. The panel
shows native events as Codex runs.

The Linux prototype has exercised local transcription, the browser recording
path with synthetic audio, and confirmed actions on real Codex sessions.
Mac device acceptance and native global shortcuts remain pending. Windows
support and additional agent or voice backends are development targets.
[Acceptance evidence](docs/product-acceptance.md)

## Quick start

Apple Silicon is the primary product development and device acceptance target.
[macOS setup and compatibility](docs/macos-apple-silicon.md) ·
[Optional Linux experiment jobs](docs/remote-experiments.md)

Use Python 3.11–3.14, Codex CLI and a Chromium-based browser. The protocol tests
use Codex CLI 0.172.0. Codex must be signed in to run model turns.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python scripts/fetch_asr.py
agent-walkie serve --stdio --project /path/to/project
~~~

The model download is about 838 MiB. The first recording loads the CPU model.
Open the full local URL from the terminal if the browser does not open
automatically. The URL contains a private access key for this process.

Use the working directory that Codex recorded for the session. If this is a new
project, run a short turn in Codex there first. The panel lists the stored
sessions for that exact directory.

- Press **F8** to start and stop recording in the focused tab. **Esc** discards the input.
  These shortcuts are scoped to the focused Walkie browser tab.
- Select a row, or refer to the numbered list. Review the target and use **Send**
  for a task or the explicit confirmation button for a session action.
- **Open WAV** accepts a 16 kHz mono 16-bit PCM file. You can also edit or type a command.
- **Minimal** suggests verified local edits. **Raw** keeps the transcript.
  Choose **Structured** explicitly to lay out requested sections. The default
  optimizer runs locally with zero additional model calls.

### Spoken commands

| Say | Result |
| --- | --- |
| “List active sessions.” | Read live state from the attached App Server. |
| “Select the second session.” | Bind the second visible session for later commands. |
| “Continue the second session.” | Preview a follow-up on that existing Codex thread. |
| “Ask Codex to review the parser.” | Prepare a task for the selected session. |
| “Explain how the parser handles empty input.” | Answer with the Ask skill in the selected session. |
| “Send to session 2: Review the HTTP parser.” | Prepare the task for an explicit target. |

Chinese and mixed-language examples include “现在有哪些 Agent 正在运行？”,
“让第二个 Agent 继续刚才的任务。” and “让 Codex 修复这个 Bug。”.

## How it works

~~~text
Microphone / WAV
  -> local Qwen3-ASR via sherpa-onnx
  -> immediate transcript and optional local suggestions
  -> original-input scene and visible Codex session selection
  -> user confirms action, exact ID and task
  -> App Server resumes the thread and starts the next turn
  -> native turn events and replies in the panel
~~~

Omit **--stdio** to use the managed App Server socket. Use **--socket PATH** for
a specific local App Server. **Stored** means the attached server has yet to
load the thread. An independently running Codex process can have activity the
selected server cannot observe.

The panel forwards the confirmed task as text to Codex. Audio stays in browser
and local process memory. Codex approval policy remains in effect. Native
requests appear in the activity panel for handling in Codex.
[Runtime behavior and limits](docs/architecture.md) · [Technical audit (Chinese)](docs/technical-dossier.md)

## Compatibility

| Surface | Status |
| --- | --- |
| Codex CLI persisted threads | Two existing CLI threads verified on Linux. |
| Codex Unix App Server and stdio | Unix end-to-end and stdio session discovery verified. |
| Linux Chromium microphone code path | Verified with synthetic test audio. |
| macOS Apple Silicon | Dependency wheels resolved. Local installation, microphone permissions and shortcuts await device validation. |
| Windows | Planned. Native installation and runtime validation are pending. |
| USB Audio / Bluetooth Audio microphones | Use the browser's OS input. Physical devices await testing. |
| Consumer mic buttons, LEDs and battery | Require a verified SDK or documented device protocol. |
| Claude Code | SDK interfaces checked. Native live verification awaits working sign-in. |
| Kimi Code and OpenCode | Portable Skills layouts checked. Session adapters planned. |
| Voxt, Handy and DSPy | Reuse candidates under evaluation. |

## Development

~~~bash
python -m unittest discover -s tests -v
agent-walkie transcribe benchmark/audio/a01.wav
~~~

[Product and Mac acceptance](docs/product-acceptance.md) · [Reuse decisions](REUSE.md) · [Scenarios and clients](docs/scenarios.md) · [Validation](docs/optimizer-validation.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Hardware partnership](docs/hardware-partnership.md)

The code is available under the [Apache License 2.0](LICENSE). For dependencies and model provenance see [third-party notices](THIRD_PARTY_NOTICES.md).
