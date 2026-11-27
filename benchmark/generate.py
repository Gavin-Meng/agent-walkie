"""Generate the public synthetic audio fixtures using pinned Kokoro weights."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

import numpy as np
import sherpa_onnx


BASE = Path(__file__).resolve().parent
SAMPLE_RATE = 16000


def write_wav(path, samples, rate, gain=1.0):
    signal = np.asarray(samples, dtype=np.float32)
    if rate != SAMPLE_RATE:
        sample_points = np.arange(round(len(signal) / rate * SAMPLE_RATE)) * rate / SAMPLE_RATE
        signal = np.interp(sample_points, np.arange(len(signal)), signal)
    pcm = np.clip(signal * gain * 32768, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes(pcm.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, default=BASE / "fixtures.json")
    parser.add_argument("--output", type=Path, default=BASE / "audio")
    args = parser.parse_args()
    path = args.model_dir
    with TemporaryDirectory() as temp:
        english = Path(temp) / "lexicon-en.txt"
        extra = (BASE / "lexicon.extra.txt").read_text()
        english.write_text((path / "lexicon-us-en.txt").read_text().rstrip() + "\n" + extra)
        kokoro = sherpa_onnx.OfflineTtsKokoroModelConfig(
            model=str(path / "model.int8.onnx"), voices=str(path / "voices.bin"),
            tokens=str(path / "tokens.txt"), data_dir=str(path / "espeak-ng-data"),
            lexicon=f"{english},{path / 'lexicon-zh.txt'}", dict_dir=str(path / "dict"),
        )
        tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(
            model=sherpa_onnx.OfflineTtsModelConfig(kokoro=kokoro, num_threads=4, provider="cpu"),
            max_num_sentences=1,
        ))
        args.output.mkdir(parents=True, exist_ok=True)
        for row in json.loads(args.fixtures.read_text()):
            synth = sherpa_onnx.GenerationConfig()
            synth.sid = 0 if row["language"] == "en" else 18
            synth.speed = 1.0
            audio = tts.generate(row["text"], synth)
            if not audio.samples:
                raise SystemExit(f"Kokoro failed for {row['id']}")
            dest = args.output / f"{row['id']}.wav"
            lead = np.zeros(round(row.get("lead_seconds", 0) * audio.sample_rate), dtype=np.float32)
            write_wav(dest, np.concatenate((lead, audio.samples)), audio.sample_rate, row.get("gain", 1.0))
            print(f"{row['id']} {len(audio.samples) / audio.sample_rate:.2f}s", flush=True)


if __name__ == "__main__":
    main()
