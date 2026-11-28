# Agent Walkie

## Current product scope

The current implementation is Voxt's setup and scenario kit for Vibe Coding.
Use `.trae/skills/walkie-setup/` and `docs/setup-preview.md`. Daily input belongs
to Voxt; do not build another recorder, ASR runtime, agent, app or web service.
The setup CLI is standard-library-only; do not install legacy ASR dependencies
for setup. Native client accounts, model providers and approvals stay unchanged.
Do not publish, commit, push or modify real user configuration without the
authorization required for that action. Test writes in a temporary home first.

The policy below documents the historical harness. Preserve its code and test
evidence; it is not the current product's installation or daily input path.

Speak naturally. Code precisely.

This is the project engineering policy for the precision-first voice-native
coding harness. Use the applicable parent workspace rules for machine access,
credentials and resource scheduling.

## Implementation order

1. Find and run relevant open-source components, SDKs or protocols. Verify
   source, license, maintenance and actual interface behavior.
2. Prefer direct use, configuration, a supported extension or a small upstream
   change. Record evidence and the remaining gap in REUSE.md.
3. Implement only what the gap requires. Preserve the verified Codex, browser
   and ASR paths. Keep hardware, additional clients and training behind evidence.

## Development environment and portability

- MacBook Pro is the primary environment for product development, deployment,
  UX, and device acceptance. Keep Linux compute runs separate from the product.
  Daily use must work without SSH, a lab server, or a GPU.
- Share Optimizer, scenario routing, Skills, agent contracts and adapters,
  confirmation and safety logic, and evaluation scoring. Keep audio, global
  shortcuts, permissions, window interaction, native paths and process or
  socket details at the platform boundaries. Add a thin adapter when concrete
  platform evidence requires it.
- Evaluate Voxt as an optional macOS input and Handy as a cross-platform input.
  Keep the existing browser and sherpa-onnx path available. Check licenses,
  integration contracts and device results before adopting a backend.
- Prioritize the Mac acceptance path. Add a macOS, Windows and Linux CI matrix
  as those paths become runnable. Track dependency resolution, automated tests
  and physical-device acceptance separately for each platform.
- Pin a Git commit, inputs, environment and device allocation for remote
  experiments. Run jobs with the approved scheduler and a durable log. Keep
  weights, private recordings, raw logs and experiment environments off Git.
  See [Mac setup](docs/macos-apple-silicon.md) and
  [remote experiments](docs/remote-experiments.md).

## Product invariants

- Keep the exact ASR transcript. Display it before suggestions. Default to
  Minimal, permit Raw, and require an explicit choice for Structured.
- Route scenes and bind sessions from original or explicitly edited input.
  The optimizer never grants permission, changes session identity or adds work.
- Prefer deterministic edits. Independently reject unsupported patches.
  Preserve negation, quantities, identifiers, paths, prior scope and constraints.
  Treat ambiguity in those fields as a reason to ask, and keep clear text intact.
- Use the original when an optional model misses its deadline. Stop uncertain
  control actions. Ignore late results after editing, cancellation or submission.
- Confirm consequential controls using a real client and native session/turn ID.
  Treat confirmation in Walkie and native tool approval as separate actions.
  Preserve existing harness permissions and report native outcomes.
- Ask and Plan have read-only scope. Review and Verify do not imply fixes.
  Debug distinguishes diagnosis from authorized repair. Iterate preserves the
  prior constraints still relevant to the request.
- Load only applicable Agent Skills. Preserve one portable source. Keep the
  harness responsible for tools, context and code execution.

## Evidence and release

- Freeze development, calibration and independent test partitions before reporting.
  Use actual hardware, ASR, local model or protocol results where available.
  Give numerators, denominators, latency boundaries and known failure cases.
- A Linux fixture is evidence for that code path. macOS, physical device and
  mixed-client behavior require their own validation.
- Aim for 100 ms fast-path P95, 800 ms selective-path P95 and a 1000 ms default
  deadline. Treat these as design targets until measured.
- Respect lab allocation, use CPU by default and avoid training without a
  repeatable error pattern and a credible benefit.
- Keep internal data, credentials, outputs containing sensitive information and
  private audio outside publication materials. Public creation, push and vendor
  outreach require explicit permission.
- Track progress in docs/task_plan.md, capabilities and design in docs, and
  reproduce experiments through benchmark and tests.
