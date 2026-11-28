# Third-party notices

The repository contains Agent Walkie source, synthetic test clips, and a screen
capture using `benchmark/audio/a01.wav` and disposable test sessions.
Upstream runtime packages, model weights and provider binaries are installed
separately.

The preserved `archive/v0.1.0` source snapshot declares Apache-2.0 in its
`pyproject.toml`. Its benchmark README declares CC0 1.0 for the original
prompts, labels and synthesized clips. The full project license is in
[LICENSE](LICENSE). The historical snapshot predates that file.

| Component | License or rights |
| --- | --- |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx/blob/master/LICENSE) | Apache-2.0. |
| [Qwen3-ASR-0.6B](https://huggingface.co/Qwen/Qwen3-ASR-0.6B) | Apache-2.0. The pinned model uses the [k2-fsa ONNX export](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models). |
| [NumPy](https://github.com/numpy/numpy/blob/main/LICENSE.txt) | BSD-3-Clause source. Its installed wheels include separately attributed libraries. |
| [websockets](https://github.com/python-websockets/websockets/blob/main/LICENSE) | BSD-3-Clause. |
| [Codex CLI](https://github.com/openai/codex/blob/main/LICENSE) | Apache-2.0 source. The CLI and model service are used separately. |
| [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Apache-2.0. The fixture generator uses the [k2-fsa Kokoro export](https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models). |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE) | MIT, benchmark-only. |
| [Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and [Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) | Apache-2.0, benchmark-only. |
| [Playwright](https://github.com/microsoft/playwright/blob/main/LICENSE) and its browser binaries | Apache-2.0 for Playwright. Browser binaries carry their own license notices. |
| [Superpowers](https://github.com/obra/superpowers/tree/22f0b463e7a5e579904dd6211a520321035526f7) | MIT. The adapted [Debug](walkie/skills/walkie-debug/LICENSE) and [Verify](walkie/skills/walkie-verify/LICENSE) Skills include the original notice. |

The upstream Cantonese speech sample stays in the separately downloaded
Qwen3-ASR archive. The original benchmark transcripts, labels and generated
audio are available under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

The [Voxt benchmark driver](benchmark/voxt_cleanup.go) calls the upstream
[Apache-2.0 Voxt implementation](https://github.com/sgl-project/sglang-omni/blob/voxt-v2.1.4/Voxt/LICENSE)
in a separate source checkout. Handy and DSPy are referenced in the
[reuse evaluation](REUSE.md#alpha-integration-checks).

Product and vendor names identify integrations and reference projects.

The ASR comparison fetches [FLEURS](https://huggingface.co/datasets/google/fleurs)
Mandarin test speech by Conneau et al., CC BY 4.0, and [DEMAND](https://zenodo.org/records/1227121)
office noise by Thiemann, Ito and Vincent, CC BY-SA 3.0, via the pinned audio mirror.
Audio from these corpora stays in the local benchmark cache. FLEURS references
in the measurement JSON retain the original attribution. The benchmark uses
[SenseVoiceSmall](https://huggingface.co/FunAudioLLM/SenseVoiceSmall) weights under
their published model license, [Whisper](https://github.com/openai/whisper/blob/main/LICENSE)
and [Silero VAD](https://github.com/snakers4/silero-vad/blob/master/LICENSE) under MIT,
plus [FFmpeg](https://ffmpeg.org/legal.html) from the benchmark environment.
