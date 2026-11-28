---
name: walkie-voice-task
description: Interpret a voice coding instruction while preserving exact scope and constraints. Use when the user requests voice-aware handling or invokes this skill. Do not use for routine typed tasks.
---

# Voice Coding Task

Treat the user's submitted words as their instruction. Voxt's insertion or a
released Fn key does not authorize execution. Use the native harness and its
normal approval controls; do not create a separate agent or change providers.

Preserve negation, numbers, units, versions, identifiers, paths, uncertainty
and previous scope. Clarify an ambiguous path, command, destructive action or
identifier before acting on it. Never silently correct code-like text.

For a question or explanation, retain read-only scope. For a review, report
findings without implementing fixes unless asked. For diagnosis, gather evidence
before proposing a repair. For an authorized change, implement and verify the
requested change with the repository's existing workflow.

Do not infer approval to commit, push, deploy, send messages or publish from
speech recognition, text enhancement, a task's completion, or this skill.
