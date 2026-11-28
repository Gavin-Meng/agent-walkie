# Capability contract

This is a public preview, version `0.3.0-preview.2`, for macOS. It has no
Walkie recording service, web panel, model server, provider or daily agent loop.

Voxt source is pinned to
`a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74`. The structural adapter accepts Voxt
`2.1.4`, settings version `6`, and app rules version `1`. Matching metadata and
schema are configuration evidence, not proof of binary/source equivalence.
Physical behavior remains pending until observed on the installed application.

| Capability | Implemented behavior | Remaining boundary |
|---|---|---|
| Environment discovery | macOS/chip/memory, installed app identities, CLI paths, configured audio devices, selected ASR/LLM and model snapshot candidates | Permission grants and working capture require the user |
| Fn | Add `Fn` with `long` to Transcribe, preserving existing bindings | Conflicting Fn bindings block configuration; actual key behavior needs physical acceptance |
| Basic mode | Codex scene overrides Transcribe cleanup to `off` | Existing global processing elsewhere is preserved |
| Smart mode | Conservative scene prompt, cleanup `on`, reuse explicitly selected LLM | No provider installation; model behavior and accuracy need acceptance |
| App binding | Bundle ID `com.openai.codex` only, Transcribe only, empty AutoKey | An application match does not identify its focused control; no automatic sending |
| Native skills | Codex project/user `.agents/skills`, Setup and voice-task skills | Actual discovery in the user's installed client must be checked |
| Other clients | Detect CLI and app metadata | Claude Code, Kimi, DeepSeek, OpenCode, Gemini, Cursor, VS Code and terminals are not claimed as adapted |
| ASR recommendation | Reuse current selection, otherwise recommend the pinned multilingual smaller/accurate model based on preference and memory | Download and runtime validation through Voxt remain pending |
| Technical dictionary | Deliver an official-format CSV | Do not globally activate it; per-scene dictionary selection is not established |
| Maintenance | Reviewable plan ID, stale-plan checks, private backups, ownership-aware update and rollback, journal recovery | No forced overwrite of subsequent user edits |

Only `settings:app` and `appctx:rules` are read. Plans contain hashes and proposed
owned changes, never complete settings, credentials, dictation history or audio.
Backup databases are private, mode `0600`, outside the project and bundle.
An unrelated existing rule, disabled App Enhancement with existing groups, or
an existing sending rule for Codex blocks automatic binding.

`apply` validates a plan by recomputing it from current state and the bundle.
`--approve` must match its ID. Voxt must be fully stopped before database writes.
Rollback compares owned fields and files; unrelated later edits are preserved.
After an interrupted transaction, inspect its journal and invoke rollback for
that transaction. The journal can recover fields that are still either before
or after the interrupted change; divergent user edits cause a refusal.
All projects in one user home share the Voxt scene, ownership ledger and operation
lock. Skills remain project- or user-scoped as selected. Roll back the latest
active transaction first, using the project recorded on that transaction.
File replacement identities and write progress are saved before replacement;
recovery does not restore files whose writes were never attempted.

Preview.1 receipts use a different ownership scope. If preview.1 has been
applied, recover or roll it back with the original bundle before upgrading.
There is no automatic receipt migration. Content and identity checks reject
observed edits during recovery; the filesystem does not provide an atomic
compare-and-replace with unrelated editors. Keep managed skills closed in editors
while applying or rolling back.

Sources:

- [Official settings editing procedure](https://github.com/sgl-project/sglang-omni/blob/a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74/Voxt/docs/settings.md)
- [Fn down/up routing](https://github.com/sgl-project/sglang-omni/blob/a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74/Voxt/internal/hotkey/route.go)
- [Scene cleanup override](https://github.com/sgl-project/sglang-omni/blob/a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74/Voxt/internal/session/scene_cleanup.go)
- [App rules and matching](https://github.com/sgl-project/sglang-omni/blob/a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74/Voxt/internal/appctx/appctx.go)
- [Official dictionary CLI](https://github.com/sgl-project/sglang-omni/blob/a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74/Voxt/docs/dictionary-import.md)
- [Curated model catalogue](https://github.com/sgl-project/sglang-omni/blob/a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74/Voxt/internal/models/catalog.go)
- [Voxt command dispatch](https://github.com/sgl-project/sglang-omni/blob/a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74/Voxt/main.go)
- [Codex native skill locations](https://developers.openai.com/codex/skills)

The pinned command dispatcher exposes history, transcribe and dictionary import.
Model Manager's download method is an internal Go interface, not an external
model installation API. The bundled setup must not pretend it can call it.
