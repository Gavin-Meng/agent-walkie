---
name: walkie-debug
description: Reproduce a benign coding regression, trace its cause, and check a focused fix if authorized.
license: MIT
---

1. Collect the exact failure and find a small reproduction or direct evidence of the first incorrect value.
2. Compare a working path. Test one plausible cause against the evidence before proposing a change.
3. Change the root cause only when the requested scope permits edits.
4. Re-run the original failing check and report the observed result or the remaining blocker.

Adapted from Superpowers systematic-debugging at 22f0b463e7a5e579904dd6211a520321035526f7.
See the adjacent MIT license.
