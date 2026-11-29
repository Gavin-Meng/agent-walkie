# Agent Walkie setup

[English](setup-preview.md) · [简体中文](setup-preview.zh-CN.md) · [日本語](setup-preview.ja.md)

Version `0.4.0-preview.1` is a macOS setup kit read by your existing Coding Agent.
Voxt handles recording, ASR, optional text enhancement, model management, hotkeys
and insertion. Walkie has no daily service or separate app. The setup scripts
use Python 3.10+ standard library; do not install this repository's legacy ASR
dependencies.

## Platforms and versions

The prompts on this page use the public [v0.4.0-preview.1](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1) release.

| Environment | What to use today |
| --- | --- |
| Apple silicon Mac, macOS 15+, Python 3.10+ | Try Basic or Smart with Voxt 2.1.4 and Codex desktop. Codex desktop has automatic coding scene setup. |
| Other supported clients on Mac | Install their native Skills and use Voxt's normal dictation. |
| Windows 11 | Use Windows voice typing or a separate local speech tool. A Walkie installer, hotkey setup, and coding scene integration for Windows are future work. |
| Intel Mac and Linux | The preview's Voxt installer targets Apple silicon Macs. Linux CI covers setup configuration and packaging. |

On Windows 11, put the cursor in an empty Codex or editor input. Press Win+H,
wait for listening, then speak. Click the microphone in the voice typing panel
to stop, review the draft, and send it yourself. Voice typing requires an
internet connection and microphone access. [Microsoft voice typing guide](https://support.microsoft.com/en-us/accessibility/windows/use-voice-typing-to-talk-instead-of-type-on-your-pc)

For local speech recognition on Windows, install the Windows build from
[Handy's official project](https://github.com/cjpais/Handy). Select a local
speech model and a transcription shortcut in Handy, then test in the focused
input. This uses Handy directly. Walkie integration and physical acceptance
on Windows are pending.

## Copy-ready setup prompts

Paste one whole block into **Codex desktop**. Start with Basic for a first
trial. Smart keeps local speech recognition and also uses the text model you
choose in Voxt.

### Basic with local speech recognition

```text
Set up Agent Walkie for my existing Codex desktop app. Clone
https://github.com/Gavin-Meng/agent-walkie at tag v0.4.0-preview.1 into a new local directory
and read .trae/skills/walkie-setup/SKILL.md. Check for an Apple silicon Mac, macOS 15+, Python
3.10+, and Codex desktop. Ask me to choose an existing project for the trial. Use --skill-scope
project --agent codex --language mixed --processing local --mode basic. Show the installation,
settings, and rollback plans, and wait for my approval before applying each plan. Check the
version and compatibility of any existing Voxt app first.

Pause for my first-run steps. If Voxt is missing, show the Skill's plan for official Voxt 2.1.4
and apply it after approval. Ask me to launch Voxt, grant Microphone and Accessibility access in
System Settings, and finish setting up Transcribe. Have me select a supported local model for
Transcribe on Voxt's Speech Models page. Reuse installed Qwen3-ASR if suitable or let me
download it there. Use faithful transcription in Basic mode and keep using my Codex account and
model.

Before writing Voxt settings, ask me to quit it normally from its menu. Generate a fresh plan
for approval. After applying it, ask me to reopen Voxt and run doctor to check long-press Fn,
the Codex scene, and an empty AutoKey.

Guide me through a physical test in an empty Codex input. Hold Fn, wait for recording to start,
and say “Explain what an HTTP server does. Do not modify any file.” Release Fn and wait for the
draft without pressing Enter. Check that recording stops, the draft goes to the focused input,
“Do not” survives, and nothing is sent automatically. Record again, press Esc while recording,
release Fn, and check for any inserted text. If recording continues after release, have me
temporarily turn off “Return finishes a recording” under Voxt Settings → Shortcuts and repeat
the test. Restore the original setting after the comparison. Report each observed result.
```

### Smart with local speech recognition and LLM cleanup

```text
Set up Agent Walkie for my existing Codex desktop app. Clone
https://github.com/Gavin-Meng/agent-walkie at tag v0.4.0-preview.1 into a new local directory
and read .trae/skills/walkie-setup/SKILL.md. Check for an Apple silicon Mac, macOS 15+, Python
3.10+, and Codex desktop. Ask me to choose an existing project for the trial. Use --skill-scope
project --agent codex --language mixed --processing local --mode smart. Show the installation,
settings, and rollback plans, and wait for my approval before applying each plan. Check the
version and compatibility of any existing Voxt app first.

Pause for my first-run steps. If Voxt is missing, show the Skill's plan for official Voxt 2.1.4
and apply it after approval. Ask me to launch Voxt, grant Microphone and Accessibility access in
System Settings, and finish setting up Transcribe. Have me select or download a supported local
Qwen3-ASR model for Transcribe on Voxt's Speech Models page. In Voxt's Language Models settings,
have me configure or reuse the service I choose, then explicitly select a text model for
Transcribe. An existing local Ollama or LM Studio server is an option. Ask me to approve a
remote service processing my transcript if I choose one. I will enter credentials in Voxt. Pause
Smart setup until a text model is ready. Apply the kit's Coding Prompt and keep using my Codex
account and model.

Before writing Voxt settings, ask me to quit it normally from its menu. Generate a fresh plan
for approval. After applying it, ask me to reopen Voxt and run doctor to check long-press Fn,
the Codex scene, and an empty AutoKey.

Guide me through a physical test in an empty Codex input. Hold Fn, wait for recording to start,
and say “Explain what an HTTP server does. Do not modify any file.” Release Fn and wait for the
draft without pressing Enter. Check that recording stops, the draft goes to the focused input,
cleanup keeps “Do not” and adds no tasks, and nothing is sent automatically. Record again, press
Esc while recording, release Fn, and check for any inserted text. If recording continues after
release, have me temporarily turn off “Return finishes a recording” under Voxt Settings →
Shortcuts and repeat the test. Restore the original setting after the comparison. Report each
observed result.
```

## Install through your Agent

Copy the [README prompt](../README.md) into Codex, Claude Code or another
Coding Agent. It detects your environment, asks only missing preferences, shows
the actual changes, then applies within your authorization.

If Voxt is missing, the kit can install official release `2.1.4` to
`~/Applications/Voxt.app`. It checks the pinned archive size and SHA-256, app
identity/version, Developer ID team, code signature and Gatekeeper. It preserves
normal first-launch quarantine and never replaces an existing application.
Existing Voxt is reused; unsupported settings or versions block configuration.
For a manual installation:

```bash
python3 .trae/skills/walkie-setup/scripts/voxt_install.py plan \
  --output /absolute/path/voxt-install-plan.json
python3 .trae/skills/walkie-setup/scripts/voxt_install.py apply \
  --plan /absolute/path/voxt-install-plan.json --approve REVIEWED_PLAN_ID
```

Launch Voxt normally and complete its permissions and initial setup. Model
selection/download uses its official Models page:

```bash
python3 .trae/skills/walkie-setup/scripts/voxt_install.py models
```

This command requests `voxtnew://models`; it does not verify a download or
working ASR. Reuse your selected model first. Language presets tune prompts and
recommendations; multilingual ASR does not require a separate model per language.
Smart mode is optional and needs an explicitly selected text model. Privacy
First requires a selected local ASR. Your Coding Agent's account and provider
remain its own.

## Configure and recover

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py inspect
python3 .trae/skills/walkie-setup/scripts/setup.py plan \
  --project /absolute/project --language mixed --processing auto --mode basic \
  --agent codex --agent claude --agent kimi --agent opencode --agent gemini \
  --output /absolute/path/setup-plan.json
```

Choose only the clients you use. [Native directories and invocation](../.trae/skills/walkie-setup/references/clients.md)
cover Codex, Claude Code, Kimi Code, OpenCode and Gemini CLI. Shared native
directories are deduplicated. If no dedicated Codex app is present, use
`--skills-only`; this also works without Voxt and while Voxt is running.
Native skill installation does not establish terminal session recognition.
CLI clients use Voxt's normal dictation path.

Review blockers and pending items. Before Voxt configuration writes, quit Voxt
normally and regenerate the plan. Then apply the new plan ID:

```bash
python3 .trae/skills/walkie-setup/scripts/setup.py apply \
  --plan /absolute/path/setup-plan.json --approve REVIEWED_PLAN_ID
python3 .trae/skills/walkie-setup/scripts/setup.py doctor --project /absolute/project
python3 .trae/skills/walkie-setup/scripts/setup.py rollback \
  --project /absolute/project --transaction TRANSACTION_ID
```

Private receipts and backups live under
`~/Library/Application Support/AgentWalkieSetup/`, outside your repository.
Update by rerunning the new kit; modified owned files or fields block overwrite.
Rollback preserves unrelated settings and refuses subsequent edits to owned
data. Keep managed skill files closed in other editors during writes. All
projects in one home share Voxt ownership and locking; roll back the latest
transaction first with its recorded project. Preview.1 of `0.3.0` used older
receipts and must be recovered with its original bundle before upgrading.
This recovery command restores configuration and skills; it does not uninstall
Voxt or models.
If an older kit installed a nested voice-task `SKILL.md` inside `walkie-setup`,
roll back that transaction before upgrading. New kits store the source as
`assets/voice-task.md` to avoid duplicate native discovery; recovery still accepts
the older owned path.

## What is ready

| Area | Implemented | Still requires validation or upstream support |
|---|---|---|
| Official Voxt installation | Pinned release, signature/Gatekeeper checks, fresh destination, existing app reuse | Clean-machine launch, permissions and actual speech |
| Native skills | Five documented adapters, project/user scope, deduplication, update and rollback | Skill discovery in each installed client |
| Coding scene | Dedicated Codex app, conservative basic/smart prompt, no auto-send | Real focused input, Fn hold/release and non-coding behavior |
| Presets | Chinese, English, Mixed, Japanese, Other; Lightweight and Privacy First | Recognition quality on the user's speech |
| Models | Existing selection, hardware-aware recommendation, official Models page | Fully automatic model deployment API and runtime acceptance |
| Dictionary | Coding terms in official CSV format | Per-scene activation; do not import globally |

Scene configuration adapts Voxt `2.1.4`, settings schema `6`, app rules `1`.
Only the dedicated Codex bundle ID `com.openai.codex` is automatically bound.
Cursor, VS Code, Warp, DeepSeek and generic terminals have no automatic coding
scene adapter. Existing non-coding rules, dictionaries and provider settings are
preserved. [Capability contract](../.trae/skills/walkie-setup/references/capabilities.md)
and [upstream gaps](voxt-setup-gaps.md) give the exact boundaries.

Follow the [physical acceptance checklist](../.trae/skills/walkie-setup/references/acceptance.md)
with actual speech. Configuration checks, synthetic audio and scripted input do
not establish human acceptance or measured end-to-end latency.

## Verify the distribution

```bash
python3 -m unittest discover -s tests/setup -v
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip --verify-only
```

The deterministic archive includes the three language pages, original branding,
setup scripts, resources, regression tests, content manifest and Apache-2.0
license. It excludes private receipts, audio, downloaded apps/models and the
historical recording/browser runtime. Linux and macOS CI test configuration and
failure handling in temporary homes. Real signed-app installation is separately
tested on macOS. Clean-Mac setup and end-to-end human Fn acceptance are pending.
