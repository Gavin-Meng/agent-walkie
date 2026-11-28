# Voice Agent Benchmark

The corpus contains twelve original commands synthesized with Kokoro. It includes
English, Mandarin, mixed-language terms, duplicate session names, a relative
date, and a clip attenuated to 3.5% amplitude. The prompts, gold labels, WAV
files, and hashes are in this directory. They are available under CC0 1.0.

## Reproduce

Run from the repository root after installing Agent Walkie and fetching the
pinned ASR model. Download the CPU build of [llama.cpp b12810][llama] and one
of the pinned GGUF files. The main baseline uses 1.5B.

| Model | Revision | GGUF SHA256 |
| --- | --- | --- |
| [Qwen2.5-1.5B-Instruct][big] Q4_K_M | 91cad51170dc346986eccefdc2dd33a9da36ead9 | 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e |
| [Qwen2.5-0.5B-Instruct][small] Q4_K_M | 9217f5db79a29953eb74d5343926648285ec7e67 | 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db |

~~~bash
sha256sum -c benchmark/SHA256SUMS
./llama-server --host 127.0.0.1 --port 8091 -c 1024 -t 4 -ngl 0 \
  --alias intent-baseline -m /path/to/qwen2.5-1.5b-instruct-q4_k_m.gguf
~~~

Run the evaluator in a second terminal.

~~~bash
python benchmark/evaluate.py \
  --model-dir ~/.cache/agent-walkie/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25
~~~

To recreate the WAV files, download **kokoro-int8-multi-lang-v1_0.tar.bz2**
from [the sherpa-onnx model release][tts]. SHA256
72c347230107ef8a31098ec4d468a605244beef5f1ed00db97efa13518800653.

~~~bash
python benchmark/generate.py --model-dir /path/to/kokoro-int8-multi-lang-v1_0
~~~

[llama]: https://github.com/ggml-org/llama.cpp/releases/tag/b12810
[big]: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9
[small]: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67
[tts]: https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models

## Evaluation

- **A** runs ASR and produces text. **B** adds a local LLM intent classifier
  with JSON schema constrained output, temperature 0 and seed 42.
  **C** uses Walkie's command parser, session grounding and structured preview.
- Gold text, intent and target IDs come from **fixtures.json**. The evaluator
  counts edit distance on Han characters for CER and English tokens for WER,
  on cases with those reference units. Terms use a case-insensitive token match,
  allowing word breaks in an acronym or compound.
- Grounding uses exact fixture IDs and includes cases that should execute a
  selection or prepare a task. A duplicate name must abstain. False previews
  are confirmation cards on the three negative commands. The fixture does not
  call the real Codex backend.
- A/B/C latencies are measured from saved PCM through their last stage after warmup.
  P50/P95 use linear interpolation for twelve samples. A and C share the ASR
  measurement in each run. The browser execution trace measures confirmation
  through provider completion separately.
- This comparison measures complete configurations. It does not isolate the effect
  of adding session context to a fixed classifier.

## Results

| Metric | Result |
| --- | --- |
| Chinese CER | 10 / 43 edits (23.3%) |
| English WER | 4 / 41 edits (9.8%) |
| Technical terms | 7 / 9 (77.8%) |
| B intent, Qwen 1.5B | 9 / 12 |
| C intent | 10 / 12 |
| C session grounding | 5 / 7 |
| C correctly abstained on duplicate name | 1 / 1 |
| C false confirmation previews | 0 / 3 |
| A P50 / P95 | 1.257 s / 1.547 s |
| B P50 / P95, Qwen 1.5B | 2.270 s / 2.695 s |
| C P50 / P95 | 1.258 s / 1.548 s |

The Chinese date command was mistranscribed. The attenuated mixed-language
sample lost the Codex name. Neither generated a confirmation card. The 0.5B
baseline scored 2/12 on the same audio and frequently predicted a list intent.

The live smoke has one successful confirmed voice action on a real persisted
Codex thread and one successful separate typed action. It also checks the
unselected thread's turn count. Fault injection covers loss of the submission
response, read reconnect, event duplication and duplicate confirmation.
See [validation](../docs/validation.md) for the different test boundaries.

[1.5B per-case results](../docs/evidence/benchmark-1_5b.json) ·
[0.5B per-case results](../docs/evidence/benchmark-0_5b.json) ·
[Live voice trace](../docs/evidence/browser-native.json)
