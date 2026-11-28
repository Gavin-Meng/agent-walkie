# Physical acceptance

Run only after the user approves the concrete configuration and normal macOS
permissions are granted. Do not replace physical speech with synthetic WAVs,
scripted text insertion or a clipboard observer.

1. Open Codex's native draft input in the selected project. Confirm native skills
   appear in its skill selector. Do not change account, model or harness settings.
2. Hold Fn, speak “Explain what an HTTP server does. Do not modify any file.”
   and release Fn. Observe recording starts after holding and ends after release.
   Check the first syllable, exact negation, draft destination and absence of
   automatic submission. The user reviews and submits the draft.
3. Use real Chinese/English/Japanese speech as selected. Cover paths, function
   names, versions, decimals, quantities and explicit corrections. Record errors,
   manual edits and retries; do not promise preservation based only on a prompt.
4. Test a short Fn tap, Fn combinations, Escape cancellation, missing microphone
   permission and OS Fn/Globe behavior. None should unexpectedly send a task.
5. Switch to a non-coding application with existing enhancement rules. Confirm
   its old behavior, dictionary profile and providers remain unchanged. Within
   Warp, VS Code or a generic terminal, confirm Walkie makes no scene assumption.
6. Measure hold-to-recording and release-to-draft separately for cold and warm
   runs. Report sample count and percentiles; the source's 300 ms threshold is
   not a measured end-to-end latency.
7. Reapply the same plan inputs: no duplicate hotkeys, groups or skills. Check a
   deliberate unrelated setting change survives rollback. A modified owned field
   must block rollback until reviewed.

State each result as observed, failed or untested. Installation completion does
not imply physical acceptance, recognition accuracy or model readiness.
