# Capability contract

This is a public preview, version `0.4.0-preview.1`, for macOS. It has no
Walkie recording service, web panel, model server, provider or daily agent loop.

Voxt source is pinned to
`a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74`. The structural adapter accepts Voxt
`2.1.4`, settings version `6`, and app rules version `1`. Matching metadata and
schema are configuration evidence, not proof of binary/source equivalence.
Physical behavior remains pending until observed on the installed application.

| Capability | Implemented behavior | Remaining boundary |
|---|---|---|
| Environment discovery | macOS/chip/memory, installed app identities, CLI paths, configured audio devices, selected ASR/LLM and model snapshot candidates | Permission grants and working capture require the user |
| Official Voxt install | Pinned official 2.1.4 archive, size/hash, Developer ID team, code signature and Gatekeeper checks; first-launch quarantine, fresh destination only | Initial launch, permissions, models and clean-Mac acceptance remain pending; existing apps are never upgraded |
| Fn | Add `Fn` with `long` to Transcribe, preserving existing bindings | Conflicting Fn bindings block configuration; actual key behavior needs physical acceptance |
| Basic mode | Codex scene overrides Transcribe cleanup to `off` | Existing global processing elsewhere is preserved |
| Smart mode | Conservative scene prompt, cleanup `on`, reuse explicitly selected LLM | No provider installation; model behavior and accuracy need acceptance |
| App binding | Bundle ID `com.openai.codex` only, Transcribe only, empty AutoKey | An application match does not identify its focused control; no automatic sending |
| Native skills | Codex, Claude Code, Kimi Code, OpenCode and Gemini CLI project/user directories; shared files deduplicated; `--skills-only` bypasses Voxt writes | [Client locations](clients.md); actual discovery in each installed client must be checked |
| Other scenes | Detect CLI and app metadata | Five skill adapters do not imply scene adapters; DeepSeek, Cursor, VS Code and terminals are not automatically bound |
| ASR recommendation | Reuse current selection, otherwise recommend a pinned multilingual model based on preference and memory; request official `voxtnew://models` UI | Model download and runtime validation remain in Voxt; UI request is not readiness evidence |
| Technical dictionary | Deliver an official-format CSV | Do not globally activate it; per-scene dictionary selection is not established |
| Maintenance | Reviewable plan ID, stale-plan checks, private backups, ownership-aware update and rollback, journal recovery | No forced overwrite of subsequent user edits |

Only `settings:app` and `appctx:rules` are read. Plans contain hashes and proposed
owned changes, never complete settings, credentials, dictation history or audio.
Backup databases are private, mode `0600`, outside the project and bundle.
Normal inspection uses SQLite's read-only connection. When a cleanly closed WAL
database has no auxiliary files and that connection cannot open it, a read-only
snapshot is allowed only with Voxt fully stopped, no WAL/SHM/journal, and stable
file identity, size and modification time before and after reading. It does not
ignore live WAL or create journal files to make a plan work.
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
Voice-task source uses `assets/voice-task.md`, so recursive native discovery
finds only the two installed skill entry points. Older nested `SKILL.md` sources
block upgrades until their transaction is rolled back; recovery accepts their
owned legacy path without redistributing it or deleting unowned files.

`0.3.0-preview.1` receipts use a different ownership scope. If that version has been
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
- [Official Voxt release](https://github.com/sgl-project/sglang-omni/releases/tag/voxt-v2.1.4)
- [Models URL routing](https://github.com/sgl-project/sglang-omni/blob/57c6944af381e100fae819254de835f4a98075cc/Voxt/internal/controller/shell_commands_controller.go)

The pinned command dispatcher exposes history, transcribe and dictionary import.
Model Manager's download method is an internal Go interface, not an external
model installation API. The bundled setup must not pretend it can call it.
The newer command dispatcher at `57c6944af381e100fae819254de835f4a98075cc`
was also checked and does not expose an external model download command.
The official app ZIP is fetched only on an approved first install, verified
against the pinned release, and excluded from Walkie's distribution.
