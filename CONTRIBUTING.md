# Contributing

Agent Walkie is Voxt's setup and scenario kit for Vibe Coding.
Start with [setup and boundaries](docs/setup-preview.md). Use Voxt's supported
capabilities before proposing a new subsystem. Keep changes small and independently
reviewable; do not add another recorder, ASR runtime, app or daily agent loop.

Run setup regressions in temporary homes:

```bash
python3 -m unittest discover -s tests/setup -v
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip
python3 scripts/package_setup.py /absolute/path/Agent-Walkie-Setup.zip --verify-only
```

Include the OS, Voxt version, client version, reproduced behavior and relevant
test results. Do not include accounts, private configuration, audio or history.
Tests must preserve existing settings and refuse unsafe writes. Report
configuration checks, actual client discovery and human speech acceptance
separately. Fixes to native directories should cite the client's official docs.

Keep [English](README.md), [Chinese](README.zh-CN.md) and [Japanese](README.ja.md)
claims and version prompts aligned. Detailed docs also have three language
versions. Branding is original; see [brand notice](assets/brand/NOTICE.md).
For general capabilities missing from Voxt, inspect existing upstream issues
and PRs before proposing the smallest change to its current implementation.

Historical recording/browser code remains for reproducibility, outside the
setup package. Its tests and old dependencies apply only when changing that
code; they are not installation requirements for the current product.
