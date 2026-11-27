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

## Optimizer study

The new frozen transcript corpus has 6 development, 6 calibration and 30
held-out test cases. Its reference strings, expected clarification, exact
protected spans and routes are in [optimizer_cases.json](optimizer_cases.json).
The corpus SHA256 is
3e5f6b5ca0396ab58d975c03f356094c75cf3c432323967fe176c05d25e2e271.

The benchmark distinguishes original text, Voxt native cleanup, a plain LLM
rewrite, Voxt with conservative custom rules, and Walkie patches. B, C and D
use the same Qwen2.5-1.5B Q4_K_M and llama.cpp build linked above. The Voxt
rows execute Go compose, output parsing and the OpenAI adapter from upstream
on Linux. The macOS audio capture and Apple optimization backend are outside
this measurement.

- Case-level edit accuracy requires that a changed output exactly matches the
  frozen minimal reference. The protected-span score checks exact substrings.
  A difference can include capitalization or spacing as well as a semantic
  change. Raw text has zero accepted changes, so edit accuracy is undefined.
- Per-case wall times cover the optimizer only. The optional model results
  distinguish the model-gated subset from the overall cohort. A timed-out
  request may lack a token count.
- The held-out set used explicit boundaries and annotations. There was no fit
  or calibration on it. The later timeout fix reserves response overhead
  without changing the rules for accepting an edit.
- The 12 WAV clips in the original benchmark were also replayed through
  Qwen3-ASR with the deterministic fast path. ASR and routing times appear
  per sample in the JSON. The existing low-volume clip remains included.
- The optional noise probe sets the white-noise level to an 8 dB signal-to-noise
  ratio and uses a fixed seed. It records the clean and noisy outcomes for two
  clips separately from the main benchmark. [Noise results](../docs/evidence/optimizer-noise-probe.json)

Reproduce the local path and the plain rewrite using the same model server
documented above. Give the server model alias **walkie-optimizer**.

~~~bash
mkdir -p benchmark/results
python benchmark/optimizer_eval.py score --name raw --output benchmark/results/optimizer-raw.json
python benchmark/optimizer_eval.py local \
  --asr-dir ~/.cache/agent-walkie/sherpa-onnx-qwen3-asr-0.6B-int8-2026-03-25 \
  --output benchmark/results/optimizer-fast.json
python benchmark/optimizer_eval.py local --url http://127.0.0.1:8091 \
  --output benchmark/results/optimizer-selective.json
python benchmark/optimizer_eval.py rewrite --url http://127.0.0.1:8091 \
  --output benchmark/results/rewrite.jsonl
python benchmark/optimizer_eval.py score --input benchmark/results/rewrite.jsonl \
  --name rewrite --output benchmark/results/rewrite.json
~~~

Add **--noise-check** to the ASR command to repeat the separate noise probe.

For Voxt, check out SGLang-Omni commit
0f70d9c7c41c3e239dc129cb7b2c321e815c92e4, and build the driver inside its Voxt
module with Go 1.27.1. Each stdin line is a JSON object with **id** and **text**
from the corpus. Run the driver once as-is and once with **-custom**.

~~~bash
mkdir -p "$VOXT/walkie_benchmark"
cp benchmark/voxt_cleanup.go "$VOXT/walkie_benchmark/main.go"
(cd "$VOXT" && go build -o /tmp/walkie-voxt-cleanup ./walkie_benchmark/main.go)
python -c 'import json; [print(json.dumps({"id": r["id"], "text": r["text"]}, ensure_ascii=False)) for r in json.load(open("benchmark/optimizer_cases.json"))]' > /tmp/walkie-transcripts.jsonl
/tmp/walkie-voxt-cleanup -url http://127.0.0.1:8091/v1 < /tmp/walkie-transcripts.jsonl > benchmark/results/voxt-native.jsonl
/tmp/walkie-voxt-cleanup -custom -url http://127.0.0.1:8091/v1 < /tmp/walkie-transcripts.jsonl > benchmark/results/voxt-custom.jsonl
python benchmark/optimizer_eval.py score --input benchmark/results/voxt-native.jsonl \
  --name voxt-native --output benchmark/results/optimizer-voxt-native.json
python benchmark/optimizer_eval.py score --input benchmark/results/voxt-custom.jsonl \
  --name voxt-custom --output benchmark/results/optimizer-voxt-custom.json
~~~

[Full result and pilot caveats](../docs/optimizer-validation.md)

## Product experience study

Run the expanded 96-case Optimizer evaluation and the browser timings using the
default installation. `browser_latency.py` needs the optional Playwright test
dependencies and its Chromium download.

