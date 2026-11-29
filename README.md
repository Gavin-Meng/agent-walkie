<p align="center">
  <img src="assets/brand/icon.svg" width="88" height="88" alt="Agent Walkie mark">
</p>
<h1 align="center">Agent Walkie</h1>
<p align="center"><strong>Speak your next change.</strong></p>
<p align="center">Write an editable task draft by voice in the coding agent you already use.</p>
<p align="center">
  <a href="docs/setup-preview.md#install-on-mac"><strong>Install on Mac</strong></a> ·
  <a href="docs/setup-preview.md#windows-11"><strong>Windows 11 voice typing</strong></a>
</p>
<p align="center"><b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a></p>

## From voice to draft

> Explain why this HTTP server failed to start. Do not modify any files yet.

Hold Fn in an empty Codex input, say the example, and release. Check that
“do not modify any files” made it into the draft before editing or sending it.

**Hold Fn and speak → Voxt transcribes → review the Codex draft → send it yourself**

## What Walkie does

Walkie gives your existing coding agent a repeatable setup and recovery flow.
Voxt handles daily recording and text input.

| Component | What it does |
| --- | --- |
| **Agent Walkie** | Checks the environment, verifies and installs official Voxt, and prepares a setup plan for review. It sets up Fn, the Codex dictation scene, language presets, the coding prompt, and native Skills. Backups make the configuration reversible. |
| [**Voxt**](https://github.com/sgl-project/sglang-omni/tree/voxt-v2.1.4/Voxt) | Records audio, converts speech to text, optionally cleans it up, and inserts the draft into the focused input. |
| **Your coding agent** | Receives the task after you send the draft and uses its own account, model, and permissions. |

Walkie's Codex scene leaves AutoKey empty. You decide when to submit the draft.

## Platforms and clients

Automatic app-scene setup targets **Codex desktop**. Walkie ships native Skill
installers for Codex, Claude Code, Kimi Code, OpenCode, and Gemini CLI. Other
clients can use Voxt's normal dictation. On Windows 11, the guide covers Win+H
and Handy. A Windows Walkie installer is future work.
[Client support](.trae/skills/walkie-setup/references/clients.md) · [Platform guide](docs/setup-preview.md#platforms-and-versions)

## Preview status

| Status | Evidence and scope |
| --- | --- |
| **Public preview** | GitHub hosts `v0.4.0-preview.1`. Signed app installation and reuse were checked on macOS. The public kit passed 72 unpacked configuration and distribution tests. |
| **Basic trial on one Mac** | Fn release, draft insertion, and cancellation were retested in Codex with Voxt's “Return finishes a recording” switch off. |
| **Pending** | First-time setup on another Mac, a human Smart-mode trial, automatic model deployment, per-recording dictionaries, and terminal session matching. |

[Public release checks](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1) · [Physical checklist](.trae/skills/walkie-setup/references/acceptance.md) · [Voxt integration notes](docs/voxt-setup-gaps.md)

## Docs and contributions

[Setup and rollback](docs/setup-preview.md) · [Capability contract](.trae/skills/walkie-setup/references/capabilities.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Apache-2.0](LICENSE)

Project artwork for sharing. [Light wordmark](assets/brand/wordmark-light.svg) · [Dark wordmark](assets/brand/wordmark-dark.svg) · [Brand notice](assets/brand/NOTICE.md)

Thanks to Voxt for speech and input support. [Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar) informed the README's structure.
