# Reuse decisions

Evidence collected 2026-11-27. The earlier [source matrix](docs/research.md)
covers the original eight candidates, including native T3 Linux, Nexting
conformance, Qwen orchestration, Heard, Voxt and Anya source tests.

## Speech and editing

| Candidate | Evidence | Decision |
| --- | --- | --- |
| Voxt / SGLang-Omni | Apache-2.0. Native Go compose, session and LLM suites passed on Linux, including dictionary and custom rules. Ran those native cleanup packages against Qwen2.5-1.5B on CPU. | Try the Mac app and official file CLI on Mac. Retain the Linux ASR path and the independent patch check. |
| Handy | MIT. Mature offline dictation, CLI and transcript hook inspected. | Candidate for input integration when callbacks and capture identity are validated. |
| OpenWhispr | MIT, v1.12.2, HEAD f0c0f51. Native validation function rejected a duplicated transcript in Node. The same function accepted a test with the negation removed. | Keep as a dictation reference. Its duplicate guard addresses a narrower concern than authorization and semantics. |
| zk2/asr_error_correction | HEAD 96a56c3. No LICENSE or declared project license in the audited snapshot. The six metrics tests passed with RapidFuzz installed. | Use the preserve-correct-input evaluation idea. Keep its code and commercial model dependencies out of the distribution. |
| GECToR | Apache-2.0, HEAD 3d41d28. Token labeling and English GEC model pipeline. | Use the local-edit idea. Benchmark evidence does not call for its models or a new training stack. |
| RapidFuzz | MIT, v3.14.6, source HEAD 1215c48. Executed the ratio for “resume session two” and “resume session one”, which scored 88.89. | Valid for offline edit distance. Target identity and protected text use exact checks. |
| MAPIE | BSD-3-Clause, v1.6.0, HEAD e4c4f5f. Conformal classification and risk-control source inspected. | Reassess with enough representative calibration data and independent deployment samples. |

### Upstream sources