~~~bash
mkdir -p benchmark/results
sha256sum -c benchmark/SHA256SUMS
python benchmark/optimizer_eval.py --cases benchmark/optimizer_holdout_v2.jsonl local \
  --output benchmark/results/optimizer-holdout-v2.json
python -m pip install -e '.[test]'
python -m playwright install chromium
PYTHONPATH=. python tests/browser_latency.py --output benchmark/results/browser-latency.json
~~~

### ASR assets

The additional models, FFmpeg and PyArrow are benchmark-only dependencies. Keep
the application installation and its Qwen3 model from the quick start. Use
FFmpeg 7.0.2 for the same denoiser and record your CPU when comparing times.

- Download and unpack the two named archives and fetch `silero_vad.onnx` into
  one `assets` directory from the [sherpa-onnx ASR release](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models).
- Download the [Google FLEURS Mandarin test parquet at the pinned revision](https://huggingface.co/datasets/google/fleurs/blob/3bd14c9e9a586a247dfd19baf40fafa57f57c6ab/cmn_hans_cn/test-00000-of-00001.parquet)
  to `assets/fleurs-test.parquet`. Seed 42 selects three distinct sentences for
  each dataset gender label, with clip durations between three and seven seconds.
- Join channel 1 segments 000000 through 000005 from the [pinned DEMAND office mirror](https://huggingface.co/datasets/SPARCO-project/benchmark_DEMAND_noise/tree/9494656cfa837f881a718db97111c35d331a6e5b/data/scorer_val/OOFFICE).
  The office mixture uses a deterministic offset per clip.

~~~text
SHA256
7305f7905bfcf77fa0b39388a313f3da35c68d971661a65475b56fb2162c8e63  sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2025-09-09.tar.bz2
911b2083efd7c0dca2ac3b358b75222660dc09fb716d64fbfc417ba6c99ff3de  sherpa-onnx-whisper-base.tar.bz2
9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6  silero_vad.onnx
87c0aebbe183f3a36ac87b5c3421b6ab57036824744ff695029a3f858e7622fd  fleurs-test.parquet
c112ca90c49d24c9b70419b9876f562b149cea2a1faf91bc9160583ee1a31da8  office.wav
~~~

~~~bash
asset_dir=.local/experience/assets
python3 -m venv .local/experience/prep
.local/experience/prep/bin/python -m pip install pyarrow==24.0.0
PYTHONPATH=. .local/experience/prep/bin/python benchmark/asr_compare.py prepare \
  --fleurs "$asset_dir/fleurs-test.parquet" --output "$asset_dir/fleurs"
python - "$asset_dir" <<'PY'
import io, sys, wave
from pathlib import Path
from urllib.request import urlopen
root = Path(sys.argv[1])
mirror = ('https://huggingface.co/datasets/SPARCO-project/benchmark_DEMAND_noise/resolve/'
          '9494656cfa837f881a718db97111c35d331a6e5b/data/scorer_val/OOFFICE/')
with wave.open(str(root / 'office.wav'), 'wb') as output:
    output.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
    for i in range(6):
        with urlopen(mirror + f'OOFFICE_ch01_{i:06d}.wav?download=true', timeout=30) as response:
            data = response.read()
        with wave.open(io.BytesIO(data), 'rb') as segment:
            output.writeframes(segment.readframes(segment.getnframes()))
PY
export CUDA_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=1
for variant in qwen sensevoice whisper qwen-afftdn qwen-vad; do
  python benchmark/asr_compare.py run --variant "$variant" --models "$asset_dir" \
    --human "$asset_dir/fleurs" --office "$asset_dir/office.wav" \
    --output "benchmark/results/asr-$variant.json"
done
~~~

### Live development replay

Start the local Qwen2.5 1.5B llama.cpp server under alias `walkie-optimizer`
and compile the pinned Voxt cleanup driver as in the optimizer study. Check out
[Superpowers at 22f0b463](https://github.com/obra/superpowers/tree/22f0b463e7a5e579904dd6211a520321035526f7).
The `workflow_audio` directory contains the exact public synthetic voice clips.
The runner uses a signed-in native Codex CLI to seed independent projects with
the same history and tests the results using Python's unittest and a file diff.

~~~bash
PYTHONPATH=. python tests/live_product_compare.py --auth-file ~/.codex/auth.json \
  --audio benchmark/workflow_audio --voxt-driver /tmp/walkie-voxt-cleanup \
  --skills /path/to/superpowers/skills --output benchmark/results/product-linux-replay.json
~~~

[Results and Mac measurement procedure](../docs/product-acceptance.md)
