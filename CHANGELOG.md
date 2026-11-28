# Changelog

## 0.4.0-preview.1

- Add first installation of official Voxt 2.1.4 with pinned hash/size,
  Developer ID team, code signature and Gatekeeper checks. Preserve first-launch
  quarantine and never replace an existing app.
- Add native project/user Skills for Claude Code, Kimi Code, OpenCode and
  Gemini CLI alongside Codex. Deduplicate shared directories and allow
  Skills-only installation without Voxt configuration writes.
- Add original light/dark logo, icon and social preview; align English,
  Simplified Chinese and Japanese installation prompts and usage pages.
- Package the new scripts, client matrix, multilingual docs and branding with
  a deterministic content manifest.
- Read a cleanly stopped WAL database without creating auxiliary files when
  SQLite's normal read-only opening fails; refuse snapshot reads with live
  journals, unknown/running Voxt, or a changing database.
- Keep voice-task source in a reference file rather than a nested `SKILL.md`,
  avoiding duplicate native discovery. Older nested sources require transaction
  rollback before upgrade; recovery still accepts the owned legacy path.

This remains a preview. Model setup uses Voxt's official UI; fully automatic
model deployment, scoped dictionaries, terminal session matching, clean-Mac
installation and human Fn speech acceptance are not completed.

## 0.3.0-preview.2

First public setup preview: plans, Codex app scene, native Codex Skills,
private backups, ownership-aware updates and transaction recovery.
