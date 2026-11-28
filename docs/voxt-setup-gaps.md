# Voxt Setup gaps — local proposal, not published

Pinned source: `a6e2fc6d98ab6abbed1c0ea40d0a7d6d038f3d74`.
Priorities below are proposals, not implemented APIs or maintainer commitments.
Existing Fn support should be reused before proposing another Fn implementation.

| Priority | Observed boundary | Small general upstream proposal | Acceptance |
|---|---|---|---|
| First | `main.go` dispatches history, transcribe and dictionary commands; model downloads are internal `models.Manager` operations | A local CLI/socket facade for catalogue/status/download/cancel, backed by the existing manager and claims; return machine-readable progress and terminal state | Repeated install, checksum failure, cancellation, shared claims and disk-space failure preserve manager semantics; no new model downloader |
| First | App Enhancement has scene groups; dictionary uses one global active profile | Optional scene dictionary profile resolved once per recording, passed to the existing dictionary snapshot; never change global active profile | Coding → non-coding → unknown scene keeps the user's global profile; no stale switch after cancellation |
| Later | Context matching uses foreground app and browser URL, without terminal session identity | Assess whether a client can supply an authenticated local context; unknown identities continue the existing fallback | Agent and normal shell in the same terminal do not inherit each other's scene |

For the first two, check current upstream issues and PRs before implementation.
The sparse source checkout is incomplete and no upstream build was claimed.
Draft changes should be reviewed locally before any GitHub Issue, comment or PR.
The earlier #3054 dictation-result proposal remains historical work, separate
from this setup kit's ordinary Voxt insertion path.
