---
name: walkie-setup
description: Set up Voxt for voice coding with profiles, native skills, checks and rollback. Use when asked to install or update Agent Walkie. Do not use for daily dictation or changing agent accounts.
---

# Walkie Setup

Run this workflow in the user's existing Coding Agent. Use Voxt for recording,
recognition, text enhancement, model management and insertion. Do not run the
legacy Walkie server or install the legacy project's Python dependencies.

1. Run `python3 scripts/setup.py inspect` relative to this skill directory.
   Inspect application identities, hardware, current model selection and
   configuration. Never read Keychain, credentials, recordings or history.
2. Ask only preferences the user has not supplied: spoken language, local/cloud/
   automatic speech processing, and basic/smart text preparation. Default to
   mixed coding, automatic recommendation, and basic faithful transcription.
   Explain choices in everyday language. Reuse the user's Coding Agent account.
3. Read [capabilities](references/capabilities.md) and [clients](references/clients.md).
   Reuse an existing Voxt. When absent, run `python3 scripts/voxt_install.py plan
   --output ABSOLUTE_NEW_PLAN_JSON`, show its concrete changes, then run
   `apply --plan ABSOLUTE_PLAN_JSON --approve PLAN_ID` within existing authorization.
   The installer pins the official archive and verifies signature and Gatekeeper;
   it never replaces an existing app. Launch Voxt normally for initial settings
   and permissions. `python3 scripts/voxt_install.py models` requests the official
   Models UI. Use it for the recommended ASR and optional text model; never claim
   a request to open the page proves a download or working speech recognition.
4. Run `plan --project ABSOLUTE_PROJECT --language mixed --processing auto
   --mode basic --output ABSOLUTE_PLAN_JSON`. Offer `--preset lightweight` or
   `--preset privacy-first` only when useful. Read the returned changes and
   unresolved items. Add repeated `--agent` options for the user's clients:
   `codex`, `claude`, `kimi`, `opencode`, `gemini`. Use `--skills-only` when only
   skills are requested or no dedicated Codex app is present. This mode does not
   configure Voxt and works without it. Native skills do not imply CLI focus
   detection or automatic coding scene binding.
5. Resolve blocking conflicts. Preserve existing application rules, dictionary,
   providers, model files and account configuration. Never enable global
   enhancement to make a coding profile work. Do not globally import the bundled
   coding dictionary. Its scoped activation is pending upstream support.
6. Show the concrete plan. Obtain approval for its changes if not already
   authorized. For Voxt changes, ask the user to quit Voxt normally and regenerate
   the plan after it exits. Never kill Voxt or change system privacy permissions.
   Apply with `apply --plan ABSOLUTE_PLAN_JSON --approve PLAN_ID`. A skills-only
   plan needs no Voxt exit because it contains no Voxt configuration writes.
7. Run `doctor` with the same project. Follow [acceptance](references/acceptance.md)
   with the user. Report configuration applied, native skill discovery, model
   readiness and physical acceptance separately. Never label pending work done.

The `setup.py` commands accept `--home`, `--voxt-app` and `--codex-app` for explicit paths;
place these options before the subcommand. Do not use `--home` to redirect a
real user's installation into a test home. Runtime commands have no daemon.

`rollback --project ABSOLUTE_PROJECT --transaction TRANSACTION_ID` restores only
this transaction's owned changes. It refuses to overwrite subsequent user
edits. Private receipts and database backups live outside the repository in
`~/Library/Application Support/AgentWalkieSetup/`.
Voxt ownership and operation locking are shared by projects in the same user
home. Roll back the latest transaction first, with its recorded project.
Keep the managed skill files closed in other editors during writes.
Applied `0.3.0-preview.1` installations must be rolled back with their original bundle
before upgrading; this version does not migrate old receipts.
If a previous kit installed `walkie-setup/assets/skills/walkie-voice-task/SKILL.md`,
roll back that installation before upgrading. The nested source can register a
duplicate native skill. New kits use a reference file named `assets/voice-task.md`.
Recovery accepts the older owned source path; do not delete unowned files.

For updates, rerun this workflow from the new, reviewed bundle. Existing owned
files can be updated only if their hashes still match the receipt. Do not turn
an unknown client's directory convention into a supported adapter.