- [Voxt compose](https://github.com/sgl-project/sglang-omni/tree/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/compose) · [Dictionary test](https://github.com/sgl-project/sglang-omni/blob/0f70d9c7c41c3e239dc129cb7b2c321e815c92e4/Voxt/internal/session/dictionary_test.go)
- [OpenWhispr release](https://github.com/OpenWhispr/openwhispr/releases/tag/v1.12.2) · [Cleanup validator](https://github.com/OpenWhispr/openwhispr/blob/f0c0f51fdf24eb022946f1493cf3593bf62686b7/src/utils/cleanupOutput.ts) · [Hotkey issue](https://github.com/OpenWhispr/openwhispr/issues/3449) · [Recent PR](https://github.com/OpenWhispr/openwhispr/pull/3470)
- [ASR Error Correction metrics](https://github.com/zk2/asr_error_correction/blob/96a56c3806616164fae8c324d333cb8732945f2b/asrec/metrics.py) · [GECToR implementation](https://github.com/grammarly/gector/tree/3d41d2841512d2690cffce1b5ac6795fe9a0a5dd) · [Tag, Not Rewrite](https://aclanthology.org/2020.bea-1.16/) · [GECToR compatibility PR](https://github.com/grammarly/gector/pull/199)
- [RapidFuzz release](https://github.com/rapidfuzz/RapidFuzz/releases/tag/v3.14.6) · [fallback validation PR](https://github.com/rapidfuzz/RapidFuzz/pull/520) · [MAPIE release](https://github.com/scikit-learn-contrib/MAPIE/releases/tag/v1.6.0) · [Coverage issue](https://github.com/scikit-learn-contrib/MAPIE/issues/1036) · [shape validation PR](https://github.com/scikit-learn-contrib/MAPIE/pull/1034)

Native Voxt cleanup and the custom instructions both lost annotated
critical spans in the independent corpus. The custom case produced
“Interrupt session 2.” from “Interrupt session 2, not session 1.”
The same-host custom P95 was 2.74 s. These observations justify a small,
deterministic local verifier and an immutable original. The production
path uses ordinary Python and an allowlist of permitted spans. It reuses
sherpa-onnx Qwen3-ASR and native browser capture. The optional local model
test failed its 800 ms target, so normal execution remains model-free.
See [data and reproduction](benchmark/README.md#optimizer-study).

The risk/coverage reporting follows selective prediction. An LLM label
in the experimental path is advisory. Temperature scaling and conformal
calibration both need data that this pilot does not supply.
[Selective classification](https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) ·
[Calibration study](https://proceedings.mlr.press/v70/guo17a.html)

The product pilot exercised three offline recognizers and two maintained audio
front ends on the same 75 inputs each. Keep Qwen3 as the default. SenseVoiceSmall
reduced warm CPU latency and memory at a cost in mixed-language technical terms.
FFmpeg `afftdn` and Silero VAD reduced white-noise errors in the public Mandarin
subset. The former increased errors with recorded office background. The latter
dropped some quiet speech. Both stay available as benchmark treatments.
[Results and assets](docs/product-acceptance.md#asr-对照) ·
[sherpa-onnx model support](https://k2-fsa.github.io/sherpa/onnx/c-api/html/) ·
[FFmpeg filter](https://ffmpeg.org/ffmpeg-filters.html#afftdn) ·
[Silero implementation](https://github.com/snakers4/silero-vad)

### Alpha integration checks

- **Voxt 2.1.4, Apache-2.0.** The stable file CLI calls macOS
  `afconvert`, passes audio to a running Voxt App over its file socket,
  and exposes SRT or text output. Use the documented file path to compare
  transcriptions on Mac. On-device capture, shortcut behaviour and
  original-transcript handoff remain device checks.
  [Release](https://github.com/sgl-project/sglang-omni/releases/tag/voxt-v2.1.4) ·
  [File CLI source](https://github.com/sgl-project/sglang-omni/blob/voxt-v2.1.4/Voxt/transcribe_cli.go)
- **Handy 0.10.2, MIT.** Its source declares running-instance toggle and
  cancel commands, plus headless `--transcribe-file WAV --json` for an
  installed model. The optional transcription hook receives the text
  about to be pasted and can replace it. Verify where that text comes from
  and how cancellation and capture identity survive the handoff before
  using it for Agent Walkie.
  [Release](https://github.com/cjpais/Handy/releases/tag/v0.10.2) ·
  [CLI](https://github.com/cjpais/Handy/blob/v0.10.2/src-tauri/src/cli.rs) ·
  [Hook](https://github.com/cjpais/Handy/blob/v0.10.2/src-tauri/src/transcription_hook.rs)
- **DSPy 3.5.0, MIT.** Source parsing verified that GEPA supports a
  metric-call budget and a reflection model, and MIPROv2 takes separate
  prompt and task models and a trial count. Both accept training and
  validation sets. Evaluate them offline with fixed budgets, the protected
  span checks and an untouched holdout before considering runtime adoption.
  This check covered the source interfaces. Model optimisation remains an
  experiment.
  [GEPA source](https://github.com/stanfordnlp/dspy/blob/3.5.0/dspy/teleprompt/gepa/gepa.py) ·
  [MIPROv2 source](https://github.com/stanfordnlp/dspy/blob/3.5.0/dspy/teleprompt/mipro_optimizer_v2.py)

## Scenario skills

- Claude Scholar MIT, audited local commit 9037873. Reuse scenario-oriented
  organization and separate host installation. Its research pipeline has a
  different scope from spoken coding commands.
  [Claude Scholar](https://github.com/Galaxy-Dawn/claude-scholar/tree/9037873)
- Superpowers MIT, 22f0b463. The small Debug and Verify skills adapt its
  systematic diagnosis and evidence-before-completion guidance. Each ships
  with the original MIT notice. Codex ran both on the isolated lab fixture.
  [Systematic debugging](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md) ·
  [Verify before completion](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md)
- GSD MIT, bdcaab2c. Its verification workflow and multi-client installer
  inform the portability design. Session notes, phased state and runtime
  orchestration make sense for longer projects. This prototype uses one
  native turn and loads only the selected small skill.
  [GSD verification](https://github.com/gsd-build/get-shit-done/blob/bdcaab2c752d9a33a1a1ca9acf3a3c81fb991815/commands/gsd/verify-work.md)
- Agent Skills gives an open layout for metadata and progressively loaded
  text. The install command exports exact files to each client’s documented
  project directory. Walkie does not write global client settings.
  [Agent Skills format](https://agentskills.io/specification) ·
  [Codex skills](https://learn.chatgpt.com/docs/skills) ·
  [Claude skills](https://code.claude.com/docs/en/skills) ·
  [Kimi locations](https://www.kimi.com/code/docs/en/kimi-code-cli/customization/skills.html) ·
  [OpenCode locations](https://opencode.ai/docs/skills/)

## Agent control

- Codex App Server is the implemented client. Build on its persisted CLI
  thread storage, native continuation, turn events and interrupt. Local code
  only resolves the target and guards user intent. Two real Codex browser
  sessions and the paired development pilot validate the routing.
  [App Server contract](https://learn.chatgpt.com/docs/app-server)
- Claude Agent SDK 0.2.189 and CLI 2.1.332 were inspected. Native SDK exposes
  project-scoped list/read, resume, stream and interrupt for its own connection.
  Scratch CLI probes and a read-only probe under the normal account returned
  a provider login error. A successful native Claude turn remains the next
  gate for implementing and verifying its adapter.
  [SDK sessions](https://code.claude.com/docs/en/agent-sdk/sessions) ·
  [Python SDK](https://code.claude.com/docs/en/agent-sdk/python)
- Kimi documents native ACP and its server session APIs. OpenCode provides a
  server SDK and session events. Keep them as candidates until real sessions,
  cancellation and native approval are verified on each.
  [Kimi Server API](https://www.kimi.com/code/docs/en/kimi-code-cli/reference/server-api.html) ·
  [OpenCode SDK](https://opencode.ai/docs/build/sdk/) ·
  [ACP v1](https://agentclientprotocol.com/protocol/v1/session-setup)
- T3 remains the integration option for its managed threads and supported
  imports. Nexting’s public device profiles remain the hardware candidate
  when a test unit is available.
  [T3 external agents](https://github.com/pingdotgg/t3code/blob/8124f2e9735059afc190ae4a1d418efb41d9b5fb/docs/user/outside-agents.md) ·
  [Nexting device profiles](https://github.com/Nexting-ai/nexting/tree/3acb2c1ec7affa84fda6e7acce76bace98cdb2ab/devices)
