<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/wordmark-dark.svg">
    <img src="assets/brand/wordmark-light.svg" width="450" alt="Agent Walkie">
  </picture>
</p>
<h3 align="center">Speak your next change.</h3>
<p align="center">Voice coding, with the agent you already use.</p>
<p align="center"><b>English</b> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a></p>
<p align="center"><a href="https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1">macOS preview · v0.4.0-preview.1</a> · <a href="LICENSE">Apache-2.0</a></p>

[Platforms](docs/setup-preview.md#platforms-and-versions) · [Basic and Smart setup prompts](docs/setup-preview.md#copy-ready-setup-prompts)

**Paste this into your coding agent to start setup.**

> Clone https://github.com/Gavin-Meng/agent-walkie at tag `v0.4.0-preview.1` into a new local directory, read `.trae/skills/walkie-setup/SKILL.md`, and set up voice coding for my existing agent. Ask only for missing preferences, show the changes, and apply within my authorization.

**Hold Fn → speak → release → review the draft → send it yourself.**

[Why Walkie](#why-walkie) · [Things to say](#things-to-say) · [Profiles](#profiles) · [Compatibility](#compatibility) · [Docs](#documentation)

## Why Walkie

Explaining a bug, describing a change and keeping its constraints clear are part
of coding. Walkie helps you bring those instructions into the tools where you
already work.

Built on [Voxt](https://github.com/sgl-project/sglang-omni/tree/voxt-v2.1.4/Voxt),
Walkie prepares the voice-coding setup: language profiles, a conservative coding
prompt, native agent skills, supported app rules, and recovery. Voxt handles
recording and transcription. Your coding agent handles the task.

- **Start with one prompt.** Your agent checks the environment, prepares a plan
  and installs only the skills you use.
- **Keep your words.** Basic mode uses faithful transcription. Smart mode adds
  optional text preparation through a model you select in Voxt.
- **Keep your workflow.** Instructions arrive as an editable draft. You decide
  what to submit, and your agent keeps its own account and permissions.
- **Make setup reversible.** The kit saves backups and checks for later edits before rollback.

## Things to say

Try these examples as editable voice drafts.

| Task | Example |
|---|---|
| Understand code | “Explain where this error comes from. Do not modify any files.” |
| Make a focused change | “Fix this component's empty state. Keep the API unchanged.” |
| Continue an iteration | “Continue from the previous change. Only adjust the spacing.” |
| Review | “Review this diff and point out correctness issues. Do not apply changes.” |

You can speak naturally in Chinese, English or a mix, including technical names.
Check identifiers, paths and words such as “do not” before submitting.

## Profiles

Choose a profile during setup. One multilingual speech model can cover multiple languages.

| Profile | For |
|---|---|
| Chinese Coding | Chinese explanations with English technical terms |
| English Coding | English instructions and identifiers |
| Mixed Coding | Switching between Chinese and English in the same task |
| Japanese Coding | Japanese explanations with English technical terms |
| Other Language | A language you specify during setup |
| Lightweight | A smaller local ASR recommendation |
| Privacy First | Local speech recognition and basic transcription |

**Basic** is the default. **Smart** is optional and requires a selected text
model. Privacy First selects basic transcription with local speech recognition.
Your coding agent follows its own model configuration.

## Compatibility

The full kit requires **an Apple silicon Mac, macOS 15+, Voxt 2.1.4 and Python 3.10+**.
The installer can prepare the official Voxt app. On Windows 11, use the manual
voice input options in the [platform guide](docs/setup-preview.md#platforms-and-versions).

| Coding tool | Native skills | Automatic coding app scene |
|---|---|---|
| Codex | Supported | Dedicated Codex app only |
| Claude Code | Supported | Not yet available |
| Kimi Code | Supported | Not yet available |
| OpenCode | Supported | Not yet available |
| Gemini CLI | Supported | Not yet available |

Other clients use Voxt's ordinary dictation path. Automatic CLI session
recognition is pending. [Client setup](.trae/skills/walkie-setup/references/clients.md)
explains supported directories and the skills-only option.

## Preview status

The public release includes the official Voxt installer, language profiles,
five native skill adapters, Codex app setup, and backup/update/rollback.
Model selection uses Voxt's official UI.

**Verify Fn hold/release, microphone input and draft insertion on your own Mac
before daily use.** Human Fn acceptance and clean-Mac installation remain
pending. The [release notes](https://github.com/Gavin-Meng/agent-walkie/releases/tag/v0.4.0-preview.1) list the tests completed for the public preview.

Automatic model deployment, per-recording dictionaries and terminal session detection
are pending. [Voxt integration notes](docs/voxt-setup-gaps.md) describe the requirements.

## Documentation

| Start here | What you'll find |
|---|---|
| [Setup guide](docs/setup-preview.md) | Copy-ready prompts, Windows options, permissions, models and recovery |
| [Physical acceptance](.trae/skills/walkie-setup/references/acceptance.md) | Check Fn, focused input, cancellation and manual submission |
| [Client support](.trae/skills/walkie-setup/references/clients.md) | Five native skill adapters and app-scene boundaries |
| [Capability contract](.trae/skills/walkie-setup/references/capabilities.md) | What the public kit configures and how it recovers |
| [Changelog](CHANGELOG.md) | Published release history |
| [Contributing](CONTRIBUTING.md) | Small changes, reproducible checks and upstream collaboration |

Voxt provides the speech and input capabilities this kit builds on.
[Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar) inspired the
scenario-first introduction and documentation structure. Walkie's branding is
original. See the [brand notice](assets/brand/NOTICE.md).
